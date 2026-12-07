"""Plan row F2's pre-launch gate B1 (design §M.11, as ruled after #1573): M1's offline advantage head (rl/m1_b1.py's head, trainer, GAE advantages with
gamma 1 / lambda 0.95, tau and R2 bootstrap) on ten times the data: F1-P-s2's kept rollouts (runs/F1/P-s2/keep/, 5 files an iteration), with a ridge regression
on the same frozen move vectors beside it, and the external check against check 3's measured D. Evaluation and offline fitting only: no policy training.

  .venv/Scripts/python -m rl.f2_b1 --run [--device cpu|cuda]                       iterations 0-47 -> runs/F2/b1/result.txt
  .venv/Scripts/python -m rl.f2_b1 --iters 2-5 --out PATH [--max-units N]          a quick test

The frozen trunk is F1-P-s2's stage-2 checkpoint (runs/F1/P-s2/model_st2.pt, saved after iteration 47, the end of the data window), read as rl/s6_read.py's
structural check reads a checkpoint (rl.gpu_matrix.load_policy); the head and the ridge read each legal move's 256-wide vector at the policy's score head.
Iterations 0-1 (a near-random value) are read apart and are in no fit. Sign convention of item 3: D = Q(forced) - Q(chosen) (rl/p33_bench.py units), so the
head's prediction is head(forced move) - head(chosen move).
"""
import argparse
import json
import time
from pathlib import Path

import numpy as np
import torch

from rl.m1_b1 import gae, make_head, r2_se, train
from rl.outcome_head import emit
from rl.s6_read import iteration_files, peak_mb

ROOT = Path(__file__).resolve().parent.parent
RUN = ROOT / "runs/F1/P-s2"
CKPT = "runs/F1/P-s2/model_st2.pt"
FORCED = [RUN / "st2/forced/P-s2-st2-A-s1.json", RUN / "st2/forced/P-s2-st2-A2-s1.json"]
SEED0, CHUNK = 9601, 125                      # the mirror deals' seed base (rl/f0_common.py): seed0 * 1000003 + d
SPLIT = (0.70, 0.85)                          # train / pick-L2 / held-out by a hash of the trajectory: below 0.70, below 0.85, the rest
TAU_SHARE = 0.10                              # share of held-out decisions whose every legal move is kept for tau
BOOT = 1000
VERBS = {"attach": 2, "pass": 1, "trainer": 5, "attack": 7}
KEYS = {"tok_card": "obs.tokCard", "tok_kind": "obs.tokKind", "tok_aux": "obs.tokAux", "glob": "obs.glob", "slots": "obs.slots", "cand": "obs.cand"}


def bucket(tid: np.ndarray) -> np.ndarray:
    """A fixed pseudo-random number in [0, 1) per trajectory id (so a trajectory's split does not depend on what else is loaded)."""
    return ((tid.astype(np.uint64) * np.uint64(2654435761) + np.uint64(12345)) % np.uint64(2 ** 32)).astype(np.float64) / 2 ** 32


class Trunk:
    """The frozen policy; forward() gives each state's legal-move vectors (the input of the score head's first layer) in batches."""

    def __init__(self, device: str):
        from rl import limits
        from rl.gpu_matrix import load_policy
        limits.apply(device, 0, 0.15, watch=False)       # on cuda: about 2.4 GB of the shared GPU
        self.dev = device
        self.m, _ = load_policy(CKPT, device)
        self.m.eval()
        assert getattr(self.m, "memory", "none") == "none"
        self.cap = {}
        self.m.score[0].register_forward_hook(lambda mod, inp, out: self.cap.update(c=inp[0]))

    def forward(self, arr: dict, n_cand: np.ndarray, bs: int = 256):
        """Yields (first state, last state, vectors [B, M, 256] on the CPU, valid [B, M]) over states given as model-input arrays [n, ...]."""
        from rl.remote import TOKEN_INPUTS, trim_inputs
        with torch.no_grad():
            for i in range(0, len(n_cand), bs):
                raw = [torch.from_numpy(np.ascontiguousarray((arr[k][i:i + bs] if k != "n_cand" else n_cand[i:i + bs]))).to(self.dev) for k in TOKEN_INPUTS]
                self.m(*trim_inputs(raw, self.m))
                c = self.cap["c"].float()
                valid = torch.arange(c.shape[1], device=self.dev)[None, :] < raw[6].long()[:, None]
                yield i, min(i + bs, len(n_cand)), c.cpu(), valid.cpu()


def load_iteration(it: int, files: list, trunk: Trunk, rng: np.random.Generator) -> dict:
    """One iteration's five files: the taken moves' vectors, GAE advantages, unique trajectory ids, and the all-legal vectors at a share of held-out decisions."""
    from rl.rollouts import read_rollout
    X, A, T, S, tau = [], [], [], [], []
    for w, f in enumerate(files):
        r = read_rollout(str(f))
        n = len(r["action"])
        d = {k: r[k] for k in ("action", "traj", "done", "reward", "value")}
        d["traj"] = r["traj"].astype(np.int64)
        a, _ = gae(d)
        tid = (it * 5 + w) * 100000 + d["traj"]
        keep = r["sampled"] > 0
        arr = {k: r[v].reshape(n, -1) for k, v in KEYS.items()}
        bk = bucket(tid)
        for lo, hi, c, valid in trunk.forward(arr, r["obs.nCand"]):
            act = torch.from_numpy(r["action"][lo:hi].astype(np.int64))
            X.append(c[torch.arange(hi - lo), act].clone())
            ho = (bk[lo:hi] >= SPLIT[1]) & (rng.random(hi - lo) < TAU_SHARE)
            for j in np.flatnonzero(ho):
                tau.append(c[j][valid[j]].half())
        A.append(a); T.append(tid); S.append(keep)
        del r, arr
    sel = np.concatenate(S)
    return {"X": torch.cat(X)[torch.from_numpy(sel)], "A": np.concatenate(A)[sel], "tid": np.concatenate(T)[sel], "tau": tau}


def ridge_fit(X: np.ndarray, y: np.ndarray, Xp: np.ndarray, yp: np.ndarray) -> tuple:
    """Ridge on centred vectors: the L2 weight (a grid of 13 values times the mean eigenvalue) picked by MSE on the pick split; returns (weights, intercept, lambda)."""
    mx, my = X.mean(0), y.mean()
    Xc = X - mx
    ev, V = np.linalg.eigh(Xc.T @ Xc / len(X))
    b = V.T @ (Xc.T @ (y - my) / len(X))
    best = None
    for lam in ev.mean() * 10.0 ** np.arange(-6, 7):
        w = V @ (b / (ev + lam))
        mse = float(np.mean((yp - (my + (Xp - mx) @ w)) ** 2))
        if best is None or mse < best[0]:
            best = (mse, w, lam)
    return best[1], my - mx @ best[1], float(best[2] / ev.mean())


def diff_se(y: np.ndarray, p1: np.ndarray, p2: np.ndarray, traj: np.ndarray) -> tuple:
    """Held-out R2 of p1 minus that of p2 on the same moves ((SSE2 - SSE1) / SST) and its SE bootstrapped over trajectories (1,000 draws, seed 0)."""
    ids, inv = np.unique(traj, return_inverse=True)
    st = np.stack([np.bincount(inv, w, len(ids)) for w in (np.ones(len(y)), y, y * y, (y - p1) ** 2, (y - p2) ** 2)], 1)
    f = lambda s: (s[4] - s[3]) / (s[2] - s[1] ** 2 / s[0])
    cnt = np.random.default_rng(0).multinomial(len(ids), np.ones(len(ids)) / len(ids), size=BOOT)
    return f(st.sum(0)), float(np.std([f(c @ st) for c in cnt]))


# ---- item 3: the forced units' states, replayed

def mirror_jobs_for(seeds: list) -> tuple:
    """(decks, jobs) of the mirror deals with these seeds (rl/f0_common.py's form: seat 1 + d % 2 for the checked side)."""
    from rl.f0_common import mirror_jobs
    decks = mirror_jobs(1, seed0=SEED0)[0]
    return decks, [{"i": 0, "j": 1, "iSeat": 1 + (s - SEED0 * 1000003) % 2, "seed": s} for s in sorted(seeds)]


def replay_states(seeds: list, device: str, workers: int, work: Path) -> dict:
    """Replays those games (greedy, untimed, as check 3's) with the stateDump hook on every Trainer, and returns {(seed, seat, turn): [(action, arrays)]}
    with identical states of one decision (one line a Trainer name) merged."""
    import base64
    from rl import limits
    from rl.gpu_matrix import canon_of, chain_of, history_of, shards_for
    from rl.remote import RemotePool
    decks, jobs = mirror_jobs_for(seeds)
    cards = json.loads((ROOT / "notes/data/cards/pool.json").read_text(encoding="utf-8"))["cards"]
    prob = {c["fullName"]: 1.0 for c in cards if c["superType"] == 2}
    workers = limits.cap_workers(workers)
    trunk = Trunk(device)
    models = {0: trunk.m}
    rp = RemotePool(workers)
    work.mkdir(parents=True, exist_ok=True)
    files = []
    try:
        for ri, shards in enumerate(shards_for(jobs, workers, keyed=True)):
            msgs = []
            for w, s in enumerate(shards):
                f = work / f"r{ri}-w{w}.jsonl"
                f.unlink(missing_ok=True)
                files.append(f)
                msgs.append({"cmd": "games", "encoding": "tokens", "decks": decks, "jobs": s, "greedy": True, "concurrency": 64, "valueAtTurn": 0,
                             "history": history_of(models), "chain": chain_of(models), "canon": canon_of(models), "roundTurns": 0,
                             "stateDump": {"file": str(f), "prob": prob, "seed": 0}})
            replies = rp.collect(msgs, models, device)
            assert all(not r.get("error") for rep in replies for r in rep["results"]), "a replayed game errored"
    finally:
        rp.close()
    shapes = (("tok_card", np.int16, 256, "tokCard"), ("tok_kind", np.uint8, 256, "tokKind"), ("tok_aux", np.uint8, 256, "tokAux"),
              ("glob", np.uint8, 82, "glob"), ("slots", np.uint8, 240, "slots"), ("cand", np.int16, 768, "cand"))
    out, seen = {}, set()
    for f in files:
        if not f.exists():
            continue
        for line in f.read_text(encoding="utf-8").splitlines():
            r = json.loads(line)
            key = (r["seed"], r["seat"], r["turn"], r["action"], r["cand"], r["tokCard"])
            if key in seen:
                continue
            seen.add(key)
            arr = {}
            for k, dt, size, jk in shapes:
                x = np.frombuffer(base64.b64decode(r[jk]), dtype=dt)
                arr[k] = np.pad(x, (0, size - len(x))) if len(x) < size else x[:size]
            arr["n_cand"] = np.int32(r["nCand"])
            out.setdefault((r["seed"], r["seat"], r["turn"]), []).append((r["action"], arr))
        f.unlink()
    return out


def cand_rows(cand: np.ndarray, n: int, key: str, ids: dict) -> np.ndarray:
    """Indices of the legal moves matching an option key ('pass', 'attack|Name', 'trainer|Full Name|-', 'attach|...'): by verb, and for a Trainer by card id."""
    verb = VERBS.get(key.split("|")[0])
    if verb is None:
        return np.zeros(0, dtype=np.int64)
    c = cand.reshape(-1, 6)[:n]
    ok = c[:, 0] == verb
    if verb == 5:
        ok &= c[:, 1] == ids.get(key.split("|")[1], -1)
    return np.flatnonzero(ok)


def unit_states(cells: list, max_units: int, device: str, workers: int, work: Path) -> tuple:
    """One record per (decision, forced branch) of the forced cells: the replayed state, the chosen move's row, the forced move's matching rows, D and its halves."""
    from rl.p33_bench import units
    rows = []
    for cell in cells:
        U = units(cell)
        ui = 0
        for r in cell["rows"]:
            b0 = r["branches"][0]
            for f in r["branches"][1:]:
                ok = [d for d in range(8) if d < len(f["q"]) and f["q"][d] is not None and b0["q"][d] is not None]
                if ok:
                    rows.append((cell["mode"], r, f["key"], U[ui]))
                    ui += 1
        assert ui == len(U)
    if max_units:
        rows = rows[:max_units]
    ids = {c["fullName"]: c["id"] for c in json.loads((ROOT / "notes/data/cards/pool.json").read_text(encoding="utf-8"))["cards"]}
    dump = replay_states(sorted({int(r["seed"]) for _, r, _, _ in rows}), device, workers, work)
    recs, miss = [], {"no state": 0, "ambiguous": 0, "no forced row": 0, "ties": 0}
    for mode, r, fkey, u in rows:
        cands = dump.get((int(r["seed"]), int(r["seat"]), int(r["turn"])), [])
        hit = [(a, arr) for a, arr in cands if len(cand_rows(arr["cand"], int(arr["n_cand"]), r["chosen"], ids)) and a in cand_rows(arr["cand"], int(arr["n_cand"]), r["chosen"], ids)]
        if not hit:
            miss["no state"] += 1
            continue
        if len(hit) > 1:
            miss["ambiguous"] += 1
            continue
        a, arr = hit[0]
        fr = cand_rows(arr["cand"], int(arr["n_cand"]), fkey, ids)
        if not len(fr):
            miss["no forced row"] += 1
            continue
        miss["ties"] += int(len(fr) > 1)
        recs.append({"mode": mode, "u": u, "arr": arr, "chosen": a, "forced": fr})
    return recs, miss, len(rows)


def corr_se(x: np.ndarray, y: np.ndarray, game: np.ndarray) -> tuple:
    """Pearson r of x and y and its SE by a bootstrap over games (1,000 draws, seed 0)."""
    ids, inv = np.unique(game, return_inverse=True)
    st = np.stack([np.bincount(inv, w, len(ids)) for w in (np.ones(len(x)), x, y, x * x, y * y, x * y)], 1)
    def r(s):
        n, sx, sy, sxx, syy, sxy = s
        return (sxy - sx * sy / n) / np.sqrt((sxx - sx ** 2 / n) * (syy - sy ** 2 / n))
    cnt = np.random.default_rng(0).multinomial(len(ids), np.ones(len(ids)) / len(ids), size=BOOT)
    return float(r(st.sum(0))), float(np.nanstd([r(c @ st) for c in cnt]))


def item3(recs: list, miss: dict, n_rows: int, trunk: Trunk, pred) -> list:
    """The external check: r between each predictor's (forced - chosen) and the measured D, its SE, D's split-half reliability, and the bars."""
    L = [f"item 3 units: {len(recs)} of {n_rows} (decision, forced branch) units matched to a replayed state; left out: {miss}; "
         f"by mode {{{', '.join(f'{m}: {sum(r['mode'] == m for r in recs)}' for m in sorted({r['mode'] for r in recs}))}}}"]
    if len(recs) < 30:
        return L + ["item 3 cannot decide (under 30 units)"]
    arr = {k: np.stack([r["arr"][k] for r in recs]) for k in recs[0]["arr"] if k != "n_cand"}
    arr["n_cand"] = np.array([r["arr"]["n_cand"] for r in recs], dtype=np.int32)
    P = {n: np.zeros(len(recs)) for n in pred}
    for lo, hi, c, valid in trunk.forward(arr, arr["n_cand"]):
        for j in range(lo, hi):
            v = c[j - lo]
            for n, f in pred.items():
                p = f(v)
                P[n][j] = float(p[recs[j]["forced"]].mean() - p[recs[j]["chosen"]])
    D = np.array([r["u"]["D"] for r in recs]); G = np.array([r["u"]["game"] for r in recs], float)
    h1 = np.array([r["u"]["h1"] for r in recs]); h2 = np.array([r["u"]["h2"] for r in recs])
    m = ~np.isnan(h1) & ~np.isnan(h2)
    rho = float(np.corrcoef(h1[m], h2[m])[0, 1])
    rel = 2 * rho / (1 + rho) if rho > -1 else float("nan")
    L.append(f"item 3 D: mean {D.mean():+.4f}, sd {D.std():.4f}; split-half correlation of D (re-deals 1-4 against 5-8, {int(m.sum())} units) {rho:+.4f}, "
             f"reliability (Spearman-Brown, of the 8-re-deal D) {rel:.4f}")
    res = {}
    for n in pred:
        r, se = corr_se(P[n], D, G)
        res[n] = (r, se)
        L.append(f"item 3 {n}: r(predicted forced - chosen, D) {r:+.4f} (SE {se:.4f}, bootstrap over {len(set(G))} games); r above 0 by 2 SE: {r - 2 * se > 0}; "
                 f"r / sqrt(reliability) {r / np.sqrt(rel) if rel > 0 else float('nan'):+.3f} (bar 0.3)")
    if not rel >= 0.1:
        L.append("item 3 cannot decide (D's reliability is under 0.1; this is not a head failure)")
        return L + ["ITEM3=cannot"]
    ok = {n: res[n][0] - 2 * res[n][1] > 0 and res[n][0] / np.sqrt(rel) >= 0.3 for n in res}
    L.append("item 3 head: " + ("pass" if ok["head"] else "fail") + "; ridge: " + ("pass" if ok["ridge"] else "fail"))
    return L + ["ITEM3=" + ("pass" if ok["head"] else "fail")]


def main(argv=None) -> None:
    """The command line (see the module's docstring)."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", action="store_true")
    ap.add_argument("--iters", help="A-B, a quick test (with --out)")
    ap.add_argument("--out")
    ap.add_argument("--device", choices=("cpu", "cuda"), default="cpu")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--max-units", type=int, default=0, help="item 3: only the first N units (a quick test)")
    a = ap.parse_args(argv)
    lo, hi = (0, 47) if a.run else tuple(int(x) for x in a.iters.split("-"))
    out = Path(a.out) if a.out else ROOT / "runs/F2/b1/result.txt"
    out = out if out.is_absolute() else ROOT / out
    out.parent.mkdir(parents=True, exist_ok=True)
    from rl.lab import free_ram_gb
    assert free_ram_gb() > 5, f"free RAM {free_ram_gb():.1f} GB"
    t0 = time.time()
    trunk = Trunk(a.device)
    rng = np.random.default_rng(0)
    parts = {}
    for it, files in iteration_files(lo, hi).items():
        parts[it] = load_iteration(it, files, trunk, rng)
        print(f"it {it} done {time.time() - t0:.0f} s, {len(parts[it]['A'])} moves", flush=True)
    t_load = time.time() - t0
    fit_its = [i for i in parts if i >= 2]
    cat = lambda its, k: (torch.cat([parts[i][k] for i in its]) if k == "X" else np.concatenate([parts[i][k] for i in its]))
    X, A, tid = cat(fit_its, "X"), cat(fit_its, "A"), cat(fit_its, "tid")
    bk = bucket(tid)
    tr, pk, ho = (np.flatnonzero(m) for m in (bk < SPLIT[0], (bk >= SPLIT[0]) & (bk < SPLIT[1]), bk >= SPLIT[1]))
    nt = lambda i: len(np.unique(tid[i]))
    L = [f"F2 B1: F1-P-s2 kept rollouts, iterations {lo}-{hi} (fit and evaluation on {fit_its[0] if fit_its else '-'}-{fit_its[-1] if fit_its else '-'}; iterations 0-1 apart), "
         f"device {a.device}; frozen trunk {CKPT} (F1-P-s2's stage-2 checkpoint, saved after iteration 47; U1's architecture with p17's count features), "
         f"moves = the learner's sampled decisions' taken moves, advantages = rl.m1_b1.gae (gamma 1.0, lambda 0.95, stored values)",
         f"splits by trajectory (hash, 70 / 15 / 15): train {len(tr)} moves / {nt(tr)} trajectories; pick-L2 (early stopping and the ridge's L2) {len(pk)} / {nt(pk)}; "
         f"held-out {len(ho)} / {nt(ho)}; advantage sd {A.std():.4f}"]
    At = torch.from_numpy(A).float()
    loss = lambda h, i: 0.5 * ((h(X[i]).squeeze(-1) - At[i]) ** 2).mean()
    torch.manual_seed(0)
    head, _, ep = train(make_head(), loss, tr, pk)
    w, b0, lam = ridge_fit(X[tr].numpy().astype(np.float64), A[tr], X[pk].numpy().astype(np.float64), A[pk])
    wt = torch.from_numpy(w).float()
    ridge = lambda v: (v @ wt + float(b0)).numpy()
    headf = lambda v: head(v).squeeze(-1).detach().numpy()
    with torch.no_grad():
        ph = head(X[ho]).squeeze(-1).numpy()
    pr = ridge(X[ho])
    r2h, seh = r2_se(A[ho], ph, tid[ho])
    r2r, ser = r2_se(A[ho], pr, tid[ho])
    dd, dse = diff_se(A[ho], ph, pr, tid[ho])
    L.append(f"item 2 head: {sum(p.numel() for p in head.parameters()):,} parameters, stopped at epoch {ep}; held-out R2 {r2h:+.4f} (SE {seh:.4f}, {BOOT} bootstrap draws over "
             f"{nt(ho)} held-out trajectories); above 0 by 2 SE: {r2h - 2 * seh > 0}")
    L.append(f"item 2 ridge: L2 weight {lam:.0e} times the mean eigenvalue; held-out R2 {r2r:+.4f} (SE {ser:.4f})")
    L.append(f"item 2 head minus ridge, paired on the same {len(ho)} held-out moves: R2 difference {dd:+.4f} (SE {dse:.4f}); above 0 by 2 SE: {dd - 2 * dse > 0}")
    p2 = (r2h - 2 * seh > 0) and (dd - 2 * dse > 0)
    L.append(f"item 2: {'pass' if p2 else 'fail'}; in-sample (train) head R2 {1 - np.mean((A[tr] - head(X[tr]).squeeze(-1).detach().numpy()) ** 2) / A[tr].var():+.4f}")
    # tau: two heads on disjoint halves of the training trajectories, sd of their difference over every legal move at the kept held-out decisions
    ut = np.unique(tid[tr])
    half = np.random.default_rng(1).permutation(ut)
    hs = []
    for k, part in enumerate((half[:len(ut) // 2], half[len(ut) // 2:])):
        torch.manual_seed(10 + k)
        hs.append(train(make_head(), loss, np.flatnonzero(np.isin(tid, part) & (bk < SPLIT[0])), pk, seed=10 + k)[0])
    V = torch.cat([x for i in fit_its for x in parts[i]["tau"]]).float()
    with torch.no_grad():
        tau = float((hs[0](V) - hs[1](V)).std())
    L.append(f"tau: {tau:.4f} (sd of A1 - A2 over {len(V)} legal moves at {sum(len(parts[i]['tau']) for i in fit_its)} held-out decisions, a {TAU_SHARE:.0%} share; "
             f"two heads on disjoint halves of the training trajectories)")
    # iterations 0-1, apart: the fitted head and ridge on rows that are in no fit
    early = [i for i in parts if i < 2]
    if early:
        Xe, Ae, te = cat(early, "X"), cat(early, "A"), cat(early, "tid")
        with torch.no_grad():
            r2e, se_e = r2_se(Ae, head(Xe).squeeze(-1).numpy(), te)
        r2e2, se_e2 = r2_se(Ae, ridge(Xe), te)
        L.append(f"iterations 0-1 (near-random value, apart, in no fit): {len(Ae)} moves / {len(np.unique(te))} trajectories; advantage sd {Ae.std():.4f}; "
                 f"head R2 {r2e:+.4f} (SE {se_e:.4f}); ridge R2 {r2e2:+.4f} (SE {se_e2:.4f})")
    L.append(f"item 1 data and item 2 took {time.time() - t0:.0f} s (loading {t_load:.0f} s), peak {peak_mb()}")
    # item 3
    t1 = time.time()
    cells = [json.loads(f.read_text(encoding="utf-8")) for f in FORCED]
    recs, miss, n_rows = unit_states(cells, a.max_units, a.device, a.workers, out.parent / "dump")
    L += item3(recs, miss, n_rows, trunk, {"head": headf, "ridge": ridge})
    res3 = L.pop().split("=")[1] if L[-1].startswith("ITEM3=") else "cannot"
    L.append(f"item 3 took {time.time() - t1:.0f} s")
    if p2 and res3 in ("pass", "cannot"):
        v = "B1 pass" + (" (item 2 passes; item 3 cannot decide)" if res3 == "cannot" else " (items 2 and 3 pass)")
    elif not p2 and res3 == "fail":
        v = "B1 fail (items 2 and 3 fail; section M.6's hybrid is the fallback, item 4)"
    elif not p2 and res3 == "cannot":
        v = "B1 fail (item 2 fails; item 3 cannot decide, not recorded as the head failing; section M.6's hybrid is the fallback, item 4)"
    else:
        v = f"B1 between (item 2 {'passes' if p2 else 'fails'}, item 3 {'passes' if res3 == 'pass' else 'fails'})"
    L.append(v)
    L.append(f"runtime {time.time() - t0:.0f} s, peak {peak_mb()}")
    emit(L, out)


if __name__ == "__main__":
    main()

"""Plan row P7e (research 16:39 CT 12-03, the auditor's RESEARCH CALL; approved with one change, A234 note 16:40 CT): where does
P7b's entropy rise sit? No training: P7b's stored checkpoints read on A150's held-out decisions, split by kind.

Sets (env/tools/p7e_worker.js; A150 and its calibrated head as the seat leaf, P7's deal seed 9701, clock 20-45, exactly as
runs/P7b/mass-buffer-A150.json was built by rl/mass_bench.py --build at 8 workers): (1) searched main-phase decisions whose
searched-best move is outside A150's top 4 (the buffer's own states, checked equal), (2) the same inside the top 4, (3) decisions
outside the main phase (prompts), which the search never targets. Per checkpoint and set: the policy's mean entropy over every
legal option, its change over A150 and over arm 0' at the same seed (paired by decision, a bootstrap SE), the mean KL of the run
from arm 0' (KL(run || 0') over the legal options), the set's mean ln(legal options) (A234 note), and on sets 1 and 2 the entropy
of pi and of the tau = 0 target over the candidates with a t (P7d's gate method, the arm's own clip; 5 for A150 and arm 0').
First the pipeline check: the mean entropy on the buffer's states of A150 and of every P7b checkpoint whose stage readout is
stored (runs/P7b/mass/), within 0.05 nat of the stored value, else the row is void.

  .venv/Scripts/python -m rl.p7e_bench --build [--workers 8]     (runs/P7e/sets-A150.json, once)
  .venv/Scripts/python -m rl.p7e_bench --read                    (the readout and band)
"""
import argparse
import json
import math
import sys
import time
from pathlib import Path

import numpy as np
import torch

from rl.mass_bench import CLOCK, FIELDS
from rl.outcome_head import emit
from rl.remote import TOKEN_INPUTS, trim_inputs
from rl.swap_bench import DATA, ROOT

START, HEAD = "runs/P12/A/checkpoint.pt", "runs/D8m/head-A150.pt"     # A150 and its calibrated head (A228), the buffer's
BUF = ROOT / "runs/P7b/mass-buffer-A150.json"
SETS = ROOT / "runs/P7e/sets-A150.json"
ARMS = {"0p": 5.0, "c20": 20.0, "c5": 5.0}                           # the clip of each arm's target (arm 0' read at 5, as P7d's gate)
WORKER = "env/tools/p7e_worker.js"


def build(a) -> None:
    """rl/mass_bench.py build, unchanged but for the worker and command (so set 1 draws the buffer's states)."""
    from rl import limits
    from rl.gpu_matrix import canon_of, chain_of, history_of, jobs_for, load_policy, shards_for
    from rl.outcome_head import wrap
    from rl.remote import RemotePool
    from rl.swap_bench import hold
    if SETS.exists():
        return print(f"{SETS.relative_to(ROOT)} exists: the sets are built once")
    SETS.parent.mkdir(parents=True, exist_ok=True)
    L = json.loads((DATA / "lists.json").read_text(encoding="utf-8"))
    V = [x for x in json.loads((DATA / "variants_s1.json").read_text(encoding="utf-8")) if x["list"] < len(L)]
    decks = L + [{"name": f"{L[x['list']]['name']} {x['dir']} {x['v']}", "cards": x["cards"]} for x in V]
    pairs = [(x["list"], len(L) + q) for q, x in enumerate(V)]
    jobs = jobs_for(len(decks), 2, 9701, pairs=pairs, pair_keys=[x["list"] for x in V])
    workers = limits.cap_workers(a.workers)
    limits.apply("cuda", workers)
    models = {0: wrap(load_policy(START, "cuda")[0], HEAD)}
    hold(print)
    rp = RemotePool(workers, script=WORKER)
    rp.pace = 0.25
    t0 = time.time()
    try:
        replies = []
        for r, shards in enumerate(shards_for(jobs, workers, keyed=True)):
            msgs = [{"cmd": "p7ebuf", "encoding": "tokens", "decks": decks, "jobs": s, "concurrency": 64, "history": history_of(models),
                     "chain": chain_of(models), "canon": canon_of(models), "roundTurns": CLOCK, "probeP": 0.05, "maxProbes": 4, "dets": 4,
                     "promptP": 0.05, "maxPrompts": 4, "seed": (9701 * 7919 + r) * 64 + w} for w, s in enumerate(shards)]
            replies += rp.collect(msgs, models, "cuda")
    finally:
        rp.close()
    bad = [x for x in replies if not x.get("ok")]
    if bad:
        sys.exit("STOP: a worker failed: " + str(bad[0].get("error"))[:800])
    S = [s for x in replies for s in x["states"]]
    out = {"seconds": round(time.time() - t0, 1), **{q: sum(x[q] for x in replies) for q in ("games", "gameErrors", "probes", "searched", "moved", "kept", "prompts")},
           "states": S}
    SETS.write_text(json.dumps(out), encoding="utf-8")
    buf = json.loads(BUF.read_text(encoding="utf-8"))
    key = lambda s: (s["gameSeed"], s["player"], s["turn"], s["best"], s["first"])
    same = sorted(map(key, [s for s in S if s["kind"] == 1])) == sorted(map(key, buf["states"]))
    print(time.strftime("%Y-%m-%d %H:%M:%S ") + f"P7e sets (A150, leaf {HEAD}): games {out['games']} (errors {out['gameErrors']}), "
          f"searched {out['searched']}, set 1 {sum(s['kind'] == 1 for s in S)}, set 2 {sum(s['kind'] == 2 for s in S)}, set 3 (prompts) "
          f"{sum(s['kind'] == 3 for s in S)} | set 1 the buffer's own states: {'yes' if same else 'NO'} (the buffer has {len(buf['states'])}); "
          f"{out['seconds']} s", flush=True)


@torch.no_grad()
def policy(ckpt: str, S: list) -> list:
    """Per state: the log-probabilities over its legal options (A150's order of `legal`)."""
    from rl.gpu_matrix import load_policy
    model = load_policy(ckpt, "cuda")[0].eval()
    out = []
    for i in range(0, len(S), 256):
        part = S[i:i + 256]
        inputs = [torch.from_numpy(np.stack([np.asarray(s["obs"][f], dtype=dt) if f != "nCand" else np.asarray([s["obs"][f]], dtype=dt)
                                             for s in part])).to("cuda") for _, (f, dt) in FIELDS.items()]
        inputs = [x.view(len(part), -1) if k != "n_cand" else x.view(-1) for k, x in zip(TOKEN_INPUTS, inputs)]
        logits, _ = model(*trim_inputs(inputs, model))                         # as rl/mass_bench.py mass
        mask = torch.zeros(logits.shape, dtype=torch.bool, device="cuda")
        for r, s in enumerate(part):
            mask[r, torch.tensor(s["legal"], device="cuda")] = True
        lp = torch.log_softmax(logits.float().masked_fill(~mask, -1e9), -1).cpu().numpy()
        out += [lp[r, np.asarray(s["legal"])].astype(np.float64) for r, s in enumerate(part)]
    del model
    torch.cuda.empty_cache()
    return out


def ent(lp: np.ndarray) -> float:
    return float(-(np.exp(lp) * lp).sum())


def target_h(lp: np.ndarray, s: dict, c: float):
    """Entropy of pi and of the tau = 0 target pi x exp(clip(t, +-c)) over the candidates with a t (P7d's gate); None without."""
    if s.get("t") is None:
        return None
    pos = {a: i for i, a in enumerate(s["legal"])}
    ok = [(pos[a], t) for a, t in zip(s["cands"][:64], s["t"][:64]) if t is not None and a in pos]
    if len(ok) < 2:
        return None
    lpc = np.array([lp[i] for i, _ in ok])
    lpc = lpc - np.logaddexp.reduce(lpc)
    lt = lpc + np.clip([t for _, t in ok], -c, c)
    return ent(lpc), ent(lt - np.logaddexp.reduce(lt))


def boot_se(x: np.ndarray, n: int = 1000) -> float:
    rng = np.random.default_rng(7)
    return float(np.std([x[rng.integers(0, len(x), len(x))].mean() for _ in range(n)], ddof=1))


def read() -> list:
    sets = json.loads(SETS.read_text(encoding="utf-8"))
    S = sets["states"]
    kind = np.array([s["kind"] for s in S])
    L = [f"P7e: P7b's checkpoints on A150's held-out decisions by kind (runs/P7e/sets-A150.json: {sets['games']} games, errors "
         f"{sets['gameErrors']}; set 1 {int((kind == 1).sum())}, set 2 {int((kind == 2).sum())}, set 3 {int((kind == 3).sum())}); "
         f"entropy over every legal option; no training; evaluation only"]
    # pipeline check: stored stage readouts on the buffer's states, reproduced within 0.05 nat
    buf = json.loads(BUF.read_text(encoding="utf-8"))["states"]
    void, chk = False, []
    cks = {"start": START}
    for arm in ARMS:
        for sd in (1, 2):
            p = ROOT / f"runs/P7b/{arm}-s{sd}/checkpoint.pt"
            it = int(torch.load(p, map_location="cpu", weights_only=False)["iteration"])
            st = {473: 1, 481: 2}.get(it)
            if st:
                cks[f"p7b-{arm}-s{sd}-st{st}"] = str(p.relative_to(ROOT))
    for name, ck in cks.items():
        f = ROOT / f"runs/P7b/mass/{name}.json"
        if not f.exists():
            continue
        stored = float(np.mean(json.loads(f.read_text(encoding="utf-8"))["entropy"]))
        mine = float(np.mean([ent(x) for x in policy(ck, buf)]))
        bad = abs(mine - stored) > 0.05
        void |= bad
        chk.append(f"{name} {mine:.4f} against {stored:.4f}" + (" FAIL" if bad else ""))
    L.append(f"pipeline check (mean entropy on the buffer's {len(buf)} states, stored stage readouts within 0.05 nat): " + "; ".join(chk)
             + (": VOID" if void else ": passed"))
    if void:
        L.append("P7e band: void (the pipeline check failed)")
        return L
    lnopt = {k: float(np.mean([math.log(len(s["legal"])) for s, q in zip(S, kind) if q == k])) for k in (1, 2, 3)}
    L.append("mean ln(legal options): " + ", ".join(f"set {k} {lnopt[k]:.4f}" for k in (1, 2, 3)) + " nat (the entropy ceilings, A234 note)")
    lp0 = policy(START, S)
    H0 = np.array([ent(x) for x in lp0])
    L.append("A150: " + ", ".join(f"set {k} entropy {H0[kind == k].mean():.4f}" for k in (1, 2, 3)))
    R = {}
    for which in ("model_it00469.pt", "checkpoint.pt"):
        lps = {}
        for arm in ARMS:
            for sd in (1, 2):
                p = f"runs/P7b/{arm}-s{sd}/{which}"
                it = int(torch.load(ROOT / p, map_location="cpu", weights_only=False).get("iteration", 469)) if which == "checkpoint.pt" else 469
                lps[(arm, sd)] = (it, policy(p, S))
        for sd in (1, 2):
            it0, lc = lps[("0p", sd)]
            Hc = np.array([ent(x) for x in lc])
            for arm, c in ARMS.items():
                it, lr = lps[(arm, sd)]
                Hr = np.array([ent(x) for x in lr])
                kl = np.array([float((np.exp(a) * (a - b)).sum()) for a, b in zip(lr, lc)])
                parts = []
                for k in (1, 2, 3):
                    m = kind == k
                    d = Hr[m] - Hc[m]
                    R[(which, arm, sd, k)] = (float(d.mean()), float(kl[m].mean()))
                    txt = (f"set {k}: entropy {Hr[m].mean():.4f}, over A150 {(Hr[m] - H0[m]).mean():+.4f}, over arm 0' {d.mean():+.4f} (SE "
                           f"{boot_se(d):.4f}), KL from arm 0' {kl[m].mean():.4f}")
                    if k in (1, 2):
                        th = [target_h(x, s, c) for x, s in zip([lr[i] for i in np.flatnonzero(m)], [S[i] for i in np.flatnonzero(m)])]
                        th = [x for x in th if x is not None]
                        if th:
                            txt += f", over the candidates pi {np.mean([x[0] for x in th]):.4f} and the tau 0 target {np.mean([x[1] for x in th]):.4f} ({len(th)} with a t)"
                    parts.append(txt)
                pair = "" if it == it0 else f" (arm 0' at iteration {it0}: no arm-0' checkpoint at {it})"
                L.append(f"{arm} seed {sd} at iteration {it}{pair}: " + " | ".join(parts))
    for which in ("checkpoint.pt", "model_it00469.pt"):
        g = lambda arm, sd, k, j=0: R[(which, arm, sd, k)][j]
        T = [(arm, sd) for arm in ("c5", "c20") for sd in (1, 2)]
        on = all((g(a, s, 1) > 0.3 or g(a, s, 2) > 0.3) and g(a, s, 3) < 0.1 for a, s in T)
        off = all(g(a, s, 3) >= 0.3 and g(a, s, 3) >= 0.5 * g(a, s, 1) for a, s in T)
        off_kl = all(g(a, s, 3, 1) >= 0.5 * g(a, s, 1, 1) for a, s in T)
        v = "no claim (both)" if on and off else "R-on-search" if on else "R-off-search" if off else "between, no claim"
        vk = "no claim (both)" if on and off_kl else "R-on-search" if on else "R-off-search (on KL)" if off_kl else "between, no claim"
        use_kl = lnopt[3] < 0.6
        lab = "the latest checkpoints (the band's)" if which == "checkpoint.pt" else "iteration 469 (every run, paired exactly; beside)"
        L.append(f"P7e band at {lab}: on entropy {v}; on KL {vk}; set 3's mean ln(options) {lnopt[3]:.4f} "
                 + (f"under 0.6, so R-off-search reads on KL (A234 note): {vk}" if use_kl else f"at 0.6 or more, so the entropy reading stands: {v}")
                 + " | rises over arm 0' (set 1, 2, 3) and KL (set 1, 3): " + "; ".join(
                     f"{a} s{s} {g(a, s, 1):+.3f} {g(a, s, 2):+.3f} {g(a, s, 3):+.3f}, KL {g(a, s, 1, 1):.3f} {g(a, s, 3, 1):.3f}" for a, s in T))
    return L


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--build", action="store_true")
    ap.add_argument("--read", action="store_true")
    ap.add_argument("--workers", type=int, default=8)
    a = ap.parse_args(sys.argv[1:] if argv is None else argv)
    if a.build:
        build(a)
    if a.read:
        from rl import limits
        limits.apply("cuda", 0)
        emit(read())


if __name__ == "__main__":
    main()

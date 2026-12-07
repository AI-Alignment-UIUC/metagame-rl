"""A value over outcome classes, and the search leaf's side (plan row V4; notes/design.md P.3, P.5 steps 1-2).

Under the round rule the two seats' rewards do not sum to zero (a win at time pays +1/3 and -1, a draw -1/3 each;
env/game.js reward), so "minus the opponent's value" at a search leaf is not the searcher's own value. The head
predicts the game's outcome from the mover's view in 5 classes, and either seat's expected points follow from it:
  own = p . (1, 1/3, -1/3, -1, -1)        other seat = p . (-1, -1, -1/3, 1/3, 1)
It is one linear layer on the frozen pilot's value features (the value MLP's hidden layer, 256 wide): 1,285 new
weights, fitted by cross-entropy on the pilot's own sampled games on its practice matchups (random decks; no human
list is in the fit), checked for calibration by class on held-out games.

  .venv/Scripts/python -m rl.outcome_head --collect            # the games, recorded, into runs/V4/data
  .venv/Scripts/python -m rl.outcome_head --fit                # runs/V4/head.pt, runs/V4/fit.txt (exit 3 if not calibrated)
  .venv/Scripts/python -m rl.outcome_head --h2h --game-seed 6201 --out runs/V4/h2h-s1.json
  .venv/Scripts/python -m rl.outcome_head --read 1 2 3 4       # the three leaves at those deal seeds, paired
Evaluation cells are rl.swap_bench's, with --head runs/V4/head.pt and "leaf" in --search.
"""
import argparse
import hashlib
import json
import sys
import time
from pathlib import Path

import numpy as np
import torch

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "runs" / "V4"
BASE = "runs/baseline/C49-sd"
CLASSES = ("win", "win at time", "draw", "loss at time", "loss")
OWN = (1.0, 1 / 3, -1 / 3, -1.0, -1.0)                  # the mover's points per class (env/game.js reward)
OTHER = (-1.0, -1.0, -1 / 3, 1 / 3, 1.0)                # the other seat's
SCORE = (1.0, 1.0, 0.5, 0.0, 0.0)                        # the mover's expected score: a win or a win at time 1, a draw 1/2 (T2)
CLOCK = [20, 45]
SEARCH = {"k": 4, "dets": 4, "maxSteps": 40, "crn": True}   # C49-sd's own search: the policy's top 4, 4 shared re-deals


class HeadModel(torch.nn.Module):
    """The pilot with the outcome head: the same policy, and value [B, 2] = the mover's expected points and the other
    seat's (rl/remote.py sends the workers both)."""

    def __init__(self, base, head, second: str = "other"):
        super().__init__()
        self.base, self.head, self._feat = base, head, None
        self.register_buffer("own", torch.tensor(OWN))
        # second (plan row T2; default "other", as V4 and every search row use it): the value's second column, the other
        # seat's expected points, or with "score" the mover's expected score, win + win at time + half a draw
        self.register_buffer("other", torch.tensor(OTHER if second == "other" else SCORE))
        base.value[2].register_forward_hook(lambda m, i, o: setattr(self, "_feat", o))   # the value MLP's hidden layer

    def __getattr__(self, name):                         # cfg, chain, memory: the pilot's
        try:
            return super().__getattr__(name)
        except AttributeError:
            return getattr(super().__getattr__("base"), name)

    def forward(self, *a, **k):
        logits, _ = self.base(*a, **k)
        p = torch.softmax(self.head(self._feat.float()), -1)
        return logits, torch.stack([p @ self.own, p @ self.other], 1)


def wrap(base, head_file: str, device: str = "cuda", second: str = "other"):
    head = torch.nn.Linear(256, len(CLASSES))
    head.load_state_dict(torch.load(ROOT / head_file, map_location="cpu")["head"])
    return HeadModel(base, head, second).to(device).eval()


def outcome(winner: int, ending: str, seat: int):
    if winner == seat:
        return 1 if ending == "time" else 0
    if winner in (1, 2):
        return 3 if ending == "time" else 4
    return 2 if winner == 0 else None                    # None: cut off or errored, not used


def collect(a, pilot: str = None, data: Path = None) -> None:
    """pilot, data (plan row P7's calibration, calib below): another pilot's games into another folder; V4's by default."""
    from rl import limits
    from rl.gpu_matrix import canon_of, chain_of, history_of, jobs_for, load_policy, shards_for
    from rl.remote import RemotePool
    from rl.swap_bench import hold
    data = data or OUT / "data"
    data.mkdir(parents=True, exist_ok=True)
    M = json.loads((ROOT / BASE / "practice-matchups.json").read_text(encoding="utf-8"))
    n_pairs = min(len(M), a.games // 2)                  # 2,048 practice matchups: past 4,096 games each is played more than twice
    per = max(2, 2 * round(a.games / (2 * n_pairs)))
    pick = np.random.default_rng(a.game_seed).choice(len(M), n_pairs, replace=False)
    decks = [d for i in pick for d in M[int(i)]]
    pairs = [(2 * k, 2 * k + 1) for k in range(len(pick))]
    workers = limits.cap_workers(a.workers)
    limits.apply("cuda", workers)
    model, _ = load_policy(pilot or f"{BASE}/model_it00199.pt", "cuda")
    models = {0: model}
    hold(lambda s: print(s, flush=True))
    rp = RemotePool(workers)
    rp.pace = 0.25
    t0 = time.time()
    try:
        shards = shards_for(jobs_for(len(decks), per, a.game_seed, pairs=pairs), workers)[0]
        msgs = [{"cmd": "games", "encoding": "tokens", "decks": decks, "jobs": s, "greedy": False, "concurrency": 64, "valueAtTurn": 0,
                 "history": history_of(models), "chain": chain_of(models), "canon": canon_of(models), "roundTurns": CLOCK,
                 "out": str(data / f"rollout-{w}.bin")} for w, s in enumerate(shards)]
        replies = rp.collect(msgs, models, "cuda")
    finally:
        rp.close()
    # a worker's trajectory id is 2 x (the job's place in its list) + seat - 1 (env/runner.js), so each row gets its game's outcome
    for w, (s, rep) in enumerate(zip(shards, replies)):
        by_seed = {r["seed"]: r for r in rep["results"]}
        lab = [[outcome(by_seed[j["seed"]]["winner"], by_seed[j["seed"]].get("ending"), seat) for seat in (1, 2)] for j in s]
        (data / f"labels-{w}.json").write_text(json.dumps({"seeds": [j["seed"] for j in s], "classes": lab,
                                                           "endings": [by_seed[j["seed"]].get("ending") for j in s]}), encoding="utf-8")
    n = sum(len(s) for s in shards)
    print(time.strftime("%Y-%m-%d %H:%M:%S ") + f"collect: {n} games, {sum(r['transitions'] for r in replies)} recorded decisions, "
          f"{sum(bool(x.get('error')) for r in replies for x in r['results'])} errors, {time.time() - t0:.0f} s", flush=True)


def calib(a) -> list:
    """Plan row P7 (A215 change 1): V4's frozen head on a trained trunk, read against V4's gate on that pilot's own fresh
    games, every row held out (none fitted the head): per class |mean predicted - frequency| at most 0.02 and
    calibration error (10 bins) at most 0.03. The rollouts are deleted once read; the labels stay."""
    from rl.gpu_matrix import load_policy
    from rl.rollouts import read_rollout
    data = ROOT / a.calib_dir / a.name
    if not any(data.glob("labels-*.json")):
        collect(a, pilot=a.calib, data=data)
    model, _ = load_policy(a.calib, "cuda")
    head = torch.nn.Linear(256, len(CLASSES))
    head.load_state_dict(torch.load(OUT / "head.pt", map_location="cpu")["head"])
    head = head.cuda().eval()
    P, Y, V = [], [], []
    for f in sorted(data.glob("rollout-*.bin"), key=lambda p: int(p.stem.split("-")[1])):
        r = read_rollout(str(f))
        lab = json.loads((data / f"labels-{f.stem.split('-')[1]}.json").read_text(encoding="utf-8"))
        cls = np.array([[-1 if c is None else c for c in g] for g in lab["classes"]])
        traj = r["traj"].astype(np.int64)
        y = cls[traj // 2, traj % 2]
        fx, v = features(model, r)
        keep = torch.from_numpy(y >= 0)
        with torch.no_grad():
            P.append(torch.softmax(head(fx[keep].cuda()), -1).cpu())
        Y.append(torch.from_numpy(y)[keep]); V.append(v[keep])
    if not P:
        return [f"calib {a.name}: no rollouts (already read and deleted?)"]
    P, Y, V = torch.cat(P), torch.cat(Y), torch.cat(V)
    L, ok = [], True
    for c, name in enumerate(CLASSES):
        p, hit = P[:, c], (Y == c).float()
        ece = 0.0
        for b in range(10):
            m = (p >= b / 10) & (p < (b + 1) / 10 if b < 9 else p <= 1.0)
            if m.sum():
                ece += abs(float(p[m].mean() - hit[m].mean())) * float(m.float().mean())
        good = abs(float(p.mean() - hit.mean())) <= 0.02 and ece <= 0.03
        ok &= good
        L.append(f"calib {a.name} class {name}: frequency {float(hit.mean()):.4f} mean predicted {float(p.mean()):.4f} calibration error {ece:.4f} "
                 f"{'ok' if good else 'NOT CALIBRATED'}")
    pts, quiet = P @ torch.tensor(OWN), P[:, 1:4].sum(1) < 0.2
    corr = float(np.corrcoef(pts[quiet].numpy(), V[quiet].numpy())[0, 1]) if int(quiet.sum()) > 10 else float("nan")
    L.append(f"calib {a.name} points (diagnosis): own points against this trunk's scalar value where P(time ending) < 0.2: rows {int(quiet.sum())} "
             f"correlation {corr:.4f}")
    L.append(f"calib {a.name} gate (V4's, per class: |mean predicted - frequency| <= 0.02, calibration error <= 0.03; rows {len(Y)}): "
             f"{'PASS' if ok else 'FAIL: this arm-stage targets are flagged'}")
    for f in data.glob("rollout-*.bin"):
        f.unlink()
    return L


def features(model, r: dict, device: str = "cuda", bs: int = 2048):
    """The value MLP's hidden layer and the scalar value for every recorded row."""
    from rl.remote import trim_inputs
    from rl.train import TOKEN_FIELDS
    T = r["header"]["T"]
    cols = [r[k].reshape(T, -1) if k != "obs.nCand" else r[k] for k in TOKEN_FIELDS]
    got = {}
    h = model.value[2].register_forward_hook(lambda m, i, o: got.__setitem__("f", o))
    F, V = [], []
    try:
        with torch.no_grad():
            for c in range(0, T, bs):
                inp = trim_inputs([torch.from_numpy(x[c:c + bs]).to(device) for x in cols], model)
                _, v = model(*inp)
                assert got["f"].shape == (len(v), 256), got["f"].shape
                F.append(got["f"].float().cpu()); V.append(v.float().cpu())
    finally:
        h.remove()
    return torch.cat(F), torch.cat(V)


def fit(a) -> None:
    from rl import limits
    from rl.gpu_matrix import load_policy
    from rl.rollouts import read_rollout
    limits.apply("cuda", 0)
    model, _ = load_policy(f"{BASE}/model_it00199.pt", "cuda")
    X, V, Y, G, R = [], [], [], [], []
    for w, f in enumerate(sorted((OUT / "data").glob("rollout-*.bin"), key=lambda p: int(p.stem.split("-")[1]))):
        r = read_rollout(str(f))
        lab = json.loads((OUT / "data" / f"labels-{f.stem.split('-')[1]}.json").read_text(encoding="utf-8"))
        cls = np.array([[-1 if c is None else c for c in g] for g in lab["classes"]])
        traj = r["traj"].astype(np.int64)
        y = cls[traj // 2, traj % 2]
        fx, v = features(model, r)
        keep = torch.from_numpy(y >= 0)
        X.append(fx[keep]); V.append(v[keep]); Y.append(torch.from_numpy(y)[keep])
        G.append(torch.from_numpy(np.array(lab["seeds"])[traj // 2])[keep])
        # the row's own final reward, as a check on the labels: the last row of each trajectory holds it
        last = np.zeros(len(traj)); order = np.argsort(traj, kind="stable")
        ends = np.r_[np.flatnonzero(np.diff(traj[order])), len(traj) - 1]
        starts = np.r_[0, ends[:-1] + 1]
        for s, e in zip(starts, ends):
            last[order[s:e + 1]] = r["reward"][order[e]]
        R.append(torch.from_numpy(last)[keep])
    X, V, Y, G, R = (torch.cat(z) for z in (X, V, Y, G, R))
    own, other = torch.tensor(OWN), torch.tensor(OTHER)
    label_ok = float(((own[Y] - R.float()).abs() < 1e-4).float().mean())     # deck-out wins pay deckoutWin = 1 here
    # by game (a game's rows share its outcome): 7 in 10 games train, 1 in 10 picks the L2 weight, 2 in 10 are held out for the checks
    part = torch.from_numpy(np.array([int(hashlib.sha256(str(int(g)).encode()).hexdigest(), 16) % 10 for g in G]))
    train, val, held = part < 7, part == 7, part > 7
    Xt, Yt, Xv, Yv, Xh, Yh = X[train].cuda(), Y[train].cuda(), X[val].cuda(), Y[val].cuda(), X[held].cuda(), Y[held].cuda()
    ce = torch.nn.functional.cross_entropy

    def solve(l2):
        head = torch.nn.Linear(256, len(CLASSES)).cuda()
        torch.nn.init.zeros_(head.weight); torch.nn.init.zeros_(head.bias)
        opt = torch.optim.LBFGS(head.parameters(), max_iter=a.steps, history_size=20, line_search_fn="strong_wolfe")   # convex: to the optimum

        def closure():
            opt.zero_grad()
            loss = ce(head(Xt), Yt) + l2 * head.weight.pow(2).sum()
            loss.backward()
            return loss
        opt.step(closure)
        with torch.no_grad():
            return head, float(ce(head(Xv), Yv))
    tried = {l2: solve(l2) for l2 in (0.0, 1e-5, 1e-4, 1e-3, 1e-2, 1e-1)}
    l2 = min(tried, key=lambda q: tried[q][1])
    head = tried[l2][0]
    with torch.no_grad():
        ph = torch.softmax(head(Xh), -1).cpu()
        nll_t, nll_h = float(ce(head(Xt), Yt)), float(ce(head(Xh), Yh))
    yh, vh, rh = Y[held], V[held], R[held].float()
    prior = torch.bincount(Y[train], minlength=5).float() / train.sum()
    nll_prior = float(-(torch.log(prior)[yh]).mean())
    L = [f"fit: rows {len(Y)} (train {int(train.sum())}, validation {int(val.sum())}, held-out {int(held.sum())}) games {len(set(G.tolist()))} "
         f"(held-out {len(set(G[held].tolist()))}) labels agree with the recorded reward {label_ok:.4f} | L2 by validation NLL: "
         + " ".join(f"{q:g}: {v[1]:.4f}" for q, v in tried.items()) + f" -> {l2:g} | NLL train {nll_t:.4f} held-out {nll_h:.4f} class-prior {nll_prior:.4f}"]
    ok = True
    for c, name in enumerate(CLASSES):
        p, hit = ph[:, c], (yh == c).float()
        ece, worst = 0.0, 0.0
        for b in range(10):
            m = (p >= b / 10) & (p < (b + 1) / 10 if b < 9 else p <= 1.0)
            if m.sum() == 0:
                continue
            gap = abs(float(p[m].mean() - hit[m].mean()))
            ece += gap * float(m.float().mean())
            if m.sum() >= 200:
                worst = max(worst, gap)
        good = abs(float(p.mean() - hit.mean())) <= 0.02 and ece <= 0.03
        ok &= good
        L.append(f"fit class {name}: held-out frequency {float(hit.mean()):.4f} mean predicted {float(p.mean()):.4f} calibration error {ece:.4f} "
                 f"largest gap in a bin of 200+ rows {worst:.4f} {'ok' if good else 'NOT CALIBRATED'}")
    pts, oth = ph @ own, ph @ other
    quiet = ph[:, 1:4].sum(1) < 0.2                     # rows where a time ending is unlikely
    corr = float(np.corrcoef(pts[quiet].numpy(), vh[quiet].numpy())[0, 1]) if int(quiet.sum()) > 10 else float("nan")
    L.append(f"fit points: own points against the pilot's scalar value where P(time ending) < 0.2: rows {int(quiet.sum())} correlation {corr:.4f} "
             f"mean abs difference {float((pts[quiet] - vh[quiet]).abs().mean()):.4f} {'ok' if corr >= 0.8 else 'LOW'}")
    L.append(f"fit points: squared error against the row's own final reward, held-out: head {float(((pts - rh) ** 2).mean()):.4f} scalar value {float(((vh - rh) ** 2).mean()):.4f}")
    L.append(f"fit sides: mean own points {float(pts.mean()):+.4f}, mean other seat's points {float(oth.mean()):+.4f}, their sum {float((pts + oth).mean()):+.4f} "
             f"(0 if zero-sum; -2/3 x P(time ending) here); realized mean own reward {float(rh.mean()):+.4f}; P(time classes) {float(ph[:, 1:4].sum(1).mean()):.4f}")
    ok = ok and corr >= 0.8
    L.append(f"fit gate (calibrated by class and points match the scalar value): {'PASS' if ok else 'FAIL'}")
    torch.save({"head": {k: v.cpu() for k, v in head.state_dict().items()}, "classes": CLASSES, "pilot": f"{BASE}/model_it00199.pt"}, OUT / "head.pt")
    emit(L, OUT / "fit.txt")
    sys.exit(0 if ok else 3)


def h2h(a) -> None:
    """Each list against itself: the seat-leaf search (the pilot with the head, slot 1) against the search as it is (slot 0)."""
    from rl import limits
    from rl.gpu_matrix import canon_of, chain_of, history_of, jobs_for, load_policy, shards_for
    from rl.remote import RemotePool
    from rl.swap_bench import hold
    out = ROOT / a.out
    if out.exists():
        return print(f"{out.name}: already complete")
    Ls = json.loads((ROOT / "runs/baseline/lists-4T4E/lists.json").read_text(encoding="utf-8"))
    workers = limits.cap_workers(a.workers)
    limits.apply("cuda", workers)
    base, _ = load_policy(f"{BASE}/model_it00199.pt", "cuda")
    models = {0: base, 1: wrap(base, "runs/V4/head.pt")}
    hold(lambda s: print(s, flush=True))
    rp = RemotePool(workers)
    rp.pace = 0.25
    n, t0 = len(Ls), time.time()
    try:
        decks = [{"name": d["name"] + " (as is)", "cards": d["cards"]} for d in Ls] + [{"name": d["name"] + " (seat leaf)", "cards": d["cards"]} for d in Ls]
        jobs = jobs_for(2 * n, a.games, a.game_seed, pairs=[(n + k, k) for k in range(n)])
        for j in jobs:
            j["search"] = True
        replies = []
        for r, shards in enumerate(shards_for(jobs, workers)):
            msgs = [{"cmd": "games", "encoding": "tokens", "decks": decks, "jobs": s, "greedy": True, "concurrency": 64, "valueAtTurn": 0,
                     "history": history_of(models), "chain": chain_of(models), "canon": canon_of(models), "roundTurns": CLOCK,
                     "slots": [0] * n + [1] * n,
                     "judgeSearch": {**SEARCH, "bySlot": {"1": {"leaf": "seat"}}, "seed": (a.game_seed * 7919 + r) * 64 + w}}
                    for w, s in enumerate(shards)]
            replies += rp.collect(msgs, models, "cuda")
    finally:
        rp.close()
    res = [{"list": x["j"], "iSeat": x["iSeat"], "winner": x["winner"], "seed": x["seed"], "ending": x.get("ending"), "error": bool(x.get("error"))}
           for rep in replies for x in rep["results"]]
    out.write_text(json.dumps({"game_seed": a.game_seed, "games_a_pair": a.games, "seconds": round(time.time() - t0, 1), "results": res}), encoding="utf-8")
    print(time.strftime("%Y-%m-%d %H:%M:%S ") + f"{out.stem}: {len(res)} games, {sum(x['error'] for x in res)} errors, {time.time() - t0:.0f} s", flush=True)


def read_h2h(paths: list) -> list:
    L, per = [], []
    for p in paths:
        d = json.loads((ROOT / p).read_text(encoding="utf-8"))
        r = d["results"]
        by = {}
        for x in r:
            c = by.setdefault(x["list"], [0, 0, 0])
            c[0] += x["winner"] == x["iSeat"]; c[1] += x["winner"] in (1, 2); c[2] += 1
        share = np.array([w / max(dec, 1) for w, dec, _ in by.values()])
        per.append(float(share.mean()))
        L.append(f"{Path(p).stem}: games {len(r)} errors {sum(x['error'] for x in r)} seconds {d['seconds']} | seat leaf's share of decisive games, mean over lists "
                 f"{share.mean():.4f} (SE over lists {share.std(ddof=1) / np.sqrt(len(share)):.4f}; decisive {sum(v[1] for v in by.values())}) "
                 f"time ends {np.mean([x['ending'] == 'time' for x in r]):.4f}")
    if len(per) > 1:
        L.append(f"h2h gate: seat leaf against as-is, mean of {len(per)} deal seeds {np.mean(per):.4f} (seeds {' '.join(f'{x:.4f}' for x in per)}) "
                 f"{'PASS (>= 0.5)' if np.mean(per) >= 0.5 else 'FAIL (< 0.5)'}")
    return L


def read(seeds: list) -> list:
    """The three leaves at each deal seed (cells runs/V4/<arm>-s<seed>.json, rl.swap_bench's), then paired differences per seed."""
    from rl.swap_bench import load, stats
    arms = ("asis", "minus", "seat")
    L, D = [], {}
    for s in seeds:
        S, cells = {}, {}
        for arm in arms:
            p = f"runs/V4/{arm}-s{s}.json"
            if not (ROOT / p).exists():
                continue
            cells[arm] = load(p)
            S[arm] = st = stats(cells[arm])
            se = cells[arm].get("search_stats") or {}
            n = max(se.get("searches", 0), 1)
            L.append(f"s{s} {arm}: games {st['games']} errors {st['errors']} seconds {cells[arm]['seconds']} | ends time {st['time']:.4f} prizes {st['prizes']:.4f} "
                     f"deck-out {st['deck-out']:.4f} no-pokemon {st['no-pokemon']:.4f} | M_minus {st.get('M_minus', float('nan')):.4f} M_plus {st.get('M_plus', float('nan')):.4f} | "
                     f"searched {se.get('searches', 0):.0f} moved off the policy's best {se.get('changed', 0) / n:.4f} options a decision {se.get('cands', 0) / n:.2f} "
                     f"(9+ {se.get('opt9', 0) / n:.3f}, 13+ {se.get('opt13', 0) / n:.3f}, 17+ {se.get('opt17', 0) / n:.3f}) capped {se.get('capped', 0):.0f} of {se.get('lines', 0):.0f} lines"
                     + (f" | 'minus' would choose another move at {se.get('leafDiffer', 0) / max(se.get('leafBoth', 0), 1):.4f} of {se.get('leafBoth', 0):.0f}" if arm == "seat" else ""))
        for x, y in (("seat", "minus"), ("minus", "asis"), ("seat", "asis")):
            if x in S and y in S:
                key = lambda g: (g["list"], g["dir"], g["v"], g["seed"], g["iSeat"])
                A, B = ({key(g): g for g in cells[z]["results"]} for z in (x, y))
                both = sorted(set(A) & set(B))
                dt = np.array([(A[k]["ending"] == "time") - (B[k]["ending"] == "time") for k in both], float)
                d = {"time": float(dt.mean()), "time_se": float(dt.std(ddof=1) / np.sqrt(len(dt))),
                     "M_minus": S[x].get("M_minus", np.nan) - S[y].get("M_minus", np.nan), "M_plus": S[x].get("M_plus", np.nan) - S[y].get("M_plus", np.nan)}
                D.setdefault((x, y), []).append(d)
                L.append(f"s{s} {x} minus {y}, same deals ({len(both)} games): time-ending share {d['time']:+.4f} (paired SE {d['time_se']:.4f}) "
                         f"M_minus {d['M_minus']:+.4f} M_plus {d['M_plus']:+.4f}")
    for (x, y), ds in D.items():
        if len(ds) < 2:
            continue
        for q in ("time", "M_minus", "M_plus"):
            v = np.array([d[q] for d in ds])
            se = v.std(ddof=1) / np.sqrt(len(v))
            same = bool((v > 0).all() or (v < 0).all())
            L.append(f"{x} minus {y}, {q} over {len(v)} deal seeds: mean {v.mean():+.4f} SE {se:.4f} (the seeds' spread) per seed {' '.join(f'{z:+.4f}' for z in v)} "
                     f"| {'beyond 2 SE, same sign at every seed' if abs(v.mean()) > 2 * se and same else 'within 2 SE or mixed signs'}")
    return L


def emit(L: list, to: Path = None) -> None:
    L = L + ["checksum " + hashlib.sha256("\n".join(L).encode()).hexdigest()[:12] + f" ({len(L)} lines)"]
    for l in L:
        print(l, flush=True)
    if to:
        to.write_text("\n".join(L) + "\n", encoding="utf-8")


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--collect", action="store_true")
    ap.add_argument("--fit", action="store_true")
    ap.add_argument("--h2h", action="store_true")
    ap.add_argument("--read", nargs="+", help="deal seeds of the three-leaf cells")
    ap.add_argument("--read-h2h", nargs="+")
    ap.add_argument("--out")
    ap.add_argument("--game-seed", type=int, default=6001)
    ap.add_argument("--games", type=int, default=3200, help="collect: games recorded; h2h: deals a list (even)")
    ap.add_argument("--steps", type=int, default=500, help="fit: the most L-BFGS iterations (full batch)")
    ap.add_argument("--workers", type=int, default=14)
    ap.add_argument("--calib", help="plan row P7: a trained checkpoint whose trunk V4's head is read on (its own fresh games)")
    ap.add_argument("--calib-dir", default="runs/P7/calib")
    ap.add_argument("--name", default="pilot")
    a = ap.parse_args(argv)
    OUT.mkdir(parents=True, exist_ok=True)
    if a.calib:
        emit(calib(a))
    elif a.collect:
        collect(a)
    elif a.fit:
        fit(a)
    elif a.h2h:
        h2h(a)
    elif a.read:
        emit(read(a.read))
    elif a.read_h2h:
        emit(read_h2h(a.read_h2h))


if __name__ == "__main__":
    main()

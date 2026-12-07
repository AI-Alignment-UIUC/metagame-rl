"""Plan row T2 (design section T; approved with one change, A214 addendum 2; evaluation only): does the player's value
rank the cards a deck lacks like their real in-prices?

2,000 of D6's stored base-deck games of loop deck 74 (the first 1,000 blocks of its r 1 cells at both deal seeds) are
replayed from their seeds with the same greedy pilot (C49-sd, clock 20-45, D0's field less deck 74), the model served
with V4's head reading the mover's expected score (rl/outcome_head.py, second="score"); the actions are the pilot's own,
so the games repeat (checked against the stored results). At each of the base seat's turn-start draws
(env/tools/value_probe_worker.js) each scored card c is tried in place of the drawn card, in hand and in the decklist, on
an exact copy of the game, and the signal is the mean over draw events of value(copy with c) minus value(unchanged
copy). Scored: D6's 24 candidates (the row's test, against D6's in-prices pooled over its six arm-seeds) and the deck's own
25 card names (a positive control, diagnosis only: against D6's out-prices and D2's early-draw effects).

  .venv/Scripts/python -m rl.value_probe --run
  .venv/Scripts/python -m rl.value_probe --read
"""
import argparse
import collections
import glob
import json
import math
import os
import time
from pathlib import Path

import numpy as np

from rl.outcome_head import emit
from rl.price_bench import fit

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "runs" / "T2"
PILOT = "runs/baseline/C49-sd/model_it00199.pt"
HEAD = "runs/V4/head.pt"
CLOCK = [20, 45]
CELLS = ("r1-s1", "r1-s2")
BLOCKS = 1000                                            # the first blocks of each cell: 2,000 games
BOOT = 1000
WORKER = "env/tools/value_probe_worker.js"


def scored(spec: dict) -> list:
    """D6's 24 candidates first, then the deck's own card names not among them."""
    own = sorted(set(spec["base"]))
    return list(spec["cands"]) + [c for c in own if c not in spec["cands"]]


def run(a) -> None:
    global OUT, BLOCKS
    OUT, BLOCKS = ROOT / a.out_dir, a.blocks
    from rl import limits
    from rl.gpu_matrix import GpuMatrix, load_policy
    from rl.outcome_head import wrap
    from rl.remote import RemotePool
    from rl.swap_bench import hold
    spec = json.loads((ROOT / "runs/D6/spec.json").read_text(encoding="utf-8"))
    F = len(spec["field"])
    S = scored(spec)
    OUT.mkdir(parents=True, exist_ok=True)
    decks = spec["field"] + [{"name": "probe:loop deck 74", "cards": spec["base"]}]
    workers = limits.cap_workers(a.workers)
    limits.apply("cuda", workers)
    model = wrap(load_policy(PILOT, "cuda")[0], HEAD, second="score")
    hold(print)
    t0 = time.time()
    games, rows = 0, []
    for stem in CELLS:
        cell = json.loads((ROOT / f"runs/D6/{stem}.json").read_text(encoding="utf-8"))
        trace = str(OUT / f"trace-{stem}")
        for f in glob.glob(f"{trace}-*.jsonl"):
            os.remove(f)
        os.environ["PROBE_TRACE"] = trace
        os.environ["PROBE_CANDS"] = json.dumps(S)
        rp = RemotePool(workers, script=WORKER)
        rp.pace = 0.25
        try:
            gm = GpuMatrix.attach(model, rp, workers, device="cuda")
            # the blocks' base games: field deck b % F, seat 1 + (b // F) % 2, seed game_seed * 1000003 + b (rl/price_bench.py)
            jobs = [{"i": F, "j": b % F, "iSeat": 1 + (b // F) % 2, "seed": cell["game_seed"] * 1000003 + b} for b in range(BLOCKS)]
            from rl.gpu_matrix import canon_of, chain_of, history_of, shards_for
            models = {0: model}
            replies = []
            for shards in shards_for(jobs, workers, keyed=True):
                msgs = [{"cmd": "games", "encoding": "tokens", "decks": decks, "jobs": s, "greedy": True, "concurrency": 64, "valueAtTurn": 0,
                         "history": history_of(models), "chain": chain_of(models), "canon": canon_of(models), "roundTurns": CLOCK} for s in shards]
                replies += rp.collect(msgs, models, "cuda")
        finally:
            rp.close()
            for k in ("PROBE_TRACE", "PROBE_CANDS"):
                os.environ.pop(k, None)
        res = {x["seed"]: x for rep in replies for x in rep["results"]}
        T = {}
        for f in glob.glob(f"{trace}-*.jsonl"):
            for line in open(f, encoding="utf-8"):
                t = json.loads(line)
                T[t["seed"]] = t
        for b in range(BLOCKS):
            seed = cell["game_seed"] * 1000003 + b
            r, seat = res.get(seed), 1 + (b // F) % 2
            rows.append({"cell": stem, "b": b, "seed": seed, "stored": cell["y"][b][0],
                         "replayed": None if r is None else (1.0 if r["winner"] == seat else 0.0 if r["winner"] in (1, 2) else 0.5),
                         "error": bool(r and r.get("error")), "trace": T.get(seed)})
        games += len(jobs)
    (OUT / "probe.json").write_text(json.dumps({"scored": S, "n24": len(spec["cands"]), "seconds": round(time.time() - t0, 1), "rows": rows}), encoding="utf-8")
    print(f"T2 replay: {games} games in {time.time() - t0:.0f} s")


def spearman(a, b) -> float:
    ra, rb = np.argsort(np.argsort(a)), np.argsort(np.argsort(b))
    return float(np.corrcoef(ra, rb)[0, 1])


def read() -> list:
    from math import comb
    global OUT, BLOCKS
    OUT, BLOCKS = ROOT / A.out_dir, A.blocks
    spec = json.loads((ROOT / "runs/D6/spec.json").read_text(encoding="utf-8"))
    P = json.loads((OUT / "probe.json").read_text(encoding="utf-8"))
    S, n24, rows = P["scored"], P["n24"], P["rows"]
    K = len(spec["cands"])
    match = sum(r["replayed"] == r["stored"] for r in rows if r["replayed"] is not None and r["stored"] is not None)
    known = sum(r["replayed"] is not None and r["stored"] is not None for r in rows)
    traced = [r for r in rows if r["trace"]]
    ev = [e for r in traced for e in r["trace"]["events"] if e["base"] is not None]
    skipped = sum(r["trace"]["skipped"] for r in traced)
    L = [f"T2 replay: {len(rows)} base-deck games of loop deck 74 (D6 cells {' '.join(CELLS)}, the first {BLOCKS} blocks each), {P['seconds']} s; replayed result equals the stored one in "
         f"{match} of {known} ({match / max(known, 1):.4f}); games with a trace {len(traced)}; draw events valued {len(ev)} ({len(ev) / max(len(traced), 1):.1f} a game), skipped {skipped}; "
         f"games with an error {sum(r['error'] for r in rows)}"]
    # the signal per scored card, a mean over events, and its bootstrap over games
    per_game = []                                        # per game: sums and counts per card
    for r in traced:
        s, n = np.zeros(len(S)), np.zeros(len(S))
        for e in r["trace"]["events"]:
            if e["base"] is None:
                continue
            for j, x in enumerate(e["d"]):
                if x is not None:
                    s[j] += x
                    n[j] += 1
        per_game.append((s, n))
    Sg, Ng = np.array([p[0] for p in per_game]), np.array([p[1] for p in per_game])
    sig = Sg.sum(0) / np.maximum(Ng.sum(0), 1)
    # reference: D6's in-prices pooled over its six arm-seeds by inverse variance; the ceiling: seed 1 against seed 2
    est = {}
    for r_ in (1, 5, 10):
        for s_ in (1, 2):
            c = json.loads((ROOT / f"runs/D6/r{r_}-s{s_}.json").read_text(encoding="utf-8"))
            Fx = fit(spec, [c])
            se = np.sqrt(np.diag(Fx["V"]))
            est[(r_, s_)] = (Fx["theta"], se, Fx)
    def pool(keys, idx):
        w = np.array([1 / est[k][1][idx] ** 2 for k in keys])
        m = np.array([est[k][0][idx] for k in keys])
        return (w * m).sum(0) / w.sum(0), 1 / np.sqrt(w.sum(0))
    keys = list(est)
    ref, ref_se = pool(keys, slice(0, K))
    r1, _ = pool([k for k in keys if k[1] == 1], slice(0, K))
    r2, _ = pool([k for k in keys if k[1] == 2], slice(0, K))
    rho = spearman(sig[:K], ref)
    rng = np.random.default_rng(0)
    boot = []
    for _ in range(BOOT):
        w = rng.multinomial(len(per_game), np.full(len(per_game), 1 / len(per_game)))
        sb = (Sg * w[:, None]).sum(0) / np.maximum((Ng * w[:, None]).sum(0), 1)
        boot.append(spearman(sb[:K], ref))
    lo, hi = np.percentile(boot, [2.5, 97.5])
    pos = [spec["cands"][i] for i in range(K) if ref[i] > 2 * ref_se[i]]
    top5 = [spec["cands"][i] for i in np.argsort(-sig[:K])[:5]]
    hit = len(set(top5) & set(pos))
    chance = sum(comb(len(pos), h) * comb(K - len(pos), 5 - h) for h in range(2, min(len(pos), 5) + 1)) / comb(K, 5) if len(pos) >= 2 else float("nan")
    order = np.argsort(-ref)
    L.append("the 24 candidates, signal (mean value gain over draw events) | D6's in-price pooled (SE): " + "; ".join(
        f"{spec['cands'][i]} {sig[i]:+.5f} | {ref[i]:+.4f} ({ref_se[i]:.4f})" for i in order))
    L.append(f"rank correlation over the {K} candidates: rho {rho:+.3f}, bootstrap 95% interval over games {lo:+.3f} to {hi:+.3f} ({BOOT} resamples) | D6's own ceiling (seed 1 against seed 2) "
             f"{spearman(r1, r2):+.3f} | Pearson {np.corrcoef(sig[:K], ref)[0, 1]:+.3f}")
    L.append(f"the signal's top 5: {', '.join(top5)} | D6's cards above 0 by 2 SE: {', '.join(pos) or 'none'} | overlap {hit} (chance of 2 or more: {chance:.3f})")
    band = ("R-proposes" if lo > 0.4 and hit >= 2 else "R-no-rank" if hi < 0.3 or hit == 0 else "underpowered with 24 cards: no claim (re-read against D7's whole-pool reference)")
    L.append(f"T2 band: rho's interval above 0.4 {lo > 0.4}, the top 5 holds at least 2 of D6's positive cards {hit >= 2} | below 0.3 {hi < 0.3}, none {hit == 0} | reads: {band}")
    # the positive control, diagnosis only: the deck's own card names against D6's out-prices and D2's early-draw effects
    own = sorted(set(spec["base"]))
    oi = [S.index(c) for c in own]
    oref = []
    for c in own:
        idx = K + est[keys[0]][2]["names"].index(c)
        oref.append(idx)
    oref_m, _ = pool(keys, np.array(oref))
    L.append(f"positive control (no band), the deck's own {len(own)} card names: rho with D6's out-prices {spearman(sig[oi], oref_m):+.3f}" + early_line(own, sig[oi]))
    return L


def early_line(own: list, s: np.ndarray) -> str:
    """Against D2's early-draw effects, if D2's games are on file (rl/early_draw.py)."""
    try:
        from rl.early_draw import early_fit
        D = json.loads((ROOT / "runs/D2/early.json").read_text(encoding="utf-8"))
        spec = json.loads((ROOT / "runs/D6/spec.json").read_text(encoding="utf-8"))
        n = np.array([spec["base"].count(c) for c in own])
        d, _, _, _, _ = early_fit(D["games"], own, n)
        return f"; with D2's early-draw effects {spearman(s, d):+.3f}"
    except FileNotFoundError:
        return "; D2's early-draw effects not on file"


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", action="store_true")
    ap.add_argument("--read", action="store_true")
    ap.add_argument("--workers", type=int, default=14)
    ap.add_argument("--blocks", type=int, default=BLOCKS, help="the first blocks of each cell (a smoke run uses fewer)")
    ap.add_argument("--out-dir", default="runs/T2")
    a = ap.parse_args(argv)
    global A
    A = a
    if a.run:
        run(a)
    if a.read:
        emit(read())


if __name__ == "__main__":
    main()

"""Plan row T1, the value arm (design T.3, T.5 step 2; A214 addendum 2; evaluation only): D6's r 10 cells' first 3,750
blocks (all 8 games) replayed from their seeds by the same greedy pilot with chance corrections from the frozen value
(env/tools/chance_worker.js: the opening as one node, then every later draw of either seat, K = 2 alternatives each, on
their own Rng), and D6's fit on the result minus the game's summed correction, beside the raw fit on the same games.
The checks before any SE is read: the replay matches the stored results in at least 0.999 of games, and the
corrections' mean is within 2 SE of 0. The compute ratio is wall time a game at 14 workers against D6's own cells.

  .venv/Scripts/python -m rl.luck_value --run r10-s1 [--blocks 50]      (runs/T1/value-r10-s1.json)
  .venv/Scripts/python -m rl.luck_value --read
"""
import argparse
import glob
import json
import math
import os
import time

import numpy as np

from rl.luck_bench import BLOCK, BLOCKS, BOOT, CELLS, NAMED, OUT, PLACEBO, ROOT, block_gain, decks_of, solve
from rl.outcome_head import emit

WORKER = "env/tools/chance_worker.js"


def run(stem: str, blocks: int, workers: int = 14, chunk: int = 400, out_name: str = None, plain: bool = False) -> None:
    """Timed as D6 timed its cells (rl/price_bench.py): one pool for the run, each chunk from its deck building to its
    results. After the first chunk the compute ratio against D6's cell is printed, and over 4 the arm stops there (the
    record's stop rule, applied as soon as the rate is measured). plain: the stock worker, no corrections (timing only)."""
    from rl import limits
    from rl.block_bench import CLOCK, PILOT
    from rl.gpu_matrix import canon_of, chain_of, history_of, load_policy, shards_for
    from rl.outcome_head import wrap
    from rl.remote import RemotePool
    from rl.swap_bench import hold
    spec = json.loads((ROOT / "runs/D6/spec.json").read_text(encoding="utf-8"))
    cell = json.loads((ROOT / f"runs/D6/{stem}.json").read_text(encoding="utf-8"))
    raw = cell["seconds"] / cell["games"]
    out = OUT / (out_name or f"value-{stem}.json")
    res = json.loads(out.read_text(encoding="utf-8")) if out.exists() else {"stem": stem, "blocks": blocks, "done": 0, "games": [], "seconds": 0.0,
                                                                            "workers": workers, "worker": "env/remote_worker.js" if plain else WORKER}
    if res["done"] >= blocks or res.get("stopped"):
        return print(f"{out.stem}: already complete" if not res.get("stopped") else f"{out.stem}: stopped ({res['stopped']})")
    field = spec["field"]
    workers = limits.cap_workers(workers)
    limits.apply("cuda", workers)
    model = wrap(load_policy(PILOT, "cuda")[0], "runs/V4/head.pt", second="score")
    models = {0: model}
    gen = list(decks_of(spec, cell))[:blocks]
    trace = str(OUT / f"trace-{out.stem}")
    for fpath in glob.glob(f"{trace}-*.jsonl"):
        os.remove(fpath)
    if not plain:
        os.environ["CHANCE_TRACE"] = trace
    rp = RemotePool(workers, script="env/remote_worker.js" if plain else WORKER)
    rp.pace = 0.25
    try:
        while res["done"] < blocks:
            hold(print)
            t0 = time.time()
            b0, b1 = res["done"], min(res["done"] + chunk, blocks)
            decks, jobs, where = list(field), [], {}
            for b, ds, (f, seat, seed), y in gen[b0:b1]:
                for q, d in enumerate(ds):
                    i = len(decks)
                    decks.append({"name": f"probe:b{b}.{q}", "cards": d})
                    jobs.append({"i": i, "j": f, "iSeat": seat, "seed": seed})
                    where[i] = (b, q, y[q])
            replies = []
            for shards in shards_for(jobs, workers, keyed=True):
                msgs = [{"cmd": "games", "encoding": "tokens", "decks": decks, "jobs": s, "greedy": True, "concurrency": 64, "valueAtTurn": 0,
                         "history": history_of(models), "chain": chain_of(models), "canon": canon_of(models), "roundTurns": CLOCK} for s in shards]
                replies += rp.collect(msgs, models, "cuda")
            T = {}
            for fpath in glob.glob(f"{trace}-*.jsonl"):           # every game of the chunk is written before its worker replies
                for line in open(fpath, encoding="utf-8"):
                    t = json.loads(line)
                    T[(t["seed"], t["names"][0], t["names"][1])] = t
                os.remove(fpath)
            for r in (x for rep in replies for x in rep["results"]):
                b, q, ystored = where[r["i"]]
                n1, n2 = (decks[r["i"]]["name"], decks[r["j"]]["name"]) if r["iSeat"] == 1 else (decks[r["j"]]["name"], decks[r["i"]]["name"])
                tr = T.get((r["seed"], n1, n2))
                yr = 1.0 if r["winner"] == r["iSeat"] else 0.0 if r["winner"] in (1, 2) else 0.5
                res["games"].append({"b": b, "q": q, "stored": ystored, "replayed": yr, "error": bool(r.get("error")),
                                     "corr": tr["sum"] if tr else None, "opening": tr["opening"] if tr else None, "draws": len(tr["draws"]) if tr else None,
                                     "incomplete": tr["incomplete"] if tr else None, "skips": tr["skips"] if tr else None})
            res["seconds"] = round(res["seconds"] + time.time() - t0, 1)
            res["done"] = b1
            g = res["games"]
            ratio = res["seconds"] / len(g) / raw
            if b0 == 0 and not plain and ratio > 4:
                res["stopped"] = f"STOP RULE: the compute ratio {ratio:.2f} exceeds 4 after the first {b1} blocks"
            out.write_text(json.dumps(res), encoding="utf-8")
            print(time.strftime("%Y-%m-%d %H:%M:%S ") + f"{out.stem}: blocks {b1} of {blocks}, {len(g)} games, replay matches {sum(x['replayed'] == x['stored'] for x in g)}, "
                  f"untraced {sum(x['corr'] is None for x in g)}, incomplete nodes {sum((x['incomplete'] or 0) for x in g)}, errors {sum(x['error'] for x in g)}, "
                  f"{res['seconds']:.0f} s ({res['seconds'] / len(g) * 1000:.1f} ms a game; D6's cell {raw * 1000:.1f} ms; ratio {ratio:.2f})", flush=True)
            if res.get("stopped"):
                print(res["stopped"], flush=True)
                break
    finally:
        rp.close()
        os.environ.pop("CHANCE_TRACE", None)


def design_from(spec: dict, cell: dict):
    """D6's design (no covariates) on the chosen blocks."""
    base, cands = spec["base"], spec["cands"]
    names = sorted(set(base))
    K, J = len(cands), len(names)
    jx = {n: K + i for i, n in enumerate(names)}
    rows = []
    for sw in cell["sw"]:
        X = np.zeros((BLOCK, K + J))
        for q, s in enumerate(sw, start=1):
            for slot, c in s:
                X[q, c] += 1
                X[q, jx[base[slot]]] -= 1
        rows.append(X)
    X, y = np.array(rows), np.array(cell["y"], float)
    G = len(X)
    P = np.random.default_rng(12345).random((G, BLOCK, PLACEBO)) < min(0.5, (BLOCK - 1) / BLOCK * cell["r"] / max(K, 2))
    X = np.concatenate([X, P.astype(float)], axis=2)
    w = np.zeros(X.shape[2])
    w[K:K + J] = [base.count(n) for n in names]
    return X, y, w, K, J, names


def read(files: list = None) -> list:
    spec = json.loads((ROOT / "runs/D6/spec.json").read_text(encoding="utf-8"))
    L = []
    rng = np.random.default_rng(1)
    for stem in CELLS:
        f = OUT / (f"value-{stem}.json" if not files else files[CELLS.index(stem)])
        if not f.exists():
            L.append(f"value arm {stem}: not run")
            continue
        V = json.loads(f.read_text(encoding="utf-8"))
        cell = json.loads((ROOT / f"runs/D6/{stem}.json").read_text(encoding="utf-8"))
        g = V["games"]
        match = sum(x["replayed"] == x["stored"] for x in g) / max(len(g), 1)
        cb = {}
        for x in g:
            if x["corr"] is not None:
                cb.setdefault(x["b"], []).append(x["corr"])
        c = np.array([u for v in cb.values() for u in v], float)
        # the 8 games of a block share a deal (and their openings' alternatives), so the mean's SE is clustered by block
        cse = math.sqrt(sum((sum(v) - len(v) * c.mean()) ** 2 for v in cb.values())) / len(c)
        per_game_raw = cell["seconds"] / max(cell["games"], 1)          # D6's own cell, at the same 14 workers
        ratio_c = (V["seconds"] / max(len(g), 1)) / per_game_raw
        op = np.array([x["opening"] for x in g if x["opening"] is not None], float)
        sk = {k: sum((x["skips"] or {}).get(k, 0) for x in g) for k in ("searched", "ordered", "faceUp", "short")}
        L.append(f"value arm {stem}: {len(g)} games replayed ({V['done']} blocks), replay matches the stored result in {match:.4f} (check: at least 0.999 {match >= 0.999}) | "
                 f"corrections on {len(c)} games: mean {c.mean():+.5f} (SE {cse:.5f}, clustered by block; check: within 2 SE of 0 {abs(c.mean()) <= 2 * cse}), sd "
                 f"{c.std(ddof=1):.4f}; the opening's mean {op.mean():+.5f} (sd {op.std(ddof=1):.4f}, {len(op)} games); draw nodes a game "
                 f"{np.mean([x['draws'] or 0 for x in g]):.1f}; incomplete nodes {sum((x['incomplete'] or 0) for x in g)}; not luck, skipped: {sk['searched']} searches, "
                 f"{sk['ordered']} ordered draws, {sk['faceUp']} face-up Prizes ({sk['short']} short pools) | compute: {V['seconds'] / max(len(g), 1) * 1000:.1f} ms a "
                 f"game against D6's {per_game_raw * 1000:.1f} ms, ratio {ratio_c:.2f}" + (" | STOP RULE: the compute ratio exceeds 4" if ratio_c > 4 else ""))
        if ratio_c > 4 or V.get("stopped"):
            L.append(f"value arm {stem}: stopped by its compute ratio, so no SE is read")
            continue
        if match < 0.999 or abs(c.mean()) > 2 * cse:
            L.append(f"value arm {stem}: a check fails, so no SE is read (design T.5 step 2)")
            continue
        by = {(x["b"], x["q"]): x for x in g}
        ry, cy = {"sw": [], "y": [], "r": cell["r"]}, {"sw": [], "y": [], "r": cell["r"]}
        for b in range(V["done"]):
            xs = [by.get((b, q)) for q in range(BLOCK)]
            if any(x is None or x["corr"] is None for x in xs):
                continue
            ry["sw"].append(cell["sw"][b]); cy["sw"].append(cell["sw"][b])
            ry["y"].append([x["stored"] for x in xs])
            cy["y"].append([x["stored"] - x["corr"] for x in xs])
        Xr, yr, w, K, J, names = design_from(spec, ry)
        _, yc, _, _, _, _ = design_from(spec, cy)
        tr, Vr, ssr, _ = solve(Xr, yr, w)
        tc, Vc, ssc, _ = solve(Xr, yc, w)
        ser, sec = np.sqrt(np.diag(Vr))[:K], np.sqrt(np.diag(Vc))[:K]
        ratio = float(np.nanmedian(sec) / np.nanmedian(ser))
        boots = []
        for _ in range(BOOT):
            wt = rng.multinomial(len(yr), np.full(len(yr), 1 / len(yr))).astype(float)
            a, Va, _, _ = solve(Xr, yr, w, wt)
            cc, Vcc, _, _ = solve(Xr, yc, w, wt)
            boots.append((np.nanmedian(np.sqrt(np.diag(Vcc))[:K]) / np.nanmedian(np.sqrt(np.diag(Va))[:K]), np.nanmean(cc[:K] - a[:K])))
        bt = np.array(boots)
        lo, hi = np.percentile(bt[:, 0], [2.5, 97.5])
        md, mse = float(np.nanmean(tc[:K] - tr[:K])), float(np.std(bt[:, 1], ddof=1))
        eff = ratio * math.sqrt(ratio_c)
        blk = {pr: (block_gain(tr, Vr, spec, names, K, pr), block_gain(tc, Vc, spec, names, K, pr)) for pr in NAMED}
        L.append(f"value arm {stem} ({len(yr)} complete blocks): median in-price SE raw {np.nanmedian(ser):.5f}, corrected {np.nanmedian(sec):.5f} | SE ratio {ratio:.3f} (bootstrap "
                 f"95% {lo:.3f} to {hi:.3f}) | effective ratio (x the square root of the compute ratio {ratio_c:.2f}) {eff:.3f} | mean in-price, corrected minus raw, {md:+.5f} "
                 f"(SE {mse:.5f}; {md / mse:+.2f} SE) | outcome variance removed {1 - ssc / ssr:.4f} | " + " | ".join(
                     f"{pr}'s block raw {gg[0][0]:+.4f} ({gg[0][1]:.4f}), corrected {gg[1][0]:+.4f} ({gg[1][1]:.4f})" for pr, gg in blk.items()))
        L.append(f"value arm {stem}, its band line: effective ratio {eff:.3f} at most 0.8 {eff <= 0.8} | at least 0.95 {eff >= 0.95} | mean in-price within 2 SE of raw's {abs(md) <= 2 * mse}")
    return L


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", nargs="+", help="the D6 cells to replay (r10-s1 r10-s2)")
    ap.add_argument("--blocks", type=int, default=BLOCKS)
    ap.add_argument("--out-name", help="a pilot's file name in runs/T1")
    ap.add_argument("--workers", type=int, default=14)
    ap.add_argument("--plain", action="store_true", help="timing pilot only: the stock worker, no corrections")
    ap.add_argument("--read", action="store_true")
    a = ap.parse_args(argv)
    if a.run:
        for stem in a.run:
            run(stem, a.blocks, a.workers, out_name=a.out_name, plain=a.plain)
    if a.read:
        emit(read())


if __name__ == "__main__":
    main()

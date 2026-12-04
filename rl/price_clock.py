"""The price list at one deck at two fixed clocks, paired (plan row D6b; evaluation only, C49-sd greedy). The sampler, the
blocks and the fit are rl.price_bench's; here every block (the base deck and its 7 variants on one deal) is played twice,
at T 20 and at T 45, so the clocks share deals, blocks and variants and their difference is read by block: the same fit
on the per-game difference of results. Candidates are D6's 24 plus one more copy of each basic Energy the deck plays
(basic Energy is read as a diagnosis; the method names no card type). Reported at both clocks, never used to pick one.

Prices are fixed up to one constant by making the out-prices average zero over the 60 slots (rl.price_bench): the margin
m = the mean in-price of the named cards minus the out-price of a basic Energy does not depend on it; its two parts, each
alone, are relative to the deck's average card.

  .venv/Scripts/python -m rl.price_clock --build
  .venv/Scripts/python -m rl.price_clock --r 5 --game-seed 8341 --blocks 7500 --out runs/D6b/s1.json
  .venv/Scripts/python -m rl.price_clock --read 1 2
"""
import argparse
import json
import math
import sys
import time
from pathlib import Path

import numpy as np

from rl.block_bench import PILOT
from rl.outcome_head import emit
from rl.price_bench import BLOCK, ROOT, combo, fit, legal_fn, variant

OUT = ROOT / "runs" / "D6b"
CLOCKS = (20, 45)
DRAW = ("Bill BS", "Professor Oak BS")                   # the row's split (b), fixed before the run: the two named cards that draw


def build() -> None:
    pool, _ = legal_fn()
    card = {c["fullName"]: c for c in pool.cards}
    spec = json.loads((ROOT / "runs/D6/spec.json").read_text(encoding="utf-8"))
    energy = sorted({c for c in spec["base"] if card[c]["superType"] == 3 and card[c].get("energyType") == 0})
    spec.update({"name": "D6b", "cands": spec["cands"] + energy, "energy": {c: spec["base"].count(c) for c in energy}})
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "spec.json").write_text(json.dumps(spec, indent=1), encoding="utf-8")
    print(f"D6b spec: D6's 24 candidates plus one more of each basic Energy deck 74 plays: {spec['energy']} ({sum(spec['energy'].values())} of its 60 cards)")


def run(a) -> None:
    from rl import limits
    from rl.gpu_matrix import canon_of, chain_of, history_of, load_policy, shards_for
    from rl.remote import RemotePool
    from rl.swap_bench import hold
    out = ROOT / a.out
    spec = json.loads((OUT / "spec.json").read_text(encoding="utf-8"))
    base, cands, field = spec["base"], spec["cands"], spec["field"]
    _, legal = legal_fn()

    def log(s):
        print(time.strftime("%Y-%m-%d %H:%M:%S ") + f"{out.stem}: {s}", flush=True)

    head = {"r": a.r, "game_seed": a.game_seed, "blocks": a.blocks, "clocks": list(CLOCKS), "pilot": PILOT, "workers": a.workers, "chunk": a.chunk}
    cell = json.loads(out.read_text(encoding="utf-8")) if out.exists() else None
    if cell and cell["complete"]:
        return log("already complete")
    assert not cell or {k: cell[k] for k in head} == head, "the saved cell was run with other settings"
    cell = cell or {**head, "done": 0, "games": 0, "errors": 0, "seconds": 0.0, "complete": False, "sw": [], **{f"y{T}": [] for T in CLOCKS}}
    workers = limits.cap_workers(a.workers)
    limits.apply("cuda", workers)
    model, _ = load_policy(PILOT, "cuda")
    models = {0: model}
    rp = RemotePool(workers)
    rp.pace = 0.25
    F = len(field)
    try:
        while cell["done"] < a.blocks:
            hold(log)
            t0 = time.time()
            b0, b1 = cell["done"], min(cell["done"] + a.chunk, a.blocks)
            decks, jobs, sws, where = field + [{"name": spec["base_name"], "cards": base}], [], [], {}
            for b in range(b0, b1):
                rng = np.random.default_rng([a.game_seed, a.r, b])
                f, seat, seed = b % F, 1 + (b // F) % 2, a.game_seed * 1000003 + b
                sw = [variant(base, len(cands), a.r, rng, cands, legal) for _ in range(BLOCK - 1)]
                sws.append(sw)
                for q in range(BLOCK):
                    i = F
                    if q:
                        deck = list(base)
                        for s, c in sw[q - 1]:
                            deck[s] = cands[c]
                        i = len(decks)
                        decks.append({"name": f"v{b}.{q}", "cards": deck})
                    jobs.append({"i": i, "j": f, "iSeat": seat, "seed": seed})
                    where[(i, seed)] = (b - b0, q)
            ys = {}
            for T in CLOCKS:                             # the same jobs at each clock: the same deals, blocks and variants
                replies = []
                for shards in shards_for(jobs, workers, keyed=True):
                    msgs = [{"cmd": "games", "encoding": "tokens", "decks": decks, "jobs": s, "greedy": True, "concurrency": 64, "valueAtTurn": 0,
                             "history": history_of(models), "chain": chain_of(models), "canon": canon_of(models), "roundTurns": T} for s in shards]
                    replies += rp.collect(msgs, models, "cuda")
                y, n = [[None] * BLOCK for _ in range(b1 - b0)], 0
                for r in (x for rep in replies for x in rep["results"]):
                    bi, q = where[(r["i"], r["seed"])]
                    if r.get("error"):
                        cell["errors"] += 1
                    else:
                        y[bi][q] = 1.0 if r["winner"] == r["iSeat"] else 0.0 if r["winner"] in (1, 2) else 0.5
                    n += 1
                assert n == len(jobs)
                ys[T] = y
                cell["games"] += n
            cell["sw"] += sws
            for T in CLOCKS:
                cell[f"y{T}"] += ys[T]
            cell["done"] = b1
            cell["seconds"] = round(cell["seconds"] + time.time() - t0, 1)
            cell["complete"] = b1 == a.blocks
            out.write_text(json.dumps(cell), encoding="utf-8")
            log(f"blocks {b1} of {a.blocks} done at both clocks, {cell['games']} games, {cell['errors']} errors, {cell['seconds']:.0f} s")
            if cell["errors"] > 0.02 * cell["games"]:
                log("STOP: game errors over 2%")
                sys.exit(2)
    finally:
        rp.close()


def fits(spec: dict, cell: dict) -> dict:
    """The fit at each clock, and on the per-game difference T 20 minus T 45 (paired by block)."""
    a, b = (cell[f"y{T}"] for T in CLOCKS)
    d = [[None if u is None or v is None else u - v for u, v in zip(ya, yb)] for ya, yb in zip(a, b)]
    return {**{T: fit(spec, [{"sw": cell["sw"], "y": cell[f"y{T}"], "r": cell["r"]}]) for T in CLOCKS}, "d": fit(spec, [{"sw": cell["sw"], "y": d, "r": cell["r"]}])}


def read(seeds: list, base: Path = OUT) -> list:
    spec = json.loads((base / "spec.json").read_text(encoding="utf-8"))
    cands, named, energy = spec["cands"], spec["named"], spec["energy"]
    K, nE = len(cands), sum(energy.values())
    F = {}
    for s in seeds:
        f = base / f"s{s}.json"
        if f.exists():
            cell = json.loads(f.read_text(encoding="utf-8"))
            if cell["complete"]:
                F[s], rs = fits(spec, cell), cell["r"]
    if not F:
        return ["D6b: no complete cell"]
    any_fit = next(iter(F.values()))[CLOCKS[0]]
    names, p = any_fit["names"], len(any_fit["theta"])
    cnt = {n: spec["base"].count(n) for n in names}
    other = sum(k for n, k in cnt.items() if n not in energy)

    def vec(ins=None, outs=None):
        v = np.zeros(p)
        for c, w in (ins or {}).items():
            v[cands.index(c)] += w
        for c, w in (outs or {}).items():
            v[K + names.index(c)] -= w                   # minus an out-price
        return v

    V = {"m": vec({c: 1 / len(named) for c in named}, {c: k / nE for c, k in energy.items()}),
         "staples' in-price": vec({c: 1 / len(named) for c in named}),
         "Energy's out-price": -vec(None, {c: k / nE for c, k in energy.items()}),
         "draw cards' in-price": vec({c: 1 / len(DRAW) for c in DRAW}),
         "other seven's in-price": vec({c: 1 / (len(named) - len(DRAW)) for c in named if c not in DRAW}),
         "reverse margin": vec({c: k / nE for c, k in energy.items()}, {n: k / other for n, k in cnt.items() if n not in energy})}

    def pooled(key, which):                              # per-seed estimates, their mean and combined SE
        est = [combo(F[s][key], V[which]) for s in F]
        return float(np.mean([e[0] for e in est])), float(math.sqrt(sum(e[1] ** 2 for e in est)) / len(est)), [e[0] for e in est]

    L = [f"D6b: loop deck 74 has {nE} basic Energy of 60 cards ({', '.join(f'{k} {c}' for c, k in energy.items())}); r {rs}; "
         f"seeds read: {' '.join(str(s) for s in F)}; prices are relative to the deck's average card (rl.price_bench's constant)"]
    for s, Fs in F.items():
        for T in CLOCKS:
            Fx = Fs[T]
            se = np.sqrt(np.diag(Fx["V"]))
            L.append(f"seed {s} T {T} ({Fx['blocks']} blocks) in-prices: " + "; ".join(f"{c} {Fx['theta'][cands.index(c)]:+.4f} ({se[cands.index(c)]:.4f})" for c in list(named) + list(energy)))
            L.append(f"seed {s} T {T} out-prices: " + "; ".join(f"{n} {Fx['theta'][K + i]:+.4f} ({se[K + i]:.4f})" for i, n in enumerate(names)))
    for T in CLOCKS:
        m, se, per = pooled(T, "m")
        r, rse, _ = pooled(T, "reverse margin")
        L.append(f"T {T}, seeds pooled: m = mean in-price of the {len(named)} named cards minus the out-price of one basic Energy {m:+.4f} (SE {se:.4f}; {m / se:+.2f} SE) per seed "
                 + " ".join(f"{x:+.4f}" for x in per) + f" | reverse margin (one more basic Energy in, the deck's average other card out) {r:+.4f} (SE {rse:.4f})")
    d, dse, dper = pooled("d", "m")
    parts = {k: pooled("d", k) for k in ("staples' in-price", "Energy's out-price", "draw cards' in-price", "other seven's in-price")}
    L.append(f"d = m at T {CLOCKS[0]} minus m at T {CLOCKS[1]}, paired by block, seeds pooled: {d:+.4f} (SE {dse:.4f}; {d / dse:+.2f} SE) per seed " + " ".join(f"{x:+.4f}" for x in dper)
             + f" | 2 SE of d {2 * dse:.4f}")
    L.append("d's parts, T 20 minus T 45 (each relative to the deck's average card; d = the first minus the second): "
             + " | ".join(f"{k} {v[0]:+.4f} (SE {v[1]:.4f})" for k, v in parts.items()))
    m45, se45, _ = pooled(CLOCKS[1], "m")
    same = len(dper) > 1 and (all(x > 0 for x in dper) or all(x < 0 for x in dper))
    if len(F) < 2:
        band = f"not read: {len(F)} of 2 deal seeds"
    elif d > 2 * dse and same:
        band = "R-clock: the builder's price of Energy against the staples moves with the clock"
    elif abs(d) <= 2 * dse and 2 * dse <= 0.01:
        band = "R-not-clock"
    else:
        band = "between, no claim" + (" (d is below 0 by 2 SE, the opposite of R-clock)" if d < -2 * dse else "")
    L.append(f"D6b band: d above 0 by 2 SE {d > 2 * dse}, same sign at each seed {same}, 2 SE of d at most 0.01 {2 * dse <= 0.01} | reads: {band}"
             + (f" | and R-cuts-anyway: m at T {CLOCKS[1]} is above 0 by 2 SE ({m45:+.4f}, SE {se45:.4f})" if len(F) > 1 and m45 > 2 * se45 else ""))
    return L


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--build", action="store_true")
    ap.add_argument("--r", type=int)
    ap.add_argument("--game-seed", type=int)
    ap.add_argument("--blocks", type=int)
    ap.add_argument("--out")
    ap.add_argument("--workers", type=int, default=14)
    ap.add_argument("--chunk", type=int, default=400)
    ap.add_argument("--read", nargs="+", help="deal seed indices")
    a = ap.parse_args(argv)
    if a.build:
        build()
    elif a.read:
        emit(read(a.read))
    else:
        run(a)


if __name__ == "__main__":
    main()

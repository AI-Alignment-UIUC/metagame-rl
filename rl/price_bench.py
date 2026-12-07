"""A price list at a deck from games of random variants (design §D, D.5 steps 1-2; plan row D6; evaluation only, C49-sd
greedy: nothing is trained, no network and no card type is in any part, and the lists only name candidates and the two
reference blocks).

A block is 8 games on one deal against one field deck from one seat: the base deck and 7 variants. A variant is the base
deck with r slots drawn uniformly, each given one copy of a card drawn uniformly from the candidates (legal decks only; a
draw that changes nothing is redrawn), the new card at the replaced card's position. The fit is a linear regression of
the result (1 / 0.5 / 0) on count changes with a fixed effect per block: an in-price per candidate (what one more copy is
worth) and an out-price per card name in the deck (what a copy in the deck is worth), SE clustered by block. Only swaps
are observed, so prices are known up to one common constant; it is fixed by making the out-prices average zero over the
60 slots, which makes an in-price the gain of putting the card at a uniformly drawn slot, as the sampler does. A swap
scores in(c) - out(j) under any constant. Placebo columns (random labels, no games) check the SEs.

  .venv/Scripts/python -m rl.price_bench --build-check 0 1 0       (a D1 deck, k and copy: the planted-swap check's spec)
  .venv/Scripts/python -m rl.price_bench --build-d6
  .venv/Scripts/python -m rl.price_bench --spec runs/D6/spec.json --r 5 --game-seed 8321 --blocks 11250 --out runs/D6/r5-s1.json
  .venv/Scripts/python -m rl.price_bench --check runs/D6/check/r1-s1.json
  .venv/Scripts/python -m rl.price_bench --read-d6 1 2
"""
import argparse
import collections
import json
import math
import sys
import time
from pathlib import Path

import numpy as np

from rl.block_bench import CLOCK, PILOT, POP
from rl.outcome_head import emit

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "runs" / "D6"
BLOCK, PLACEBO, CAND_SEED = 8, 48, 8300                  # games a block; placebo columns; the seed of the candidates' draw
CUT_SCORE = 0.5                                          # a game cut at MAX_STEPS (winner -1); plan row D10 sets None: left out (its block dropped by the fit) and counted
NAMED = ("Clefable", "Sponge")                           # the two pairs of P3b whose blocks D4 certified on loop deck 74
D4_GAIN = {"Clefable": (0.1257, 0.0083), "Sponge": (0.0805, 0.0089)}   # D4 (#1209): mirror minus loop deck, with SE


def legal_fn():
    from rl.decks import Pool
    pool = Pool()
    return pool, (lambda deck: len(deck) == 60 and bool(pool.legal(pool.vector(deck))))


def build_d6() -> None:
    pool, _ = legal_fn()
    D4 = json.loads((ROOT / "runs/D4/decks.json").read_text(encoding="utf-8"))
    B = json.loads((ROOT / "runs/P3b/pairs.json").read_text(encoding="utf-8"))
    x = next(p for p in D4["pairs"] if p["pair"] == "Clefable")
    assert x["loop_deck"] == 74
    base = next(d["cards"] for d in x["decks"] if d["name"] == "loop")
    blocks = {p["pair"]: {"in": p["out"], "out": p["in"]} for p in B["pairs"] if p["pair"] in NAMED}   # a block's cards come in, its fill goes out
    named = sorted({c for b in blocks.values() for c in b["in"]})
    rest = sorted(c["fullName"] for c in pool.cards if c["fullName"] not in named)
    drawn = [rest[i] for i in np.random.default_rng(CAND_SEED).choice(len(rest), size=15, replace=False)]
    spec = {"name": "D6", "base_name": "loop deck 74", "base": base, "field": [f for f in D4["field"] if f["name"] != "field 74"],
            "cands": named + drawn, "named": named, "blocks": blocks, "cand_seed": CAND_SEED}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "spec.json").write_text(json.dumps(spec, indent=1), encoding="utf-8")
    print(f"D6 spec: base loop deck 74, {len(spec['field'])} field decks, {len(named)} named candidates: {', '.join(named)}")
    print(f"15 drawn (generator seeded {CAND_SEED}, uniform over the {len(rest)} other cards of the pool): {', '.join(drawn)}")


def build_check(d: int, k: int, v: int) -> None:
    """The planted-swap check's spec: one of D1's decks as the base, D1's field, and D1's unusable Energy as the only candidate."""
    D1 = json.loads((ROOT / "runs/D1/decks.json").read_text(encoding="utf-8"))
    deck = D1["decks"][d]
    c = next(c for c in deck["copies"] if c["k"] == k and c["v"] == v)
    energy = sorted({c["inplace"][p] for p in c["pos"]})
    spec = {"name": "check", "base_name": f"D1 deck {deck.get('id', d)}", "base": deck["cards"], "field": [{"name": f"field {f.get('id', i)}", "cards": f["cards"]} for i, f in enumerate(D1["field"])],
            "cands": energy, "named": [], "blocks": {}, "planted": {"d": d, "k": k, "v": v, "out": c["out"], "in": [c["inplace"][p] for p in c["pos"]]}}
    (OUT / "check").mkdir(parents=True, exist_ok=True)
    (OUT / "check/spec.json").write_text(json.dumps(spec, indent=1), encoding="utf-8")
    print(f"check spec: base {spec['base_name']}, {len(spec['field'])} field decks, planted swap out {c['out']} in {spec['planted']['in']}")


def variant(base: list, K: int, r: int, rng, cands: list, legal) -> list:
    """r swaps [slot, candidate index] on distinct slots; a swap that changes nothing is redrawn, an illegal deck is redrawn whole."""
    for _ in range(1000):
        sw = []
        elig = [s for s in range(60) if K > 1 or cands[0] != base[s]]   # with one candidate, the slots that already hold it cannot change
        for s in (elig[i] for i in rng.choice(len(elig), size=r, replace=False)):
            ok = [c for c in range(K) if cands[c] != base[s]]
            sw.append([int(s), int(ok[rng.integers(len(ok))])])
        deck = list(base)
        for s, c in sw:
            deck[s] = cands[c]
        if legal(deck):
            return sw
    raise RuntimeError("no legal variant in 1000 draws")


def run(a) -> None:
    from rl import limits
    from rl.gpu_matrix import canon_of, chain_of, history_of, load_policy, shards_for
    from rl.remote import RemotePool
    from rl.swap_bench import hold
    out = ROOT / a.out
    spec = json.loads((ROOT / a.spec).read_text(encoding="utf-8"))
    base, cands, field = spec["base"], spec["cands"], spec["field"]
    _, legal = legal_fn()

    def log(s):
        print(time.strftime("%Y-%m-%d %H:%M:%S ") + f"{out.stem}: {s}", flush=True)

    head = {"spec": a.spec, "r": a.r, "game_seed": a.game_seed, "blocks": a.blocks, "clock": CLOCK, "pilot": getattr(a, "pilot", None) or PILOT, "workers": a.workers, "chunk": a.chunk}
    cell = json.loads(out.read_text(encoding="utf-8")) if out.exists() else None
    if cell and cell["complete"]:
        return log("already complete")
    assert not cell or {k: cell[k] for k in head} == head, "the saved cell was run with other settings"
    cell = cell or {**head, "done": 0, "games": 0, "errors": 0, "seconds": 0.0, "complete": False, "sw": [], "y": []}
    workers = limits.cap_workers(a.workers)
    limits.apply("cuda", workers)
    model, _ = load_policy(getattr(a, "pilot", None) or PILOT, "cuda")       # a.pilot: plan row D9b's second judge
    models = {0: model}
    rp = RemotePool(workers)
    rp.pace = 0.25
    F = len(field)
    try:
        while cell["done"] < a.blocks:
            hold(log)
            if getattr(a, "deadline", 0) and time.time() > a.deadline:     # plan row D9c: the stage's end; the list resumes from its cell
                log("stage time: saved, stopping at a chunk boundary")
                sys.exit(6)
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
            replies = []
            for shards in shards_for(jobs, workers, keyed=True):
                msgs = [{"cmd": "games", "encoding": "tokens", "decks": decks, "jobs": s, "greedy": True, "concurrency": 64, "valueAtTurn": 0,
                         "history": history_of(models), "chain": chain_of(models), "canon": canon_of(models), "roundTurns": CLOCK} for s in shards]
                replies += rp.collect(msgs, models, "cuda")
            y, n = [[None] * BLOCK for _ in range(b1 - b0)], 0
            for r in (x for rep in replies for x in rep["results"]):
                bi, q = where[(r["i"], r["seed"])]
                w = r["winner"]
                if r.get("error"):
                    cell["errors"] += 1
                elif w == -1 and CUT_SCORE is None:                       # plan row D10 (opt-in; off: unchanged)
                    cell["cuts"] = cell.get("cuts", 0) + 1
                else:
                    y[bi][q] = 1.0 if w == r["iSeat"] else 0.0 if w in (1, 2) else 0.5
                n += 1
            assert n == len(jobs)
            cell["sw"] += sws
            cell["y"] += y
            cell["games"] += n
            cell["done"] = b1
            cell["seconds"] = round(cell["seconds"] + time.time() - t0, 1)
            cell["complete"] = b1 == a.blocks
            out.write_text(json.dumps(cell), encoding="utf-8")
            log(f"blocks {b1} of {a.blocks} done, {cell['games']} games, {cell['errors']} errors, {cell['seconds']:.0f} s")
            if cell["errors"] > 0.02 * cell["games"]:
                log("STOP: game errors over 2%")
                sys.exit(2)
    finally:
        rp.close()


def fit(spec: dict, cells: list) -> dict:
    """In-prices, out-prices and placebo coefficients with their covariance (SE clustered by block), from one or more cells of
    the same spec and r. Blocks with a missing game are left out."""
    base, cands = spec["base"], spec["cands"]
    names = sorted(set(base))
    K, J = len(cands), len(names)
    jx = {n: K + i for i, n in enumerate(names)}
    rows, ys = [], []
    for cell in cells:
        for sw, y in zip(cell["sw"], cell["y"]):
            if any(v is None for v in y):
                continue
            X = np.zeros((BLOCK, K + J))
            for q, s in enumerate(sw, start=1):
                for slot, c in s:
                    X[q, c] += 1                         # one copy of candidate c comes in
                    X[q, jx[base[slot]]] -= 1            # one copy of this deck card goes out: its coefficient is the card's worth
            rows.append(X)
            ys.append(y)
    X, y = np.array(rows), np.array(ys, float)           # blocks x 8 x (K + J), blocks x 8
    G = len(X)
    P = np.random.default_rng(12345).random((G, BLOCK, PLACEBO)) < min(0.5, (BLOCK - 1) / BLOCK * cells[0]["r"] / max(K, 2))
    X = np.concatenate([X, P.astype(float)], axis=2)
    X -= X.mean(axis=1, keepdims=True)                   # the block's fixed effect
    y = y - y.mean(axis=1, keepdims=True)
    p = X.shape[2]
    keep = np.abs(X).sum(axis=(0, 1)) > 0                # a candidate that was never legal, or a deck card never drawn, has no column
    w = np.zeros(p)
    w[K:K + J] = [base.count(n) for n in names]          # the gauge: out-prices average zero over the 60 slots
    w = w[keep]
    N = np.linalg.svd(w[None, :])[2][1:].T               # an orthonormal basis of the parameters that satisfy it
    Z = X[:, :, keep] @ N
    Zf = Z.reshape(-1, Z.shape[2])
    A = np.linalg.pinv(Zf.T @ Zf)
    phi = A @ (Zf.T @ y.reshape(-1))
    e = y - Z @ phi
    S = np.einsum("gkp,gk->gp", Z, e)
    cov = N @ (A @ (S.T @ S) @ A * G / (G - 1)) @ N.T
    theta, V = np.full(p, np.nan), np.full((p, p), np.nan)
    theta[keep] = N @ phi
    V[np.ix_(keep, keep)] = cov
    return {"theta": theta, "V": V, "K": K, "J": J, "names": names, "blocks": G, "games": G * BLOCK, "rank": int(np.linalg.matrix_rank(Zf.T @ Zf)), "cols": int(Z.shape[2]),
            "resid_sd": float(e.std())}


def combo(F: dict, v: np.ndarray) -> tuple:
    """A linear combination of the prices and its SE (columns without data must not be used)."""
    use = v != 0
    if np.isnan(F["theta"][use]).any():
        return float("nan"), float("nan")
    return float(v[use] @ F["theta"][use]), float(math.sqrt(v[use] @ F["V"][np.ix_(use, use)] @ v[use]))


def placebo(F: dict) -> tuple:
    i = F["K"] + F["J"]
    t = F["theta"][i:] / np.sqrt(np.diag(F["V"])[i:])
    return float(t[0]), float(np.mean(np.abs(t) > 2)), len(t)


def check(paths: list) -> list:
    """Design D.5 step 1's two checks, before any D6 game: the planted swap's price against D1's coupled price, and a null column."""
    spec = json.loads((OUT / "check/spec.json").read_text(encoding="utf-8"))
    cells = [json.loads((ROOT / p).read_text(encoding="utf-8")) for p in paths]
    F = fit(spec, cells)
    pl = spec["planted"]
    v = np.zeros(len(F["theta"]))
    for c in pl["in"]:
        v[spec["cands"].index(c)] += 1
    for c in pl["out"]:
        v[F["K"] + F["names"].index(c)] -= 1
    price, se = combo(F, v)
    d = []                                               # D1's coupled price of the same copy: the copy's score minus the deck's on the same deal
    for s in ("s1", "s2"):
        R = json.loads((ROOT / f"runs/D1/{s}.json").read_text(encoding="utf-8"))["results"]
        own = {(x["f"], x["g"]): x["s"] for x in R if x["d"] == pl["d"] and x["arm"] == "O"}
        d += [x["s"] - own[(x["f"], x["g"])] for x in R if x["d"] == pl["d"] and x["arm"] == "coupled" and x["k"] == pl["k"] and x["v"] == pl["v"] and (x["f"], x["g"]) in own]
    d1, d1_se = float(np.mean(d)), float(np.std(d, ddof=1) / math.sqrt(len(d)))
    z = (price - d1) / math.hypot(se, d1_se)
    t0, share, n = placebo(F)
    return [f"check fit: {F['blocks']} blocks, {F['games']} games, {F['cols']} free columns of rank {F['rank']}, residual sd {F['resid_sd']:.4f}",
            f"check 1, the planted swap ({', '.join(pl['out'])} out, {', '.join(pl['in'])} in on {spec['base_name']}): the fit's price {price:+.4f} (SE {se:.4f}) against D1's "
            f"coupled price {d1:+.4f} (SE {d1_se:.4f}, {len(d)} paired games) | difference {price - d1:+.4f}, {z:+.2f} combined SE | {'PASS (within 2)' if abs(z) <= 2 else 'FAIL'}",
            f"check 2, a null column: placebo 0 at {t0:+.2f} SE | {'PASS (inside 2 SE)' if abs(t0) <= 2 else 'FAIL'} | of {n} placebo columns {share:.4f} are beyond 2 SE (0.05 expected)"]


def spearman(a, b) -> float:
    ra, rb = np.argsort(np.argsort(a)), np.argsort(np.argsort(b))
    return float(np.corrcoef(ra, rb)[0, 1])


def read_d6(seeds: list) -> list:
    spec = json.loads((OUT / "spec.json").read_text(encoding="utf-8"))
    cands, named = spec["cands"], spec["named"]
    K = len(cands)
    isn = np.array([c in named for c in cands])
    L, F = [], {}
    for r in (1, 5, 10):
        for s in seeds:
            f = OUT / f"r{r}-s{s}.json"
            if f.exists() and json.loads(f.read_text(encoding="utf-8"))["complete"]:
                F[(r, s)] = fit(spec, [json.loads(f.read_text(encoding="utf-8"))])
    if not F:
        return ["D6: no complete cell"]

    def block_vec(Fx, pair):                             # copies x in-price over the block's cards, minus copies x out-price over its fill
        v = np.zeros(len(Fx["theta"]))
        for c in spec["blocks"][pair]["in"]:
            v[cands.index(c)] += 1
        for c in spec["blocks"][pair]["out"]:
            v[K + Fx["names"].index(c)] -= 1
        return v

    for (r, s), Fx in sorted(F.items()):
        se = np.sqrt(np.diag(Fx["V"]))[:K]
        t = Fx["theta"][:K] / se
        t0, share, n = placebo(Fx)
        L.append(f"r {r} seed {s}: {Fx['blocks']} blocks, {Fx['games']} games, rank {Fx['rank']} of {Fx['cols']} | in-price SE median {np.nanmedian(se):.4f}"
                 + (f" ({np.nanmedian(se) / np.nanmedian(np.sqrt(np.diag(F[(1, s)]['V']))[:K]):.3f} of r 1's)" if (1, s) in F else "")
                 + f" | above 0 by 2 SE: {int(np.nansum(t[isn] > 2))} of {int(isn.sum())} named, {int(np.nansum(t[~isn] > 2))} of {int((~isn).sum())} drawn | placebo beyond 2 SE {share:.4f} of {n}")
        L.append(f"r {r} seed {s} in-prices: " + "; ".join(f"{c} {Fx['theta'][i]:+.4f} ({se[i]:.4f})" for i, c in enumerate(cands)))
        o = np.sqrt(np.diag(Fx["V"]))[K:K + Fx["J"]]
        L.append(f"r {r} seed {s} out-prices: " + "; ".join(f"{c} {Fx['theta'][K + i]:+.4f} ({o[i]:.4f})" for i, c in enumerate(Fx["names"])))
    verdict = {}
    for r in (1, 5, 10):
        got = [s for s in seeds if (r, s) in F]
        if not got:
            continue
        txt, res = [], {}
        for name, pairs in (("Clefable's block", ["Clefable"]), ("Sponge's block", ["Sponge"]), ("the two blocks' sum", list(NAMED))):
            est = [combo(F[(r, s)], sum(block_vec(F[(r, s)], pr) for pr in pairs)) for s in got]
            m, se = float(np.mean([e[0] for e in est])), float(math.sqrt(sum(e[1] ** 2 for e in est)) / len(est))
            d4, d4_se = sum(D4_GAIN[pr][0] for pr in pairs), math.sqrt(sum(D4_GAIN[pr][1] ** 2 for pr in pairs))
            z = (m - d4) / math.hypot(se, d4_se)
            res[name] = (z, m - 2 * se > d4 / 2)         # within 2 combined SE of D4's gain, and half of that gain outside the rebuilt interval
            txt.append(f"{name} rebuilt {m:+.4f} (SE {se:.4f}; per seed {' '.join(f'{e[0]:+.4f}' for e in est)}) against D4's {d4:+.4f} (SE {d4_se:.4f}): {z:+.2f} combined SE"
                       + ("" if res[name][1] else ", no power (half of D4's gain is inside its interval)"))
        ratio = [float(np.nanmedian(np.sqrt(np.diag(F[(r, s)]["V"]))[:K]) / np.nanmedian(np.sqrt(np.diag(F[(1, s)]["V"]))[:K])) for s in got if (1, s) in F]
        keys = ("Clefable's block", "the two blocks' sum")
        if len(got) < 2:                                 # the row's stop rule reads one thing at seed 1: r 5's bias
            v = f"not read: {len(got)} of 2 deal seeds" + ("; R-bias at seed 1 alone, so r 10 is skipped" if r == 5 and any(res[k][0] < -2 for k in keys) else "")
        elif any(res[k][0] < -2 for k in keys):
            v = "R-bias: a rebuilt gain is below D4's by more than 2 combined SE" if r > 1 else "falls short: single prices do not add up to the block"
        elif r == 1:
            v = "adds up" if all(abs(res[k][0]) <= 2 and res[k][1] for k in keys) else "no power"
        elif all(x > 0.9 for x in ratio):
            v = "R-no-saving: the SE ratio is above 0.9 at both seeds"
        elif all(x <= 0.7 for x in ratio) and all(abs(res[k][0]) <= 2 and res[k][1] for k in keys):
            v = "R-carry"
        else:
            v = "between, no claim"
        verdict[r] = v
        L.append(f"r {r} blocks, seeds pooled: " + " | ".join(txt) + (f" | SE ratio to r 1 per seed {' '.join(f'{x:.3f}' for x in ratio)}" if r > 1 else "") + f" | reads: {v}")
    for r in (5, 10):                                    # reported, no band
        if all((q, s) in F for q in (1, r) for s in seeds) and len(seeds) == 2:
            a, b = seeds
            T = lambda q, s: F[(q, s)]["theta"][:K]
            ok = ~np.isnan(T(1, a) + T(1, b) + T(r, a) + T(r, b))
            L.append(f"r {r}, no band: rank correlation of its in-prices with r 1's across seeds {np.mean([spearman(T(r, a)[ok], T(1, b)[ok]), spearman(T(r, b)[ok], T(1, a)[ok])]):+.3f}; "
                     f"ceilings (the same arm across the two seeds): r {r} {spearman(T(r, a)[ok], T(r, b)[ok]):+.3f}, r 1 {spearman(T(1, a)[ok], T(1, b)[ok]):+.3f} | mean price of the "
                     f"{int((isn & ok).sum())} named cards minus r 1's: {np.mean([np.mean(T(r, s)[isn & ok] - T(1, s)[isn & ok]) for s in seeds]):+.4f}")
    sig = [int(np.nansum((Fx["theta"][:K] / np.sqrt(np.diag(Fx["V"]))[:K])[isn] > 2)) for Fx in F.values()]
    L.append(f"D6 signal: named cards above 0 by 2 SE, most in any arm and seed: {max(sig)}" + ("" if max(sig) else " | NO SIGNAL: the bench does not see the named cards, the row stops"))
    if 5 in verdict and not verdict[5].startswith("not read"):
        L.append("D6 picks: " + ("r 10" if verdict.get(10) == "R-carry" else "r 5" if verdict[5] == "R-carry" else "r 1 (coupled singles): no larger r reads R-carry"))
    return L


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--build-d6", action="store_true")
    ap.add_argument("--build-check", type=int, nargs=3, metavar=("DECK", "K", "COPY"))
    ap.add_argument("--spec")
    ap.add_argument("--r", type=int)
    ap.add_argument("--game-seed", type=int)
    ap.add_argument("--blocks", type=int)
    ap.add_argument("--out")
    ap.add_argument("--workers", type=int, default=14)
    ap.add_argument("--chunk", type=int, default=400, help="blocks a round of games (the save and the hold are per round)")
    ap.add_argument("--check", nargs="+", help="the check's cells")
    ap.add_argument("--read-d6", nargs="+", help="deal seed indices")
    a = ap.parse_args(argv)
    if a.build_d6:
        build_d6()
    elif a.build_check:
        build_check(*a.build_check)
    elif a.check:
        L = check(a.check)
        emit(L)
        if any("FAIL" in l for l in L):
            raise SystemExit(4)
    elif a.read_d6:
        emit(read_d6(a.read_d6))
    else:
        run(a)


if __name__ == "__main__":
    main()

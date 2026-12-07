"""Why the builder never found the lists' staple Trainers (plan rows D4 and D5; evaluation only, C49-sd greedy: nothing
is trained and no list reaches the method). Both rows use P3b's 8 primary pairs (runs/P3b/pairs.json: a list, its
nearest loop deck, the block 'out' of the list's differing Trainers and the loop deck's fill 'in') against D0's field
of 12, a pair's own loop deck left out of its field.

D4, the body under one fixed block swap: mirror = the loop deck with each fill card the near-copy took from it replaced,
at its position, by the block card of the same index. E_loop = mirror minus loop deck on P3b's deal seeds (8101-8104, the
same keys, so the same deals), beside E_list = list minus near-copy from P3b's greedy cells against D0's field (reused).

D5, the block a few cards at a time, on the body its rule names (the loop deck to its mirror if D4 reads R-uphill-at-home,
the near-copy to its list otherwise) and for one subset: 3 random orders of the block's positions; step decks with k1 =
n / 4 (rounded half up), n / 2 and n - k1 of the block's cards moved, so the first and the last segment hold the same
number of cards and C = last segment's gain minus first segment's gain is 0 under additivity. All 11 decks of a pair
meet a field deck on the same deals; fresh deal seeds from 8201, their number set by a one-seed pilot.

  .venv/Scripts/python -m rl.body_bench --build
  .venv/Scripts/python -m rl.body_bench --row D4 --out runs/D4/loop-s1.json --game-seed 8101
  .venv/Scripts/python -m rl.body_bench --build-d5 --body loop --pairs trainer
  .venv/Scripts/python -m rl.body_bench --row D5 --out runs/D5/path-s1.json --game-seed 8201
  .venv/Scripts/python -m rl.body_bench --read D4 1 2 3 4
  .venv/Scripts/python -m rl.body_bench --read D5 1                      (the pilot: how many seeds)
  .venv/Scripts/python -m rl.body_bench --read D5 1 2 3 4 5 6 --planned 6
"""
import argparse
import json
import math
import re
import sys
import time
from pathlib import Path

import numpy as np

from rl.block_bench import CLOCK, PILOT, POP, mse
from rl.outcome_head import emit

ROOT = Path(__file__).resolve().parent.parent
PAIRS = ROOT / "runs" / "P3b" / "pairs.json"
TRAINER_FILL = ("Wigglytuff", "Sponge", "Electabuzz / Mr. Mime", "Clefable")   # D4's subsets, fixed in the row before any game
ORDERS, ORDER_SEED = 3, 8200
D1_SE = 0.0157                                           # D1 (#1185): SE of a price at 1,000 position-coupled games


def half_up(x: float) -> int:
    return int(math.floor(x + 0.5))


def build() -> None:
    import torch
    from rl.decks import Pool
    pool = Pool()
    legal = lambda deck: len(deck) == 60 and bool(pool.legal(pool.vector(deck)))
    B = json.loads(PAIRS.read_text(encoding="utf-8"))
    ptype = {c["fullName"]: c["superType"] for c in pool.cards}
    fid = [int(d["name"].split()[-1]) for d in B["fields"]["d0"]]
    pop = {a["id"]: a for a in torch.load(ROOT / POP, map_location="cpu", weights_only=False)["population"]}
    d4 = []
    for pi, p in enumerate(B["pairs"]):
        if p["kind"] != "primary":
            continue
        field = [f for f, i in enumerate(fid) if i != p["loop_deck"]]       # the pair's own loop deck is left out of its field
        loop = list(pop[p["loop_deck"]]["deck"])
        mirror, used = list(loop), set()
        for c_in, c_out in zip(p["in"], p["out"]):
            q = next(i for i, c in enumerate(loop) if c == c_in and i not in used)   # a fill card's first free position in the loop deck
            used.add(q)
            mirror[q] = c_out
        ok = legal(loop) and legal(mirror)
        d4.append({"p": pi, "pair": p["pair"], "loop_deck": p["loop_deck"], "field": field, "legal": ok,
                   "fill_pokemon": sum(ptype[c] == 1 for c in p["in"]), "subset": "trainer" if p["pair"] in TRAINER_FILL else "pokemon",
                   "decks": [{"name": "loop", "cards": loop}, {"name": "mirror", "cards": mirror},
                             {"name": "list", "cards": p["cards"]}, {"name": "near", "cards": p["near"]}]})
        print(f"{p['pair']}: loop deck {p['loop_deck']}, field {len(field)} of {len(fid)} decks, mirror {'legal' if ok else 'NOT LEGAL: the pair is dropped'} "
              f"({sum(a != b for a, b in zip(loop, mirror))} cards differ, {d4[-1]['fill_pokemon']} Pokemon in the fill)")
    out = ROOT / "runs" / "D4"
    out.mkdir(parents=True, exist_ok=True)
    (out / "decks.json").write_text(json.dumps({"field": B["fields"]["d0"], "pairs": d4}, indent=1), encoding="utf-8")
    print(f"D4: {sum(x['legal'] for x in d4)} of {len(d4)} pairs with a legal mirror")


def run(a) -> None:
    """One deal seed of a row: every deck of a pair against the pair's field decks, all on the same deals (the key is P3b's:
    pair index x 64 + field deck, 20 deals a key)."""
    from rl import limits
    from rl.gpu_matrix import canon_of, chain_of, history_of, jobs_for, load_policy, shards_for
    from rl.remote import RemotePool
    from rl.swap_bench import hold
    out = ROOT / a.out
    D = json.loads((ROOT / "runs" / a.row / "decks.json").read_text(encoding="utf-8"))
    field = D["field"]
    todo = [x for x in D["pairs"] if x.get("legal", True) and (not a.pairs or x.get("subset") == a.pairs)]

    def log(s):
        print(time.strftime("%Y-%m-%d %H:%M:%S ") + f"{out.stem}: {s}", flush=True)

    head = {"row": a.row, "game_seed": a.game_seed, "games_a_pair": a.games, "clock": CLOCK, "pilot": PILOT, "workers": a.workers,
            "pairs": a.pairs, "decks": a.decks}
    cell = json.loads(out.read_text(encoding="utf-8")) if out.exists() else None
    if cell and cell["complete"]:
        return log("already complete")
    assert not cell or {k: cell[k] for k in head} == head, "the saved cell was run with other settings"
    cell = cell or {**head, "done": [], "games": 0, "errors": 0, "seconds": 0.0, "complete": False, "results": []}
    workers = limits.cap_workers(a.workers)
    limits.apply("cuda", workers)
    model, _ = load_policy(PILOT, "cuda")
    models = {0: model}
    rp = RemotePool(workers)
    rp.pace = 0.25
    F = len(field)
    try:
        for x in todo:
            if x["p"] in cell["done"]:
                continue
            hold(log)
            t0 = time.time()
            qs = a.decks or list(range(len(x["decks"])))    # which of the pair's decks play (D4 at P3b's seeds: the loop deck and its mirror)
            L = field + [{"name": f"{x['pair']} {x['decks'][q]['name']}", "cards": x["decks"][q]["cards"]} for q in qs]
            pairs = [(F + i, f) for i in range(len(qs)) for f in x["field"]]
            keys = [x["p"] * 64 + f for _ in qs for f in x["field"]]
            jobs = jobs_for(len(L), a.games, a.game_seed, pairs=pairs, pair_keys=keys)
            replies = []
            for shards in shards_for(jobs, workers, keyed=True):
                msgs = [{"cmd": "games", "encoding": "tokens", "decks": L, "jobs": s, "greedy": True, "concurrency": 64, "valueAtTurn": 0,
                         "history": history_of(models), "chain": chain_of(models), "canon": canon_of(models), "roundTurns": CLOCK} for s in shards]
                replies += rp.collect(msgs, models, "cuda")
            n = 0
            for r in (y for rep in replies for y in rep["results"]):
                w = r["winner"]
                cell["results"].append({"p": x["p"], "q": qs[r["i"] - F], "f": r["j"], "seed": r["seed"], "iSeat": r["iSeat"],
                                        "s": 1.0 if w == r["iSeat"] else 0.0 if w in (1, 2) else 0.5, "ending": r.get("ending"),
                                        "error": bool(r.get("error"))})
                cell["errors"] += bool(r.get("error"))
                n += 1
            assert n == len(jobs)
            cell["games"] += n
            cell["seconds"] = round(cell["seconds"] + time.time() - t0, 1)
            cell["done"].append(x["p"])
            cell["complete"] = len(cell["done"]) == len(todo)
            out.write_text(json.dumps(cell), encoding="utf-8")
            log(f"pair {x['pair']} done ({len(qs)} decks x {len(x['field'])} field decks), {cell['games']} games, {cell['errors']} errors, {cell['seconds']:.0f} s")
            if cell["errors"] > 0.02 * cell["games"]:
                log("STOP: game errors over 2%")
                sys.exit(2)
    finally:
        rp.close()


def scores(path: Path) -> tuple:
    """{pair: {(field deck, deal seed): {deck index: score}}} and the cell."""
    cell = json.loads(path.read_text(encoding="utf-8"))
    by = {}
    for x in cell["results"]:
        by.setdefault(x["p"], {}).setdefault((x["f"], x["seed"]), {})[x["q"]] = x["s"]
    return by, cell


def over_seeds(rows: list) -> tuple:
    """Per-seed (mean, SE over deals) to the mean over seeds, its SE (the seeds' SEs combined) and whether every seed has its sign."""
    m = float(np.mean([r[0] for r in rows]))
    se = float(np.sqrt(sum(r[1] ** 2 for r in rows)) / len(rows))
    return m, se, all(r[0] > 0 for r in rows) or all(r[0] < 0 for r in rows)


def fmt(name: str, rows: list) -> str:
    m, se, same = over_seeds(rows)
    return (f"{name} {m:+.4f} (SE {se:.4f}; {m / se:+.2f} SE) per seed " + " ".join(f"{r[0]:+.4f}" for r in rows)
            + f" [{'same sign at every seed' if same else 'mixed signs'}]")


def read_d4(seeds: list, base: Path = ROOT / "runs") -> list:
    """Per subset, never pooled over the 8 pairs (A213 addendum 1). The Trainer-only subset is the test (16 deal seeds, in
    blocks of 4); the Pokemon-fill subset is a lead with no band (P3b's 4 seeds). E_list comes from this row's own cells
    where they hold the list and the near-copy (seeds 5-16), else from P3b's greedy cell against D0's field (seeds 1-4)."""
    D = json.loads((base / "D4/decks.json").read_text(encoding="utf-8"))
    P = {x["p"]: x for x in D["pairs"] if x["legal"]}
    L = [f"D4: {len(P)} of {len(D['pairs'])} pairs with a legal mirror" + ("" if len(P) == len(D["pairs"]) else "; dropped: " + ", ".join(x["pair"] for x in D["pairs"] if not x["legal"]))]
    Q = ("E_list", "E_loop", "I")
    for subset, title in (("trainer", "Trainer-only fill (the test)"), ("pokemon", "fill with Pokemon (a lead, no band)")):
        ps = [p for p, x in P.items() if x["subset"] == subset]
        per, pair_d, ends, used = {q: [] for q in Q}, {p: {q: [] for q in Q} for p in ps}, [], []
        for s in seeds:
            fa, fb = base / f"D4/body-s{s}.json", base / f"P3b/greedy-d0-s{s}.json"
            if not fa.exists():
                continue
            A, cell = scores(fa)
            if not cell["complete"]:
                L.append(f"{subset} s{s}: the cell is not complete, not read")
                continue
            Bq = {}
            if fb.exists():
                pb = json.loads(fb.read_text(encoding="utf-8"))
                if pb.get("complete"):
                    for x in pb["results"]:              # P3b's cell: near 0 is the list, 1 the near-copy
                        Bq.setdefault(x["p"], {}).setdefault((x["f"], x["seed"]), {})[x["near"]] = x["s"]
            d = {q: [] for q in Q}
            for p in ps:
                for k, g in A.get(p, {}).items():
                    if k[0] not in P[p]["field"] or 0 not in g or 1 not in g:
                        continue
                    h = Bq.get(p, {}).get(k, {})
                    el = g[2] - g[3] if 2 in g and 3 in g else h[0] - h[1] if 0 in h and 1 in h else None
                    if el is None:
                        continue
                    for q, v in zip(Q, (el, g[1] - g[0], el - (g[1] - g[0]))):
                        d[q].append(v); pair_d[p][q].append(v)
            if not d["I"]:
                continue
            for q in Q:
                per[q].append(mse(d[q]))
            used.append(s)
            ends += [x["ending"] for x in cell["results"] if x["p"] in ps]
        if not used:
            L.append(f"{title}: no cell read")
            continue
        (el, el_se, _), (eo, eo_se, _), (ii, ii_se, _) = (over_seeds(per[q]) for q in Q)
        blocks = {q: [float(np.mean([r[0] for r in per[q][i:i + 4]])) for i in range(0, len(used), 4)] for q in Q}
        same = lambda q: all(z > 0 for z in blocks[q]) or all(z < 0 for z in blocks[q])
        L.append(f"{title}, {len(ps)} pairs, {len(used)} deal seeds, {sum(len(pair_d[p]['I']) for p in ps)} paired deals: " + " | ".join(
            f"{q} {over_seeds(per[q])[0]:+.4f} (SE {over_seeds(per[q])[1]:.4f}; {over_seeds(per[q])[0] / over_seeds(per[q])[1]:+.2f} SE) by block of 4 seeds "
            + " ".join(f"{z:+.4f}" for z in blocks[q]) for q in Q) + f" | smallest detectable E_loop (2 SE) {2 * eo_se:.4f}")
        L.append(f"{title}, endings of this row's games: " + " ".join(f"{e} {np.mean([x == e for x in ends]):.4f}" for e in ("time", "prizes", "deck-out", "no-pokemon")))
        for p in ps:
            L.append(f"pair {P[p]['pair']} (loop deck {P[p]['loop_deck']}, {len(P[p]['field'])} field decks, {len(pair_d[p]['I'])} paired deals): "
                     + " ".join(f"{q} {mse(pair_d[p][q])[0]:+.4f} (SE {mse(pair_d[p][q])[1]:.4f})" for q in Q))
        if subset != "trainer":
            continue
        if len(used) < 16:
            band = f"not read: {len(used)} of 16 deal seeds"
        elif not el > 2 * el_se:
            band = "R-field: E_list is not above 0 by 2 SE against D0's field, so the field carries it and the row ends there"
        elif eo > 2 * eo_se and same("E_loop") and eo >= el / 2:
            band = "R-uphill-at-home"
        elif eo + 2 * eo_se < el / 2 and ii > 2 * ii_se and same("I"):
            band = "R-body-first"
        else:
            band = "between, no claim"
        L.append(f"D4 band (Trainer-only subset): E_list above 0 by 2 SE {el > 2 * el_se} | E_loop above 0 by 2 SE {eo > 2 * eo_se}, same sign in each block {same('E_loop')}, "
                 f"at least half of E_list ({el / 2:+.4f}) {eo >= el / 2} | E_loop + 2 SE {eo + 2 * eo_se:+.4f} under half of E_list {eo + 2 * eo_se < el / 2}, "
                 f"I above 0 by 2 SE {ii > 2 * ii_se}, same sign in each block {same('I')} | reads: {band}")
    return L

def d4_gain(subset: str, body: str, base: Path = ROOT / "runs") -> float:
    """D4's printed gain of the block on a body, for a subset (E_loop on the loop deck's body, E_list on the list's)."""
    head = "Trainer-only fill (the test), " if subset == "trainer" else "fill with Pokemon (a lead, no band), "
    line = next(l for l in (base / "D4/read.txt").read_text(encoding="utf-8").splitlines() if l.startswith(head) and "paired deals" in l)
    return float(re.search(("E_loop" if body == "loop" else "E_list") + r" ([+-][0-9.]+) ", line).group(1))


def build_d5(body: str, subset: str) -> None:
    """D5's decks on the body its rule names (written before D4 was read): the loop deck to its mirror if D4 reads
    R-uphill-at-home, the near-copy to its list otherwise; one subset of D4's pairs."""
    import torch
    from rl.decks import Pool
    pool = Pool()
    legal = lambda deck: len(deck) == 60 and bool(pool.legal(pool.vector(deck)))
    D4 = json.loads((ROOT / "runs/D4/decks.json").read_text(encoding="utf-8"))
    rng = np.random.default_rng(ORDER_SEED)
    out = []
    for x in D4["pairs"]:
        if x["subset"] != subset or not x["legal"]:
            continue
        cards = {d["name"]: d["cards"] for d in x["decks"]}
        start, end = (cards["loop"], cards["mirror"]) if body == "loop" else (cards["near"], cards["list"])
        pos = [i for i, (a, b) in enumerate(zip(start, end)) if a != b]
        n = len(pos)
        k1 = half_up(n / 4)
        steps = [k1, half_up(n / 2), n - k1]
        decks, redrawn = [{"name": "start", "order": None, "k": 0, "cards": start}], 0
        for o in range(ORDERS):
            while True:
                perm = [int(q) for q in rng.permutation(pos)]
                sd = []
                for k in steps:
                    deck = list(start)
                    for q in perm[:k]:
                        deck[q] = end[q]
                    sd.append(deck)
                if all(legal(s) for s in sd):
                    break
                redrawn += 1                             # D0's rule: an order with an illegal step deck is redrawn
            decks += [{"name": f"o{o} k{k}", "order": o, "k": k, "cards": s} for k, s in zip(steps, sd)]
        decks.append({"name": "end", "order": None, "k": n, "cards": end})
        out.append({"p": x["p"], "pair": x["pair"], "loop_deck": x["loop_deck"], "field": x["field"], "n": n, "steps": steps, "redrawn": redrawn, "decks": decks})
        print(f"{x['pair']}: body {body}, block n {n}, steps {steps}, orders redrawn {redrawn}, field {len(x['field'])} decks")
    (ROOT / "runs/D5").mkdir(parents=True, exist_ok=True)
    (ROOT / "runs/D5/decks.json").write_text(json.dumps({"body": body, "subset": subset, "order_seed": ORDER_SEED, "field": D4["field"], "pairs": out}, indent=1), encoding="utf-8")
    g = sum(len(x["decks"]) * len(x["field"]) * 20 for x in out)
    print(f"D5: {len(out)} pairs, {sum(len(x['decks']) for x in out)} decks, {g} games a deal seed")


def read_d5(seeds: list, base: Path = ROOT / "runs", planned: int = 0) -> list:
    """One subset on one body (runs/D5/decks.json says which). With planned = 0 this is the pilot's read: it prints the
    number of deal seeds that puts 2 SE of C at G / 4, G being D4's gain on this body. The band is read at the planned
    number of seeds, never before."""
    D = json.loads((base / "D5/decks.json").read_text(encoding="utf-8"))
    P = {x["p"]: x for x in D["pairs"]}
    Q = ("g1", "g2", "g3", "g4", "G", "C", "g1_card")
    L, per, pair_d, used = [f"D5: body {D['body']} (start to end), subset {D['subset']}, {len(P)} pairs"], {q: [] for q in Q}, {p: {q: [] for q in Q} for p in P}, []
    for s in seeds:
        f = base / f"D5/path-s{s}.json"
        if not f.exists():
            continue
        A, cell = scores(f)
        if not cell["complete"]:
            L.append(f"s{s}: the cell is not complete, not read")
            continue
        d = {q: [] for q in Q}
        for p, x in P.items():
            idx = {(dk["order"], dk["k"]): q for q, dk in enumerate(x["decks"])}
            k1, k2, k3 = x["steps"]
            for g in A.get(p, {}).values():
                if len(g) < len(x["decks"]):
                    continue
                at = lambda k: float(np.mean([g[idx[(o, k)]] for o in range(ORDERS)]))   # a step's score, the mean over the three orders
                s0, sn = g[idx[(None, 0)]], g[idx[(None, x["n"])]]
                v = {"g1": at(k1) - s0, "g2": at(k2) - at(k1), "g3": at(k3) - at(k2), "g4": sn - at(k3), "G": sn - s0}
                v["C"] = v["g4"] - v["g1"]
                v["g1_card"] = v["g1"] / k1
                for q in Q:
                    d[q].append(v[q]); pair_d[p][q].append(v[q])
        for q in Q:
            per[q].append(mse(d[q]))
        used.append(s)
        L.append(f"s{s} ({len(d['G'])} deals, {cell['games']} games, {cell['errors']} errors, {cell['seconds']} s): "
                 + " ".join(f"{q} {per[q][-1][0]:+.4f} (SE {per[q][-1][1]:.4f})" for q in ("g1", "g2", "g3", "g4", "G", "C")))
    if not used:
        return L
    n = len(used)
    if not planned:
        G4 = d4_gain(D["subset"], D["body"], base) / 4
        se1 = float(np.mean([r[1] for r in per["C"]])) * math.sqrt(n)        # the SE of C at one deal seed
        need = max(n, math.ceil((2 * se1 / G4) ** 2))
        games = sum(len(x["decks"]) * len(x["field"]) * 20 for x in P.values())
        return L + [f"D5 pilot: SE of C at one deal seed {se1:.4f}; D4's gain on this body {4 * G4:+.4f}, so 2 SE of C at most G / 4 = {G4:.4f} needs {need} seeds "
                    f"({need * games} games; two stages hold about 480000)" + (" | NOT RUN: more than two stages" if need * games > 480000 else "")]
    L.append(f"segments over {n} deal seeds (gain of each quarter of the block, the mean over 3 random orders): " + " | ".join(fmt(q, per[q]) for q in ("g1", "g2", "g3", "g4")))
    L.append("block and curvature: " + " | ".join(fmt(q, per[q]) for q in ("G", "C")))
    for p, x in P.items():
        if pair_d[p]["G"]:
            L.append(f"pair {x['pair']} (n {x['n']}, steps {x['steps']}, {len(pair_d[p]['G'])} deals): "
                     + " ".join(f"{q} {mse(pair_d[p][q])[0]:+.4f} (SE {mse(pair_d[p][q])[1]:.4f})" for q in ("g1", "g2", "g3", "g4", "G", "C")))
    (G, G_se, _), (C, C_se, _), (g1, g1_se, _), (gc, gc_se, _) = (over_seeds(per[q]) for q in ("G", "C", "g1", "g1_card"))
    half = lambda q: [float(np.mean([r[0] for r in h])) for h in (per[q][:n // 2], per[q][n // 2:]) if h]
    hC, h1 = half("C"), half("g1")
    L.append(f"first segment's gain per card moved {gc:+.5f} (SE {gc_se:.5f})" + (f" | games a single-card decision needs at the start deck for 2 SE, from D1's SE "
             f"{D1_SE} at 1,000 coupled games: {1000 * (2 * D1_SE / gc) ** 2:,.0f} (an estimate)" if gc > 0 else " | not above 0: no games estimate"))
    sameC = len(hC) == 2 and (all(z > 0 for z in hC) or all(z < 0 for z in hC))
    if n < planned:
        band = f"not read: {n} of {planned} deal seeds"
    elif not G > 2 * G_se:
        band = "G is not above 0 by 2 SE on these deals: no certified gain, the subset stops"
    elif C > 2 * C_se and sameC and C >= G / 4:
        band = "R-sets"
    elif C < -2 * C_se and sameC:
        band = "R-saturating"
    elif abs(C) + 2 * C_se < G / 4 and g1 > 2 * g1_se and all(z > 0 for z in h1):
        band = "R-additive"
    else:
        band = "between, no claim"
    L.append(f"D5 band: G {G:+.4f} above 0 by 2 SE {G > 2 * G_se}, G / 4 = {G / 4:.4f} | C {C:+.4f} (SE {C_se:.4f}), halves " + " ".join(f"{z:+.4f}" for z in hC)
             + f", C's 2-SE interval {C - 2 * C_se:+.4f} to {C + 2 * C_se:+.4f} | first segment {g1:+.4f} (SE {g1_se:.4f}), halves " + " ".join(f"{z:+.4f}" for z in h1)
             + f" | reads: {band}")
    return L


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--build", action="store_true", help="D4's decks")
    ap.add_argument("--build-d5", action="store_true", help="D5's decks, with --body and --pairs")
    ap.add_argument("--body", choices=["loop", "list"])
    ap.add_argument("--planned", type=int, default=0, help="D5's read: the number of deal seeds the pilot set (0: the pilot's read)")
    ap.add_argument("--row", choices=["D4", "D5"])
    ap.add_argument("--out")
    ap.add_argument("--game-seed", type=int)
    ap.add_argument("--games", type=int, default=20, help="deals a (deck, field deck) pair, even so seats balance (20: P3b's deals)")
    ap.add_argument("--workers", type=int, default=14)
    ap.add_argument("--pairs", choices=["trainer", "pokemon"], help="D4: one subset's pairs only (default: all)")
    ap.add_argument("--decks", type=int, nargs="+", help="D4: which of a pair's decks play (0 loop, 1 mirror, 2 list, 3 near-copy; default: all)")
    ap.add_argument("--read", nargs="+", help="a row (D4 or D5) and its deal seeds")
    ap.add_argument("--base", default=str(ROOT / "runs"), help="where the rows' folders are (a check of the readers on made-up cells)")
    a = ap.parse_args(argv)
    if a.build:
        build()
    elif a.build_d5:
        build_d5(a.body, a.pairs)
    elif a.read:
        emit(read_d4(a.read[1:], Path(a.base)) if a.read[0] == "D4" else read_d5(a.read[1:], Path(a.base), a.planned))
    else:
        run(a)


if __name__ == "__main__":
    main()

"""How many games does a swap decision need? (plan row D1; evaluation only, frozen judge)

A deck and its copy with k cards replaced by a basic Energy it cannot use each play a fixed field; the swap's price
is the difference of their scores. Three estimators of that difference on equal games:
  unpaired   the copy's games on other deals than the deck's
  same       the same deal seeds, both decks listed in pool order (the old loop's --select-paired): the swap shifts
             every card between the two names, so the shuffle deals another game
  coupled    the same deal seeds with the copy's new cards at the replaced cards' positions in the list: the shuffle
             is a permutation of positions (env/game.js), so every other card lands where it did
Acceptance (auditor A211): among coupled pairs whose planted card never left the deck or the face-down Prizes, the
share of games identical to the deck's own (winner, ending, turns, steps).

  .venv/Scripts/python -m rl.pair_bench --build                         # runs/D1/decks.json from the archived population
  .venv/Scripts/python -m rl.pair_bench --out runs/D1/s1.json --game-seed 4101
  .venv/Scripts/python -m rl.pair_bench --read runs/D1/s1.json runs/D1/s2.json
"""
import argparse
import hashlib
import json
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "runs" / "D1"
POP = "runs/archive-2026-11/screens/C171-W-s48/population_it0044.pt"   # W s48 at 44, the cell of log #1093
PILOT = "runs/baseline/C49-sd/model_it00199.pt"
KS, N_VAR, N_DECKS, N_FIELD = (1, 2, 4), 4, 3, 12
CLOCK = [20, 45]
ARMS = ("coupled", "same", "unpaired")


def build(seed: int = 41) -> None:
    """The 3 top decks of the population by its own recent score, the next 12 as the field, and each top deck's copies."""
    import torch
    from rl.decks import Pool
    from rl.metagame import recent_score
    pool = Pool()
    card = {c["fullName"]: c for c in pool.cards}
    order = lambda cards: sorted(cards, key=lambda c: (pool.id[c], c))          # pool order, as the loop lists a deck
    pop = torch.load(ROOT / POP, map_location="cpu", weights_only=False)["population"]
    ranked = sorted(pop, key=lambda a: -recent_score(a, 0.0))
    btype = {f: next(i for i, v in enumerate(c["provides"]) if v) for f, c in card.items() if c["superType"] == 3 and c["energyType"] == 0}
    rng = np.random.default_rng(seed)
    decks = []
    for a in ranked[:N_DECKS]:
        cards = order(list(a["deck"]))
        ptypes = {t for c in cards if card[c]["superType"] == 1 for t, v in enumerate(card[c]["types"]) if v and t != 0}
        free = sorted((cards.count(f), f) for f, t in btype.items() if t not in ptypes)   # off-type, fewest copies held first
        assert free, f"deck {a['id']}: no off-type basic Energy"
        plant = free[0][1]
        real = [i for i, c in enumerate(cards) if c not in btype]                # positions holding anything but a basic Energy
        copies = []
        for k in KS:
            for v in range(N_VAR):
                pos = sorted(rng.choice(real, k, replace=False).tolist())
                inplace = [plant if i in pos else c for i, c in enumerate(cards)]
                copies.append({"k": k, "v": v, "out": [cards[i] for i in pos], "pos": pos, "inplace": inplace, "canon": order(inplace)})
        decks.append({"id": a["id"], "score": round(recent_score(a, 0.0), 4), "cards": cards, "plant": plant, "held": cards.count(plant),
                      "copies": copies})
    field = [{"id": a["id"], "score": round(recent_score(a, 0.0), 4), "cards": order(list(a["deck"]))} for a in ranked[N_DECKS:N_DECKS + N_FIELD]]
    assert all(len(d["cards"]) == 60 for d in decks + field)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "decks.json").write_text(json.dumps({"source": POP, "seed": seed, "decks": decks, "field": field}, indent=1), encoding="utf-8")
    for d in decks:
        print(f"deck {d['id']} score {d['score']} plant {d['plant']} out, k=1: {[c['out'] for c in d['copies'] if c['k'] == 1]}")
    print(f"field: {[f['id'] for f in field]}")


def run(a) -> None:
    from rl import limits
    from rl.gpu_matrix import canon_of, chain_of, history_of, jobs_for, load_policy, shards_for
    from rl.remote import RemotePool
    from rl.swap_bench import hold
    out = ROOT / a.out
    D = json.loads((OUT / "decks.json").read_text(encoding="utf-8"))
    decks, field = D["decks"][: a.decks], D["field"]
    ks = [int(x) for x in a.ks.split(",")]

    def log(s):
        print(time.strftime("%Y-%m-%d %H:%M:%S ") + f"{out.stem}: {s}", flush=True)

    head = {"game_seed": a.game_seed, "games_a_pair": a.games, "clock": CLOCK, "pilot": PILOT, "decks": len(decks), "ks": ks, "workers": a.workers}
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
        for di, d in enumerate(decks):
            if di in cell["done"]:
                continue
            hold(log)
            t0 = time.time()
            copies = [c for c in d["copies"] if c["k"] in ks]
            # deck list of this chunk: the field, the deck, then each copy in place and in pool order
            L = [{"name": f"field {f['id']}", "cards": f["cards"]} for f in field] + [{"name": f"deck {d['id']}", "cards": d["cards"]}]
            pairs, keys, meta = [], [], {}
            for f in range(F):
                pairs.append((F, f)); keys.append(f); meta[(F, f, f)] = ("O", 0, 0)
            for ci, c in enumerate(copies):
                i_in, i_ca = len(L), len(L) + 1
                L += [{"name": f"deck {d['id']} k{c['k']} v{c['v']} in place", "cards": c["inplace"]},
                      {"name": f"deck {d['id']} k{c['k']} v{c['v']} pool order", "cards": c["canon"]}]
                for f in range(F):
                    for i, key, arm in ((i_in, f, "coupled"), (i_ca, f, "same"), (i_in, F * (1 + ci) + f, "unpaired")):
                        pairs.append((i, f)); keys.append(key); meta[(i, f, key)] = (arm, c["k"], c["v"])
            # deals keyed by (deck, key): the deck's own games and its copies' share key f, the unpaired arm has its own
            keys = [di * F * (1 + len(d["copies"])) + k for k in keys]
            meta = {(i, f, di * F * (1 + len(d["copies"])) + k): m for (i, f, k), m in meta.items()}
            jobs = jobs_for(len(L), a.games, a.game_seed, pairs=pairs, pair_keys=keys)
            by_seed = {(i, f, a.game_seed * 1000003 + key * a.games + g): (key, g) for (i, f), key in zip(pairs, keys) for g in range(a.games)}
            replies = []
            for shards in shards_for(jobs, workers, keyed=True):
                msgs = [{"cmd": "games", "encoding": "tokens", "decks": L, "jobs": s, "greedy": True, "concurrency": 64,
                         "valueAtTurn": 0, "history": history_of(models), "chain": chain_of(models), "canon": canon_of(models),
                         "roundTurns": CLOCK, "watch": [d["plant"]]} for s in shards]
                replies += rp.collect(msgs, models, "cuda")
            n = 0
            for r in (x for rep in replies for x in rep["results"]):
                key, g = by_seed[(r["i"], r["j"], r["seed"])]
                arm, k, v = meta[(r["i"], r["j"], key)]
                w = r["winner"]
                cell["results"].append({"d": di, "f": r["j"], "arm": arm, "k": k, "v": v, "g": g, "seed": r["seed"], "iSeat": r["iSeat"],
                                        "s": 1.0 if w == r["iSeat"] else 0.0 if w in (1, 2) else 0.5, "ending": r.get("ending"),
                                        "turns": r.get("turns"), "steps": r.get("steps"),
                                        # the planted copies still in the deck or face-down Prizes (the deck's own copies taken off)
                                        "left": None if not r.get("watched") else r["watched"][str(r["iSeat"])] - d["held"],
                                        "error": bool(r.get("error"))})
                cell["errors"] += bool(r.get("error"))
                n += 1
            assert n == len(jobs), (n, len(jobs))
            cell["games"] += n
            cell["seconds"] = round(cell["seconds"] + time.time() - t0, 1)
            cell["done"].append(di)
            cell["complete"] = len(cell["done"]) == len(decks)
            out.write_text(json.dumps(cell), encoding="utf-8")
            log(f"deck {d['id']} done, {cell['games']} games, {cell['errors']} errors, {cell['seconds']:.0f} s")
            if cell["errors"] > 0.02 * cell["games"]:
                log("STOP: game errors over 2%")
                sys.exit(2)
    finally:
        rp.close()


def read_cell(path: str, boot: int = 300) -> list:
    d = json.loads((ROOT / path).read_text(encoding="utf-8"))
    name, R = Path(path).stem, d["results"]
    O = {(x["d"], x["f"], x["g"]): x for x in R if x["arm"] == "O"}
    same_game = lambda x, o: (x["s"], x["ending"], x["turns"], x["steps"]) == (o["s"], o["ending"], o["turns"], o["steps"])
    rng = np.random.default_rng(1)
    L = [f"{name}: games {d['games']} errors {d['errors']} seconds {d['seconds']} decks {d['decks']} ks {d['ks']} games a pair {d['games_a_pair']} "
         f"complete {d['complete']}"]
    var_o = np.var([x["s"] for x in O.values()], ddof=1)
    for k in d["ks"] + ["all"]:
        diffs, uvar, umean = {arm: [] for arm in ARMS}, [], []
        ident = {arm: [0, 0, 0, 0] for arm in ("coupled", "same")}       # pairs, identical, never drawn, identical among never drawn
        for x in R:
            if x["arm"] == "O" or (k != "all" and x["k"] != k):
                continue
            if x["arm"] == "unpaired":
                continue
            o = O[(x["d"], x["f"], x["g"])]
            diffs[x["arm"]].append(((x["d"], x["k"], x["v"]), x["s"] - o["s"]))
            c = ident[x["arm"]]
            same, undrawn = same_game(x, o), x["left"] == x["k"]
            c[0] += 1; c[1] += same; c[2] += undrawn; c[3] += same and undrawn
        copies = sorted({(x["d"], x["k"], x["v"]) for x in R if x["arm"] != "O" and (k == "all" or x["k"] == k)})
        for cp in copies:                                   # unpaired: the copy's own deals against the deck's, per copy
            su = [x["s"] for x in R if x["arm"] == "unpaired" and (x["d"], x["k"], x["v"]) == cp]
            so = [x["s"] for x in O.values() if x["d"] == cp[0]]
            uvar.append(np.var(su, ddof=1) + np.var(so, ddof=1))
            umean.append(np.mean(su) - np.mean(so))

        def pooled_var(arm, pick=None):                     # the mean over copies of the within-copy variance of a pair's difference
            by = {}
            for cp, dv in diffs[arm]:
                by.setdefault(cp, []).append(dv)
            vs = []
            for cp, v in by.items():
                v = np.array(v)
                if pick is not None:
                    v = v[pick[cp]]
                vs.append(v.var(ddof=1))
            return float(np.mean(vs)), {cp: len(v) for cp, v in by.items()}

        vc, sizes = pooled_var("coupled")
        vs_, _ = pooled_var("same")
        vu = float(np.mean(uvar))
        ratios = []
        for _ in range(boot):                               # the same resampled deals for both arms (they share them)
            pick = {cp: rng.integers(n, size=n) for cp, n in sizes.items()}
            ratios.append(pooled_var("coupled", pick)[0] / max(pooled_var("same", pick)[0], 1e-12))
        lo, hi = np.percentile(ratios, [2.5, 97.5])
        n_pairs = len(diffs["coupled"])
        eff = {arm: float(np.mean([v for _, v in diffs[arm]])) for arm in ("coupled", "same")}
        eff["unpaired"] = float(np.mean(umean))
        se = {arm: float(np.sqrt(var / n_pairs)) for arm, var in (("coupled", vc), ("same", vs_), ("unpaired", vu))}
        tag = f"{name} k {k}"
        L.append(f"{tag}: pairs {n_pairs} copies {len(copies)} | price (copy minus deck) coupled {eff['coupled']:+.4f} (SE {se['coupled']:.4f}) "
                 f"same {eff['same']:+.4f} (SE {se['same']:.4f}) unpaired {eff['unpaired']:+.4f} (SE {se['unpaired']:.4f})")
        L.append(f"{tag}: SE of the price at 1000 games (500 a deck) coupled {np.sqrt(vc / 500):.4f} same {np.sqrt(vs_ / 500):.4f} "
                 f"unpaired {np.sqrt(vu / 500):.4f} | games for 2 SE at a 0.02 price: coupled {8 * vc / 0.02 ** 2:.0f} same {8 * vs_ / 0.02 ** 2:.0f} "
                 f"unpaired {8 * vu / 0.02 ** 2:.0f}")
        band = "effect (coupled needs <= 1/4)" if vc / vs_ <= 0.25 else "null (0.8-1.25)" if 0.8 <= vc / vs_ <= 1.25 else "between"
        L.append(f"{tag}: variance ratio coupled / same {vc / vs_:.3f} (95% {lo:.3f} to {hi:.3f}) same / unpaired {vs_ / vu:.3f} "
                 f"coupled / unpaired {vc / vu:.3f} | band: {band}")
        for arm in ("coupled", "same"):
            n, same, und, both = ident[arm]
            L.append(f"{tag}: {arm} pairs identical to the deck's game {same / n:.4f}; planted card never drawn {und / n:.4f}; "
                     f"identical among never drawn {both / max(und, 1):.4f} ({both} of {und})")
    L.append(f"{name}: variance of one game's score, the deck's own games {var_o:.4f}")
    return L


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--build", action="store_true", help="write runs/D1/decks.json from the archived population")
    ap.add_argument("--out", help="the cell's file; a stopped cell resumes from it")
    ap.add_argument("--game-seed", type=int, default=4101)
    ap.add_argument("--games", type=int, default=40, help="deals a (deck, field deck) pair, even so seats balance")
    ap.add_argument("--decks", type=int, default=N_DECKS, help="the first N decks only (a timed pilot)")
    ap.add_argument("--ks", default="1,2,4")
    ap.add_argument("--workers", type=int, default=14)
    ap.add_argument("--read", nargs="+")
    a = ap.parse_args(argv)
    if a.build:
        build()
    elif a.read:
        L = [l for p in a.read for l in read_cell(p)]
        for l in L:
            print(l)
        print("checksum " + hashlib.sha256("\n".join(L).encode()).hexdigest()[:12] + f" ({len(L)} lines)")
    else:
        run(a)


if __name__ == "__main__":
    main()

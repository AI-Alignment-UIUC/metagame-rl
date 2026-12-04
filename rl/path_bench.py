"""Is the path from a loop deck to its nearest list uphill all the way, or is there a valley? (plan row D0; evaluation
only: the lists end the path and train nothing)

Each of D1's 3 start decks (the top decks of the archived W s48 population at 44) is walked to its nearest list (fewest
differing cards) by moving k = 4, 8, 16, 32 and all differing cards, in 3 random orders and 1 grouped order (an
evolution line together with the basic Energy of its type, then other Energy, then Trainers). Every step deck plays
D1's field of 12 on the same deals, so steps are read as paired differences; a step's new cards sit at the replaced
cards' list positions (D1: the paired difference's variance is lower that way).

  .venv/Scripts/python -m rl.path_bench --build
  .venv/Scripts/python -m rl.path_bench --out runs/D0/s1.json --game-seed 4201
  .venv/Scripts/python -m rl.path_bench --read runs/D0/s1.json runs/D0/s2.json
  .venv/Scripts/python -m rl.path_bench --out runs/D0/fresh.json --game-seed 4203 --lowest runs/D0/s1.json runs/D0/s2.json
"""
import argparse
import collections
import hashlib
import json
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "runs" / "D0"
D1 = ROOT / "runs" / "D1" / "decks.json"
LISTS = ROOT / "runs" / "baseline" / "lists-4T4E" / "lists.json"
PILOT = "runs/baseline/C49-sd/model_it00199.pt"
STEPS, N_RANDOM, CLOCK = (4, 8, 16, 32), 3, [20, 45]


def build(seed: int = 42) -> None:
    from rl.decks import Pool
    pool = Pool()
    card = {c["fullName"]: c for c in pool.cards}
    by_name = {}
    for c in pool.cards:
        if c["superType"] == 1:
            by_name.setdefault(c["name"], c)

    def root(c):                                         # the Basic at the bottom of a Pokemon's line, by name
        seen = set()
        while c.get("evolvesFrom") and c["evolvesFrom"] in by_name and c["name"] not in seen:
            seen.add(c["name"])
            c = by_name[c["evolvesFrom"]]
        return c["name"]

    def grouped(cards):
        """Lines (most cards first), each followed by the basic Energy of its types; then other Energy; then Trainers."""
        cards = sorted(cards)
        lines = collections.defaultdict(list)
        for c in cards:
            if card[c]["superType"] == 1:
                lines[root(card[c])].append(c)
        energy = [c for c in cards if card[c]["superType"] == 3]
        out = []
        for r in sorted(lines, key=lambda r: (-len(lines[r]), r)):
            out += lines[r]
            types = {t for c in lines[r] for t, v in enumerate(card[c]["types"]) if v and t != 0}
            mine = [c for c in energy if card[c]["energyType"] == 0 and any(v and t in types for t, v in enumerate(card[c]["provides"]))]
            for c in mine:
                energy.remove(c)
            out += mine
        return out + energy + [c for c in cards if card[c]["superType"] == 2]

    D = json.loads(D1.read_text(encoding="utf-8"))
    L = json.loads(LISTS.read_text(encoding="utf-8"))
    rng = np.random.default_rng(seed)
    decks = []
    for d in D["decks"]:
        cnt = collections.Counter(d["cards"])
        gap = lambda l: sum((cnt - collections.Counter(l["cards"])).values())
        li = min(range(len(L)), key=lambda i: (gap(L[i]), i))
        outs = sorted((cnt - collections.Counter(L[li]["cards"])).elements())
        ins = sorted((collections.Counter(L[li]["cards"]) - cnt).elements())
        n = len(outs)
        ks = [k for k in STEPS if k < n] + [n]

        def path(o, i):
            """Step decks: the first k pairs applied, each new card at the position of the card it replaces."""
            cards, steps, free = list(d["cards"]), {}, {}
            for p, c in enumerate(cards):
                free.setdefault(c, []).append(p)
            for q, (co, ci) in enumerate(zip(o, i), 1):
                cards[free[co].pop()] = ci
                if q in ks:
                    steps[q] = list(cards)
            return steps

        orders = []
        for r in range(N_RANDOM):
            for _ in range(500):
                o, i = [outs[q] for q in rng.permutation(n)], [ins[q] for q in rng.permutation(n)]
                st = path(o, i)
                if all(pool.legal(pool.vector(s)) for s in st.values()):
                    break
            else:
                raise SystemExit(f"deck {d['id']}: no legal random order in 500 draws")
            orders.append({"order": f"random{r + 1}", "out": o, "in": i, "steps": {str(k): v for k, v in st.items()}})
        st = path(grouped(outs), grouped(ins))
        orders.append({"order": "grouped", "out": grouped(outs), "in": grouped(ins), "steps": {str(k): v for k, v in st.items()},
                       "legal": [bool(pool.legal(pool.vector(s))) for s in st.values()]})
        assert sorted(st[n]) == sorted(L[li]["cards"])
        decks.append({"id": d["id"], "cards": d["cards"], "list": li, "list_name": L[li]["name"], "differ": n, "ks": ks, "orders": orders})
        print(f"deck {d['id']}: nearest list {L[li]['name']} ({n} cards differ), steps {ks}, grouped steps legal {orders[-1]['legal']}")
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "paths.json").write_text(json.dumps({"seed": seed, "decks": decks, "field": D["field"]}, indent=1), encoding="utf-8")


def step_decks(d: dict) -> list:
    """(order, k, cards) for every deck of a start deck's paths; k 0 (the start) and the endpoint are shared by the orders."""
    out = [("start", 0, d["cards"])]
    for o in d["orders"]:
        for k, cards in o["steps"].items():
            if int(k) < d["differ"]:
                out.append((o["order"], int(k), cards))
    return out + [("end", d["differ"], d["orders"][0]["steps"][str(d["differ"])])]


def run(a, only=None) -> None:
    """only: {(deck index, order, k)} to play (the fresh-deal re-score); default every step deck."""
    from rl import limits
    from rl.gpu_matrix import canon_of, chain_of, history_of, jobs_for, load_policy, shards_for
    from rl.remote import RemotePool
    from rl.swap_bench import hold
    out = ROOT / a.out
    P = json.loads((OUT / "paths.json").read_text(encoding="utf-8"))
    field = P["field"]

    def log(s):
        print(time.strftime("%Y-%m-%d %H:%M:%S ") + f"{out.stem}: {s}", flush=True)

    head = {"game_seed": a.game_seed, "games_a_pair": a.games, "clock": CLOCK, "pilot": PILOT, "workers": a.workers,
            "only": sorted(map(list, only)) if only else None}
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
        for di, d in enumerate(P["decks"]):
            if di in cell["done"]:
                continue
            hold(log)
            t0 = time.time()
            sd = [x for x in step_decks(d) if not only or (di, x[0], x[1]) in only]
            L = [{"name": f"field {f['id']}", "cards": f["cards"]} for f in field] + \
                [{"name": f"deck {d['id']} {o} k{k}", "cards": c} for o, k, c in sd]
            pairs = [(F + q, f) for q in range(len(sd)) for f in range(F)]
            keys = [di * F + f for _ in sd for f in range(F)]           # every step deck of a start deck meets a field deck on the same deals
            jobs = jobs_for(len(L), a.games, a.game_seed, pairs=pairs, pair_keys=keys)
            replies = []
            for shards in shards_for(jobs, workers, keyed=True):
                msgs = [{"cmd": "games", "encoding": "tokens", "decks": L, "jobs": s, "greedy": True, "concurrency": 64, "valueAtTurn": 0,
                         "history": history_of(models), "chain": chain_of(models), "canon": canon_of(models), "roundTurns": CLOCK} for s in shards]
                replies += rp.collect(msgs, models, "cuda")
            n = 0
            for r in (x for rep in replies for x in rep["results"]):
                o, k, _ = sd[r["i"] - F]
                w = r["winner"]
                cell["results"].append({"d": di, "order": o, "k": k, "f": r["j"], "seed": r["seed"],
                                        "s": 1.0 if w == r["iSeat"] else 0.0 if w in (1, 2) else 0.5, "ending": r.get("ending"),
                                        "error": bool(r.get("error"))})
                cell["errors"] += bool(r.get("error"))
                n += 1
            assert n == len(jobs)
            cell["games"] += n
            cell["seconds"] = round(cell["seconds"] + time.time() - t0, 1)
            cell["done"].append(di)
            cell["complete"] = len(cell["done"]) == len(P["decks"])
            out.write_text(json.dumps(cell), encoding="utf-8")
            log(f"deck {d['id']} done ({len(sd)} step decks), {cell['games']} games, {cell['errors']} errors, {cell['seconds']:.0f} s")
            if cell["errors"] > 0.02 * cell["games"]:
                log("STOP: game errors over 2%")
                sys.exit(2)
    finally:
        rp.close()


def paths_of(path: str) -> dict:
    """{(deck, order): [(k, mean score, {deal: score})]} with the shared start and endpoint in every order's path."""
    cell = json.loads((ROOT / path).read_text(encoding="utf-8"))
    by = {}
    for x in cell["results"]:
        by.setdefault((x["d"], x["order"], x["k"]), {})[(x["f"], x["seed"])] = x["s"]
    out = {}
    for (d, o, k), g in by.items():
        if o in ("start", "end"):
            continue
        out.setdefault((d, o), []).append((k, g))
    for (d, o), steps in out.items():
        for (d2, o2, k), g in by.items():
            if d2 == d and o2 in ("start", "end"):
                steps.append((k, g))
        steps.sort(key=lambda s: s[0])
    return cell, out


def paired(a: dict, b: dict):
    """Mean and SE of a - b over the deals both have."""
    v = np.array([a[k] - b[k] for k in a if k in b])
    return float(v.mean()), float(v.std(ddof=1) / np.sqrt(len(v)))


def read(paths: list) -> list:
    P = json.loads((OUT / "paths.json").read_text(encoding="utf-8"))
    L, dips, gains = [], {}, {}
    for path in paths:
        cell, by = paths_of(path)
        name = Path(path).stem
        L.append(f"{name}: games {cell['games']} errors {cell['errors']} seconds {cell['seconds']} games a pair {cell['games_a_pair']} complete {cell['complete']}")
        ses = []
        for (d, o), steps in sorted(by.items()):
            start, score = steps[0][1], [float(np.mean(list(g.values()))) for _, g in steps]
            cells, dip = [], None
            for q in range(1, len(steps)):
                best = max(range(q), key=lambda j: score[j])                     # the best earlier step on this path
                m, se = paired(steps[q][1], steps[best][1])
                ms, ss = paired(steps[q][1], start)
                ses.append(se)
                cells.append(f"k{steps[q][0]} {score[q]:.4f} (vs start {ms:+.4f} SE {ss:.4f}; vs best earlier k{steps[best][0]} {m:+.4f} SE {se:.4f})")
                if m < -2 * se and (dip is None or m / se < dip[2]):
                    dip = (steps[q][0], steps[best][0], m / se, m)
            dips[(name, d, o)] = dip
            gains[(name, d)] = paired(steps[-1][1], start)
            L.append(f"{name} deck {P['decks'][d]['id']} {o}: start {score[0]:.4f} | " + " | ".join(cells)
                     + (f" | DIP at k{dip[0]} ({dip[3]:+.4f}, {dip[2]:.1f} SE below k{dip[1]})" if dip else " | no dip"))
        g = [gains[(name, d)][0] for d in range(len(P["decks"])) if (name, d) in gains]
        L.append(f"{name}: endpoint gain (the list minus the start deck, paired) " + " ".join(
            f"deck {P['decks'][d]['id']} {gains[(name, d)][0]:+.4f} (SE {gains[(name, d)][1]:.4f})" for d in range(len(P["decks"])) if (name, d) in gains)
            + f" | mean {np.mean(g):+.4f} | smallest detectable dip (2 paired SE, median over steps) {2 * np.median(ses):.4f}")
    names = [Path(p).stem for p in paths]
    for d in range(len(P["decks"])):
        row = []
        for o in [f"random{r + 1}" for r in range(N_RANDOM)] + ["grouped"]:
            row.append(f"{o} " + "/".join("dip" if dips.get((n, d, o)) else "none" if (n, d, o) in dips else "-" for n in names))
        L.append(f"dips by seed ({'/'.join(names)}), deck {P['decks'][d]['id']}: " + "; ".join(row))
    return L


def lowest(paths: list) -> set:
    """Per path that dips at every given seed: its lowest step (at the first seed) and the best earlier step it is read against."""
    P = json.loads((OUT / "paths.json").read_text(encoding="utf-8"))
    found = {}
    for path in paths:
        _, by = paths_of(path)
        for (d, o), steps in by.items():
            score = [float(np.mean(list(g.values()))) for _, g in steps]
            worst = None
            for q in range(1, len(steps)):
                best = max(range(q), key=lambda j: score[j])
                m, se = paired(steps[q][1], steps[best][1])
                if m < -2 * se and (worst is None or m / se < worst[0]):
                    worst = (m / se, steps[q][0], steps[best][0])
            found.setdefault((d, o), []).append(worst)
    only, pairs = set(), []
    for (d, o), ws in sorted(found.items()):
        if all(ws) and len(ws) == len(paths):
            n = P["decks"][d]["differ"]
            name = lambda k: "start" if k == 0 else "end" if k == n else o
            pairs.append([d, o, ws[0][1], ws[0][2]])
            only |= {(d, name(ws[0][1]), ws[0][1]), (d, name(ws[0][2]), ws[0][2])}
    (OUT / "fresh-pairs.json").write_text(json.dumps(pairs), encoding="utf-8")
    return only


def read_fresh(path: str) -> list:
    """The dips that showed at both seeds, on fresh deals: the lowest step minus the step it was read against."""
    P = json.loads((OUT / "paths.json").read_text(encoding="utf-8"))
    cell = json.loads((ROOT / path).read_text(encoding="utf-8"))
    by = {}
    for x in cell["results"]:
        by.setdefault((x["d"], x["k"]), {})[(x["f"], x["seed"])] = x["s"]
    L = [f"{Path(path).stem}: games {cell['games']} errors {cell['errors']} seconds {cell['seconds']} (fresh deals, game seed {cell['game_seed']})"]
    for d, o, k, ref in json.loads((OUT / "fresh-pairs.json").read_text(encoding="utf-8")):
        m, se = paired(by[(d, k)], by[(d, ref)])
        L.append(f"{Path(path).stem} deck {P['decks'][d]['id']} {o}: k{k} minus k{ref} on fresh deals {m:+.4f} (SE {se:.4f}, {m / se:+.1f} SE) "
                 f"{'dip confirmed' if m < -2 * se else 'not confirmed'}")
    return L


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--build", action="store_true", help="write runs/D0/paths.json")
    ap.add_argument("--out", help="the cell's file; a stopped cell resumes from it")
    ap.add_argument("--game-seed", type=int, default=4201)
    ap.add_argument("--games", type=int, default=42, help="deals a (step deck, field deck) pair: 504 games a deck")
    ap.add_argument("--workers", type=int, default=14)
    ap.add_argument("--lowest", nargs="+", help="with --out: re-score on these deals only the lowest step (and its reference) of paths that dip in all the given cells")
    ap.add_argument("--read", nargs="+")
    a = ap.parse_args(argv)
    if a.build:
        build()
    elif a.read:
        fresh = [p for p in a.read if Path(p).stem == "fresh"]
        L = read([p for p in a.read if p not in fresh]) + [l for p in fresh for l in read_fresh(p)]
        for l in L:
            print(l)
        print("checksum " + hashlib.sha256("\n".join(L).encode()).hexdigest()[:12] + f" ({len(L)} lines)")
    elif a.lowest:
        only = lowest(a.lowest)
        if not only:
            return print("no path dips at every given seed: nothing to re-score")
        run(a, only)
    else:
        run(a)


if __name__ == "__main__":
    main()

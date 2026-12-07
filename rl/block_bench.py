"""Which player prices a list above its own near-copy that lacks the list's last Trainer block? (plan row P3b;
evaluation only: nothing is trained and no list reaches the method)

Primary pairs, by a rule fixed before any read: the first list of each of the 8 archetypes in file order, its nearest
deck in the archived W s48 population at 44 (fewest differing cards), and the near-copy = the list with its differing
Trainers replaced, card for card, by the loop deck's differing Trainers (short of those, by the loop deck's other
differing cards: lines with their Energy first, then other Energy, as rl/path_bench.py orders them). Lead-only pairs:
D0's three lists against the grouped step short of them. A list and its near-copy meet every field deck on the same
deals; the price of the block is list minus near-copy, paired by deal.

  .venv/Scripts/python -m rl.block_bench --build
  .venv/Scripts/python -m rl.block_bench --out runs/P3b/greedy-lists-s1.json --field lists --game-seed 8101
  .venv/Scripts/python -m rl.block_bench --read greedy 1 2 3 4
"""
import argparse
import collections
import hashlib
import json
import re
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "runs" / "P3b"
POP = "runs/archive-2026-11/screens/C171-W-s48/population_it0044.pt"
LISTS = ROOT / "runs" / "baseline" / "lists-4T4E" / "lists.json"
PILOT = "runs/baseline/C49-sd/model_it00199.pt"
CLOCK = [20, 45]


def build() -> None:
    import torch
    from rl.decks import Pool
    pool = Pool()
    card = {c["fullName"]: c for c in pool.cards}
    by_name = {}
    for c in pool.cards:
        if c["superType"] == 1:
            by_name.setdefault(c["name"], c)

    def root(c):
        seen = set()
        while c.get("evolvesFrom") and c["evolvesFrom"] in by_name and c["name"] not in seen:
            seen.add(c["name"])
            c = by_name[c["evolvesFrom"]]
        return c["name"]

    def grouped(cards):                                  # rl/path_bench.py's order: lines with their Energy, other Energy, Trainers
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

    L = json.loads(LISTS.read_text(encoding="utf-8"))
    pop = torch.load(ROOT / POP, map_location="cpu", weights_only=False)["population"]
    first = {}
    for i, d in enumerate(L):
        first.setdefault(re.search(r"\(([^)]*)\)\s*$", d["name"]).group(1), i)
    pairs = []
    for arch, li in first.items():
        cards = list(L[li]["cards"])
        cl = collections.Counter(cards)
        gap = lambda a: sum((cl - collections.Counter(a["deck"])).values())
        a = min(pop, key=lambda a: (gap(a), a["id"]))
        cd = collections.Counter(a["deck"])
        loop_only = list((cd - cl).elements())
        queue = sorted(c for c in loop_only if card[c]["superType"] == 2) + [c for c in grouped(loop_only) if card[c]["superType"] != 2]
        out_pos = []
        need = cl - cd                                   # the list's differing cards; its Trainers among them leave
        for p, c in enumerate(cards):
            if card[c]["superType"] == 2 and need[c] > 0:
                need[c] -= 1
                out_pos.append(p)
        near = [c for p, c in enumerate(cards) if p not in out_pos]
        added = []
        for c in queue:
            if len(added) == len(out_pos):
                break
            if pool.legal(pool.vector(near + added + [c] + ["Fighting Energy BS"] * (60 - len(near) - len(added) - 1))):
                added.append(c)
        if len(added) < len(out_pos):
            print(f"{arch}: SKIPPED, the loop deck gives {len(added)} of {len(out_pos)} cards")
            continue
        deck = list(cards)
        for p, c in zip(out_pos, added):
            deck[p] = c                                  # the new card at the replaced card's list position (D1)
        assert pool.legal(pool.vector(deck)) and len(deck) == 60
        pairs.append({"pair": arch, "kind": "primary", "list": li, "list_name": L[li]["name"], "loop_deck": a["id"], "differ": gap(a),
                      "out": [cards[p] for p in out_pos], "in": added, "cards": cards, "near": deck})
        print(f"{arch}: list {li} {L[li]['name']}; loop deck {a['id']} ({gap(a)} cards differ); {len(out_pos)} Trainers out, in: "
              f"{sum(card[c]['superType'] == 2 for c in added)} Trainers, {sum(card[c]['superType'] == 1 for c in added)} Pokemon, "
              f"{sum(card[c]['superType'] == 3 for c in added)} Energy")
    P = json.loads((ROOT / "runs/D0/paths.json").read_text(encoding="utf-8"))
    for d, k in zip(P["decks"], (16, 32, 32)):            # D0's lead: the grouped step short of the list
        g = next(o for o in d["orders"] if o["order"] == "grouped")
        end, near = g["steps"][str(d["differ"])], g["steps"][str(k)]
        pairs.append({"pair": f"D0 deck {d['id']} grouped k{k}", "kind": "lead", "list": d["list"], "list_name": d["list_name"], "loop_deck": d["id"],
                      "differ": d["differ"], "out": g["in"][k:], "in": g["out"][k:], "cards": end, "near": near})
    OUT.mkdir(parents=True, exist_ok=True)
    fields = {"lists": [{"name": d["name"], "cards": d["cards"]} for d in L],
              "d0": [{"name": f"field {f['id']}", "cards": f["cards"]} for f in P["field"]]}
    (OUT / "pairs.json").write_text(json.dumps({"pairs": pairs, "fields": fields}, indent=1), encoding="utf-8")
    print(f"{sum(p['kind'] == 'primary' for p in pairs)} primary pairs, {sum(p['kind'] == 'lead' for p in pairs)} lead-only pairs")


def run(a) -> None:
    from rl import limits
    from rl.gpu_matrix import GpuMatrix, load_policy
    from rl.remote import RemotePool
    from rl.swap_bench import hold
    out = ROOT / a.out
    B = json.loads((OUT / "pairs.json").read_text(encoding="utf-8"))
    field, pairs_ = B["fields"][a.field], B["pairs"]
    search = json.loads(a.search) if a.search else None

    def log(s):
        print(time.strftime("%Y-%m-%d %H:%M:%S ") + f"{out.stem}: {s}", flush=True)

    head = {"field": a.field, "game_seed": a.game_seed, "games_a_pair": a.games, "clock": CLOCK, "pilot": PILOT, "search": search,
            "head": a.head, "workers": a.workers, **({"kind": a.kind} if a.kind else {})}
    todo = [pi for pi, p in enumerate(pairs_) if not a.kind or p["kind"] == a.kind]   # the search cells play the primary pairs only (the row)
    cell = json.loads(out.read_text(encoding="utf-8")) if out.exists() else None
    if cell and cell["complete"]:
        return log("already complete")
    assert not cell or {k: cell[k] for k in head} == head, "the saved cell was run with other settings"
    cell = cell or {**head, "done": [], "games": 0, "errors": 0, "seconds": 0.0, "search_stats": {}, "complete": False, "results": []}
    workers = limits.cap_workers(a.workers)
    limits.apply("cuda", workers)
    model, _ = load_policy(PILOT, "cuda")
    if a.head:
        from rl.outcome_head import wrap
        model = wrap(model, a.head)
    rp = RemotePool(workers)
    rp.pace = 0.25
    F = len(field)
    try:
        gm = GpuMatrix.attach(model, rp, workers, device="cuda")
        for pi, p in enumerate(pairs_):
            if pi in cell["done"] or pi not in todo:
                continue
            hold(log)
            t0 = time.time()
            decks = field + [{"name": p["list_name"], "cards": p["cards"]}, {"name": p["pair"] + " near-copy", "cards": p["near"]}]
            pairs = [(F + q, f) for q in (0, 1) for f in range(F)]
            # The list and its near-copy meet a field deck on the same deals. A deal's seed is seed * 1000003 + key * games + g, so a
            # cell with fewer deals scales its key by 20 / games and plays the first deals of the 20-deal greedy cell (log #1204).
            assert 20 % a.games == 0, "deals a pair-opponent must divide 20, so that the cell shares the greedy cell's deals"
            keys = [(pi * 64 + f) * (20 // a.games) for _ in (0, 1) for f in range(F)]
            gm.play(decks, a.games, a.game_seed, pairs=pairs, pair_keys=keys, round_turns=CLOCK, search=search)
            for r in gm.results:
                w = r["winner"]
                cell["results"].append({"p": pi, "near": r["i"] - F, "f": r["j"], "seed": r["seed"], "iSeat": r["iSeat"],
                                        "s": 1.0 if w == r["iSeat"] else 0.0 if w in (1, 2) else 0.5, "ending": r.get("ending"),
                                        "error": bool(r.get("error"))})
            for q, v in (gm.last.get("search") or {}).items():
                if isinstance(v, (int, float)):
                    cell["search_stats"][q] = cell["search_stats"].get(q, 0) + v
            cell["games"] += gm.last["games"]
            cell["errors"] += gm.last["errors"]
            cell["seconds"] = round(cell["seconds"] + time.time() - t0, 1)
            cell["done"].append(pi)
            cell["complete"] = set(todo) <= set(cell["done"])
            out.write_text(json.dumps(cell), encoding="utf-8")
            st = cell["search_stats"]
            log(f"pair {p['pair']} done, {cell['games']} games, {cell['errors']} errors, {cell['seconds']:.0f} s"
                + (f", lines {st.get('lines', 0):.0f}, capped {st.get('capped', 0):.0f}" if search else ""))
            if cell["errors"] > 0.02 * cell["games"]:
                log("STOP: game errors over 2%")
                sys.exit(2)
            if search and st.get("capped", 0) > 0.01 * max(st.get("lines", 0), 1):
                log("STOP: over 1% of lines cut at maxSteps")
                sys.exit(4)
    finally:
        rp.close()


def diffs(path: Path) -> dict:
    """{pair index: {(f, deal seed): list minus near-copy}} and the cell."""
    cell = json.loads(path.read_text(encoding="utf-8"))
    by = {}
    for x in cell["results"]:
        by.setdefault((x["p"], x["f"], x["seed"]), {})[x["near"]] = x["s"]
    out = {}
    for (p, f, seed), g in by.items():
        if 0 in g and 1 in g:
            out.setdefault(p, {})[(f, seed)] = g[0] - g[1]
    return out, cell


def mse(v) -> tuple:
    v = np.asarray(v, float)
    return float(v.mean()), float(v.std(ddof=1) / np.sqrt(len(v)))


def read(player: str, seeds: list) -> list:
    B = json.loads((OUT / "pairs.json").read_text(encoding="utf-8"))
    kinds = [p["kind"] for p in B["pairs"]]
    L, per = [], {}                                      # per[(field, kind)] = [(seed, mean, se)]
    cells = {}
    for field in ("lists", "d0"):
        for s in seeds:
            f = OUT / f"{player}-{field}-s{s}.json"
            if not f.exists():
                continue
            D, cell = diffs(f)
            cells[(field, s)] = D
            r = cell["results"]
            L.append(f"{f.stem}: games {cell['games']} errors {cell['errors']} seconds {cell['seconds']} complete {cell['complete']} | ends "
                     + " ".join(f"{e} {np.mean([x['ending'] == e for x in r]):.4f}" for e in ("time", "prizes", "deck-out", "no-pokemon")))
            for kind in ("primary", "lead"):
                v = [d for p, g in D.items() if kinds[p] == kind for d in g.values()]
                if v:
                    m, se = mse(v)
                    per.setdefault((field, kind), []).append((s, m, se))
                    L.append(f"{f.stem} {kind} pairs pooled: list minus near-copy {m:+.4f} (SE {se:.4f}, {len(v)} paired deals)")
            for p, g in sorted(D.items()):
                m, se = mse(list(g.values()))
                L.append(f"{f.stem} pair {B['pairs'][p]['pair']} ({kinds[p]}): {m:+.4f} (SE {se:.4f})")
    for (field, kind), rows in per.items():
        m = np.mean([r[1] for r in rows])
        se = np.sqrt(sum(r[2] ** 2 for r in rows)) / len(rows)
        L.append(f"{player} {field} field, {kind} pairs over {len(rows)} deal seeds: list minus near-copy {m:+.4f} (SE {se:.4f}) per seed "
                 + " ".join(f"{r[1]:+.4f}" for r in rows) + f" | {'below 0 by more than 2 SE, same sign at every seed' if m < -2 * se and all(r[1] < 0 for r in rows) else 'above 0 by more than 2 SE, same sign at every seed' if m > 2 * se and all(r[1] > 0 for r in rows) else 'within 2 SE or mixed signs'}")
    for kind in ("primary", "lead"):                      # the field alone, at this player: lists' field minus D0's field, per seed
        a, b = per.get(("lists", kind), []), {r[0]: r for r in per.get(("d0", kind), [])}
        rows = [(r[0], r[1] - b[r[0]][1], float(np.hypot(r[2], b[r[0]][2]))) for r in a if r[0] in b]
        if rows:
            m, se = np.mean([r[1] for r in rows]), np.sqrt(sum(r[2] ** 2 for r in rows)) / len(rows)
            same = all(r[1] > 0 for r in rows) or all(r[1] < 0 for r in rows)
            L.append(f"{player} {kind} pairs, the lists' field minus D0's field: {m:+.4f} (SE {se:.4f}) per seed " + " ".join(f"{r[1]:+.4f}" for r in rows)
                     + f" | {'beyond 2 SE, same sign at every seed' if abs(m) > 2 * se and same else 'within 2 SE or mixed signs'}")
    return L


def compare(player: str, base: str, seeds: list) -> list:
    """A search player's list-minus-near-copy against another player's on the same deals (the lists' field)."""
    B = json.loads((OUT / "pairs.json").read_text(encoding="utf-8"))
    kinds = [p["kind"] for p in B["pairs"]]
    L = []
    for kind in ("primary", "lead"):
        rows = []
        for s in seeds:
            fa, fb = OUT / f"{player}-lists-s{s}.json", OUT / f"{base}-lists-s{s}.json"
            if not (fa.exists() and fb.exists()):
                continue
            A, Bd = diffs(fa)[0], diffs(fb)[0]
            v = [A[p][k] - Bd[p][k] for p in A if p in Bd and kinds[p] == kind for k in A[p] if k in Bd[p]]
            if v:
                rows.append((s, *mse(v), len(v)))
        if rows:
            m, se = np.mean([r[1] for r in rows]), np.sqrt(sum(r[2] ** 2 for r in rows)) / len(rows)
            same = all(r[1] > 0 for r in rows) or all(r[1] < 0 for r in rows)
            L.append(f"{player} minus {base}, {kind} pairs, same deals: {m:+.4f} (SE {se:.4f}) per seed " + " ".join(f"{r[1]:+.4f} (n {r[3]})" for r in rows)
                     + f" | {'beyond 2 SE, same sign at every seed' if abs(m) > 2 * se and same else 'within 2 SE or mixed signs'}")
    return L


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--build", action="store_true")
    ap.add_argument("--out")
    ap.add_argument("--field", choices=["lists", "d0"], default="lists")
    ap.add_argument("--game-seed", type=int, default=8101)
    ap.add_argument("--games", type=int, default=20, help="deals a (deck, field deck) pair, even so seats balance")
    ap.add_argument("--search", default="", help="JSON for env/agents.js PolicySearchAgent on both seats (empty: greedy)")
    ap.add_argument("--head", default="", help="an outcome head on the pilot (V4), for a search with \"leaf\": \"seat\"")
    ap.add_argument("--workers", type=int, default=14)
    ap.add_argument("--kind", choices=["primary", "lead"], help="play only the pairs of this kind (default: all)")
    ap.add_argument("--read", nargs="+", help="a player's name (the cells' file prefix) and its deal seeds")
    ap.add_argument("--compare", nargs="+", help="player, base player, deal seeds: paired difference on the same deals")
    a = ap.parse_args(argv)
    if a.build:
        return build()
    if a.read or a.compare:
        L = read(a.read[0], a.read[1:]) if a.read else compare(a.compare[0], a.compare[1], a.compare[2:])
        for l in L:
            print(l)
        return print("checksum " + hashlib.sha256("\n".join(L).encode()).hexdigest()[:12] + f" ({len(L)} lines)")
    run(a)


if __name__ == "__main__":
    main()

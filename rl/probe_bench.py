"""Plan row P3c (A214's RESEARCH CALL, approved with a change in A214 addendum 1; evaluation only): where level D climbs,
does the affordable searched judge still put a basic Energy above the lists' tempo staples?

Two bases, fixed by rules before any game (`--build`, which prints every choice):
  primary: the deck of the archived W s48 population at 44 nearest that population's median Pokemon / Trainer / Energy
    (fewest summed absolute differences, ties by the population's recent score), against D0's field less that deck. Its
    tempo copy replaces 4 of its basic Energy (taken in proportion to its basic types by largest remainder, the first
    copies of each type in list order) by one each of the four non-draw staples played by the most of the 24 lists, ties
    by copies, a staple the deck already holds at 4 replaced by the next in that order; its draw copy puts 2 Professor
    Oak and 2 Bill on the same 4 positions.
  second: the first list in file order that holds at least one of each of the four staples, 2 Oak, 2 Bill and 4 basic
    Energy, against the other 23 lists. Its tempo cut replaces one each of the four staples by 4 basic Energy in
    proportion to its basic types; its draw cut does the same to 2 Oak and 2 Bill.
Every version of a base meets a field deck on the same deals (the swapped cards at the replaced positions), and the same
starting deals for every player. Players: greedy; one-turn top-4 search with the seat leaf (V4's head); one-turn
full-width search with the seat leaf (stages 3-4, the primary base and its tempo copy only). A log-only hook
(env/tools/playrate_worker.js) counts the Trainers' plays where legal, a diagnosis.

  .venv/Scripts/python -m rl.probe_bench --build
  .venv/Scripts/python -m rl.probe_bench --base primary --player top4 --game-seed 9101 --out runs/P3c/primary-top4-s1.json
  .venv/Scripts/python -m rl.probe_bench --read 9101 9102
"""
import argparse
import collections
import glob
import json
import math
import os
import sys
import time
from pathlib import Path

import numpy as np

from rl.block_bench import CLOCK, PILOT, POP
from rl.outcome_head import emit

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "runs" / "P3c"
LISTS = ROOT / "runs" / "baseline" / "lists-4T4E" / "lists.json"
HEAD = "runs/V4/head.pt"
DRAW = ("Professor Oak BS", "Bill BS")
NEXT = ("Scoop Up BS", "Rocket's Sneak Attack TR")     # the row's replacements for a staple already held at 4
PLAYERS = {"greedy": None, "top4": {"k": 4, "dets": 4, "maxSteps": 40, "crn": True, "leaf": "seat"},
           "full": {"k": 64, "dets": 4, "maxSteps": 40, "crn": True, "leaf": "seat"}}
DEALS = {"primary": 84, "second": 20}
WORKER = "env/tools/playrate_worker.js"


def largest_remainder(counts: dict, k: int) -> dict:
    """k split over the types in proportion to counts, by largest remainder (ties by the larger count, then the name)."""
    tot = sum(counts.values())
    q = {t: k * c / tot for t, c in counts.items()}
    out = {t: int(math.floor(v)) for t, v in q.items()}
    for t in sorted(q, key=lambda t: (-(q[t] - out[t]), -counts[t], t))[:k - sum(out.values())]:
        out[t] += 1
    return {t: v for t, v in out.items() if v}


def build() -> None:
    import torch
    from rl.decks import Pool
    pool = Pool()
    card = {c["fullName"]: c for c in pool.cards}
    legal = lambda deck: len(deck) == 60 and bool(pool.legal(pool.vector(deck)))
    st = lambda c: card[c]["superType"]                  # 1 Pokemon, 2 Trainer, 3 Energy
    basic = lambda c: st(c) == 3 and card[c].get("energyType") == 0
    pte = lambda d: tuple(sum(st(c) == s for c in d) for s in (1, 2, 3))
    L = json.loads(LISTS.read_text(encoding="utf-8"))
    pop = torch.load(ROOT / POP, map_location="cpu", weights_only=False)["population"]
    med = tuple(float(np.median([pte(a["deck"])[i] for a in pop])) for i in range(3))
    score = lambda a: float(a.get("last", float("-inf")))   # the population's recent score ("last"; sum and n are 0 in this snapshot)
    dist = lambda a: sum(abs(x - m) for x, m in zip(pte(a["deck"]), med))
    ranked = sorted(pop, key=lambda a: (dist(a), -score(a), a["id"]))
    best = ranked[0]
    lines = [f"population W s48 at 44: {len(pop)} decks, median P / T / E {med[0]:g} / {med[1]:g} / {med[2]:g}",
             "nearest (distance, recent score sum / n): " + "; ".join(f"deck {a['id']} {'/'.join(map(str, pte(a['deck'])))} d {dist(a):g} score {score(a):.3f}" for a in ranked[:6])]
    # the staples: Trainers by the number of lists that play them, ties by copies, the two draw cards left out
    nl, cp = collections.Counter(), collections.Counter()
    for d in L:
        for c, k in collections.Counter(d["cards"]).items():
            if st(c) == 2:
                nl[c] += 1
                cp[c] += k
    order = [c for c in sorted(nl, key=lambda c: (-nl[c], -cp[c], c)) if c not in DRAW]
    lines.append("non-draw Trainers by lists playing them (copies): " + "; ".join(f"{c} {nl[c]} ({cp[c]})" for c in order[:8]))
    top4 = order[:4]

    def swap(deck, pos, new):
        out = list(deck)
        for p, c in zip(pos, new):
            out[p] = c
        assert legal(out), "an illegal version"
        return out

    # primary base
    base = list(best["deck"])
    bt = collections.Counter(c for c in base if basic(c))
    take = largest_remainder(bt, 4)
    pos = [p for t in sorted(take, key=lambda t: (-take[t], t)) for p in [i for i, c in enumerate(base) if c == t][:take[t]]]
    have = collections.Counter(base)
    # the top four, a staple the deck already holds at 4 replaced by the next the row names (Scoop Up, then Rocket's Sneak
    # Attack; research's row and A214 addendum 1 name them, though by lists playing them Energy Removal and Super Energy
    # Removal, 17 each, rank before Scoop Up's 16)
    staples = [c for c in top4 if have[c] < 4]
    for c in NEXT:
        if len(staples) < 4 and have[c] < 4 and c not in staples:
            staples.append(c)
    assert len(staples) == 4
    assert all(have[c] < 4 for c in DRAW) and have["Professor Oak BS"] <= 2 and have["Bill BS"] <= 2
    prim = {"id": best["id"], "pte": pte(base), "field": [{"name": f"field {f['id']}", "cards": f["cards"]}
                                                           for f in json.loads((ROOT / "runs/D0/paths.json").read_text(encoding="utf-8"))["field"] if f["id"] != best["id"]],
            "versions": [{"name": f"deck {best['id']}", "cards": base, "kind": "energy"},
                         {"name": f"deck {best['id']} tempo", "cards": swap(base, pos, staples), "kind": "tempo"},
                         {"name": f"deck {best['id']} draw", "cards": swap(base, pos, list(DRAW[:1]) * 2 + list(DRAW[1:]) * 2), "kind": "draw"}]}
    lines.append(f"primary base: deck {best['id']} {'/'.join(map(str, pte(base)))}, basic Energy {dict(bt)}; out {[base[p] for p in pos]} at positions {pos}; "
                 f"tempo copy in {staples}; draw copy in 2 Professor Oak, 2 Bill; field {len(prim['field'])} decks (D0's field less deck {best['id']}: "
                 f"{'it was not in it' if len(prim['field']) == 12 else 'removed'})")
    # second base: the first list holding one of each staple, 2 Oak, 2 Bill and 4 basic Energy
    li = next(i for i, d in enumerate(L) if all(c in d["cards"] for c in top4) and d["cards"].count(DRAW[0]) >= 2 and d["cards"].count(DRAW[1]) >= 2
              and sum(basic(c) for c in d["cards"]) >= 4)
    lst = L[li]["cards"]
    lb = collections.Counter(c for c in lst if basic(c))
    ens = [t for t, k in sorted(largest_remainder(lb, 4).items(), key=lambda z: (-z[1], z[0])) for _ in range(k)]
    tpos = [next(i for i, c in enumerate(lst) if c == s) for s in top4]
    dpos = [i for i, c in enumerate(lst) if c == DRAW[0]][:2] + [i for i, c in enumerate(lst) if c == DRAW[1]][:2]
    sec = {"list": li, "pte": pte(lst), "field": [{"name": d["name"], "cards": d["cards"]} for i, d in enumerate(L) if i != li],
           "versions": [{"name": L[li]["name"], "cards": lst, "kind": "list"},
                        {"name": L[li]["name"] + " tempo cut", "cards": swap(lst, tpos, ens), "kind": "tempo"},
                        {"name": L[li]["name"] + " draw cut", "cards": swap(lst, dpos, ens), "kind": "draw"}]}
    lines.append(f"second base: list {li} {L[li]['name']} {'/'.join(map(str, pte(lst)))}, basic Energy {dict(lb)}; tempo cut takes out {top4} at {tpos}, "
                 f"draw cut takes out 2 Oak and 2 Bill at {dpos}, each in {ens}; field the other {len(sec['field'])} lists")
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "bases.json").write_text(json.dumps({"median": med, "staples_order": order[:8], "primary": prim, "second": sec}, indent=1), encoding="utf-8")
    for l in lines:
        print(l)


def run(a) -> None:
    from rl import limits
    from rl.gpu_matrix import GpuMatrix, load_policy
    from rl.remote import RemotePool
    from rl.swap_bench import hold
    out = ROOT / a.out
    B = json.loads((OUT / "bases.json").read_text(encoding="utf-8"))[a.base]
    vers = B["versions"] if a.player != "full" else [v for v in B["versions"] if v["kind"] in ("energy", "tempo")]
    field, F = B["field"], len(B["field"])
    search = PLAYERS[a.player]
    games = a.deals or DEALS[a.base]

    def log(s):
        print(time.strftime("%Y-%m-%d %H:%M:%S ") + f"{out.stem}: {s}", flush=True)

    pilot = a.pilot or PILOT                          # --pilot (plan row P7): a trained pilot's price at the same deals
    head = {"base": a.base, "player": a.player, "game_seed": a.game_seed, "deals": games, "clock": CLOCK, "pilot": pilot,
            "head": HEAD if search else None, "versions": [v["name"] for v in vers], "workers": a.workers}
    cell = json.loads(out.read_text(encoding="utf-8")) if out.exists() else None
    if cell and cell["complete"]:
        return log("already complete")
    assert not cell or {k: cell[k] for k in head} == head, "the saved cell was run with other settings"
    cell = cell or {**head, "done": [], "games": 0, "errors": 0, "seconds": 0.0, "search_stats": {}, "complete": False, "results": []}
    workers = limits.cap_workers(a.workers)
    limits.apply("cuda", workers)
    model, _ = load_policy(pilot, "cuda")
    if search:
        from rl.outcome_head import wrap
        model = wrap(model, HEAD)
    decks = field + [{"name": v["name"], "cards": v["cards"]} for v in vers]
    try:
        for c0 in range(0, F, a.chunk):                  # a chunk of field decks: the hold and the save
            fs = list(range(c0, min(c0 + a.chunk, F)))
            if set(fs) <= set(cell["done"]):
                continue
            hold(log)
            t0 = time.time()
            trace = str(out.parent / f"trace-{out.stem}-c{c0}")
            for f in glob.glob(f"{trace}-*.jsonl"):
                os.remove(f)
            os.environ["PLAYRATE_TRACE"] = trace
            rp = RemotePool(workers, script=WORKER)
            rp.pace = 0.25
            try:
                gm = GpuMatrix.attach(model, rp, workers, device="cuda")
                pairs = [(F + q, f) for q in range(len(vers)) for f in fs]
                keys = [f for _ in vers for f in fs]     # every version meets field deck f on the same deals; the same for every player
                gm.play(decks, games, a.game_seed, pairs=pairs, pair_keys=keys, round_turns=CLOCK, search=search)
            finally:
                rp.close()
                os.environ.pop("PLAYRATE_TRACE", None)
            T = {}
            for fpath in glob.glob(f"{trace}-*.jsonl"):
                for line in open(fpath, encoding="utf-8"):
                    t = json.loads(line)
                    T[(t["seed"], t["names"][0], t["names"][1])] = t
            for r in gm.results:
                v = vers[r["i"] - F]
                w = r["winner"]
                n1, n2 = (decks[r["i"]]["name"], decks[r["j"]]["name"]) if r["iSeat"] == 1 else (decks[r["j"]]["name"], decks[r["i"]]["name"])
                tr = T.get((r["seed"], n1, n2))
                cell["results"].append({"kind": v["kind"], "f": r["j"], "seed": r["seed"], "iSeat": r["iSeat"], "s": 1.0 if w == r["iSeat"] else 0.0 if w in (1, 2) else 0.5,
                                        "ending": r.get("ending"), "error": bool(r.get("error")), "plays": tr["c"][str(r["iSeat"])] if tr else None})
            for q, x in (gm.last.get("search") or {}).items():
                if isinstance(x, (int, float)):
                    cell["search_stats"][q] = cell["search_stats"].get(q, 0) + x
            cell["games"] += gm.last["games"]
            cell["errors"] += gm.last["errors"]
            cell["seconds"] = round(cell["seconds"] + time.time() - t0, 1)
            cell["done"] += fs
            cell["complete"] = len(cell["done"]) == F
            out.write_text(json.dumps(cell), encoding="utf-8")
            st = cell["search_stats"]
            log(f"field decks {fs[0]}-{fs[-1]} done, {cell['games']} games, {cell['errors']} errors, {cell['seconds']:.0f} s, untraced {sum(x['plays'] is None for x in cell['results'])}"
                + (f", lines {st.get('lines', 0):.0f}, capped {st.get('capped', 0):.0f}" if search else ""))
            if cell["errors"] > 0.02 * cell["games"]:
                log("STOP: game errors over 2%")
                sys.exit(2)
            if search and st.get("capped", 0) > 0.01 * max(st.get("lines", 0), 1):
                log("STOP: over 1% of lines cut at maxSteps")
                sys.exit(4)
    finally:
        pass


def diffs(path: Path, a: str, b: str) -> dict:
    """{(field deck, deal seed): score of version a minus version b}, on the same deal."""
    c = json.loads(path.read_text(encoding="utf-8"))
    by = collections.defaultdict(dict)
    for x in c["results"]:
        by[(x["f"], x["seed"])][x["kind"]] = x["s"]
    return {k: v[a] - v[b] for k, v in by.items() if a in v and b in v}


def mse(v) -> tuple:
    v = np.asarray(list(v), float)
    return float(v.mean()), float(v.std(ddof=1) / math.sqrt(len(v))), len(v)


def pooled(rows: list) -> tuple:
    """Per-seed (mean, SE): the mean over seeds, its SE, and whether every seed has the mean's sign."""
    m = float(np.mean([r[0] for r in rows]))
    se = float(math.sqrt(sum(r[1] ** 2 for r in rows)) / len(rows))
    return m, se, all(np.sign(r[0]) == np.sign(m) for r in rows)


def read(seeds: list) -> list:
    L = []
    CONTRAST = {"primary": {"tempo": ("tempo", "energy"), "draw": ("draw", "energy")}, "second": {"tempo": ("list", "tempo"), "draw": ("list", "draw")}}
    S, D = {}, {}
    for base in ("primary", "second"):
        for player in ("greedy", "top4", "full"):
            for s in seeds:
                f = OUT / f"{base}-{player}-s{s}.json"
                if not f.exists():
                    continue
                c = json.loads(f.read_text(encoding="utf-8"))
                if not c["complete"]:
                    L.append(f"{f.stem}: not complete, not read")
                    continue
                r = c["results"]
                st = c.get("search_stats") or {}
                L.append(f"{f.stem}: games {c['games']} errors {c['errors']} seconds {c['seconds']} ({c['games'] / max(c['seconds'], 1):.2f} games/s) | ends "
                         + " ".join(f"{e} {np.mean([x['ending'] == e for x in r]):.4f}" for e in ("time", "prizes", "deck-out", "no-pokemon"))
                         + (f" | lines capped {st.get('capped', 0):.0f} of {st.get('lines', 0):.0f}" if st else ""))
                for con, (x, y) in CONTRAST[base].items():
                    d = diffs(f, x, y)
                    if not d:
                        continue
                    S[(base, player, con, s)] = d
                    m, se, n = mse(d.values())
                    L.append(f"{f.stem} S {con} ({x} minus {y}, {n} deals): {m:+.4f} (SE {se:.4f})")
    for base in ("primary", "second"):
        for con in ("tempo", "draw"):
            for player in ("greedy", "top4", "full"):
                rows = [mse(S[(base, player, con, s)].values())[:2] for s in seeds if (base, player, con, s) in S]
                if len(rows) == len(seeds) and rows:
                    m, se, same = pooled(rows)
                    L.append(f"{base} {con} S {player}, pooled over {len(rows)} seeds: {m:+.4f} (SE {se:.4f}; {m / se:+.2f} SE) per seed "
                             + " ".join(f"{r[0]:+.4f}" for r in rows) + f" [{'same sign' if same else 'mixed signs'}]")
            for player in ("top4", "full"):
                rows = []
                for s in seeds:
                    a, g = S.get((base, player, con, s)), S.get((base, "greedy", con, s))
                    if a and g:
                        k = set(a) & set(g)
                        rows.append(mse([a[z] - g[z] for z in k])[:2])
                if len(rows) == len(seeds) and rows:
                    m, se, same = pooled(rows)
                    D[(base, player, con)] = (m, se, same)
                    L.append(f"{base} {con} D {player} minus greedy, paired by starting deal, pooled over {len(rows)} seeds: {m:+.4f} (SE {se:.4f}; {m / se:+.2f} SE) per seed "
                             + " ".join(f"{r[0]:+.4f}" for r in rows) + f" [{'same sign' if same else 'mixed signs'}]")
    # play rates of the staples where legal (a diagnosis): the version that holds them
    B = json.loads((OUT / "bases.json").read_text(encoding="utf-8"))
    for base, kind in (("primary", "tempo"), ("second", "list")):
        names = sorted({c for v in B[base]["versions"] if v["kind"] == kind for c in v["cards"]} & set(B["staples_order"][:6] + list(DRAW)))
        for player in ("greedy", "top4", "full"):
            cnt = collections.Counter()
            for s in seeds:
                f = OUT / f"{base}-{player}-s{s}.json"
                if f.exists():
                    for x in json.loads(f.read_text(encoding="utf-8"))["results"]:
                        if x["kind"] == kind and x["plays"]:
                            for n in names:
                                if n in x["plays"]:
                                    cnt[(n, 0)] += x["plays"][n][0]
                                    cnt[(n, 1)] += x["plays"][n][1]
            if cnt:
                L.append(f"{base} {kind} version, {player}: own turns played / legal, a diagnosis: "
                         + "; ".join(f"{n} {cnt[(n, 1)]} / {cnt[(n, 0)]} ({cnt[(n, 1)] / max(cnt[(n, 0)], 1):.3f})" for n in names))
    # the row's verdict, at the primary base's tempo contrast; the list read the same way and reported apart
    for base in ("primary", "second"):
        g = [mse(S[(base, "greedy", "tempo", s)].values())[:2] for s in seeds if (base, "greedy", "tempo", s) in S]
        gd = [mse(S[(base, "greedy", "draw", s)].values())[:2] for s in seeds if (base, "greedy", "draw", s) in S]
        if len(g) < len(seeds) or len(gd) < len(seeds) or len(seeds) < 2:
            L.append(f"{base}: band not read ({len(g)} of {len(seeds)} seeds)")
            continue
        (gm_, gse, gsame), (dm, dse, dsame) = pooled(g), pooled(gd)
        # A214 addendum 3 (10:12 CT 11-30, after seed 1's interim and before stage 2's read): the draw contrast's precondition is replaced by
        # its purpose, that the bench sees a price, shown by the tempo contrast's own greedy S; the draw contrast is reported as a finding
        pre = gm_ < -2 * gse and gsame
        L.append(f"{base} draw contrast, a finding (A214 addendum 3; no band): greedy's draw S {dm:+.4f} (SE {dse:.4f}) "
                 f"[{'same sign' if dsame else 'mixed signs'} at each seed]")
        for player in ("top4", "full"):
            sr = [mse(S[(base, player, "tempo", s)].values())[:2] for s in seeds if (base, player, "tempo", s) in S]
            if len(sr) < len(seeds) or (base, player, "tempo") not in D:
                continue
            sm, sse, ssame = pooled(sr)
            Dm, Dse, Dsame = D[(base, player, "tempo")]
            up = Dm > 2 * Dse and Dsame
            if not pre:
                v = "no claim: a precondition fails"
            elif up and sm >= -2 * sse:
                v = "R-flips"
            elif up and sm < -2 * sse and ssame:
                v = "R-narrows"
            elif sm < -2 * sse and ssame and (abs(Dm) <= 2 * Dse or Dm < 0):
                v = "R-keeps" + (" (at top-4, read only with the full-width stages)" if player == "top4" else "")
            else:
                v = "between, no claim"
            L.append(f"{base} band, {player}: precondition (A214 addendum 3: greedy's tempo S below 0 by 2 SE, the same sign at each seed): {pre} | "
                     f"D above 0 by 2 SE, same sign {up} | {player}'s tempo S {sm:+.4f} (SE {sse:.4f}) | reads: {v}")
    return L


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--build", action="store_true")
    ap.add_argument("--base", choices=["primary", "second"])
    ap.add_argument("--player", choices=list(PLAYERS))
    ap.add_argument("--game-seed", type=int)
    ap.add_argument("--deals", type=int, default=0, help="deals a field deck (0: the row's, 84 at the primary base and 20 at the list)")
    ap.add_argument("--out")
    ap.add_argument("--workers", type=int, default=14)
    ap.add_argument("--chunk", type=int, default=4, help="field decks a chunk (the hold and the save are per chunk)")
    ap.add_argument("--read", nargs="+", type=int, help="the deal seeds (game seeds) to read")
    ap.add_argument("--pilot", help="a pilot other than C49-sd (plan row P7's secondary readout); its cell goes to --out")
    ap.add_argument("--cell-s", help="one primary cell's tempo S (tempo minus energy, paired by deal), for a --pilot cell")
    a = ap.parse_args(argv)
    if a.build:
        build()
    elif a.read:
        emit(read(a.read))
    elif a.cell_s:
        m, se, n = mse(diffs(ROOT / a.cell_s, "tempo", "energy").values())
        c = json.loads((ROOT / a.cell_s).read_text(encoding="utf-8"))
        emit([f"{Path(a.cell_s).stem} ({c['pilot']}, {c['player']}, deal seed {c['game_seed']}): S tempo (tempo minus energy, {n} deals) {m:+.4f} (SE {se:.4f}); "
              f"games {c['games']}, errors {c['errors']}"])
    else:
        run(a)


if __name__ == "__main__":
    main()

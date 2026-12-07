"""Plan row S1 (approved with one change, A214 addendum 1; a diagnosis, evaluation only): under the searched judge, are
the lists nearer a fixed point at a short or a long clock? C49-sd with one-turn top-4 search and the seat leaf (V4's head)
on both seats; the 24 lists against their 8 minus copies (C193's saved variants), fixed clocks T 20 and T 64. The deals
are the first 4 of each pair's 14 in S0b's greedy cells (deal seeds 2931 and 2932, variants_s1 and variants_s2, deals
keyed by the list), so every search game has a greedy twin on its starting deal and search minus greedy is paired by
starting deal. Cells are rl.swap_bench's format; T 64 is outside the pilot's training range (20-45): a diagnosis.

  .venv/Scripts/python -m rl.clock_search --clock 20 --seed 1 --out runs/S1/t20-s1.json
  .venv/Scripts/python -m rl.clock_search --read 1 2
"""
import argparse
import collections
import json
import math
import sys
import time
from pathlib import Path

import numpy as np

from rl.outcome_head import emit
from rl.swap_bench import DATA, ROOT, load

PILOT = "runs/baseline/C49-sd/model_it00199.pt"
HEAD = "runs/V4/head.pt"
SEARCH = {"k": 4, "dets": 4, "maxSteps": 40, "crn": True, "leaf": "seat"}
GAMES, FIRST = 14, 4                                     # S0b's deals a pair, and the first of them played here
SEEDS = {1: 2931, 2: 2932}
GREEDY = {(20, 1): "runs/S0b/t20-s1.json", (20, 2): "runs/S0b/t20-s2.json", (64, 1): "runs/S0b/t64-s1.json", (64, 2): "runs/S0b/t64-s2.json"}
BOOT = 2000


def run(a) -> None:
    from rl import limits
    from rl.gpu_matrix import canon_of, chain_of, history_of, jobs_for, load_policy, shards_for
    from rl.outcome_head import wrap
    from rl.remote import RemotePool
    from rl.swap_bench import hold
    out = ROOT / a.out
    out.parent.mkdir(parents=True, exist_ok=True)
    gs = SEEDS[a.seed]

    def log(s):
        print(time.strftime("%Y-%m-%d %H:%M:%S ") + f"{out.stem}: {s}", flush=True)

    L = json.loads((DATA / "lists.json").read_text(encoding="utf-8"))
    V = [x for x in json.loads((DATA / f"variants_s{a.seed}.json").read_text(encoding="utf-8")) if x["dir"] == "minus"]
    head = {"clock": a.clock, "seed": a.seed, "game_seed": gs, "search": SEARCH, "head": HEAD, "pilot": PILOT, "first": FIRST, "of": GAMES, "workers": a.workers}
    cell = json.loads(out.read_text(encoding="utf-8")) if out.exists() else None
    if cell and cell["complete"]:
        return log("already complete")
    assert not cell or {k: cell[k] for k in head} == head, "the saved cell was run with other settings"
    cell = cell or {**head, "dirs": ["minus"], "done_lists": [], "games": 0, "errors": 0, "seconds": 0.0, "search_stats": {}, "complete": False, "results": []}
    workers = limits.cap_workers(a.workers)
    limits.apply("cuda", workers)
    model = wrap(load_policy(PILOT, "cuda")[0], HEAD)
    models = {0: model}
    rp = RemotePool(workers)
    rp.pace = 0.25
    try:
        for c0 in range(0, len(L), a.chunk):
            ids = list(range(c0, min(c0 + a.chunk, len(L))))
            if set(ids) <= set(cell["done_lists"]):
                continue
            hold(log)
            t0 = time.time()
            vs = [x for x in V if x["list"] in ids]
            decks = [L[i] for i in ids] + [{"name": f"{L[x['list']]['name']} minus {x['v']}", "cards": x["cards"]} for x in vs]
            pairs = [(ids.index(x["list"]), len(ids) + q) for q, x in enumerate(vs)]
            keys = [ids[i] for i, _ in pairs]            # S0b's key: the list, so every copy of a list meets it on the same deals
            jobs = [j for j in jobs_for(len(decks), GAMES, gs, pairs=pairs, pair_keys=keys) if (j["seed"] - gs * 1000003) % GAMES < FIRST]
            for j in jobs:
                j["search"] = True
            by = {(i, j): x for (i, j), x in zip(pairs, vs)}
            replies = []
            for r, shards in enumerate(shards_for(jobs, workers, keyed=True)):
                msgs = [{"cmd": "games", "encoding": "tokens", "decks": decks, "jobs": s, "greedy": True, "concurrency": 64, "valueAtTurn": 0,
                         "history": history_of(models), "chain": chain_of(models), "canon": canon_of(models), "roundTurns": a.clock,
                         "judgeSearch": {**SEARCH, "seed": (gs * 7919 + c0 * 101 + r) * 64 + w}} for w, s in enumerate(shards)]
                replies += rp.collect(msgs, models, "cuda")
            n = 0
            for rep in replies:
                for q, v in (rep.get("searchStats") or {}).items():
                    if isinstance(v, (int, float)):
                        cell["search_stats"][q] = cell["search_stats"].get(q, 0) + v
                for r in rep["results"]:
                    x = by[(r["i"], r["j"])]
                    cell["results"].append({"list": x["list"], "dir": "minus", "v": x["v"], "iSeat": r["iSeat"], "winner": r["winner"], "seed": r["seed"],
                                            "ending": r.get("ending"), "turns": r.get("turns"), "roundT": r.get("roundT"), "steps": r.get("steps"), "error": bool(r.get("error"))})
                    cell["errors"] += bool(r.get("error"))
                    n += 1
            assert n == len(jobs)
            cell["games"] += n
            cell["seconds"] = round(cell["seconds"] + time.time() - t0, 1)
            cell["done_lists"] += ids
            cell["complete"] = len(cell["done_lists"]) == len(L)
            out.write_text(json.dumps(cell), encoding="utf-8")
            st = cell["search_stats"]
            log(f"lists {ids[0]}-{ids[-1]} done, {cell['games']} games, {cell['errors']} errors, {cell['seconds']:.0f} s, lines {st.get('lines', 0):.0f}, capped {st.get('capped', 0):.0f}")
            if cell["errors"] > 0.02 * cell["games"]:
                log("STOP: game errors over 2%")
                sys.exit(2)
            if st.get("capped", 0) > 0.01 * max(st.get("lines", 0), 1):
                log("STOP: over 1% of lines cut at maxSteps")
                sys.exit(4)
    finally:
        rp.close()


def rows_of(path: str) -> dict:
    """{(list, variant, deal seed, seat): (the list's score, ending, the list decked out)} for the minus games on the first FIRST deals."""
    c = load(path)
    gs = c.get("game_seed") or json.loads(json.dumps(c)).get("game_seed")
    out = {}
    for x in c["results"]:
        if x["dir"] != "minus" or (x["seed"] - gs * 1000003) % GAMES >= FIRST:
            continue
        w = x["winner"]
        s = 1.0 if w == x["iSeat"] else 0.0 if w in (1, 2) else None
        out[(x["list"], x["v"], x["seed"], x["iSeat"])] = (s, x["ending"], x["ending"] == "deck-out" and w != x["iSeat"])
    return out


def m_of(R: dict, keys: list) -> float:
    """M_minus as C193 read it on these games: the mean over lists of the list's share of its decisive games."""
    by = collections.defaultdict(lambda: [0, 0])
    for k in keys:
        s = R[k][0]
        if s is not None:
            by[k[0]][0] += s
            by[k[0]][1] += 1
    return float(np.mean([w / n for w, n in by.values() if n]))


def read(seeds: list) -> list:
    L, est = [], {}
    rng = np.random.default_rng(0)
    for s in seeds:
        cells = {}
        for T in (20, 64):
            p = ROOT / f"runs/S1/t{T}-s{s}.json"
            if not p.exists() or not load(str(p))["complete"]:
                L.append(f"seed {s} T {T}: not complete, not read")
                continue
            cells[("search", T)] = rows_of(str(p))
            cells[("greedy", T)] = rows_of(GREEDY[(T, s)])
            c = load(str(p))
            st = c.get("search_stats") or {}
            R = cells[("search", T)]
            dk = [v for v in R.values() if v[1] == "deck-out"]
            L.append(f"seed {s} T {T} search: games {c['games']} errors {c['errors']} seconds {c['seconds']} | lines capped {st.get('capped', 0):.0f} of {st.get('lines', 0):.0f} | "
                     f"ends " + " ".join(f"{e} {np.mean([v[1] == e for v in R.values()]):.4f}" for e in ("time", "prizes", "deck-out", "no-pokemon"))
                     + f" | deck-outs {len(dk)}, the list decked out in {sum(v[2] for v in dk)}")
        if len(cells) < 4:
            continue
        keys = sorted(set.intersection(*[set(v) for v in cells.values()]))
        deals = sorted({(k[0], k[2]) for k in keys})       # a list's deal: all its copies play it
        kd = collections.defaultdict(list)
        for k in keys:
            kd[(k[0], k[2])].append(k)
        val = lambda ks: {q: m_of(cells[q], ks) for q in cells}
        v0 = val(keys)
        stat = lambda v: {"s20": v[("search", 20)], "s64": v[("search", 64)], "g20": v[("greedy", 20)], "g64": v[("greedy", 64)],
                          "ds": v[("search", 64)] - v[("search", 20)], "dg": v[("greedy", 64)] - v[("greedy", 20)],
                          "dd": (v[("search", 64)] - v[("search", 20)]) - (v[("greedy", 64)] - v[("greedy", 20)]),
                          "sg20": v[("search", 20)] - v[("greedy", 20)], "sg64": v[("search", 64)] - v[("greedy", 64)]}
        e0 = stat(v0)
        B = []
        for _ in range(BOOT):                              # a bootstrap over deals (a list's deal with all its copies' games on it)
            pick = [deals[i] for i in rng.integers(len(deals), size=len(deals))]
            B.append(stat(val([k for d in pick for k in kd[d]])))
        se = {q: float(np.std([b[q] for b in B], ddof=1)) for q in e0}
        est[s] = (e0, se)
        L.append(f"seed {s} ({len(keys)} games paired across the four cells, {len(deals)} deals): M_minus search T 20 {e0['s20']:.4f} (SE {se['s20']:.4f}), T 64 {e0['s64']:.4f} "
                 f"(SE {se['s64']:.4f}) | greedy on the same deals T 20 {e0['g20']:.4f}, T 64 {e0['g64']:.4f} | T 64 minus T 20: search {e0['ds']:+.4f} (SE {se['ds']:.4f}), greedy "
                 f"{e0['dg']:+.4f} (SE {se['dg']:.4f}; S0b's whole cells -0.1037 and -0.0926) | search's minus greedy's {e0['dd']:+.4f} (SE {se['dd']:.4f}) | search minus greedy at T 20 "
                 f"{e0['sg20']:+.4f} (SE {se['sg20']:.4f}), at T 64 {e0['sg64']:+.4f} (SE {se['sg64']:.4f})")
    if len(est) == 2:
        pool = lambda q: (float(np.mean([est[s][0][q] for s in est])), float(math.sqrt(sum(est[s][1][q] ** 2 for s in est)) / len(est)),
                          all(np.sign(est[s][0][q]) == np.sign(np.mean([est[t][0][q] for t in est])) for s in est))
        (ds, dse, dsame), (dd, ddse, ddsame), (s64, s64se, _) = pool("ds"), pool("dd"), pool("s64")
        L.append(f"pooled over 2 seeds: search's T 64 minus T 20 {ds:+.4f} (SE {dse:.4f}; {ds / dse:+.2f} SE) [{'same sign' if dsame else 'mixed signs'}] | search's minus greedy's "
                 f"{dd:+.4f} (SE {ddse:.4f}; {dd / ddse:+.2f} SE) [{'same sign' if ddsame else 'mixed signs'}] | search's M_minus at T 64 {s64:.4f} (SE {s64se:.4f})")
        holds = (not (ds < -2 * dse and dsame)) or s64 >= 0.5
        if holds and dd > 2 * ddse and ddsame:
            band = "EFFECT: long clocks are playable once the player searches; greedy's T 64 collapse is play depth, not the training clock (P4 waits)"
        elif ds < -2 * dse and dsame:
            band = "NULL: M_minus at T 64 below T 20's by more than 2 SE: the deck-out fault survives search (go to P4)"
        else:
            band = "between, no claim"
        L.append(f"S1 band: T 64 minus T 20 not below 0 by 2 SE, or M_minus at T 64 at least 0.5: {holds} | search's minus greedy's above 0 by 2 SE with the same sign: "
                 f"{dd > 2 * ddse and ddsame} | reads: {band}")
    return L


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--clock", type=int)
    ap.add_argument("--seed", type=int)
    ap.add_argument("--out")
    ap.add_argument("--workers", type=int, default=14)
    ap.add_argument("--chunk", type=int, default=6)
    ap.add_argument("--read", nargs="+", type=int)
    a = ap.parse_args(argv)
    if a.read:
        emit(read(a.read))
    else:
        run(a)


if __name__ == "__main__":
    main()

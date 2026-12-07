"""Plan row P1, the control arm (A214; evaluation only, nothing is trained): the goldfish bench. C49-sd, untrained, plays
against a passive Goldfish (env/tools/goldfish_worker.js, C115's agent copied from the archive), greedy or with one-turn
top-4 search (the seat leaf, V4's head). Attackers: each of the 24 lists and its 8 minus copies (C193's saved swaps, 4
Trainers out and 4 Energy in, rebuilt with the new cards at the replaced positions so the shuffle couples them). The
Goldfish plays the list's own cards, and all nine attacker decks of a list meet it on the same deals. No clock: a game
still going when game turn 201 begins is a draw (C115's safety cap). Readouts per game, from the worker's log-only trace:
the attacker's own turns to six Prizes taken, its own turns to the win, and Prizes taken by its own turn 10. Reported
with no band.

  .venv/Scripts/python -m rl.goldfish_bench --check
  .venv/Scripts/python -m rl.goldfish_bench --out runs/P1/greedy-s1.json --game-seed 9101 --variants runs/baseline/lists-4T4E/variants_s1.json --deals 40
  .venv/Scripts/python -m rl.goldfish_bench --out runs/P1/search-s1.json --game-seed 9101 --variants runs/baseline/lists-4T4E/variants_s1.json --deals 16 --search
  .venv/Scripts/python -m rl.goldfish_bench --read runs/P1/greedy-s1.json runs/P1/greedy-s2.json
"""
import argparse
import collections
import glob
import json
import os
import sys
import time
from pathlib import Path

import numpy as np

from rl.outcome_head import emit

ROOT = Path(__file__).resolve().parent.parent
PILOT = "runs/baseline/C49-sd/model_it00199.pt"
HEAD = "runs/V4/head.pt"
LISTS = ROOT / "runs" / "baseline" / "lists-4T4E" / "lists.json"
SEARCH = {"k": 4, "dets": 4, "maxSteps": 40, "crn": True, "leaf": "seat"}
# plan row P1b: two-turn top-4 search with the seat leaf, as P3 and P3b ran it (maxSteps 80, 40 a turn, horizon 2)
SEARCH2 = {"k": 4, "dets": 4, "maxSteps": 80, "crn": True, "leaf": "seat", "horizon": 2}
CAP = 200                                                # maxTurns: a draw when game turn 201 begins
WORKER = "env/tools/goldfish_worker.js"
LAST_STATS = {}


def coupled(cards: list, x: dict) -> list:
    """C193's saved copy with its 'in' cards at the positions of its 'out' cards (D1's coupling)."""
    deck, used = list(cards), set()
    for o, i in zip(x["out"], x["in"]):
        p = next(p for p, c in enumerate(deck) if c == o and p not in used)
        used.add(p)
        deck[p] = i
    assert collections.Counter(deck) == collections.Counter(x["cards"]), "the rebuilt copy is not the saved copy"
    return deck


def decks_for(variants: str, lists: list = None):
    """Goldfish decks first (one per list), then each list and its 8 minus copies. meta[i] = (kind, list, v)."""
    L = json.loads(LISTS.read_text(encoding="utf-8"))
    V = [x for x in json.loads((ROOT / variants).read_text(encoding="utf-8")) if x["dir"] == "minus"]
    use = range(len(L)) if lists is None else lists
    decks, meta = [], []
    for li in use:
        decks.append({"name": f"goldfish:{L[li]['name']}", "cards": L[li]["cards"]})
        meta.append(("goldfish", li, None))
    for li in use:
        decks.append({"name": L[li]["name"], "cards": L[li]["cards"]})
        meta.append(("list", li, None))
        for x in sorted((x for x in V if x["list"] == li), key=lambda x: x["v"]):
            decks.append({"name": f"{L[li]['name']} minus {x['v']}", "cards": coupled(L[li]["cards"], x)})
            meta.append(("copy", li, x["v"]))
    return decks, meta


def metrics(tr: dict, A: int) -> dict:
    """Per game, from the trace: the attacker A's own turns to six Prizes taken, to the win, and Prizes taken by its own
    turn 10. Own turns count the attacker's turns up to and including a game turn, from who played game turn 1."""
    F = tr["first"]
    own = (lambda t: (t + 1) // 2) if F == A else (lambda t: t // 2)
    six = next((own(e[0]) for e in tr["L"] if e[A] == 0), None)
    if six is None and tr["left"][A - 1] == 0:
        six = own(tr["turn"])
    win = own(tr["turn"]) if tr["winner"] == A else None
    T10 = 19 if F == A else 20                           # the game turn of the attacker's tenth own turn
    after = [e for e in tr["L"] if e[0] >= T10]
    p10 = 6 - (after[0][A] if after else tr["left"][A - 1])
    jumps = sum(1 for x, y in zip(tr["L"], tr["L"][1:]) if y[0] != x[0] + 1)
    return {"first": F, "six": six, "win": win, "p10": p10, "jumps": jumps, "other": tr["acts"]["other"], "acts": tr["acts"]}


def play(decks: list, jobs: list, search, game_seed: int, workers: int, trace: str = None, log=print, clock=None) -> list:
    """Plays the jobs; returns the result rows, each with its trace's metrics if trace is a path prefix. search: True (one-turn
    top-4, P1), a search dict (P1b), or None; clock (P1b): the round rule's [A, B] in place of P1's turn cap."""
    cfg = SEARCH if search is True else (search or None)
    from rl import limits
    from rl.gpu_matrix import canon_of, chain_of, history_of, load_policy, shards_for
    from rl.remote import RemotePool
    workers = limits.cap_workers(workers)
    limits.apply("cuda", workers)
    model, _ = load_policy(PILOT, "cuda")
    if cfg:
        from rl.outcome_head import wrap
        model = wrap(model, HEAD)
    models = {0: model}
    if trace:
        for f in glob.glob(f"{trace}-*.jsonl"):
            os.remove(f)
        os.environ["GOLDFISH_TRACE"] = trace
    else:
        os.environ.pop("GOLDFISH_TRACE", None)
    rp = RemotePool(workers, script=WORKER)
    rp.pace = 0.25
    try:
        replies = []
        for r, shards in enumerate(shards_for(jobs, workers, keyed=True)):
            msgs = [{"cmd": "games", "encoding": "tokens", "decks": decks, "jobs": s, "greedy": True, "concurrency": 64, "valueAtTurn": 0,
                     "history": history_of(models), "chain": chain_of(models), "canon": canon_of(models),
                     **({"roundTurns": clock} if clock else {"maxTurns": CAP}),
                     **({"judgeSearch": {**cfg, "seed": (game_seed * 7919 + r) * 64 + w}} if cfg else {})} for w, s in enumerate(shards)]
            replies += rp.collect(msgs, models, "cuda")
    finally:
        rp.close()
        os.environ.pop("GOLDFISH_TRACE", None)
    rows = [x for rep in replies for x in rep["results"]]
    for k in ("lines", "capped"):                     # the search's lines and those cut at maxSteps (P1b's stop rule)
        LAST_STATS[k] = sum((rep.get("searchStats") or {}).get(k, 0) for rep in replies)
    if trace:
        T = collections.defaultdict(list)
        for f in glob.glob(f"{trace}-*.jsonl"):
            for line in open(f, encoding="utf-8"):
                t = json.loads(line)
                T[(t["seed"], t["names"][0], t["names"][1])].append(t)
        for x in rows:
            att, gf = decks[x["i"]]["name"], decks[x["j"]]["name"]
            key = (x["seed"], att, gf) if x["iSeat"] == 1 else (x["seed"], gf, att)
            got = T.get(key, [])
            x["traces"] = len(got)
            if len(got) == 1:
                t = got[0]
                x["trace_end"] = [t["winner"], t["ending"], t["turn"], t["left"]]
                x.update(metrics(t, x["iSeat"]))
    return rows


def run(a) -> None:
    from rl.gpu_matrix import jobs_for                  # noqa: F401 (imported for parity with the other benches)
    from rl.swap_bench import hold
    out = ROOT / a.out
    out.parent.mkdir(parents=True, exist_ok=True)

    def log(s):
        print(time.strftime("%Y-%m-%d %H:%M:%S ") + f"{out.stem}: {s}", flush=True)

    decks, meta = decks_for(a.variants)
    cfg = (SEARCH2 if a.horizon == 2 else SEARCH) if a.search else None
    clock = [int(x) for x in a.clock.split("-")] if a.clock else None
    head = {"variants": a.variants, "game_seed": a.game_seed, "deals": a.deals, "search": cfg, "head": HEAD if a.search else None,
            "cap": CAP, "pilot": PILOT, "workers": a.workers, "chunk": a.chunk, **({"clock": clock} if clock else {}),
            **({"lists": a.lists} if a.lists else {})}
    cell = json.loads(out.read_text(encoding="utf-8")) if out.exists() else None
    if cell and cell["complete"]:
        return log("already complete")
    assert not cell or {k: cell[k] for k in head} == head, "the saved cell was run with other settings"
    cell = cell or {**head, "done": [], "games": 0, "errors": 0, "untraced": 0, "seconds": 0.0, "complete": False, "rows": []}
    n_lists = a.lists or len(json.loads(LISTS.read_text(encoding="utf-8")))
    gf_of = {li: i for i, (k, li, _) in enumerate(meta) if k == "goldfish"}
    for c0 in range(0, n_lists, a.chunk):
        ids = list(range(c0, min(c0 + a.chunk, n_lists)))
        if set(ids) <= set(cell["done"]):
            continue
        hold(log)
        t0 = time.time()
        jobs = []
        for i, (kind, li, v) in enumerate(meta):
            if kind == "goldfish" or li not in ids:
                continue
            for g in range(a.deals):                     # every attacker deck of a list on the same deals, seats alternating
                jobs.append({"i": i, "j": gf_of[li], "iSeat": 1 + g % 2, "seed": a.game_seed * 1000003 + li * a.deals + g, **({"search": True} if a.search else {})})
        rows = play(decks, jobs, cfg, a.game_seed, a.workers, trace=str(out.parent / f"trace-{out.stem}-c{c0}"), log=log, clock=clock)
        for x in rows:
            kind, li, v = meta[x["i"]]
            cell["rows"].append({"list": li, "kind": kind, "v": v, "g": (x["seed"] - a.game_seed * 1000003) - li * a.deals, "seed": x["seed"], "iSeat": x["iSeat"],
                                 "winner": x["winner"], "ending": x["ending"], "turns": x["turns"], "error": bool(x.get("error")), "traces": x["traces"],
                                 **{k: x.get(k) for k in ("first", "six", "win", "p10", "jumps", "other")}})
        cell["games"] += len(rows)
        for k in ("lines", "capped"):
            cell.setdefault("search_stats", {})[k] = cell.get("search_stats", {}).get(k, 0) + LAST_STATS.get(k, 0)
        cell["errors"] += sum(bool(x.get("error")) for x in rows)
        cell["untraced"] += sum(x["traces"] != 1 for x in rows)
        cell["seconds"] = round(cell["seconds"] + time.time() - t0, 1)
        cell["done"] += ids
        cell["complete"] = len(cell["done"]) == n_lists
        out.write_text(json.dumps(cell), encoding="utf-8")
        log(f"lists {ids[0]}-{ids[-1]} done, {cell['games']} games, {cell['errors']} errors, {cell['untraced']} without one trace, {cell['seconds']:.0f} s")
        st = cell.get("search_stats", {})
        if cfg and st.get("capped", 0) > 0.01 * max(st.get("lines", 0), 1):
            log(f"STOP: search lines cut at maxSteps {st['capped']} of {st['lines']}, over 1%")
            sys.exit(4)
        if cell["errors"] > 0.02 * cell["games"] or cell["untraced"]:
            log("STOP: game errors over 2%, or a game without exactly one trace")
            sys.exit(2)


def check(a) -> list:
    """Row 126 (don't assume it works): the trace is log-only (the same greedy games with it on and off), every game has
    exactly one trace that agrees with the game's result, the Goldfish never makes an 'other' choice, and who played
    game turn 1 is known."""
    decks, meta = decks_for(a.variants, lists=[0, 1])
    gf_of = {li: i for i, (k, li, _) in enumerate(meta) if k == "goldfish"}
    jobs = [{"i": i, "j": gf_of[li], "iSeat": 1 + g % 2, "seed": 9001 * 1000003 + li * 4 + g} for i, (k, li, v) in enumerate(meta) if k != "goldfish" for g in range(4)]
    out = ROOT / "runs" / "P1" / "check"
    out.mkdir(parents=True, exist_ok=True)
    on = play(decks, jobs, False, 9001, a.workers, trace=str(out / "trace-on"))
    off = play(decks, jobs, False, 9001, a.workers, trace=None)
    key = lambda x: (x["i"], x["seed"], x["iSeat"])
    A, B = ({key(x): (x["winner"], x["ending"], x["turns"], x["steps"]) for x in r} for r in (on, off))
    same = sum(A[k] == B.get(k) for k in A)
    agree = sum(1 for x in on if x["traces"] == 1 and x["trace_end"][0] == x["winner"] and x["trace_end"][1] == x["ending"] and x["trace_end"][2] == x["turns"]
                and x["trace_end"][3] == [x["prizesLeft"]["1"] if "1" in x["prizesLeft"] else x["prizesLeft"][1], x["prizesLeft"]["2"] if "2" in x["prizesLeft"] else x["prizesLeft"][2]])
    one = sum(x["traces"] == 1 for x in on)
    other = sum(x.get("other") or 0 for x in on)
    first_ok = sum(x.get("first") in (1, 2) for x in on)
    jumps = sum(x.get("jumps") or 0 for x in on)
    acts = collections.Counter()
    for x in on:
        acts.update(x.get("acts") or {})
    wins = sum(x["winner"] == x["iSeat"] for x in on)
    ends = collections.Counter(x["ending"] for x in on)
    six = [x["six"] for x in on if x.get("six") is not None]
    L = [f"goldfish check: {len(on)} games (2 lists x 9 attacker decks x 4 deals, greedy) | the same games with the trace off: identical winner, ending, turns and steps in {same} of {len(A)}",
         f"goldfish check: games with exactly one trace {one} of {len(on)}; trace's end agrees with the result (winner, ending, turn, Prizes left) in {agree}; who played turn 1 known in {first_ok}; "
         f"turn jumps in the traces {jumps}",
         f"goldfish check: the Goldfish's choices {dict(acts)} ('other' must be 0: {other}) | the attacker won {wins} of {len(on)}; endings {dict(ends)}; own turns to six Prizes, median "
         f"{np.median(six) if six else float('nan')} over {len(six)} games"]
    ok = same == len(A) and one == len(on) and agree == len(on) and other == 0 and first_ok == len(on)
    return L + [f"goldfish check: {'PASS' if ok else 'FAIL'}"]


def read(paths: list) -> list:
    L = []
    pooled = collections.defaultdict(list)
    for p in paths:
        c = json.loads((ROOT / p).read_text(encoding="utf-8"))
        R = c["rows"]
        name = Path(p).stem
        L.append(f"{name}: games {c['games']} errors {c['errors']} untraced {c['untraced']} seconds {c['seconds']} complete {c['complete']} | arm {'one-turn top-4 search, seat leaf' if c['search'] else 'greedy'}, "
                 f"{c['deals']} deals a deck, cap {c['cap']} game turns")
        for kind in ("list", "copy"):
            rs = [x for x in R if x["kind"] == kind]
            six = np.array([x["six"] if x["six"] is not None else np.inf for x in rs], float)
            win = np.array([x["win"] if x["win"] is not None else np.inf for x in rs], float)
            ends = collections.Counter(x["ending"] for x in rs)
            q = lambda v, pct: (lambda z: "never" if not np.isfinite(z) else f"{z:.1f}")(np.sort(v)[min(len(v) - 1, int(np.ceil(pct / 100 * len(v))) - 1)])   # an order statistic: inf (never) stays inf
            L.append(f"{name} {kind}s ({len(rs)} games): attacker won {np.mean([x['winner'] == x['iSeat'] for x in rs]):.4f} | own turns to six Prizes: median {q(six, 50)}, quartiles "
                     f"{q(six, 25)} {q(six, 75)}, six taken in {np.mean(np.isfinite(six)):.4f} | own turns to the win: median {q(win, 50)} | Prizes by own "
                     f"turn 10: mean {np.mean([x['p10'] for x in rs]):.3f} | ends " + " ".join(f"{e} {n / len(rs):.4f}" for e, n in sorted(ends.items(), key=lambda z: str(z[0]))))
        # paired by deal: the list minus the mean of its copies on the same deal
        by = collections.defaultdict(lambda: {"list": [], "copy": []})
        for x in R:
            by[(x["list"], x["g"])][x["kind"]].append(x)
        for q, f in (("Prizes by own turn 10", lambda x: x["p10"]), ("six Prizes by own turn 10", lambda x: float(x["six"] is not None and x["six"] <= 10)),
                     ("own turns to the win, capped at 30", lambda x: min(x["win"] if x["win"] is not None else 30, 30))):
            d = [np.mean([f(x) for x in v["list"]]) - np.mean([f(x) for x in v["copy"]]) for v in by.values() if v["list"] and v["copy"]]
            m, se = float(np.mean(d)), float(np.std(d, ddof=1) / np.sqrt(len(d)))
            pooled[(c["search"] is not None, q)].append((m, se))
            L.append(f"{name} list minus its copies, {q}, paired by deal ({len(d)} deals): {m:+.4f} (SE {se:.4f}; {m / se:+.2f} SE)")
    for (srch, q), v in pooled.items():
        if len(v) > 1:
            m = float(np.mean([x[0] for x in v]))
            se = float(np.sqrt(sum(x[1] ** 2 for x in v)) / len(v))
            L.append(f"{'search' if srch else 'greedy'}, list minus its copies, {q}, over {len(v)} deal seeds: {m:+.4f} (SE {se:.4f}) per seed " + " ".join(f"{x[0]:+.4f}" for x in v)
                     + " | no band (A214)")
    return L


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--out")
    ap.add_argument("--variants", default="runs/baseline/lists-4T4E/variants_s1.json")
    ap.add_argument("--game-seed", type=int, default=9101)
    ap.add_argument("--deals", type=int, default=40, help="deals an attacker deck (even, so seats balance)")
    ap.add_argument("--search", action="store_true")
    ap.add_argument("--horizon", type=int, default=1, choices=[1, 2], help="plan row P1b: the search's horizon in turns")
    ap.add_argument("--clock", default="", help='plan row P1b: the round rule, "A-B" drawn per deal, in place of the turn cap')
    ap.add_argument("--lists", type=int, default=0, help="the first N lists only (a timed pilot)")
    ap.add_argument("--read-p1b", nargs="+", type=int, help="plan row P1b's readout over these deal seeds")
    ap.add_argument("--workers", type=int, default=14)
    ap.add_argument("--chunk", type=int, default=6, help="lists a chunk (the hold and the save are per chunk)")
    ap.add_argument("--read", nargs="+")
    a = ap.parse_args(argv)
    if a.check:
        L = check(a)
        emit(L)
        if L[-1].endswith("FAIL"):
            raise SystemExit(4)
    elif a.read:
        emit(read(a.read))
    elif a.read_p1b:
        emit(read_p1b(a.read_p1b))
    else:
        run(a)


P1B = {"greedy": "greedy", "one": "one-turn top-4 search", "two": "two-turn top-4 search"}


def read_p1b(seeds: list) -> list:
    """Plan row P1b (A215 addendum 1): Prizes taken by own turn 10, list minus the mean of its copies on the same deal, per
    player and deal seed, and D = two-turn minus one-turn on it, paired by starting deal; every 2 SE pooled over the seeds
    with the same sign at each. Secondary: own turns to a win before time (a game ending at time counted at the clock's own
    turns, the same way for both decks of a pair), the share of deals where neither the list nor any copy wins before time,
    and the share of games lost by deck-out."""
    L, per, D, sec = [], collections.defaultdict(list), [], collections.defaultdict(list)
    for s in seeds:
        cells = {}
        for p in P1B:
            f = ROOT / "runs" / "P1b" / f"{p}-s{s}.json"
            if not f.exists():
                continue
            c = json.loads(f.read_text(encoding="utf-8"))
            if not c["complete"]:
                L.append(f"{p}-s{s}: not complete, not read")
                continue
            cells[p] = c
            R = c["rows"]
            st = c.get("search_stats") or {}
            L.append(f"{p}-s{s}: games {c['games']} errors {c['errors']} untraced {c['untraced']} seconds {c['seconds']} | {P1B[p]}, {c['deals']} deals a deck, "
                     f"clock {c.get('clock')} | lines cut at maxSteps {st.get('capped', 0)} of {st.get('lines', 0)} | attacker lost by deck-out {np.mean([x['ending'] == 'deck-out' and x['winner'] != x['iSeat'] for x in R]):.4f}")
        diffs = {}
        for p, c in cells.items():
            by = collections.defaultdict(lambda: {"list": [], "copy": []})
            for x in c["rows"]:
                by[(x["list"], x["g"])][x["kind"]].append(x)
            d = {k: np.mean([x["p10"] for x in v["list"]]) - np.mean([x["p10"] for x in v["copy"]]) for k, v in by.items() if v["list"] and v["copy"]}
            diffs[p] = d
            v = np.array(list(d.values()))
            m, se = float(v.mean()), float(v.std(ddof=1) / np.sqrt(len(v)))
            per[p].append((m, se))
            # secondary: own turns to a win before time, censored at the clock alike for the list and its copies
            w = lambda x: x["win"] if x["win"] is not None and x["ending"] != "time" else ((x["turns"] + 1) // 2)
            dw = [np.mean([w(x) for x in v_["list"]]) - np.mean([w(x) for x in v_["copy"]]) for v_ in by.values() if v_["list"] and v_["copy"]]
            neither = np.mean([not any(x["win"] is not None and x["ending"] != "time" for x in v_["list"] + v_["copy"]) for v_ in by.values()])
            sec[p].append((float(np.mean(dw)), float(np.std(dw, ddof=1) / np.sqrt(len(dw))), float(neither)))
            L.append(f"{p}-s{s} list minus its copies, Prizes by own turn 10, paired by deal ({len(v)} deals): {m:+.4f} (SE {se:.4f}; {m / se:+.2f} SE) | "
                     f"own turns to a win before time (censored at the clock), list minus copies {sec[p][-1][0]:+.4f} (SE {sec[p][-1][1]:.4f}) | deals where "
                     f"nobody wins before time {neither:.4f}")
        if "one" in diffs and "two" in diffs:
            keys = sorted(set(diffs["one"]) & set(diffs["two"]))
            v = np.array([diffs["two"][k] - diffs["one"][k] for k in keys])
            m, se = float(v.mean()), float(v.std(ddof=1) / np.sqrt(len(v)))
            D.append((m, se))
            L.append(f"seed {s}: D, two-turn minus one-turn, on the list's lead in Prizes by own turn 10, paired by starting deal ({len(v)} deals): {m:+.4f} "
                     f"(SE {se:.4f}; {m / se:+.2f} SE)")

    def pooled(rows):
        m = float(np.mean([r[0] for r in rows]))
        se = float(np.sqrt(sum(r[1] ** 2 for r in rows)) / len(rows))
        return m, se, all(np.sign(r[0]) == np.sign(m) for r in rows)

    for p in P1B:
        if len(per[p]) == len(seeds) and len(seeds) > 1:
            m, se, same = pooled(per[p])
            L.append(f"{P1B[p]}, pooled over {len(seeds)} seeds: list minus its copies, Prizes by own turn 10 {m:+.4f} (SE {se:.4f}; {m / se:+.2f} SE) "
                     f"per seed {' '.join(f'{r[0]:+.4f}' for r in per[p])} [{'same sign' if same else 'mixed signs'}]")
    if len(D) == len(seeds) > 1 and len(per["two"]) == len(seeds):
        dm, dse, dsame = pooled(D)
        tm, tse, tsame = pooled(per["two"])
        L.append(f"D two-turn minus one-turn, pooled: {dm:+.4f} (SE {dse:.4f}; {dm / dse:+.2f} SE) per seed {' '.join(f'{r[0]:+.4f}' for r in D)} "
                 f"[{'same sign' if dsame else 'mixed signs'}]")
        lead = tm > 2 * tse and tsame
        up = dm > 2 * dse and dsame
        if lead:
            band = "R-horizon: under two-turn search the lists lead their copies by 2 SE; a plan over the next turns turns their Trainers into speed"
        elif up:
            band = "R-horizon-narrows: a second turn moves the lists' pace toward a lead, not to one"
        elif (abs(dm) <= 2 * dse or dm < 0) and tm < -2 * tse and tsame:
            band = "R-not-horizon: a second turn of search does not turn the lists' Trainers into speed against a passive opponent"
        else:
            band = "between, no claim"
        L.append(f"P1b band: the lists lead under two turns by 2 SE {lead} | D above 0 by 2 SE {up} | reads: {band}")
    return L


if __name__ == "__main__":
    main()

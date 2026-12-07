"""Plan row S5b (A242 note 3; evaluation only, greedy, untimed): does Energy removal in the opponent's list cause Haymaker's Energy
appetite under V-re? The varied setting is the opponent's removal: the 5 zero-removal lists of V7's field as built (control) against
the same lists with Energy Removal 2 + Super Energy Removal 2 in for 4 of their Trainer copies (treated). Haymaker (V7's body 0,
runs/D8/spec.json) plays levels 0 and +4 (rl/energy_bench.py's variant, rule "any") against both on the same deals, V-re on both seats.

Deals: opponent o of body 0's field (slot oi = o - 1), deal d, seat 1 + d % 2. Deals 0-17 use V7's seed formula
(rl/energy_bench.py: gs * 1000003 + oi * 20 + d) and its variant stream, so the control reproduces V7's stored scores (the stop
rule: 98% equal); deals 18+ use gs * 1000003 + 100000 + oi * 500 + d, a range no V7 body uses. Both arms and both levels of a
deal share the seed and Haymaker's variant (one process, one games call a chunk of one opponent); the chunk is the hold boundary.

  .venv/Scripts/python -m rl.s5b_bench --stage0                        runs/S5b/swaps.json (V-re's Trainer play rates, the 4 copies)
  .venv/Scripts/python -m rl.s5b_bench --run --seed-set 9401 --workers W   runs/S5b/s9401.json (resumes at an opponent boundary)
  .venv/Scripts/python -m rl.s5b_bench --read                          runs/S5b/result.txt
(--dir D moves every file to D, --deals n and --lists a,b,c shrink a smoke test, --mem F is the GPU memory fraction.)
"""
import argparse
import collections
import json
import re
import sys
import time

import numpy as np

from rl.energy_bench import card_tools, variant
from rl.outcome_head import emit
from rl.s5_read import ENDS, MIRROR_C4, boot2_idx, contrast
from rl.swap_bench import ROOT

PILOT = "runs/P17/Vre/checkpoint.pt"
SPEC = ROOT / "runs/D8/spec.json"
V7 = ROOT / "runs/V7/U/V-re"
ZERO = (1, 4, 13, 15, 16)                      # Lieu, Abreu, Ferguson, Townend (Wigglytuff); Viray (Rain Dance): the zero-removal lists
SETS = (9401, 9402)
LEVELS = (0, 4)
V7_DEALS = 18                                  # deals 0-17 are V7's
DEALS = 500
SWAP_IN = ("Energy Removal BS", "Energy Removal BS", "Super Energy Removal BS", "Super Energy Removal BS")
REMOVAL = ("Energy Removal", "Super Energy Removal")
BOOT = 1000
BAND = 0.03                                    # R-race-price's margin on c_treated - c_control


def bare(name: str) -> str:
    """A card's name without its set code (the worker's trainer-play keys)."""
    return re.sub(r" [A-Z0-9]+$", "", name)


def seed_of(gs: int, o: int, d: int) -> int:
    """The game seed of opponent list o, deal d: V7's formula for deals 0-17, a disjoint range after."""
    oi = o - 1
    return gs * 1000003 + oi * 20 + d if d < V7_DEALS else gs * 1000003 + 100000 + oi * 500 + d


def removal(cards: list) -> int:
    return sum(c.startswith(("Energy Removal", "Super Energy Removal")) for c in cards)


def setup(a):
    """(spec, out dir, lists to play) with the five zero-removal lists checked."""
    spec = json.loads(SPEC.read_text(encoding="utf-8"))
    assert spec["bodies"][0]["fields"]["lists"] == list(range(1, 24))
    for o in ZERO:
        assert removal(spec["lists"][o]["cards"]) == 0, o
    out = ROOT / (a.dir or "runs/S5b")
    out.mkdir(parents=True, exist_ok=True)
    lists = [int(x) for x in a.lists.split(",")] if a.lists else list(ZERO)
    return spec, out, lists


def play(decks: list, jobs: list, workers: int, rp, models, clock, gs: int) -> list:
    """All the jobs' result rows (greedy, untimed, trainer-play counts on)."""
    from rl.gpu_matrix import canon_of, chain_of, history_of, shards_for
    rows = []
    for shards in shards_for(jobs, workers, keyed=True):
        msgs = [{"cmd": "games", "encoding": "tokens", "decks": decks, "jobs": s, "greedy": True, "concurrency": 64, "valueAtTurn": 0,
                 "history": history_of(models), "chain": chain_of(models), "canon": canon_of(models), "roundTurns": clock,
                 "trainerPlay": True} for s in shards]
        rows += [x for rep in rp.collect(msgs, models, "cuda") for x in rep["results"]]
    assert len(rows) == len(jobs)
    return rows


def start(a):
    """(pool, models, workers) with the limits applied and V-re loaded."""
    from rl import limits
    from rl.gpu_matrix import load_policy
    from rl.remote import RemotePool
    workers = limits.cap_workers(a.workers)
    limits.apply("cuda", workers, mem_fraction=a.mem)
    model, _ = load_policy(PILOT, "cuda")
    rp = RemotePool(workers)
    rp.pace = 0.25
    return rp, {0: model}, workers


def stage0(a) -> None:
    """V-re's plays per copy held of each Trainer kind in the control's level-0 games of seed 1 (opponent seat), and the 4 copies
    each list gives up: one at a time from the lowest-rate kind (ties: fewer copies, then name)."""
    from rl.swap_bench import hold
    spec, out, lists = setup(a)
    card, st, basic, legal = card_tools()
    body = spec["bodies"][0]
    gs = SETS[0]
    rp, models, workers = start(a)
    try:
        hold(print)
        decks = [body] + [spec["lists"][o] for o in lists]
        jobs = [{"i": 0, "j": 1 + n, "iSeat": 1 + d % 2, "seed": seed_of(gs, o, d)} for n, o in enumerate(lists) for d in range(a.deals or DEALS)]
        t0 = time.time()
        rows = play(decks, jobs, workers, rp, models, 0, gs)
    finally:
        rp.close()
    games, plays, held = collections.Counter(), collections.defaultdict(collections.Counter), collections.defaultdict(collections.Counter)
    for r in rows:
        if r.get("error"):
            continue
        o = lists[r["j"] - 1]
        games[o] += 1
        for n, (h, p) in (r["tplaySeat"].get(str(3 - r["iSeat"])) or {}).items():
            plays[o][n] += p
            held[o][n] += h
    res = {"deals": a.deals or DEALS, "games": dict(games), "lists": {}}
    for o in lists:
        deck = spec["lists"][o]["cards"]
        cnt = collections.Counter(c for c in deck if st(c) == 2)
        kinds = sorted(({"name": n, "copies": k, "plays": plays[o][bare(n)], "rate": plays[o][bare(n)] / (k * games[o])} for n, k in cnt.items()),
                       key=lambda x: (x["rate"], x["copies"], x["name"]))
        gone, need = collections.Counter(), len(SWAP_IN)
        for x in kinds:
            t = min(x["copies"], need)
            if t:
                gone[x["name"]] = t
                need -= t
        new, left = [], dict(gone)
        for c in deck:
            if left.get(c):
                left[c] -= 1
            else:
                new.append(c)
        new += list(SWAP_IN)
        assert len(new) == 60 and legal(new) and removal(new) == 4, spec["lists"][o]["name"]
        assert all(c in card for c in new)
        res["lists"][str(o)] = {"name": spec["lists"][o]["name"], "kinds": kinds, "out": dict(gone), "treated": new}
        print(f"{spec['lists'][o]['name']} ({games[o]} games): swapped out " + ", ".join(f"{n} x{k} (rate {next(x['rate'] for x in kinds if x['name'] == n):.4f})" for n, k in gone.items()))
        print("   rates, lowest first: " + ", ".join(f"{x['name']} {x['rate']:.3f} ({x['copies']})" for x in kinds))
    (out / "swaps.json").write_text(json.dumps(res), encoding="utf-8")
    print(f"stage 0: {len(rows)} games in {time.time() - t0:.0f} s -> {out / 'swaps.json'}", flush=True)


def stored(gs_set: int) -> dict:
    """V7's stored body-0 scores {(o, d, k): s} of one seed set, for the zero-removal lists at levels 0 and +4, deals 0-17."""
    c = json.loads((V7 / f"s{SETS.index(gs_set) + 1}.json").read_text(encoding="utf-8"))
    return {(r["o"], r["d"], r["k"]): r["s"] for r in c["results"] if r["b"] == 0 and r["f"] == "lists" and r["o"] in ZERO and r["k"] in LEVELS and r["d"] < V7_DEALS}


def reproduction(R: list, gs_set: int) -> tuple:
    """(equal, compared) over the control's deals 0-17 against V7's stored scores, by level: {k: [equal, compared]}."""
    S = stored(gs_set)
    n = {k: [0, 0] for k in LEVELS}
    for r in R:
        key = (r["o"], r["d"], r["k"])
        if r["arm"] == "c" and key in S and not r["error"]:
            n[r["k"]][1] += 1
            n[r["k"]][0] += S[key] == r["s"]
    return n


def run(a) -> None:
    """Both arms on the same deals of one seed set, one chunk an opponent, saved after each (resumes; holds at the boundary)."""
    from rl.swap_bench import hold
    spec, out, lists = setup(a)
    card, st, basic, legal = card_tools()
    swaps = json.loads((out / "swaps.json").read_text(encoding="utf-8"))
    body = spec["bodies"][0]
    gs = a.seed_set
    assert gs in SETS
    nd = a.deals or DEALS
    f = out / f"s{gs}.json"
    cell = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {"game_seed": gs, "deals": nd, "done": [], "results": [], "dropped": 0, "seconds": 0.0}
    assert cell["deals"] == nd
    rp, models, workers = start(a)
    try:
        for o in lists:
            if o in cell["done"]:
                continue
            hold(print)
            t0 = time.time()
            oi = o - 1
            decks = [body, spec["lists"][o], {"name": spec["lists"][o]["name"] + " + removal", "cards": swaps["lists"][str(o)]["treated"]}]
            jobs, where, dropped = [], {}, 0
            for d in range(nd):
                seed, seat = seed_of(gs, o, d), 1 + d % 2
                for k in LEVELS:
                    i = 0
                    if k:
                        v = variant(body["cards"], k, np.random.default_rng([gs, 0, 0, oi, d, k + 10]), st, basic, legal, "any")
                        if v is None:
                            dropped += 1                       # the deal's level is dropped in both arms
                            continue
                        i = len(decks)
                        decks.append({"name": f"{body['name']} {k:+d} {o} {d}", "cards": v})
                    for arm, j in (("c", 1), ("t", 2)):
                        where[(i, j, seed)] = (arm, d, k)
                        jobs.append({"i": i, "j": j, "iSeat": seat, "seed": seed})
            rows = play(decks, jobs, workers, rp, models, 0, gs)
            err = 0
            for r in rows:
                arm, d, k = where[(r["i"], r["j"], r["seed"])]
                w = r["winner"]
                opp = (r.get("tplaySeat") or {}).get(str(3 - r["iSeat"])) or {}
                rm = [sum(opp.get(n, [0, 0])[q] for n in REMOVAL) for q in (0, 1)]       # opponent seat: turns held, turns played
                cell["results"].append({"o": o, "d": d, "k": k, "arm": arm, "s": 1.0 if w == r["iSeat"] else 0.0 if w in (1, 2) else 0.5,
                                        "ending": r.get("ending"), "error": bool(r.get("error")), "w": w, "seat": r["iSeat"], "t": r.get("turns"),
                                        "st": r.get("steps"), "rm": rm})
                err += bool(r.get("error"))
            cell["done"].append(o)
            cell["dropped"] += dropped
            cell["seconds"] = round(cell["seconds"] + time.time() - t0, 1)
            f.write_text(json.dumps(cell), encoding="utf-8")
            R = cell["results"]
            cuts = sum(x["w"] == -1 or x["ending"] is None for x in R)
            rep = reproduction(R, gs)
            eq, cm = sum(v[0] for v in rep.values()), sum(v[1] for v in rep.values())
            print(time.strftime("%Y-%m-%d %H:%M:%S ") + f"S5b {gs}: list {o} {spec['lists'][o]['name'][:30]} done, {len(rows)} games ({err} errors, {dropped} levels not built), "
                  f"{len(cell['done'])} of {len(lists)} lists, {cell['seconds']:.0f} s | cut {cuts} of {len(R)} | reproduction so far {eq} of {cm} equal", flush=True)
            if sum(x["error"] for x in R) > 0.02 * len(R):
                print("STOP: game errors over 2%", flush=True)
                sys.exit(2)
            if cuts > 0.01 * len(R):
                print("STOP: games cut at the step limit over 1%", flush=True)
                sys.exit(3)
            if cm >= 100 and eq < 0.98 * cm:
                print("STOP: the control reproduces under 98% of V7's stored scores (a pipeline fault)", flush=True)
                sys.exit(4)
    finally:
        rp.close()


def deal_table(R: list) -> dict:
    """{(o, d): {"c": {k: row}, "t": {k: row}}} for the deals with all four games, none errored or cut, and their count of exclusions."""
    by = {}
    for r in R:
        by.setdefault((r["o"], r["d"]), {}).setdefault(r["arm"], {})[r["k"]] = r
    out, cut = {}, 0
    for key, v in by.items():
        g = [v.get(arm, {}).get(k) for arm in "ct" for k in LEVELS]
        if any(x is None for x in g):
            continue                                   # a level not built (dropped in both arms)
        if any(x["error"] or x["ending"] not in ENDS for x in g):
            cut += 1
            continue
        out[key] = v
    return out, cut


def draws(groups: np.ndarray, rng) -> list:
    return [boot2_idx(groups, rng) for _ in range(BOOT)]


def stat(M: np.ndarray, B: list, j: int, ci: bool = False) -> str:
    """mean of column j with its two-stage SE (bootstrap opponents, then deals), or 95% interval."""
    v = np.array([M[i, j].mean() for i in B])
    return f"{M[:, j].mean():+.4f} (SE {v.std(ddof=1):.4f})" if not ci else f"[{np.percentile(v, 2.5):+.4f}, {np.percentile(v, 97.5):+.4f}]"


def read(a) -> list:
    spec, out, lists = setup(a)
    L = ["S5b: Energy removal set in the opponent's list: Haymaker (V7's body 0) at levels 0 and +4 against the 5 zero-removal lists as built (control) and with "
         "Energy Removal 2 + Super Energy Removal 2 swapped in (treated), V-re greedy on both seats, untimed, the spec's payoff, same deals and variant draws in both arms; "
         f"c = M(+4) - M(0) paired by deal; SEs bootstrap two-stage (opponents, then deals; {BOOT} draws); R-race-price reads 'armour under {BAND} at 4 cards'"]
    sw = json.loads((out / "swaps.json").read_text(encoding="utf-8"))
    for o in lists:
        s = sw["lists"][str(o)]
        L.append(f"swap {s['name']}: out " + ", ".join(f"{n} x{k} (stage-0 rate {next(x['rate'] for x in s['kinds'] if x['name'] == n):.4f})" for n, k in s["out"].items())
                 + f" | in {', '.join(SWAP_IN[::2])} x2 each (stage 0: {sw['games'][str(o)]} games of seed 1)")
    sets, all_rows = {}, []
    for gs in SETS:
        f = out / f"s{gs}.json"
        if f.exists():
            cell = json.loads(f.read_text(encoding="utf-8"))
            sets[gs] = cell
            all_rows.append((gs, cell))
    rng = np.random.default_rng(0)
    pool = {"M": [], "g": [], "set": []}
    for gs, cell in sets.items():
        R = cell["results"]
        T, cut = deal_table(R)
        keys = sorted(T)
        L.append(f"seed set {gs}: games {len(R)}, errors {sum(x['error'] for x in R)}, cut at the step limit {sum(x['w'] == -1 for x in R)}; deals complete {len(keys)} "
                 f"(left out for a cut game or error {cut}; levels not built {cell['dropped']}); lists done {cell['done']}")
        rep = reproduction(R, gs)
        eq, cm = sum(v[0] for v in rep.values()), sum(v[1] for v in rep.values())
        L.append(f"reproduction ({gs}, the control's deals 0-17 against V7's stored scores): level 0 {rep[0][0]} of {rep[0][1]}, level +4 {rep[4][0]} of {rep[4][1]}; "
                 f"{eq / cm if cm else float('nan'):.4f} equal ({eq} of {cm}) | " + ("PASS (at least 98%)" if cm and eq >= 0.98 * cm else "FAIL: under 98%, the stop rule (a pipeline fault)"))
        if not keys:
            continue
        C = {arm: np.array([contrast(T[k][arm]) for k in keys]) for arm in "ct"}
        s0 = {arm: np.array([T[k][arm][0]["s"] for k in keys]) for arm in "ct"}
        s4 = {arm: np.array([T[k][arm][4]["s"] for k in keys]) for arm in "ct"}
        M = np.column_stack([C["c"][:, 0], C["t"][:, 0], C["t"][:, 0] - C["c"][:, 0], s0["t"] - s0["c"], s0["c"], s0["t"], s4["c"], s4["t"]])
        g = np.array([k[0] for k in keys])
        pool["M"].append(M)
        pool["g"].append(g)
        pool["set"] += [gs] * len(keys)
        for arm, nm in (("c", "control"), ("t", "treated")):
            m = C[arm].mean(0)
            L.append(f"{gs} {nm}: M(0) {s0[arm].mean():.4f}, M(+4) {s4[arm].mean():.4f}, c {m[0]:+.4f} = " + " + ".join(f"{e} {m[1 + i]:+.4f}" for i, e in enumerate(ENDS)))
        B = draws(g, rng)
        L.append(f"{gs} ({len(keys)} deals): c control {stat(M, B, 0)} | c treated {stat(M, B, 1)} | c_treated - c_control {stat(M, B, 2)} {stat(M, B, 2, True)} | "
                 f"level-0 score treated - control {stat(M, B, 3)}")
    if not pool["M"]:
        return L + ["no cells"]
    M, g = np.concatenate(pool["M"]), np.concatenate(pool["g"])
    ss = np.array(pool["set"])
    B = draws(g, rng)
    n = len(M)
    L.append(f"pooled ({n} deals, {len(sets)} seed sets): c control {stat(M, B, 0)} | c treated {stat(M, B, 1)} | c_treated - c_control {stat(M, B, 2)} {stat(M, B, 2, True)}")
    d_ = M[:, 2].mean()
    L.append(f"c_treated - c_control {d_:+.4f} is {d_ / MIRROR_C4:+.2f} of the mirror's +4 contrast ({MIRROR_C4}, F0) and {d_ / M[:, 0].mean():+.2f} of the control's own c "
             f"{M[:, 0].mean():+.4f}" if M[:, 0].mean() else "control c is 0")
    # beside (the auditor's change 1): level-0 score and the treated opponent's removal plays
    v0 = np.array([M[i, 3].mean() for i in B])
    se0, sed = v0.std(ddof=1), np.array([M[i, 2].mean() for i in B]).std(ddof=1)
    L.append(f"beside: Haymaker's level-0 score, treated against control, paired by deal: {M[:, 3].mean():+.4f} (two-stage SE {se0:.4f}; {M[:, 3].mean() / se0:+.2f} SE) | "
             f"M(0) control {M[:, 4].mean():.4f}, treated {M[:, 5].mean():.4f}; M(+4) control {M[:, 6].mean():.4f}, treated {M[:, 7].mean():.4f}")
    for gs, cell in sets.items():
        Rt = [x for x in cell["results"] if x["arm"] == "t" and not x["error"]]
        for k in LEVELS:
            q = [x for x in Rt if x["k"] == k]
            h, p = sum(x["rm"][0] for x in q), sum(x["rm"][1] for x in q)
            L.append(f"beside ({gs}, treated arm, level {k:+d}): the opponent played a swapped-in removal card in {sum(x['rm'][1] > 0 for x in q)} of {len(q)} games "
                     f"({sum(x['rm'][1] > 0 for x in q) / max(len(q), 1):.4f}); per turn held {p} of {h} ({p / h if h else float('nan'):.4f})")
    # per opponent, pooled over the seed sets
    for o in lists:
        sel = g == o
        if not sel.any():
            continue
        Mo = M[sel]
        se = lambda j: Mo[:, j].std(ddof=1) / np.sqrt(len(Mo)) if len(Mo) > 1 else float("nan")
        L.append(f"per opponent {spec['lists'][o]['name']} ({len(Mo)} deals): c control {Mo[:, 0].mean():+.4f} | c treated {Mo[:, 1].mean():+.4f} | difference "
                 f"{Mo[:, 2].mean():+.4f} (within-opponent SE {se(2):.4f}) | level-0 treated - control {Mo[:, 3].mean():+.4f} (SE {se(3):.4f})")
    # the bands
    both = all(M[ss == gs, 2].mean() > 0 for gs in sets) and len(sets) == 2
    cc = M[:, 0].mean()
    sec = np.array([M[i, 0].mean() for i in B]).std(ddof=1)
    lo, hi = np.percentile([M[i, 2].mean() for i in B], [2.5, 97.5])
    armour = d_ > 2 * sed and both
    conf = abs(M[:, 3].mean()) > 2 * se0
    race = cc > 2 * sec and -BAND <= lo and hi <= BAND
    L.append(f"band R-armour-causal (c_treated - c_control above 0 by 2 SE pooled, {d_:+.4f} against 2 SE {2 * sed:.4f}, and positive in both seed sets {both}): "
             + ("met" if armour else "not met")
             + (f"; level-0 score moves {M[:, 3].mean():+.4f} against 2 SE {2 * se0:.4f}: " + ("CONFOUNDED (familiarity), not R-armour-causal" if conf else "within 2 SE, not confounded") if armour or conf else ""))
    L.append(f"band R-race-price (control c {cc:+.4f} above 0 by 2 SE {2 * sec:.4f}, and the 95% interval of c_treated - c_control [{lo:+.4f}, {hi:+.4f}] inside +-{BAND}): "
             + ("met: armour under 0.03 at 4 cards (not 'no armour')" if race else "not met"))
    L.append("S5b band: " + ("R-armour-causal" if armour and not conf else "confounded (familiarity)" if armour and conf else "R-race-price" if race else "between"))
    return L


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage0", action="store_true")
    ap.add_argument("--run", action="store_true")
    ap.add_argument("--read", action="store_true")
    ap.add_argument("--seed-set", type=int, choices=SETS)
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--deals", type=int, default=0, help=f"deals an opponent (default {DEALS}; a smoke test: 18)")
    ap.add_argument("--lists", help="opponent list indices, comma-separated (default the 5 zero-removal lists)")
    ap.add_argument("--dir", help="the files' folder (default runs/S5b)")
    ap.add_argument("--mem", type=float, default=0.8, help="GPU memory fraction")
    a = ap.parse_args(argv)
    if a.stage0:
        stage0(a)
    elif a.run:
        run(a)
    elif a.read:
        _, out, _ = setup(a)
        emit(read(a), out / "result.txt")


if __name__ == "__main__":
    main()

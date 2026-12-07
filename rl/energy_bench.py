"""Plan row D8 (A215, two changes; evaluation only, greedy): is each deck's best basic-Energy count its own, for the lists
and the loop's decks alike, or above its own everywhere?

Bodies (fixed by script before any game): the 8 lists of P3b's primary pairs (lists 0, 1, 5, 8, 16, 19, 22, 23) and the 8
decks of the archived W s48 population at 44 nearest its median P / T / E by P3c's rule (fewest summed absolute
differences, ties by the recent score, then the id; deck 117 first; A215 change 2). Levels -4, -2, 0, +2, +4 basic
Energy: a level -k replaces k of the deck's basic Energy, taken in proportion to its basic types by largest remainder,
by k cards drawn uniformly from the deck's own non-Energy cards (copy limits held); a level +k replaces k of its non-Energy
cards, drawn uniformly, by basic Energy in proportion to its basic types. Which cards move is drawn afresh for every deal
from a seeded stream (so a level's score averages over them); every level plays the same deal as level 0, the moved cards
at the replaced positions; a level that cannot be built on a deal (copy limits, legality, 30 tries) drops that deal's
level and is counted. Fields (A215 change 1): every body against both the lists' field (the 24 lists, the body left out)
and D0's field (12 decks, the body left out), read within each field; 20 deals a field deck, seats alternating by deal;
clock 20-45; deal seeds 9401 and 9402; C49-sd greedy on both seats.

  .venv/Scripts/python -m rl.energy_bench --build                     (runs/D8/spec.json, and the decklist diagnosis)
  .venv/Scripts/python -m rl.energy_bench --run --seed 1 [--limit 1]  (runs/D8/s1.json)
  .venv/Scripts/python -m rl.energy_bench --read 1 2
"""
import argparse
import collections
import json
import math
import sys
import time

import numpy as np

from rl.outcome_head import emit
from rl.swap_bench import ROOT

OUT = ROOT / "runs/D8"
LISTS = ROOT / "runs/baseline/lists-4T4E/lists.json"
BODY_LISTS = (0, 1, 5, 8, 16, 19, 22, 23)                 # P3b's primary pairs (runs/P3b/pairs.json)
LEVELS = (-4, -2, 0, 2, 4)
DEALS = 20
SEEDS = {1: 9401, 2: 9402, 11: 9411, 12: 9412, 21: 9701, 22: 9702}   # 11, 12: plan row D8e's fresh deals; 21, 22: D8d's
# plan row D8d: one-turn full-width search with the seat leaf on both seats (P3c's "full" player, rl/probe_bench.py), V4's head
FULL = {"k": 64, "dets": 4, "maxSteps": 40, "crn": True, "leaf": "seat"}
HEAD_V4 = "runs/V4/head.pt"
BOOT = 1000


def card_tools():
    from rl.decks import Pool
    pool = Pool()
    card = {c["fullName"]: c for c in pool.cards}
    st = lambda c: card[c]["superType"]                  # 1 Pokemon, 2 Trainer, 3 Energy
    basic = lambda c: st(c) == 3 and card[c].get("energyType") == 0
    legal = lambda d: len(d) == 60 and bool(pool.legal(pool.vector(d)))
    return card, st, basic, legal


def largest_remainder(counts: dict, k: int) -> dict:
    """k split over the types in proportion to counts, by largest remainder (ties by the larger count, then the name)."""
    tot = sum(counts.values())
    q = {t: k * c / tot for t, c in counts.items()}
    out = {t: int(math.floor(v)) for t, v in q.items()}
    for t in sorted(q, key=lambda t: (-(q[t] - out[t]), -counts[t], t))[:k - sum(out.values())]:
        out[t] += 1
    return {t: v for t, v in out.items() if v}


def variant(deck: list, k: int, rng, st, basic, legal, rule: str = "any"):
    """The deck at level k on one deal, or None if it cannot be built. rule (plan row D8e): "any", D8's (+k replaces non-Energy
    cards drawn uniformly), or "trainers" (+k replaces the deck's Trainers drawn uniformly); -k is the same under both."""
    if k == 0:
        return list(deck)
    bt = collections.Counter(c for c in deck if basic(c))
    basics = [i for i, c in enumerate(deck) if basic(c)]
    non_e = [i for i, c in enumerate(deck) if st(c) != 3]
    src = [i for i, c in enumerate(deck) if st(c) == 2] if rule == "trainers" else non_e
    for _ in range(30):
        out = list(deck)
        if k < 0:
            pos = []
            for t, n in sorted(largest_remainder(bt, -k).items()):
                pos += [int(x) for x in rng.choice([i for i in basics if deck[i] == t], n, replace=False)]
            have = collections.Counter(out)
            ok = True
            for p in pos:
                for _ in range(50):
                    c = deck[non_e[int(rng.integers(len(non_e)))]]
                    if have[c] < 4:
                        break
                else:
                    ok = False
                    break
                have[out[p]] -= 1
                out[p] = c
                have[c] += 1
            if not ok:
                continue
        else:
            pos = [int(x) for x in rng.choice(src, k, replace=False)]
            types = [t for t, n in sorted(largest_remainder(bt, k).items()) for _ in range(n)]
            for p, t in zip(pos, types):
                out[p] = t
        if legal(out):
            return out
    return None


def diagnosis(deck: list, card, st, basic) -> dict:
    """From the decklist alone: basic Energy, the share of basics whose type no Pokemon in the deck has, the Pokemon's mean
    attack cost (Energy a attack, over the deck's Pokemon copies), and its Energy-search cards."""
    mons = [c for c in deck if st(c) == 1]
    mtypes = np.zeros(11)
    for c in set(mons):
        mtypes += np.array(card[c]["types"])
    bas = [c for c in deck if basic(c)]
    off = sum(1 for c in bas if not any(p and mtypes[i] for i, p in enumerate(card[c]["provides"])))
    costs = [sum(a["cost"]) for c in mons for a in card[c]["attacks"]]
    return {"basic": len(bas), "off_type": off / max(len(bas), 1), "attack_cost": float(np.mean(costs)) if costs else float("nan"),
            "energy_search": sum(1 for c in deck if c.startswith(("Energy Search", "Energy Retrieval")))}


def build() -> None:
    import torch
    from rl.block_bench import POP
    card, st, basic, legal = card_tools()
    pte = lambda d: tuple(sum(st(c) == s for c in d) for s in (1, 2, 3))
    L = json.loads(LISTS.read_text(encoding="utf-8"))
    pop = torch.load(ROOT / POP, map_location="cpu", weights_only=False)["population"]
    med = tuple(float(np.median([pte(a["deck"])[i] for a in pop])) for i in range(3))
    score = lambda a: float(a.get("last", float("-inf")))
    dist = lambda a: sum(abs(x - m) for x, m in zip(pte(a["deck"]), med))
    ranked = sorted(pop, key=lambda a: (dist(a), -score(a), a["id"]))[:8]
    d0 = json.loads((ROOT / "runs/D0/paths.json").read_text(encoding="utf-8"))["field"]
    bodies = [{"name": L[i]["name"], "group": "lists", "list": i, "cards": L[i]["cards"]} for i in BODY_LISTS] + \
             [{"name": f"deck {a['id']}", "group": "loop", "id": a["id"], "cards": list(a["deck"])} for a in ranked]
    for b in bodies:
        b["pte"] = pte(b["cards"])
        b["diag"] = diagnosis(b["cards"], card, st, basic)
        b["fields"] = {"lists": [i for i in range(len(L)) if i != b.get("list")],
                       "d0": [q for q, f in enumerate(d0) if f["id"] != b.get("id")]}
    spec = {"median": med, "bodies": bodies, "lists": [{"name": d["name"], "cards": d["cards"]} for d in L],
            "d0": [{"name": f"field {f['id']}", "id": f["id"], "cards": f["cards"]} for f in d0]}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "spec.json").write_text(json.dumps(spec), encoding="utf-8")
    lines = [f"D8 bodies, W s48 at 44 median P / T / E {med[0]:g} / {med[1]:g} / {med[2]:g}:"]
    for b in bodies:
        g = b["diag"]
        lines.append(f"  {b['group']} {b['name'][:44]}: P / T / E {'/'.join(map(str, b['pte']))} | basic Energy {g['basic']}, off-type share "
                     f"{g['off_type']:.2f}, mean attack cost {g['attack_cost']:.2f}, Energy-search cards {g['energy_search']} | fields: "
                     f"{len(b['fields']['lists'])} lists, {len(b['fields']['d0'])} D0 decks")
    # the decklists alone (no games; the lists as evaluation data): basic Energy against the Pokemon's mean attack cost
    xs = np.array([diagnosis(d["cards"], card, st, basic)["attack_cost"] for d in L])
    ys = np.array([diagnosis(d["cards"], card, st, basic)["basic"] for d in L])
    es = np.array([diagnosis(d["cards"], card, st, basic)["energy_search"] for d in L])
    beta, alpha = np.polyfit(xs, ys, 1)
    lines.append(f"the 24 lists, from their decklists: basic Energy = {alpha:.2f} + {beta:.2f} x mean attack cost (r {np.corrcoef(xs, ys)[0, 1]:+.3f}); "
                 f"Energy-search cards: mean {es.mean():.2f}, in {int((es > 0).sum())} lists")
    pd = [diagnosis(list(a["deck"]), card, st, basic) for a in pop]
    px = np.array([g["attack_cost"] for g in pd])
    py = np.array([g["basic"] for g in pd])
    edges = np.quantile(px, [0, 0.25, 0.5, 0.75, 1.0])
    for lo, hi in zip(edges[:-1], edges[1:]):
        m = (px >= lo) & (px <= hi)
        lines.append(f"  W s48 decks with mean attack cost {lo:.2f}-{hi:.2f} ({int(m.sum())} decks): basic Energy {py[m].mean():.2f}, the lists' fit "
                     f"{(alpha + beta * px[m]).mean():.2f}, excess {(py[m] - alpha - beta * px[m]).mean():+.2f}")
    (OUT / "bodies.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


def run(a) -> None:
    from rl import limits
    from rl.block_bench import CLOCK, PILOT
    from rl.gpu_matrix import canon_of, chain_of, history_of, load_policy, shards_for
    from rl.remote import RemotePool
    from rl.swap_bench import hold
    if a.clock:                                           # plan row D8i: the round rule's T, fixed ("20") or drawn ("20-45")
        from rl.train import round_turns
        CLOCK = round_turns(a.clock)
    card, st, basic, legal = card_tools()
    spec = json.loads((OUT / "spec.json").read_text(encoding="utf-8"))
    gs = SEEDS[a.seed]
    out = (ROOT / a.out_dir if a.out_dir else OUT) / (a.out or f"s{a.seed}.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    cell = json.loads(out.read_text(encoding="utf-8")) if out.exists() else {"seed": a.seed, "game_seed": gs, "done": [], "results": [], "dropped": 0,
                                                                             "seconds": 0.0, "workers": a.workers}
    keep = [int(x) for x in a.bodies.split(",")] if a.bodies else list(range(len(spec["bodies"])))[: a.limit or None]
    levels = [int(x) for x in a.levels.split(",")] if a.levels else list(LEVELS)
    FI = {"lists": 0, "d0": 1}                          # D8's field indices, so the deals stay D8's
    workers = limits.cap_workers(a.workers)
    limits.apply("cuda", workers)
    model, _ = load_policy(a.pilot or PILOT, "cuda")              # --pilot: plan row D8b's stage 2, a trained pilot
    cfg = FULL if a.search == "full" else None                    # --search full: plan row D8d's searched judge
    if cfg:
        from rl.outcome_head import wrap
        model = wrap(model, HEAD_V4)
    models = {0: model}
    rp = RemotePool(workers)
    rp.pace = 0.25
    fields = {f: spec[f] for f in ("lists", "d0") if not a.fields or f in a.fields.split(",")}
    # plan row P31: the targets { "<job seed>": [[turn, kind], ...] } of rl/p31_bench.py; only their games are replayed (opt-in; off: unchanged)
    kb = json.loads((ROOT / a.ko_branch).read_text(encoding="utf-8"))["targets"] if getattr(a, "ko_branch", None) else None
    try:
        for bi in keep:
            b = spec["bodies"][bi]
            if bi in cell["done"]:
                continue
            if (ROOT / "runs" / "GPU-PAUSE").exists():
                print("GPU-PAUSE: saved, stopping at a body boundary", flush=True)
                return
            if a.deadline and time.time() > a.deadline:                # plan row D8d: the stage's 30 minutes
                print("deadline: saved, stopping at a body boundary", flush=True)
                return
            hold(print)
            t0 = time.time()
            decks, jobs, where, dropped = [b], [], {}, 0
            opp = {}
            for fname, F in fields.items():
                for o in b["fields"][fname]:
                    opp[(fname, o)] = len(decks)
                    decks.append(F[o])
            for fname in fields:
                fi = FI[fname]
                for oi, o in enumerate(b["fields"][fname]):
                    for d in range(a.deals or DEALS):          # --deals n: the first n of the same deals (plan row D8c's timed pilot)
                        seed = gs * 1000003 + ((bi * 2 + fi) * 40 + oi) * DEALS + d
                        seat = 1 + d % 2
                        for k in levels:
                            if k == 0 and a.opponent == "self":     # plan row D8g: level 0 against itself is 0.5 by construction
                                continue
                            if k == 0:
                                i = 0
                            else:
                                v = variant(b["cards"], k, np.random.default_rng([gs, bi, fi, oi, d, k + 10]), st, basic, legal, a.rule)
                                if v is None:
                                    dropped += 1
                                    continue
                                i = len(decks)
                                decks.append({"name": f"{b['name']} {k:+d} {fname} {o} {d}", "cards": v})
                            where[(i, seed)] = (fname, o, d, k)
                            jobs.append({"i": i, "j": 0 if a.opponent == "self" else opp[(fname, o)], "iSeat": seat, "seed": seed,   # D8g: its own list
                                         **({"search": True} if cfg else {})})
            if kb is not None:
                jobs = [j for j in jobs if str(j["seed"]) in kb]
            replies = []
            for shards in shards_for(jobs, workers, keyed=True):
                msgs = [{"cmd": "games", "encoding": "tokens", "decks": decks, "jobs": s, "greedy": True, "concurrency": 64, "valueAtTurn": 0,
                         "history": history_of(models), "chain": chain_of(models), "canon": canon_of(models), "roundTurns": CLOCK,
                         **({"deckTrace": True} if getattr(a, "trace", False) else {}),          # plan row D8o: P23's trace, opt-in
                         **({"koTrace": True} if getattr(a, "ko", False) else {}),               # plan row P29: the knockout trace, opt-in
                         **({"koBranch": {"targets": {str(j["seed"]): kb[str(j["seed"])] for j in s}, "dets": 8, "seed": gs, "check": -(-20 // len(shards)),
                                          "search": {"k": 64, "dets": 4, "maxSteps": 40, "leaf": "minus"}}} if kb is not None else {}),   # plan row P31
                         **({"judgeSearch": {**cfg, "seed": (gs * 7919 + len(replies)) * 64 + w}} if cfg else {})} for w, s in enumerate(shards)]
                replies += rp.collect(msgs, models, "cuda")
            n = err = 0
            for r in (x for rep in replies for x in rep["results"]):
                fname, o, d, k = where[(r["i"], r["seed"])]
                w = r["winner"]
                cell["results"].append({"b": bi, "f": fname, "o": o, "d": d, "k": k, "s": 1.0 if w == r["iSeat"] else 0.0 if w in (1, 2) else 0.5,
                                        "ending": r.get("ending"), "error": bool(r.get("error")),
                                        # plan row V7: the winner (-1 a game cut at the engine's step limit), the body's seat,
                                        # game turns and steps, so cut games can be left out and game length read
                                        "w": w, "seat": r["iSeat"], "t": r.get("turns"), "st": r.get("steps"),
                                        **({"deckTrace": r.get("deckTrace")} if getattr(a, "trace", False) else {}),
                                        **({"koTrace": r.get("koTrace")} if getattr(a, "ko", False) else {})})
                n += 1
                err += bool(r.get("error"))
            assert n == len(jobs)
            for rep_ in replies:                                  # plan row P31: the caught decisions' rows, the workers' counts and checks
                if rep_.get("koBranch"):
                    cell.setdefault("koBranch", []).extend(rep_["koBranch"]["rows"])
                    cell.setdefault("koStats", []).append(rep_["koBranch"]["stats"])
                    if rep_["koBranch"].get("check"):
                        cell.setdefault("koCheck", []).append(rep_["koBranch"]["check"])
            if cfg:                                               # the search's summed stats (lines, capped at maxSteps, ...)
                ss = cell.setdefault("search_stats", {})
                for rep in replies:
                    for q, v in (rep.get("searchStats") or {}).items():
                        if isinstance(v, (int, float)) and not isinstance(v, bool):
                            ss[q] = ss.get(q, 0) + v
            cell["done"].append(bi)
            cell["dropped"] += dropped
            cell["seconds"] = round(cell["seconds"] + time.time() - t0, 1)
            out.write_text(json.dumps(cell), encoding="utf-8")
            tot_err = sum(x["error"] for x in cell["results"])
            print(time.strftime("%Y-%m-%d %H:%M:%S ") + f"D8 s{a.seed}: body {bi} {b['name'][:30]} done, {n} games ({err} errors, {dropped} levels not built), "
                  f"{len(cell['done'])} of {len(keep)} bodies, {cell['seconds']:.0f} s", flush=True)
            if tot_err > 0.02 * len(cell["results"]):
                print("STOP: game errors over 2%", flush=True)
                sys.exit(2)
            if cfg:
                ss = cell["search_stats"]
                print(f"  search lines {ss.get('lines', 0)}, cut at maxSteps {ss.get('capped', 0)}", flush=True)
                if ss.get("capped", 0) > 0.01 * max(ss.get("lines", 0), 1):
                    print("STOP: search lines cut at maxSteps over 1%", flush=True)
                    sys.exit(3)
    finally:
        rp.close()


def vertex(means: dict):
    """The quadratic's vertex over the levels, in cards; an edge (-4 or +4) where the fit has no interior maximum."""
    x = np.array(LEVELS, float)
    y = np.array([means[k] for k in LEVELS])
    a2, a1, _ = np.polyfit(x, y, 2)
    if a2 < 0:
        v = -a1 / (2 * a2)
        if -4 <= v <= 4:
            return float(v), False
    return (4.0 if y[-1] >= y[0] else -4.0), True


def read(seeds: list) -> list:
    spec = json.loads((OUT / "spec.json").read_text(encoding="utf-8"))
    R = []
    meta = []
    for s in seeds:
        f = OUT / f"s{s}.json"
        if f.exists():
            c = json.loads(f.read_text(encoding="utf-8"))
            R += [dict(x, seed=s) for x in c["results"] if not x["error"]]
            meta.append(f"seed {s}: {len(c['done'])} of {len(spec['bodies'])} bodies, {len(c['results'])} games, {sum(x['error'] for x in c['results'])} "
                        f"errors, {c['dropped']} levels not built, {c['seconds']:.0f} s")
    L = list(meta)
    if not R:
        return L + ["D8: no games"]
    rng = np.random.default_rng(0)
    verdict = {}
    for fname in ("lists", "d0"):
        cells = collections.defaultdict(lambda: collections.defaultdict(dict))     # body -> deal -> level -> score
        for x in R:
            if x["f"] == fname:
                cells[x["b"]][(x["seed"], x["o"], x["d"])][x["k"]] = x["s"]
        vt, boots = {}, {}
        for bi, deals in sorted(cells.items()):
            full = [dl for dl in deals.values() if all(k in dl for k in LEVELS)]
            if len(full) < 20:
                continue
            M = np.array([[dl[k] for k in LEVELS] for dl in full])
            mean = dict(zip(LEVELS, M.mean(0)))
            v, edge = vertex(mean)
            bv = []
            for _ in range(BOOT):
                mb = M[rng.integers(len(M), size=len(M))].mean(0)
                bv.append(vertex(dict(zip(LEVELS, mb)))[0])
            lo, hi = np.percentile(bv, [2.5, 97.5])
            vt[bi], boots[bi] = v, np.array(bv)
            dif = M - M[:, [LEVELS.index(0)]]
            se = dif.std(0, ddof=1) / math.sqrt(len(M))
            b = spec["bodies"][bi]
            L.append(f"{fname} field, {b['group']} {b['name'][:40]} ({len(M)} deals; own basic Energy {b['diag']['basic']}): level minus level 0 "
                     + " ".join(f"{k:+d} {dif[:, j].mean():+.4f} ({se[j]:.4f})" for j, k in enumerate(LEVELS) if k)
                     + f" | best level {LEVELS[int(np.argmax(M.mean(0)))]:+d} | vertex {v:+.2f} cards{' (at the edge)' if edge else ''} (95% {lo:+.2f} to {hi:+.2f})")
        for g in ("lists", "loop"):
            ids = [bi for bi in vt if spec["bodies"][bi]["group"] == g]
            if len(ids) < 8:
                L.append(f"{fname} field, {g} group: {len(ids)} of 8 bodies read, no group mean")
                continue
            E = float(np.mean([vt[bi] for bi in ids]))
            eb = np.mean(np.stack([boots[bi] for bi in ids]), 0)
            lo, hi = np.percentile(eb, [2.5, 97.5])
            verdict[(fname, g)] = (E, lo, hi)
            L.append(f"{fname} field, {g} group: mean excess over the decks' own count E {E:+.2f} cards (95% {lo:+.2f} to {hi:+.2f})")
        if all((fname, g) in verdict for g in ("lists", "loop")):
            (El, ll, hl), (Eo, lo_, ho) = verdict[(fname, "lists")], verdict[(fname, "loop")]
            if abs(El) <= 1.5 and abs(Eo) <= 1.5 and ll >= -2.5 and hl <= 2.5 and lo_ >= -2.5 and ho <= 2.5:
                band = "R-body: each body's best count is about its own; the loop's excess is its bodies' need"
            elif El > 2 and ll > 1 and Eo > 2 and lo_ > 1:
                band = "R-both-high: a general bias toward Energy at every body"
            elif El > 2 and ll > 1:
                band = "R-judge: under this judge the human bodies themselves want more Energy"
            else:
                band = "between, no claim"
            verdict[fname] = band
            L.append(f"D8 band, {fname} field: {band}")
    if "lists" in verdict and "d0" in verdict:
        L.append(f"D8 read: {verdict['lists'] if verdict['lists'] == verdict['d0'] else 'the field carries it (the two fields read differently)'}")
    return L


def vertex_on(levels: tuple, means: dict):
    """The quadratic's vertex over the given levels, in cards; an edge where the fit has no interior maximum."""
    x = np.array(levels, float)
    y = np.array([means[k] for k in levels])
    a2, a1, _ = np.polyfit(x, y, 2)
    if a2 < 0:
        v = -a1 / (2 * a2)
        if x[0] <= v <= x[-1]:
            return float(v), False
    return (float(x[-1]) if y[-1] >= y[0] else float(x[0])), True


def read_b(seeds: list) -> list:
    """Plan row D8b, stage 1 (no band): C49-sd's best basic-Energy count at the 8 lists in the lists' field, levels -4 to +8,
    D8's cells (-4 to +4) joined with D8b's (+6, +8) on the same deals."""
    spec = json.loads((OUT / "spec.json").read_text(encoding="utf-8"))
    LV = (-4, -2, 0, 2, 4, 6, 8)
    R = []
    for s in seeds:
        for f in (OUT / f"s{s}.json", ROOT / "runs" / "D8b" / f"s{s}.json"):
            if f.exists():
                R += [dict(x, seed=s) for x in json.loads(f.read_text(encoding="utf-8"))["results"] if not x["error"] and x["f"] == "lists" and x["b"] < 8]
    cells = collections.defaultdict(lambda: collections.defaultdict(dict))
    for x in R:
        cells[x["b"]][(x["seed"], x["o"], x["d"])][x["k"]] = x["s"]
    rng = np.random.default_rng(0)
    L, vt, boots = [f"D8b stage 1: C49-sd greedy, the 8 lists in the lists' field, levels {LV}, deal seeds {seeds} (D8's -4 to +4 cells reused)"], {}, {}
    for bi, deals in sorted(cells.items()):
        full = [dl for dl in deals.values() if all(k in dl for k in LV)]
        if len(full) < 20:
            L.append(f"body {bi}: {len(full)} deals with every level, not read")
            continue
        M = np.array([[dl[k] for k in LV] for dl in full])
        v, edge = vertex_on(LV, dict(zip(LV, M.mean(0))))
        bv = [vertex_on(LV, dict(zip(LV, M[rng.integers(len(M), size=len(M))].mean(0))))[0] for _ in range(BOOT)]
        lo, hi = np.percentile(bv, [2.5, 97.5])
        vt[bi], boots[bi] = v, np.array(bv)
        dif = M - M[:, [LV.index(0)]]
        se = dif.std(0, ddof=1) / math.sqrt(len(M))
        b = spec["bodies"][bi]
        L.append(f"{b['name'][:40]} ({len(M)} deals; own basic Energy {b['diag']['basic']}): level minus level 0 "
                 + " ".join(f"{k:+d} {dif[:, j].mean():+.4f} ({se[j]:.4f})" for j, k in enumerate(LV) if k)
                 + f" | best level {LV[int(np.argmax(M.mean(0)))]:+d} | vertex {v:+.2f} cards{' (at the edge)' if edge else ''} (95% {lo:+.2f} to {hi:+.2f})")
    if len(vt) == 8:
        E = float(np.mean(list(vt.values())))
        lo, hi = np.percentile(np.mean(np.stack(list(boots.values())), 0), [2.5, 97.5])
        L.append(f"D8b stage 1, C49-sd: the lists' mean excess over their own basic-Energy count E {E:+.2f} cards (95% {lo:+.2f} to {hi:+.2f}); "
                 f"{sum(1 for bi in vt if vt[bi] >= 7.99)} of 8 at the +8 edge (no band: the size of the bias the start carries)")
    return L


LV8 = (-4, -2, 0, 2, 4, 6, 8)
P7_PILOTS = [f"arm{a}-s{s}" for a in (0, 1, 2, 3) for s in (1, 2)]


def cells_of(files: list, seeds: list) -> dict:
    """{list body: {(seed, opponent, deal): {level: score}}} from cell files (the lists' field, the 8 lists)."""
    cells = collections.defaultdict(lambda: collections.defaultdict(dict))
    for s, f in files:
        if f.exists() and s in seeds:
            for x in json.loads(f.read_text(encoding="utf-8"))["results"]:
                if not x["error"] and x["f"] == "lists" and x["b"] < 8:
                    cells[x["b"]][(s, x["o"], x["d"])][x["k"]] = x["s"]
    return cells


def read_b2(seeds: list) -> list:
    """Plan row D8b stage 2 (A215 addendum 4): each P7 pilot's mean excess E over the 8 lists' own basic-Energy counts
    (levels -4 to +8, the same deals as stage 1); each target arm (1-3) against arm 0 at the same training seed, paired by
    deal (a joint bootstrap over the shared deals), with arm 0's two seeds' difference as the A/A spread; arm 0 minus C49-sd
    reported as more training alone (no band)."""
    spec = json.loads((OUT / "spec.json").read_text(encoding="utf-8"))
    rng = np.random.default_rng(0)
    data = {"C49-sd": cells_of([(s, OUT / f"s{s}.json") for s in seeds] + [(s, ROOT / "runs" / "D8b" / f"s{s}.json") for s in seeds], seeds)}
    absent = {}                     # a pilot with no cells is left out of the shared deals and said (written 11-30 16:27 CT)
    for p in P7_PILOTS:
        c = cells_of([(s, ROOT / "runs" / "D8b" / p / f"s{s}.json") for s in seeds], seeds)
        if c:
            data[p] = c
            continue
        try:
            it = json.loads((ROOT / "runs" / "P7" / p / "log.jsonl").read_text(encoding="utf-8").splitlines()[-1])["iteration"]
        except (OSError, IndexError, KeyError, ValueError):
            it = None
        absent[p] = "stopped after stage 1, skipped" if it is not None and it < 215 else "not judged yet"
    L = [f"{p}: {why}" for p, why in absent.items()]
    if "arm0-s1" not in data or "arm0-s2" not in data:
        return L + ["D8b stage 2: arm 0 not judged at both seeds yet, no comparison"]
    common = None
    for name, cells in data.items():
        keys = {bi: {k for k, dl in deals.items() if all(q in dl for q in LV8)} for bi, deals in cells.items()}
        common = keys if common is None else {bi: common.get(bi, set()) & keys.get(bi, set()) for bi in set(common) | set(keys)}
    common = {bi: sorted(v) for bi, v in common.items() if len(v) >= 20}
    if len(common) < 8:
        return L + [f"D8b stage 2: {len(common)} of 8 lists with every pilot on 20 or more shared deals, not read"]
    idx = {bi: [rng.integers(len(v), size=len(v)) for _ in range(BOOT)] for bi, v in common.items()}

    def E_of(name, boot=None):
        vs = []
        for bi, ks in common.items():
            M = np.array([[data[name][bi][k][q] for q in LV8] for k in ks])
            if boot is not None:
                M = M[idx[bi][boot]]
            vs.append(vertex_on(LV8, dict(zip(LV8, M.mean(0))))[0])
        return float(np.mean(vs))
    E = {n: E_of(n) for n in data}
    B = {n: np.array([E_of(n, b) for b in range(BOOT)]) for n in data}
    for n in data:
        lo, hi = np.percentile(B[n], [2.5, 97.5])
        L.append(f"{n}: the lists' mean excess over their own basic-Energy count E {E[n]:+.2f} cards (95% {lo:+.2f} to {hi:+.2f}; levels -4 to +8, "
                 f"{sum(len(v) for v in common.values())} deals shared by every pilot)")
    aa = abs(E["arm0-s1"] - E["arm0-s2"])
    a0 = [E[f"arm0-s{s}"] - E["C49-sd"] for s in (1, 2)]
    L.append(f"arm 0 minus C49-sd (more training alone, A1, no band): {a0[0]:+.2f} and {a0[1]:+.2f} cards; the A/A spread (arm 0's two seeds) {aa:.2f}")
    from rl.p7_read import h2h_of                         # each pilot's head to head against C49-sd after P7's stage 2
    H = {(a, s): (h2h_of(a, s, 2, "start") or (None,))[0] for a in (0, 1, 2, 3) for s in (1, 2)}
    h_aa = abs(H[(0, 1)] - H[(0, 2)]) if None not in (H[(0, 1)], H[(0, 2)]) else None
    f4 = lambda x: "none" if x is None else f"{x:.4f}"
    reads = {}
    for a in (1, 2, 3):
        have = [s for s in (1, 2) if f"arm{a}-s{s}" in E]
        if len(have) < 2:            # the bands pool an arm over both seeds: one seed or none reads no claim (the record: skipped and said)
            for s in have:
                se1 = float(np.std(B[f"arm{a}-s{s}"] - B[f"arm0-s{s}"], ddof=1))
                L.append(f"arm {a} minus arm 0, paired by deal, seed {s} only: {E[f'arm{a}-s{s}'] - E[f'arm0-s{s}']:+.2f} (SE {se1:.2f}) | head to head "
                         f"against C49-sd {f4(H[(a, s)])} (arm 0's {f4(H[(0, s)])}) | one seed: no claim")
            reads[a] = "one seed" if have else "not judged"
            continue
        d = [E[f"arm{a}-s{s}"] - E[f"arm0-s{s}"] for s in (1, 2)]
        se = [float(np.std(B[f"arm{a}-s{s}"] - B[f"arm0-s{s}"], ddof=1)) for s in (1, 2)]
        m, pse = float(np.mean(d)), float(math.sqrt(se[0] ** 2 + se[1] ** 2) / 2)
        same = all(np.sign(x) == np.sign(m) for x in d)
        weaker = h_aa is not None and all(H[(a, s)] is not None and H[(a, s)] < H[(0, s)] - h_aa for s in (1, 2))
        moves = m < -(2 * pse + aa) and same and not weaker      # an arm weaker than arm 0 by more than the A/A spread does not count
        stays = abs(m) <= 2 * pse + aa and 2 * pse <= 1
        reads[a] = "R-moves" if moves else "R-stays" if stays else "between"
        L.append(f"arm {a} minus arm 0, paired by deal: per seed {d[0]:+.2f} (SE {se[0]:.2f}) and {d[1]:+.2f} (SE {se[1]:.2f}); pooled {m:+.2f} (SE {pse:.2f}) "
                 f"[{'same sign' if same else 'mixed signs'}] | below arm 0 by 2 SE plus the A/A spread {moves} | within, with 2 SE at most 1 card {stays} | "
                 f"head to head against C49-sd {f4(H[(a, 1)])} {f4(H[(a, 2)])} (arm 0's {f4(H[(0, 1)])} {f4(H[(0, 2)])}; weaker by more than the A/A spread "
                 f"{weaker}) | {reads[a]}")
    if any(v == "R-moves" for v in reads.values()):
        band = "R-moves at arm(s) " + ", ".join(str(a) for a, v in reads.items() if v == "R-moves") + ": training toward the search moves the judge's Energy count toward the lists' own"
    elif all(v == "R-stays" for v in reads.values()):
        band = "R-stays: training toward one-turn search leaves the count where more training of the recipe leaves it"
    else:
        band = "between, no claim"
    short = [f"arm {a} ({v})" for a, v in reads.items() if v in ("one seed", "not judged")]
    L.append(f"D8b band, stage 2: {band}" + (f" | not read at both seeds: {', '.join(short)}" if short else ""))
    return L


D8C = ROOT / "runs/D8c"
D8C_PILOTS = {"bench-arm0": "runs/archive-2026-11/probe/BENCH/arm-arm0-s1/pilot.pt",      # judges only, seeding nothing (A216)
              "pilot-v2": "runs/baseline/pilot-v2/model_it00349.pt"}                     # the lineage contrast (A216 addendum 2)
D8C_BAND = {"bench-arm0": "R-practice", "pilot-v2": "R-lineage"}
C103_READ = ROOT / "runs/archive-2026-11/probe/C103-energy-curve/readout.json"


def h2h_c(name: str) -> str:
    """A D8c judge's share of the decisive games against C49-sd on the lists' mirrors (K1's bench), seeds 9201 and 9202."""
    dec = won = 0
    for g in (9201, 9202):
        f = D8C / "h2h" / f"{name}-start-s{g}.json"
        if not f.exists():
            return "not played"
        d = [x for x in json.loads(f.read_text(encoding="utf-8"))["results"] if x["winner"] in (1, 2)]
        dec += len(d)
        won += sum(x["winner"] == x["iSeat"] for x in d)
    h = won / max(dec, 1)
    return f"{h:.4f} (SE {math.sqrt(h * (1 - h) / max(dec, 1)):.4f}; {dec} decisive games)"


def read_c(seeds: list) -> list:
    """Plan row D8c (A216): archived pilots judge the lists' best basic-Energy count on D8b's bench (the 8 lists in the lists'
    field, levels -4 to +8, the deals of C49-sd's cells). Each must first price Energy at all: its -4 level below its 0 level
    by more than 2 SE pooled over the seeds, with the same sign at each, else it reads 'no vertex' and is left out. E beside
    C49-sd's on the deals both played (one joint bootstrap); each judge's head to head against C49-sd; C103's archived curve."""
    spec = json.loads((OUT / "spec.json").read_text(encoding="utf-8"))
    rng = np.random.default_rng(0)
    c49 = cells_of([(s, OUT / f"s{s}.json") for s in seeds] + [(s, ROOT / "runs" / "D8b" / f"s{s}.json") for s in seeds], seeds)
    full = lambda dl: all(q in dl for q in LV8)
    L = [f"D8c: archived pilots as judges on D8b's bench (the 8 lists in the lists' field, levels -4 to +8, deal seeds {seeds}, greedy on "
         f"both seats); C49-sd's cells are D8's and D8b stage 1's on the same deals",
         "start (runs/archive-2026-11/ar/data/start.pt): every tensor equal to C49-sd's at iteration 199 (checked 11-30 CT; the archived log, "
         "line 15895, says the same), so its cells are C49-sd's and it is not replayed"]
    try:                                       # pilot-v2's training, from its own config (the row: R-lineage is read beside it)
        cf = json.loads((ROOT / "runs/baseline/pilot-v2/config.json").read_text(encoding="utf-8"))
        L.append(f"pilot-v2's training (its config.json): deckout_win {cf.get('deckout_win')}, matchups {cf.get('matchups_file')}, league "
                 f"{cf.get('league')}, iterations {cf.get('iterations')}, d {cf.get('d')}, count_features {cf.get('count_features')}")
    except (OSError, ValueError):
        L.append("pilot-v2's training: config.json not read")
    reads = {}
    for name, path in D8C_PILOTS.items():
        cells = cells_of([(s, D8C / name / f"s{s}.json") for s in seeds], seeds)
        common = {bi: sorted(k for k, dl in cells.get(bi, {}).items() if full(dl) and full(c49.get(bi, {}).get(k, {}))) for bi in range(8)}
        common = {bi: v for bi, v in common.items() if len(v) >= 20}
        if len(common) < 8:
            L.append(f"{name} ({path}): {len(common)} of 8 lists with 20 or more deals shared with C49-sd, not read")
            reads[name] = "not read"
            continue

        def pre(ss):
            d = np.array([cells[bi][k][-4] - cells[bi][k][0] for bi, ks in common.items() for k in ks if k[0] in ss])
            return float(d.mean()), float(d.std(ddof=1) / math.sqrt(len(d))), len(d)
        pm, pse, pn = pre(set(seeds))
        per = [pre({s}) for s in seeds]
        same = all(np.sign(x[0]) == np.sign(pm) for x in per)
        ok = pm < -2 * pse and same
        L.append(f"{name}: precondition (A216), level -4 minus level 0 over the 8 lists, paired by deal: pooled {pm:+.4f} (SE {pse:.4f}; {pn} "
                 f"deals) | per seed {' '.join(f'{x[0]:+.4f}' for x in per)} [{'same sign' if same else 'mixed signs'}] | below 0 by 2 SE with "
                 f"the same sign {ok}")
        idx = {bi: [rng.integers(len(v), size=len(v)) for _ in range(BOOT)] for bi, v in common.items()}

        def E_of(src, boot=None):
            vs = []
            for bi, ks in common.items():
                M = np.array([[src[bi][k][q] for q in LV8] for k in ks])
                vs.append(vertex_on(LV8, dict(zip(LV8, (M if boot is None else M[idx[bi][boot]]).mean(0))))[0])
            return float(np.mean(vs))
        for bi, ks in common.items():
            M = np.array([[cells[bi][k][q] for q in LV8] for k in ks])
            v, edge = vertex_on(LV8, dict(zip(LV8, M.mean(0))))
            lo, hi = np.percentile([vertex_on(LV8, dict(zip(LV8, M[ix].mean(0))))[0] for ix in idx[bi]], [2.5, 97.5])
            dif = M - M[:, [LV8.index(0)]]
            se = dif.std(0, ddof=1) / math.sqrt(len(M))
            b = spec["bodies"][bi]
            L.append(f"{name} {b['name'][:40]} ({len(M)} deals; own basic Energy {b['diag']['basic']}): level minus level 0 "
                     + " ".join(f"{k:+d} {dif[:, j].mean():+.4f} ({se[j]:.4f})" for j, k in enumerate(LV8) if k)
                     + f" | best level {LV8[int(np.argmax(M.mean(0)))]:+d} | vertex {v:+.2f} cards{' (at the edge)' if edge else ''} (95% {lo:+.2f} to {hi:+.2f})")
        Ep, Ec = E_of(cells), E_of(c49)
        Bp, Bc = np.array([E_of(cells, b) for b in range(BOOT)]), np.array([E_of(c49, b) for b in range(BOOT)])
        lp, hp = np.percentile(Bp, [2.5, 97.5])
        lc, hc = np.percentile(Bc, [2.5, 97.5])
        L.append(f"{name}: the lists' mean excess over their own basic-Energy count E {Ep:+.2f} cards (95% {lp:+.2f} to {hp:+.2f}) | C49-sd on the "
                 f"same {sum(len(v) for v in common.values())} deals {Ec:+.2f} (95% {lc:+.2f} to {hc:+.2f}) | {name} minus C49-sd {Ep - Ec:+.2f} "
                 f"(SE {float(np.std(Bp - Bc, ddof=1)):.2f}, joint bootstrap)")
        if not ok:
            reads[name] = "no vertex (A216: it does not price Energy at the lists), left out"
        elif abs(Ep) <= 1.5 and lp >= -2.5 and hp <= 2.5:
            reads[name] = "at the lists' count"
        elif Ep > 2 and lp > 1 and Ec > 2 and lc > 1:
            reads[name] = "above, with C49-sd"
        else:
            reads[name] = "between"
        L.append(f"{name}: head to head against C49-sd on the lists' mirrors {h2h_c(name)} | reads: {reads[name]}")
    read = {n: v for n, v in reads.items() if v in ("at the lists' count", "above, with C49-sd", "between")}
    at = [n for n, v in read.items() if v == "at the lists' count"]
    meaning = {"R-practice": "practice on four human lists moves the judge's Energy count to the lists' own (A4)",
               "R-lineage": "a pilot with another training history prices the lists' count as theirs; read beside its reward (deck-out wins "
                            "paid 0), a candidate cause in its own right (A216 addendum 2)"}
    if at:
        band = " | ".join(f"{D8C_BAND[n]}: {meaning[D8C_BAND[n]]}" for n in at)
    elif read and all(v == "above, with C49-sd" for v in read.values()):
        band = f"R-always (over {', '.join(read)}): no judge read that played this engine prices the lists' count as theirs; the bias is shared"
    elif not read:
        band = "no claim: no judge was read or passed A216's precondition"
    else:
        band = "between, no claim"
    left = [f"{n} ({v})" for n, v in reads.items() if n not in read]
    L.append(f"D8c band: {band}" + (f" | left out: {', '.join(left)}" if left else ""))
    if C103_READ.exists():                                    # the archived read beside it (the row): C103's own readout file
        r = json.loads(C103_READ.read_text(encoding="utf-8"))
        for key in ("ar/data/start.pt", "runs/probe/BENCH/arm-arm0-s1/pilot.pt"):
            if key in r:
                L.append(f"C103 (10-27 engine, archived: the 4 BENCH lists against Energy-shifted copies of themselves, Trainer-only swaps; the "
                         f"variant's share against its list): {key} "
                         + " ".join(f"{int(k):+d} {v['share']:.4f} ({v['se']:.4f})" for k, v in r[key].items() if k != "bands"))
    return L


D8D = ROOT / "runs/D8d"
D8D_BODIES = (0, 1, 2, 4)            # the 4 lists D8b stage 1 left at the +8 edge: Haymaker, Wigglytuff, Hitmonchan / Magmar, Rain Dance


def read_d(seeds: list) -> list:
    """Plan row D8d (A216): at the 4 lists D8b stage 1 left at the +8 edge, levels 0, +4 and +8 basic Energy in the lists'
    field, judged by C49-sd greedy and by one-turn full-width search with the seat leaf (both seats), the same starting deals
    (search cells pair by starting deal only, #1214). Per player and seed each slope (+4 minus 0, +8 minus +4), paired by deal,
    per list and pooled over the 4; search's slope minus greedy's, paired by starting deal; per list and player the best of
    the three levels; greedy's slopes beside D8b stage 1's on its own deals; the search's lines cut at maxSteps."""
    spec = json.loads((OUT / "spec.json").read_text(encoding="utf-8"))
    LV = (0, 4, 8)
    P = {p: cells_of([(s, D8D / p / f"s{s}.json") for s in seeds], seeds) for p in ("greedy", "full")}
    has = lambda src, bi, key: all(q in src.get(bi, {}).get(key, {}) for q in LV)
    keys = {bi: sorted(k for k in P["full"].get(bi, {}) if has(P["full"], bi, k) and has(P["greedy"], bi, k)) for bi in D8D_BODIES}
    L = [f"D8d: the 4 lists at D8b stage 1's +8 edge in the lists' field, levels 0, +4, +8, greedy and one-turn full-width search with the "
         f"seat leaf (both seats), the same starting deals, deal seeds {[SEEDS[s] for s in seeds]}"]
    for s in seeds:
        f = D8D / "full" / f"s{s}.json"
        if f.exists():
            c = json.loads(f.read_text(encoding="utf-8"))
            ss = c.get("search_stats", {})
            deals = 1 + max((x["d"] for x in c["results"]), default=-1)
            L.append(f"full width, deal seed {SEEDS[s]}: {len(c['results'])} games, {sum(x['error'] for x in c['results'])} errors, {deals} deals a "
                     f"field deck, {c['seconds']:.0f} s | search lines {ss.get('lines', 0)}, cut at maxSteps {ss.get('capped', 0)} "
                     f"({ss.get('capped', 0) / max(ss.get('lines', 0), 1):.2%}; the stop rule is over 1%)")
    if any(len(v) < 20 for v in keys.values()):
        return L + [f"D8d: lists with both players on 20 or more shared deals: {sum(len(v) >= 20 for v in keys.values())} of 4, not read"]
    se = lambda x: float(x.std(ddof=1) / math.sqrt(len(x)))

    def slope(src, ks_of, a_, b_, ss, bis):     # per deal: level b_ minus level a_
        return np.array([src[bi][key][b_] - src[bi][key][a_] for bi in bis for key in ks_of[bi] if key[0] in ss])
    for bi in D8D_BODIES:
        b = spec["bodies"][bi]
        parts = []
        for p in ("greedy", "full"):
            for a_, b_ in ((0, 4), (4, 8)):
                x = slope(P[p], keys, a_, b_, set(seeds), [bi])
                parts.append(f"{p} {b_:+d} minus {a_:+d} {x.mean():+.4f} ({se(x):.4f})")
            best = LV[int(np.argmax([np.mean([P[p][bi][key][q] for key in keys[bi]]) for q in LV]))]
            parts.append(f"{p} best {best:+d}")
        L.append(f"{b['name'][:40]} ({len(keys[bi])} deals; own basic Energy {b['diag']['basic']}): " + " | ".join(parts))
    R = {}
    for s in list(seeds) + [None]:
        ss = set(seeds) if s is None else {s}
        g4, f4 = slope(P["greedy"], keys, 0, 4, ss, D8D_BODIES), slope(P["full"], keys, 0, 4, ss, D8D_BODIES)
        g8, f8 = slope(P["greedy"], keys, 4, 8, ss, D8D_BODIES), slope(P["full"], keys, 4, 8, ss, D8D_BODIES)
        R[s] = (float(f4.mean()), se(f4), float((f4 - g4).mean()), se(f4 - g4))
        L.append(f"{'pooled over the seeds' if s is None else f'deal seed {SEEDS[s]}'}, over the 4 lists, paired by deal: +4 minus 0 greedy "
                 f"{g4.mean():+.4f} ({se(g4):.4f}), full width {f4.mean():+.4f} ({se(f4):.4f}), search minus greedy {(f4 - g4).mean():+.4f} "
                 f"({se(f4 - g4):.4f}) | +8 minus +4 greedy {g8.mean():+.4f} ({se(g8):.4f}), full width {f8.mean():+.4f} ({se(f8):.4f}), search "
                 f"minus greedy {(f8 - g8).mean():+.4f} ({se(f8 - g8):.4f})")
    ref = cells_of([(s, OUT / f"s{s}.json") for s in (1, 2)] + [(s, ROOT / "runs" / "D8b" / f"s{s}.json") for s in (1, 2)], [1, 2])
    rk = {bi: [k for k in ref.get(bi, {}) if has(ref, bi, k)] for bi in D8D_BODIES}
    r4, r8 = slope(ref, rk, 0, 4, {1, 2}, D8D_BODIES), slope(ref, rk, 4, 8, {1, 2}, D8D_BODIES)
    L.append(f"greedy on D8b stage 1's own deals (deal seeds 9401 and 9402, the same 4 lists, {len(r4)} deals): +4 minus 0 {r4.mean():+.4f} "
             f"({se(r4):.4f}) | +8 minus +4 {r8.mean():+.4f} ({se(r8):.4f})")
    fm, fse, dm, dse = R[None]
    near = not fm > 2 * fse and dm < -2 * dse and all(np.sign(R[s][2]) == np.sign(dm) for s in seeds)
    far = fm > 2 * fse and all(R[s][0] > 0 for s in seeds)
    band = ("R-ceiling-near: the searched judge prices the lists' Energy near their own count, so distilling it can carry the judge "
            "to the ground truth's count" if near else
            "R-ceiling-far: even the player P7 distils wants more Energy in the lists" if far else "between, no claim")
    L.append(f"D8d band: {band} | full width's +4 minus 0 above 0 by 2 SE pooled {fm > 2 * fse}, same sign at each seed "
             f"{all(R[s][0] > 0 for s in seeds)} | search's slope below greedy's by 2 SE {dm < -2 * dse}, same sign at each seed "
             f"{all(np.sign(R[s][2]) == np.sign(dm) for s in seeds)}")
    return L


D8H = ROOT / "runs/D8h"
D8H_JUDGES = {"pv2-it024": "runs/archive-2026-11/pilot-v2/model_it00024.pt", "pv2-it099": "runs/archive-2026-11/pilot-v2/model_it00099.pt",
              "pv2-it199": "runs/archive-2026-11/pilot-v2/model_it00199.pt", "c49-it129": "runs/archive-2026-11/pilot/C49-sd/model_it00129.pt",
              "c49-it159": "runs/archive-2026-11/pilot/C49-sd/model_it00159.pt"}


def h2h_h(name: str) -> str:
    """A D8h checkpoint's share of the decisive games against C49-sd at 199 on the lists' mirrors, seeds 9201 and 9202."""
    dec = won = 0
    for g in (9201, 9202):
        f = D8H / "h2h" / f"{name}-start-s{g}.json"
        if not f.exists():
            return "not played"
        d = [x for x in json.loads(f.read_text(encoding="utf-8"))["results"] if x["winner"] in (1, 2)]
        dec += len(d)
        won += sum(x["winner"] == x["iSeat"] for x in d)
    h = won / max(dec, 1)
    return f"{h:.4f} (SE {math.sqrt(h * (1 - h) / max(dec, 1)):.4f}; {dec} decisive games)"


def read_h(seeds: list) -> list:
    """Plan row D8h: D8c's bench exactly (the same deals) judged along each lineage's archived checkpoints, with D8c's cells as
    the end points (pilot-v2 at 349, C49-sd at 199). Per checkpoint A216's precondition, E with its bootstrap interval on the
    deals shared with C49-sd's cells, and the head to head against C49-sd at 199; E against iterations per lineage; the row's
    bands at pilot-v2's iteration 99."""
    rng = np.random.default_rng(0)
    c49 = cells_of([(s, OUT / f"s{s}.json") for s in seeds] + [(s, ROOT / "runs" / "D8b" / f"s{s}.json") for s in seeds], seeds)
    full = lambda dl: all(q in dl for q in LV8)
    src = {n: (D8H / n, p) for n, p in D8H_JUDGES.items()}
    src["pv2-it349"] = (D8C / "pilot-v2", "runs/baseline/pilot-v2/model_it00349.pt, D8c's cells")
    L = [f"D8h: D8c's bench exactly (the 8 lists in the lists' field, levels -4 to +8, 18 deals a field deck, deal seeds {seeds}) judged "
         f"along pilot-v2's and C49-sd's archived checkpoints; C49-sd at 199 is its D8 and D8b cells, pilot-v2 at 349 is D8c's"]
    res = {}
    for name, (d, path) in src.items():
        cells = cells_of([(s, d / f"s{s}.json") for s in seeds], seeds)
        common = {bi: sorted(k for k, dl in cells.get(bi, {}).items() if full(dl) and full(c49.get(bi, {}).get(k, {}))) for bi in range(8)}
        common = {bi: v for bi, v in common.items() if len(v) >= 20}
        if len(common) < 8:
            L.append(f"{name} ({path}): {len(common)} of 8 lists with 20 or more deals shared with C49-sd, not read")
            continue
        d4 = np.array([cells[bi][k][-4] - cells[bi][k][0] for bi, ks in common.items() for k in ks])
        per = [np.array([cells[bi][k][-4] - cells[bi][k][0] for bi, ks in common.items() for k in ks if k[0] == s]) for s in seeds]
        pm, pse = float(d4.mean()), float(d4.std(ddof=1) / math.sqrt(len(d4)))
        ok = pm < -2 * pse and all(np.sign(x.mean()) == np.sign(pm) for x in per)
        idx = {bi: [rng.integers(len(v), size=len(v)) for _ in range(BOOT)] for bi, v in common.items()}

        def E_of(cl, boot=None):
            vs = []
            for bi, ks in common.items():
                M = np.array([[cl[bi][k][q] for q in LV8] for k in ks])
                vs.append(vertex_on(LV8, dict(zip(LV8, (M if boot is None else M[idx[bi][boot]]).mean(0))))[0])
            return float(np.mean(vs))
        Ep, Ec = E_of(cells), E_of(c49)
        Bp, Bc = np.array([E_of(cells, b) for b in range(BOOT)]), np.array([E_of(c49, b) for b in range(BOOT)])
        lp, hp = np.percentile(Bp, [2.5, 97.5])
        lc, hc = np.percentile(Bc, [2.5, 97.5])
        res[name] = (Ep, lp, hp, Ec, lc, hc, ok)
        h = h2h_h(name) if name in D8H_JUDGES else "0.6744 (D8c)"
        seeds_txt = " ".join(f"{x.mean():+.4f}" for x in per)
        L.append(f"{name}: precondition (A216) level -4 minus level 0 pooled {pm:+.4f} (SE {pse:.4f}), per seed {seeds_txt}, passes {ok} | "
                 f"E {Ep:+.2f} cards (95% {lp:+.2f} to {hp:+.2f}) | C49-sd at 199 on the same {sum(len(v) for v in common.values())} deals "
                 f"{Ec:+.2f} (95% {lc:+.2f} to {hc:+.2f}) | minus C49-sd at 199 {Ep - Ec:+.2f} (SE {float(np.std(Bp - Bc, ddof=1)):.2f}) | "
                 f"head to head against C49-sd at 199 {h}")
    for lin, names in (("pilot-v2", ["pv2-it024", "pv2-it099", "pv2-it199", "pv2-it349"]), ("C49-sd", ["c49-it129", "c49-it159"])):
        parts = [f"{int(n[-3:])} {res[n][0]:+.2f}" + ("" if res[n][6] else " (no vertex)") for n in names if n in res]
        L.append(f"E against iterations, {lin}: " + " | ".join(parts) + (" | 199 (D8c's cells) +6.34 | C49-sd's lineage on disk starts at "
                                                                          "iteration 129 (its earlier runs C30, C45 and C49 kept no model "
                                                                          "files), so its curve covers 129-199 only (A217)" if lin == "C49-sd" else ""))
    if "pv2-it099" in res:
        Ep, lp, hp, Ec, lc, hc, ok = res["pv2-it099"]
        early = ok and Ep <= Ec - 1.5 and hp < lc
        late_after = [n for n in ("pv2-it199", "pv2-it349") if n in res and res[n][0] <= res[n][3] - 1.5]
        late = ok and abs(Ep - Ec) <= 1.5 and bool(late_after)
        if early:
            band = "R-early: pilot-v2's setup acts early, so P12's 16-iteration arms can see it"
        elif late:
            band = f"R-late: the difference builds with training length (1.5 cards or more below C49-sd only at {', '.join(late_after)})"
        else:
            band = "between, no claim"
        L.append(f"D8h band: {band} | pilot-v2 at 99 at least 1.5 cards below C49-sd at 199 with intervals apart {early} | within 1.5 cards "
                 f"at 99 {ok and abs(Ep - Ec) <= 1.5}" + ("" if ok else " | pilot-v2 at 99 fails the precondition (no vertex)"))
        if "c49-it129" in res:
            L.append(f"reported, no band: C49-sd's E at 129 {res['c49-it129'][0]:+.2f} against its 199 on these deals {res['c49-it129'][3]:+.2f}")
    return L


D8I = ROOT / "runs/D8i"


def read_i(seeds: list) -> list:
    """Plan row D8i: pilot-v2 judges D8c's bench exactly (the same deals) at fixed T 20 and fixed T 64, beside its T 20-45 cells
    (D8c's). Per clock A216's precondition and E with its bootstrap interval, per seed and pooled; the row's bands. Reported at every
    T and never used to pick a clock (charter T4); the clock is Evan's call."""
    clocks = {"T 20": D8I / "T20", "T 64": D8I / "T64", "T 20-45": D8C / "pilot-v2"}
    full = lambda dl: all(q in dl for q in LV8)
    C = {c: cells_of([(s, d / f"s{s}.json") for s in seeds], seeds) for c, d in clocks.items()}
    L = [f"D8i: pilot-v2 (greedy, a diagnostic judge only) on D8c's bench at fixed T 20, fixed T 64 and T drawn 20-45 (D8c's cells), the same "
         f"deals (deal seeds {[SEEDS[s] for s in seeds]}, 18 deals a field deck); reported at every T, never used to pick a clock (charter T4). "
         "pilot-v2 was trained untimed, so a clock effect under it is the cut's effect on clock-unaware play; any clock reading goes to "
         "Evan as the spec's question (charter section 1, T4; A219)"]
    keys = {bi: sorted(k for k in C["T 20-45"].get(bi, {}) if all(full(C[c].get(bi, {}).get(k, {})) for c in clocks)) for bi in range(8)}
    if any(len(v) < 20 for v in keys.values()):
        return L + [f"D8i: lists with every clock on 20 or more shared deals: {sum(len(v) >= 20 for v in keys.values())} of 8, not read"]
    R = {}
    for c in clocks:
        res = {}
        for ss in [set(seeds)] + [{s} for s in seeds]:
            ks = {bi: [k for k in v if k[0] in ss] for bi, v in keys.items()}
            rng = np.random.default_rng(0)
            idx = {bi: [rng.integers(len(v), size=len(v)) for _ in range(BOOT)] for bi, v in ks.items()}

            def E_of(boot=None):
                vs = []
                for bi, kk in ks.items():
                    M = np.array([[C[c][bi][k][q] for q in LV8] for k in kk])
                    vs.append(vertex_on(LV8, dict(zip(LV8, (M if boot is None else M[idx[bi][boot]]).mean(0))))[0])
                return float(np.mean(vs))
            E = E_of()
            lo, hi = np.percentile([E_of(b) for b in range(BOOT)], [2.5, 97.5])
            d4 = np.array([C[c][bi][k][-4] - C[c][bi][k][0] for bi, kk in ks.items() for k in kk])
            res[tuple(sorted(ss))] = (E, lo, hi, float(d4.mean()), float(d4.std(ddof=1) / math.sqrt(len(d4))))
        note = ""
        if c == "T 20-45":                   # the row's 20-45 interval is D8c's print (+2.45 to +3.64): read it, not a new bootstrap draw
            import re
            f = D8C / "result.txt"
            m_ = re.search(r"pilot-v2: the lists' mean excess over their own basic-Energy count E ([+-]\d+\.\d+) cards \(95% ([+-]\d+\.\d+) to "
                           r"([+-]\d+\.\d+)\)", f.read_text(encoding="utf-8") if f.exists() else "")
            kk = tuple(sorted(seeds))
            if m_ and abs(float(m_.group(1)) - res[kk][0]) < 0.006:
                res[kk] = (res[kk][0], float(m_.group(2)), float(m_.group(3))) + res[kk][3:]
                note = " [the interval as D8c printed it; its E reproduced here]"
            else:
                note = " [D8c's printed E not reproduced: a new bootstrap interval]"
        R[c] = res
        E, lo, hi, pm, pse = res[tuple(sorted(seeds))]
        per = [res[(s,)] for s in seeds]
        ok = pm < -2 * pse and all(np.sign(x[3]) == np.sign(pm) for x in per)
        L.append(f"{c}: precondition (A216) level -4 minus level 0 pooled {pm:+.4f} (SE {pse:.4f}), passes {ok} | E {E:+.2f} cards (95% {lo:+.2f} "
                 f"to {hi:+.2f}){note} | per seed " + " ".join(f"{x[0]:+.2f}" for x in per)
                 + ("" if ok else " | reads: no vertex (A216: -4 is not below 0 by 2 SE with the same sign)"))
        R[c]["ok"] = ok
    a, b, m = R["T 20"], R["T 64"], R["T 20-45"]
    ka = tuple(sorted(seeds))
    clock = (a["ok"] and m["ok"] and abs(a[ka][0]) <= 1.5 and (a[ka][2] < m[ka][1] or a[ka][1] > m[ka][2])
             and all(a[(s,)][0] < m[(s,)][0] for s in seeds))
    notclock = (a["ok"] and b["ok"] and m["ok"] and abs(a[ka][0] - m[ka][0]) <= 1 and abs(b[ka][0] - m[ka][0]) <= 1 and not (a[ka][2] < m[ka][1] or a[ka][1] > m[ka][2])
                and not (b[ka][2] < m[ka][1] or b[ka][1] > m[ka][2]))
    band = ("no claim: a clock the bands read reads no vertex (A216)" if not (a["ok"] and m["ok"]) else
            "R-clock: under the strongest judge the remaining bias belongs to the clock's length" if clock else
            "R-not-clock: the residual is not the clock's" if notclock else "between, no claim")
    L.append(f"D8i band: {band} | T 20 within 1.5 cards of zero, its interval apart from T 20-45's and below it at each seed {clock} | T 20 and T 64 "
             f"both within 1 card of T 20-45 with overlapping intervals {notclock} | reported without a band: E at T 64 {b[ka][0]:+.2f}")
    return L


D8E = ROOT / "runs/D8e"
D8G = ROOT / "runs/D8g"


def read_f() -> list:
    """Plan row D8f (no games): per (list, field opponent) cell, the copies' gain at +4 over level 0, paired by deal, regressed on the
    opponent's copies of Trainers whose own text discards an Energy card attached to the other side's Pokemon (found by text, no card
    named; diagnosis only), SE clustered by opponent; on D8e's Trainer-only cells (the band) and D8b stage 1's cells (D8's rule)."""
    import re
    from rl.decks import Pool
    pool = Pool()
    rule = lambda c: c["superType"] == 2 and all(re.search(p, c.get("description") or "", re.I)
                                                for p in (r"discard", r"Energy cards? attached to", r"opponent's Pok"))
    hit = {c["fullName"] for c in pool.cards if rule(c)}
    spec = json.loads((OUT / "spec.json").read_text(encoding="utf-8"))
    cnt = [sum(x in hit for x in d["cards"]) for d in spec["lists"]]
    L = [f"D8f (no games): the Trainers whose text discards an Energy card attached to the opponent's Pokemon: "
         f"{sorted({c['name'] for c in pool.cards if rule(c)})}; their copies in each of the 24 lists: {cnt}"]
    sources = {"Trainers only (D8e)": (cells_of([(s, D8E / "trainers" / f"s{s}.json") for s in (11, 12)], [11, 12]), (11, 12)),
               "D8's rule (D8b stage 1)": (cells_of([(s, OUT / f"s{s}.json") for s in (1, 2)] + [(s, ROOT / "runs" / "D8b" / f"s{s}.json") for s in (1, 2)], [1, 2]), (1, 2))}

    def gains(cells, ss):
        g = collections.defaultdict(list)
        for bi, deals in cells.items():
            for key, dl in deals.items():
                if key[0] in ss and 0 in dl and 4 in dl:
                    g[(bi, key[1])].append(dl[4] - dl[0])
        return {k: float(np.mean(v)) for k, v in g.items()}

    def slope(gn):
        ks = sorted(gn)
        y = np.array([gn[k] for k in ks])
        X = np.column_stack([np.ones(len(ks)), [float(cnt[k[1]]) for k in ks]])
        Xi = np.linalg.inv(X.T @ X)
        b = Xi @ X.T @ y
        e = y - X @ b
        def cse(part):                      # SE of the slope clustered by k[part]: 1, the opponent's list; 0, the judged list
            grp = collections.defaultdict(list)
            for i, k in enumerate(ks):
                grp[k[part]].append(i)
            meat = sum(np.outer(X[ix].T @ e[ix], X[ix].T @ e[ix]) for ix in grp.values())
            return float(math.sqrt((Xi @ meat @ Xi * len(grp) / (len(grp) - 1))[1, 1])), len(grp)
        (so, go), (sl, gl) = cse(1), cse(0)
        return float(b[1]), so, sl, float(y.mean()), len(ks), go, gl
    R = {}
    for name, (cells, sds) in sources.items():
        for s in list(sds) + [None]:
            ss = set(sds) if s is None else {s}
            b, so, sl, m, n, go, gl = slope(gains(cells, ss))
            se_ = max(so, sl)                 # A217's "clustered by list": both readings printed, the band on the larger SE (11-30 17:29 CT)
            R[(name, s)] = (b, se_, m)
            L.append(f"{name}, {'pooled over the seeds' if s is None else f'deal seed {SEEDS[s]}'}: the gain at +4 over level 0 against the "
                     f"opponent's removal copies: slope {b:+.4f} a copy (SE {so:.4f} clustered by the opponent's list, {go} lists; {sl:.4f} by the judged list, "
                     f"{gl} lists; the band uses {se_:.4f}; {n} cells) | mean "
                     f"gain {m:+.4f}")
    gt = gains(sources["Trainers only (D8e)"][0], {11, 12})
    per = sorted(((float(np.mean([v for k, v in gt.items() if k[1] == o])), o) for o in {k[1] for k in gt}), reverse=True)
    L.append("Trainers only, each field opponent's mean gain at +4 (its removal copies): " + "; ".join(
        f"{spec['lists'][o]['name'][:28]} {g:+.4f} ({cnt[o]})" for g, o in per))
    key = "Trainers only (D8e)"
    b, se_, m = R[(key, None)]
    denial = b > 2 * se_ and all(R[(key, s)][0] > 0 for s in (11, 12))
    nod = abs(b) <= 2 * se_ and 2 * se_ <= m / 2
    band = ("R-denial: the extra Energy buys resilience to the field's Energy denial" if denial else
            "R-not-denial: the gain is not concentrated against Energy denial" if nod else "between, no claim")
    L.append(f"D8f band (Trainers only): {band} | slope above 0 by 2 SE pooled, same sign at each seed {denial} | within 2 SE of 0 with 2 SE "
             f"at most half the mean gain {nod} | read beside the archetype split above, not as a cause on its own (A217)")
    return L


def read_g(seeds: list) -> list:
    """Plan row D8g: D8e's Trainer-only copies (+4 and +8) against the lists' field (D8e's cells) and against their own unshifted
    list (the mirror: the same copies on the same deal seeds, only the opponent changed). The field arm's gain is the copy's score
    minus level 0's on the deal; the mirror arm's is the copy's score minus 0.5 (level 0 against itself); both per copy (list,
    field slot, deal), so the arms pair copy by copy."""
    spec = json.loads((OUT / "spec.json").read_text(encoding="utf-8"))
    Fc = cells_of([(s, D8E / "trainers" / f"s{s}.json") for s in seeds], seeds)
    Mc = cells_of([(s, D8G / "mirror" / f"s{s}.json") for s in seeds], seeds)
    L = [f"D8g: D8e's Trainer-only copies at +4 and +8, against the lists' field (D8e's cells) and against their own list (the mirror), "
         f"C49-sd greedy, deal seeds {[SEEDS[s] for s in seeds]}"]
    keys = {bi: sorted(k for k in Mc.get(bi, {}) if all(q in Mc[bi][k] for q in (4, 8)) and all(q in Fc.get(bi, {}).get(k, {}) for q in (0, 4, 8)))
            for bi in range(8)}
    if sum(len(v) >= 20 for v in keys.values()) < 8:
        return L + [f"D8g: {sum(len(v) >= 20 for v in keys.values())} of 8 lists with both arms on 20 or more copies, not read"]
    se = lambda x: float(x.std(ddof=1) / math.sqrt(len(x)))
    field = lambda k, ss, bis: np.array([Fc[bi][key][k] - Fc[bi][key][0] for bi in bis for key in keys[bi] if key[0] in ss])
    mirror = lambda k, ss, bis: np.array([Mc[bi][key][k] - 0.5 for bi in bis for key in keys[bi] if key[0] in ss])
    for bi in range(8):
        b = spec["bodies"][bi]
        L.append(f"{b['name'][:40]} ({len(keys[bi])} copies a level): " + " | ".join(
            f"{k:+d} field {field(k, set(seeds), [bi]).mean():+.4f} ({se(field(k, set(seeds), [bi])):.4f}), mirror {mirror(k, set(seeds), [bi]).mean():+.4f} "
            f"({se(mirror(k, set(seeds), [bi])):.4f})" for k in (4, 8)))
    R = {}
    for k in (4, 8):
        for s in list(seeds) + [None]:
            ss = set(seeds) if s is None else {s}
            f_, m_ = field(k, ss, range(8)), mirror(k, ss, range(8))
            d_ = f_ - m_
            R[(k, s)] = (float(d_.mean()), se(d_))
            L.append(f"{'pooled over the seeds' if s is None else f'deal seed {SEEDS[s]}'}, +{k} over the 8 lists, copy by copy: field gain "
                     f"{f_.mean():+.4f} (SE {se(f_):.4f}) | mirror gain {m_.mean():+.4f} (SE {se(m_):.4f}) | field minus mirror {d_.mean():+.4f} "
                     f"(SE {se(d_):.4f}; {len(d_)} copies)")
    field_wins = R[(4, None)][0] > 2 * R[(4, None)][1] and all(R[(4, s)][0] > 0 for s in seeds)
    same = all(abs(R[(k, None)][0]) <= 2 * R[(k, None)][1] and 2 * R[(k, None)][1] <= 0.02 for k in (4, 8))
    band = ("R-field: the extra Energy pays against the lists' field and not against the list itself" if field_wins else
            "R-not-field: the opponent does not explain the two benches' difference" if same else "between, no claim")
    L.append(f"D8g band: {band} | +4 field minus mirror above 0 by 2 SE pooled, same sign at each seed {field_wins} | within 2 SE at +4 and "
             f"+8 with 2 SE at most 0.02 {same}")
    return L




def read_e(seeds: list) -> list:
    """Plan row D8e (A216 addendum 2): C49-sd greedy at the 8 lists in the lists' field, levels 0, +4 and +8 basic Energy under
    D8's rule ("any": added Energy replaces non-Energy cards drawn uniformly) and under Trainers only, on the same fresh deals.
    Per rule each level minus level 0, paired by deal, per list and pooled, per seed and over both; the rules' difference,
    paired by deal; level 0's games in the two runs (the same deck on the same deal) as a determinism check."""
    spec = json.loads((OUT / "spec.json").read_text(encoding="utf-8"))
    C = {r: cells_of([(s, D8E / r / f"s{s}.json") for s in seeds], seeds) for r in ("any", "trainers")}
    has = lambda r, bi, key: all(q in C[r].get(bi, {}).get(key, {}) for q in (0, 4, 8))
    keys = {bi: sorted(key for key in C["any"].get(bi, {}) if has("any", bi, key) and has("trainers", bi, key)) for bi in range(8)}
    L = [f"D8e: C49-sd greedy, the 8 lists in the lists' field, levels 0, +4 and +8 basic Energy under D8's rule (any non-Energy card) and "
         f"Trainers only, the same deals, deal seeds {[SEEDS[s] for s in seeds]}"]
    if sum(len(v) >= 20 for v in keys.values()) < 8:
        return L + [f"D8e: {sum(len(v) >= 20 for v in keys.values())} of 8 lists with both rules on 20 or more shared deals, not read"]
    n0 = sum(len(v) for v in keys.values())
    same0 = sum(C["any"][bi][key][0] == C["trainers"][bi][key][0] for bi, ks in keys.items() for key in ks)
    L.append(f"level 0 in the two runs (the same deck on the same deal): {same0} of {n0} games scored the same")
    se = lambda x: float(x.std(ddof=1) / math.sqrt(len(x)))

    def dif(r, k, ss, bis):                     # per deal: level k minus level 0 under rule r
        return np.array([C[r][bi][key][k] - C[r][bi][key][0] for bi in bis for key in keys[bi] if key[0] in ss])

    def dd(k, ss, bis):                         # per deal: Trainers only minus D8's rule, each against its own level 0
        return dif("trainers", k, ss, bis) - dif("any", k, ss, bis)
    for bi in range(8):
        b = spec["bodies"][bi]
        best = {r: (0, 4, 8)[int(np.argmax([np.mean([C[r][bi][key][q] for key in keys[bi]]) for q in (0, 4, 8)]))] for r in ("any", "trainers")}
        L.append(f"{b['name'][:40]} ({len(keys[bi])} deals; own basic Energy {b['diag']['basic']}): "
                 + " | ".join(f"{r} {k:+d} {dif(r, k, set(seeds), [bi]).mean():+.4f} ({se(dif(r, k, set(seeds), [bi])):.4f})" for r in ("any", "trainers") for k in (4, 8))
                 + f" | best level: any {best['any']:+d}, Trainers only {best['trainers']:+d}")
    R = {}
    for k in (4, 8):
        for s in list(seeds) + [None]:
            ss = set(seeds) if s is None else {s}
            a_, t_, d_ = dif("any", k, ss, range(8)), dif("trainers", k, ss, range(8)), dd(k, ss, range(8))
            R[(k, s)] = (float(t_.mean()), se(t_), float(d_.mean()), se(d_))
            L.append(f"{'pooled over the seeds' if s is None else f'deal seed {SEEDS[s]}'}, +{k} minus 0 over the 8 lists, paired by deal: D8's rule "
                     f"{a_.mean():+.4f} (SE {se(a_):.4f}) | Trainers only {t_.mean():+.4f} (SE {se(t_):.4f}) | Trainers only minus D8's rule "
                     f"{d_.mean():+.4f} (SE {se(d_):.4f}; {len(d_)} deals)")
    trainers = all(R[(4, s)][0] > 2 * R[(4, s)][1] for s in seeds) and abs(R[(4, None)][2]) <= 2 * R[(4, None)][3]
    pokemon = all(R[(4, s)][2] < -2 * R[(4, s)][3] for s in seeds)
    if trainers:
        band = "R-Trainers: the judge prefers basic Energy over the lists' Trainers as much as over their cards at large"
    elif pokemon:
        band = "R-Pokemon-share: part of D8b's excess is the judge preferring Energy over the lists' Pokemon"
    else:
        band = "between, no claim"
    L.append(f"D8e band: {band} | Trainers only, +4 above 0 by 2 SE at both seeds "
             f"{all(R[(4, s)][0] > 2 * R[(4, s)][1] for s in seeds)}, within 2 SE of D8's rule pooled {abs(R[(4, None)][2]) <= 2 * R[(4, None)][3]} "
             f"| below D8's rule by 2 SE at both seeds {pokemon}")
    return L


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--build", action="store_true")
    ap.add_argument("--run", action="store_true")
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--limit", type=int, default=0, help="the first bodies only (a timed pilot)")
    ap.add_argument("--out", help="the cell's file name in runs/D8 (a pilot's, not s<seed>.json)")
    ap.add_argument("--out-dir", help="the cells' folder (default runs/D8; plan row D8b: runs/D8b)")
    ap.add_argument("--bodies", help="spec body indices, comma-separated (default all; D8b: 0-7, the lists)")
    ap.add_argument("--fields", help="lists, d0 or both (default both; D8b: lists)")
    ap.add_argument("--levels", help="Energy levels, comma-separated (default -4,-2,0,2,4; D8b stage 1: 6,8)")
    ap.add_argument("--read-b", nargs="+", type=int, help="plan row D8b stage 1: D8's cells joined with D8b's +6 and +8")
    ap.add_argument("--pilot", help="a pilot other than C49-sd (plan row D8b stage 2: a P7 run's checkpoint)")
    ap.add_argument("--read-b2", nargs="+", type=int, help="plan row D8b stage 2 over these deal seeds")
    ap.add_argument("--workers", type=int, default=6, help="6 beside P7's two training runs (16 threads in all)")
    ap.add_argument("--deals", type=int, default=0, help="the first n deals a field deck of the same 20 (plan row D8c: its timed pilot's choice)")
    ap.add_argument("--read-c", nargs="+", type=int, help="plan row D8c over these deal seeds")
    ap.add_argument("--rule", default="any", choices=("any", "trainers"), help="what added basic Energy replaces (plan row D8e)")
    ap.add_argument("--search", default="", choices=("", "full"), help="plan row D8d: the judge plays full-width search, both seats")
    ap.add_argument("--deadline", type=float, default=0, help="epoch seconds: stop at the first body boundary after it (D8d)")
    ap.add_argument("--trace", action="store_true", help="plan row D8o: P23's deck-thinning trace on every game (opt-in; off: unchanged)")
    ap.add_argument("--ko", action="store_true", help="plan row P29: the knockout trace on every game (opt-in; off: unchanged)")
    ap.add_argument("--ko-branch", help="plan row P31: a targets file of rl/p31_bench.py; the worker's koBranch runs at those turns (opt-in; off: unchanged)")
    ap.add_argument("--read-d", nargs="+", type=int, help="plan row D8d over these deal seeds (21 22)")
    ap.add_argument("--opponent", default="field", choices=("field", "self"), help="plan row D8g: each copy against its own unshifted list")
    ap.add_argument("--read-g", nargs="+", type=int, help="plan row D8g over these deal seeds (11 12)")
    ap.add_argument("--read-f", action="store_true", help="plan row D8f: the stored cells split by field opponent (no games)")
    ap.add_argument("--read-h", nargs="+", type=int, help="plan row D8h over these deal seeds (1 2)")
    ap.add_argument("--clock", default="", help="plan row D8i: the round rule's T for every game, fixed (\"20\") or drawn (\"20-45\"); default 20-45")
    ap.add_argument("--read-i", nargs="+", type=int, help="plan row D8i over these deal seeds (1 2)")
    ap.add_argument("--read-e", nargs="+", type=int, help="plan row D8e over these deal seeds (11 12)")
    ap.add_argument("--read", nargs="+", type=int)
    a = ap.parse_args(argv)
    if a.build:
        build()
    if a.run:
        run(a)
    if a.read:
        emit(read(a.read))
    if a.read_b:
        emit(read_b(a.read_b))
    if a.read_b2:
        emit(read_b2(a.read_b2))
    if a.read_c:
        emit(read_c(a.read_c))
    if a.read_e:
        emit(read_e(a.read_e))
    if a.read_d:
        emit(read_d(a.read_d))
    if a.read_g:
        emit(read_g(a.read_g))
    if a.read_f:
        emit(read_f())
    if a.read_h:
        emit(read_h(a.read_h))
    if a.read_i:
        emit(read_i(a.read_i))


if __name__ == "__main__":
    main()

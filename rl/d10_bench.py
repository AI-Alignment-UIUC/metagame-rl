"""Plan row D10 (research, design §E.3c's D-only pilot; approved with one change, the auditor's A237 note 20:37 CT 12-04): before any
coupling, do level D's seats climb Energy-heavy under U1 on the spec's game? 8 seats from C30's generator (rl/decks.py wide_deck, the
rules-only practice decks), redrawn until their basic Energy is 9, 12, 16, 19, 23, 26, 30 and 33 (the generator's 5th-95th percentile).
Each climbs by design §D's single-card cycle as D9 ran it (rl/climb_bench.py: price_bench's sampler at r 10, cycle_bench's fit and batch
rule, D.11's trust region: k starts at 4, doubles at a ratio of 0.75, halves under 0.5, 1 to 15), judged by frozen U1
(runs/P21/U1/model_st3.pt), greedy, untimed, the spec's payoff, against the other 7 seats as they stood when the cycle began. Evaluation
of level D only; U1 is frozen; no list enters anything but the readout's 13.5/28/18.

Per cycle a seat prices 6,250 blocks (50,000 games, D.11's targeted repricing cost): cycle 1 over every pool card one more copy of which
is legal (no earlier list to target), later cycles over its last list's top 40 plus 20 drawn (D9's). The 8 x 8 seat payoff matrix (40
deals a pair, both seats on each deal, P29's koTrace for the first Prize turn) is played at the start and after each cycle.

  .venv/Scripts/python -m rl.d10_bench --build          (the seats; prints the start decks in full)
  .venv/Scripts/python -m rl.d10_bench --check          (the start decks legal at their targets; D7's batch reproduced from its stored lists)
  .venv/Scripts/python -m rl.d10_bench --time           (one chunk of one seat's list: seconds and games, the repricing rate)
  .venv/Scripts/python -m rl.d10_bench --matrix         (the payoff matrix of the seats as they stand, if not on file)
  .venv/Scripts/python -m rl.d10_bench --cycle [--deadline t]   (the current cycle's next seats; exit 6 at the stage's end, state saved)
  .venv/Scripts/python -m rl.d10_bench --read
"""
import argparse
import collections
import json
import math
import statistics
import sys
import time
from pathlib import Path

import numpy as np

from rl.outcome_head import emit

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "runs/D10"
U1 = "runs/P21/U1/model_st3.pt"
TARGETS = (9, 12, 16, 19, 23, 26, 30, 33)
R, BLOCKS, TOP, DRAW = 10, 6250, 40, 20
K0, KMAX = 4, 15
SEED0, GEN_SEED = 9801, 1010
MATRIX_DEALS = 40
LISTS_MEDIAN = "13.5/28/18"
CYCLES, D10_BANDS = 2, True             # plan row E-b1 (rl/eb1_bench.py) sets None and False: its own count of cycles and its own drift check


def untimed():
    """The spec's game for D9's code: no round rule (the worker's default is untimed with deck-out wins paid 1)."""
    import rl.block_bench as bb
    import rl.price_bench as pb
    bb.CLOCK = 0
    pb.CLOCK = 0
    pb.CUT_SCORE = None                 # the auditor (20:48 CT): a game cut at MAX_STEPS left out and counted, a real draw 0.5 (T4 condition 2)


def load() -> dict:
    return json.loads((OUT / "state.json").read_text(encoding="utf-8"))


def save(st: dict) -> None:
    (OUT / "state.json").write_text(json.dumps(st, indent=1), encoding="utf-8")


def seed(st: dict) -> int:
    s = st["next_seed"]
    st["next_seed"] += 1
    save(st)
    return s


def shape(card: dict, d: list) -> dict:
    n = lambda f: sum(f(card[c]) for c in d)
    return {"P": n(lambda x: x["superType"] == 1), "T": n(lambda x: x["superType"] == 2), "E": n(lambda x: x["superType"] == 3),
            "basic": n(lambda x: x["superType"] == 3 and x.get("energyType") == 0), "special": n(lambda x: x["superType"] == 3 and x.get("energyType") != 0)}


def pte(s: dict) -> str:
    return f"{s['P']}/{s['T']}/{s['E']} (basic {s['basic']}, special {s['special']})"


def build() -> None:
    from rl.climb_bench import tools
    from rl.decks import wide_deck
    pool, legal, card, *_ = tools()
    OUT.mkdir(parents=True, exist_ok=True)
    assert not (OUT / "state.json").exists(), "runs/D10/state.json exists: the climb has started"
    rng = np.random.default_rng(GEN_SEED)
    seats, L = [], []
    for t in TARGETS:
        draws = 0
        while True:
            draws += 1
            d = pool.names(wide_deck(pool, rng))
            if shape(card, d)["basic"] == t:
                break
        assert legal(d)
        seats.append({"target": t, "draws": draws, "start": sorted(d), "base": sorted(d), "k": K0, "cycles": []})
        cnt = collections.Counter(d)
        L.append(f"seat {len(seats) - 1} (basic Energy {t}; {draws} draws of the generator, seed {GEN_SEED}): {pte(shape(card, d))} | "
                 + ", ".join(f"{k} x{v}" for k, v in sorted(cnt.items())))
    save({"seats": seats, "cycle": 1, "next_seed": SEED0, "stopped": None, "current": None, "cycles": [], "pilot": U1})
    (OUT / "start-decks.txt").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L), flush=True)


def check() -> int:
    """The start decks are legal at their targets; D7's batch is reproduced from its two stored lists by cycle_bench's reader."""
    from rl import cycle_bench as cb
    from rl.climb_bench import tools
    pool, legal, card, *_ = tools()
    st = load()
    ok1 = all(legal(s["start"]) and shape(card, s["start"])["basic"] == s["target"] and len(s["start"]) == 60 for s in st["seats"])
    print(f"D10 check 1: the 8 start decks legal (60 cards, construction rules) at basic Energy {', '.join(str(s['target']) for s in st['seats'])}: "
          f"{'passed' if ok1 else 'FAILED'}", flush=True)
    spec = json.loads((ROOT / "runs/D7/spec.json").read_text(encoding="utf-8"))
    stored = json.loads((ROOT / "runs/D7/batch.json").read_text(encoding="utf-8"))
    B = cb.batch_of(spec, cb.lists(spec), card)
    same = [(a["in"], a["out"]) == (b["in"], b["out"]) and abs(a["score"] - b["score"]) < 1e-9 for a, b in zip(B["swaps"], stored["swaps"])]
    ok2 = len(B["swaps"]) == len(stored["swaps"]) and all(same) and abs(B["pred"] - stored["pred"]) < 1e-9
    print(f"D10 check 2: D7's batch from runs/D7's two stored lists: {len(B['swaps'])} swaps against {len(stored['swaps'])} stored, {sum(same)} identical "
          f"(in, out, score to 1e-9), predicted {B['pred']:+.6f} against {stored['pred']:+.6f}: {'passed' if ok2 else 'FAILED'}", flush=True)
    return 0 if ok1 and ok2 else 1


def spec_for(st: dict, s: int, field: list, c: int) -> dict:
    from rl.climb_bench import tools
    pool, _, _, basicE, *_ = tools()
    seat, have = st["seats"][s], collections.Counter(st["seats"][s]["base"])
    ok = sorted(x["fullName"] for x in pool.cards if have[x["fullName"]] < 4 or basicE(x["fullName"]))
    if c == 1 or not seat["cycles"]:
        cands = ok
    else:
        top = [n for n in seat["cycles"][-1]["top"] if n in ok][:TOP]
        rest = [n for n in ok if n not in top]
        cands = top + sorted(rest[i] for i in np.random.default_rng([SEED0, c, s]).choice(len(rest), size=min(DRAW, len(rest)), replace=False))
    return {"name": f"D10 cycle {c} seat {s}", "base_name": f"seat {s} at cycle {c}", "base": seat["base"], "cands": cands, "named": [], "blocks": {},
            "field": [{"name": f"seat {j}", "cards": d} for j, d in enumerate(field) if j != s]}


def time_pilot(workers: int) -> None:
    """One chunk (400 blocks, 3,200 games) of seat 0's cycle-1 list on a scratch file: the repricing rate."""
    from rl import price_bench
    untimed()
    st = load()
    d = OUT / "time"
    d.mkdir(parents=True, exist_ok=True)
    spec = spec_for(st, 0, [x["base"] for x in st["seats"]], 1)
    (d / "spec.json").write_text(json.dumps(spec, indent=1), encoding="utf-8")
    rel = lambda p: p.relative_to(ROOT).as_posix()
    price_bench.run(argparse.Namespace(spec=rel(d / "spec.json"), r=R, game_seed=SEED0 - 1, blocks=400, out=rel(d / "list.json"), workers=workers,
                                       chunk=400, pilot=U1, deadline=0))
    c = json.loads((d / "list.json").read_text(encoding="utf-8"))
    half = sum(v == 0.5 for y in c["y"] for v in y if v is not None)
    cuts = c.get("cuts", 0)
    rate = c["games"] / max(c["seconds"], 1e-9)
    per_cycle = 8 * (BLOCKS * 8 + 10010) / rate / 60
    print(f"D10 time: seat 0's list, 400 blocks at {workers} workers: {c['games']} games, {c['errors']} errors, draws {half}, MAX_STEPS cuts {cuts} (left out), {c['seconds']:.0f} s, "
          f"{rate:.1f} games a second | a cycle (8 seats x (50,000 list + 10,010 confirmation games)) at this rate: about {per_cycle:.0f} minutes (estimate)", flush=True)


def confirm(base: list, deck: list, field: list, game_seed: int, workers: int) -> dict:
    """climb_bench.confirm's games (the step's deck against the base, each against the same field on the same deals), with a game cut at
    MAX_STEPS left out of the paired difference and counted (the auditor, 20:48 CT); a real draw scores 0.5."""
    from rl import limits
    from rl.climb_bench import DEALS
    from rl.gpu_matrix import GpuMatrix, load_policy
    from rl.remote import RemotePool
    from rl.swap_bench import hold
    F = len(field)
    decks = field + [{"name": "base", "cards": base}, {"name": "step", "cards": deck}]
    workers = limits.cap_workers(workers)
    limits.apply("cuda", workers)
    model, _ = load_policy(U1, "cuda")
    hold(print)
    rp = RemotePool(workers)
    rp.pace = 0.25
    try:
        gm = GpuMatrix.attach(model, rp, workers, device="cuda")
        gm.play(decks, math.ceil(DEALS * 12 / F), game_seed, pairs=[(F + q, f) for q in (0, 1) for f in range(F)], pair_keys=[f for _ in (0, 1) for f in range(F)],
                round_turns=0)
    finally:
        rp.close()
    by = collections.defaultdict(dict)
    errors = cuts = 0
    for r in gm.results:
        errors += bool(r.get("error"))
        cuts += (not r.get("error")) and r["winner"] == -1
        if not r.get("error") and r["winner"] != -1:
            by[(r["j"], r["seed"])][r["i"] - F] = 1.0 if r["winner"] == r["iSeat"] else 0.0 if r["winner"] in (1, 2) else 0.5
    d = np.array([v[1] - v[0] for v in by.values() if 0 in v and 1 in v])
    return {"seed": game_seed, "gain": float(d.mean()), "se": float(d.std(ddof=1) / math.sqrt(len(d))), "deals": int(len(d)),
            "games": len(gm.results), "errors": errors, "cuts": int(cuts), "seconds": gm.last.get("seconds")}


def matrix(tag: str, workers: int) -> None:
    """The seats' payoff matrix under U1: every pair of seats on MATRIX_DEALS deals, both seats on each deal, with P29's koTrace."""
    from rl import limits
    from rl.gpu_matrix import canon_of, chain_of, history_of, load_policy, shards_for
    from rl.remote import RemotePool
    out = OUT / f"matrix-{tag}.json"
    if out.exists():
        return print(f"D10 matrix {tag}: on file")
    st = load()
    decks = [{"name": f"seat {s}", "cards": x["base"]} for s, x in enumerate(st["seats"])]
    gs = SEED0 + 500 + (0 if tag == "c0" else int(tag[1:]))
    jobs = [{"i": a, "j": b, "iSeat": q, "seed": gs * 1000003 + (a * 8 + b) * 1000 + d}
            for a in range(len(decks)) for b in range(a + 1, len(decks)) for d in range(MATRIX_DEALS) for q in (1, 2)]
    workers = limits.cap_workers(workers)
    limits.apply("cuda", workers)
    model, _ = load_policy(U1, "cuda")
    models = {0: model}
    rp = RemotePool(workers)
    rp.pace = 0.25
    t0 = time.time()
    try:
        replies = []
        for shards in shards_for(jobs, workers, keyed=True):
            msgs = [{"cmd": "games", "encoding": "tokens", "decks": decks, "jobs": s, "greedy": True, "concurrency": 16, "valueAtTurn": 0,   # 16: koTrace held 1.25 GB a worker at 64
                     "history": history_of(models), "chain": chain_of(models), "canon": canon_of(models), "roundTurns": 0, "koTrace": True} for s in shards]
            replies += rp.collect(msgs, models, "cuda")
    finally:
        rp.close()
    res = [{"i": r["i"], "j": r["j"], "iSeat": r["iSeat"], "winner": r["winner"], "ending": r.get("ending"), "turns": r.get("turns"),
            "error": bool(r.get("error")), "koTrace": r.get("koTrace")} for rep in replies for r in rep["results"]]
    out.write_text(json.dumps({"tag": tag, "decks": decks, "seconds": round(time.time() - t0, 1), "results": res}), encoding="utf-8")
    errs = sum(x["error"] for x in res)
    print(time.strftime("%Y-%m-%d %H:%M:%S ") + f"D10 matrix {tag}: {len(res)} games, {errs} errors, {time.time() - t0:.0f} s", flush=True)
    if errs > 0.02 * len(res):
        sys.exit(2)


def matrix_lines(tag: str) -> list:
    from rl.s2_bench import first_prize
    f = OUT / f"matrix-{tag}.json"
    if not f.exists():
        return [f"matrix {tag}: not on file"]
    m = json.loads(f.read_text(encoding="utf-8"))
    res = [x for x in m["results"] if not x["error"]]
    cuts = sum(x["winner"] == -1 for x in res)
    n = len(m["decks"])
    W = np.full((n, n), np.nan)
    sc = collections.defaultdict(list)
    fp, tu = collections.defaultdict(list), collections.defaultdict(list)
    for x in res:
        if x["winner"] == -1:
            continue
        v = 1.0 if x["winner"] == x["iSeat"] else 0.0 if x["winner"] in (1, 2) else 0.5
        sc[(x["i"], x["j"])].append(v)
        sc[(x["j"], x["i"])].append(1 - v)
        for s, seat in ((x["i"], x["iSeat"]), (x["j"], 3 - x["iSeat"])):
            t = first_prize(x, seat)
            if t is not None:
                fp[s].append(t)
            if x.get("turns") is not None:
                tu[s].append(x["turns"])
    for (a, b), v in sc.items():
        W[a, b] = np.mean(v)
    row = np.nanmean(W, axis=1)
    L = [f"matrix {tag} ({len(res)} games, {sum(x['error'] for x in m['results'])} errors, MAX_STEPS cuts {cuts}, {m['seconds']:.0f} s): win share of the row seat, "
         f"{2 * MATRIX_DEALS} games a pair"]
    for a in range(n):
        L.append(f"  seat {a}: " + " ".join("  -  " if a == b else f"{W[a, b]:.2f}" for b in range(n)) + f" | mean {row[a]:.3f} | first Prize taken, turn "
                 f"{np.mean(fp[a]) if fp[a] else float('nan'):.1f} | game turns {np.mean(tu[a]) if tu[a] else float('nan'):.1f}")
    L.append(f"matrix {tag}: seats by mean win share " + ", ".join(f"{a} ({row[a]:.3f})" for a in np.argsort(-row)))
    return L


def stage_end(a, st: dict, what: str, margin: float = 180) -> None:
    if getattr(a, "deadline", 0) and time.time() + margin > a.deadline:
        save(st)
        print(f"D10 stage time: saved before {what}", flush=True)
        sys.exit(6)


def seat_cycle(a, st: dict, s: int, c: int) -> dict:
    """D9's cycle (rl/climb_bench.py cycle) for seat s against the other seats as they stood at the cycle's start."""
    from rl import price_bench
    from rl.climb_bench import apply, tools
    from rl.cycle_bench import batch_of, fit_chunked
    pool, legal, card, *_ = tools()
    cur, seat = st["current"], st["seats"][s]
    field = cur["field"]
    d = OUT / f"c{c}" / f"s{s}"
    ss = cur["seat"].setdefault(str(s), {"list_seed": None, "attempts": [], "kk": None, "k_in": seat["k"]})
    if ss["list_seed"] is None:
        d.mkdir(parents=True, exist_ok=True)
        (d / "spec.json").write_text(json.dumps(spec_for(st, s, field, c), indent=1), encoding="utf-8")
        ss["list_seed"] = seed(st)
        save(st)
    spec = json.loads((d / "spec.json").read_text(encoding="utf-8"))
    rel = lambda p: p.relative_to(ROOT).as_posix()
    price_bench.run(argparse.Namespace(spec=rel(d / "spec.json"), r=R, game_seed=ss["list_seed"], blocks=BLOCKS, out=rel(d / "list.json"),
                                       workers=a.workers, chunk=400, pilot=U1, deadline=getattr(a, "deadline", 0)))
    cell = json.loads((d / "list.json").read_text(encoding="utf-8"))
    F = fit_chunked(spec, cell)
    K, J = F["K"], F["J"]
    t = F["theta"][K + J:] / np.sqrt(np.diag(F["V"])[K + J:])
    plac = float(np.mean(np.abs(t) > 2))
    B = batch_of(spec, [F], card)
    order = [i for i in np.argsort(-np.nan_to_num(B["shrunk"], nan=-9)) if not np.isnan(B["shrunk"][i])]
    half = sum(v == 0.5 for y in cell["y"] for v in y if v is not None)          # real draws (cuts are left out)
    cuts = cell.get("cuts", 0)
    base = seat["base"]
    rec = {"cycle": c, "seat": s, "base": base, "cands": len(spec["cands"]), "list_seed": ss["list_seed"], "games": cell["games"], "list_errors": cell["errors"],
           "half": half, "cuts": cuts, "list_seconds": cell["seconds"], "placebo_share": plac, "tau2": B["tau2"], "batch": B["swaps"],
           "top": [spec["cands"][i] for i in order[:TOP]], "k_in": ss["k_in"], "stop": None}
    if cell["errors"] > 0.02 * cell["games"]:
        rec["stop"] = f"game errors over 2% in seat {s}'s list"
    elif cuts > 0.01 * cell["games"]:
        rec["stop"] = f"MAX_STEPS cuts over 1% in seat {s}'s list ({cuts} of {cell['games']})"
    elif plac > 0.15:
        rec["stop"] = f"placebo share {plac:.3f} above 0.15 in seat {s}'s list"
    elif B["swaps"]:
        kk = ss["kk"] or min(seat["k"], len(B["swaps"]))
        while True:
            ss["kk"] = kk
            done = [x for x in ss["attempts"] if x["k"] == kk]
            if done:
                res = done[-1]
            else:
                deck = apply(base, B["swaps"][:kk])
                assert legal(deck), "the step's deck is not legal"
                stage_end(a, st, f"seat {s}'s confirmation")
                res = confirm(base, deck, [{"name": f"seat {j}", "cards": x} for j, x in enumerate(field) if j != s], seed(st), a.workers)
                res.update({"k": kk, "pred": float(sum(x["score"] for x in B["swaps"][:kk])),
                            "pred_se": float(math.sqrt(sum(x["se"] ** 2 for x in B["swaps"][:kk])))})
                res["ratio"] = res["gain"] / res["pred"]
                ss["attempts"].append(res)
                save(st)
            if res["errors"] > 0.02 * res["games"]:
                rec["stop"] = f"game errors over 2% in seat {s}'s confirmation"
                break
            if res["cuts"] > 0.01 * res["games"]:
                rec["stop"] = f"MAX_STEPS cuts over 1% in seat {s}'s confirmation ({res['cuts']} of {res['games']})"
                break
            if res["gain"] > 2 * res["se"]:
                rec["applied"] = {"k": kk, "swaps": B["swaps"][:kk]}
                seat["base"] = apply(base, B["swaps"][:kk])
                seat["k"] = min(KMAX, 2 * kk) if res["ratio"] >= 0.75 else max(1, kk // 2) if res["ratio"] < 0.5 else kk
                break
            if kk == 1:
                seat["k"] = 1
                break
            kk = max(1, kk // 2)
            seat["k"] = kk
    rec["attempts"], rec["k_out"], rec["new"] = ss["attempts"], seat["k"], seat["base"]
    rec["confirm_seconds"] = float(sum(x.get("seconds") or 0 for x in ss["attempts"]))
    rec["confirm_games"] = int(sum(x["games"] for x in ss["attempts"]))
    rec["confirm_cuts"] = int(sum(x.get("cuts", 0) for x in ss["attempts"]))
    return rec


def bands(st: dict, card: dict, ref: list = None, what: str = "from each seat's start") -> tuple:
    """The auditor's bands on the seats' changes from a reference (default each seat's start deck; A239: after cycle 2 also from the
    cycle-1 decks): sign counts across the 8 seats."""
    ref = ref or [x["start"] for x in st["seats"]]
    sh = [(shape(card, r), shape(card, x["base"])) for r, x in zip(ref, st["seats"])]
    dE = [b["basic"] - a["basic"] for a, b in sh]
    dT = [b["T"] - a["T"] for a, b in sh]
    up, down = sum(v > 0 for v in dE), sum(v < 0 for v in dE)
    low = [b["basic"] for (a, b), x in zip(sh, st["seats"]) if x["target"] <= 16]
    tdown = sum(v < -4 for v in dT)
    heavy = up >= 7 or any(v > 20 for v in low) or tdown >= 6
    spread = max(up, down) <= 5 and all(v < 20 for v in low)
    band = ("no claim: both hold" if heavy and spread else
            "R-drift-heavy: under U1 the climb goes Energy-heavy, so coupling would feed the stall" if heavy else
            "R-drift-spread: under U1 the population keeps fast decks; E-b's coupling can proceed" if spread else "between, no claim")
    line = (f"D10 band (the auditor's, by seats, {what}; one seed, one judge: a lead): {band} | basic Energy change by seat {', '.join(f'{v:+d}' for v in dE)}: "
            f"{up} up, {down} down, {8 - up - down} same | the low seats (start 16 or fewer) now {', '.join(map(str, low))} | Trainer change by seat "
            f"{', '.join(f'{v:+d}' for v in dT)}: {tdown} down by more than 4 | seats' median basic Energy {statistics.median(a['basic'] for a, _ in sh)} at the "
            f"reference, {statistics.median(b['basic'] for _, b in sh)} now")
    return heavy, line


def cycle(a) -> None:
    from rl.climb_bench import tools
    untimed()
    st = load()
    if st["stopped"]:
        return print(f"D10: stopped ({st['stopped']}); no cycle")

    card = tools()[2]
    c = st["cycle"]
    if st["current"] is None:
        st["current"] = {"cycle": c, "field": [x["base"] for x in st["seats"]], "seat": {}, "recs": [], "t0": time.time()}
        save(st)
    cur = st["current"]
    for s in range(len(st["seats"])):
        if any(r["seat"] == s for r in cur["recs"]):
            continue
        rec = seat_cycle(a, st, s, c)
        cur["recs"].append(rec)
        save(st)
        print(f"D10 cycle {c} seat {s}: {pte(shape(card, rec['base']))} -> {pte(shape(card, rec['new']))}; {len(rec['batch'])} swaps clear the rule, "
              + (f"k {rec['applied']['k']} applied" if rec.get("applied") else "no step") + f"; list {rec['games']} games {rec['list_seconds']:.0f} s, "
              f"confirmations {rec['confirm_games']} games {rec['confirm_seconds']:.0f} s" + (f"; STOP: {rec['stop']}" if rec["stop"] else ""), flush=True)
        if rec["stop"]:
            st["stopped"] = rec["stop"]
            save(st)
            return
    stage_end(a, st, f"cycle {c}'s matrix", margin=600)
    matrix(f"c{c}", a.matrix_workers)
    heavy, line = bands(st, card) if D10_BANDS else (False, "")
    if c >= 2 and D10_BANDS:                                                       # A239: also from the decks the last cycle began with (the cycle-1 decks)
        _, prev = bands(st, card, [r["base"] for r in sorted(cur["recs"], key=lambda r: r["seat"])], f"from the cycle-{c - 1} decks")
        line = line + " || " + prev
    secs = sum(r["list_seconds"] + r["confirm_seconds"] for r in cur["recs"])
    games = sum(r["games"] + r["confirm_games"] for r in cur["recs"])
    st["cycles"].append({"cycle": c, "recs": cur["recs"], "games": games, "game_seconds": secs, "band": line, "heavy": heavy})
    for x, r in zip(st["seats"], sorted(cur["recs"], key=lambda r: r["seat"])):
        x["cycles"].append({"top": r["top"], "applied": bool(r.get("applied"))})
    st["current"] = None
    st["cycle"] += 1
    if heavy and c == 1:
        st["stopped"] = "R-drift-heavy after cycle 1 (the auditor's stop)"
    elif CYCLES and c >= CYCLES:
        st["stopped"] = f"{CYCLES} cycles done"
    save(st)
    print(f"D10 cycle {c} done: {games} games, {secs / 60:.1f} minutes of games | {line}", flush=True)


def read() -> list:
    from rl.climb_bench import tools
    st = load()
    card = tools()[2]
    L = ["D10: 8 seats from C30's generator at basic Energy 9-33 climb by D9's single-card cycle (r 10, 6,250 blocks a list, D.11's trust region) "
         "under frozen U1, greedy, untimed, each against the other 7 seats as the cycle began; one seed; evaluation of level D only"]
    for s, x in enumerate(st["seats"]):
        a, b = shape(card, x["start"]), shape(card, x["base"])
        L.append(f"seat {s} (start basic {x['target']}): start {pte(a)} | now {pte(b)} | change P {b['P'] - a['P']:+d}, T {b['T'] - a['T']:+d}, basic "
                 f"{b['basic'] - a['basic']:+d} | against the lists' median {LISTS_MEDIAN} (evaluation only): T {b['T'] - 28:+d}, E {b['E'] - 18:+d}")
    L += matrix_lines("c0")
    for cy in st["cycles"]:
        for r in sorted(cy["recs"], key=lambda r: r["seat"]):
            ap = r.get("applied")
            L.append(f"cycle {cy['cycle']} seat {r['seat']}: {r['cands']} candidates, list {r['games']} games ({r['list_errors']} errors, draws {r['half']}, MAX_STEPS cuts "
                     f"{r['cuts']} left out; confirmation cuts {r['confirm_cuts']}; {r['list_seconds']:.0f} s), "
                     f"placebo {r['placebo_share']:.3f}, {len(r['batch'])} swaps clear the rule, k in {r['k_in']} | "
                     + "; ".join(f"k {t['k']}: {t['gain']:+.4f} (SE {t['se']:.4f}) against {t['pred']:+.4f}, ratio {t['ratio']:.2f}" for t in r["attempts"])
                     + (" | applied: " + "; ".join(f"{w['in']} in for {w['out']}" for w in ap["swaps"]) if ap else " | no step")
                     + f" | {pte(shape(card, r['base']))} -> {pte(shape(card, r['new']))}, k out {r['k_out']}")
        L.append(f"cycle {cy['cycle']}: {cy['games']} games, {cy['game_seconds'] / 60:.1f} minutes of games (the cost the auditor asked measured)")
        L += matrix_lines(f"c{cy['cycle']}")
        L.append(f"after cycle {cy['cycle']}: {cy['band']}")
    L.append(f"stopped: {st['stopped']}" if st["stopped"] else f"running: cycle {st['cycle']}" + (f", {len(st['current']['recs'])} of 8 seats done" if st["current"] else ""))
    return L


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    for f in ("build", "check", "time", "matrix", "cycle", "read"):
        ap.add_argument(f"--{f}", action="store_true")
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--matrix-workers", type=int, default=6, help="the traced matrix games (P29's koTrace holds clones)")
    ap.add_argument("--deadline", type=float, default=0)
    a = ap.parse_args(sys.argv[1:] if argv is None else argv)
    if a.build:
        build()
    elif a.check:
        sys.exit(check())
    elif a.time:
        time_pilot(a.workers)
    elif a.matrix:
        matrix(f"c{load()['cycle'] - 1}", a.matrix_workers)
    elif a.cycle:
        cycle(a)
    elif a.read:
        emit(read(), OUT / "result.txt")
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()

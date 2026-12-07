"""Plan row E-b1 (research, design §E.3c's first row after D10; approved with two changes, the auditor's A239 note 02:08 CT 12-05): does
practising on the decks level D proposes, as it proposes them, make the judge price the lists nearer their count on the spec's game?

U1-S: U1 (runs/P21/U1, stage 3, iteration 345) alternates stage D (one level-D cycle on 4 seats, D10's cycle-2 decks of seats 0, 2, 5 and
7, by D10's machinery with U1-S frozen at the pair's start) and stage P (48 iterations, about 26,000 games, on the practice file: the
matchups among the 4 current seats and their last two ancestors, 0.75 of the file, with 0.25 drawn from U1's own random pool). U1-C, the
concurrent control: U1 continued on its own random pool for the same iterations and per-iteration seeds, in turns with U1-S. Level D's
cycles continue D10's numbering (cycle 3 is pair 1) and each seat's trust region. Readouts after pairs 2 and 4: the lists' E on V7's exact
untimed bench for both arms, paired by deal, and U1-S against V-re on the lists' mirrors. Evaluation of the lists only at the readouts.

  .venv/Scripts/python -m rl.eb1_bench --build                 (runs/Eb1/D/state.json from D10's seats; the arms' folders are the chain's copies)
  .venv/Scripts/python -m rl.eb1_bench --stage-d K [--deadline t]   (pair K's level-D cycle; exit 6 at the stage's end; then the practice file)
  .venv/Scripts/python -m rl.eb1_bench --drift K               (exit 1 when the drift stop fires: all 4 seats up 2 or more basic Energy, pairs 1-2)
  .venv/Scripts/python -m rl.eb1_bench --health K              (both arms' training since pair K's start; exit 1 on a training failure)
  .venv/Scripts/python -m rl.eb1_bench --h2h K --seed 9201     (U1-S at pair K against V-re on the lists' mirrors, both greedy)
  .venv/Scripts/python -m rl.eb1_bench --futile                (pair 2: exit 1 when U1-S's E minus U1-C's is at or above 0)
  .venv/Scripts/python -m rl.eb1_bench --read
"""
import argparse
import json
import math
import random
import sys
from pathlib import Path

import numpy as np

from rl.outcome_head import emit

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "runs/Eb1"
D10 = ROOT / "runs/D10"
FREE = ROOT / "runs/baseline/C49-sd/practice-matchups.json"
SEATS_FROM = (0, 2, 5, 7)
START_IT, ITERS, PAIRS = 345, 48, 4
FIRST_CYCLE = 3                          # D10 ran cycles 1 and 2
SEED0 = 9901
CEILING, MARGIN = 4.58, 0.56


def d10_for(judge: str):
    """D10's machinery pointed at E-b1's level-D state and the pair's frozen judge."""
    from rl import d10_bench as d
    d.OUT, d.U1, d.CYCLES, d.D10_BANDS = OUT / "D", judge, None, False
    return d


def tools():
    from rl.climb_bench import tools as t
    return t()[2]


def build() -> None:
    d10 = json.loads((D10 / "state.json").read_text(encoding="utf-8"))
    assert d10["stopped"] == "2 cycles done", "D10 has not ended its 2 cycles"
    (OUT / "D").mkdir(parents=True, exist_ok=True)
    assert not (OUT / "D" / "state.json").exists(), "runs/Eb1/D/state.json exists"
    c1 = {r["seat"]: r["base"] for r in d10["cycles"][1]["recs"]}           # the decks cycle 2 began with (the end of cycle 1)
    seats = []
    for s in SEATS_FROM:
        x = d10["seats"][s]
        seats.append({"target": x["target"], "d10_seat": s, "start": x["base"], "base": x["base"], "k": x["k"], "cycles": x["cycles"],
                      "ancestors": [c1[s], x["start"]]})
    st = {"seats": seats, "cycle": FIRST_CYCLE, "next_seed": SEED0, "stopped": None, "current": None, "cycles": [], "pilot": None, "judges": {}}
    (OUT / "D" / "state.json").write_text(json.dumps(st, indent=1), encoding="utf-8")
    card = tools()
    from rl.d10_bench import pte, shape
    for i, x in enumerate(seats):
        print(f"E-b1 seat {i} (D10 seat {x['d10_seat']}): start {pte(shape(card, x['start']))}, k {x['k']}; ancestors {pte(shape(card, x['ancestors'][0]))} and "
              f"{pte(shape(card, x['ancestors'][1]))}", flush=True)


def state() -> dict:
    return json.loads((OUT / "D" / "state.json").read_text(encoding="utf-8"))


def practice(K: int, st: dict) -> None:
    """Pair K's practice file: 1,536 matchups among the 4 current seats and their last two ancestors (12 decks, every ordered pair of
    distinct decks, cycled in a seeded order) and 512 drawn from U1's own random pool (0.25), shuffled; 2,048 like the pool's own file."""
    f = OUT / f"practice-p{K}.json"
    if f.exists():
        return
    decks = []
    for i, x in enumerate(st["seats"]):
        decks.append({"name": f"seat{i}-p{K}", "cards": x["base"]})
        decks += [{"name": f"seat{i}-p{K}-a{j + 1}", "cards": a} for j, a in enumerate(x["ancestors"])]
    pairs = [(a, b) for a in range(len(decks)) for b in range(len(decks)) if a != b]
    rng = random.Random(SEED0 + K)
    rng.shuffle(pairs)
    seat_m = [[decks[a], decks[b]] for a, b in (pairs * (1536 // len(pairs) + 1))[:1536]]
    pool = json.loads(FREE.read_text(encoding="utf-8"))
    own = [pool[i] for i in rng.sample(range(len(pool)), 512)]
    m = seat_m + own
    rng.shuffle(m)
    f.write_text(json.dumps(m), encoding="utf-8")
    print(f"E-b1 practice file p{K}: {len(m)} matchups, {len(seat_m)} among {len(decks)} seat decks, {len(own)} from U1's own pool", flush=True)


def stage_d(K: int, a) -> None:
    st = state()
    judge = st["judges"].get(str(K))
    if judge is None:
        judge = f"runs/Eb1/S/model_p{K}.pt"
        assert (ROOT / judge).exists(), f"{judge} is not on file (the chain copies U1-S's checkpoint before pair {K}'s stage D)"
        st["judges"][str(K)] = judge
        (OUT / "D" / "state.json").write_text(json.dumps(st, indent=1), encoding="utf-8")
    d = d10_for(judge)
    if state()["cycle"] < FIRST_CYCLE + K - 1:
        sys.exit(f"pair {K}'s stage D before pair {K - 1}'s")
    if state()["cycle"] == FIRST_CYCLE + K - 1:
        d.untimed()
        d.cycle(a)                                                       # exit 6 at the stage's end; returns once the cycle is done
        st = state()
        if st["cycle"] == FIRST_CYCLE + K:                               # the cycle ended: roll the ancestors, write the practice file
            if not st.get("rolled", {}).get(str(K)):
                before = [r["base"] for r in sorted(st["cycles"][-1]["recs"], key=lambda r: r["seat"])]   # the decks the cycle began with
                for x, b in zip(st["seats"], before):
                    x["ancestors"] = [b, x["ancestors"][0]]
                st.setdefault("rolled", {})[str(K)] = True
                (OUT / "D" / "state.json").write_text(json.dumps(st, indent=1), encoding="utf-8")
    practice(K, state())


def seat_lines() -> tuple:
    from rl.d10_bench import pte, shape
    card = tools()
    st = state()
    L, dE = [], []
    for i, x in enumerate(st["seats"]):
        a, b = shape(card, x["start"]), shape(card, x["base"])
        dE.append(b["basic"] - a["basic"])
        L.append(f"seat {i} (D10 seat {x['d10_seat']}): start {pte(a)} | now {pte(b)} | change P {b['P'] - a['P']:+d}, T {b['T'] - a['T']:+d}, basic "
                 f"{b['basic'] - a['basic']:+d}")
    up2 = sum(v >= 2 for v in dE)
    cur = st.get("current")                  # a cycle in progress: label it partial (A240 flag), the seats it has done already moved
    when = (f"partial, level-D cycle {cur['cycle']} in progress (pair {cur['cycle'] - FIRST_CYCLE + 1}, {len(cur['recs'])} of {len(st['seats'])} seats done)"
            if cur else f"after level-D cycle {st['cycle'] - 1} (pair {st['cycle'] - FIRST_CYCLE})")
    L.append(f"E-b1 drift check {when}: basic Energy change from the start by seat "
             f"{', '.join(f'{v:+d}' for v in dE)}: {up2} of {len(dE)} up 2 or more (the drift stop: all {len(dE)}, within 2 pairs)"
             + (f"; up {sum(v > 0 for v in dE)}, down {sum(v < 0 for v in dE)}" if dE else ""))
    return L, up2 == len(dE), st["cycle"] - FIRST_CYCLE


def log_rows(arm: str, after: int) -> list:
    f = OUT / arm / "log.jsonl"
    if not f.exists():
        return []
    return [r for r in (json.loads(l) for l in f.read_text(encoding="utf-8").splitlines() if l.strip()) if r.get("iteration", -1) > after and "games" in r]


def health(arm: str, after: int, upto: int = 10 ** 9) -> tuple:
    rs = [r for r in log_rows(arm, after) if r["iteration"] <= upto]
    g = sum(r["games"] for r in rs)
    e = lambda k: sum(r.get("endings", {}).get(k, 0) for r in rs) / max(g, 1)
    cut = sum(r.get("cut", 0) for r in rs) / max(g, 1)
    err = sum(r.get("errors", 0) for r in rs) / max(g, 1)
    ent = float(np.mean([r["entropy"] for r in rs])) if rs else float("nan")
    fail = ""
    for r in rs:
        bad = [k for k, v in r.items() if isinstance(v, float) and not math.isfinite(v)]
        if bad:
            fail = f"non-finite {bad[0]} at iteration {r['iteration']}"
        elif r.get("entropy", 1) < 0.1:
            fail = f"entropy {r['entropy']:.4f} at iteration {r['iteration']}"
        if fail:
            break
    if not fail and err > 0.02:
        fail = f"game errors {err:.4f}"
    if not fail and cut > 0.01:
        fail = f"games cut at the step limit {cut:.4f}"
    line = (f"{'U1-S' if arm == 'S' else 'U1-C'} training, iterations {after + 1}-{rs[-1]['iteration'] if rs else '-'} ({len(rs)}): {g:,} games, deck-out {e('deck-out'):.4f}, "
            f"prizes {e('prizes'):.4f}, no-pokemon {e('no-pokemon'):.4f}, cut {cut:.4f}, errors {err:.4f}, entropy {ent:.3f}"
            + (f" | STOP RULE: training failure ({fail})" if fail else ""))
    return line, fail


def bench_folder(arm: str, K: int) -> Path:
    return OUT / arm / f"p{K}"


def e_pair(K: int):
    from rl import v7_bench as vb
    fs, fc = bench_folder("S", K), bench_folder("C", K)
    if not (fs.exists() and fc.exists()):
        return None
    return vb.paired(vb.cells(vb.rows(fs)), vb.cells(vb.rows(fc)))


def e_lines(K: int) -> tuple:
    from rl import v7_bench as vb
    pv = e_pair(K)
    if pv is None:
        return [f"pair {K} readout: the lists' E not on file (or under 20 shared deals a list)"], None
    es, ec, bs, bc, n, edge = pv
    se = float(np.std(bs - bc, ddof=1))
    lo, hi = np.percentile(bs, 2.5), np.percentile(bs, 97.5)
    L = [f"pair {K} readout: the lists' E on V7's untimed bench ({n} deals, paired): U1-S {vb.fmt(es)} ({vb.ci(bs)}; {edge} of 8 lists at the +8 edge) | "
         f"U1-C {vb.fmt(ec)} ({vb.ci(bc)}) | U1-S minus U1-C {es - ec:+.2f} (SE {se:.2f}, paired by deal)"]
    return L, {"d": es - ec, "se": se, "lo": float(lo), "hi": float(hi), "es": es, "ec": ec}


def h2h(K: int, seed: int, workers: int) -> None:
    from rl import s2_bench as s2
    s2.U1, s2.S2 = f"runs/Eb1/S/model_p{K}e.pt", OUT / f"h2h-p{K}"
    s2.run("lists", seed, workers, False)


def h2h_line(K: int) -> str:
    from rl import s2_bench as s2
    out = []
    for seed in (9201, 9202):
        f = OUT / f"h2h-p{K}" / f"lists-s{seed}.json"
        if f.exists():
            h, se, n = s2.share([x for x in json.loads(f.read_text(encoding="utf-8"))["results"] if not x["error"]])
            out.append(f"{1 - h:.4f} (SE {se:.4f}; {n} decisive) at {seed}")
    return (f"pair {K} readout: U1-S against V-re on the lists' mirrors, untimed, both greedy: U1-S's share " + ", ".join(out)
            + " | beside, S2's U1: 0.2500 and 0.2143") if out else f"pair {K} readout: head to head not on file"


def matrix_endings(c: int) -> str:
    f = OUT / "D" / f"matrix-c{c}.json"
    if not f.exists():
        return ""
    res = [x for x in json.loads(f.read_text(encoding="utf-8"))["results"] if not x["error"] and x["winner"] in (1, 2)]
    by = {e: sum(x["ending"] == e for x in res) for e in ("prizes", "deck-out", "no-pokemon")}
    return f"matrix c{c} endings of decisive games ({len(res)}): " + ", ".join(f"{e} {v}" for e, v in by.items())


def read() -> list:
    L = ["E-b1: U1-S (practice on the co-evolving seats, 0.75, and U1's own pool, 0.25) against U1-C (U1's own pool), both from U1 at iteration 345, "
         "48 iterations a pair, the same per-iteration seeds; level D on D10's seats 0, 2, 5, 7 under U1-S frozen at each pair's start; untimed"]
    if not (OUT / "D" / "state.json").exists():
        return L + ["not built"]
    sl, drift, done = seat_lines()
    L += sl
    from rl import d10_bench as d
    d10_for("")
    for c in range(FIRST_CYCLE, FIRST_CYCLE + done):
        L += [x for x in d.matrix_lines(f"c{c}") if x.startswith(f"matrix c{c}: seats") or x.startswith(f"matrix c{c} (")]
        me = matrix_endings(c)
        if me:
            L.append(me)
    for K in range(1, PAIRS + 1):
        for arm in ("S", "C"):
            if log_rows(arm, START_IT + ITERS * (K - 1)):
                L.append(f"pair {K} " + health(arm, START_IT + ITERS * (K - 1), START_IT + ITERS * K)[0])
    last = None
    for K in (2, 4):
        el, r = e_lines(K)
        if r is not None or (OUT / "S" / f"p{K}").exists():
            L += el
            L.append(h2h_line(K))
            last = (K, r) if r is not None else last
    st = state()
    if st.get("eb1_stop"):
        L.append(f"stopped: {st['eb1_stop']}")
    if last and last[0] == 4 and last[1]:
        r = last[1]
        fam = r["es"] < r["ec"] and (r["ec"] - r["es"]) > 2 * r["se"] + MARGIN and r["lo"] <= CEILING
        band = "R-seats-familiar: practising on level D's proposed decks buys familiarity's share without human decks" if fam else "between, no claim"
        L.append(f"E-b1 band (pair 4; one seed: a lead): {band} | U1-S minus U1-C {r['d']:+.2f} (2 SE plus {MARGIN} = {2 * r['se'] + MARGIN:.2f}) | U1-S's 95% "
                 f"interval {r['lo']:+.2f} to {r['hi']:+.2f} (the ceiling +{CEILING})")
    elif st.get("eb1_stop", "").startswith("drift"):
        r = last[1] if last else None
        L.append("E-b1 band: R-seats-stall: the drift stop fired" + (f" and U1-S's E is not below U1-C's ({r['d']:+.2f})" if r and r["d"] >= 0 else
                 " (U1-S's E against U1-C's not read at the stop: the band's second half is unread)" if not r else f"; but U1-S's E is below U1-C's ({r['d']:+.2f}): between"))
    elif st.get("eb1_stop", "").startswith("futility"):
        L.append("E-b1 band: between, no claim (the auditor's futility stop at pair 2)")
    return L


def set_stop(why: str) -> None:
    st = state()
    st["eb1_stop"] = why
    (OUT / "D" / "state.json").write_text(json.dumps(st, indent=1), encoding="utf-8")


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--build", action="store_true")
    ap.add_argument("--stage-d", type=int)
    ap.add_argument("--drift", type=int)
    ap.add_argument("--health", type=int)
    ap.add_argument("--h2h", type=int)
    ap.add_argument("--seed", type=int, default=9201)
    ap.add_argument("--futile", action="store_true")
    ap.add_argument("--read", action="store_true")
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--matrix-workers", type=int, default=4)
    ap.add_argument("--deadline", type=float, default=0)
    a = ap.parse_args(sys.argv[1:] if argv is None else argv)
    if a.build:
        build()
    elif a.stage_d:
        stage_d(a.stage_d, a)
    elif a.drift:
        L, fired, done = seat_lines()
        print("\n".join(L), flush=True)
        if fired and a.drift <= 2:
            set_stop(f"drift stop after pair {a.drift}: all 4 seats up 2 or more basic Energy from their start")
            sys.exit(1)
    elif a.health:
        bad = False
        for arm in ("S", "C"):
            line, fail = health(arm, START_IT + ITERS * (a.health - 1), START_IT + ITERS * a.health)
            print(f"pair {a.health} " + line, flush=True)
            bad = bad or bool(fail)
        if bad:
            set_stop(f"training failure in pair {a.health}")
            sys.exit(1)
    elif a.h2h:
        h2h(a.h2h, a.seed, 2)                       # 2 workers: P29's trace rides along in s2_bench (about 1.25 GB a worker at 64 games)
    elif a.futile:
        _, r = e_lines(2)
        if r is not None and r["d"] >= 0:
            set_stop(f"futility stop at pair 2: U1-S's E minus U1-C's {r['d']:+.2f}, at or above 0 (the auditor)")
            sys.exit(1)
    elif a.read:
        emit(read(), OUT / "result.txt")
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()

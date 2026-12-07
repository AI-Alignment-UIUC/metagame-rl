"""Plan row P30 (research after P29, #1524): does the spec's deck-out payoff make U1's value pass up knockouts? P21's two arms from one
checkpoint, seed and budget differ only in it: U0 (a deck-out win paid 0) and U1 (paid 1). S-U0, U0 searched (D8o's search) at level 0,
deal seed 9701, played live with P29's koTrace, read against P29's S-U1 (runs/P29/S). Beside, no band: G-U0 (U0 greedy, D8o's level-0
games) against P29's G-U1, and V-re searched (the diagnostic pilot whose games end by Prizes). P29's bench, trace, labels and per-game
arithmetic exactly (rl/p29_bench.py's summary). Evaluation only.

  arms, as P29's (rl/p29_bench.py docstring), into runs/P30/<arm>/s21.json:
    GU0      energy_bench --run --seed 21 --bodies 0,1,2,4 --fields lists --deals 8 --levels=0 --clock 0 --pilot runs/P21/U0/model_st3.pt --ko
    GU0plain the same without --ko (the pipeline check's untraced replay)
    SU0      d8o_bench --run <GU0's arguments> --search full
    SVre     d8o_bench --run <the same with --pilot runs/P17/Vre/checkpoint.pt> --search full
  .venv/Scripts/python -m rl.p30_bench --check     GU0 traced against GU0plain, game by game (exit 1 over 0.5% differ, or a fault)
  .venv/Scripts/python -m rl.p30_bench --read
"""
import json
import math
import sys
from pathlib import Path

from rl.outcome_head import emit
from rl.p29_bench import cells, faults, fmt, summary, usable

ROOT = Path(__file__).resolve().parent.parent
P30, P29 = ROOT / "runs/P30", ROOT / "runs/P29"
ARMS = (("S-U0", P30, "SU0"), ("S-U1 (P29)", P29, "S"), ("G-U0", P30, "GU0"), ("G-U1 (P29)", P29, "G"), ("S-V-re", P30, "SVre"))


def check() -> int:
    a = {(x["b"], x["o"], x["d"]): (x["w"], x["ending"]) for x in cells(P30, "GU0", 21) if x["k"] == 0}
    b = {(x["b"], x["o"], x["d"]): (x["w"], x["ending"]) for x in cells(P30, "GU0plain", 21) if x["k"] == 0}
    both = [k for k in a if k in b]
    bad = [k for k in both if a[k] != b[k]]
    ok = len(both) > 0 and len(bad) <= 0.005 * len(both)
    print(f"P30 pipeline check: G-U0 traced against untraced, {len(both)} games, {len(bad)} differ in winner or ending ({'passed' if ok else 'FAILED'})", flush=True)
    for s in faults(cells(P30, "GU0", 21)):
        print(s, flush=True)
        ok = False
    return 0 if ok else 1


def diff(a: tuple, b: tuple) -> tuple:
    return a[0] - b[0], math.sqrt(a[1] ** 2 + b[1] ** 2)


def read() -> list:
    L = ["P30: U0 (deck-out wins paid 0) searched against U1 (paid 1) searched, P21's stage-3 checkpoints, on D8o's untimed level-0 bench (D8d's 4 lists "
         "in their field, 8 deals a field deck, deal seed 9701) with P29's koTrace; the lists' side; SEs bootstrap over games; S arms played live "
         "(not paired by deal), so their differences take independent SEs"]
    M = {}
    for name, d, arm in ARMS:
        rs = cells(d, arm, 21)
        if not rs:
            L.append(f"{name}: not run")
            continue
        u = usable(rs)
        m = M[name] = summary(u, True)
        do_share = sum(x["ending"] == "deck-out" for x in u) / max(len(u), 1)
        L.append(f"{name}: {len(rs)} games, {len(u)} read | known availability {fmt(m['avail_known'])}, known conversion {fmt(m['conv'])} | first known "
                 f"knockout taken, turn {m['first_taken'][0]:.1f} (SE {m['first_taken'][1]:.1f}) | ending by Prizes {fmt(m['by_prizes'])}, by deck-out "
                 f"{do_share:.3f} | {m['do']} deck-out games: declined known knockouts per game {m['do_declined'][0]:.3f} (SE {m['do_declined'][1]:.3f}), "
                 f"Prizes still needed {m['do_left'][0]:.3f} (SE {m['do_left'][1]:.3f})")
        for s in faults(rs):
            L.append(f"{name}: {s}")
    if "S-U0" in M and "S-U1 (P29)" in M:
        a, b = M["S-U0"], M["S-U1 (P29)"]
        dc, dcs = diff(a["conv"], b["conv"])
        dt, dts = diff(a["first_taken"][:2], b["first_taken"][:2])
        dd, dds = diff(a["do_declined"][:2], b["do_declined"][:2])
        L.append(f"S-U0 minus S-U1: known conversion {dc:+.3f} (SE {dcs:.3f}) | first knockout taken {dt:+.1f} turns (SE {dts:.1f}) | declined per deck-out "
                 f"game {dd:+.3f} (SE {dds:.3f})")
        stalls = dc > 0.10 and dc > 2 * dcs and dt < 0
        anyway = abs(dc) <= 0.05
        band = ("no claim: both bands hold" if stalls and anyway else
                "R-payoff-stalls: paying a deck-out win as a win is what makes the searched value pass up Prizes" if stalls else
                "R-stall-anyway: the value passes up Prizes whatever the deck-out payoff; the lever is the practice distribution" if anyway else
                "between, no claim")
        L.append(f"P30 band (one seed, one checkpoint each: a lead): {band} | S-U0 conversion {a['conv'][0]:.3f} against S-U1 {b['conv'][0]:.3f} "
                 f"(R-payoff-stalls above +0.10 and 2 SE with an earlier first knockout; R-stall-anyway within 0.05)")
    else:
        L.append("P30 band: not read (S-U0 or S-U1 missing)")
    if "G-U0" in M and "G-U1 (P29)" in M:
        dc, dcs = diff(M["G-U0"]["conv"], M["G-U1 (P29)"]["conv"])
        L.append(f"beside, no band: G-U0 minus G-U1 known conversion {dc:+.3f} (SE {dcs:.3f})")
    return L


def main(argv=None) -> None:
    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] == ["--check"]:
        sys.exit(check())
    elif argv[:1] == ["--read"]:
        emit(read(), P30 / "result.txt")
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()

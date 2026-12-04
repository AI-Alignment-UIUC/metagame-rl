"""Plan row P16 (research 14:07 CT 12-01; approved A222 note 14:14 CT; the null path's row 2): C49-sd's recipe from iteration 199 with
pilot-v2's league (rl/p16_train.py: half the games against the current pilot, half against up to 8 frozen snapshots of the run, one every
25 iterations from C49-sd at 199), arm Lg, 150,000 games, read against P12's arm A at equal games, with P13's reader (rl/p13_bench.py
arm_read: P12's code and bootstrap draws), on the row's bands. Human-free and adoptable.

  .venv/Scripts/python -m rl.p16_bench --read
"""
import sys
from pathlib import Path

import numpy as np

from rl.outcome_head import emit

ROOT = Path(__file__).resolve().parent.parent
P12, P16 = ROOT / "runs/P12", ROOT / "runs/P16"
AA, SPREAD = 0.56, 0.0848


def read() -> list:
    from rl.energy_bench import OUT as D8, cells_of
    from rl.p13_bench import arm_read
    c49 = cells_of([(s, D8 / f"s{s}.json") for s in (1, 2)] + [(s, ROOT / "runs" / "D8b" / f"s{s}.json") for s in (1, 2)], [1, 2])
    snaps = sorted(int(p.stem.split("-")[1]) for p in (P16 / "Lg" / "snapshots").glob("snap-*.pt")) if (P16 / "Lg" / "snapshots").exists() else []
    out = ["P16: C49-sd's recipe from iteration 199 with pilot-v2's league (half the games against the current pilot, half against up to 8 "
           "frozen snapshots, one every 25 iterations from C49-sd at 199), arm Lg, against P12's arm A at equal games, on D8c's exact bench "
           "every about 40,000 games and head to head against C49-sd at 199; one seed (a lead). At C49-sd's about 590 games an iteration a "
           "snapshot every 25 iterations is about 14,750 games, against about 35,000 in pilot-v2's run (14 workers)",
           f"P16 snapshots taken so far: after iterations {snaps}"]
    la, ra, ba = arm_read("A", P12, c49)
    ll, rl_, bl = arm_read("Lg", P16, c49)
    out += la + ll
    LA = {}
    for g in sorted(set(ra) & set(rl_)):
        d, se = rl_[g]["E"] - ra[g]["E"], float(np.std(bl[g] - ba[g], ddof=1))
        hd = (rl_[g]["h2h"][0] - ra[g]["h2h"][0]) if rl_[g]["h2h"] and ra[g]["h2h"] else None
        LA[g] = (d, se, hd)
        out.append(f"Lg minus A at {g:,} games, paired by deal: {d:+.2f} cards (SE {se:.2f}; the A/A allowance {AA}) | head to head Lg minus A "
                   + (f"{hd:+.4f} (the A/A spread {SPREAD})" if hd is not None else "not read"))
    gs = sorted(LA)
    for i, g in enumerate(gs):                                # the stop rules, on Lg (P13's)
        if rl_[g]["h2h"] and rl_[g]["h2h"][0] < 0.45:
            out.append(f"arm Lg at {g:,} games: STOP RULE: head to head against C49-sd at 199 under 0.45")
        if i >= 1 and gs[i - 1] >= 80000:
            pair = [gs[i - 1], g]
            if all(LA[x][0] > -2 * LA[x][1] for x in pair) and all(rl_[x]["h2h"] and rl_[x]["h2h"][0] < 0.5 for x in pair):
                out.append(f"arm Lg at {g:,} games: STOP RULE: two consecutive readouts from 80,000 games with E not below A's by 2 SE and "
                           f"head to head under 0.5")
    league = any(i >= 1 and gs[i - 1] >= 80000 and all(LA[x][0] < -(2 * LA[x][1] + AA) and LA[x][2] is not None and LA[x][2] >= -SPREAD
                                                       for x in (gs[i - 1], g)) for i, g in enumerate(gs))
    end = [g for g in gs if g >= 150000 - 1]
    if rl_:
        band = ("R-league: training against a population of its past selves carries part of pilot-v2's smaller bias (a second seed is called "
                "for)" if league else
                "R-not-league: the league is closed, and the null path's next row follows (untimed training U, then its deck-out payoff U0)"
                if end and abs(LA[end[-1]][0]) <= 1 else "between, no claim (so far)")
        out.append(f"P16 band (one seed: a lead): {band} | Lg's training deck-out share beside (A's: "
                   + ", ".join(f"{g:,} {ra[g]['dout_train']:.4f}" for g in sorted(ra)) + "): "
                   + ", ".join(f"{g:,} {rl_[g]['dout_train']:.4f}" for g in sorted(rl_)))
    return out


def main(argv=None) -> None:
    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] == ["--read"]:
        emit(read())
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()

"""Plan row P12's arm D (the auditor's ruling in P12's audit cell, A222 note 14:06 CT; the null path's row 1, design section P):
C49-sd's recipe from iteration 199 with only its practice matchups changed to pilot-v2's own (runs/archive-2026-11/pilot-v2/matchups.json:
2,048 pairs, 512 distinct decks of the lists' 52 card names, a draw engine in 0.273 of them), 150,000 games, read against P12's arm A at
equal games on P13's bands (R-practice, R-not-practice), with P13's reader (rl/p13_bench.py arm_read: P12's code and bootstrap draws).
Bench only: the lists' card names, so it seeds nothing.

  .venv/Scripts/python -m rl.p12d_bench --check     (the matchups' exposure and sha256)
  .venv/Scripts/python -m rl.p12d_bench --read
"""
import hashlib
import json
import sys
from pathlib import Path

import numpy as np

from rl.outcome_head import emit

ROOT = Path(__file__).resolve().parent.parent
P12 = ROOT / "runs/P12"
MATCH = ROOT / "runs/archive-2026-11/pilot-v2/matchups.json"
AA, SPREAD = 0.56, 0.0848
engine = lambda d: list(d).count("Professor Oak BS") + list(d).count("Bill BS") >= 4


def exposure() -> str:
    M = json.loads(MATCH.read_text(encoding="utf-8"))
    flat = [x["cards"] for m in M for x in m]
    return (f"P12 arm D's matchups ({MATCH.relative_to(ROOT).as_posix()}, pilot-v2's own): {len(M)} pairs, {len(flat)} deck slots, "
            f"{len({tuple(sorted(c)) for c in flat})} distinct decks, {len({n for c in flat for n in c})} card names | draw engine (Oak+Bill >= 4) "
            f"in {sum(map(engine, flat)) / len(flat):.3f} of the slots | sha256 {hashlib.sha256(MATCH.read_bytes()).hexdigest()[:16]}")


def read() -> list:
    from rl.energy_bench import OUT as D8, cells_of
    from rl.p13_bench import arm_read
    c49 = cells_of([(s, D8 / f"s{s}.json") for s in (1, 2)] + [(s, ROOT / "runs" / "D8b" / f"s{s}.json") for s in (1, 2)], [1, 2])
    out = ["P12 arm D: C49-sd's recipe from iteration 199 with only its practice matchups changed to pilot-v2's own (bench only: the lists' 52 "
           "card names), against P12's arm A at equal games, on D8c's exact bench every about 40,000 games and head to head against C49-sd at "
           "199; one seed (a lead); read on P13's bands", exposure()]
    la, ra, ba = arm_read("A", P12, c49)
    ld, rd, bd = arm_read("D", P12, c49)
    out += la + ld
    DA = {}
    for g in sorted(set(ra) & set(rd)):
        d, se = rd[g]["E"] - ra[g]["E"], float(np.std(bd[g] - ba[g], ddof=1))
        hd = (rd[g]["h2h"][0] - ra[g]["h2h"][0]) if rd[g]["h2h"] and ra[g]["h2h"] else None
        DA[g] = (d, se, hd)
        out.append(f"D minus A at {g:,} games, paired by deal: {d:+.2f} cards (SE {se:.2f}; the A/A allowance {AA}) | head to head D minus A "
                   + (f"{hd:+.4f} (the A/A spread {SPREAD})" if hd is not None else "not read"))
    gs = sorted(DA)
    for i, g in enumerate(gs):                                # the stop rules, on D (P13's)
        if rd[g]["h2h"] and rd[g]["h2h"][0] < 0.45:
            out.append(f"arm D at {g:,} games: STOP RULE: head to head against C49-sd at 199 under 0.45")
        if i >= 1 and gs[i - 1] >= 80000:
            pair = [gs[i - 1], g]
            if all(DA[x][0] > -2 * DA[x][1] for x in pair) and all(rd[x]["h2h"] and rd[x]["h2h"][0] < 0.5 for x in pair):
                out.append(f"arm D at {g:,} games: STOP RULE: two consecutive readouts from 80,000 games with E not below A's by 2 SE and "
                           f"head to head under 0.5")
    practice = any(i >= 1 and gs[i - 1] >= 80000 and all(DA[x][0] < -(2 * DA[x][1] + AA) and DA[x][2] is not None and DA[x][2] >= -SPREAD
                                                         for x in (gs[i - 1], g)) for i, g in enumerate(gs))
    end = [g for g in gs if g >= 150000 - 1]
    if rd:
        band = ("R-practice: what the player practises moves the judge's bias at equal games (a second seed is called for)" if practice else
                "R-not-practice: at this exposure and budget what the player practises does not move the bias" if end and abs(DA[end[-1]][0]) <= 1
                else "between, no claim (so far)")
        out.append(f"P12 arm D band (one seed: a lead; P13's bands): {band} | D's training deck-out share beside (A's: "
                   + ", ".join(f"{g:,} {ra[g]['dout_train']:.4f}" for g in sorted(ra)) + "): "
                   + ", ".join(f"{g:,} {rd[g]['dout_train']:.4f}" for g in sorted(rd)))
        out.append("P12 arm D caveat (the auditor, A222 note 14:12 CT): its 512 distinct decks against A's 4,096 are a diversity confound, "
                   "accepted because the null path's row 1 asks about pilot-v2's practice world as a whole; a positive read means that world, "
                   "diversity included, carries the effect, and needs a diversity-matched split before it is read as the draw engines or "
                   "the card pool")
    return out


def main(argv=None) -> None:
    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] == ["--check"]:
        print(exposure())
    elif argv[:1] == ["--read"]:
        emit(read())
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()

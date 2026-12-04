"""Plan row P19 (research 16:44 CT 12-02, A229's RESEARCH CALL; approved A230 20:43 CT): V-loop, pilot-v2's recipe from scratch on P13's
arm L matchups (the 3,905 distinct decks the archived human-free loop drafted; a draw engine in 0.150 of the slots, #1324), P17's V-free
command exactly but for the matchups path, seed 2, to 474,000 games. Read on D8c's exact bench every about 40,000 games with the head to
head against C49-sd at 199, as V-re and V-free were, beside both at equal games (P17's readouts reused, P13's reader: the same deals and
bootstrap draws, so the arms pair deal by deal). One seed: a lead. The lists judge, never train.

  .venv/Scripts/python -m rl.p19_bench --gate        (exit 0 if V-free's band reads R-pool, or between with runs/P19/RESEARCH-GO, A230)
  .venv/Scripts/python -m rl.p19_bench --read
  .venv/Scripts/python -m rl.p19_bench --failed Vloop  (exit 1 on a training failure in the arm's log, P17's rule)
"""
import json
import math
import sys
from pathlib import Path

import numpy as np

from rl.outcome_head import emit

ROOT = Path(__file__).resolve().parent.parent
P17, P19 = ROOT / "runs/P17", ROOT / "runs/P19"
MATCH = ROOT / "runs/P13/L/matchups.json"
GO = P19 / "RESEARCH-GO"            # research's word on V-free's between verdict (A230 note 2); never written by default
AA, AAH = 0.56, 0.0848              # P17's A/A allowance in E and its head-to-head A/A spread
LAST = [393000, 433000, 474000]     # the window both earlier arms are read on
BAND = "P17 band (V-free against V-re; one seed, a lead): "


def gate() -> tuple:
    """(passes, why): V-free's band as P17's chain printed it to runs/P17/result.txt."""
    f = P17 / "result.txt"
    line = next((l for l in f.read_text(encoding="utf-8").splitlines() if l.startswith(BAND)), "") if f.exists() else ""
    v = line[len(BAND):]
    if v.startswith("R-pool"):
        return True, "V-free reads R-pool: P19 runs (its row)"
    if v.startswith("between") and GO.exists():
        return True, f"V-free reads between and research's word is on file ({GO.relative_to(ROOT).as_posix()}): P19 runs (A230)"
    why = ("V-free's band not found in runs/P17/result.txt" if not line else
           f"V-free reads {v.split(':')[0]}" + ("; on between P19 waits for research's word (A230)" if v.startswith("between") else ""))
    return False, why + ": P19 does not run"


def failure(arm: str) -> str:
    """P17's training-failure rule on P19's arm: a non-finite logged value, entropy under 0.1, or game errors over 2%; '' if none."""
    from rl import p17_bench
    keep, p17_bench.P17 = p17_bench.P17, P19
    try:
        return p17_bench.failure(arm)
    finally:
        p17_bench.P17 = keep


def read() -> list:
    import rl.p13_bench as p13
    from rl.energy_bench import OUT as D8, cells_of
    c49 = cells_of([(s, D8 / f"s{s}.json") for s in (1, 2)] + [(s, ROOT / "runs" / "D8b" / f"s{s}.json") for s in (1, 2)], [1, 2])
    out = ["P19: pilot-v2's recipe from scratch (P17's V-free command but for the matchups path), seed 2, V-loop on P13's arm L matchups "
           "(3,905 human-free loop decks), read on D8c's exact bench every about 40,000 games beside P17's V-re (the lists' 52 names) and "
           "V-free (C30's random decks) at equal games, paired by deal",
           p13.exposure(MATCH)[0][0].replace("P13 arm L's", "V-loop's")]
    keep, p13.START_IT = p13.START_IT, -1             # from scratch: every logged iteration counts
    try:
        _, rr, br = p13.arm_read("Vre", P17, c49)
        _, rf, bf = p13.arm_read("Vfree", P17, c49)
        ll, rl_, bl = p13.arm_read("Vloop", P19, c49)
    finally:
        p13.START_IT = keep
    out += [l.replace("iterations after 199", "iterations from scratch") for l in ll]
    fl = failure("Vloop")
    if fl:
        out.append(f"arm Vloop: STOP RULE: training failure ({fl})")
    for g in sorted(rl_):
        side = []
        for name, r, b in (("Vre", rr, br), ("Vfree", rf, bf)):
            if g in r:
                side.append(f"minus {name} ({r[g]['E']:+.2f}) {rl_[g]['E'] - r[g]['E']:+.2f} (SE {float(np.std(bl[g] - b[g], ddof=1)):.2f})")
        out.append(f"Vloop at {g:,} games, paired by deal: " + ("; ".join(side) or "no V-re or V-free readout at these games")
                   + f" (the A/A allowance {AA})")
    if any(g not in rl_ for g in LAST):
        band = f"not read yet (V-loop's readouts at 393,000, 433,000 and 474,000 games; so far they end at {max(rl_) if rl_ else 0:,})"
    elif any(g not in rr or g not in rf for g in LAST):
        band = "not read: V-re's or V-free's window readouts are missing"
    else:
        mr, mf, ml = (float(np.mean([x[g]["E"] for g in LAST])) for x in (rr, rf, rl_))
        se = float(np.std(np.mean([bf[g] - bl[g] for g in LAST], axis=0), ddof=1))     # V-free minus V-loop, window means, paired draws
        eff = ml <= mr + 1 and mf - ml > 2 * se + AA
        null = ml >= mf - 1
        v = "no claim" if eff and null else "R-loop-decks" if eff else "R-not-loop-decks" if null else "between"
        s3 = lambda x: ", ".join(f"{x[g]['E']:+.2f}" for g in LAST)
        band = (f"{v}: the mean of V-loop's readouts at 393,000, 433,000 and 474,000 games {ml:+.2f} ({s3(rl_)}) against V-re's {mr:+.2f} "
                f"({s3(rr)}) and V-free's {mf:+.2f} ({s3(rf)}); R-loop-decks needs {mr + 1:+.2f} or below and V-free minus V-loop "
                f"{mf - ml:+.2f} over {2 * se + AA:.2f} (2 SE {se:.2f} plus {AA}); R-not-loop-decks at {mf - 1:+.2f} or above"
                + {"R-loop-decks": ": practice on decks a human-free level D drafted gives pilot-v2's recipe the low count without human cards",
                   "R-not-loop-decks": ": these decks, a static proxy for the seats, do not carry what the lists' pool carries (A230 note 1)"}.get(v, "")
                + f"; beside, the single 474,000 readings: V-loop {rl_[474000]['E']:+.2f}, V-free {rf[474000]['E']:+.2f}, V-re {rr[474000]['E']:+.2f}")
        hh = {n: [x[g].get("h2h") for g in LAST] for n, x in (("V-loop", rl_), ("V-free", rf), ("V-re", rr))}
        if all(all(v_) for v_ in hh.values()):
            m = {n: float(np.mean([h[0] for h in v_])) for n, v_ in hh.items()}
            band += ("; beside, the head to head against C49-sd at the window's readouts (means): "
                     + ", ".join(f"{n} {m[n]:.4f}" for n in m) + f" (the head-to-head A/A spread {AAH})")
    out.append(f"P19 band (V-loop against V-re and V-free; one seed, a lead): {band}")
    return out


def main(argv=None) -> None:
    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] == ["--gate"]:
        ok, why = gate()
        print(f"P19 gate: {why}")
        sys.exit(0 if ok else 1)
    elif argv[:1] == ["--read"]:
        emit(read())
    elif argv[:1] == ["--failed"]:
        fl = failure(argv[1])
        print(f"P19 arm {argv[1]}: " + (f"training failure ({fl})" if fl else "no training failure"))
        sys.exit(1 if fl else 0)
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()

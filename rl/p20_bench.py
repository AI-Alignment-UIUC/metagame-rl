"""Plan row P20 (research 12:33 CT 12-03, A233's RESEARCH CALL; approved with two changes, the auditor's A233 note 12:35 CT): A+, P12's
arm A resumed from A150 (iteration 465, with its optimizer state) to 474,000 lineage games under C49-sd's recipe and A's exact command.
It trains in its own folder, runs/P20/Aplus, seeded with copies of A's checkpoint and log: runs/P12/A stays A150 for P7b and D8n.

Lineage games are W2's 117,471 and C49-sd's 46,979 (the 164,450 games played before the 10-24 and 10-29 rule fixes) plus arm A's games
from iteration 200, so post-fix games are arm A's own. Readout folders are named by post-fix games: 188,550, 228,550, 268,550 and
309,550 are lineage 353,000, 393,000, 433,000 and 474,000. Read with P13's reader (the same deals and bootstrap draws), paired by deal
with P17's V-re at equal lineage games. One seed, and V-re is a non-concurrent one-seed reference, so any band met is a lead (A233 note).

  .venv/Scripts/python -m rl.p20_bench --read
  .venv/Scripts/python -m rl.p20_bench --failed Aplus     (P17's training-failure rule on P20's folder; exit 1 on a failure)
"""
import json
import sys
from pathlib import Path

import numpy as np

from rl.outcome_head import emit

ROOT = Path(__file__).resolve().parent.parent
P12, P17, P20 = ROOT / "runs/P12", ROOT / "runs/P17", ROOT / "runs/P20"
PRE = 117471 + 46979                 # W2 (iterations 0-119) and C49-sd (120-199): the games before the rule fixes (research, #1453)
LAST = [393000, 433000, 474000]      # V-re's window, in lineage games
AA, K = 0.56, 5.0                    # the A/A allowance; P17's strength adjustment, cards per 1.0 of head to head (#1453)


def failure(arm: str) -> str:
    from rl import p17_bench
    keep, p17_bench.P17 = p17_bench.P17, P20
    try:
        return p17_bench.failure(arm)
    finally:
        p17_bench.P17 = keep


def read() -> list:
    import rl.p13_bench as p13
    from rl.energy_bench import OUT as D8, cells_of
    c49 = cells_of([(s, D8 / f"s{s}.json") for s in (1, 2)] + [(s, ROOT / "runs" / "D8b" / f"s{s}.json") for s in (1, 2)], [1, 2])
    a_games = sum(r["games"] for r in (json.loads(l) for l in (P12 / "A" / "log.jsonl").read_text(encoding="utf-8").splitlines() if l.strip())
                  if r.get("iteration", 0) > 199 and "games" in r)
    out = [f"P20: A+, P12's arm A resumed from A150 under C49-sd's recipe (A's exact command), seed 81, to 474,000 lineage games; lineage "
           f"at A150 {PRE:,} pre-fix (W2 and C49-sd) + arm A's {a_games:,} = {PRE + a_games:,}; read on D8c's exact bench beside P17's "
           f"V-re at equal lineage games, paired by deal; one seed, V-re a non-concurrent one-seed reference (A233 note)"]
    _, r12, _ = p13.arm_read("A", P12, c49)                                   # A150's own readout, its start (P12, iterations after 199)
    la, ra, ba = p13.arm_read("Aplus", P20, c49)
    keep, p13.START_IT = p13.START_IT, -1                                     # V-re from scratch: every logged iteration counts
    try:
        _, rr, br = p13.arm_read("Vre", P17, c49)
    finally:
        p13.START_IT = keep
    if 150000 in r12:
        x = r12[150000]
        out.append(f"A150 (P12's arm A, its 150,000-game readout; {a_games:,} post-fix games, lineage {PRE + a_games:,}): E {x['E']:+.2f} (95% {x['lo']:+.2f} to {x['hi']:+.2f}), "
                   f"head to head against C49-sd at 199 " + (f"{x['h2h'][0]:.4f}" if x.get("h2h") else "not played"))
    for l in la:
        if l.startswith("arm Aplus at ") and " games: " in l:
            g = int(l[len("arm Aplus at "):].split(" games")[0].replace(",", ""))
            l = f"A+ at {PRE + g:,} lineage games ({g:,} post-fix): " + l.split(" games: ", 1)[1]
        out.append(l.replace("iterations after 199", "iterations after C49-sd's 199 (arm A's and A+'s), post-fix games"))
    fl = failure("Aplus")
    if fl:
        out.append(f"arm Aplus: STOP RULE: training failure ({fl})")
    for g in sorted(ra):
        L = PRE + g
        if L in rr:
            out.append(f"A+ minus V-re at {L:,} lineage games ({g:,} post-fix), paired by deal: {ra[g]['E'] - rr[L]['E']:+.2f} cards "
                       f"(SE {float(np.std(ba[g] - br[L], ddof=1)):.2f}; the A/A allowance {AA})")
    if any(L - PRE not in ra for L in LAST):
        band = f"not read yet (A+'s readouts at 393,000, 433,000 and 474,000 lineage games; so far they end at {PRE + max(ra) if ra else PRE + a_games:,})"
    elif any(L not in rr for L in LAST):
        band = "not read: V-re's window readouts are missing"
    else:
        ma, mr = float(np.mean([ra[L - PRE]["E"] for L in LAST])), float(np.mean([rr[L]["E"] for L in LAST]))
        se = float(np.std(np.mean([ba[L - PRE] - br[L] for L in LAST], axis=0), ddof=1))
        d = ma - mr
        ha, hr = [ra[L - PRE].get("h2h") for L in LAST], [rr[L].get("h2h") for L in LAST]
        games = d <= 1
        if all(ha) and all(hr):
            gap = float(np.mean([x[0] for x in hr])) - float(np.mean([x[0] for x in ha]))
            adj = d - K * gap
            gap_t = f"; strength-adjusted lead {d:+.2f} - {K:.0f} x {gap:+.4f} (V-re's window head to head minus A+'s) = {adj:+.2f}"
            recipe_gap = adj > 2 * se + AA
        else:
            gap_t, recipe_gap = "; no strength adjustment: a window readout has no head to head, so R-recipe-gap cannot be read", False
        v = "no claim" if games and recipe_gap else "R-games" if games else "R-recipe-gap" if recipe_gap else "between, no claim"
        s3 = lambda vals: ", ".join(f"{x:+.2f}" for x in vals)
        band = (f"{v}: the mean of A+'s readouts at 393,000, 433,000 and 474,000 lineage games {ma:+.2f} ({s3(ra[L - PRE]['E'] for L in LAST)}) "
                f"against V-re's {mr:+.2f} ({s3(rr[L]['E'] for L in LAST)}), A+ minus V-re {d:+.2f} (SE {se:.2f}; R-games at a lead of "
                f"+1.00 or below, R-recipe-gap at an adjusted lead above {2 * se + AA:+.2f})" + gap_t
                + {"R-games": ": C49-sd's recipe reaches pilot-v2's count at equal games, so the smaller bias falls with games (A1)",
                   "R-recipe-gap": f": recipe or too few post-fix games (A233 note: A+ has {LAST[-1] - PRE:,} post-fix games against V-re's "
                                   f"fall at about 393,000)"}.get(v, "")
                + f"; a lead only (V-re non-concurrent, one seed); beside, the single 474,000 readings: A+ {ra[LAST[-1] - PRE]['E']:+.2f}, "
                  f"V-re {rr[LAST[-1]]['E']:+.2f}")
    out.append(f"P20 band (A+ against V-re; one seed, a lead): {band}")
    return out


def main(argv=None) -> None:
    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] == ["--read"]:
        emit(read())
    elif argv[:1] == ["--failed"]:
        fl = failure(argv[1])
        print(f"P20 arm {argv[1]}: " + (f"training failure ({fl})" if fl else "no training failure"))
        sys.exit(1 if fl else 0)
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()

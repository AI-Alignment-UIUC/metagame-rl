"""Plan row P7c's readout (runs/P7c/record.md; research's row 15:36 CT 12-02, approved by the auditor 15:37; the row's bands): the
leaf the control's probes search with, varied alone. Per arm, from A150 at seed 71 over iterations 466-473:

  L-refit   P7b's stage 1, arm 0' at seed 1, as run (the seat leaf, the 5-class head refit every iteration), reused
  L-frozen  the same with A150's D8m head held fixed, no refit (rl.p7b_train --frozen)
  L-probe   the recipe's own default probe leaf (rl.train on runs/K1/recipe.sh, as P12 trained A150)

the head to head against A150 on the lists' mirrors (rl.practice_bench, seeds 9201 and 9202), mass on the searched-best move and
entropy on A150's held-out buffer (631 decisions), PPO's KL and entropy by iteration, the training games' error share, and for
L-frozen its head's calibration on fresh games at the stage's end; beside, P12's arm A's own first iterations (200-207).

  .venv/Scripts/python -m rl.p7c_read
"""
import json
import math
import re
from pathlib import Path

import numpy as np

from rl.outcome_head import emit
from rl.swap_bench import ROOT

P7C, P7B = ROOT / "runs/P7c", ROOT / "runs/P7b"
ARMS = {
    "Lrefit": ("L-refit (P7b's stage 1, arm 0' seed 1, as run: the seat leaf refit every iteration; reused)",
               str(P7B / "void-seat-leaf" / "h2h" / "0p-s1-st1-start-s{g}.json"), P7B / "void-seat-leaf" / "mass" / "p7b-0p-s1-st1.json",
               P7B / "void-seat-leaf" / "0p-s1" / "log.jsonl"),   # set aside when P7b moved to the probe leaf (#1445)
    "Lfrozen": ("L-frozen (the seat leaf with A150's D8m head held fixed, no refit)",
                str(P7C / "h2h" / "Lfrozen-start-s{g}.json"), P7B / "mass" / "p7c-Lfrozen.json", P7C / "Lfrozen" / "log.jsonl"),
    "Lprobe": ("L-probe (the recipe's own default probe leaf, as P12 trained A150)",
               str(P7C / "h2h" / "Lprobe-start-s{g}.json"), P7B / "mass" / "p7c-Lprobe.json", P7C / "Lprobe" / "log.jsonl"),
}
HI, LO = 0.47, 0.45                                   # the row's bands on the head to head against A150


def h2h(pat: str):
    """(win rate against A150 over the decisive games of both seeds, SE, decisive games), or None."""
    dec = won = 0
    for g in (9201, 9202):
        f = Path(pat.format(g=g))
        if not f.exists():
            return None
        r = json.loads(f.read_text(encoding="utf-8"))["results"]
        d = [x for x in r if x["winner"] in (1, 2)]
        dec += len(d)
        won += sum(x["winner"] == x["iSeat"] for x in d)
    h = won / max(dec, 1)
    return h, math.sqrt(h * (1 - h) / max(dec, 1)), dec


def rows(f: Path, lo: int, hi: int) -> list:
    r = [json.loads(x) for x in f.read_text(encoding="utf-8").splitlines() if x.strip()] if f.exists() else []
    return [x for x in r if lo <= x.get("iteration", -1) <= hi]


def read() -> list:
    L, hh = [], {}
    for a, (name, hp, mp, lp) in ARMS.items():
        h = h2h(hp)
        if h is None:
            L.append(f"{a}: {name}: not read yet")
            continue
        hh[a] = h[0]
        m = json.loads(mp.read_text(encoding="utf-8")) if mp.exists() else None
        lg = rows(lp, 466, 473)
        games, errs = sum(x.get("games", 0) for x in lg), sum(x.get("errors", 0) for x in lg)
        part = (f"{a}: {name}: head to head against A150 {h[0]:.4f} (SE {h[1]:.4f}; {h[2]} decisive games)"
                + (f" | mass on the searched-best move {np.mean(m['p_best']):.4f}, entropy {np.mean(m['entropy']):.4f}" if m else " | mass not read")
                + f" | iterations {[x['iteration'] for x in lg]}: KL {[round(x['kl'], 4) for x in lg if 'kl' in x]}, entropy "
                  f"{[round(x['entropy'], 3) for x in lg if 'entropy' in x]}, game errors {errs} of {games}")
        if a == "Lfrozen":
            c = P7C / "calib" / "Lfrozen.txt"
            t = c.read_text(encoding="utf-8") if c.exists() else ""
            part += " | the D8m head on the stage's trunk (fresh games): " + ("PASS" if re.search(r"gate .*: PASS", t) else
                                                                              "FAIL" if re.search(r"gate .*: FAIL", t) else "not read")
        L.append(part)
        if games and errs / games > 0.02:
            L.append(f"{a}: STOP RULE: game errors over 2% ({errs} of {games})")
    p12 = rows(ROOT / "runs/P12/A/log.jsonl", 200, 207)
    L.append(f"beside, P12's arm A's own first iterations from C49-sd (200-207): KL {[round(x['kl'], 4) for x in p12 if 'kl' in x]}, "
             f"entropy {[round(x['entropy'], 3) for x in p12 if 'entropy' in x]}")
    if "Lprobe" not in hh:
        band = "not read yet (L-probe's head to head against A150)"
    elif hh["Lprobe"] >= HI:
        f = hh.get("Lfrozen")
        which = ("L-frozen not read yet" if f is None else
                 "L-frozen at 0.47 or above: the per-iteration refit is the fault, so P7b reruns with the D8m head held fixed, its gate "
                 "checked at each stage's end" if f >= HI else
                 "L-frozen under 0.45: the outcome-head leaf itself misguides the targets on A150, so P7b's arms take the recipe's own "
                 "probe leaf, every arm alike" if f < LO else
                 "L-frozen between 0.45 and 0.47: which part, no claim")
        band = f"R-leaf: L-probe {hh['Lprobe']:.4f} at 0.47 or above while L-refit read {hh.get('Lrefit', float('nan')):.4f}; {which}"
    elif hh["Lprobe"] < LO:
        band = (f"R-not-leaf: L-probe {hh['Lprobe']:.4f} also under 0.45, so the leaf is not it (the optimizer state is carried, #1431), "
                f"and P7b stays paused for a closer look")
    else:
        band = f"between, no claim: L-probe {hh['Lprobe']:.4f} between 0.45 and 0.47, and P7b stays paused"
    L.append(f"P7c band (one seed, a lead): {band}")
    return L


if __name__ == "__main__":
    emit(read())

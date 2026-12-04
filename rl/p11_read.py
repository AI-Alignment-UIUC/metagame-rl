"""Plan row P11 (A217 note; evaluation only): pilot-v2 as the judge on C49-sd's own benches and deals, beside C49-sd's
stored cells. V2's bench: the 24 lists against their 4T<->4E copies (deal seeds 2931 and 2932); M_minus and M_plus per pilot
as rl/swap_bench.py's stats reads them, and pilot-v2 minus C49-sd paired game by game (the same list, copy and deal), the SE
with lists fixed as stats computes it. P3c's deck-117 contrasts (deal seeds 9101 and 9102): tempo S and draw S (the copy
minus the base on the same deal, rl/probe_bench.py's diffs), and pilot-v2 minus C49-sd paired by deal. pilot-v2 is a
diagnostic judge only (its training decks use the lists' card pool, #1293).

  .venv/Scripts/python -m rl.p11_read
"""
import collections
import json
import math
from pathlib import Path

import numpy as np

from rl.outcome_head import emit

ROOT = Path(__file__).resolve().parent.parent
V2 = {1: ROOT / "runs/V2/fresh-s1.json", 2: ROOT / "runs/V2/fresh-s2.json"}
P3C = {9101: ROOT / "runs/P3c/primary-greedy-s9101.json", 9102: ROOT / "runs/P3c/primary-greedy-s9102.json"}
OUT = ROOT / "runs/P11"


def score(x) -> float:
    return 1.0 if x["winner"] == x["iSeat"] else 0.0 if x["winner"] in (1, 2) else 0.5


def paired_m(old: dict, new: dict, dr: str) -> tuple:
    """pilot-v2 minus C49-sd on direction dr: per list the mean paired difference of the list's score (1 / 0.5 / 0) over its
    games (copy, deal), then the mean over lists; SE with lists fixed, games random."""
    o = {(x["list"], x["v"], x["seed"]): score(x) for x in old["results"] if x["dir"] == dr and not x.get("error")}
    per = collections.defaultdict(list)
    for x in new["results"]:
        k = (x["list"], x["v"], x["seed"])
        if x["dir"] == dr and not x.get("error") and k in o:
            per[x["list"]].append(score(x) - o[k])
    m = float(np.mean([np.mean(v) for v in per.values()]))
    se = float(math.sqrt(sum(np.var(v, ddof=1) / len(v) for v in per.values())) / len(per))
    return m, se, sum(len(v) for v in per.values())


def read() -> list:
    from rl.probe_bench import diffs, mse
    from rl.swap_bench import stats
    L = ["P11: pilot-v2 (runs/baseline/pilot-v2/model_it00349.pt, greedy) as the judge on V2's 24-list bench and P3c's deck-117 contrasts, "
         "on C49-sd's own deals; C49-sd's cells are V2's and P3c's"]
    R = {"m": {}, "t": {}}
    for q, fo in V2.items():
        fn = OUT / f"v2-s{q}.json"
        if not fn.exists():
            L.append(f"V2 bench, deal seed 293{q}: pilot-v2 not run")
            continue
        old, new = json.loads(fo.read_text(encoding="utf-8")), json.loads(fn.read_text(encoding="utf-8"))
        so, sn = stats(old), stats(new)
        for who, s in (("C49-sd", so), ("pilot-v2", sn)):
            L.append(f"V2 bench, deal seed 293{q}, {who}: M_minus {s['M_minus']:.4f} (SE {s['M_minus_se']:.4f}) | M_plus {s['M_plus']:.4f} (SE "
                     f"{s['M_plus_se']:.4f}) | games {s['games']}, errors {s['errors']} | endings: deck-out {s.get('deck-out', 0):.3f}, time "
                     f"{s.get('time', 0):.3f}")
        for dr in ("minus", "plus"):
            m, se, n = paired_m(old, new, dr)
            R["m"][(q, dr)] = (m, se)
            L.append(f"V2 bench, deal seed 293{q}, M_{dr}, pilot-v2 minus C49-sd paired game by game: {m:+.4f} (SE {se:.4f}; {n} games)")
    for g, fo in P3C.items():
        fn = OUT / f"primary-greedy-s{g}.json"
        if not fn.exists():
            L.append(f"deck 117, deal seed {g}: pilot-v2 not run")
            continue
        for kind in ("tempo", "draw"):
            do, dn = diffs(fo, kind, "energy"), diffs(fn, kind, "energy")
            mo, mn = mse(do.values()), mse(dn.values())
            mp = mse(dn[k] - do[k] for k in dn if k in do)
            R["t"][(g, kind)] = (mp[0], mp[1])
            L.append(f"deck 117, deal seed {g}, {kind} S (the {kind} copy minus the base, paired by deal): C49-sd {mo[0]:+.4f} (SE {mo[1]:.4f}) | "
                     f"pilot-v2 {mn[0]:+.4f} (SE {mn[1]:.4f}) | pilot-v2 minus C49-sd {mp[0]:+.4f} (SE {mp[1]:.4f}; {mp[2]} deals)")
    if len(R["m"]) == 4 and len(R["t"]) == 4:
        pm = lambda xs: (float(np.mean([x[0] for x in xs])), float(math.sqrt(sum(x[1] ** 2 for x in xs)) / len(xs)))
        mm = pm([R["m"][(q, "minus")] for q in (1, 2)])
        tt = pm([R["t"][(g, "tempo")] for g in (9101, 9102)])
        same = all(np.sign(R["m"][(q, "minus")][0]) == np.sign(mm[0]) for q in (1, 2))
        nearer = mm[0] > 2 * mm[1] and same and tt[0] > 2 * tt[1]
        bench_only = abs(mm[0]) <= 2 * mm[1] and abs(tt[0]) <= 2 * tt[1] and 2 * mm[1] <= 0.03 and 2 * tt[1] <= 0.03
        L.append(f"pooled over the seeds, pilot-v2 minus C49-sd: M_minus {mm[0]:+.4f} (SE {mm[1]:.4f}) [{'same sign' if same else 'mixed signs'}] | "
                 f"deck 117's tempo S {tt[0]:+.4f} (SE {tt[1]:.4f})")
        band = ("R-judge-nearer: the judge that halves D8b's bias also moves the other count benches toward the lists" if nearer else
                "R-bench-only: pilot-v2's smaller bias shows on D8b's bench only" if bench_only else "between, no claim")
        L.append(f"P11 band: {band} | M_minus above by 2 SE with the same sign at both seeds {mm[0] > 2 * mm[1] and same} | tempo S above by 2 SE "
                 f"{tt[0] > 2 * tt[1]} | neither beyond 2 SE with 2 SE at most 0.03 {bench_only}")
    return L


if __name__ == "__main__":
    emit(read())

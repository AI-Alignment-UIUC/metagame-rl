"""Plan row P4's readout (runs/P4/record.md; A215): does training on longer games teach the pilot to manage its deck?
Pilots: the treated runs (C49-sd's recipe with P7's seat leaf, T drawn 20-64 per training game; runs/P4/trt-s1, -s2) and
the control, P7's arm 0 (the same with T 20-45; runs/P7/arm0-s1, -s2), after each stage of 8 iterations. Each pilot is
read greedy on both seats on the 24 lists against their minus copies at fixed T 20 and T 64 on S0b's starting deals
(rl.swap_bench, deal seeds 2931 and 2932, 14 deals a pair; cells runs/P4/eval/{pilot}-st{k}-T{T}-s{q}.json), and head to
head against the start on the 8 lists' mirrors (K1's bench; the control's from P7's readouts).

  .venv/Scripts/python -m rl.p4_read [--stage 1]
"""
import argparse
import json
import math

import numpy as np

from rl.outcome_head import emit
from rl.swap_bench import ROOT, load, stats

P4 = ROOT / "runs/P4"
PILOTS = {"ctl-s1": "control seed 1 (P7's arm 0)", "ctl-s2": "control seed 2 (P7's arm 0)", "trt-s1": "treated seed 1 (T 20-64)",
          "trt-s2": "treated seed 2 (T 20-64)"}
BOOT = 1000


def deckout(cell: dict, rng) -> tuple:
    """The share of games ending by deck-out, its SE by a bootstrap over deals, and the share in which the list decks out."""
    R = cell["results"]
    by = {}
    for x in R:
        by.setdefault(x["seed"], []).append(x)
    deals = list(by.values())
    v = np.array([np.mean([x["ending"] == "deck-out" for x in d]) for d in deals])
    w = np.array([len(d) for d in deals])
    m = float(np.average(v, weights=w))
    bs = [np.average(v[i], weights=w[i]) for i in (rng.integers(len(v), size=len(v)) for _ in range(BOOT))]
    lst = np.mean([x["winner"] != x["iSeat"] for x in R if x["ending"] == "deck-out"]) if any(x["ending"] == "deck-out" for x in R) else float("nan")
    return m, float(np.std(bs, ddof=1)), float(lst)


def h2h(pilot: str, k: int):
    """The pilot's share of decisive games against C49-sd on the lists' mirrors, both deal seeds pooled."""
    dec = won = 0
    for g in (9201, 9202):
        f = (ROOT / "runs/P7/h2h" / f"arm0-s{pilot[-1]}-st{k}-start-s{g}.json") if pilot.startswith("ctl") else (P4 / "h2h" / f"{pilot}-st{k}-start-s{g}.json")
        if not f.exists():
            return None
        r = json.loads(f.read_text(encoding="utf-8"))["results"]
        d = [x for x in r if x["winner"] in (1, 2)]
        dec += len(d)
        won += sum(x["winner"] == x["iSeat"] for x in d)
    return won / max(dec, 1)


def read(stage_only: int = 0) -> list:
    rng = np.random.default_rng(0)
    L, last = [], None
    for k in (1, 2):
        if stage_only and k != stage_only:
            continue
        R = {}
        for p in PILOTS:
            got = {}
            for T in (20, 64):
                cells = [P4 / "eval" / f"{p}-st{k}-T{T}-s{q}.json" for q in (1, 2)]
                if not all(f.exists() for f in cells):
                    continue
                cs = [load(str(f)) for f in cells]
                dk = [deckout(c, rng) for c in cs]
                m = float(np.mean([d[0] for d in dk]))
                se = float(math.sqrt(sum(d[1] ** 2 for d in dk)) / len(dk))
                mm = [stats(c).get("M_minus") for c in cs]
                got[T] = (m, se, float(np.nanmean([d[2] for d in dk])), float(np.mean(mm)))
            if got:
                R[p] = got
                h = h2h(p, k)
                L.append(f"stage {k} {PILOTS[p]}: " + " | ".join(f"T {T}: deck-out share {g[0]:.4f} (SE {g[1]:.4f}), the list decks out in {g[2]:.3f} of them, "
                                                                     f"M_minus {g[3]:.4f}" for T, g in sorted(got.items()))
                         + (f" | head to head against the start {h:.4f}" if h is not None else " | head to head not read"))
        if all(p in R and 64 in R[p] for p in PILOTS):
            c1, c2 = R["ctl-s1"][64], R["ctl-s2"][64]
            aa = abs(c1[0] - c2[0])
            mm_aa = {T: abs(R["ctl-s1"][T][3] - R["ctl-s2"][T][3]) for T in (20, 64) if T in R["ctl-s1"] and T in R["ctl-s2"]}
            pairs = []
            for t in ("trt-s1", "trt-s2"):
                for c in ("ctl-s1", "ctl-s2"):
                    tv, cv = R[t][64], R[c][64]
                    pairs.append((t, c, tv[0] - cv[0], math.sqrt(tv[1] ** 2 + cv[1] ** 2)))
            L.append(f"stage {k} at T 64, the A/A spread (the control seeds' difference) {aa:.4f}; treated minus control, each against each: "
                     + "; ".join(f"{t} - {c} {d:+.4f} (SE {se:.4f})" for t, c, d, se in pairs)
                     + " | M_minus treated minus control " + "; ".join(f"T {T}: " + " ".join(f"{R[t][T][3] - R[c][T][3]:+.4f}" for t in ("trt-s1", "trt-s2")
                                                                                            for c in ("ctl-s1", "ctl-s2")) + f" (A/A {mm_aa[T]:.4f})" for T in sorted(mm_aa)))
            hs = [h2h(p, k) for p in PILOTS]
            strong_ok = all(h is not None and h >= 0.45 for h in hs)
            learns = all(d < -(2 * se + aa) for _, _, d, se in pairs)
            half = all(R[t][64][0] <= 0.5 * R[c][64][0] for t in ("trt-s1", "trt-s2") for c in ("ctl-s1", "ctl-s2"))
            within = all(abs(R[t][64][0] - np.mean([c1[0], c2[0]])) <= aa for t in ("trt-s1", "trt-s2"))
            if k == 1:
                fell = any(R[t][64][0] < min(c1[0], c2[0]) for t in ("trt-s1", "trt-s2"))
                L.append(f"stage 1 stop rule: a treated seed's deck-out share at T 64 below both control seeds' {fell}"
                         + ("" if fell else " | STOP RULE: neither treated seed has fallen below both controls: the treated arm stops after stage 1"))
            if learns and strong_ok:
                v = "R-learns-strong" if half else "R-learns"
            elif k == 2 and within:
                v = "R-no: the clock alone does not teach deck management in this budget"
            else:
                v = "between, no claim"
            last = (k, v)
            L.append(f"P4 band, stage {k}: treated below each control by 2 SE plus the A/A spread at T 64 {learns} | every head to head at least 0.45 "
                     f"{strong_ok} | at most half {half} | within the A/A spread at both seeds {within} | reads: {v}")
    if last and last[0] == 2:
        L.append("P4's scope (A215): R-no would show only that the recipe on its own matchups at T 20-64 does not teach deck management in 16 "
                 "iterations; K1 taught it on the lists in 5")
    return L


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", type=int, default=0)
    a = ap.parse_args(argv)
    emit(read(a.stage))


if __name__ == "__main__":
    main()

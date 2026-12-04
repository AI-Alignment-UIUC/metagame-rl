"""Plan row P7's readout (runs/P7/record.md; bands from the row, A215's changes): per arm, seed and stage, from the files
runs/P7/chain.sh writes, and the row's band and stop rules.

  mass:   runs/P7/mass/arm{a}-s{s}-st{k}.json        (rl.mass_bench: the policy's probability on the searched-best move at
                                                       held-out decisions where it starts outside C49-sd's top 4)
  calib:  runs/P7/calib/arm{a}-s{s}-st{k}.txt        (rl.outcome_head --calib: V4's head on the trained trunk, V4's gate)
  h2h:    runs/P7/h2h/arm{a}-s{s}-st{k}-{start|arm0}-s{9201|9202}.json  (rl.practice_bench: the 8 lists' mirrors)
  M:      runs/P7/v2/arm{a}-s{s}-v{1|2}.json          (rl.swap_bench on V2's deals, stage 2)
  tempo:  runs/P7/tempo/arm{a}-s{s}.json              (rl.probe_bench, deck 117's greedy tempo S on P3c's deals, stage 2)

  .venv/Scripts/python -m rl.p7_read [--stage 1]
"""
import argparse
import json
import math
import re

import numpy as np

from rl.outcome_head import emit
from rl.swap_bench import ROOT

P7 = ROOT / "runs/P7"
ARMS, SEEDS, H2H = (0, 1, 2, 3), (1, 2), (9201, 9202)
NAME = {0: "arm 0 (the recipe: top 4, clip 1)", 1: "arm 1 (every legal move, clip 1)", 2: "arm 2 (every legal move, clip 20)",
        3: "arm 3 (every legal move, t, clip 20)"}


def mass_of(a, s, k):
    f = P7 / "mass" / f"arm{a}-s{s}-st{k}.json"
    if not f.exists():
        return None
    m = json.loads(f.read_text(encoding="utf-8"))
    return float(np.mean(m["p_best"])), float(np.mean(m["entropy"]))


def h2h_of(a, s, k, ref):
    dec, won = 0, 0
    for g in H2H:
        f = P7 / "h2h" / f"arm{a}-s{s}-st{k}-{ref}-s{g}.json"
        if not f.exists():
            return None
        r = json.loads(f.read_text(encoding="utf-8"))["results"]
        d = [x for x in r if x["winner"] in (1, 2)]
        dec += len(d)
        won += sum(x["winner"] == x["iSeat"] for x in d)
    h = won / max(dec, 1)
    return h, math.sqrt(h * (1 - h) / max(dec, 1))


def calib_of(a, s, k):
    f = P7 / "calib" / f"arm{a}-s{s}-st{k}.txt"
    if not f.exists():
        return None
    t = f.read_text(encoding="utf-8")
    return "PASS" if re.search(r"gate .*: PASS", t) else "FAIL" if re.search(r"gate .*: FAIL", t) else "?"


def null_rate():
    """The sign-flip null's share of candidates at |t| >= 20, pooled over the two buffers of build step 4."""
    n = k = 0
    for f in ("arm3-checks-first.txt", "arm3-checks.txt"):
        t = (P7 / f).read_text(encoding="utf-8") if (P7 / f).exists() else ""
        m = re.search(r"\(b\) the sign-flip null: (\d+) candidates .*?\|t\| >= 20 in ([0-9.]+)", t)
        if m:
            n += int(m.group(1))
            k += round(int(m.group(1)) * float(m.group(2)))
    return k / n if n else None, n


def pushes(s: int, k: int):
    """A215 addendum 2: arm 3's candidates pushed at t >= 20 in stage k at seed s, and its candidates given a t (from its
    training log's search_distill rows; a stage is N iterations, N from the chain's timed iteration)."""
    lg, ll = P7 / f"arm3-s{s}" / "log.jsonl", P7 / "launch.log"
    m = re.search(r"so (\d+) iterations a stage", ll.read_text(encoding="utf-8")) if ll.exists() else None
    if not lg.exists() or not m:
        return None
    N = int(m.group(1))
    rows = [json.loads(x) for x in lg.read_text(encoding="utf-8").splitlines() if x.strip()]
    rows = [r for r in rows if 200 + (k - 1) * N <= r["iteration"] < 200 + k * N and isinstance(r.get("search_distill"), dict)]
    if not rows:
        return None
    return sum(r["search_distill"].get("t_at_least_c", 0) for r in rows), sum(r["search_distill"].get("cands", 0) for r in rows), len(rows)


def refit_of(a, s):
    """A215 addendum 5: the run's refit head read on fresh held-out games against V4's gate (PASS, FAIL, or None if not refit)."""
    f = P7 / "calib" / f"arm{a}-s{s}-refit.txt"
    if not f.exists():
        return None
    t = f.read_text(encoding="utf-8")
    return "PASS" if re.search(r"gate .*: PASS", t) else "FAIL" if re.search(r"gate .*: FAIL", t) else "?"


def read(stage_only: int = 0) -> list:
    L = []
    st = {}
    rate, rn = null_rate()
    for k in (1, 2):
        if stage_only and k != stage_only:
            continue
        for s in SEEDS:
            x = pushes(s, k)
            if x and rate is not None:
                full, nc, it = x
                exp = nc * rate
                L.append(f"stage {k} arm 3 seed {s} (A215 addendum 2): candidates pushed at full strength, t >= 20: {full} of {nc} given a t in {it} "
                         f"iterations | the sign-flip null gives {exp:.1f} at that many (its rate {rate:.5f} over {rn} candidates; an upper bound, since "
                         f"the flips also scramble real, consistent differences) | so at most {min(exp / full, 1) if full else float('nan'):.3f} of "
                         f"them could be chance")
    for k in (1, 2):
        if stage_only and k != stage_only:
            continue
        for a in ARMS:
            for s in SEEDS:
                m, h, c = mass_of(a, s, k), h2h_of(a, s, k, "start"), calib_of(a, s, k)
                if m is None and h is None:
                    continue
                st[(a, s, k)] = (m, h, c)
                rf = refit_of(a, s) if k == 2 else None
                L.append(f"stage {k} {NAME[a]} seed {s}: mass on the searched-best move {m[0]:.4f} | entropy at those states {m[1]:.4f} | head to head "
                         f"against the start {h[0]:.4f} (SE {h[1]:.4f}) | "
                         + (f"the refit head (A215 addendum 5): on fresh games before stage 2 {rf}, on the stage-2 trunk {c}"
                            + (" (stage 2 flagged)" if "FAIL" in (rf or "") else "") if k == 2 else
                            f"V4's head calibration {c}" + (" (stage 1's targets flagged)" if c == "FAIL" else ""))
                         if m and h else
                         f"stage {k} {NAME[a]} seed {s}: incomplete (mass {m}, head to head {h}, calibration {c})")
                if h and h[0] < 0.45:
                    L.append(f"stage {k} {NAME[a]} seed {s}: STOP RULE: head to head against the start under 0.45")
    prev = {}
    for k in (1, 2):
        a0 = [st.get((0, s, k)) for s in SEEDS]
        if not all(x and x[0] and x[1] for x in a0):
            continue
        aa = abs(a0[0][1][0] - a0[1][1][0])                        # the A/A spread: arm 0's two seeds' difference
        ent0 = float(np.mean([x[0][1] for x in a0]))
        h0 = float(np.mean([x[1][0] for x in a0]))
        L.append(f"stage {k} arm 0's two seeds: head to head {a0[0][1][0]:.4f} and {a0[1][1][0]:.4f}, the A/A spread {aa:.4f}; entropy {ent0:.4f}")
        reads = {}
        for a in ARMS[1:]:
            x = [st.get((a, s, k)) for s in SEEDS]
            if not all(y and y[0] and y[1] for y in x):
                continue
            ms = [y[0][0] for y in x]
            hs = [y[1][0] for y in x]
            ents = [y[0][1] for y in x]
            strong = all(hh >= 0.5 or abs(hh - h0) <= aa for hh in hs)
            calm = float(np.mean(ents)) <= ent0 + 0.1
            if all(mm >= 0.05 for mm in ms) and strong and calm:
                v = "effect"
            elif all(mm >= 0.05 for mm in ms) and all(hh < h0 - aa for hh in hs):
                v = "the mass, at a cost in strength (the auditor's rival)"
            elif all(mm < 0.01 for mm in ms):
                v = "under 0.01" + (" (stop after stage 1 unless its head to head is above arm 0's)" if k == 1 else "")
            else:
                v = "between, no claim"
            if k == 1 and all(mm < 0.01 for mm in ms) and not all(hh > h0 for hh in hs):
                v += " | STOP RULE: mass under 0.01 at both seeds and head to head not above arm 0's: stops after stage 1"
            reads[a] = v
            L.append(f"stage {k} {NAME[a]}: mass {ms[0]:.4f} {ms[1]:.4f} (0.05 needed at both) | head to head {hs[0]:.4f} {hs[1]:.4f} (0.5, or within "
                     f"{aa:.4f} of arm 0's {h0:.4f}) | entropy {np.mean(ents):.4f} (at most arm 0's + 0.1) | calibration {x[0][2]} {x[1][2]} | reads: {v}")
        carried = [a for a in ARMS[1:] if k == 2 and a not in reads and a in prev]
        for a in carried:                    # an arm the row's stop rules ended reads at its last stage with both seeds (11-30 16:17 CT)
            reads[a] = prev[a]
        if k == 2 and len(reads) == 3:
            eff = [a for a in (1, 2, 3) if reads[a] == "effect"]
            if not eff and all(reads[a].startswith("under 0.01") for a in (1, 2, 3)):
                band = "NULL: all arms under 0.01 after stage 2: the target's form is not the lever"
            elif 1 in eff:
                band = "EFFECT, arm 1: the candidate set alone revives the zeroed moves (design P.2 (b) refuted)"
            elif 2 in eff and 3 in eff:
                band = "EFFECT, arms 2 and 3 but not 1: the step size is the lever, the standard-error scaling not needed"
            elif eff == [3]:
                band = "EFFECT, arm 3 only: the scaling is the lever"
            elif eff:
                band = f"EFFECT at arm {eff[0]} only (a pattern the row did not name)"
            else:
                band = "between, no claim"
            L.append(f"P7 band (stage 2): {band}" + (f" | read at stage 1, stopped by the row's stop rules (carry-over added after "
                                                     f"the runs, 11-30 16:17 CT): arm {' and arm '.join(map(str, carried))}" if carried else ""))
        prev = reads
    for a in ARMS:                                     # stage 2's secondary readouts with their ceilings (A214)
        for s in SEEDS:
            v2 = [P7 / "v2" / f"arm{a}-s{s}-v{q}.json" for q in (1, 2)]
            tp = P7 / "tempo" / f"arm{a}-s{s}.json"
            parts = []
            if all(f.exists() for f in v2):
                from rl.swap_bench import load, stats
                mm = [stats(load(str(f))).get("M_minus") for f in v2]
                if all(x is not None for x in mm):
                    parts.append(f"M_minus on V2's deals {mm[0]:.4f} {mm[1]:.4f} (the full-width search it distils: 0.4950 and 0.4707)")
            if tp.exists():
                from rl.probe_bench import diffs, mse
                m, se, n = mse(diffs(tp, "tempo", "energy").values())
                parts.append(f"deck 117's greedy tempo S {m:+.4f} (SE {se:.4f}; greedy C49-sd -0.087, full width -0.047)")
            if parts:
                L.append(f"stage 2 {NAME[a]} seed {s}: " + " | ".join(parts))
    return L


def going_on() -> list:
    """The runs that go to stage 2 under the row's stop rules: an arm stops if its stage-1 mass is under 0.01 at both seeds
    and its head to head is not above arm 0's (arm 0 itself is the control); a run stops if its head to head against the
    start is under 0.45. A run with no stage-1 readout does not go on."""
    st = {(a, s): (mass_of(a, s, 1), h2h_of(a, s, 1, "start")) for a in ARMS for s in SEEDS}
    if not all(st[(0, s)][1] for s in SEEDS):
        return []
    h0 = float(np.mean([st[(0, s)][1][0] for s in SEEDS]))
    out = []
    for a in ARMS:
        x = [st[(a, s)] for s in SEEDS]
        if not all(m and h for m, h in x):
            continue
        if a and all(m[0] < 0.01 for m, _ in x) and not all(h[0] > h0 for _, h in x):
            continue
        out += [(a, s) for s, (_, h) in zip(SEEDS, x) if h[0] >= 0.45]
    return out


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", type=int, default=0)
    ap.add_argument("--going-on", action="store_true", help="print the runs that go to stage 2, one 'arm seed' a line")
    a = ap.parse_args(argv)
    if a.going_on:
        for arm, s in going_on():
            print(arm, s)
        return
    emit(read(a.stage))


if __name__ == "__main__":
    main()

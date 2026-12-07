"""Plan row P7b's readout (runs/P7b/record.md; the row's bands; A216's head regime): per arm, seed and stage, from the files
runs/P7b/chain.sh writes, with the row's bands and stop rules. P7's reader (rl/p7_read.py) adapted: arms 0' (the control),
c = 20 and c = 5 under the per-iteration refit (rl/p7b_train.py). Rebased on A150 (A228, 12:45 CT 12-02): every run starts from
runs/P12/A/checkpoint.pt (iteration 465, so its iterations run from 466), "the start" in the head to heads is A150, the held-out
buffer is A150's own searched decisions, and the count band reads c = 5 against arm 0' at each seed, paired by deal.

  mass:    runs/P7b/mass/p7b-{arm}-s{s}-st{k}.json     (rl.mass_bench on A150's held-out buffer, runs/P7b/mass-buffer-A150.json; A150 itself in
                                                        runs/P7b/mass/start.json)
  value:   runs/P7b/value/{arm}-s{s}-st{k}.txt         (rl.head_refit --value: the probe leaf's own value on fresh games, for the record)
On the probe leaf (the auditor's and research's 18:08-18:09 CT 12-02, after P7c read R-leaf): every arm searches with the recipe's
own default probe leaf, no outcome head and no refit, and a stage counts only if arm 0' at the same seed holds 0.47 or more
against A150.
  h2h:     runs/P7b/h2h/{arm}-s{s}-st{k}-{start|0p}-s{9201|9202}.json   (rl.practice_bench: the 8 lists' mirrors)
  M:       runs/P7b/v2/{arm}-s{s}-v{1|2}.json          (rl.swap_bench on V2's deals, stage 2)
  tempo:   runs/P7b/tempo/{arm}-s{s}.json              (rl.probe_bench, deck 117's greedy tempo S, stage 2)
  energy:  runs/P7b/{arm}-s{s}/energy/s{1|2}.json      (rl.energy_bench, D8c's exact bench, stage 2)

The entropy excess at a held-out decision is the trained policy's entropy minus that of the start policy with only the
searched-best move's mass raised to its trained level and the other moves rescaled together (exact from the start's and the
run's best-move mass and entropy: H' = -q log q + s (H0 + p log p) - (1 - q) log s, s = (1 - q) / (1 - p)).

  .venv/Scripts/python -m rl.p7b_read [--going-on]
"""
import argparse
import functools
import json
import math
import re

import numpy as np

from rl.outcome_head import emit
from rl.swap_bench import ROOT

P7B, MASS = ROOT / "runs/P7b", ROOT / "runs/P7b/mass"
ARMS, TARGETS, SEEDS, H2H, N = ("0p", "c20", "c5"), ("c20", "c5"), (1, 2), (9201, 9202), 8
BASE = 466                                    # the first iteration after A150's 465 (A228; 200 after C49-sd's 199 before it)
A150_E = 5.36                                 # A150's greedy E on D8c's exact bench (P12's 150,000-game readout), beside the count
CAA = 0.56                                    # the count's A/A allowance in cards (the count band's 2 SE plus 0.56)
CONTROL = 0.47                                # a stage counts only if arm 0' at its seed holds this against A150 (18:08-18:09)
NAME = {"0p": "arm 0' (the recipe: top 4, the incumbent target)", "c20": "c = 20 (every legal move, t, clip 20)",
        "c5": "c = 5 (every legal move, t, clip 5)"}
AA = 0.0848                                   # P7's A/A spread in head to head (the row's)
xlogx = lambda x: x * math.log(x) if x > 0 else 0.0


def mass_of(a, s, k):
    """(mean best-move mass, mean entropy, mean entropy excess) at the held-out decisions, or None."""
    f, f0 = MASS / f"p7b-{a}-s{s}-st{k}.json", MASS / "start.json"
    if not f.exists() or not f0.exists():
        return None
    m, m0 = json.loads(f.read_text(encoding="utf-8")), json.loads(f0.read_text(encoding="utf-8"))
    ex = []
    for p, h0, q, h in zip(m0["p_best"], m0["entropy"], m["p_best"], m["entropy"]):
        if p >= 1 - 1e-9 or q >= 1 - 1e-9:
            continue
        sc = (1 - q) / (1 - p)
        ex.append(h - (-xlogx(q) + sc * (h0 + xlogx(p)) - (1 - q) * math.log(sc)))
    return float(np.mean(m["p_best"])), float(np.mean(m["entropy"])), float(np.mean(ex))


def h2h_of(a, s, k, ref):
    dec, won = 0, 0
    for g in H2H:
        f = P7B / "h2h" / f"{a}-s{s}-st{k}-{ref}-s{g}.json"
        if not f.exists():
            return None
        r = json.loads(f.read_text(encoding="utf-8"))["results"]
        d = [x for x in r if x["winner"] in (1, 2)]
        dec += len(d)
        won += sum(x["winner"] == x["iSeat"] for x in d)
    h = won / max(dec, 1)
    return h, math.sqrt(h * (1 - h) / max(dec, 1))


def calib_of(a, s, k):
    """The probe leaf's value calibration on fresh games (rl.head_refit --value), for the record: the leaf is the recipe's own
    (the auditor's 18:08 CT 12-02), so no head is gated; a stage counts by the control's strength (CONTROL)."""
    f = P7B / "value" / f"{a}-s{s}-st{k}.txt"
    if not f.exists():
        return None
    m = re.search(r"mean predicted ([-+0-9.]+), mean realised ([-+0-9.]+), calibration error \(10 bins over \[-1, 1\]\) ([0-9.]+), correlation ([-0-9.]+)",
                  f.read_text(encoding="utf-8"))
    return f"predicted {m[1]}, realised {m[2]}, calibration error {m[3]}, correlation {m[4]}" if m else "not read"


def counts(st, s, k):
    """A stage counts only if arm 0' at the same seed and stage holds CONTROL or more against A150 (research's and the auditor's
    18:08-18:09 CT 12-02, in place of the head's calibration gate)."""
    x = st.get(("0p", s, k))
    return bool(x and x[1] and x[1][0] >= CONTROL)


def log_rows(a, s, k):
    f = P7B / f"{a}-s{s}" / "log.jsonl"
    rows = [json.loads(x) for x in f.read_text(encoding="utf-8").splitlines() if x.strip()] if f.exists() else []
    return [r for r in rows if BASE + (k - 1) * N <= r.get("iteration", -1) < BASE + k * N]


def refits_of(a, s, k):
    f = P7B / f"{a}-s{s}" / "refit.jsonl"
    rows = [json.loads(x) for x in f.read_text(encoding="utf-8").splitlines() if x.strip()] if f.exists() else []
    rows = [r for r in rows if BASE + (k - 1) * N <= r["iteration"] < BASE + k * N]
    return sum(r["gate"] for r in rows), len(rows)


def pushes(a, s, k):
    rows = [r["search_distill"] for r in log_rows(a, s, k) if isinstance(r.get("search_distill"), dict) and "null_cands" in r["search_distill"]]
    if not rows:
        return None
    return tuple(sum(r.get(q, 0) for r in rows) for q in ("t_at_least_5", "cands", "null_t_at_least_5", "null_cands")) + (len(rows),)


@functools.lru_cache(maxsize=None)
def energy(a, s):
    """E on D8c's exact bench (P12's code and bootstrap) beside arm 0''s at the same training seed on the same deals, paired by
    deal (A228): (E, arm 0''s E, SE of the difference), or (E, None, None) for arm 0' itself or before arm 0' is read; or None."""
    from rl.energy_bench import BOOT, LV8, cells_of, vertex_on
    cl_of = lambda arm: (lambda d: cells_of([(q, d / f"s{q}.json") for q in SEEDS], list(SEEDS))
                         if all((d / f"s{q}.json").exists() for q in SEEDS) else None)(P7B / f"{arm}-s{s}" / "energy")
    cells, c0 = cl_of(a), (cl_of("0p") if a != "0p" else None)
    if cells is None:
        return None
    ref = c0 if c0 is not None else cells
    full = lambda dl: all(q in dl for q in LV8)
    common = {bi: sorted(k for k, dl in cells.get(bi, {}).items() if full(dl) and full(ref.get(bi, {}).get(k, {}))) for bi in range(8)}
    common = {bi: v for bi, v in common.items() if len(v) >= 20}
    if len(common) < 8:
        return None
    rng = np.random.default_rng(0)
    idx = {bi: [rng.integers(len(v), size=len(v)) for _ in range(BOOT)] for bi, v in common.items()}

    def E_of(cl, boot=None):
        vs = []
        for bi, ks in common.items():
            M = np.array([[cl[bi][k][q] for q in LV8] for k in ks])
            vs.append(vertex_on(LV8, dict(zip(LV8, (M if boot is None else M[idx[bi][boot]]).mean(0))))[0])
        return float(np.mean(vs))
    Ea = E_of(cells)
    if c0 is None:
        return Ea, None, None
    Ba, B0 = np.array([E_of(cells, b) for b in range(BOOT)]), np.array([E_of(c0, b) for b in range(BOOT)])
    return Ea, E_of(c0), float(np.std(Ba - B0, ddof=1))


def read() -> list:
    L, st = [], {}
    for k in (1, 2):
        for a in ARMS:
            for s in SEEDS:
                m, h, c = mass_of(a, s, k), h2h_of(a, s, k, "start"), calib_of(a, s, k)
                if m is None and h is None:
                    continue
                st[(a, s, k)] = (m, h, c)
                ok, nr = refits_of(a, s, k)
                kl = [round(r["kl"], 4) for r in log_rows(a, s, k) if "kl" in r]
                if m and h:
                    L.append(f"stage {k} {NAME[a]} seed {s}: mass on the searched-best move {m[0]:.4f} | entropy {m[1]:.4f}, excess {m[2]:+.4f} nat | "
                         f"head to head against A150 {h[0]:.4f} (SE {h[1]:.4f}) | the probe leaf's value on fresh games (for the record): {c} | "
                         f"PPO's KL by iteration {kl}")
                else:
                    L.append(f"stage {k} {NAME[a]} seed {s}: incomplete (mass {m}, head to head {h}, the value record {c})")
                if h and h[0] < 0.45:
                    L.append(f"stage {k} {NAME[a]} seed {s}: STOP RULE: head to head against the start under 0.45")
                x = pushes(a, s, k) if a in TARGETS else None
                if x:
                    p5, nc, n5, nn, it = x
                    rate = n5 / nn if nn else float("nan")
                    L.append(f"stage {k} {NAME[a]} seed {s}: pushes at t >= 5: {p5} of {nc} candidates given a t in {it} iterations | the sign-flip "
                             f"null on the same probes: |t| >= 5 in {rate:.4f} of {nn}, so about {nc * rate:.1f} by chance (an upper bound)")
    reads = {}
    for k in (1, 2):
        a0 = [st.get(("0p", s, k)) for s in SEEDS]
        if not all(x and x[0] and x[1] for x in a0):
            continue
        h0 = float(np.mean([x[1][0] for x in a0]))
        L.append(f"stage {k} arm 0''s two seeds: head to head {a0[0][1][0]:.4f} and {a0[1][1][0]:.4f} (mean {h0:.4f}; the A/A spread allowed {AA})")
        for a in TARGETS:
            x = [st.get((a, s, k)) for s in SEEDS]
            if not all(y and y[0] and y[1] for y in x):
                continue
            ms, ex, hs, cs = [y[0][0] for y in x], [y[0][2] for y in x], [y[1][0] for y in x], [y[2] for y in x]
            reads[(a, k)] = (ms, ex, hs, cs)
            L.append(f"stage {k} {NAME[a]}: mass {ms[0]:.4f} {ms[1]:.4f} | entropy excess {ex[0]:+.4f} {ex[1]:+.4f} nat | head to head {hs[0]:.4f} "
                     f"{hs[1]:.4f} (arm 0''s {h0:.4f} less {AA}: {h0 - AA:.4f}) | counts (arm 0' at {CONTROL} or more against A150 at the "
                     f"same seed): {counts(st, 1, k)} {counts(st, 2, k)}"
                     + (" | STOP RULE: mass under 0.01 at both seeds after stage 1" if k == 1 and all(mm < 0.01 for mm in ms) else ""))
        if k == 2 and ("c5", 2) in reads:
            ms, ex, hs, cs = reads[("c5", 2)]
            c20 = reads.get(("c20", 2))
            counted = all(counts(st, s, 2) for s in SEEDS)
            spreads20 = c20 is not None and (all(e > 0.3 for e in c20[1]) or all(hh < h0 - AA for hh in c20[2]))
            if not counted:
                band = f"no claim: arm 0' fell under {CONTROL} against A150 at a seed, so stage 2 does not count"
            elif all(mm >= 0.05 for mm in ms) and all(e <= 0.1 for e in ex) and all(hh >= h0 - AA for hh in hs) and spreads20:
                band = ("R-bounded: bounding the step, not the head regime, keeps the revived moves without the spreading, so c = 5 and this "
                        "head regime are the target for P8 and P9")
            elif all(mm < 0.02 for mm in ms):
                band = "R-too-small: the bounded step does not reach the zeroed moves in 16 iterations"
            elif all(mm >= 0.05 for mm in ms) and all(e > 0.3 for e in ex):
                band = "R-spreads-anyway: the spreading is the target's form, not its size"
            else:
                band = "between, no claim"
            L.append(f"P7b band (stage 2): {band} | c = 20 under the same regime spreads or loses strength: {spreads20}")
    for a in ARMS:                                     # stage 2's secondary readouts
        for s in SEEDS:
            parts = []
            v2 = [P7B / "v2" / f"{a}-s{s}-v{q}.json" for q in (1, 2)]
            if all(f.exists() for f in v2):
                from rl.swap_bench import load, stats
                mm = [stats(load(str(f))).get("M_minus") for f in v2]
                if all(x is not None for x in mm):
                    parts.append(f"M_minus on V2's deals {mm[0]:.4f} {mm[1]:.4f}")
            tp = P7B / "tempo" / f"{a}-s{s}.json"
            if tp.exists():
                from rl.probe_bench import diffs, mse
                m, se, n = mse(diffs(tp, "tempo", "energy").values())
                parts.append(f"deck 117's greedy tempo S {m:+.4f} (SE {se:.4f})")
            e = energy(a, s)
            if e:
                parts.append(f"the lists' best Energy count E {e[0]:+.2f}" + (f" against arm 0''s {e[1]:+.2f} at this seed on the same deals, paired by "
                             f"deal ({e[0] - e[1]:+.2f}, SE {e[2]:.2f})" if e[1] is not None else "") + f"; A150's {A150_E:+.2f} beside")
            if parts:
                L.append(f"stage 2 {NAME[a]} seed {s}: " + " | ".join(parts))
    # The count band (A228, written at 12:45 CT before the rerun): after stage 2, at both seeds, c = 5 against arm 0' at the same seed,
    # paired by deal. R-count-transfer: below by more than 2 SE plus 0.56 cards, with c = 5's head to head against A150 no more than
    # 0.0848 below arm 0''s. R-no-count-transfer (at this budget, 16 iterations a run): within 1 card. Both at once (an SE under 0.22)
    # reads no claim, the convention confirmed for V-free (the auditor, 08:51). A stage counts only if arm 0' at its seed holds 0.47 against A150.
    a0, c5 = [st.get(("0p", s, 2)) for s in SEEDS], [st.get(("c5", s, 2)) for s in SEEDS]
    ec = [energy("c5", s) for s in SEEDS]
    if all(x and x[1] for x in a0 + c5) and all(e and e[1] is not None for e in ec):
        h0 = float(np.mean([x[1][0] for x in a0]))
        d, se, hs = [e[0] - e[1] for e in ec], [e[2] for e in ec], [x[1][0] for x in c5]
        transfer = all(dd < -(2 * ss + CAA) for dd, ss in zip(d, se)) and all(hh >= h0 - AA for hh in hs)
        within = all(abs(dd) <= 1 for dd in d)
        if not all(counts(st, s, 2) for s in SEEDS):
            band = f"no claim: arm 0' fell under {CONTROL} against A150 at a seed, so stage 2 does not count"
        elif transfer and within:
            band = "no claim: R-count-transfer and R-no-count-transfer both hold (an SE under 0.22)"
        elif transfer:
            band = ("R-count-transfer: distilling a search that prices the lists near their count carries part of that judgement into the "
                    "greedy count")
        elif within:
            band = "R-no-count-transfer at this budget (16 iterations a run): c = 5's count stays within 1 card of arm 0''s at both seeds"
        else:
            band = "between, no claim"
        e20 = [energy("c20", s) for s in SEEDS]
        L.append(f"P7b count band (stage 2; c = 5 against arm 0' at each seed, paired by deal on D8c's bench): {band} | c = 5 minus arm 0': "
                 + ", ".join(f"seed {s} {dd:+.2f} (SE {ss:.2f}; R-count-transfer below {-(2 * ss + CAA):+.2f})" for s, dd, ss in zip(SEEDS, d, se))
                 + f" | c = 5's head to head against A150 {hs[0]:.4f} {hs[1]:.4f} (arm 0''s {h0:.4f} less {AA}: {h0 - AA:.4f})"
                 + (" | beside, c = 20 minus arm 0': " + ", ".join(f"seed {s} {e[0] - e[1]:+.2f} (SE {e[2]:.2f})" for s, e in zip(SEEDS, e20))
                    if all(e and e[1] is not None for e in e20) else "")
                 + f" | A150's {A150_E:+.2f} beside")
    return L


def going_on() -> list:
    """The runs that go to stage 2 under the row's stop rules: a target arm stops if its stage-1 mass is under 0.01 at both seeds;
    a run stops if its head to head against the start is under 0.45; arm 0' (the control) goes on unless its own head to head
    stops it. A run with no stage-1 readout does not go on."""
    st = {(a, s): (mass_of(a, s, 1), h2h_of(a, s, 1, "start")) for a in ARMS for s in SEEDS}
    out = []
    for a in ARMS:
        x = [st[(a, s)] for s in SEEDS]
        if a in TARGETS and all(m and m[0] < 0.01 for m, _ in x):
            continue
        out += [(a, s) for s, (m, h) in zip(SEEDS, x) if m and h and h[0] >= 0.45]
    return out


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--going-on", action="store_true", help="print the runs that go to stage 2, one 'arm seed' a line")
    a = ap.parse_args(argv)
    if a.going_on:
        for arm, s in going_on():
            print(arm, s)
        return
    emit(read())


if __name__ == "__main__":
    main()

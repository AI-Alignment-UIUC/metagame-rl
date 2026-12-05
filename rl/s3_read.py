"""Plan row S3 (no games, CPU only): U1's untimed price of the lists' Energy (E) split by how the stored games ended.
For each level k, m_e(k) = (1/N_k) sum over the level's games ending in e of (s - 0.5), so the terms sum to M(k) - 0.5 exactly.
E_noDO is E fitted on M_noDO(k) = 0.5 + m_prizes + m_no-pokemon (deck-outs scored as draws): a descriptive rescoring, NOT the
counterfactual game without deck-outs (those games would have ended another way).

  .venv/Scripts/python -m rl.s3_read        writes runs/S3/result.txt
  .venv/Scripts/python -m rl.s3_read --pilots U1-S=runs/Eb1/S/p2 U1-C=runs/Eb1/C/p2 --check U1-S=+5.12 --out runs/Eb1/s3-p2.txt
                                           the split beside E on other bench cells (E-b1, A240 note 5): no band, the reader check on the given E
"""
import numpy as np

from rl.energy_bench import BOOT, LV8, vertex_on
from rl.v7_bench import AA, ROOT, SEEDS, cells, paired, rows

ENDS = ("prizes", "no-pokemon", "deck-out")
PILOTS = {"U1": ROOT / "runs/P21/U1/st3", "V-re": ROOT / "runs/V7/U/V-re", "V-free": ROOT / "runs/V7/U/V-free",
          "A150": ROOT / "runs/V7/U/A150", "C49-sd": ROOT / "runs/V7/U/C49-sd"}
CHECKS = {"U1": 6.56, "V-re": 4.58}                 # P21's and V7's printed pooled E, within 0.05
L4, L0 = LV8.index(4), LV8.index(0)


def arrays(rs: list, seeds) -> dict:
    """{list body: array (deals, 7 levels, 4)}: score then (s - 0.5) on each ending; only deals full at every level, no null ending."""
    g = {}
    for x in rs:
        if x["seed"] in seeds:
            g.setdefault(x["b"], {}).setdefault((x["seed"], x["o"], x["d"]), {})[x["k"]] = x
    out = {}
    for b, dl in g.items():
        ks = sorted(k for k, d in dl.items() if all(q in d and d[q]["ending"] in ENDS for q in LV8))
        out[b] = np.array([[[d[q]["s"]] + [(d[q]["s"] - 0.5) * (d[q]["ending"] == e) for e in ENDS] for q in LV8]
                           for k in ks for d in [dl[k]]])
    return out


def stats(A: dict, idx=None) -> np.ndarray:
    """One draw's (E, E_noDO, M4-M0, three term contrasts) as the mean over the lists; idx resamples each list's deals."""
    v = []
    for b, a in A.items():
        m = (a if idx is None else a[idx[b]]).mean(0)             # (7 levels, 4)
        mno = 0.5 + m[:, 1] + m[:, 2]
        v.append([vertex_on(LV8, dict(zip(LV8, m[:, 0])))[0], vertex_on(LV8, dict(zip(LV8, mno)))[0], m[L4, 0] - m[L0, 0],
                  *(m[L4, 1:] - m[L0, 1:])])
    return np.mean(v, 0)


def pilot_lines(name: str, seeds_sets: dict, rs: list, rng) -> tuple:
    """The readout lines of one pilot per seed set, and {set: (diff, SE, shares)} for the bands."""
    L, res = [], {}
    cu = cells(rs)
    for lab, sd in seeds_sets.items():
        A = arrays(rs, sd)
        n = sum(len(a) for a in A.values())
        pt = stats(A)
        B = np.array([stats(A, {b: rng.integers(len(a), size=len(a)) for b, a in A.items()}) for _ in range(BOOT)])
        d = B[:, 0] - B[:, 1]
        se = float(d.std(ddof=1))
        ci = lambda i: "95%% %+.2f to %+.2f" % tuple(np.percentile(B[:, i], [2.5, 97.5]))
        sh = (pt[3:] / pt[2]) if pt[2] else np.full(3, np.nan)
        res[lab] = (pt[0] - pt[1], se, sh)
        L.append(f"{name} {lab} ({n} deals): E {pt[0]:+.2f} ({ci(0)}) | E_noDO {pt[1]:+.2f} ({ci(1)}) | E - E_noDO {pt[0] - pt[1]:+.2f} (SE {se:.2f}) "
                 f"| M(+4)-M(0) {pt[2]:+.4f} (SE {B[:, 2].std(ddof=1):.4f}) | by ending: "
                 + "; ".join(f"{e} {pt[3 + i]:+.4f} (SE {B[:, 3 + i].std(ddof=1):.4f}, share {sh[i]:+.2f})" for i, e in enumerate(ENDS)))
        g = [x for x in rs if x["seed"] in sd and x["ending"] in ENDS]
        sh_l, sc_l = [], []
        for k in LV8:
            gk = [x for x in g if x["k"] == k]
            sh_l.append(f"{k:+d}: " + " ".join(f"{e} {sum(x['ending'] == e for x in gk) / len(gk):.3f}" for e in ENDS))
            sc_l.append(f"{k:+d}: " + " ".join(f"{e} {np.mean([x['s'] for x in gk if x['ending'] == e]):.3f}" for e in ENDS))
        L.append(f"{name} {lab} beside (descriptive, conditioning on the ending selects on an outcome) ending shares by level: " + "; ".join(sh_l))
        L.append(f"{name} {lab} beside: judged list's score within each ending by level: " + "; ".join(sc_l))
    return L, res


def band(res: dict) -> str:
    """R-length / R-price / between for one pilot's per-seed results, read on both seeds (signed shares)."""
    ok = lambda f: all(f(res[s]) for s in ("s1", "s2"))
    if ok(lambda r: r[0] > 2 * r[1] + AA and r[2][2] >= 0.5):
        return "R-length (E - E_noDO above 2 SE + 0.56 and the deck-out term's signed share >= 0.5, both seeds)"
    if ok(lambda r: r[0] <= 2 * r[1] + AA and r[2][0] + r[2][1] >= 0.5):
        return "R-price (E - E_noDO within 2 SE + 0.56, Prize + no-Pokemon terms' signed share >= 0.5, both seeds)"
    return "between, no claim"


def main(argv=None) -> None:
    """Reader check, then the split per pilot; writes runs/S3/result.txt (or --out for --pilots, with no band)."""
    import argparse
    from rl.outcome_head import emit
    ap = argparse.ArgumentParser()
    ap.add_argument("--pilots", nargs="+", help="NAME=FOLDER of V7-format cells (s1.json, s2.json)")
    ap.add_argument("--check", nargs="*", default=[], help="NAME=E: the printed pooled E the reader must reproduce within 0.05")
    ap.add_argument("--out", help="the result file (with --pilots)")
    a = ap.parse_args(argv)
    pilots = {k: ROOT / v for k, v in (x.split("=", 1) for x in a.pilots)} if a.pilots else PILOTS
    checks = {k: float(v) for k, v in (x.split("=", 1) for x in a.check)} if a.pilots else CHECKS
    out_path = ROOT / a.out if a.out else ROOT / "runs/S3/result.txt"
    rng = np.random.default_rng(0)
    data = {n: rows(p) for n, p in pilots.items()}
    L = ["S3 (no games): the untimed E split by how the stored games ended; E_noDO is a descriptive rescoring (deck-outs scored as "
         "draws), not the counterfactual game without deck-outs"]
    miss = False
    for n, want in checks.items():
        e = paired(cells(data[n]), cells(data[n]))[0]
        L.append(f"S3 reader check {n}: V7's reader on M(k) pooled E {e:+.2f} against printed {want:+.2f}: "
                 + ("ok" if abs(e - want) <= 0.05 else "MISSES by more than 0.05"))
        miss |= abs(e - want) > 0.05
    if miss:
        emit(L + ["S3: reader check missed; no split printed"], out_path)
        return
    sets = {"s1": (1,), "s2": (2,), "pooled": SEEDS}
    for n, rs in data.items():
        k = sum(x["ending"] not in ENDS for x in rs)
        L.append(f"{n}: games with a null ending (cut at MAX_STEPS) {k} of {len(rs)} ({k / len(rs):.4f}); their deals leave the split"
                 + ("; STOP RULE: over 1%" if k > 0.01 * len(rs) else ""))
        out, res = pilot_lines(n, sets, rs, rng)
        L += out
        if n in checks and not a.pilots:
            tag = "" if n == "U1" else " (beside, no claim from it alone)"
            L.append(f"{n} band{tag}: {band(res)}; A/A allowance {AA}")
    emit(L, out_path)


if __name__ == "__main__":
    main()

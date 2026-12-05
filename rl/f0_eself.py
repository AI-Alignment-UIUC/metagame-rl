"""Plan row F0, check 1 (design §F.3): E_self, the bench list's Energy price against its own copies, with S3's split by ending.

Cells come from rl/energy_bench.py's mirror form (D8g's `--opponent self`): Haymaker (V7's body 0) at -4 ... +8 basic Energy against the list
itself, the pilot on both seats, untimed, every level on the same deals (V7's deals of body 0: 23 field slots x 18 = 414 a level; in the mirror the
slot only sets the deal). Level 0 against itself is 0.5 by construction (not played), so M(0) = 0.5 and every term of the split is 0 there. E is
fitted as V7's reader fits it (rl/energy_bench.py vertex_on over the 7 levels, clamped to -4 ... +8); E_noDO on deck-outs scored as draws (a
descriptive rescoring, not the game without deck-outs). Deals with a cut game (no ending) at any level leave the fit and are counted.

  .venv/Scripts/python -m rl.energy_bench --run --seed S --bodies 0 --fields lists --levels=-4,-2,0,2,4,6,8 --deals 18 --clock 0 --opponent self \
      --pilot CKPT --out-dir runs/F0/eself/PILOT --workers W              (the cells, S = 1 and 2)
  .venv/Scripts/python -m rl.f0_eself                                    the readout (runs/F0/result_eself.txt)
"""
import json
from pathlib import Path

import numpy as np

from rl.energy_bench import vertex_on
from rl.outcome_head import emit

ROOT = Path(__file__).resolve().parent.parent
F0 = ROOT / "runs/F0/eself"
LV = (-4, -2, 0, 2, 4, 6, 8)
PLAYED = tuple(k for k in LV if k)
ENDS = ("prizes", "no-pokemon", "deck-out")
BOOT = 1000


def deals(results: list) -> tuple:
    """(array deals x 6 played levels x 4: score, then (s - 0.5) per ending; cut deals): only deals with every played level and an ending at each."""
    by = {}
    for r in results:
        by.setdefault((r["o"], r["d"]), {})[r["k"]] = r
    full = [v for v in by.values() if all(k in v for k in PLAYED)]
    ok = [v for v in full if all(v[k]["ending"] in ENDS for k in PLAYED)]
    A = np.array([[[v[k]["s"]] + [(v[k]["s"] - 0.5) * (v[k]["ending"] == e) for e in ENDS] for k in PLAYED] for v in ok])
    return A, len(full) - len(ok)


def fit(m: np.ndarray) -> tuple:
    """(E, E_noDO, M(+4) - M(0), the three terms at +4) from the per-level means (6 played levels x 4), M(0) = 0.5 and every term 0 there."""
    full = lambda col: dict(zip(LV, [0.5 if k == 0 else col[PLAYED.index(k)] for k in LV]))
    e = vertex_on(LV, full(m[:, 0]))[0]
    e_no = vertex_on(LV, full(0.5 + m[:, 1] + m[:, 2]))[0]
    j = PLAYED.index(4)
    return e, e_no, m[j, 0] - 0.5, m[j, 1:]


def lines(pilot: str, sets: dict) -> list:
    """One pilot's readout per seed set: E and E_noDO with 95% intervals, their difference, the +4 contrast and its split by ending."""
    L = []
    rng = np.random.default_rng(0)
    for lab, A in sets.items():
        if not len(A):
            L.append(f"{pilot} {lab}: no full deals")
            continue
        pt = fit(A.mean(0))
        B = [fit(A[rng.integers(len(A), size=len(A))].mean(0)) for _ in range(BOOT)]
        ci = lambda i: "95%% %+.2f to %+.2f" % tuple(np.percentile([b[i] for b in B], [2.5, 97.5]))
        d = np.array([b[0] - b[1] for b in B])
        sh = pt[3] / pt[2] if pt[2] else np.full(3, np.nan)
        L.append(f"{pilot} {lab} ({len(A)} deals): E_self {pt[0]:+.2f} ({ci(0)}) | E_noDO {pt[1]:+.2f} ({ci(1)}) | E - E_noDO {pt[0] - pt[1]:+.2f} (SE {d.std(ddof=1):.2f}) "
                 f"| M(+4)-M(0) {pt[2]:+.4f} (SE {np.std([b[2] for b in B], ddof=1):.4f}) | by ending: "
                 + "; ".join(f"{e} {pt[3][i]:+.4f} (share {sh[i]:+.2f})" for i, e in enumerate(ENDS)))
        L.append(f"{pilot} {lab} beside: mean score by level (0 is 0.5 by construction): "
                 + ", ".join(f"{k:+d} {A[:, PLAYED.index(k), 0].mean():.4f}" for k in PLAYED))
    return L


def read() -> list:
    """The E_self readout for every pilot with cells."""
    L = ["F0 check 1, E_self: Haymaker (V7's body 0) at -4 ... +8 basic Energy against its own list, the pilot on both seats, untimed, the spec's payoff, "
         "every level on the same 414 deals a seed (V7's deals of body 0); M(0) = 0.5 by construction; E fitted as V7's reader; E_noDO scores deck-outs as "
         "draws (a descriptive rescoring); intervals bootstrap over deals (1000 draws)"]
    for p in sorted(F0.glob("*")) if F0.exists() else []:
        sets, cut = {}, 0
        for s in (1, 2):
            f = p / f"s{s}.json"
            if f.exists():
                sets[f"s{s}"], c = deals(json.loads(f.read_text(encoding="utf-8"))["results"])
                cut += c
        if not sets:
            continue
        if len(sets) == 2:
            sets["pooled"] = np.concatenate([sets["s1"], sets["s2"]])
        L.append(f"{p.name}: deals with a cut game, left out: {cut}")
        L += lines(p.name, sets)
    return L


if __name__ == "__main__":
    emit(read(), ROOT / "runs/F0/result_eself.txt")

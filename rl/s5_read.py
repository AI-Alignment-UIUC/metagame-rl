"""Plan row S5 (stored games, no new games; A242's RESEARCH CALL): is Haymaker's Energy appetite armour against Energy removal, or a
Prize-race price?

Reads V7's untimed cells (runs/V7/U/<pilot>/s1, s2: Haymaker, V7's body 0, at -4 ... +8 basic Energy against each of the 23 other lists,
greedy on both seats, deal seeds 9401 and 9402, 18 deals an opponent) and F0's mirror cells on the same (seed, opponent slot, deal) keys
(runs/F0/eself/<pilot>). The varied setting is the opponent's Energy-removal count (Energy Removal + Super Energy Removal in its list,
runs/D8/spec.json). Per deal the +4 contrast is c = s(+4) - s(0) (s the body's score: win 1, draw 0.5, loss 0, a deck-out win a win).
(a) c regressed on the opponent's count over deals (OLS, so each opponent weighs by its deals): the intercept (c against an opponent that
removes none) and the slope per card; (b) the same within the Wigglytuff lists only; (c) c split by ending, exactly:
c = sum over endings e of [(s4 - 0.5) 1(end4 = e) - (s0 - 0.5) 1(end0 = e)], in the 0 group and the 3+ group; (d) beside: Haymaker's E in
the field (V7's fit, rl/energy_bench.py vertex_on over the 7 levels) and the mirror's E_self (rl/f0_eself.py's fit), paired by deal.
SEs bootstrap two-stage, opponents then deals within them (1,000 draws; the auditor's change 1, A242 note 2), and the
regression also prints the within-opponent SE; the bands read the two-stage SEs. Deals with a cut game (no ending) at any level are left out and counted.

  .venv/Scripts/python -m rl.s5_read            writes runs/S5/result.txt
"""
import json
from pathlib import Path

import numpy as np

from rl.energy_bench import vertex_on
from rl.outcome_head import emit

ROOT = Path(__file__).resolve().parent.parent
LV = (-4, -2, 0, 2, 4, 6, 8)
ENDS = ("prizes", "no-pokemon", "deck-out")
PILOTS = ("V-re", "A150")                              # V-re banded; A150 beside
BOOT = 1000
MIRROR_C4 = 0.0870                                     # F0's pooled V-re M(+4) - M(0) in the mirror (runs/F0/result_eself.txt)


def removal(cards: list) -> int:
    """Energy Removal + Super Energy Removal copies in a list."""
    return sum(c.startswith("Energy Removal") or c.startswith("Super Energy Removal") for c in cards)


def deals(files: list, mirror: bool) -> tuple:
    """({(seed, o, d): {k: row}} for body 0's full deals, deals left out for a cut game). In the mirror level 0 is not played (0.5)."""
    by, cut = {}, 0
    for f in files:
        c = json.loads(f.read_text(encoding="utf-8"))
        for r in c["results"]:
            if r["b"] == 0 and r["f"] == "lists":
                by.setdefault((c["game_seed"], r["o"], r["d"]), {})[r["k"]] = r
    need = [k for k in LV if not (mirror and k == 0)]
    out = {}
    for key, v in by.items():
        if not all(k in v for k in need):
            continue
        if not all(v[k]["ending"] in ENDS for k in need):
            cut += 1
            continue
        out[key] = v
    return out, cut


def contrast(v: dict, mirror: bool = False) -> np.ndarray:
    """[c, then c's term per ending] for one deal."""
    s4, e4 = v[4]["s"], v[4]["ending"]
    s0, e0 = (0.5, None) if mirror else (v[0]["s"], v[0]["ending"])
    return np.array([s4 - s0] + [(s4 - 0.5) * (e4 == e) - (s0 - 0.5) * (e0 == e) for e in ENDS])


def ols(x: np.ndarray, y: np.ndarray) -> tuple:
    """(intercept, slope) of y on x."""
    X = np.column_stack([np.ones_like(x), x])
    b = np.linalg.lstsq(X, y, rcond=None)[0]
    return float(b[0]), float(b[1])


def boot_idx(groups: np.ndarray, rng) -> np.ndarray:
    """Indices resampled with replacement within each group (opponent): the within-opponent bootstrap."""
    return np.concatenate([rng.choice(np.flatnonzero(groups == g), size=int((groups == g).sum())) for g in np.unique(groups)])


def boot2_idx(groups: np.ndarray, rng) -> np.ndarray:
    """Two-stage bootstrap (the auditor's change 1, A242 note 2): opponents resampled with replacement, then deals within each drawn
    opponent. The opponent's count is observed, not set, so this SE carries the between-opponent spread and the bands read it."""
    u = np.unique(groups)
    return np.concatenate([rng.choice(np.flatnonzero(groups == o), size=int((groups == o).sum())) for o in rng.choice(u, size=len(u))])


def nanse(v) -> float:
    """SD of the finite bootstrap draws (a draw can lack a group)."""
    v = np.asarray(v, float)
    return float(np.std(v[np.isfinite(v)], ddof=1))


def gmean(y: np.ndarray, sel: np.ndarray) -> float:
    return float(y[sel].mean()) if sel.any() else np.nan


def e_fit(S: np.ndarray, mirror: bool) -> float:
    """E from a deals x 7 score matrix (level 0's column is 0.5 in the mirror)."""
    m = S.mean(0)
    return vertex_on(LV, dict(zip(LV, [0.5 if (mirror and k == 0) else m[i] for i, k in enumerate(LV)])))[0]


def pilot_lines(pilot: str, spec: dict, banded: bool) -> list:
    L = []
    lists = spec["lists"]
    er = {o: removal(lists[o]["cards"]) for o in spec["bodies"][0]["fields"]["lists"]}
    wig = {o for o in er if "Wigglytuff" in lists[o]["name"]}
    F, cut = deals(sorted((ROOT / "runs/V7/U" / pilot).glob("s*.json")), False)
    M, cut_m = deals(sorted((ROOT / "runs/F0/eself" / pilot).glob("s*.json")), True)
    if not F:
        return [f"{pilot}: no field cells"]
    keys = sorted(F)
    g = np.array([k[1] for k in keys])
    x = np.array([er[k[1]] for k in keys], float)
    C = np.array([contrast(F[k]) for k in keys])
    rng = np.random.default_rng(0)
    B1 = [boot_idx(g, rng) for _ in range(BOOT)]                # within opponents
    B2 = [boot2_idx(g, rng) for _ in range(BOOT)]               # two-stage: the bands read this one
    L.append(f"{pilot}: field deals {len(keys)} (left out for a cut game {cut}); opponents {len(set(g))}; "
             f"Energy-removal count by opponent: " + ", ".join(f"{o}:{er[o]}" for o in sorted(er)))
    # (a) the regression, both SEs
    a0, a1 = ols(x, C[:, 0])
    s1 = np.array([ols(x[i], C[i, 0]) for i in B1])
    s2 = np.array([ols(x[i], C[i, 0]) if len(set(x[i])) > 1 else (np.nan, np.nan) for i in B2])
    w0s, w1s = s1.std(0, ddof=1)
    se0, se1 = nanse(s2[:, 0]), nanse(s2[:, 1])
    L.append(f"{pilot} (a) +4 contrast on the opponent's Energy-removal count ({len(keys)} deals): intercept {a0:+.4f} (two-stage SE {se0:.4f}; "
             f"within-opponent SE {w0s:.4f}) | slope per card {a1:+.4f} (two-stage SE {se1:.4f}; within-opponent SE {w1s:.4f}) | mean c {C[:, 0].mean():+.4f}")
    for lab, sel in (("0", x == 0), ("3-4", (x >= 3) & (x <= 4)), ("5-8", x >= 5)):
        if sel.any():
            L.append(f"{pilot} (a) group {lab} ({len(set(g[sel]))} opponents, {int(sel.sum())} deals): mean c {C[sel, 0].mean():+.4f} "
                     f"(two-stage SE {nanse([gmean(C[i, 0], sel[i]) for i in B2]):.4f}; within SE {nanse([gmean(C[i, 0], sel[i]) for i in B1]):.4f})")
    # (b) Wigglytuff only, two-stage among its opponents
    w = np.array([o in wig for o in g])
    if w.any():
        xw, cw, gw = x[w], C[w, 0], g[w]
        w0, w1 = ols(xw, cw)
        z, t = xw == 0, xw >= 3
        wb, db = [], []
        for _ in range(BOOT):
            i = boot2_idx(gw, rng)
            wb.append(ols(xw[i], cw[i]) if len(set(xw[i])) > 1 else (np.nan, np.nan))
            db.append(gmean(cw[i], z[i]) - gmean(cw[i], t[i]))
        wb = np.array(wb)
        L.append(f"{pilot} (b) Wigglytuff lists only ({len(set(gw))} opponents, {int(w.sum())} deals; two-stage SEs): intercept {w0:+.4f} "
                 f"(SE {nanse(wb[:, 0]):.4f}) | slope per card {w1:+.4f} (SE {nanse(wb[:, 1]):.4f}) | mean c at 0 {cw[z].mean():+.4f}, at 3-6 "
                 f"{cw[t].mean():+.4f}, 0 minus 3-6 {cw[z].mean() - cw[t].mean():+.4f} (SE {nanse(db):.4f})")
    # (c) the split by ending
    for lab, sel in (("0", x == 0), ("3+", x >= 3)):
        m = C[sel].mean(0)
        L.append(f"{pilot} (c) group {lab}: c {m[0]:+.4f} = " + " + ".join(f"{e} {m[1 + i]:+.4f}" for i, e in enumerate(ENDS))
                 + " | shares " + ", ".join(f"{e} {m[1 + i] / m[0]:+.2f}" if m[0] else f"{e} nan" for i, e in enumerate(ENDS)))
    # (d) E in the field and the mirror's E_self, paired by deal (two-stage)
    S = np.array([[F[k][lv]["s"] for lv in LV] for k in keys])
    eF = e_fit(S, False)
    eFb = [e_fit(S[i], False) for i in B2]
    pk = [k for k in keys if k in M]
    line = f"{pilot} (d) beside: E in the field {eF:+.2f} (95% {np.percentile(eFb, 2.5):+.2f} to {np.percentile(eFb, 97.5):+.2f}, two-stage)"
    if pk:
        Sp = np.array([[F[k][lv]["s"] for lv in LV] for k in pk])
        Sm = np.array([[0.5 if lv == 0 else M[k][lv]["s"] for lv in LV] for k in pk])
        gp = np.array([k[1] for k in pk])
        dd = []
        for _ in range(BOOT):
            i = boot2_idx(gp, rng)
            dd.append(e_fit(Sp[i], False) - e_fit(Sm[i], True))
        line += (f" | mirror E_self on the {len(pk)} paired deals {e_fit(Sm, True):+.2f} (mirror deals left out for a cut game {cut_m}) | "
                 f"field minus mirror {e_fit(Sp, False) - e_fit(Sm, True):+.2f} (SE {np.std(dd, ddof=1):.2f}) | mirror c "
                 f"{np.mean([contrast(M[k], True)[0] for k in pk]):+.4f}")
    L.append(line)
    for lab, sel in (("0", x == 0), ("3+", x >= 3), ("all", x >= 0)):
        L.append(f"{pilot} (d) beside: group {lab} mean score by level: " + ", ".join(f"{lv:+d} {S[sel, i].mean():.4f}" for i, lv in enumerate(LV)))
    if banded:
        up = a1 > 2 * se1
        i_pos = a0 > 2 * se0
        i_low = abs(a0) <= 2 * se0 or a0 < MIRROR_C4 / 2
        if up and i_pos:
            band = "R-both (slope and intercept each above 0 by 2 SE)"
        elif up and i_low:
            band = "R-armour (slope above 0 by 2 SE; intercept within 2 SE of 0 or below 0.0435)"
        elif i_pos and not up:
            band = "R-race-price (intercept above 0 by 2 SE; slope not above 0 by 2 SE)"
        else:
            band = "between"
        L.append(f"S5 band ({pilot}, on the two-stage SEs): {band} | intercept {a0:+.4f} (2 SE {2 * se0:.4f}), slope {a1:+.4f} (2 SE {2 * se1:.4f})")
    return L


def read() -> list:
    spec = json.loads((ROOT / "runs/D8/spec.json").read_text(encoding="utf-8"))
    b0 = spec["bodies"][0]
    L = [f"S5: {b0['name']} (V7's body 0, {removal(b0['cards'])} Energy removal) against its 23-list field, untimed, greedy, the spec's payoff, "
         f"V7's stored cells (deal seeds 9401, 9402); the +4 contrast against the opponent's Energy-removal count; V-re banded, A150 beside"]
    for p in PILOTS:
        L += pilot_lines(p, spec, p == "V-re")
    return L


if __name__ == "__main__":
    out = ROOT / "runs/S5"
    out.mkdir(parents=True, exist_ok=True)
    emit(read(), out / "result.txt")

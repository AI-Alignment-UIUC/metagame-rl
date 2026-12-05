"""Plan row D8q (research about 20:32 CT 12-04 after S2; approved with one change, the auditor's A237 note 20:33 CT): does a judge that knows
the lists' decks and looks two turns ahead price them near their count untimed? H2-V: V-re (runs/P17/Vre/checkpoint.pt, 474,000 games) with
D8p's horizon-2 full-width search (k 64, 4 CRN re-deals, leaf 'minus', no head) on both seats, maxSteps 150; at horizon 2 the leaf reads
V-re's own value (env/agents.js 404, 454-456), so its paid-0 deck-out payoff brings no sign bias. G-V: V-re greedy on the same deals, the
concurrent control. Beside, no band: H1-V, V-re at horizon 1 (maxSteps 40, D8o's), whose minus leaf leans toward stalling under V-re's paid-0
payoff (charter fact 12, #1532). D8p's bench: D8d's 4 lists in their field, deal seed 9701, untimed, levels 0 and +4 at 8 deals a field deck,
-4 at the first 4 (the auditor's change), P29's koTrace at level 0. Band on the fitted E per arm (the auditor's change). V-re is a diagnostic
judge and seeds nothing (charter section 1). Evaluation only.

  .venv/Scripts/python -m rl.d8q_bench --run --horizon 2 --max-steps 150 <rl.energy_bench --run arguments>   (searched arms; d8p_bench's run)
  .venv/Scripts/python -m rl.d8q_bench --check [<cell file>]   the smoke cell: no errors, capped at most 1%, horizon-2 leaves on the searcher's own decision
  .venv/Scripts/python -m rl.d8q_bench --cap <cell file>       a stage's capped search lines over 1%: exit 1
  .venv/Scripts/python -m rl.d8q_bench --read
"""
import json
import math
import sys
from pathlib import Path

import numpy as np

from rl.d8p_bench import cells, mse, pair, rows, search_stats
from rl.outcome_head import emit

ROOT = Path(__file__).resolve().parent.parent
D8Q = ROOT / "runs/D8q"
ARMS = ("H2", "G", "H1")
NAME = {"H2": "H2-V", "G": "G-V", "H1": "H1-V"}
PAIRS = ((0, 4), (0, -4))
LAB = {(0, 4): "+4 minus 0", (0, -4): "-4 minus 0"}
LV3 = (-4, 0, 4)
MARGIN = 0.56                                   # the auditor's margin on E (A237 note, 20:33 CT)
U1_D8P = "U1's D8p arms on the same deals (#1541): +4 minus 0 G +0.0645, H1 +0.0815, H2 +0.0476; E clamped to +4: G +2.95, H1 +3.25, H2 +2.21"


def files(arm: str) -> list:
    return sorted((D8Q / arm).glob("*.json"))


def check(path: str = None) -> int:
    f = Path(path) if path else D8Q / "check" / "H2.json"
    c = json.loads(f.read_text(encoding="utf-8"))
    ss = c.get("search_stats", {})
    lines, cap, le = ss.get("lines", 0), ss.get("capped", 0), ss.get("lineErrors", 0)
    own, oth = ss.get("leafOwn", 0), ss.get("leafOther", 0)
    errs = sum(x["error"] for x in c["results"])
    own_share = own / max(own + oth, 1)
    ok = errs == 0 and le == 0 and lines > 0 and cap <= 0.01 * lines and own_share >= 0.95
    print(f"D8q pipeline check ({f.name}, V-re at horizon 2): {len(c['results'])} games, {errs} errors, search lines {lines}, line errors {le}, capped {cap} "
          f"({cap / max(lines, 1):.4f}), leaves on the searcher's own decision {own} of {own + oth} ({own_share:.4f}): {'passed' if ok else 'FAILED'}", flush=True)
    return 0 if ok else 1


def cap(path: str) -> int:
    ss = json.loads(Path(path).read_text(encoding="utf-8")).get("search_stats", {})
    lines, c, le = ss.get("lines", 0), ss.get("capped", 0), ss.get("lineErrors", 0)
    over = lines > 0 and (c > 0.01 * lines or le > 0.005 * lines)
    print(f"D8q {Path(path).parent.name}/{Path(path).name}: capped search lines {c} of {lines} ({c / max(lines, 1):.4f}), line errors {le}"
          + (": STOP RULE: capped over 1% or line errors over 0.5%" if over else ""), flush=True)
    return 1 if over else 0


def vertex(means: dict, hi: float) -> float:
    """The quadratic's vertex over -4, 0, +4, its peak clamped to -4..hi (hi 8: D8o's clamp, extrapolating past +4; hi 4: D8p's)."""
    x = np.array(LV3, float)
    y = np.array([means[k] for k in LV3])
    a2, a1, _ = np.polyfit(x, y, 2)
    if a2 < 0:
        return float(min(max(-a1 / (2 * a2), -4.0), hi))
    return hi if y[-1] >= y[0] else -4.0


def e_fit(C: dict, hi: float):
    """E per arm on the deals with all three levels in every arm, each list's vertex averaged over the lists; a deal-clustered bootstrap
    with the same draws for every arm (paired)."""
    keys = None
    for c in C.values():
        k = {x for x, v in c.items() if all(q in v for q in LV3)}
        keys = k if keys is None else keys & k
    keys = sorted(keys or [])
    bodies = sorted({k[0] for k in keys})
    if len(keys) < 40 or len(bodies) < 4:
        return None, len(keys)
    byb = {b: [k for k in keys if k[0] == b] for b in bodies}
    rng = np.random.default_rng(0)
    idx = {b: [rng.integers(len(v), size=len(v)) for _ in range(1000)] for b, v in byb.items()}

    def E(c, boot=None):
        vs = []
        for b, ks in byb.items():
            M = np.array([[c[k][q] for q in LV3] for k in ks])
            vs.append(vertex(dict(zip(LV3, (M if boot is None else M[idx[b][boot]]).mean(0))), hi))
        return float(np.mean(vs))
    est = {a: E(c) for a, c in C.items()}
    bs = {a: np.array([E(c, i) for i in range(1000)]) for a, c in C.items()}
    return (est, bs), len(keys)


def read() -> list:
    from rl import p29_bench
    L = [f"D8q: V-re (runs/P17/Vre/checkpoint.pt) searched at horizon 2 (H2-V, maxSteps 150) against V-re greedy (G-V) on the same deals; H1-V (horizon "
         f"1, maxSteps 40) beside, no band; D8d's 4 lists at -4 (the first 4 deals), 0 and +4 (8 deals a field deck) in their field, deal seed 9701, "
         f"untimed; leaf 'minus', no head; continuations greedy V-re"]
    ss = search_stats(files("H2"))
    if ss:
        L.append(f"H2-V search: lines {ss.get('lines', 0)}, capped {ss.get('capped', 0)} ({ss.get('capped', 0) / max(ss.get('lines', 1), 1):.4f}), line errors "
                 f"{ss.get('lineErrors', 0)}, leaves on the searcher's own decision {ss.get('leafOwn', 0)} of {ss.get('leafOwn', 0) + ss.get('leafOther', 0)}")
    C = {a: cells(rows(files(a))) for a in ARMS}
    R = {}
    for a, b in PAIRS:
        parts = []
        for arm in ARMS:
            R[(arm, a, b)] = mse(pair(C[arm], a, b).values())
            m = R[(arm, a, b)]
            parts.append(f"{NAME[arm]} {m[0]:+.4f} (SE {m[1]:.4f}; {m[2]} deals)")
        p2, pg = pair(C["H2"], a, b), pair(C["G"], a, b)
        R[("H2-G", a, b)] = mse([p2[k] - pg[k] for k in p2 if k in pg])
        m = R[("H2-G", a, b)]
        L.append(f"{LAB[(a, b)]}: " + " | ".join(parts) + f" | H2-V minus G-V {m[0]:+.4f} (SE {m[1]:.4f}; {m[2]} deals)")
    for arm in ARMS:
        rs = [x for x in rows(files(arm)) if x["k"] == 0 and not x["error"] and x.get("w") != -1 and x.get("koTrace") is not None]
        if not rs:
            L.append(f"{NAME[arm]} level 0: no koTrace rows")
            continue
        m = p29_bench.summary(rs, True)
        t = np.array([x["t"] for x in rs if x.get("t") is not None], float)
        do = sum(x["ending"] == "deck-out" for x in rs) / len(rs)
        L.append(f"{NAME[arm]} level 0 ({len(rs)} games): known conversion {p29_bench.fmt(m['conv'])} | first known knockout taken, turn {m['first_taken'][0]:.1f} "
                 f"(SE {m['first_taken'][1]:.1f}) | game turns mean {t.mean():.1f} | ending by Prizes {p29_bench.fmt(m['by_prizes'])}, by deck-out {do:.3f}")
    for arm in ("H2", "H1"):
        s = search_stats(files(arm))
        if s:
            L.append(f"{NAME[arm]} capped search lines {s.get('capped', 0)} of {s.get('lines', 0)} ({s.get('capped', 0) / max(s.get('lines', 1), 1):.4f})")
    L.append("Beside: " + U1_D8P)
    fits = {}
    show = lambda v, hi: "+4 or more" if hi == 4.0 and v >= 3.99 else f"{v:+.2f}"     # V7's form for a clamped E
    for hi, what in ((4.0, "clamped to -4..+4 as D8p's; the band's (the auditor, 20:39 CT)"), (8.0, "the vertex let run to +8, past +4 extrapolated from three levels; beside")):
        f, n = e_fit({a: C[a] for a in ("H2", "G")}, hi)          # the band's arms only; H1-V, beside, fitted on its own below
        if f is None:
            L.append(f"E ({what}): not read ({n} deals with all three levels in H2-V and G-V)")
            continue
        est, bs = f
        fits[hi] = f
        L.append(f"E ({what}; {n} deals): " + " | ".join(
            f"{NAME[a]} {show(est[a], hi)} (95% {np.percentile(bs[a], 2.5):+.2f} to {np.percentile(bs[a], 97.5):+.2f})" for a in ("H2", "G"))
            + f" | E H2-V minus G-V {est['H2'] - est['G']:+.2f} (SE {float(np.std(bs['H2'] - bs['G'], ddof=1)):.2f}, paired by deal)")
        f1, n1 = e_fit(C, hi)                                       # beside: all three arms on their common deals, once H1-V has them
        if f1 is not None:
            e1, b1 = f1
            L.append(f"E beside ({what}; all three arms, {n1} deals): H1-V {show(e1['H1'], hi)} (95% {np.percentile(b1['H1'], 2.5):+.2f} to "
                     f"{np.percentile(b1['H1'], 97.5):+.2f})")
    if 4.0 not in fits:
        L.append("D8q band: not read (all three levels needed in H2-V and G-V)")
        return L
    est, bs = fits[4.0]
    d, dse = est["H2"] - est["G"], float(np.std(bs["H2"] - bs["G"], ddof=1))
    lo = float(np.percentile(bs["H2"], 2.5))
    near = -d > 2 * dse + MARGIN and lo <= 2.0
    high = lo > 2.0 and abs(d) <= 2 * dse + MARGIN
    band = ("no claim: both hold" if near and high else
            "R-familiar-depth-near: a judge that knows the decks and looks two turns ahead prices the lists near their count untimed" if near else
            "R-familiar-depth-high: even familiar and two turns deep, the judge wants more Energy untimed" if high else "between, no claim")
    L.append(f"D8q band (the auditor's, on E clamped to -4..+4; one seed: a lead): {band} | E H2-V minus G-V {d:+.2f} (2 SE plus {MARGIN} = "
             f"{2 * dse + MARGIN:.2f}) | E H2-V's 95% interval low end {lo:+.2f} (against +2)")
    h2p, h2pse, _ = R[("H2", 0, 4)]
    cd, cdse, _ = R[("H2-G", 0, 4)]
    if not (math.isnan(h2pse) or math.isnan(cdse)):
        cn = not h2p > 2 * h2pse and cd < -2 * cdse
        ch = h2p > 2 * h2pse
        cb = ("no claim: both hold" if cn and ch else "R-familiar-depth-near" if cn else "R-familiar-depth-high" if ch else "between")
        L.append(f"D8q contrasts as written, beside: {cb} | H2-V +4 minus 0 {h2p:+.4f} (2 SE {2 * h2pse:.4f}) | H2-V minus G-V on it {cd:+.4f} (2 SE {2 * cdse:.4f})")
    return L


def main(argv=None) -> None:
    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] == ["--run"]:
        from rl import d8p_bench
        d8p_bench.run(argv)                     # energy_bench wants its own --run
    elif argv[:1] == ["--check"]:
        sys.exit(check(argv[1] if len(argv) > 1 else None))
    elif argv[:1] == ["--cap"]:
        sys.exit(cap(argv[1]))
    elif argv[:1] == ["--read"]:
        emit(read(), D8Q / "result.txt")
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()

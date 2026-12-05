"""Plan row D8p (research after P31, #1533): does looking two game turns ahead over U1's own value price the lists nearer their count on
the spec's untimed game, where one turn did not (D8o, R-search-high)? H2: U1 (runs/P21/U1/model_st3.pt) with D8o's full-width search
(k 64, 4 CRN re-deals, leaf 'minus') at horizon 2 on both seats; at horizon 2 the first decision once the line has advanced two game turns
is the searcher's own, so the leaf reads its own value (env/agents.js 404, 454-456). H1: D8o's searched arm on the same deals (#1523);
G: D8o's greedy arm, beside. D8o's bench: D8d's 4 lists at 0 and +4 at D8o's full 8 deals a field deck, -4 at the first 4 (beside), deal seed 9701 (the auditor's A237 note, 18:00 CT).
Level 0 also carries P29's koTrace (H1 and G read from P29's own cells on the same deals). Evaluation only.

  .venv/Scripts/python -m rl.d8p_bench --run --horizon 2 --max-steps 150 <rl.energy_bench --run arguments>
  .venv/Scripts/python -m rl.d8p_bench --check [<cell file>]     the leaf and line-cap check on a smoke cell (exit 1 on a fault)
  .venv/Scripts/python -m rl.d8p_bench --cap <cell file>         a stage's capped search lines over 1%: exit 1
  .venv/Scripts/python -m rl.d8p_bench --read
"""
import json
import math
import sys
from pathlib import Path

import numpy as np

from rl.outcome_head import emit

ROOT = Path(__file__).resolve().parent.parent
D8P, D8O, P29 = ROOT / "runs/D8p", ROOT / "runs/D8o", ROOT / "runs/P29"
DEALS = 8                                       # D8o's 8 deals a field deck (level -4 runs the first 4 only; pairs use shared deals)
PAIRS = ((0, 4), (0, -4))
LAB = {(0, 4): "+4 minus 0", (0, -4): "-4 minus 0"}


def run(argv: list) -> None:
    """energy_bench's run with D8o's searched player (leaf 'minus', no head) at the given horizon and line cap."""
    import rl.energy_bench as eb
    import rl.outcome_head as oh
    hz, ms, rest, i = 2, 150, [], 0
    while i < len(argv):
        if argv[i] == "--horizon":
            hz = int(argv[i + 1]); i += 2
        elif argv[i] == "--max-steps":
            ms = int(argv[i + 1]); i += 2
        else:
            rest.append(argv[i]); i += 1
    eb.FULL = {**eb.FULL, "leaf": "minus", "horizon": hz, "maxSteps": ms}
    oh.wrap = lambda model, head: model
    print(f"D8p: rl.energy_bench {' '.join(rest)} | search {eb.FULL} (the recipe's own probe leaf, no head)", flush=True)
    eb.main(rest)


def rows(files: list) -> list:
    out = []
    for f in files:
        if f.exists():
            c = json.loads(f.read_text(encoding="utf-8"))
            out += [dict(x, file=f.name, _ss=c.get("search_stats", {})) for x in c["results"] if x["f"] == "lists" and x["d"] < DEALS]
    return out


def cells(rs: list) -> dict:
    c = {}
    for x in rs:
        if x["error"] or x.get("w") == -1:
            continue
        c.setdefault((x["b"], x["o"], x["d"]), {})[x["k"]] = x["s"]
    return c


def pair(c: dict, a: int, b: int) -> dict:
    return {k: v[b] - v[a] for k, v in c.items() if a in v and b in v}


def mse(v) -> tuple:
    v = np.array(list(v), float)
    return (float(v.mean()), float(v.std(ddof=1) / math.sqrt(len(v))), len(v)) if len(v) > 1 else (float("nan"), float("nan"), len(v))


def search_stats(files: list) -> dict:
    s = {}
    for f in files:
        if f.exists():
            for k, v in json.loads(f.read_text(encoding="utf-8")).get("search_stats", {}).items():
                if isinstance(v, (int, float)) and not isinstance(v, bool):
                    s[k] = s.get(k, 0) + v
    return s


def check(path: str = None) -> int:
    """On a smoke cell: lines end without error, capped lines at most 1%, and at horizon 2 nearly every leaf on the searcher's own decision."""
    f = Path(path) if path else D8P / "check" / "H2.json"
    c = json.loads(f.read_text(encoding="utf-8"))
    ss = c.get("search_stats", {})
    lines, cap, le = ss.get("lines", 0), ss.get("capped", 0), ss.get("lineErrors", 0)
    own, oth = ss.get("leafOwn", 0), ss.get("leafOther", 0)
    errs = sum(x["error"] for x in c["results"])
    own_share = own / max(own + oth, 1)
    ok = errs == 0 and le == 0 and lines > 0 and cap <= 0.01 * lines and own_share >= 0.95
    print(f"D8p pipeline check ({f.name}): {len(c['results'])} games, {errs} errors, search lines {lines}, line errors {le}, capped {cap} "
          f"({cap / max(lines, 1):.4f}), leaves on the searcher's own decision {own} of {own + oth} ({own_share:.4f}): {'passed' if ok else 'FAILED'}", flush=True)
    return 0 if ok else 1


def cap(path: str) -> int:
    """A stage's capped search lines (scored 0 at the cap): print the share, exit 1 over 1% (the row's stop rule)."""
    ss = json.loads(Path(path).read_text(encoding="utf-8")).get("search_stats", {})
    lines, c = ss.get("lines", 0), ss.get("capped", 0)
    over = lines > 0 and c > 0.01 * lines
    print(f"D8p {Path(path).name}: capped search lines {c} of {lines} ({c / max(lines, 1):.4f})" + (": STOP RULE: over 1%" if over else ""), flush=True)
    return 1 if over else 0


def e_fit(arms: dict) -> list:
    """E per arm over -4, 0 and +4 (the levels D8p runs; the peak clamped to -4..+4, so an arm at +4 reads '+4 or more'), on the deals where every
    arm has all three, each list's quadratic vertex averaged over the lists, a deal-clustered bootstrap shared by all arms (paired)."""
    from rl.energy_bench import vertex_on
    LV3 = (-4, 0, 4)
    keys = None
    for c in arms.values():
        k = {x for x, v in c.items() if all(q in v for q in LV3)}
        keys = k if keys is None else keys & k
    keys = sorted(keys or [])
    bodies = sorted({k[0] for k in keys})
    if len(keys) < 40 or len(bodies) < 4:
        return [f"E (over -4, 0, +4): not read ({len(keys)} deals with all three levels in every arm)"]
    byb = {b: [k for k in keys if k[0] == b] for b in bodies}
    rng = np.random.default_rng(0)
    idx = {b: [rng.integers(len(v), size=len(v)) for _ in range(1000)] for b, v in byb.items()}

    def E(c, boot=None):
        vs = []
        for b, ks in byb.items():
            M = np.array([[c[k][q] for q in LV3] for k in ks])
            vs.append(vertex_on(LV3, dict(zip(LV3, (M if boot is None else M[idx[b][boot]]).mean(0))))[0])
        return float(np.mean(vs))
    est = {a: E(c) for a, c in arms.items()}
    bs = {a: np.array([E(c, i) for i in range(1000)]) for a, c in arms.items()}
    out = ["E (over -4, 0, +4, clamped to +4; " + f"{len(keys)} deals): " + " | ".join(
        f"{a} {('+4 or more' if est[a] >= 3.99 else f'{est[a]:+.2f}')} (95% {np.percentile(bs[a], 2.5):+.2f} to {np.percentile(bs[a], 97.5):+.2f})" for a in arms)]
    if "H2" in est and "H1" in est:
        out.append(f"E: H2 minus H1 {est['H2'] - est['H1']:+.2f} (SE {float(np.std(bs['H2'] - bs['H1'], ddof=1)):.2f}, paired by deal)")
    return out


def read() -> list:
    from rl import p29_bench
    h2f = sorted((D8P / "H2").glob("*.json"))
    h1f = [D8O / "S" / f"s21-L{lv}.json" for lv in (0, 4, -4)]
    gf = [D8O / "G" / "s21.json"]
    L = [f"D8p: U1 searched at horizon 2 (H2) against horizon 1 (H1, D8o's S) and greedy (G, D8o's G), D8d's 4 lists at -4, 0, +4 in their field, the "
         f"first {DEALS} deals a field deck, deal seed 9701, untimed; H2's leaf at the searcher's own next turn (own value), H1's minus the opponent's "
         f"value (valid for U1's zero-sum payoff); continuations greedy U1"]
    ss = search_stats(h2f)
    if ss:
        L.append(f"H2 search: lines {ss.get('lines', 0)}, capped {ss.get('capped', 0)} ({ss.get('capped', 0) / max(ss.get('lines', 1), 1):.4f}), line errors "
                 f"{ss.get('lineErrors', 0)}, leaves on the searcher's own decision {ss.get('leafOwn', 0)} of {ss.get('leafOwn', 0) + ss.get('leafOther', 0)}")
    C = {"H2": cells(rows(h2f)), "H1": cells(rows(h1f)), "G": cells(rows(gf))}
    R = {}
    for a, b in PAIRS:
        parts = []
        for arm in ("H2", "H1", "G"):
            R[(arm, a, b)] = mse(pair(C[arm], a, b).values())
            m = R[(arm, a, b)]
            parts.append(f"{arm} {m[0]:+.4f} (SE {m[1]:.4f}; {m[2]} deals)")
        p2, p1 = pair(C["H2"], a, b), pair(C["H1"], a, b)
        R[("H2-H1", a, b)] = mse([p2[k] - p1[k] for k in p2 if k in p1])
        m = R[("H2-H1", a, b)]
        L.append(f"{LAB[(a, b)]}: " + " | ".join(parts) + f" | H2 minus H1 {m[0]:+.4f} (SE {m[1]:.4f}; {m[2]} deals)")
    for arm, fs in (("H2", [f for f in h2f if f.name.endswith("L0.json")]), ("H1", [P29 / "S" / "s21.json"]), ("G", [P29 / "G" / "s21.json"])):
        rs = [x for x in rows(fs) if x["k"] == 0 and not x["error"] and x.get("w") != -1 and x.get("koTrace") is not None]
        if not rs:
            L.append(f"{arm} level 0: no koTrace rows")
            continue
        m = p29_bench.summary(rs, True)
        t = np.array([x["t"] for x in rs if x.get("t") is not None], float)
        do = sum(x["ending"] == "deck-out" for x in rs) / len(rs)
        L.append(f"{arm} level 0 ({len(rs)} games): known conversion {p29_bench.fmt(m['conv'])} | first known knockout taken, turn {m['first_taken'][0]:.1f} "
                 f"(SE {m['first_taken'][1]:.1f}) | game turns mean {t.mean():.1f} | ending by Prizes {p29_bench.fmt(m['by_prizes'])}, by deck-out {do:.3f}")
    for arm, fs in (("H2", h2f), ("H1", h1f)):
        s = search_stats(fs)
        if s:
            L.append(f"{arm} capped search lines {s.get('capped', 0)} of {s.get('lines', 0)} ({s.get('capped', 0) / max(s.get('lines', 1), 1):.4f})")
    L += e_fit(C)
    need = [("H2", 0, 4), ("H2-H1", 0, 4)]
    if any(math.isnan(R[k][1]) for k in need):
        L.append("D8p band: not read (level 0 or +4 missing)")
        return L
    h2p, h2pse, _ = R[("H2", 0, 4)]
    d, dse, _ = R[("H2-H1", 0, 4)]
    h1p = R[("H1", 0, 4)][0]
    near = d < -2 * dse and not h2p > 2 * h2pse
    high = h2p > 2 * h2pse
    band = ("no claim: both hold" if near and high else
            "R-depth-near: two turns of lookahead over U1's value price the lists near their count" if near else
            "R-depth-high: not within two turns (depth beyond two turns, or the population's stall equilibrium)" if high else "between, no claim")
    L.append(f"D8p band (one seed: a lead): {band} | H2 minus H1 on +4 minus 0 {d:+.4f} (2 SE {2 * dse:.4f}, paired by deal) | H2 +4 minus 0 {h2p:+.4f} "
             f"(2 SE {2 * h2pse:.4f}) | H1 +4 minus 0 {h1p:+.4f}")
    return L


def main(argv=None) -> None:
    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] == ["--run"]:
        run(argv)
    elif argv[:1] == ["--check"]:
        sys.exit(check(argv[1] if len(argv) > 1 else None))
    elif argv[:1] == ["--cap"]:
        sys.exit(cap(argv[1]))
    elif argv[:1] == ["--read"]:
        emit(read(), D8P / "result.txt")
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()

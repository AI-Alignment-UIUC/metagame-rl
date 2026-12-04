"""Plan row V7 (research 10:47 CT 12-04, on Evan's requests row 141; approved with three changes, the auditor's A235 note 10:51 CT):
the lists' best basic-Energy count E on D8c's exact bench (the 8 lists in their field, greedy on both seats, levels -4 to +8, deal
seeds 9401 and 9402, 18 deals a field deck) in the untimed game, for four pilots on file, against E at clock 20-45 on the same deals.

  U: each pilot's bench untimed (rl/energy_bench.py --clock 0), in runs/V7/U/<pilot>/s1.json and s2.json.
  R: C49-sd at 199 rerun now at 20-45 (runs/V7/R), the concurrent reproduce control: it must give D8c's +6.34 within 0.56.
  The other pilots' E at 20-45 are their readouts on file (A150: runs/P12/A/g150000; V-re and V-free: runs/P17/*/g474000).

Games cut at the engine's 5,000-step limit (no winner, no error) are left out of E (the auditor's change 2) and counted per pilot
and level. Evaluation only; it trains and seeds nothing.

  .venv/Scripts/python -m rl.v7_bench --check            the pipeline check's 23 untimed games (runs/V7/check/s1.json); exit 1 on a fault
  .venv/Scripts/python -m rl.v7_bench --gate-r           R against +6.34; exit 1 if it misses by more than 0.56
  .venv/Scripts/python -m rl.v7_bench --cuts <pilot>     a stage's cut share; exit 1 over 1%
  .venv/Scripts/python -m rl.v7_bench --read             the readout and the bands
"""
import collections
import json
import sys
from pathlib import Path

import numpy as np

from rl.energy_bench import BOOT, LV8, vertex_on

ROOT = Path(__file__).resolve().parent.parent
V7 = ROOT / "runs/V7"
SEEDS = (1, 2)
PILOTS = {"C49-sd": "runs/baseline/C49-sd/model_it00199.pt", "A150": "runs/P12/A/checkpoint.pt",
          "V-re": "runs/P17/Vre/checkpoint.pt", "V-free": "runs/P17/Vfree/checkpoint.pt"}
AT45 = {"C49-sd": V7 / "R", "A150": ROOT / "runs/P12/A/g150000",       # E at 20-45 on the same deals: R for C49-sd, readouts on file
        "V-re": ROOT / "runs/P17/Vre/g474000", "V-free": ROOT / "runs/P17/Vfree/g474000"}
TRAINED = {"C49-sd": "timed (20-45)", "A150": "timed (20-45)", "V-re": "untimed, deck-out wins 0", "V-free": "untimed, deck-out wins 0"}
D8C_E, AA = 6.34, 0.56                 # D8c's recorded E for C49-sd at 199 (#1290); the count's A/A allowance in cards
CUT_MAX = 0.01                         # stop a stage when games cut at the step limit pass 1% (research's stop rule)


def rows(folder: Path, seeds=SEEDS) -> list:
    """The lists' games (the 8 lists in their field) from a folder's cell files, error-free, with their deal seed."""
    out = []
    for s in seeds:
        f = folder / f"s{s}.json"
        if f.exists():
            out += [dict(x, seed=s) for x in json.loads(f.read_text(encoding="utf-8"))["results"]
                    if not x["error"] and x["f"] == "lists" and x["b"] < 8]
    return out


def cut(x: dict) -> bool:
    """A game cut at the engine's step limit: no winner and no error (cells written before V7 store no winner: never cut)."""
    return x.get("w") == -1


def cells(rs: list) -> dict:
    """{list body: {(seed, opponent, deal): {level: score}}}, games cut at the step limit left out (the auditor's change 2)."""
    c = collections.defaultdict(lambda: collections.defaultdict(dict))
    for x in rs:
        if not cut(x):
            c[x["b"]][(x["seed"], x["o"], x["d"])][x["k"]] = x["s"]
    return c


def paired(cu: dict, c45: dict, seeds=SEEDS):
    """E untimed and E at 20-45 on the deals full in both (every level), with joint bootstrap draws: (Eu, E45, Bu, B45, deals,
    lists at the +8 edge untimed) or None when a list has under 20 shared deals."""
    full = lambda dl: all(q in dl for q in LV8)
    common = {bi: sorted(k for k, dl in cu.get(bi, {}).items() if k[0] in seeds and full(dl) and full(c45.get(bi, {}).get(k, {})))
              for bi in range(8)}
    if any(len(v) < 20 for v in common.values()):
        return None
    rng = np.random.default_rng(0)
    idx = {bi: [rng.integers(len(v), size=len(v)) for _ in range(BOOT)] for bi, v in common.items()}

    def E_of(cl, boot=None):
        vs = []
        for bi, ks in common.items():
            M = np.array([[cl[bi][k][q] for q in LV8] for k in ks])
            vs.append(vertex_on(LV8, dict(zip(LV8, (M if boot is None else M[idx[bi][boot]]).mean(0))))[0])
        return float(np.mean(vs)), sum(v >= 7.99 for v in vs)
    (eu, edge), (e45, _) = E_of(cu), E_of(c45)
    bu = np.array([E_of(cu, b)[0] for b in range(BOOT)])
    b45 = np.array([E_of(c45, b)[0] for b in range(BOOT)])
    return eu, e45, bu, b45, sum(len(v) for v in common.values()), edge


def fmt(e: float) -> str:
    return "+8 or more" if e >= 7.99 else f"{e:+.2f}"


def ci(b) -> str:
    lo, hi = np.percentile(b, [2.5, 97.5])
    return f"95% {lo:+.2f} to {hi:+.2f}"


def length(rs: list, seconds: float) -> str:
    t = np.array([x["t"] for x in rs if x.get("t") is not None], float)
    st = np.array([x["st"] for x in rs if x.get("st") is not None], float)
    if not len(t):
        return "game turns and steps not stored (a cell written before V7)" + (f"; {len(rs) / seconds:.1f} games a second" if seconds else "")
    return (f"game turns mean {t.mean():.1f}, 95th percentile {np.percentile(t, 95):.0f}, max {t.max():.0f}; steps (decisions) mean "
            f"{st.mean():.1f}, 95th percentile {np.percentile(st, 95):.0f}, max {st.max():.0f}; past 64 game turns {np.mean(t > 64):.4f}"
            + (f"; {len(rs) / seconds:.1f} games a second" if seconds else ""))


def seconds(folder: Path) -> float:
    return sum(json.loads((folder / f"s{s}.json").read_text(encoding="utf-8")).get("seconds", 0) for s in SEEDS if (folder / f"s{s}.json").exists())


def endings(rs: list) -> str:
    n = max(len(rs), 1)
    c = collections.Counter("cut" if cut(x) else "draw" if x.get("w") == 0 else (x.get("ending") or "none") for x in rs)
    return ", ".join(f"{k} {v / n:.4f}" for k, v in sorted(c.items())) + f" ({len(rs)} games)"


def by_level(rs: list) -> str:
    """Per Energy level: the body's games lost and won by deck-out, and games cut at the step limit (count)."""
    out = []
    for k in LV8:
        g = [x for x in rs if x["k"] == k]
        if not g:
            continue
        n = len(g)
        lost = sum(x.get("ending") == "deck-out" and x.get("w") in (1, 2) and x["w"] != x.get("seat") for x in g)
        won = sum(x.get("ending") == "deck-out" and x.get("w") == x.get("seat") for x in g)
        out.append(f"{k:+d}: decked {lost / n:.4f}, decked the opponent {won / n:.4f}, cut {sum(cut(x) for x in g)} of {n}")
    return "; ".join(out)


def check() -> int:
    rs = json.loads((V7 / "check/s1.json").read_text(encoding="utf-8"))["results"]
    err, cuts = sum(x["error"] for x in rs), sum(x.get("w") == -1 and not x["error"] for x in rs)
    timed = sum(x.get("ending") == "time" for x in rs)
    stored = all(x.get("t") is not None and x.get("st") is not None and "w" in x for x in rs)
    t = [x["t"] for x in rs if x.get("t") is not None]
    st = [x["st"] for x in rs if x.get("st") is not None]
    ok = len(rs) >= 20 and err == 0 and cuts == 0 and timed == 0 and stored
    print(f"V7 pipeline check (C49-sd at 199, untimed, body 0 against its 23 field decks, 1 deal, level 0): {len(rs)} games, "
          f"{err} errors, {cuts} cut at the step limit, {timed} ended on time | endings: {endings([dict(x, seed=1) for x in rs])} | "
          f"turns and steps stored: {stored} | game turns {min(t, default=0)}-{max(t, default=0)} (mean {np.mean(t) if t else 0:.1f}), "
          f"steps {min(st, default=0)}-{max(st, default=0)} (mean {np.mean(st) if st else 0:.1f}): {'passed' if ok else 'FAILED'}")
    return 0 if ok else 1


def gate_r() -> int:
    rs = rows(V7 / "R")
    c = cells(rs)
    p = paired(c, c)
    if p is None:
        print("V7 R: under 20 deals a list with every level: not read (FAILED)")
        return 1
    e, _, b, _, n, edge = p
    ok = abs(e - D8C_E) <= AA
    print(f"V7 R (C49-sd at 199, clock 20-45, rerun now; {n} deals): E {fmt(e)} ({ci(b)}; {edge} of 8 lists at the +8 edge) against "
          f"D8c's recorded {D8C_E:+.2f}: {'reproduces' if ok else 'MISSES'} within {AA} ({e - D8C_E:+.2f})")
    return 0 if ok else 1


def cuts(pilot: str) -> int:
    rs = rows(V7 / "U" / pilot)
    n = len(rs)
    k = sum(cut(x) for x in rs)
    over = n > 0 and k > CUT_MAX * n
    print(f"V7 U {pilot}: {k} of {n} games cut at the step limit ({k / max(n, 1):.4f})" + (": STOP RULE: over 1%" if over else ""))
    return 1 if over else 0


def read() -> list:
    L = ["V7: the lists' best basic-Energy count E on D8c's exact bench (8 lists in their field, greedy on both seats, levels -4 to +8, "
         "deal seeds 9401 and 9402, 18 deals a field deck), untimed (Evan's requests row 141) against clock 20-45 on the same deals; "
         "games cut at the engine's 5,000-step limit left out of E (A235 note); evaluation only"]
    for f in ("rules.txt",):
        if (V7 / f).exists():
            L += [l for l in (V7 / f).read_text(encoding="utf-8").splitlines() if l.startswith("V7 rule check")]
    if (V7 / "check/s1.json").exists():
        import contextlib
        import io
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            check()
        L.append(buf.getvalue().strip())
    if (V7 / "R/s1.json").exists():
        import contextlib
        import io
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            gate_r()
        L.append(buf.getvalue().strip())
    res = {}
    for name in PILOTS:
        U, F = V7 / "U" / name, AT45[name]
        ru, r45 = rows(U), rows(F)
        if not ru:
            L.append(f"{name}: not run")
            continue
        k = sum(cut(x) for x in ru)
        L.append(f"{name} (trained {TRAINED[name]}) untimed: endings of the lists' own games (level 0) {endings([x for x in ru if x['k'] == 0])} | "
                 f"games cut at the step limit {k} of {len(ru)} ({k / len(ru):.4f})")
        L.append(f"{name} untimed by level: {by_level(ru)}")
        L.append(f"{name} game length untimed: {length(ru, seconds(U))} | at 20-45: {length(r45, seconds(F))}")
        cu, c45 = cells(ru), cells(r45)
        per = {}
        for s in SEEDS:
            p = paired(cu, c45, (s,))
            if p is None:
                L.append(f"{name} deal seed {s}: under 20 shared deals a list with every level, not read")
                continue
            eu, e45, bu, b45, n, edge = p
            se = float(np.std(bu - b45, ddof=1))
            per[s] = (eu - e45, se)
            L.append(f"{name} deal seed {s} ({n} deals): E untimed {fmt(eu)} ({ci(bu)}; {edge} of 8 lists at the +8 edge) | at 20-45 "
                     f"{e45:+.2f} ({ci(b45)}) | untimed minus 20-45 {eu - e45:+.2f} (SE {se:.2f})")
        p = paired(cu, c45)
        if p is None or len(per) < 2:
            L.append(f"{name}: not read on both deal seeds")
            continue
        eu, e45, bu, b45, n, edge = p
        d, se = eu - e45, float(np.std(bu - b45, ddof=1))
        lu, hu = np.percentile(bu, [2.5, 97.5])
        l45, h45 = np.percentile(b45, [2.5, 97.5])
        if eu >= 7.99:                                      # an E of "+8 or more" (the row's rule)
            length_ = (e45 + 2 * se + AA < 8) and all(x[0] > 0 for x in per.values())
            flat = False
        else:
            length_ = d > 2 * se + AA and all(x[0] > 0 for x in per.values())
            flat = abs(d) <= 1 and lu <= h45 and l45 <= hu
        res[name] = {"eu": eu, "e45": e45, "d": d, "se": se, "lu": lu, "hu": hu, "length": length_, "flat": flat}
        L.append(f"{name} pooled ({n} deals): E untimed {fmt(eu)} (95% {lu:+.2f} to {hu:+.2f}) | at 20-45 {e45:+.2f} (95% {l45:+.2f} to "
                 f"{h45:+.2f}) | untimed minus 20-45 {d:+.2f} (SE {se:.2f}; R-length above {2 * se + AA:+.2f} with both seeds' differences "
                 f"positive: {length_}; R-flat within 1 card, intervals overlapping: {flat})")
    if len(res) < 4:
        L.append(f"V7 band: not read ({len(res)} of 4 pilots read on both deal seeds)")
        return L
    nl, nf = sum(r["length"] for r in res.values()), sum(r["flat"] for r in res.values())
    band = ("no claim: R-length and R-flat both hold" if nl >= 3 and nf >= 3 else
            "R-length: the spec's game widens the gap; what the learner gets wrong grows with game length" if nl >= 3 else
            "R-flat: length does not carry the gap at these pilots; the readouts at 20-45 stand as the ground truth's level" if nf >= 3 else
            "between, no claim")
    L.append(f"V7 band: {band} (R-length at {nl} of 4 pilots, R-flat at {nf} of 4; 3 needed)")
    # Beside the band (the auditor's change 3; no band): the untimed-trained pilots' gaps, whether they rise less than the timed-trained
    # ones by more than 1 card each, and the nearest base for the untimed game on this evidence.
    L.append("beside, the untimed-trained pilots' gaps: " + "; ".join(f"{n} {res[n]['d']:+.2f} (SE {res[n]['se']:.2f})" for n in ("V-re", "V-free"))
             + " | the timed-trained pilots' gaps: " + "; ".join(f"{n} {res[n]['d']:+.2f} (SE {res[n]['se']:.2f})" for n in ("C49-sd", "A150")))
    less = all(res[u]["d"] < min(res[t]["d"] for t in ("C49-sd", "A150")) - 1 for u in ("V-re", "V-free"))
    L.append(f"beside (no band): the untimed-trained pilots rise less than the timed-trained ones by more than 1 card each: {less}")
    order = sorted(res, key=lambda n: abs(res[n]["eu"]))
    a, b = res[order[0]], res[order[1]]
    overlap = a["lu"] <= b["hu"] and b["lu"] <= a["hu"]
    L.append(f"beside: the nearest base for the untimed game on this evidence (E untimed nearest the lists' own count): {order[0]} "
             f"{fmt(a['eu'])} (95% {a['lu']:+.2f} to {a['hu']:+.2f}), next {order[1]} {fmt(b['eu'])} (95% {b['lu']:+.2f} to {b['hu']:+.2f})"
             + ("; their intervals overlap, so the order is no claim" if overlap else "; intervals apart")
             + " | all: " + ", ".join(f"{n} {fmt(res[n]['eu'])}" for n in order))
    return L


def main(argv=None) -> None:
    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] == ["--check"]:
        sys.exit(check())
    elif argv[:1] == ["--gate-r"]:
        sys.exit(gate_r())
    elif argv[:1] == ["--cuts"]:
        sys.exit(cuts(argv[1]))
    elif argv[:1] == ["--read"]:
        from rl.outcome_head import emit
        emit(read())
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()

"""Plan row D8m (research 04:45 CT 12-02, A226's RESEARCH CALL; approved A226 note 04:47, its L arm corrected at 04:49): D8l's
machinery on two human-free fine-tunes of C49-sd's recipe near pilot-v2's strength, P12's arm A at 150,000 games (deal seed 9701) and
P13's arm L at iteration 349 (deal seed 9702), each greedy and with full-width search over its own gated leaf, at -4, 0, +4 and +8
basic Energy on D8d's 4 lists. This reader is D8l's (rl/d8l_bench.py read, its per-checkpoint code unchanged) with D8m's folders, names
and bands; pilot-v2's D8l result, C49-sd's D8d result and L's own head to head against C49-sd at 199 (with the strength gap to pilot-v2's
0.6744) are printed beside. Evaluation only.

  .venv/Scripts/python -m rl.d8m_bench --read
  .venv/Scripts/python -m rl.d8m_bench --check     (D8d's own cells as D8m's two arms against D8d's printed lines; saved and printed beside)
"""
import json
import math
import re
import sys
from pathlib import Path

import numpy as np

from rl.outcome_head import emit

ROOT = Path(__file__).resolve().parent.parent
D8M = ROOT / "runs/D8m"
ARMS = [("A150", 21), ("L", 22)]          # (name, energy_bench's deal-seed index: 21 -> 9701, 22 -> 9702)
LV = (-4, 0, 4, 8)
PV2_H2H = 0.6744                          # pilot-v2 at 349 against C49-sd at 199 (D8c)


def leaf_lines(n: str) -> list:
    keep = ("refit ", "  refit, held-out", "refit gate")
    L = []
    for f, tag in ((D8M / f"leaf-{n}.txt", "leaf"), (D8M / f"leaf-{n}r.txt", "leaf, retry on 9,600 requested games")):
        if f.exists():
            L += [f"{n} {tag}: " + l.strip() for l in f.read_text(encoding="utf-8").splitlines() if l.startswith(keep)]
    return L or [f"{n} leaf: not fit"]


def leaf_passed(n: str) -> bool:
    f = D8M / f"leaf-{n}r.txt"
    f = f if f.exists() else D8M / f"leaf-{n}.txt"
    return f.exists() and "refit gate on its own held-out games: PASS" in f.read_text(encoding="utf-8")


def h2h(n: str) -> tuple:
    dec = won = 0
    for g in (9201, 9202):
        f = D8M / "h2h" / f"{n}-start-s{g}.json"
        if not f.exists():
            return None, "not played"
        d = [x for x in json.loads(f.read_text(encoding="utf-8"))["results"] if x["winner"] in (1, 2)]
        dec += len(d)
        won += sum(x["winner"] == x["iSeat"] for x in d)
    h = won / max(dec, 1)
    return h, f"{h:.4f} (SE {math.sqrt(h * (1 - h) / max(dec, 1)):.4f}; {dec} decisive games)"


def read() -> list:
    from rl.energy_bench import D8D_BODIES, OUT, SEEDS, cells_of, read_d
    spec = json.loads((OUT / "spec.json").read_text(encoding="utf-8"))
    se = lambda x: float(x.std(ddof=1) / math.sqrt(len(x))) if len(x) > 1 else float("nan")
    has = lambda src, bi, key: all(q in src.get(bi, {}).get(key, {}) for q in LV)
    PAIRS = ((0, 4), (4, 8), (0, -4))
    lab = {(0, 4): "+4 minus 0", (4, 8): "+8 minus +4", (0, -4): "-4 minus 0"}
    lp = (D8M / "l-checkpoint.txt").read_text(encoding="utf-8").strip() if (D8M / "l-checkpoint.txt").exists() else "?"
    L = [f"D8m: two human-free fine-tunes of C49-sd's recipe near pilot-v2's strength on D8d's bench (its 4 lists in the lists' field) at -4, "
         f"0, +4, +8 basic Energy, greedy and one-turn full-width search with each checkpoint's own gated leaf: A150 (runs/P12/A/checkpoint.pt, "
         f"deal seed {SEEDS[21]}) and L ({lp}, deal seed {SEEDS[22]}); evaluation only"]
    per, pre, cut = {}, {}, {}
    pool = {p: {ab: [] for ab in PAIRS} for p in ("greedy", "full", "diff")}
    lists = {bi: {p: {q: [] for q in LV} for p in ("greedy", "full")} for bi in D8D_BODIES}
    sl = lambda src, ks, ab: np.array([src[bi][k][ab[1]] - src[bi][k][ab[0]] for bi in D8D_BODIES for k in ks[bi]])
    for n, s in ARMS:
        L += leaf_lines(n)
        stages = [D8M / n / "full" / f"s{s}-{h}.json" for h in ("lo", "hi")]
        P = {"greedy": cells_of([(s, D8M / n / "greedy" / f"s{s}.json")], [s]), "full": cells_of([(s, f) for f in stages], [s])}
        for f, lv in zip(stages, ("-4 and 0", "+4 and +8")):
            if f.exists():
                c = json.loads(f.read_text(encoding="utf-8"))
                ss = c.get("search_stats", {})
                L.append(f"{n} full width, levels {lv}: {len(c['results'])} games, {sum(x['error'] for x in c['results'])} errors, "
                         f"{c['seconds']:.0f} s | search lines {ss.get('lines', 0)}, cut at maxSteps {ss.get('capped', 0)} "
                         f"({ss.get('capped', 0) / max(ss.get('lines', 0), 1):.2%})")
        gk = {bi: sorted(k for k in P["greedy"].get(bi, {}) if has(P["greedy"], bi, k)) for bi in D8D_BODIES}
        if any(len(v) < 20 for v in gk.values()):
            L.append(f"{n}: greedy on 20 or more deals at all four levels for {sum(len(v) >= 20 for v in gk.values())} of 4 lists, not read")
            continue
        g = {ab: sl(P["greedy"], gk, ab) for ab in PAIRS}
        pm, pse = float(g[(0, -4)].mean()), se(g[(0, -4)])
        pre[n] = pm < -2 * pse
        for bi in D8D_BODIES:
            for q in LV:
                lists[bi]["greedy"][q] += [P["greedy"][bi][k][q] for k in gk[bi]]
        line = (f"{n}, over the 4 lists, paired by deal: greedy precondition (A216) level -4 minus level 0 {pm:+.4f} (SE {pse:.4f}), "
                f"passes {pre[n]}" + ("" if pre[n] else " (no vertex)") + " | greedy "
                + ", ".join(f"{lab[ab]} {g[ab].mean():+.4f} ({se(g[ab]):.4f})" for ab in PAIRS[:2]))
        for ab in PAIRS:
            pool["greedy"][ab].append(g[ab])
        keys = {bi: sorted(k for k in P["full"].get(bi, {}) if has(P["full"], bi, k) and has(P["greedy"], bi, k)) for bi in D8D_BODIES}
        short = [f"{spec['bodies'][bi]['name'][:24]} {len(keys[bi])} of {len(gk[bi])}" for bi in D8D_BODIES
                 if P["full"].get(bi) and len(keys[bi]) < len(gk[bi])]
        if short and all(f.exists() for f in stages):
            cut[n] = True
            L.append(f"{n} full width: cells cut by the deadline (deals at all four levels against greedy's): {'; '.join(short)}")
        elif short:
            L.append(f"{n} full width: its second stage (+4 and +8) not yet run" if stages[0].exists() else
                     f"{n} full width: its first stage (-4 and 0) not yet run")
        if any(len(v) < 20 for v in keys.values()):
            L.append(line + " | full width: " + ("no search arm (its leaf missed V4's gate on its fit and its retry)" if not leaf_passed(n) else
                                                 f"on 20 or more shared deals for {sum(len(v) >= 20 for v in keys.values())} of 4 lists, not read"))
            per[n] = None
            continue
        fl = {ab: sl(P["full"], keys, ab) for ab in PAIRS}
        gp = {ab: sl(P["greedy"], keys, ab) for ab in PAIRS}
        for ab in PAIRS:
            pool["full"][ab].append(fl[ab]); pool["diff"][ab].append(fl[ab] - gp[ab])
        for bi in D8D_BODIES:
            for q in LV:
                lists[bi]["full"][q] += [P["full"][bi][k][q] for k in keys[bi]]
        per[n] = {ab: float(fl[ab].mean()) for ab in PAIRS}
        L.append(line + " | full width " + ", ".join(f"{lab[ab]} {fl[ab].mean():+.4f} ({se(fl[ab]):.4f})" for ab in PAIRS)
                 + " | search minus greedy " + ", ".join(f"{lab[ab]} {(fl[ab] - gp[ab]).mean():+.4f} ({se(fl[ab] - gp[ab]):.4f})" for ab in PAIRS))
    for bi in D8D_BODIES:
        parts = [f"{p} best {LV[int(np.argmax([np.mean(lists[bi][p][q]) for q in LV]))]:+d}" for p in ("greedy", "full") if lists[bi][p][0]]
        if parts:
            L.append(f"{spec['bodies'][bi]['name'][:40]} (own basic Energy {spec['bodies'][bi]['diag']['basic']}), pooled over the arms: "
                     + " | ".join(parts))
    if len(pool["full"][(0, 4)]) == len(ARMS) and all(per.get(n) for n, _ in ARMS):
        cat = {p: {ab: np.concatenate(pool[p][ab]) for ab in PAIRS} for p in pool}
        L.append("pooled over the arms, paired by deal: " + " | ".join(
            f"{lab[ab]}: greedy {cat['greedy'][ab].mean():+.4f} ({se(cat['greedy'][ab]):.4f}), full width {cat['full'][ab].mean():+.4f} "
            f"({se(cat['full'][ab]):.4f}), search minus greedy {cat['diff'][ab].mean():+.4f} ({se(cat['diff'][ab]):.4f})" for ab in PAIRS))
        F4, FM = cat["full"][(0, 4)], cat["full"][(0, -4)]
        same = lambda ab, sgn: all(np.sign(per[n][ab]) == sgn for n, _ in ARMS)
        if any(cut.values()):
            band = f"no claim: the deadline cut full-width cells at {', '.join(cut)}"
        elif not all(pre.get(n) for n, _ in ARMS):
            band = f"between, no claim: A216's precondition fails on the greedy arm at {', '.join(n for n, _ in ARMS if not pre.get(n))}"
        elif F4.mean() < -2 * se(F4) and FM.mean() < -2 * se(FM) and same((0, 4), -1) and same((0, -4), -1):
            band = ("R-strength-suffices: a human-free judge near pilot-v2's strength, with search, prices the lists at their own count, so "
                    "strength plus search suffices and the human pool is not needed for the top rung")
        elif F4.mean() > 2 * se(F4) and same((0, 4), 1):
            band = ("R-not-strength: at pilot-v2's strength a human-free searched judge still prefers 4 more Energy, so what pilot-v2 brings "
                    "is its recipe or pool, not its strength")
        else:
            band = "between, no claim"
        L.append(f"D8m band: {band} | full width pooled: +4 minus 0 {F4.mean():+.4f} (SE {se(F4):.4f}), -4 minus 0 {FM.mean():+.4f} (SE "
                 f"{se(FM):.4f}) | A216's precondition on the greedy arm at both {all(pre.get(n) for n, _ in ARMS)}")
    else:
        one = [n for n, _ in ARMS if per.get(n)]
        L.append("D8m band: between, no claim (both arms need a full-width arm: a leaf that passed V4's gate and its games)"
                 + (f"; only {one[0]} searched" if len(one) == 1 else ""))
    hl, ht = h2h("L")
    L.append(f"beside, L's head to head against C49-sd at 199 on the lists' mirrors: {ht}"
             + (f" | the strength gap to pilot-v2 at 349 ({PV2_H2H:.4f}, D8c): {hl - PV2_H2H:+.4f}" if hl is not None else "")
             + " | A150's at its 150,000-game readout 0.6622 (P12, #1328)")
    d8l = ROOT / "runs/D8l/result.txt"
    if d8l.exists():
        for l in d8l.read_text(encoding="utf-8").splitlines():
            if l.startswith(("pooled over the checkpoints", "D8l band")):
                L.append("beside, pilot-v2 (D8l): " + l)
    pooled = [l for l in read_d([21, 22]) if l.startswith("pooled over the seeds")]
    L.append("beside, C49-sd's searched judge (D8d, levels 0, +4, +8): " + (pooled[0] if pooled else "not read"))
    ck = D8M / "reader-check.txt"
    L.append("beside, " + (ck.read_text(encoding="utf-8").strip() if ck.exists() else "the reader's check: not run since its last change"))
    return L


def check() -> list:
    """D8d's own cells laid out as D8m's two arms (the searched arm split into the two stage files, a -4 level 0.2 below level 0): for
    the levels D8d played, the slopes per deal seed and pooled, and the best levels, must equal D8d's printed lines (as D8l's check)."""
    import tempfile
    from rl.energy_bench import D8D, read_d
    global D8M
    keep = D8M
    with tempfile.TemporaryDirectory() as td:
        T = Path(td)
        for n, s in ARMS:
            for p in ("greedy", "full"):
                c = json.loads((D8D / p / f"s{s}.json").read_text(encoding="utf-8"))
                res = c["results"]
                low = [{**x, "k": -4, "s": x["s"] - 0.2} for x in res if x["k"] == 0]
                d = T / n / p
                d.mkdir(parents=True)
                if p == "greedy":
                    (d / f"s{s}.json").write_text(json.dumps({**c, "results": res + low}), encoding="utf-8")
                else:
                    (d / f"s{s}-lo.json").write_text(json.dumps({**c, "results": [x for x in res if x["k"] == 0] + low}), encoding="utf-8")
                    (d / f"s{s}-hi.json").write_text(json.dumps({**c, "results": [x for x in res if x["k"] in (4, 8)]}), encoding="utf-8")
        D8M = T
        try:
            mine = read()
        finally:
            D8M = keep
    theirs = read_d([21, 22])
    num = r"([+-]\d\.\d{4}) \((\d\.\d{4})\)"

    def mine_nums(line):
        g = re.search(rf"greedy \+4 minus 0 {num}, \+8 minus \+4 {num}", line).groups()
        f = re.search(rf"full width \+4 minus 0 {num}, \+8 minus \+4 {num}", line).groups()
        d = re.search(rf"search minus greedy \+4 minus 0 {num}, \+8 minus \+4 {num}", line).groups()
        return g + f + d

    def theirs_nums(line):
        a = re.search(rf"\+4 minus 0 greedy {num}, full width {num}, search minus greedy {num} \| \+8 minus \+4 greedy {num}, full width "
                      rf"{num}, search minus greedy {num}", line).groups()
        return a[0:2] + a[6:8] + a[2:4] + a[8:10] + a[4:6] + a[10:12]

    def pooled_nums(line):
        p4 = re.search(rf"\+4 minus 0: greedy {num}, full width {num}, search minus greedy {num}", line).groups()
        p8 = re.search(rf"\+8 minus \+4: greedy {num}, full width {num}, search minus greedy {num}", line).groups()
        return p4[0:2] + p8[0:2] + p4[2:4] + p8[2:4] + p4[4:6] + p8[4:6]
    ok = []
    for (n, s), sd in zip(ARMS, ("9701", "9702")):
        m = [l for l in mine if l.startswith(f"{n}, over")]
        t = [l for l in theirs if l.startswith(f"deal seed {sd}")]
        ok.append(bool(m and t) and mine_nums(m[0]) == theirs_nums(t[0]))
    mp = [l for l in mine if l.startswith("pooled over the arms")]
    tp = [l for l in theirs if l.startswith("pooled over the seeds")]
    ok.append(bool(mp and tp) and pooled_nums(mp[0]) == theirs_nums(tp[0]))
    best = lambda lines: [re.findall(r"(greedy|full) best ([+-]\d)", l) for l in lines if "own basic Energy" in l]
    same_best = best(mine) == best(theirs)
    line = (f"the reader's check, run {__import__('time').strftime('%Y-%m-%d %H:%M')} (D8d's own cells as D8m's two arms, the searched arm "
            f"split into the two stage files, a -4 level added below level 0): per deal seed and pooled, greedy and full width +4 minus 0 "
            f"and +8 minus +4 and search minus greedy identical to D8d's printed lines: {all(ok)} (9701 {ok[0]}, 9702 {ok[1]}, pooled "
            f"{ok[2]}); best levels identical: {same_best}")
    (keep / "reader-check.txt").write_text(line + "\n", encoding="utf-8")
    return [line]


def main(argv=None) -> None:
    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] == ["--read"]:
        emit(read())
    elif argv[:1] == ["--check"]:
        emit(check())
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()

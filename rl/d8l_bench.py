"""Plan row D8l (research 20:52 CT 12-01, A224's RESEARCH CALL): the judge ladder's top rung. pilot-v2 at iteration 324 (deal seed
9701) and at 349 (deal seed 9702), each played greedy and with one-turn full-width search (both seats) on D8d's exact bench: its 4
lists at -4, 0, +4 and +8 basic Energy over their own count in the lists' field (D8d's levels with -4 added, research 21:00 CT),
the same starting deals for both players, clock 20-45.
The searched player's leaf is V4's 5-class outcome head refit on that checkpoint's own encoder from its own greedy games (rl/head_refit.py
--refit, whose collector keys each game by its deal seed, so the held-out split is real), and it must pass V4's gate before any
searched game. rl/energy_bench.py reads its leaf head from a constant (HEAD_V4), so --run sets that constant to the checkpoint's
own head and hands every other argument to energy_bench unchanged: no file P17 or D8h2 load changes. Evaluation only.

  .venv/Scripts/python -m rl.d8l_bench --run --head runs/D8l/head-324.pt <rl.energy_bench --run arguments>
  .venv/Scripts/python -m rl.d8l_bench --read
"""
import json
import math
import sys
from pathlib import Path

import numpy as np

from rl.outcome_head import emit

ROOT = Path(__file__).resolve().parent.parent
D8L = ROOT / "runs/D8l"
CKPTS = [(324, 21), (349, 22)]          # (pilot-v2's iteration, energy_bench's deal-seed index: 21 -> 9701, 22 -> 9702)
LV = (-4, 0, 4, 8)          # D8d's levels with -4 added (research 21:00 CT: the two-sided band and A216's precondition)


def run(argv: list) -> None:
    import rl.energy_bench as eb
    i = argv.index("--head")
    eb.HEAD_V4 = argv[i + 1]           # the searched player's leaf: this checkpoint's own refit head
    rest = argv[:i] + argv[i + 2:]
    print(f"D8l: rl.energy_bench {' '.join(rest)} | leaf head {eb.HEAD_V4}", flush=True)
    eb.main(rest)


def leaf_lines(it: int) -> list:
    """The checkpoint's leaf refit as rl/head_refit.py printed it: its split, the held-out classes and the gate line; then its one
    retry (the auditor, 03:57 CT 12-02: 324's leaf refit by the same procedure on 9,600 fresh games), which supersedes the first fit."""
    keep = ("refit ", "  refit, held-out", "refit gate")
    L = []
    for f, tag in ((D8L / f"leaf-{it}.txt", "leaf"), (D8L / f"leaf-{it}r.txt", "leaf, retry on 9,600 fresh games")):
        if f.exists():
            L += [f"pv2-it{it} {tag}: " + l.strip() for l in f.read_text(encoding="utf-8").splitlines() if l.startswith(keep)]
    return L or [f"pv2-it{it} leaf: not fit"]


def leaf_passed(it: int) -> bool:
    """The leaf in use passed V4's gate: the retry's when there is one (it supersedes the first fit), else the first fit's."""
    f = D8L / f"leaf-{it}r.txt"
    f = f if f.exists() else D8L / f"leaf-{it}.txt"
    return f.exists() and "refit gate on its own held-out games: PASS" in f.read_text(encoding="utf-8")


def read() -> list:
    from rl.energy_bench import D8D_BODIES, OUT, SEEDS, cells_of, read_d
    spec = json.loads((OUT / "spec.json").read_text(encoding="utf-8"))
    se = lambda x: float(x.std(ddof=1) / math.sqrt(len(x))) if len(x) > 1 else float("nan")
    has = lambda src, bi, key: all(q in src.get(bi, {}).get(key, {}) for q in LV)
    PAIRS = ((0, 4), (4, 8), (0, -4))                # level b minus level a: +4 minus 0, +8 minus +4, -4 minus 0
    lab = {(0, 4): "+4 minus 0", (4, 8): "+8 minus +4", (0, -4): "-4 minus 0"}
    L = [f"D8l: pilot-v2 at 324 (deal seed {SEEDS[21]}) and 349 (deal seed {SEEDS[22]}) on D8d's bench (its 4 lists in the lists' field) at "
         f"-4, 0, +4, +8 basic Energy, greedy and one-turn full-width search with each checkpoint's own refit leaf (both seats), the same "
         f"starting deals; evaluation only, pilot-v2 a diagnostic judge"]
    per, pre, cut = {}, {}, {}
    pool = {p: {ab: [] for ab in PAIRS} for p in ("greedy", "full", "diff")}
    lists = {bi: {p: {q: [] for q in LV} for p in ("greedy", "full")} for bi in D8D_BODIES}
    sl = lambda src, ks, ab: np.array([src[bi][k][ab[1]] - src[bi][k][ab[0]] for bi in D8D_BODIES for k in ks[bi]])
    for it, s in CKPTS:
        L += leaf_lines(it)
        stages = [D8L / f"pv2-it{it}" / "full" / f"s{s}-{h}.json" for h in ("lo", "hi")]     # levels -4 and 0, then +4 and +8
        P = {"greedy": cells_of([(s, D8L / f"pv2-it{it}" / "greedy" / f"s{s}.json")], [s]), "full": cells_of([(s, f) for f in stages], [s])}
        for f, lv in zip(stages, ("-4 and 0", "+4 and +8")):
            if f.exists():
                c = json.loads(f.read_text(encoding="utf-8"))
                ss = c.get("search_stats", {})
                L.append(f"pv2-it{it} full width, levels {lv}: {len(c['results'])} games, {sum(x['error'] for x in c['results'])} errors, "
                         f"{c['seconds']:.0f} s | search lines {ss.get('lines', 0)}, cut at maxSteps {ss.get('capped', 0)} "
                         f"({ss.get('capped', 0) / max(ss.get('lines', 0), 1):.2%})")
        gk = {bi: sorted(k for k in P["greedy"].get(bi, {}) if has(P["greedy"], bi, k)) for bi in D8D_BODIES}
        if any(len(v) < 20 for v in gk.values()):
            L.append(f"pv2-it{it}: greedy on 20 or more deals at all four levels for {sum(len(v) >= 20 for v in gk.values())} of 4 lists, not read")
            continue
        g = {ab: sl(P["greedy"], gk, ab) for ab in PAIRS}
        pm, pse = float(g[(0, -4)].mean()), se(g[(0, -4)])
        pre[it] = pm < -2 * pse                               # A216's precondition on the greedy arm, as written
        for bi in D8D_BODIES:
            for q in LV:
                lists[bi]["greedy"][q] += [P["greedy"][bi][k][q] for k in gk[bi]]
        line = (f"pv2-it{it}, over the 4 lists, paired by deal: greedy precondition (A216) level -4 minus level 0 {pm:+.4f} (SE {pse:.4f}), "
                f"passes {pre[it]}" + ("" if pre[it] else " (no vertex)") + " | greedy "
                + ", ".join(f"{lab[ab]} {g[ab].mean():+.4f} ({se(g[ab]):.4f})" for ab in PAIRS[:2]))
        for ab in PAIRS:
            pool["greedy"][ab].append(g[ab])
        keys = {bi: sorted(k for k in P["full"].get(bi, {}) if has(P["full"], bi, k) and has(P["greedy"], bi, k)) for bi in D8D_BODIES}
        short = [f"{spec['bodies'][bi]['name'][:24]} {len(keys[bi])} of {len(gk[bi])}" for bi in D8D_BODIES
                 if P["full"].get(bi) and len(keys[bi]) < len(gk[bi])]
        if short and all(f.exists() for f in stages):        # the deadline cut cells: reported, and the band reads no claim on them
            cut[it] = True
            L.append(f"pv2-it{it} full width: cells cut by the deadline (deals at all four levels against greedy's): {'; '.join(short)}")
        elif short:                                           # between the two stages: the second stage's levels are not yet played
            L.append(f"pv2-it{it} full width: its second stage (+4 and +8) not yet run" if stages[0].exists() else
                     f"pv2-it{it} full width: its first stage (-4 and 0) not yet run")
        if any(len(v) < 20 for v in keys.values()):
            L.append(line + " | full width: " + ("no search arm (its leaf failed V4's gate)" if not leaf_passed(it) else
                                                 f"on 20 or more shared deals for {sum(len(v) >= 20 for v in keys.values())} of 4 lists, not read"))
            per[it] = None
            continue
        fl = {ab: sl(P["full"], keys, ab) for ab in PAIRS}
        gp = {ab: sl(P["greedy"], keys, ab) for ab in PAIRS}
        for ab in PAIRS:
            pool["full"][ab].append(fl[ab]); pool["diff"][ab].append(fl[ab] - gp[ab])
        for bi in D8D_BODIES:
            for q in LV:
                lists[bi]["full"][q] += [P["full"][bi][k][q] for k in keys[bi]]
        per[it] = {ab: float(fl[ab].mean()) for ab in PAIRS}
        L.append(line + " | full width " + ", ".join(f"{lab[ab]} {fl[ab].mean():+.4f} ({se(fl[ab]):.4f})" for ab in PAIRS)
                 + " | search minus greedy " + ", ".join(f"{lab[ab]} {(fl[ab] - gp[ab]).mean():+.4f} ({se(fl[ab] - gp[ab]):.4f})" for ab in PAIRS))
    for bi in D8D_BODIES:
        parts = [f"{p} best {LV[int(np.argmax([np.mean(lists[bi][p][q]) for q in LV]))]:+d}" for p in ("greedy", "full") if lists[bi][p][0]]
        if parts:
            L.append(f"{spec['bodies'][bi]['name'][:40]} (own basic Energy {spec['bodies'][bi]['diag']['basic']}), pooled over the checkpoints: "
                     + " | ".join(parts))
    if len(pool["full"][(0, 4)]) == len(CKPTS) and all(per.get(i) for i, _ in CKPTS):     # both checkpoints have a full-width arm
        cat = {p: {ab: np.concatenate(pool[p][ab]) for ab in PAIRS} for p in pool}
        L.append("pooled over the checkpoints, paired by deal: " + " | ".join(
            f"{lab[ab]}: greedy {cat['greedy'][ab].mean():+.4f} ({se(cat['greedy'][ab]):.4f}), full width {cat['full'][ab].mean():+.4f} "
            f"({se(cat['full'][ab]):.4f}), search minus greedy {cat['diff'][ab].mean():+.4f} ({se(cat['diff'][ab]):.4f})" for ab in PAIRS))
        F4, FM = cat["full"][(0, 4)], cat["full"][(0, -4)]
        up4, dn4 = F4.mean() > 2 * se(F4), F4.mean() < -2 * se(F4)
        upm, dnm = FM.mean() > 2 * se(FM), FM.mean() < -2 * se(FM)
        same = lambda ab, sgn: all(np.sign(per[i][ab]) == sgn for i, _ in CKPTS)
        if any(cut.values()):
            band = f"no claim: the deadline cut full-width cells at {', '.join(f'pv2-it{i}' for i in cut)} (the auditor's 21:00 change)"
        elif not all(pre.get(i) for i, _ in CKPTS):
            band = f"between, no claim: A216's precondition fails on the greedy arm at {', '.join(f'pv2-it{i}' for i, _ in CKPTS if not pre.get(i))}"
        elif upm:
            band = ("between, no claim: full width prefers 4 fewer basic Energy than the lists (-4 minus 0 above 0 by 2 SE), a bias the other "
                    "way (research's 21:00 cell)")
        elif up4 and same((0, 4), 1):
            band = ("R-residual: even the strongest judge built prefers the lists with 4 more basic Energy, so the residual survives the top rung "
                    "(design section P's condition for A3)")
        elif dn4 and dnm and same((0, 4), -1) and same((0, -4), -1):
            band = ("R-judge-closes: the top rung prefers the lists' own count over both 4 more and 4 fewer basic Energy, so the residual is a "
                    "limit of the judges trained so far and A3 does not go to Evan")
        else:
            band = "between, no claim, and A3 waits"
        L.append(f"D8l band: {band} | full width pooled: +4 minus 0 {F4.mean():+.4f} (SE {se(F4):.4f}), -4 minus 0 {FM.mean():+.4f} (SE "
                 f"{se(FM):.4f}) | A216's precondition on the greedy arm at both checkpoints {all(pre.get(i) for i, _ in CKPTS)}")
    else:
        one = [i for i, _ in CKPTS if per.get(i)]
        L.append("D8l band: not read (both checkpoints need a full-width arm: a leaf that passed V4's gate and its games)"
                 + (f"; with only pv2-it{one[0]} searched it reads at most between, no claim (research's band_null, 03:58 CT 12-02)" if len(one) == 1 else ""))
    pooled = [l for l in read_d([21, 22]) if l.startswith("pooled over the seeds")]
    L.append("beside, C49-sd's searched judge (D8d, levels 0, +4, +8, as its reader prints it): " + (pooled[0] if pooled else "not read"))
    ck = D8L / "reader-check.txt"
    L.append("beside, " + (ck.read_text(encoding="utf-8").strip() if ck.exists() else "the reader's check: not run since its last change"))
    return L


CHECK = D8L / "reader-check.txt"


def check() -> list:
    """The reader's check, rerun after its last change (the auditor, 04:26 CT 12-02): D8d's own cells laid out as D8l's two checkpoints
    (deal seeds 9701 and 9702), the greedy arm in one file and the searched arm split into the two stage files, with a -4 level added 0.2
    below level 0 so it is never best. For the levels D8d played, the reader's slopes per deal seed and pooled (greedy and full width +4
    minus 0 and +8 minus +4, search minus greedy) and the best levels must equal D8d's printed lines (rl/energy_bench.py read_d)."""
    import re
    import tempfile
    from rl.energy_bench import D8D, read_d
    global D8L
    keep = D8L
    with tempfile.TemporaryDirectory() as td:
        T = Path(td)
        for it, s in CKPTS:
            for p in ("greedy", "full"):
                c = json.loads((D8D / p / f"s{s}.json").read_text(encoding="utf-8"))
                res = c["results"]
                low = [{**x, "k": -4, "s": x["s"] - 0.2} for x in res if x["k"] == 0]
                d = T / f"pv2-it{it}" / p
                d.mkdir(parents=True)
                if p == "greedy":
                    (d / f"s{s}.json").write_text(json.dumps({**c, "results": res + low}), encoding="utf-8")
                else:
                    (d / f"s{s}-lo.json").write_text(json.dumps({**c, "results": [x for x in res if x["k"] == 0] + low}), encoding="utf-8")
                    (d / f"s{s}-hi.json").write_text(json.dumps({**c, "results": [x for x in res if x["k"] in (4, 8)]}), encoding="utf-8")
        D8L = T
        try:
            mine = read()
        finally:
            D8L = keep
    theirs = read_d([21, 22])
    num = r"([+-]\d\.\d{4}) \((\d\.\d{4})\)"

    def d8l_nums(line):            # greedy +4-0, +8-+4; full +4-0, +8-+4; search-greedy +4-0, +8-+4
        g = re.search(rf"greedy \+4 minus 0 {num}, \+8 minus \+4 {num}", line).groups()
        f = re.search(rf"full width \+4 minus 0 {num}, \+8 minus \+4 {num}", line).groups()
        d = re.search(rf"search minus greedy \+4 minus 0 {num}, \+8 minus \+4 {num}", line).groups()
        return g + f + d

    def d8d_nums(line):
        a = re.search(rf"\+4 minus 0 greedy {num}, full width {num}, search minus greedy {num} \| \+8 minus \+4 greedy {num}, full width "
                      rf"{num}, search minus greedy {num}", line).groups()
        return a[0:2] + a[6:8] + a[2:4] + a[8:10] + a[4:6] + a[10:12]

    def pooled_nums(line):
        p4 = re.search(rf"\+4 minus 0: greedy {num}, full width {num}, search minus greedy {num}", line).groups()
        p8 = re.search(rf"\+8 minus \+4: greedy {num}, full width {num}, search minus greedy {num}", line).groups()
        return p4[0:2] + p8[0:2] + p4[2:4] + p8[2:4] + p4[4:6] + p8[4:6]
    ok = []
    for (it, s), sd in zip(CKPTS, ("9701", "9702")):
        m = [l for l in mine if l.startswith(f"pv2-it{it}, over")]
        t = [l for l in theirs if l.startswith(f"deal seed {sd}")]
        ok.append(bool(m and t) and d8l_nums(m[0]) == d8d_nums(t[0]))
    mp = [l for l in mine if l.startswith("pooled over the checkpoints")]
    tp = [l for l in theirs if l.startswith("pooled over the seeds")]
    ok.append(bool(mp and tp) and pooled_nums(mp[0]) == d8d_nums(tp[0]))
    best = lambda lines: [re.findall(r"(greedy|full) best ([+-]\d)", l) for l in lines if "own basic Energy" in l]
    same_best = best(mine) == best(theirs)
    line = (f"the reader's check, rerun {__import__('time').strftime('%Y-%m-%d %H:%M')} after its last change (D8d's own cells as D8l's two "
            f"checkpoints, the searched arm split into the two stage files, a -4 level added below level 0): per deal seed and pooled, "
            f"greedy and full width +4 minus 0 and +8 minus +4 and search minus greedy identical to D8d's printed lines: "
            f"{all(ok)} (9701 {ok[0]}, 9702 {ok[1]}, pooled {ok[2]}); best levels identical: {same_best}")
    CHECK.write_text(line + "\n", encoding="utf-8")
    return [line]


def main(argv=None) -> None:
    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] == ["--run"]:
        run(argv)
    elif argv[:1] == ["--check"]:
        emit(check())
    elif argv[:1] == ["--read"]:
        emit(read())
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()

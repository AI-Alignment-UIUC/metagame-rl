"""Plan row D8h2 (research 19:48 CT 12-01, widened 20:27; read beside P17's V-re): pilot-v2's archived checkpoints 49, 74, 124, 149
and 174 (between its 99 and 199) and 224, 249, 274, 299 and 324 (its late training) on D8h's bench exactly (D8c's 8 lists in their
field, levels -4 to +8, the same 6,624 deals, clock 20-45, greedy on both seats), each with A216's precondition and its head to head
against C49-sd at 199 on the lists' mirrors; D8h's 24, 99 and 199 and D8c's 349 reused. Evaluation only.

The reader runs D8h's per-checkpoint code (rl/energy_bench.py read_h, copied unchanged) over D8h's judges first, in D8h's order and from
the same bootstrap draws, so their lines reproduce D8h's printed ones exactly, then over this row's checkpoints. Then: pilot-v2's E along
its training on the games axis (games from its archived log), the change between neighbouring checkpoints, and the row's two bands
(the fall's timing; the late level).

  .venv/Scripts/python -m rl.d8h2_bench --read
"""
import json
import math
import sys
from pathlib import Path

import numpy as np

from rl.energy_bench import BOOT, D8C, D8H, D8H_JUDGES, LV8, OUT, cells_of, h2h_h, vertex_on
from rl.outcome_head import emit

ROOT = Path(__file__).resolve().parent.parent
D8H2 = ROOT / "runs/D8h2"
ARCH = "runs/archive-2026-11/pilot-v2"
NEW = [49, 74, 124, 149, 174, 224, 249, 274, 299, 324]
JUDGES = {f"pv2-it{i:03d}": f"{ARCH}/model_it{i:05d}.pt" for i in NEW}
LATE = [199, 224, 249, 274, 299, 324, 349]


def h2h_new(name: str) -> str:
    """This row's checkpoint against C49-sd at 199 on the lists' mirrors (seeds 9201 and 9202), as rl/energy_bench.py h2h_h reads D8h's."""
    dec = won = 0
    for g in (9201, 9202):
        f = D8H2 / "h2h" / f"{name}-start-s{g}.json"
        if not f.exists():
            return "not played"
        d = [x for x in json.loads(f.read_text(encoding="utf-8"))["results"] if x["winner"] in (1, 2)]
        dec += len(d)
        won += sum(x["winner"] == x["iSeat"] for x in d)
    h = won / max(dec, 1)
    return f"{h:.4f} (SE {math.sqrt(h * (1 - h) / max(dec, 1)):.4f}; {dec} decisive games)"


def games_at() -> dict:
    """pilot-v2's cumulative training games after each iteration, from its archived log."""
    cum, g = {}, 0
    for line in open(ROOT / ARCH / "log.jsonl", encoding="utf-8"):
        if line.strip():
            r = json.loads(line)
            if "iteration" in r and "games" in r:
                g += r["games"]
                cum[r["iteration"]] = g
    return cum


def deckout(d: Path, seeds: list) -> float:
    """The share of the bench's level-0 games (the lists as their players built them) that end by deck-out (P13's reader's measure)."""
    r0 = [x for f in (d / f"s{s}.json" for s in seeds) if f.exists() for x in json.loads(f.read_text(encoding="utf-8"))["results"]
          if not x["error"] and x["k"] == 0]
    return sum(x.get("ending") == "deck-out" for x in r0) / max(len(r0), 1)


def point_E(names: list, seeds: list = (1, 2)) -> dict:
    """Each judge's E on D8h's bench as read() prints it (the point estimate, which takes no bootstrap draw), for the judges read so far:
    D8h's names in runs/D8h, this row's in runs/D8h2, pv2-it349 from D8c's cells, C49-sd at 199 as "c49-it199" (its D8 and D8b cells)."""
    seeds = list(seeds)
    c49 = cells_of([(s, OUT / f"s{s}.json") for s in seeds] + [(s, ROOT / "runs" / "D8b" / f"s{s}.json") for s in seeds], seeds)
    full = lambda dl: all(q in dl for q in LV8)
    where = {**{n: D8H / n for n in D8H_JUDGES}, "pv2-it349": D8C / "pilot-v2", **{n: D8H2 / n for n in JUDGES}}
    out = {}
    for name in names:
        # C49-sd at 199 is read on the bench's own deals, those it shares with D8c's pilot-v2 cells, as every line prints it (+6.34)
        ref = cells_of([(s, where["pv2-it349"] / f"s{s}.json") for s in seeds], seeds) if name == "c49-it199" else None
        cells = c49 if name == "c49-it199" else cells_of([(s, where[name] / f"s{s}.json") for s in seeds], seeds)
        base = ref if ref is not None else cells
        common = {bi: sorted(k for k, dl in base.get(bi, {}).items() if full(dl) and full(c49.get(bi, {}).get(k, {}))) for bi in range(8)}
        common = {bi: v for bi, v in common.items() if len(v) >= 20}
        if len(common) < 8:
            continue
        out[name] = float(np.mean([vertex_on(LV8, dict(zip(LV8, np.array([[cells[bi][k][q] for q in LV8] for k in ks]).mean(0))))[0]
                                   for bi, ks in common.items()]))
    return out


def queue_rule() -> dict:
    """D8h2's queue rule (its band_null, written 20:31 CT 12-01 before D8h2 reads; A223 note of 20:29): c = C49-sd's mean over its
    checkpoints 129, 159 and 199; r = pilot-v2's mean at 149, 174 and 199 (P17's anchor); r_late = its mean at 274, 299, 324 and 349.
    (1) r and r_late both within 1 card of c: V-free does not run, V-re stops at 273,000 games, the walk returns to Evan. (2) r within 1
    card of c but r_late 1.5 cards or more below it: V-re continues to 474,000 games, read on its last three readouts against r_late,
    and V-free waits. (3) otherwise P17 reads as amended. Returns {} until every checkpoint it needs is read."""
    need = ["c49-it129", "c49-it159", "c49-it199", "pv2-it149", "pv2-it174", "pv2-it199", "pv2-it274", "pv2-it299", "pv2-it324", "pv2-it349"]
    E = point_E(need)
    if any(n not in E for n in need):
        return {}
    c = float(np.mean([E["c49-it129"], E["c49-it159"], E["c49-it199"]]))
    r = float(np.mean([E["pv2-it149"], E["pv2-it174"], E["pv2-it199"]]))
    r_late = float(np.mean([E["pv2-it274"], E["pv2-it299"], E["pv2-it324"], E["pv2-it349"]]))
    r_474 = float(np.mean([E["pv2-it299"], E["pv2-it324"], E["pv2-it349"]]))   # case (2)'s reference, matched to 393k-474k (research 20:44)
    # the auditor's 20:45 change (D8h2's audit cell): with r within 1 card of c every outcome is (1)'s action or (2); rule (3) applies
    # only when r is more than 1 card below c. The two zones no rule names (r, or r_late with r near c, more than a card above c) cannot
    # occur with 199 at +3.90 and 349 at +2.87 read; they take (1)'s action, printed as such (implementation's reading).
    if abs(r - c) <= 1 and abs(r_late - c) <= 1:
        code, text = 1, ("(1) r and r_late both within 1 card of c: no lineage here prices the lists nearer their count, so V-free does not run, "
                         "V-re stops at 273,000 games, and the walk returns to Evan with D8h2's curve and the A3 conditions")
    elif abs(r - c) <= 1 and r_late <= c - 1.5:
        code, text = 2, ("(2) r within 1 card of c but r_late 1.5 cards or more below it: pilot-v2 grew less biased only past V-re's budget, so "
                         "V-re continues to 474,000 games before its verdict, its last three readouts (393,000-474,000) read against "
                         "pilot-v2's mean at 299, 324 and 349, matched on the games axis (A224, 20:49), and V-free waits")
    elif abs(r - c) <= 1 and r_late < c - 1:
        code, text = 4, ("(1)'s action (the auditor's 20:45 zone): r within 1 card of c and r_late 1 to 1.5 cards below it, the late difference "
                         "between, no claim: V-free does not run, V-re stops at 273,000 games, and the walk returns to Evan")
    elif r < c - 1:
        code, text = 3, "(3) r more than 1 card below c: P17 reads as amended (the mean of V-re's 200,000-273,000 readouts against r)"
    else:
        code, text = 5, ("(1)'s action (implementation's reading of a zone no rule names): r, or r_late with r near c, more than 1 card above c, "
                         "so pilot-v2 prices the lists no nearer than C49-sd here: V-free does not run, V-re stops at 273,000 games")
    return {"c": c, "r": r, "r_late": r_late, "r_474": r_474, "code": code, "text": text, "E": E}


def read(seeds: list = (1, 2)) -> list:
    seeds = list(seeds)
    rng = np.random.default_rng(0)
    c49 = cells_of([(s, OUT / f"s{s}.json") for s in seeds] + [(s, ROOT / "runs" / "D8b" / f"s{s}.json") for s in seeds], seeds)
    full = lambda dl: all(q in dl for q in LV8)
    src = {n: (D8H / n, p) for n, p in D8H_JUDGES.items()}                 # D8h's order: its bootstrap draws and lines reproduce
    src["pv2-it349"] = (D8C / "pilot-v2", "runs/baseline/pilot-v2/model_it00349.pt, D8c's cells")
    src.update({n: (D8H2 / n, p) for n, p in JUDGES.items()})
    cum = games_at()
    L = [f"D8h2: D8h's bench exactly (the 8 lists in the lists' field, levels -4 to +8, 18 deals a field deck, deal seeds {seeds}) judged "
         f"along pilot-v2's archived checkpoints; D8h's judges first, in its order and from its bootstrap draws, then this row's "
         f"{', '.join(str(i) for i in NEW)}; evaluation only, pilot-v2 a diagnostic judge"]
    res = {}
    for name, (d, path) in src.items():
        # rl/energy_bench.py read_h's per-checkpoint block, unchanged
        cells = cells_of([(s, d / f"s{s}.json") for s in seeds], seeds)
        common = {bi: sorted(k for k, dl in cells.get(bi, {}).items() if full(dl) and full(c49.get(bi, {}).get(k, {}))) for bi in range(8)}
        common = {bi: v for bi, v in common.items() if len(v) >= 20}
        if len(common) < 8:
            L.append(f"{name} ({path}): {len(common)} of 8 lists with 20 or more deals shared with C49-sd, not read")
            continue
        d4 = np.array([cells[bi][k][-4] - cells[bi][k][0] for bi, ks in common.items() for k in ks])
        per = [np.array([cells[bi][k][-4] - cells[bi][k][0] for bi, ks in common.items() for k in ks if k[0] == s]) for s in seeds]
        pm, pse = float(d4.mean()), float(d4.std(ddof=1) / math.sqrt(len(d4)))
        ok = pm < -2 * pse and all(np.sign(x.mean()) == np.sign(pm) for x in per)
        idx = {bi: [rng.integers(len(v), size=len(v)) for _ in range(BOOT)] for bi, v in common.items()}

        def E_of(cl, boot=None):
            vs = []
            for bi, ks in common.items():
                M = np.array([[cl[bi][k][q] for q in LV8] for k in ks])
                vs.append(vertex_on(LV8, dict(zip(LV8, (M if boot is None else M[idx[bi][boot]]).mean(0))))[0])
            return float(np.mean(vs))
        Ep, Ec = E_of(cells), E_of(c49)
        Bp, Bc = np.array([E_of(cells, b) for b in range(BOOT)]), np.array([E_of(c49, b) for b in range(BOOT)])
        lp, hp = np.percentile(Bp, [2.5, 97.5])
        lc, hc = np.percentile(Bc, [2.5, 97.5])
        res[name] = (Ep, lp, hp, Ec, lc, hc, ok)
        h = h2h_h(name) if name in D8H_JUDGES else "0.6744 (D8c)" if name == "pv2-it349" else h2h_new(name)
        seeds_txt = " ".join(f"{x.mean():+.4f}" for x in per)
        L.append(f"{name}: precondition (A216) level -4 minus level 0 pooled {pm:+.4f} (SE {pse:.4f}), per seed {seeds_txt}, passes {ok} | "
                 f"E {Ep:+.2f} cards (95% {lp:+.2f} to {hp:+.2f}) | C49-sd at 199 on the same {sum(len(v) for v in common.values())} deals "
                 f"{Ec:+.2f} (95% {lc:+.2f} to {hc:+.2f}) | minus C49-sd at 199 {Ep - Ec:+.2f} (SE {float(np.std(Bp - Bc, ddof=1)):.2f}) | "
                 f"head to head against C49-sd at 199 {h}"
                 + (f" | the lists' games ending by deck-out {deckout(d, seeds):.3f}" if name in JUDGES else ""))
    E = {int(n[-3:]): res[n] for n in res if n.startswith("pv2-")}
    its = sorted(E)
    L.append("pilot-v2's E along its training (iteration, games after it, E): "
             + " | ".join(f"{i} ({cum.get(i, 0):,}) {E[i][0]:+.2f}" + ("" if E[i][6] else " (no vertex)") for i in its))
    steps = [(a, b, E[b][0] - E[a][0]) for a, b in zip(its, its[1:])]
    if len(steps) >= 2:
        ch = np.array([x for *_, x in steps])
        L.append("the change between neighbouring checkpoints: " + " | ".join(f"{a} to {b} {x:+.2f}" for a, b, x in steps)
                 + f" | largest |change| {float(np.abs(ch).max()):.2f}, SD of the changes {float(ch.std(ddof=1)):.2f} (the noise P17's "
                 f"reproduction is read against, the row)")
    if 99 in E:
        e99, lo99 = E[99][0], E[99][1]
        early = [i for i in (124, 149) if i in E and E[i][0] <= e99 - 1.5 and E[i][2] < lo99]
        late = all(i in E and abs(E[i][0] - e99) <= 1 for i in (124, 149, 174))
        timing = (f"R-early-fall: E at {' and '.join(map(str, early))} at least 1.5 cards below 99's {e99:+.2f} with the intervals apart, "
                  f"so pilot-v2's fall began by about {cum.get(early[0], 0):,} games, near V-re's timing" if early else
                  f"R-late-fall: E at 124, 149 and 174 all within 1 card of 99's {e99:+.2f}, so pilot-v2 fell only after about "
                  f"{cum.get(174, 0):,} games" if late else "between, no claim")
        L.append(f"D8h2 band, the fall's timing: {timing}")
    have = [i for i in LATE if i in E]
    swing = [i for i in LATE[1:-1] if i in E and E[i][0] >= 5.5]
    if swing:
        level = (f"R-swinging: E at {', '.join(map(str, swing))} at +5.5 or above, so pilot-v2's +3.90 and +2.87 are partly low points on a "
                 f"moving curve and the walk's premise weakens to an average to be measured")
    elif len(have) == len(LATE) and all(E[i][0] <= 4.5 for i in LATE):
        level = "R-stable-low: every checkpoint from 199 to 349 at +4.5 or below, so pilot-v2's smaller bias holds over its late training"
    else:
        level = "between, no claim" + ("" if len(have) == len(LATE) else f" (read so far: {', '.join(map(str, have))})")
    L.append(f"D8h2 band, the late level: {level}")
    # the auditor's noise floors (20:28): C49-sd along its checkpoints, and its recipe between readouts 40,000 games apart (P12's arm A)
    if "c49-it129" in res and "c49-it159" in res:
        cs = [res["c49-it129"][0], res["c49-it159"][0], res["c49-it129"][3]]
        L.append(f"beside, C49-sd along its checkpoints (D8h): 129 {cs[0]:+.2f} | 159 {cs[1]:+.2f} | 199 {cs[2]:+.2f} | changes "
                 f"{cs[1] - cs[0]:+.2f}, {cs[2] - cs[1]:+.2f}")
    try:
        import rl.p13_bench as p13
        _, ra, _ = p13.arm_read("A", p13.P12, c49)
        ea = [ra[g]["E"] for g in sorted(ra)]
        L.append("beside, C49-sd's recipe between readouts 40,000 games apart (P12's arm A, P13's reader): "
                 + " | ".join(f"{g:,} {ra[g]['E']:+.2f}" for g in sorted(ra))
                 + " | changes " + ", ".join(f"{b - a:+.2f}" for a, b in zip(ea, ea[1:])))
    except Exception as x:                                   # a reader beside the row's bands: never stop the readout for it
        L.append(f"beside, P12's arm A between readouts: not read ({type(x).__name__}: {x})")
    q = queue_rule()
    if q:
        L.append(f"D8h2 queue rule (written 20:31 CT before D8h2 reads): c (C49-sd at 129, 159, 199) {q['c']:+.2f} | r (pilot-v2 at 149, 174, "
                 f"199) {q['r']:+.2f} | r_late (pilot-v2 at 274, 299, 324, 349) {q['r_late']:+.2f} | {q['text']}")
    else:
        L.append("D8h2 queue rule: not read yet (it needs pilot-v2's 149, 174, 274, 299 and 324 judged)")
    return L


def main(argv=None) -> None:
    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] == ["--read"]:
        emit(read())
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()

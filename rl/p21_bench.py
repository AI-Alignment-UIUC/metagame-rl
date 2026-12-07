"""Plan rows P21 and P22 (research after V7's read, 11:45 CT 12-04; P21 approved, P22 approved with its gate, the auditor's A235 note
11:46 CT): one run of three arms resumed from V-free at 474,000 games (runs/P17/Vfree, iteration 297) on the spec's game (untimed):
  U1: --deckout-win 1 (the spec's payoff), V-free's own practice file     P21's treatment, P22's control
  U0: --deckout-win 0 (V-free's recipe continued), the same file           P21's control
  L1: --deckout-win 1, P13 arm L's matchups (the human-free loop's decks)  P22's treatment (its gate passed, runs/P21/gate.txt)
P17's V-free command but for these, the resume and --workers 5; the same per-iteration seeds in every arm. After each stage each arm's
checkpoint is read on V7's exact untimed bench (runs/P21/<arm>/st<k>). U1 minus U0 reads P21, L1 minus U1 reads P22; L1 is never read
against U0 (two things vary). Evaluation of training only; the lists judge and seed nothing.

  .venv/Scripts/python -m rl.p21_bench --read                 the readout (stages read so far) and, after stage 3, the bands
  .venv/Scripts/python -m rl.p21_bench --failed <from-it>     exit 1 if an arm failed since that iteration (errors, cuts, entropy, NaN)
  .venv/Scripts/python -m rl.p21_bench --moving               after stage 2: exit 1 if nothing moves (the row's stop then and there)
  .venv/Scripts/python -m rl.p21_bench --h2h <arm> <ref> <seed>   the arm against the ref arm on the lists' mirrors, untimed
"""
import json
import math
import sys
from pathlib import Path

import numpy as np

from rl.v7_bench import AA, ROOT, by_level, cells, ci, endings, fmt, paired, rows

P21 = ROOT / "runs/P21"
ARMS = ("U1", "U0", "L1")
PAIRS = (("P21", "U1", "U0"), ("P22", "L1", "U1"))       # (row, treatment, control): never L1 against U0
START_IT = 297                                           # V-free's last iteration; the arms train from 298
VFREE_V7 = ROOT / "runs/V7/U/V-free"                     # V-free's own untimed cells (V7: +6.31)


def log_rows(arm: str, after: int = START_IT) -> list:
    f = P21 / arm / "log.jsonl"
    if not f.exists():
        return []
    return [r for r in (json.loads(l) for l in f.read_text(encoding="utf-8").splitlines() if l.strip())
            if r.get("iteration", -1) > after and "games" in r]


def training(arm: str, after: int = START_IT) -> dict:
    """The arm's training games since `after`: count, ending shares, cut and error shares, mean entropy, last iteration."""
    rs = log_rows(arm, after)
    g = sum(r["games"] for r in rs)
    e = lambda k: sum(r.get("endings", {}).get(k, 0) for r in rs) / max(g, 1)
    return {"games": g, "deckout": e("deck-out"), "prizes": e("prizes"), "nopkm": e("no-pokemon"),
            "cut": sum(r.get("cut", 0) for r in rs) / max(g, 1), "errors": sum(r.get("errors", 0) for r in rs) / max(g, 1),
            "entropy": float(np.mean([r["entropy"] for r in rs])) if rs else float("nan"),
            "last": rs[-1]["iteration"] if rs else None, "iterations": len(rs)}


def failure(arm: str, after: int) -> str:
    """The row's training-failure rule since `after`: a non-finite logged value, entropy under 0.1, game errors over 2%, or games cut
    at the engine's step limit over 1% (charter T4 condition 2)."""
    rs = log_rows(arm, after)
    for r in rs:
        bad = [k for k, v in r.items() if isinstance(v, float) and not math.isfinite(v)]
        if bad:
            return f"non-finite {bad[0]} at iteration {r['iteration']}"
        if r.get("entropy", 1) < 0.1:
            return f"entropy {r['entropy']:.4f} at iteration {r['iteration']}"
    t = training(arm, after)
    if t["errors"] > 0.02:
        return f"game errors {t['errors']:.4f} of training games"
    if t["cut"] > 0.01:
        return f"games cut at the step limit {t['cut']:.4f} of training games"
    return ""


def stages(arm: str) -> list:
    return sorted(int(d.name[2:]) for d in (P21 / arm).glob("st*") if d.is_dir() and d.name[2:].isdigit()
                  and all((d / f"s{s}.json").exists() for s in (1, 2)))


def deckout(rs: list):
    """The lists' level-0 games ending by deck-out: share and binomial SE."""
    g = [x for x in rs if x["k"] == 0]
    p = sum(x.get("ending") == "deck-out" for x in g) / max(len(g), 1)
    return p, math.sqrt(p * (1 - p) / max(len(g), 1))


def read() -> list:
    L = ["P21 and P22: three arms resumed from V-free at 474,000 games (iteration 297), untimed, --workers 5, the same per-iteration seeds; "
         "U1 deck-out wins paid 1 on V-free's practice file, U0 paid 0 on it, L1 paid 1 on P13 arm L's matchups; read on V7's exact "
         "untimed bench (games cut at the step limit left out of E); U1 minus U0 is P21, L1 minus U1 is P22"]
    if (P21 / "gate.txt").exists():
        L += [l for l in (P21 / "gate.txt").read_text(encoding="utf-8").splitlines() if l.startswith("P22 gate:")]
    last = {}
    for k in sorted({s for a in ARMS for s in stages(a)}):
        res = {}
        for a in ARMS:
            if k not in stages(a):
                continue
            rs = rows(P21 / a / f"st{k}")
            res[a] = (rs, cells(rs))
            lg = json.loads((P21 / a / f"st{k}" / "stage.json").read_text(encoding="utf-8")) if (P21 / a / f"st{k}" / "stage.json").exists() else {}
            t = training(a)
            p, se = deckout(rs)
            L.append(f"stage {k} {a}: through iteration {lg.get('iteration', t['last'])} ({t['games']:,} training games since V-free; deck-out "
                     f"{t['deckout']:.4f}, prizes {t['prizes']:.4f}, no-pokemon {t['nopkm']:.4f}, cut {t['cut']:.4f}, errors {t['errors']:.4f}, "
                     f"entropy {t['entropy']:.3f}) | bench: the lists' level-0 endings {endings([x for x in rs if x['k'] == 0])}; deck-out {p:.4f} "
                     f"(SE {se:.4f})")
            L.append(f"stage {k} {a} by level: {by_level(rs)}")
            pv = paired(res[a][1], res[a][1])
            if pv:
                L.append(f"stage {k} {a}: E untimed {fmt(pv[0])} ({ci(pv[2])}; {pv[5]} of 8 lists at the +8 edge)")
        for row, t, c in PAIRS:
            if t in res and c in res:
                pv = paired(res[t][1], res[c][1])
                if pv:
                    eu, ec, bu, bc, n, _ = pv
                    se = float(np.std(bu - bc, ddof=1))
                    last[row] = {"k": k, "d": eu - ec, "se": se, "et": eu, "ec": ec, "bt": bu, "bc": bc,
                                 "dt": deckout(res[t][0]), "dc": deckout(res[c][0])}
                    L.append(f"stage {k} {row}: {t} minus {c} {eu - ec:+.2f} (SE {se:.2f}; {n} deals, paired by deal) | the lists' bench "
                             f"deck-out {t} {last[row]['dt'][0]:.4f} against {c} {last[row]['dc'][0]:.4f}")
        for a in res:                                       # beside: each arm against V-free's own untimed cells (V7, +6.31)
            pv = paired(res[a][1], cells(rows(VFREE_V7)))
            if pv:
                L.append(f"stage {k} {a} minus V-free at 474,000 (V7's cells) {pv[0] - pv[1]:+.2f} (SE {float(np.std(pv[2] - pv[3], ddof=1)):.2f})")
    for a in ARMS:
        fl = failure(a, START_IT)
        if fl:
            L.append(f"arm {a}: STOP RULE: training failure ({fl})")
    for row, t, c in PAIRS:                                  # the end heads to head, untimed, on the lists' mirrors
        hh = h2h_share(t, c)
        if hh:
            L.append(f"{row} head to head, untimed, {t} against {c} on the lists' mirrors: {hh[0]:.4f} (SE {hh[1]:.4f}; {hh[2]} decisive games)")
    L += bands(last)
    return L


def interval(b) -> tuple:
    return tuple(np.percentile(b, [2.5, 97.5]))


def bands(last: dict) -> list:
    """The rows' bands, after stage 3 (the row's), on the latest paired read."""
    out = []
    for row, t, c in PAIRS:
        x = last.get(row)
        if not x or x["k"] < 3:
            out.append(f"{row} band: not read (stage 3 not read for both arms)")
            continue
        th = 2 * x["se"] + AA
        lt, ht = interval(x["bt"])
        lc, hc = interval(x["bc"])
        overlap = lt <= hc and lc <= ht
        none_ = abs(x["d"]) <= 1 and overlap
        up_do, down_do = x["dt"][0] > x["dc"][0], x["dt"][0] < x["dc"][0]
        if row == "P21":
            up, down = x["d"] > th and up_do, x["d"] < -th and down_do
            v = ("no claim: an effect band and R-none both hold" if (up or down) and none_ else
                 "R-stall: the spec's payoff pulls the learner toward the stall plan" if up else
                 "R-manage: the payoff teaches the pilot to hold its draw cards; U1 is the base for level P" if down else
                 "R-none: the payoff does not move the price at this budget" if none_ else "between, no claim")
        else:
            down = x["d"] < -th and down_do
            v = ("no claim: R-practice and R-no-practice both hold" if down and none_ else
                 "R-practice: practice on level D's drafted decks teaches the play the lists' decks need" if down else
                 "R-no-practice: these decks do not carry what the lists' pool carried, at this budget" if none_ else "between, no claim")
        out.append(f"{row} band (stage {x['k']}; seed set 1, so an effect band is a lead until set 2): {v} | {t} minus {c} {x['d']:+.2f} "
                   f"(SE {x['se']:.2f}; an effect beyond {th:.2f}) | E {t} {fmt(x['et'])} (95% {lt:+.2f} to {ht:+.2f}), {c} {fmt(x['ec'])} "
                   f"(95% {lc:+.2f} to {hc:+.2f}) | the lists' bench deck-out {t} {x['dt'][0]:.4f} (SE {x['dt'][1]:.4f}), {c} "
                   f"{x['dc'][0]:.4f} (SE {x['dc'][1]:.4f})")
    return out


def moving() -> int:
    """After stage 2 (the row's stop then and there): nothing moves if U1 minus U0 and L1 minus U1 are both within 0.3 cards and the
    three arms' training deck-out shares are within 0.02 of each other. Exit 1 then."""
    ds = []
    for row, t, c in PAIRS:
        pv = paired(cells(rows(P21 / t / "st2")), cells(rows(P21 / c / "st2")))
        if pv is None:
            print(f"P21 moving check: {row} not read at stage 2")
            return 0
        ds.append(pv[0] - pv[1])
    do = [training(a)["deckout"] for a in ARMS]
    still = all(abs(d) <= 0.3 for d in ds) and max(do) - min(do) <= 0.02
    print(f"P21 moving check after stage 2: U1 minus U0 {ds[0]:+.2f}, L1 minus U1 {ds[1]:+.2f}; training deck-out "
          + ", ".join(f"{a} {x:.4f}" for a, x in zip(ARMS, do))
          + (": STOP RULE: nothing is moving (R-none read as a lead)" if still else ": moving, stage 3 runs"))
    return 1 if still else 0


def h2h_share(arm: str, ref: str):
    dec = won = 0
    for g in (9201, 9202):
        f = P21 / "h2h" / "h2h" / f"{arm}-vs-{ref}-s{g}.json"
        if not f.exists():
            return None
        d = [x for x in json.loads(f.read_text(encoding="utf-8"))["results"] if x["winner"] in (1, 2)]
        dec += len(d)
        won += sum(x["winner"] == x["iSeat"] for x in d)
    h = won / max(dec, 1)
    return h, math.sqrt(h * (1 - h) / max(dec, 1)), dec


def h2h(arm: str, ref: str, seed: int) -> None:
    """The arm (slot 1) against the ref arm (slot 0) on the lists' mirrors, untimed: practice_bench's head to head with its clock off."""
    from rl import practice_bench as pb
    pb.CLOCK = 0
    pb.play_cell(f"runs/P21/{arm}/checkpoint.pt", f"{arm}-vs-{ref}", seed, True, 8, ref=f"runs/P21/{ref}/checkpoint.pt", out_dir="runs/P21/h2h")


def main(argv=None) -> None:
    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] == ["--read"]:
        from rl.outcome_head import emit
        emit(read())
    elif argv[:1] == ["--failed"]:
        after = int(argv[1])
        bad = [(a, failure(a, after)) for a in ARMS]
        bad = [(a, f) for a, f in bad if f]
        for a, f in bad:
            print(f"P21 arm {a}: STOP RULE: training failure ({f})")
        sys.exit(1 if bad else 0)
    elif argv[:1] == ["--moving"]:
        sys.exit(moving())
    elif argv[:1] == ["--h2h"]:
        h2h(argv[1], argv[2], int(argv[3]))
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()

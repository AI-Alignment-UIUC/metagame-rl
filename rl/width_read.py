"""P3's read (plan row P3; a reader, no games): the one-turn full-width cell against the top-4 cell of the same leaf on
the same deals (V4's cells), the row's bands as the auditor fixed them (A213 addendum 1), and, from the root lines the
full-width cell keeps (env/agents.js rootLog: per candidate the first field of its key, the policy's log-probability and
its score on each of the 4 shared re-deals; no card named), the policy's probability on the search's best move where
that move sits outside the policy's top 4, split by how many standard errors it is ahead of the policy's first choice
(design P.3's t). Cells are rl.swap_bench's.

  .venv/Scripts/python -m rl.width_read --leaf seat

--arm two reads P3's plain two-turn top-4 cell the same way (runs/P3/record.md, its entry of 11-30): the same bands and
the same comparison with V4's top-4 cell, the horizon varied instead of the width; it keeps no root lines.
"""
import argparse
import glob
import json
import math

import numpy as np

from rl.outcome_head import emit
from rl.swap_bench import ROOT, load, stats

T_BINS = ((-math.inf, 2, "t under 2"), (2, 4, "t 2-4"), (4, 10, "t 4-10"), (10, math.inf, "t 10+"))
# the arm's name, what it varies against V4's top-4 cell, its effect reading and its null reading
ARMS = {"full": ("full-width", "width", "the root's width moves the judge", "top-4 stands in for full width"),
        "two": ("two-turn", "horizon", "the second turn moves the judge", "one-turn top-4 stands in for two-turn")}


def arm_cell(arm: str, leaf: str, s: int):
    """The arm's cell at deal seed s, or None if none is on file. The two-turn arm runs a direction a stage (768 games):
    seeds 1-2 need both directions, seeds 3-4 the minus direction only (change 5); the parts are merged into one cell, and
    stage_seconds, the longest part, is what the 30-minute stop rule reads."""
    if arm == "full":
        pf = f"runs/P3/full-{leaf}-s{s}.json"
        return load(pf) if (ROOT / pf).exists() else None
    want = ("minus", "plus") if s in (1, 2) else ("minus",)
    parts = [load(p) for p in (f"runs/P3/two-{leaf}-s{s}-{dr}.json" for dr in want) if (ROOT / p).exists()]
    if not parts:
        return None
    ss = {}
    for p in parts:
        for q, v in (p.get("search_stats") or {}).items():
            ss[q] = ss.get(q, 0) + v
    return {"results": [x for p in parts for x in p["results"]], "dirs": [d for p in parts for d in p["dirs"]],
            "games": sum(p["games"] for p in parts), "seconds": round(sum(p["seconds"] for p in parts), 1),
            "stage_seconds": max(p["seconds"] for p in parts), "search_stats": ss,
            "complete": len(parts) == len(want) and all(p["complete"] for p in parts)}


def by_list(cell: dict, dr: str) -> dict:
    """Each list's share of its decisive games in one direction."""
    c = {}
    for x in cell["results"]:
        if x["dir"] == dr and x["winner"] in (1, 2):
            w = c.setdefault(x["list"], [0, 0])
            w[0] += x["winner"] == x["iSeat"]
            w[1] += 1
    return {k: w / n for k, (w, n) in c.items()}


def line(name: str, cell: dict) -> str:
    st, se = stats(cell), cell.get("search_stats") or {}
    n = max(se.get("searches", 0), 1)
    return (f"{name}: games {st['games']} errors {st['errors']} seconds {cell['seconds']} ({st['games'] / max(cell['seconds'], 1):.2f} games/s) | "
            f"ends time {st['time']:.4f} prizes {st['prizes']:.4f} deck-out {st['deck-out']:.4f} no-pokemon {st['no-pokemon']:.4f} | "
            + " ".join(f"M_{dr} {st[f'M_{dr}']:.4f} (SE {st[f'M_{dr}_se']:.4f})" for dr in ("minus", "plus") if f"M_{dr}" in st)
            + f" | searched {se.get('searches', 0):.0f} moved off the policy's best {se.get('changed', 0) / n:.4f} options a decision {se.get('cands', 0) / n:.2f} "
            f"capped {se.get('capped', 0):.0f} of {se.get('lines', 0):.0f} lines ({se.get('capped', 0) / max(se.get('lines', 0), 1):.5f})")


def band(m: float, se: float, m_plus: float) -> str:
    """The row's bands (A213 addendum 1, change 1): they no longer overlap."""
    lo, hi = m - 2 * se, m + 2 * se
    return ("effect side" if lo > 0.48 and hi >= 0.50 and m_plus >= 0.5 else "null side" if hi < 0.50 else "between") + f" ({lo:.4f} to {hi:.4f})"


def level(S: list) -> tuple:
    """Several cells' M_minus: the mean and SE = the larger of the seeds' spread / sqrt(n) and the pooled printed SE."""
    v = np.array([s["M_minus"] for s in S])
    spread = float(v.std(ddof=1) / math.sqrt(len(v))) if len(v) > 1 else float("nan")
    pooled = float(math.sqrt(sum(s["M_minus_se"] ** 2 for s in S)) / len(v))
    return float(v.mean()), max(pooled, spread if len(v) > 1 else 0.0), spread, pooled


def t_of(d: dict, a: int) -> tuple:
    """Design P.3's t of candidate a against the policy's first choice (candidate 0) on the shared re-deals, with one sd
    pooled over every candidate's paired differences, and the pooled degrees of freedom (under 4: no target)."""
    ref, ss, df, xa = d["s"][0], 0.0, 0, None
    for c in range(1, len(d["s"])):
        x = [v - r for v, r in zip(d["s"][c], ref) if v is not None and r is not None]
        if x:
            m = sum(x) / len(x)
            ss += sum((z - m) ** 2 for z in x)
            df += len(x) - 1
            if c == a:
                xa = x
    if xa is None or df < 4:
        return None, df
    return (sum(xa) / len(xa)) / max(math.sqrt(ss / df) / math.sqrt(len(xa)), 0.01), df


def split_half(d: dict):
    """The best move on re-deals 1-2 by the search's own rule (highest mean, the earlier candidate on a tie). None unless it
    is outside the policy's top 4 and it and the policy's first choice both have re-deals 3-4; else the sign of its lead there."""
    m12 = [sum(r[:2]) / 2 if None not in r[:2] else None for r in d["s"]]
    if m12[0] is None:
        return None
    b = max((i for i, m in enumerate(m12) if m is not None), key=lambda i: (m12[i], -i))
    if b < 4 or None in d["s"][b][2:4] or None in d["s"][0][2:4]:
        return None
    return float(np.sign(sum(d["s"][b][2:4]) - sum(d["s"][0][2:4])))


def quart(p: list) -> str:
    q = np.quantile(p, [0.25, 0.5, 0.75])
    return f"lower quartile {q[0]:.2e} median {q[1]:.2e} upper quartile {q[2]:.2e}"


def root_lines(leaf: str, seeds: list, searches: float) -> list:
    files = [f for s in seeds for f in sorted(glob.glob(str(ROOT / f"runs/P3/lines-full-{leaf}-s{s}-*.jsonl")))]
    if not files:
        return ["root lines: none kept"]
    n, out4, bins, nodf, halves = 0, [], {b[2]: [] for b in T_BINS}, 0, []
    for f in files:
        with open(f, encoding="utf-8") as fh:
            for raw in fh:
                d = json.loads(raw)
                n += 1
                h = split_half(d)
                if h is not None:
                    halves.append(h)
                a = d["best"]
                if a < 4:
                    continue
                rec = (math.exp(d["lp"][a]), d["k"][a] == "trainer")
                out4.append(rec)
                t, _ = t_of(d, a)
                if t is None:
                    nodf += 1
                else:
                    bins[next(name for lo, hi, name in T_BINS if lo <= t < hi)].append(rec)
    L = [f"root lines ({len(files)} files): {n} decisions with more than 4 candidates of {searches:.0f} searched ({n / max(searches, 1):.4f}); the search's best move is "
         f"outside the policy's top 4 at {len(out4)} ({len(out4) / max(searches, 1):.4f} of searched)"]
    for name, v in bins.items():
        L.append(f"outside the top 4, {name} against the policy's first choice: {len(v)} ({len(v) / max(searches, 1):.4f} of searched)"
                 + (f" | its policy probability: {quart([p for p, _ in v])} | Trainer plays {np.mean([t for _, t in v]):.4f}" if v else ""))
    L.append(f"outside the top 4, no t (fewer than 4 pooled degrees of freedom): {nodf}")
    if out4:
        p = [x for x, _ in out4]
        q25, q50 = np.quantile(p, [0.25, 0.5])
        L.append(f"outside the top 4, every t: its policy probability: {quart(p)} | under 0.01 at {np.mean(np.array(p) < 0.01):.4f} | Trainer plays "
                 f"{np.mean([t for _, t in out4]):.4f} | P7's clip ln(1 / p) rounded up: {math.ceil(math.log(1 / q25))} from the lower quartile (design P.3), "
                 f"{math.ceil(math.log(1 / q50))} from the median")
    if halves:
        h = np.array(halves)
        L.append(f"split half, no assumption: where the best move on re-deals 1-2 is outside the top 4 ({len(h)} decisions), on re-deals 3-4 it beats the policy's "
                 f"first choice at {np.mean(h > 0):.4f}, ties {np.mean(h == 0):.4f}, loses {np.mean(h < 0):.4f} (0.5 or less if it is noise)")
    return L


def read(leaf: str, arm: str = "full") -> list:
    name, what, eff, null = ARMS[arm]
    L = []
    v4 = {s: stats(load(f"runs/V4/{leaf}-s{s}.json")) for s in (1, 2, 3, 4) if (ROOT / f"runs/V4/{leaf}-s{s}.json").exists()}
    if len(v4) < 4:
        return [f"STOP: V4's four top-4 cells of the {leaf} leaf are not all on file, so the band's SE is not fixed"]
    noise = float(np.std([s["M_minus"] for s in v4.values()], ddof=1))
    L.append(f"noise: M_minus over V4's 4 top-4 cells ({leaf} leaf) {' '.join(f'{s['M_minus']:.4f}' for s in v4.values())} sd {noise:.4f} "
             f"(printed SE {' '.join(f'{s['M_minus_se']:.4f}' for s in v4.values())})")
    ck = ROOT / f"runs/P3/top4-check-{leaf}-s1.json"                 # change 3: the top-4 arm rerun after the env edit, the logging option on
    if ck.exists():
        key = lambda g: (g["list"], g["dir"], g["v"], g["seed"], g["iSeat"])
        C, T = load(str(ck)), load(f"runs/V4/{leaf}-s1.json")
        A, B = ({key(g): (g["winner"], g["ending"]) for g in c["results"]} for c in (C, T))
        both = sorted(set(A) & set(B))
        same = sum(A[k] == B[k] for k in both) / max(len(both), 1)
        ls = {g["list"] for g in C["results"]}
        a, b = by_list(C, "minus"), by_list({"results": [g for g in T["results"] if g["list"] in ls]}, "minus")
        L.append(f"rerun check (top-4, {leaf} leaf, seed 7101, after the env edit, the logging option on): {len(both)} games on V4's deals, same winner and ending "
                 f"in {sum(A[k] == B[k] for k in both)} ({same:.4f}) | " + ("at least 0.99: play is unchanged and repeatable" if same >= 0.99 else
                 f"under 0.99: run-to-run noise, which the {what} difference is read against; M_minus on these {len(ls)} lists: rerun "
                 f"{np.mean(list(a.values())):.4f} against stored {np.mean(list(b.values())):.4f} ({np.mean(list(a.values())) - np.mean(list(b.values())):+.4f})"))
    else:
        L.append("rerun check: NOT RUN (the record's change 3)")
    F, D, per_list, searches, done = {}, {}, {"minus": {}, "plus": {}}, 0.0, []
    for s in (1, 2, 3, 4):
        cell = arm_cell(arm, leaf, s)
        if cell is None:
            continue
        T = load(f"runs/V4/{leaf}-s{s}.json")
        if not cell["complete"]:
            L.append(f"s{s} {name}: not complete ({cell['games']} games), not read")
            continue
        F[s] = st = stats(cell)
        done.append(s)
        L += [line(f"s{s} {name} ({leaf} leaf)", cell), line(f"s{s} top-4 ({leaf} leaf, V4's cell)", T)]
        fs = cell.get("search_stats") or {}
        searches += fs.get("searches", 0)
        if fs.get("capped", 0) > 0.01 * max(fs.get("lines", 0), 1) or cell.get("stage_seconds", cell["seconds"]) > 1800:
            L.append(f"STOP RULE: s{s} {name} has lines cut at maxSteps over 1% or took over 30 minutes")
        if "M_plus" in st:
            L.append(f"s{s} {name}, the row's band: M_minus {st['M_minus']:.4f} +- 2 x {max(st['M_minus_se'], noise):.4f}, M_plus {st['M_plus']:.4f} | "
                     + band(st["M_minus"], max(st["M_minus_se"], noise), st["M_plus"]))
        key = lambda g: (g["list"], g["dir"], g["v"], g["seed"], g["iSeat"])
        A, B = ({key(g): g for g in c["results"]} for c in (cell, T))
        both = sorted(set(A) & set(B))
        dt = np.array([(A[k]["ending"] == "time") - (B[k]["ending"] == "time") for k in both], float)
        D[s] = {"time": float(dt.mean())}
        txt = f"s{s} {name} minus top-4, same deals ({len(both)} games): time-ending share {D[s]['time']:+.4f} (paired SE {dt.std(ddof=1) / math.sqrt(len(dt)):.4f})"
        for dr in ("minus", "plus"):
            a, b = by_list(cell, dr), by_list(T, dr)
            ks = sorted(set(a) & set(b))
            if not ks or dr not in cell["dirs"]:
                continue
            v = np.array([a[k] - b[k] for k in ks])
            per_list[dr][s] = dict(zip(ks, v))
            D[s][f"M_{dr}"] = float(v.mean())
            txt += f" M_{dr} {v.mean():+.4f} (paired SE over {len(v)} lists {v.std(ddof=1) / math.sqrt(len(v)):.4f})"
        L.append(txt)
    if not done:
        return L
    two = [s for s in (1, 2) if s in F]
    m_plus = float(np.mean([F[s]["M_plus"] for s in two])) if two else float("nan")
    if len(two) == 2:
        sides = [band(F[s]["M_minus"], max(F[s]["M_minus_se"], noise), F[s]["M_plus"]).split(" (")[0] for s in two]
        row = "EFFECT: this player can be the judge" if sides == ["effect side"] * 2 else "NULL: its M_minus interval lies below 0.50 at both seeds" if sides == ["null side"] * 2 else "between"
        L.append(f"P3 band at two deal seeds (M_minus's 2-SE interval above 0.48 and reaching 0.50, with M_plus at least 0.5, at both; null: below 0.50 at both): "
                 f"seed 1 {sides[0]}, seed 2 {sides[1]} | reads: {row}")
        # change 4: the comparison the row runs, the two seeds pooled, paired SE over lists
        ks = sorted(set(per_list["minus"][1]) & set(per_list["minus"][2]))
        v = np.array([(per_list["minus"][1][k] + per_list["minus"][2][k]) / 2 for k in ks])
        w, w_se = float(v.mean()), float(v.std(ddof=1) / math.sqrt(len(v)))
        same = D[1]["M_minus"] * D[2]["M_minus"] > 0
        width = f"EFFECT: {eff}" if abs(w) > 2 * w_se and same else "NULL: within 2 SE or mixed signs"
        L.append(f"{what} band, {name} minus top-4 on M_minus, seeds 1-2 pooled: {w:+.4f} (paired SE over {len(v)} lists {w_se:.4f}; {w / w_se:+.2f} SE) per seed "
                 f"{D[1]['M_minus']:+.4f} {D[2]['M_minus']:+.4f} | smallest detectable difference (2 SE) {2 * w_se:.4f} | reads: {width}")
        if width.startswith("NULL"):
            m, se, spread, pooled = level(list(v4.values()))
            L.append(f"{what} null: {null} as the search judge, and the level is V4's four top-4 cells ({leaf} leaf, 6,144 games): M_minus "
                     f"{m:.4f} (SE {se:.4f} = the larger of the seeds' spread {spread:.4f} and the pooled printed SE {pooled:.4f}), M_plus "
                     f"{np.mean([s['M_plus'] for s in v4.values()]):.4f} | " + band(m, se, float(np.mean([s["M_plus"] for s in v4.values()]))))
        m2 = float(np.mean([F[s]["M_minus"] for s in two]))
        more = row == "between" and (m2 < 0.475 or m2 > 0.505 or abs(w) > w_se)   # change 5: seeds 3-4 only if they can change the read
        L.append(f"extra seeds (7103, 7104; minus direction only): two-seed mean M_minus {m2:.4f} (called for under 0.475 or over 0.505), pooled {what} difference "
                 f"{w / w_se:+.2f} paired SE (called for beyond 1) | " + ("CALLED FOR" if more else "NOT CALLED FOR: the row " + ("closes at two seeds as between" if row == "between" else "is read at two seeds")))
    if len(F) == 4:
        m, se, spread, pooled = level([F[s] for s in (1, 2, 3, 4)])
        L.append(f"P3 band at four deal seeds: M_minus {m:.4f} (SE {se:.4f} = the larger of the seeds' spread {spread:.4f} and the pooled printed SE {pooled:.4f}; per seed "
                 f"{' '.join(f'{F[s]['M_minus']:.4f}' for s in (1, 2, 3, 4))}), M_plus {m_plus:.4f} (seeds 1-2) | reads: " + band(m, se, m_plus))
    if arm == "full":                                       # only the full-width cells keep root lines
        L += root_lines(leaf, done, searches)
    return L


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--leaf", choices=["seat", "asis"], required=True)
    ap.add_argument("--arm", choices=list(ARMS), default="full")
    a = ap.parse_args(argv)
    L = read(a.leaf, a.arm)
    emit(L)
    if any(l.startswith("STOP") for l in L):
        raise SystemExit(4)


if __name__ == "__main__":
    main()

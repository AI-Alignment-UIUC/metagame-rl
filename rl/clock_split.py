"""S0c's read (plan row S0c; a reader, no games): V4's stored one-turn search cells split by the deal's drawn T. The bins
and the per-bin lines are S0's reader's (rl.swap_bench.split, printed as they are); added here is what the row's bands
need and S0 did not print: d = M_minus at 20-27 minus M_minus at 37-45 with its SE, pooled over the 4 deal seeds and in
each half (seeds 1-2, 3-4), the smallest detectable d (2 SE), and the band read against greedy's bins from S0 (#1192).
M is the lists' share of the decisive minus games in a bin; every SE on a band line is one bootstrap over deals in which
all bins are resampled together (2,000 resamples), so S0's reader's own SEs (500 resamples) differ in the last digits.

  .venv/Scripts/python -m rl.clock_split --leaf asis seat minus
  .venv/Scripts/python -m rl.clock_split --cells runs/V2/fresh-s1.json runs/V2/fresh-s2.json     (a check on S0's cells)
"""
import argparse
import hashlib
import math

import numpy as np

from rl.outcome_head import emit
from rl.swap_bench import ROOT, load, split

BINS = ((20, 27), (28, 36), (37, 45))
G_LONG, G_LONG_SE, G_D = 0.4021, 0.0199, 0.076           # greedy at 37-45 and its d (S0, log #1192; other deals, so unpaired)
DECKOUT_MAX = 0.094                                      # the row's precondition: a third of greedy's 0.2834 in the long bin
GREEDY_CELLS = ["runs/V2/fresh-s1.json", "runs/V2/fresh-s2.json"]   # S0's cells (C49-sd greedy, the same bench, other deals)


def bins_of(paths: list, boot: int = 2000) -> dict:
    """M per bin, d = M(short) - M(long), their bootstrap SEs over deals, and the long bin's deck-out share of its games."""
    R = [x for p in paths for x in load(p)["results"] if x["dir"] == "minus"]
    by, n_long, dk_long = {}, 0, 0
    for x in R:
        b = next((i for i, (lo, hi) in enumerate(BINS) if lo <= x["roundT"] <= hi), None)
        if b is None:
            continue
        c = by.setdefault(x["seed"], np.zeros((len(BINS), 2)))
        if x["winner"] in (1, 2):
            c[b, 0] += x["winner"] == x["iSeat"]
            c[b, 1] += 1
        if b == len(BINS) - 1:
            n_long += 1
            dk_long += x["ending"] == "deck-out"
    a = np.array(list(by.values()))                      # deals x bins x (the list's wins, decisive games)

    def m(t):
        s = t.sum(0)
        return s[:, 0] / np.maximum(s[:, 1], 1)

    M = m(a)
    rng = np.random.default_rng(0)
    bs = np.array([m(a[rng.integers(len(a), size=len(a))]) for _ in range(boot)])
    return {"M": M, "se": bs.std(0, ddof=1), "d": float(M[0] - M[-1]), "d_se": float((bs[:, 0] - bs[:, -1]).std(ddof=1)),
            "deals": len(a), "decisive": a.sum(0)[:, 1], "deckout_long": dk_long / max(n_long, 1), "games_long": n_long}


def read(name: str, paths: list, halves: tuple) -> tuple:
    """A group's lines (unchanged since the asis read of 21:37 CT on 11-29) and what the verdict line needs."""
    L = [f"{name}: {l}" for l in split(paths)]           # S0's reader, as it prints
    P = bins_of(paths)
    H = [bins_of(h) for h in halves]
    L.append(f"{name} bins (joint bootstrap over {P['deals']} deals): " + " | ".join(
        f"T {lo}-{hi} M_minus {P['M'][i]:.4f} (SE {P['se'][i]:.4f}, decisive {P['decisive'][i]:.0f})" for i, (lo, hi) in enumerate(BINS)))
    L.append(f"{name} d = M_minus(20-27) - M_minus(37-45): {P['d']:+.4f} (SE {P['d_se']:.4f}; {P['d'] / P['d_se']:+.2f} SE) | smallest detectable d (2 SE) "
             f"{2 * P['d_se']:.4f} | halves: " + " and ".join(f"{h['d']:+.4f} (SE {h['d_se']:.4f})" for h in H)
             + f" | long bin: deck-out share {P['deckout_long']:.4f} of {P['games_long']} games")
    ml, sl = float(P["M"][-1]), float(P["se"][-1])
    pre = P["deckout_long"] <= DECKOUT_MAX
    eff = pre and P["d"] > 2 * P["d_se"] and all(h["d"] > 0 for h in H) and ml + 2 * sl < 0.5
    comb = math.hypot(sl, G_LONG_SE)
    null = pre and P["d"] + 2 * P["d_se"] < G_D and ml - G_LONG > 2 * comb
    L.append(f"{name} band: precondition (long-bin deck-outs <= {DECKOUT_MAX}) {'holds' if pre else 'FAILS'} | R-not-the-deck-out: d above 0 by 2 SE "
             f"{P['d'] > 2 * P['d_se']}, same sign in each half {all(h['d'] > 0 for h in H)}, long bin below 0.5 by 2 SE {ml + 2 * sl < 0.5} | R-levelled: "
             f"d + 2 SE {P['d'] + 2 * P['d_se']:.4f} under {G_D} {P['d'] + 2 * P['d_se'] < G_D}, long bin above greedy's {G_LONG} by "
             f"{(ml - G_LONG) / comb:+.2f} combined SE (needs 2) | reads: "
             + ("both bands' conditions hold, which the row did not foresee: no claim" if eff and null else "R-not-the-deck-out" if eff
                else "R-levelled" if null else "no claim (precondition fails)" if not pre else "no claim"))
    return L, {"eff": eff and not null, "null": null and not eff, "d": P["d"], "d_se": P["d_se"], "ml": ml, "sl": sl}


def verdict(info: dict) -> list:
    """The auditor's two reading rules (A213 addendum 1, written before the auditor saw any S0c number), for the verdict only.
    (i) The as-is leaf's error is 2/3 x P(the game ends on time), which falls with T: if asis meets R-not-the-deck-out and the
    seat leaf's d is not above 0 by 2 SE, the reading holds under the as-is leaf only. (ii) R-levelled's first condition takes
    greedy's d as exact: greedy's d minus the search's d is printed over the combined SE and the claim rests on the second."""
    g = bins_of(GREEDY_CELLS)                            # greedy's d and its SE by this reader, from S0's own cells
    L, z = [], {}
    for leaf, v in info.items():
        comb = math.hypot(g["d_se"], v["d_se"])
        z[leaf] = (g["d"] - v["d"]) / comb
        L.append(f"{leaf} against greedy (rule ii): greedy's d {g['d']:+.4f} (SE {g['d_se']:.4f}; S0's cells, this reader) minus {leaf}'s d {v['d']:+.4f} = "
                 f"{g['d'] - v['d']:+.4f} (combined SE {comb:.4f}; {z[leaf]:+.2f} SE) | long bin above greedy's {G_LONG} by "
                 f"{(v['ml'] - G_LONG) / math.hypot(v['sl'], G_LONG_SE):+.2f} combined SE")
    a, s = info.get("asis"), info.get("seat")
    if a is None:
        return L + ["verdict: not given, the primary leaf (asis) was not read"]
    seat_up = s is not None and s["d"] > 2 * s["d_se"]
    if a["eff"]:
        v = ("R-not-the-deck-out: the long-clock deficit survives without the deck-outs, and the seat leaf's d is above 0 by 2 SE too" if seat_up else
             "R-not-the-deck-out under the as-is leaf only (rule i): the seat leaf's d is not above 0 by 2 SE" + ("" if s is not None else " (seat not read)")
             + ", so it is not shown to be the deck's")
    elif a["null"]:
        v = (f"R-levelled, resting on its second condition (rule ii): the long bin is above greedy's; greedy's d minus asis's d is {z['asis']:+.2f} combined SE")
    else:
        v = "no claim"
    return L + [f"verdict (primary leaf asis; seat's d {s['d']:+.4f}, SE {s['d_se']:.4f}): {v}" if s is not None else f"verdict (primary leaf asis): {v}"]


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--leaf", nargs="+", help="V4's leaves to read, each over deal seeds 1-4 (asis first: the row's primary)")
    ap.add_argument("--cells", nargs="+", help="any stored cells as one group (a check of the reader), halves = the first and second half")
    a = ap.parse_args(argv)
    L = []
    info = {}
    for leaf in a.leaf or []:
        P = [f"runs/V4/{leaf}-s{s}.json" for s in (1, 2, 3, 4)]
        if not all((ROOT / p).exists() and load(p)["complete"] for p in P):
            L.append(f"{leaf}: NOT READ, its four cells are not all complete (the row is read once, on 4 seeds)")
            continue
        lines, info[leaf] = read(leaf, P, (P[:2], P[2:]))
        L += lines + [f"{leaf} block: {len(lines)} lines, checksum " + hashlib.sha256("\n".join(lines).encode()).hexdigest()[:12]]
    if a.cells:
        h = len(a.cells) // 2
        L += read("cells", a.cells, (a.cells[:h], a.cells[h:]))[0]
    if info:
        L += verdict(info)
    emit(L)


if __name__ == "__main__":
    main()

"""S0b's read (plan row S0b; a reader, no games): the greedy lists-against-copies cells at fixed clocks. Per clock and
deal seed the cell's own numbers (rl.swap_bench.stats), which side decks out in the minus games, and the row's band:
M_minus at the longest clock minus the shortest, per seed, against 2 SE of a difference, with V2's measured 0.02 a cell
as the SE (so 0.028 on a difference). Reported at every T and never used to pick a clock (charter T4).

  .venv/Scripts/python -m rl.clock_fixed runs/S0b 20 30 45 64
"""
import math
import sys

from rl.outcome_head import emit
from rl.swap_bench import load, stats

NOISE = 0.02                                             # V2 (#1179): the sd of M_minus between deal seeds at this cell size


def read(folder: str, clocks: list) -> list:
    L, M = [], {}
    for T in clocks:
        for s in (1, 2):
            c = load(f"{folder}/t{T}-s{s}.json")
            st = stats(c)
            R = [x for x in c["results"] if x["dir"] == "minus"]
            dk = [x for x in R if x["ending"] == "deck-out"]
            lost = sum(x["winner"] != x["iSeat"] for x in dk)
            M[(T, s)] = st["M_minus"]
            L.append(f"T {T} seed {s}: M_minus {st['M_minus']:.4f} (SE {st['M_minus_se']:.4f}) M_plus {st['M_plus']:.4f} (SE {st['M_plus_se']:.4f}) | ends time "
                     f"{st['time']:.4f} prizes {st['prizes']:.4f} deck-out {st['deck-out']:.4f} no-pokemon {st['no-pokemon']:.4f} | minus games: deck-outs {len(dk)} of "
                     f"{len(R)} ({len(dk) / len(R):.4f}), the list decked out in {lost} ({lost / max(len(dk), 1):.4f})")
    L.append("M_minus by clock, mean of the two seeds: " + " ".join(f"T {T} {(M[(T, 1)] + M[(T, 2)]) / 2:.4f}" for T in clocks))
    se = NOISE * math.sqrt(2)
    d = [M[(clocks[-1], s)] - M[(clocks[0], s)] for s in (1, 2)]
    spread = [max(M[(T, s)] for T in clocks) - min(M[(T, s)] for T in clocks) for s in (1, 2)]
    res = ("EFFECT: M_minus falls with the clock by more than 2 SE at both seeds" if all(x < -2 * se for x in d) else
           "NULL: M_minus within 2 SE across the clocks at both seeds" if all(x <= 2 * se for x in spread) else "between")
    L.append(f"S0b band (SE of a difference {se:.4f}, from V2's {NOISE} a cell): M_minus at T {clocks[-1]} minus T {clocks[0]}: seed 1 {d[0]:+.4f} ({d[0] / se:+.2f} SE), "
             f"seed 2 {d[1]:+.4f} ({d[1] / se:+.2f} SE) | largest spread over the clocks: {spread[0]:.4f}, {spread[1]:.4f} | reads: {res}")
    return L


if __name__ == "__main__":
    emit(read(sys.argv[1], [int(x) for x in sys.argv[2:]]))

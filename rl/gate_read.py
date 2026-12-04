"""V4's head-to-head gate with the game's payoff beside the share (A213 addendum 1; a reader, no games). The chain's own
reader (rl.outcome_head.read_h2h, its lines printed as they are) gates on the seat leaf's share of decisive games, which
scores a win at time like a win by Prizes and drops draws: the very things the seat leaf plays for (charter fact 12).
Added here: each side's mean points per game (+1 win, +1/3 win at time, -1/3 draw, -1 loss). The rule: a share of 0.5 or
more passes as written; a share under 0.5 with the seat side's mean points at or above the as-is side's reads "split",
and the leaf then goes by points, the game's payoff; otherwise the gate fails and the search stays as it is.

  .venv/Scripts/python -m rl.gate_read runs/V4/h2h-s1.json runs/V4/h2h-s2.json > runs/V4/gate.txt
"""
import json
import sys

import numpy as np

from rl.outcome_head import CLASSES, OTHER, OWN, ROOT, emit, outcome, read_h2h


def points(path: str) -> dict:
    """The seat-leaf side's and the as-is side's mean points per game, the difference per list, and the outcome mix."""
    r = json.loads((ROOT / path).read_text(encoding="utf-8"))["results"]
    by, mix, skipped = {}, np.zeros(len(CLASSES)), 0
    for x in r:
        c = outcome(x["winner"], x["ending"], x["iSeat"])        # the class from the seat-leaf deck's side (deck i)
        if c is None or x["error"]:
            skipped += 1
            continue
        mix[c] += 1
        by.setdefault(x["list"], []).append((OWN[c], OTHER[c]))
    per = np.array([np.mean(v, axis=0) for v in by.values()])     # lists x (seat side, as-is side)
    d = per[:, 0] - per[:, 1]
    return {"seat": float(per[:, 0].mean()), "asis": float(per[:, 1].mean()), "d": float(d.mean()),
            "d_se": float(d.std(ddof=1) / np.sqrt(len(d))), "mix": mix / max(mix.sum(), 1), "games": int(mix.sum()), "skipped": skipped}


def read(paths: list) -> list:
    L = read_h2h(paths)                                  # the chain's reader, as it prints (the share and its PASS / FAIL)
    shares = [float(l.split("mean over lists ")[1].split()[0]) for l in L if "mean over lists" in l]
    P = [points(p) for p in paths]
    for p, v in zip(paths, P):
        L.append(f"{p.split('/')[-1][:-5]} points per game: seat-leaf side {v['seat']:+.4f}, as-is side {v['asis']:+.4f}, difference {v['d']:+.4f} "
                 f"(SE over lists {v['d_se']:.4f}) | seat side's outcomes: " + " ".join(f"{c} {m:.4f}" for c, m in zip(CLASSES, v["mix"]))
                 + f" | games {v['games']}, not scored {v['skipped']}")
    share, seat, asis = float(np.mean(shares)), float(np.mean([v["seat"] for v in P])), float(np.mean([v["asis"] for v in P]))
    if len(paths) < 2:
        return L + ["gate: not read, it needs both deal seeds"]
    res = ("PASS: share at least 0.5, use the seat leaf" if share >= 0.5 else
           "SPLIT: share under 0.5 with the seat side's points at or above the as-is side's; the leaf goes by points, use the seat leaf" if seat >= asis else
           "FAIL: share under 0.5 and the seat side's points below the as-is side's, use the search as it is")
    return L + [f"gate (A213 addendum 1), mean of {len(paths)} deal seeds: share of decisive games {share:.4f} (seeds {' '.join(f'{x:.4f}' for x in shares)}) | "
                f"points per game seat-leaf side {seat:+.4f}, as-is side {asis:+.4f}, difference {seat - asis:+.4f} (seeds "
                + " ".join(f"{v['d']:+.4f}" for v in P) + f") | {res}"]


if __name__ == "__main__":
    emit(read(sys.argv[1:]))

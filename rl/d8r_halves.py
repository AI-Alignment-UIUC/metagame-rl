"""D8r stage 1b's replication line (runs/D8r/record.md, 12-06): c_S - c_G paired by deal on deals 0-8 and on deals 9-17 of each
field slot, both negative to count. Reads the cells rl.d8r_bench wrote; plays no games.

  .venv/Scripts/python -m rl.d8r_halves [--root runs/D8r/full]
"""
import argparse
from pathlib import Path

import numpy as np

from rl.d8r_bench import ROOT, mse, rows, valid
from rl.outcome_head import emit


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default="runs/D8r/full")
    a = ap.parse_args(argv)
    root = ROOT / a.root
    G = {k: x for k, x in rows(root, "G", 4).items() if valid(x)}
    S = {k: x for k, x in rows(root, "S", 4).items() if valid(x)}
    both = sorted(set(G) & set(S))                                   # keys (seed, field slot, deal)
    L = [f"D8r replication line ({a.root}): c_S - c_G paired by deal within each half of the deals of each field slot; both halves negative to count"]
    neg = []
    for lo, hi in ((0, 8), (9, 17)):
        d = np.array([S[k]["s"] - G[k]["s"] for k in both if lo <= k[2] <= hi])
        m, se = mse(d)
        neg.append(m < 0)
        L.append(f"deals {lo}-{hi}: c_S - c_G {m:+.4f} (SE {se:.4f}; {len(d)} deals)")
    L.append(f"replication: {'both halves negative' if all(neg) else 'not both negative'}")
    emit(L, root / "halves.txt")


if __name__ == "__main__":
    main()

"""Plan row P22's offline gate (the auditor's change, A235 note 11:46 CT 12-04), before any training: does practice on the archived
human-free loop's drafted decks (P13 arm L's matchups) bring the deck-out experience P22 tests? V-free at 474,000 games
(runs/P17/Vfree/checkpoint.pt), greedy on both seats, untimed (Evan's requests row 141), plays 1,024 games on each practice file (every
other pair of its 2,048, one deal each, seats alternating), and the share of games ending by deck-out is printed for each with its
binomial SE. L1 trains only if arm L's share exceeds the random file's by 0.02 or more. Evaluation only; it trains and seeds nothing.

  .venv/Scripts/python -m rl.p22_gate [--workers 14]       exit 0: L1 runs; exit 3: L1 does not run
"""
import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np

from rl.outcome_head import emit

ROOT = Path(__file__).resolve().parent.parent
PILOT = "runs/P17/Vfree/checkpoint.pt"
FILES = [("arm L (the archived human-free loop's drafted decks)", "runs/P13/L/matchups.json"),
         ("random (C49-sd's practice file, V-free's own)", "runs/baseline/C49-sd/practice-matchups.json")]
N, MARGIN, DEAL0 = 1024, 0.02, 9801


def play(path: str, workers: int) -> list:
    from rl import limits
    from rl.gpu_matrix import canon_of, chain_of, history_of, load_policy, shards_for
    from rl.remote import RemotePool
    pairs = json.loads((ROOT / path).read_text(encoding="utf-8"))[::2][:N]
    decks, jobs = [], []
    for g, (a, b) in enumerate(pairs):
        decks += [a, b]
        jobs.append({"i": 2 * g, "j": 2 * g + 1, "iSeat": 1 + g % 2, "seed": DEAL0 * 1000003 + g})
    workers = limits.cap_workers(workers)
    limits.apply("cuda", workers)
    model, _ = load_policy(PILOT, "cuda")
    models = {0: model}
    rp = RemotePool(workers)
    rp.pace = 0.25
    try:
        replies = []
        for shards in shards_for(jobs, workers, keyed=True):
            msgs = [{"cmd": "games", "encoding": "tokens", "decks": decks, "jobs": s, "greedy": True, "concurrency": 64, "valueAtTurn": 0,
                     "history": history_of(models), "chain": chain_of(models), "canon": canon_of(models), "roundTurns": 0} for s in shards]
            replies += rp.collect(msgs, models, "cuda")
    finally:
        rp.close()
    out = [x for rep in replies for x in rep["results"]]
    assert len(out) == len(jobs)
    return out


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=14)
    a = ap.parse_args(sys.argv[1:] if argv is None else argv)
    L = [f"P22 gate (A235 note): V-free at 474,000 ({PILOT}), greedy on both seats, untimed, {N} games a practice file (every other pair, "
         f"one deal each, deal seeds from {DEAL0}); L1 trains only if arm L's deck-out share exceeds the random file's by {MARGIN} or more"]
    share = {}
    for name, path in FILES:
        rs = play(path, a.workers)
        ok = [x for x in rs if not x.get("error")]
        n = len(ok)
        cut = sum(x.get("winner") == -1 for x in ok)
        end = lambda e: sum(x.get("ending") == e for x in ok) / max(n, 1)
        p = end("deck-out")
        share[path] = (p, math.sqrt(p * (1 - p) / max(n, 1)))
        t = np.array([x["turns"] for x in ok if x.get("turns") is not None], float)
        st = np.array([x["steps"] for x in ok if x.get("steps") is not None], float)
        L.append(f"{name} ({path}): {len(rs)} games, {len(rs) - n} errors, {cut} cut at the step limit | deck-out {p:.4f} (SE "
                 f"{share[path][1]:.4f}), prizes {end('prizes'):.4f}, no-pokemon {end('no-pokemon'):.4f}, other {end('other'):.4f} | game "
                 f"turns mean {t.mean():.1f} (95th percentile {np.percentile(t, 95):.0f}), steps mean {st.mean():.1f}")
    (pl, sl), (pr, sr) = share[FILES[0][1]], share[FILES[1][1]]
    go = pl - pr >= MARGIN
    L.append(f"P22 gate: arm L minus random {pl - pr:+.4f} (SE {math.sqrt(sl ** 2 + sr ** 2):.4f}) against {MARGIN}: "
             + ("L1 runs" if go else "L1 does not run (the loop decks do not bring the deck-out experience at this pilot; P21's U1 and U0 run alone)"))
    emit(L, ROOT / "runs/P21/gate.txt")
    sys.exit(0 if go else 3)


if __name__ == "__main__":
    main()

"""On the baseline pilot itself: has the policy zeroed the tempo plays, and does it overdraw? (plan row P0; a
measurement, evaluation only)

The 24 lists play each other (every pair, seats alternating) with C49-sd on both seats, greedy or sampling. The worker's
opt-in policyLog (env/remote_worker.js) writes, at every main-phase decision with two or more legal options, each legal
option's key with the policy's probability and the option played. Read here per kind of play:
  mass      the policy's summed probability on the kind's options at a decision where the kind is legal
  turn rate own turns in which the kind was played, over own turns in which it was legal at some decision
and the turn rate of the draw and search Trainers by the acting deck's size (log #1128's buckets).

  .venv/Scripts/python -m rl.policy_mass --out runs/P0/greedy-s1 --game-seed 5101
  .venv/Scripts/python -m rl.policy_mass --out runs/P0/sampled-s1 --game-seed 5101 --sample
  .venv/Scripts/python -m rl.policy_mass --read runs/P0/greedy-s1 runs/P0/sampled-s1
"""
import argparse
import hashlib
import json
import re
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
LISTS = ROOT / "runs" / "baseline" / "lists-4T4E" / "lists.json"
PILOT = "runs/baseline/C49-sd/model_it00199.pt"
CLOCK = [20, 45]
TEMPO = ["PlusPower", "Item Finder", "Computer Search", "Gust of Wind", "Energy Removal", "Super Energy Removal"]
DRAW = ["Professor Oak", "Bill", "Computer Search", "Gambler", "Item Finder", "Computer Error", "Challenge!"]   # C205's draw and search Trainers
BUCKETS = (("<= 10", 0, 10), ("11-20", 11, 20), ("21-30", 21, 30), ("> 30", 31, 60))


def kind(key: str) -> str:
    v, _, rest = key.partition("|")
    if v == "trainer":
        return "trainer:" + re.sub(r" [A-Z0-9]+$", "", rest.split("|")[0])
    return v


def run(a) -> None:
    from rl import limits
    from rl.gpu_matrix import canon_of, chain_of, history_of, jobs_for, load_policy, shards_for
    from rl.remote import RemotePool
    from rl.swap_bench import hold
    out = ROOT / a.out
    out.mkdir(parents=True, exist_ok=True)

    def log(s):
        print(time.strftime("%Y-%m-%d %H:%M:%S ") + f"{out.name}: {s}", flush=True)

    if (out / "cell.json").exists():
        return log("already complete")
    for f in out.glob("policy-*.jsonl"):
        f.unlink()                                       # a stopped cell starts over: its lines are appended per decision
    L = json.loads(LISTS.read_text(encoding="utf-8"))[: a.limit or None]
    workers = limits.cap_workers(a.workers)
    limits.apply("cuda", workers)
    model, _ = load_policy(PILOT, "cuda")
    models = {0: model}
    hold(log)
    rp = RemotePool(workers)
    rp.pace = 0.25
    t0 = time.time()
    try:
        jobs = jobs_for(len(L), a.games, a.game_seed)
        replies = []
        for shards in shards_for(jobs, workers):
            msgs = [{"cmd": "games", "encoding": "tokens", "decks": L, "jobs": s, "greedy": not a.sample, "concurrency": 64,
                     "valueAtTurn": 0, "history": history_of(models), "chain": chain_of(models), "canon": canon_of(models),
                     "roundTurns": CLOCK, "policyLog": str(out / f"policy-{w}.jsonl")} for w, s in enumerate(shards)]
            replies += rp.collect(msgs, models, "cuda")
    finally:
        rp.close()
    res = [x for rep in replies for x in rep["results"]]
    cell = {"game_seed": a.game_seed, "games_a_pair": a.games, "sample": a.sample, "clock": CLOCK, "pilot": PILOT, "lists": len(L),
            "games": len(res), "errors": sum(bool(x.get("error")) for x in res), "seconds": round(time.time() - t0, 1),
            "endings": {e: sum(x.get("ending") == e for x in res) for e in sorted({x.get("ending") for x in res}, key=str)}}
    (out / "cell.json").write_text(json.dumps(cell), encoding="utf-8")
    log(f"{cell['games']} games, {cell['errors']} errors, {cell['seconds']} s, endings {cell['endings']}")


def read_cell(path: str) -> list:
    d = ROOT / path
    cell = json.loads((d / "cell.json").read_text(encoding="utf-8"))
    name = d.name
    mass, rank1, played_dec = {}, {}, {}                 # per kind, over the decisions where it is legal
    turns = {}                                           # (seed, seat, turn) -> {"deck": at the turn's first decision, "legal": kinds, "played": kinds}
    n_dec = 0
    for f in sorted(d.glob("policy-*.jsonl")):
        for line in open(f, encoding="utf-8"):
            x = json.loads(line)
            n_dec += 1
            by = {}
            for key, p in x["opts"]:
                by[kind(key)] = by.get(kind(key), 0.0) + p
            top, pk = kind(x["opts"][0][0]), kind(x["played"])
            t = turns.setdefault((x["seed"], x["seat"], x["turn"]), {"deck": x["deck"], "legal": set(), "played": set()})
            t["legal"] |= set(by)
            t["played"].add(pk)
            for k, m in by.items():
                mass.setdefault(k, []).append(m)
                rank1[k] = rank1.get(k, 0) + (top == k)
                played_dec[k] = played_dec.get(k, 0) + (pk == k)
    L = [f"{name}: games {cell['games']} errors {cell['errors']} seconds {cell['seconds']} {'sampled' if cell['sample'] else 'greedy'} clock {cell['clock']} "
         f"main-phase decisions logged {n_dec} own turns {len(turns)} endings {json.dumps(cell['endings'], sort_keys=True)}"]
    kinds = [f"trainer:{n}" for n in TEMPO] + ["trainer:Professor Oak", "trainer:Bill", "evolve", "attach", "attack", "retreat", "pass"]
    for k in kinds:
        m = np.array(mass.get(k, []))
        if not len(m):
            L.append(f"{name} {k}: legal at 0 decisions")
            continue
        tl = sum(k in t["legal"] for t in turns.values())
        tp = sum(k in t["played"] for t in turns.values())
        L.append(f"{name} {k}: legal at {len(m)} decisions; mass mean {m.mean():.4f} median {np.median(m):.4f} 90th pct {np.percentile(m, 90):.4f} "
                 f"under 0.01 at {np.mean(m < 0.01):.3f}; top option at {rank1[k] / len(m):.3f}; played at {played_dec[k] / len(m):.3f} | "
                 f"own turns legal {tl} played {tp} ({tp / max(tl, 1):.3f})")
    draw = {"trainer:" + n for n in DRAW}
    for label, lo, hi in BUCKETS:
        ts = [t for t in turns.values() if lo <= t["deck"] <= hi and t["legal"] & draw]
        pl = sum(bool(t["played"] & draw) for t in ts)
        L.append(f"{name} draw and search Trainers, deck {label} at the turn's first decision: own turns legal {len(ts)} played {pl} ({pl / max(len(ts), 1):.3f})")
    return L


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", help="the cell's folder")
    ap.add_argument("--game-seed", type=int, default=5101)
    ap.add_argument("--games", type=int, default=6, help="deals a pair of lists, even so seats balance")
    ap.add_argument("--sample", action="store_true", help="the pilot samples its moves (greedy without)")
    ap.add_argument("--workers", type=int, default=14)
    ap.add_argument("--limit", type=int, default=0, help="the first N lists only (a timed pilot)")
    ap.add_argument("--read", nargs="+")
    a = ap.parse_args(argv)
    if a.read:
        L = [l for p in a.read for l in read_cell(p)]
        for l in L:
            print(l)
        print("checksum " + hashlib.sha256("\n".join(L).encode()).hexdigest()[:12] + f" ({len(L)} lines)")
    else:
        run(a)


if __name__ == "__main__":
    main()

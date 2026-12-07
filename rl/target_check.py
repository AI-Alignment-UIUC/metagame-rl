"""Plan row P6 (design P.5 step 3; approved with changes, A214; evaluation only): do the one-turn search's confident
choices win paired playouts to the end of the game? The states come from greedy games of the 24 lists and their 8
minus and 8 plus copies (C193's saved variants, deals keyed by the list, clock 20-45, fresh deal seeds), which repeat
by seed. At sampled main-phase decisions env/tools/p6_worker.js runs full-width one-turn search with the seat leaf
(V4's head) and keeps the states where the search's best move differs from the policy's first choice with t of at
least 2 (design P.3); both moves are then played out to the end of the game by the greedy pilot on 8 re-deals shared by
the two moves and drawn apart from the search's, scored in game points (+1, +1/3, -1/3, -1).

  .venv/Scripts/python -m rl.target_check --seed 1 --out runs/P6/s1.json --games 2
  .venv/Scripts/python -m rl.target_check --read 1 2
"""
import argparse
import collections
import json
import math
import sys
import time
from pathlib import Path

import numpy as np

from rl.outcome_head import emit
from rl.swap_bench import DATA, ROOT

PILOT = "runs/baseline/C49-sd/model_it00199.pt"
HEAD = "runs/V4/head.pt"
CLOCK = [20, 45]
SEEDS = {1: 9401, 2: 9402}
WORKER = "env/tools/p6_worker.js"
GAIN = 0.02                                              # the smallest gain worth building on (the row, written before any run)
BUCKETS = ((2, 4, "t 2-4"), (4, 10, "t 4-10"), (10, math.inf, "t 10+"))


def run(a) -> None:
    from rl import limits
    from rl.gpu_matrix import canon_of, chain_of, history_of, jobs_for, load_policy, shards_for
    from rl.outcome_head import wrap
    from rl.remote import RemotePool
    from rl.swap_bench import hold
    out = ROOT / a.out
    out.parent.mkdir(parents=True, exist_ok=True)
    gs = SEEDS[a.seed] if not a.game_seed else a.game_seed

    def log(s):
        print(time.strftime("%Y-%m-%d %H:%M:%S ") + f"{out.stem}: {s}", flush=True)

    L = json.loads((DATA / "lists.json").read_text(encoding="utf-8"))[: a.limit or None]
    V = [x for x in json.loads((DATA / f"variants_s{a.seed}.json").read_text(encoding="utf-8")) if x["list"] < len(L)]
    decks = L + [{"name": f"{L[x['list']]['name']} {x['dir']} {x['v']}", "cards": x["cards"]} for x in V]
    pairs = [(x["list"], len(L) + q) for q, x in enumerate(V)]
    keys = [x["list"] for x in V]
    jobs = jobs_for(len(decks), a.games, gs, pairs=pairs, pair_keys=keys)
    workers = limits.cap_workers(a.workers)
    limits.apply("cuda", workers)
    model = wrap(load_policy(PILOT, "cuda")[0], HEAD)
    models = {0: model}
    hold(log)
    rp = RemotePool(workers, script=WORKER)
    rp.pace = 0.25
    t0 = time.time()
    try:
        replies = []
        for r, shards in enumerate(shards_for(jobs, workers, keyed=True)):
            msgs = [{"cmd": "p6", "encoding": "tokens", "decks": decks, "jobs": s, "concurrency": 64, "history": history_of(models), "chain": chain_of(models),
                     "canon": canon_of(models), "roundTurns": CLOCK, "probeP": a.probe, "maxProbes": a.max_probes, "dets": 4, "rollouts": 8, "tMin": 2,
                     "seed": (gs * 7919 + r) * 64 + w} for w, s in enumerate(shards)]
            replies += rp.collect(msgs, models, "cuda")
    finally:
        rp.close()
    bad = [x for x in replies if not x.get("ok")]
    if bad:
        log("STOP: a worker failed: " + str(bad[0].get("error"))[:800])
        sys.exit(3)
    cell = {"seed": a.seed, "game_seed": gs, "games_a_pair": a.games, "probe": a.probe, "max_probes": a.max_probes, "workers": a.workers, "seconds": round(time.time() - t0, 1),
            **{q: sum(x[q] for x in replies) for q in ("games", "gameErrors", "probes", "searched", "moved", "noT", "kept", "lines", "lineErrors")},
            "phases": {q: round(max(x["phases"][q] for x in replies), 1) for q in replies[0]["phases"]},
            "states": [s for x in replies for s in x["states"]]}
    out.write_text(json.dumps(cell), encoding="utf-8")
    log(f"games {cell['games']} (errors {cell['gameErrors']}), probes {cell['probes']}, searched {cell['searched']}, moved off the first choice {cell['moved']}, "
        f"kept {cell['kept']}, playout lines {cell['lines']} (errors {cell['lineErrors']}), {cell['seconds']} s; phases {cell['phases']}")


def per_state(s: dict):
    """The state's mean paired difference, search's move minus the policy's, over the re-deals where both lines finished."""
    d = [b - f for b, f in zip(s["pts"][0], s["pts"][1]) if b is not None and f is not None]
    return float(np.mean(d)) if d else None


def gain(states: list) -> tuple:
    """Mean over states of the paired difference, SE clustered by game (states of one game share its deal)."""
    by = collections.defaultdict(list)
    for s in states:
        d = per_state(s)
        if d is not None:
            by[s["gameSeed"]].append(d)
    vals = [v for g in by.values() for v in g]
    if len(by) < 2:
        return float("nan"), float("nan"), len(vals), float("nan")
    m = float(np.mean(vals))
    G = len(by)
    resid = np.array([sum(v - m for v in g) for g in by.values()])   # cluster sums of residuals
    se = float(math.sqrt((resid ** 2).sum() * G / (G - 1)) / len(vals))
    return m, se, len(vals), float(np.mean([v > 0 for v in vals]))


def read(seeds: list) -> list:
    L, per = [], collections.defaultdict(dict)
    for s in seeds:
        f = ROOT / f"runs/P6/s{s}.json"
        if not f.exists():
            continue
        c = json.loads(f.read_text(encoding="utf-8"))
        S = c["states"]
        ends = collections.Counter(e for st in S for m in st["ends"] for e in m if e is not None)
        n_end = max(sum(ends.values()), 1)
        L.append(f"seed {s}: games {c['games']} (errors {c['gameErrors']}), probes {c['probes']}, searched {c['searched']}, best not the policy's first {c['moved']} "
                 f"({c['moved'] / max(c['searched'], 1):.4f}), kept at t >= 2 {c['kept']} ({c['kept'] / max(c['searched'], 1):.4f}), playout lines {c['lines']} "
                 f"(errors {c['lineErrors']}), {c['seconds']} s | playouts ending on time {ends.get('time', 0) / n_end:.4f}, by Prizes {ends.get('prizes', 0) / n_end:.4f}, "
                 f"deck-out {ends.get('deck-out', 0) / n_end:.4f}")
        groups = {"all kept": S, "outside the policy's top 4": [x for x in S if x["rank"] < 0 or x["rank"] >= 4], "inside the top 4": [x for x in S if 0 <= x["rank"] < 4]}
        for lo, hi, name in BUCKETS:
            groups[name] = [x for x in S if lo <= x["t"] < hi]
        for name, G in groups.items():
            m, se, n, share = gain(G)
            per[name][s] = (m, se)
            tr = np.mean([x["best"].startswith("trainer|") for x in G]) if G else float("nan")
            L.append(f"seed {s} {name} ({n} states): mean playout gain of the search's move {m:+.4f} points (SE {se:.4f}, clustered by game) | share with the search's sign "
                     f"{share:.4f} | the search's move a Trainer play {tr:.4f} (diagnosis)")
    if len(seeds) == 2 and all(len(v) == 2 for v in per.values()):
        for name, v in per.items():
            (m1, s1), (m2, s2) = v[seeds[0]], v[seeds[1]]
            m, se = (m1 + m2) / 2, math.sqrt(s1 ** 2 + s2 ** 2) / 2
            if m >= GAIN and m1 > 2 * s1 and m2 > 2 * s2:
                band = "EFFECT: the leaf ranks in-turn moves; targets may be built on it" if name == "all kept" else "effect"
            elif m1 + 2 * s1 < GAIN and m2 + 2 * s2 < GAIN:
                band = ("NULL: the one-turn leaf cannot rank moves under this pilot's follow-up" if name == "all kept" else "null")
                if m1 < -2 * s1 and m2 < -2 * s2:
                    band += "; and below 0 by more than 2 SE at both seeds: the leaf is biased"
            elif m1 < -2 * s1 and m2 < -2 * s2:
                band = "the gain is below 0 by more than 2 SE at both seeds: the leaf is biased; find where before anything else"
            else:
                band = "neither band: underpowered, no claim"
            L.append(f"P6 band, {name}: pooled gain {m:+.4f} (SE {se:.4f}); per seed {m1:+.4f} ({s1:.4f}) {m2:+.4f} ({s2:.4f}); effect needs pooled >= {GAIN} and each seed above 0 by "
                     f"2 SE; null needs each seed's mean + 2 SE under {GAIN} | reads: {band}")
    return L


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int)
    ap.add_argument("--game-seed", type=int, default=0, help="in place of the row's deal seed (a pilot)")
    ap.add_argument("--out")
    ap.add_argument("--games", type=int, default=2, help="deals a list-copy pair (even, so seats balance)")
    ap.add_argument("--probe", type=float, default=0.05, help="the chance a main-phase decision is copied")
    ap.add_argument("--max-probes", type=int, default=4, help="copies a game at most")
    ap.add_argument("--limit", type=int, default=0, help="the first N lists only (a pilot)")
    ap.add_argument("--workers", type=int, default=14)
    ap.add_argument("--read", nargs="+", type=int)
    a = ap.parse_args(argv)
    if a.read:
        emit(read(a.read))
    else:
        run(a)


if __name__ == "__main__":
    main()

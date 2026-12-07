"""Plan row K1 (antithesis A4; approved with one change, A214 addendum 1; bench only, row 96: no practised checkpoint seeds
anything): does practice on the lists' decks change how the pilot prices their Trainers against Energy?

Arms: C49-sd practised 5 more iterations of its own recipe (rl.train resumed from a copy of its checkpoint, optimizer
state and all) on its own practice matchups (the control), or on matchups drawn uniformly from 8 lists (the first of each
archetype, P3b's primary pairs) and each one's 16 4T<->4E copies (C193's variants_s1); two practice seeds each; the
unpractised C49-sd beside them. Evaluation: each pilot greedy on both seats, the 8 lists against their 8 minus and 8 plus
copies (variants_s1), 56 deals a pair keyed by the list, clock 20-45, fresh deal seeds 9201 and 9202, the same deals for
every pilot; and each practised pilot's head to head against C49-sd on the 8 lists' mirrors.

  .venv/Scripts/python -m rl.practice_bench --build                     (runs/K1/lists-matchups.json)
  .venv/Scripts/python -m rl.practice_bench --eval runs/K1/lists-s1/checkpoint.pt --name lists-s1 --seed 9201
  .venv/Scripts/python -m rl.practice_bench --h2h runs/K1/lists-s1/checkpoint.pt --name lists-s1 --seed 9201
  .venv/Scripts/python -m rl.practice_bench --read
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

OUT = ROOT / "runs" / "K1"
START = "runs/baseline/C49-sd/model_it00199.pt"
CLOCK = [20, 45]
LISTS = (0, 1, 5, 8, 16, 19, 22, 23)                   # the first list of each archetype (P3b's primary pairs)
PILOTS = ("unpractised", "control-s1", "control-s2", "lists-s1", "lists-s2")
SEEDS, DEALS, H2H_DEALS, BOOT = (9201, 9202), 56, 56, 1000


def lists_and_copies():
    L = json.loads((DATA / "lists.json").read_text(encoding="utf-8"))
    V = [x for x in json.loads((DATA / "variants_s1.json").read_text(encoding="utf-8")) if x["list"] in LISTS]
    return L, V


def build() -> None:
    L, V = lists_and_copies()
    pool = [{"name": L[i]["name"], "cards": L[i]["cards"]} for i in LISTS] + [{"name": f"{L[x['list']]['name']} {x['dir']} {x['v']}", "cards": x["cards"]} for x in V]
    n = len(json.loads((ROOT / "runs/baseline/C49-sd/practice-matchups.json").read_text(encoding="utf-8")))
    rng = np.random.default_rng(9200)
    m = [[pool[i], pool[j]] for i, j in rng.integers(len(pool), size=(n, 2))]
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "lists-matchups.json").write_text(json.dumps(m), encoding="utf-8")
    print(f"K1 lists arm: {n} matchups (as many as C49-sd's own file) drawn uniformly from {len(pool)} decks: the 8 lists {list(LISTS)} and their {len(V)} copies")


def play_cell(pilot: str, name: str, seed: int, h2h: bool, workers: int, ref: str = None, out_dir: str = None) -> None:
    """ref, out_dir (plan row P7): the head to head's other pilot (default C49-sd) and the cells' folder (default runs/K1)."""
    from rl import limits
    from rl.gpu_matrix import GpuMatrix, load_policy
    from rl.remote import RemotePool
    from rl.swap_bench import hold
    out = (ROOT / out_dir if out_dir else OUT) / ("h2h" if h2h else "eval") / f"{name}-s{seed}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists():
        return print(f"{out.stem}: already complete")
    L, V = lists_and_copies()
    workers = limits.cap_workers(workers)
    limits.apply("cuda", workers)
    model, _ = load_policy(pilot, "cuda")
    hold(print)
    rp = RemotePool(workers)
    rp.pace = 0.25
    t0 = time.time()
    try:
        if h2h:                                          # each list against itself: the practised pilot (slot 1) against C49-sd (slot 0)
            start, _ = load_policy(ref or START, "cuda")
            gm = GpuMatrix.attach(start, rp, workers, device="cuda")
            decks = [{"name": L[i]["name"] + " (start)", "cards": L[i]["cards"]} for i in LISTS] + [{"name": L[i]["name"] + " (practised)", "cards": L[i]["cards"]} for i in LISTS]
            n = len(LISTS)
            gm.play(decks, H2H_DEALS, seed, pairs=[(n + k, k) for k in range(n)], slots=[0] * n + [1] * n, models={0: start, 1: model}, round_turns=CLOCK)
            res = [{"list": LISTS[r["j"]], "iSeat": r["iSeat"], "winner": r["winner"], "ending": r.get("ending"), "seed": r["seed"], "error": bool(r.get("error"))} for r in gm.results]
        else:
            gm = GpuMatrix.attach(model, rp, workers, device="cuda")
            ids = list(LISTS)
            decks = [L[i] for i in ids] + [{"name": f"{L[x['list']]['name']} {x['dir']} {x['v']}", "cards": x["cards"]} for x in V]
            pairs = [(ids.index(x["list"]), len(ids) + q) for q, x in enumerate(V)]
            keys = [x["list"] for x in V]
            gm.play(decks, DEALS, seed, pairs=pairs, pair_keys=keys, round_turns=CLOCK)
            by = {(i, j): x for (i, j), x in zip(pairs, V)}
            res = [{"list": by[(r["i"], r["j"])]["list"], "dir": by[(r["i"], r["j"])]["dir"], "v": by[(r["i"], r["j"])]["v"], "iSeat": r["iSeat"], "winner": r["winner"],
                    "seed": r["seed"], "ending": r.get("ending"), "error": bool(r.get("error"))} for r in gm.results]
    finally:
        rp.close()
    out.write_text(json.dumps({"pilot": pilot, "ref": (ref or START) if h2h else None, "name": name, "seed": seed, "h2h": h2h, "games": len(res), "errors": sum(x["error"] for x in res),
                               "seconds": round(time.time() - t0, 1), "results": res}), encoding="utf-8")
    print(time.strftime("%Y-%m-%d %H:%M:%S ") + f"{out.parent.name}/{out.stem}: {len(res)} games, {sum(x['error'] for x in res)} errors, {time.time() - t0:.0f} s", flush=True)
    if sum(x["error"] for x in res) > 0.02 * len(res):
        sys.exit(2)


def m_of(res: list, dr: str, w: dict = None) -> float:
    """C193's M: the mean over lists of the list's share of its decisive games against its copies of one direction. w: a
    bootstrap's count for each deal seed (a deal drawn twice counts twice), or None."""
    by = collections.defaultdict(lambda: [0, 0])
    for x in res:
        k = 1 if w is None else w.get(x["seed"], 0)
        if x["dir"] == dr and x["winner"] in (1, 2) and k:
            by[x["list"]][0] += k * (x["winner"] == x["iSeat"])
            by[x["list"]][1] += k
    return float(np.mean([w / n for w, n in by.values() if n]))


def read() -> list:
    L, R = [], {}
    for p in PILOTS:
        for s in SEEDS:
            f = OUT / "eval" / f"{p}-s{s}.json"
            if f.exists():
                R[(p, s)] = json.loads(f.read_text(encoding="utf-8"))["results"]
    if len(R) < len(PILOTS) * len(SEEDS):
        return [f"K1: {len(R)} of {len(PILOTS) * len(SEEDS)} evaluation cells on file, not read"]
    rng = np.random.default_rng(0)
    for p in PILOTS:
        mm = [m_of(R[(p, s)], "minus") for s in SEEDS]
        mp = [m_of(R[(p, s)], "plus") for s in SEEDS]
        dk = np.mean([x["ending"] == "deck-out" for s in SEEDS for x in R[(p, s)]])
        h = []
        for s in SEEDS:
            f = OUT / "h2h" / f"{p}-s{s}.json"
            if f.exists():
                r = json.loads(f.read_text(encoding="utf-8"))["results"]
                dec = [x for x in r if x["winner"] in (1, 2)]
                h.append(sum(x["winner"] == x["iSeat"] for x in dec) / max(len(dec), 1))   # deck i is the practised pilot's (slot 1)
        L.append(f"{p}: M_minus {' '.join(f'{x:.4f}' for x in mm)} (deal seeds {' '.join(map(str, SEEDS))}) | M_plus {' '.join(f'{x:.4f}' for x in mp)} | deck-out share {dk:.4f}"
                 + (f" | head to head against C49-sd {' '.join(f'{x:.4f}' for x in h)}" if h else ""))
    # lists-practised minus own-practised, paired by deal, per practice seed; the SE combines the deal bootstrap with the spread between practice seeds
    deals = {s: sorted({x["seed"] for x in R[("unpractised", s)]}) for s in SEEDS}
    def diff(a, b):
        d = [m_of(R[(a, s)], "minus") - m_of(R[(b, s)], "minus") for s in SEEDS]
        boots = []
        for _ in range(BOOT):
            v = []
            for s in SEEDS:
                w = collections.Counter(rng.choice(deals[s], size=len(deals[s]), replace=True).tolist())   # a bootstrap over deals
                v.append(m_of(R[(a, s)], "minus", w) - m_of(R[(b, s)], "minus", w))
            boots.append(np.mean(v))
        return float(np.mean(d)), float(np.std(boots, ddof=1))
    rows = {k: diff(f"lists-s{k}", f"control-s{k}") for k in (1, 2)}
    m = float(np.mean([rows[k][0] for k in rows]))
    se_deal = math.sqrt(sum(rows[k][1] ** 2 for k in rows)) / 2
    spread = abs(rows[1][0] - rows[2][0]) / 2              # the practice seeds' SE of their mean (sd / sqrt 2 of two values)
    se = math.sqrt(se_deal ** 2 + spread ** 2)
    same = np.sign(rows[1][0]) == np.sign(rows[2][0])
    L.append(f"lists-practised minus own-practised, M_minus, paired by deal: practice seed 1 {rows[1][0]:+.4f} (deal SE {rows[1][1]:.4f}), seed 2 {rows[2][0]:+.4f} "
             f"(deal SE {rows[2][1]:.4f}) | mean {m:+.4f}, SE {se:.4f} (deal {se_deal:.4f} with the practice seeds' spread {spread:.4f}) | 2 SE {2 * se:.4f}")
    own = [diff(f"control-s{k}", "unpractised") for k in (1, 2)]
    L.append(f"own-practised minus unpractised (the A1 part, no band): {own[0][0]:+.4f} (SE {own[0][1]:.4f}), {own[1][0]:+.4f} (SE {own[1][1]:.4f})")
    h2h_ok = True
    for p in PILOTS[1:]:
        for s in SEEDS:
            f = OUT / "h2h" / f"{p}-s{s}.json"
            if f.exists():
                r = json.loads(f.read_text(encoding="utf-8"))["results"]
                dec = [x for x in r if x["winner"] in (1, 2)]
                if sum(x["winner"] == x["iSeat"] for x in dec) / max(len(dec), 1) < 0.45:
                    h2h_ok = False
    if m > 2 * se and same and h2h_ok:
        band = "R-practice: practice on these decks, not practice as such, moves the price of their Trainers against Energy"
    elif abs(m) <= 2 * se and 2 * se <= 0.02:
        band = "R-no-practice: zero-shot judging holds at the lists"
    else:
        band = "between, no claim"
    L.append(f"K1 band: above 0 by 2 SE {m > 2 * se}, same sign at both practice seeds {same}, every practised pilot's head to head at least 0.45 {h2h_ok} | within 2 SE "
             f"with 2 SE at most 0.02 {abs(m) <= 2 * se and 2 * se <= 0.02} | reads: {band}")
    return L


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--build", action="store_true")
    ap.add_argument("--eval")
    ap.add_argument("--h2h")
    ap.add_argument("--name")
    ap.add_argument("--seed", type=int)
    ap.add_argument("--workers", type=int, default=14)
    ap.add_argument("--read", action="store_true")
    ap.add_argument("--ref", help="--h2h: the other pilot (default C49-sd; plan row P7: arm 0's checkpoint)")
    ap.add_argument("--out-dir", help="the cells' folder (default runs/K1; plan row P7: runs/P7)")
    ap.add_argument("--h2h-read", nargs="+", help="head-to-head cell files: the pilot's share of the decisive games, pooled")
    a = ap.parse_args(argv)
    if a.build:
        build()
    elif a.eval:
        play_cell(a.eval, a.name, a.seed, False, a.workers, out_dir=a.out_dir)
    elif a.h2h:
        play_cell(a.h2h, a.name, a.seed, True, a.workers, ref=a.ref, out_dir=a.out_dir)
    elif a.h2h_read:
        L = []
        for f in a.h2h_read:
            c = json.loads((ROOT / f).read_text(encoding="utf-8"))
            dec = [x for x in c["results"] if x["winner"] in (1, 2)]
            h = sum(x["winner"] == x["iSeat"] for x in dec) / max(len(dec), 1)      # deck i is the pilot's (slot 1)
            L.append(f"{Path(f).stem}: {c['pilot']} against {c.get('ref') or START}: share of decisive games {h:.4f} (SE {math.sqrt(h * (1 - h) / max(len(dec), 1)):.4f}, "
                     f"{len(dec)} of {c['games']} games decisive, errors {c['errors']})")
        emit(L)
    elif a.read:
        emit(read())


if __name__ == "__main__":
    main()

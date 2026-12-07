"""Plan row S2 (research 20:01 CT 12-04, the auditor's RESEARCH CALL of 20:00 CT): untimed, does a racer beat the staller? V-re (runs/P17/Vre,
474,000 games; its games end mostly by Prizes, V7) against U1 (runs/P21/U1/model_st3.pt, which wins long games by deck-out), both greedy, so no
search and no leaf bias. H-lists: practice_bench's 8 lists against themselves (each list's mirror, 56 deals, seats alternating, as P21's head
to head). H-pool: P22's pool (P13 arm L's matchups, the archived human-free loop's drafted decks): 224 pairs, each played twice with the decks
swapped between the pilots, seats alternating. Deal seeds 9201 and 9202. P29's koTrace rides along for the turn of each side's first Prize.
V-re's pool is the lists' card names, so it is an evaluation opponent only and seeds nothing (charter section 1). Evaluation only.

  .venv/Scripts/python -m rl.s2_bench --run --pool lists|pool --seed 9201|9202 [--workers 8] [--self]   (--self: U1 against U1, the check)
  .venv/Scripts/python -m rl.s2_bench --check        U1 against itself on the lists' mirrors at 9201 within 2 SE of 0.5 (exit 1 if not)
  .venv/Scripts/python -m rl.s2_bench --read
"""
import argparse
import json
import math
import sys
import time
from pathlib import Path

import numpy as np

from rl.outcome_head import emit

ROOT = Path(__file__).resolve().parent.parent
S2 = ROOT / "runs/S2"
U1, VRE = "runs/P21/U1/model_st3.pt", "runs/P17/Vre/checkpoint.pt"
POOL = ROOT / "runs/P13/L/matchups.json"
DEALS, PAIRS = 56, 224


def jobs_and_decks(pool: str, seed: int):
    """(decks, slots, jobs): slot 1 is V-re's deck copies, slot 0 U1's; job i is V-re's deck, j U1's, iSeat V-re's seat."""
    if pool == "lists":
        from rl import practice_bench as pb
        L, _ = pb.lists_and_copies()
        n = len(pb.LISTS)
        decks = [{"name": L[i]["name"] + " (U1)", "cards": L[i]["cards"]} for i in pb.LISTS] + \
                [{"name": L[i]["name"] + " (V-re)", "cards": L[i]["cards"]} for i in pb.LISTS]
        slots = [0] * n + [1] * n
        jobs = [{"i": n + k, "j": k, "iSeat": 1 + d % 2, "seed": seed * 1000003 + k * 1000 + d} for k in range(n) for d in range(DEALS)]
        return decks, slots, jobs
    pairs = json.loads(POOL.read_text(encoding="utf-8"))[:PAIRS]
    decks, slots, jobs = [], [], []
    for g, (a, b) in enumerate(pairs):
        for swap in (0, 1):
            dv, du = (a, b) if swap == 0 else (b, a)
            iv = len(decks); decks.append({"name": dv["name"] + " (V-re)", "cards": dv["cards"]}); slots.append(1)
            iu = len(decks); decks.append({"name": du["name"] + " (U1)", "cards": du["cards"]}); slots.append(0)
            jobs.append({"i": iv, "j": iu, "iSeat": 1 + (g + swap) % 2, "seed": seed * 1000003 + g * 10 + swap})
    return decks, slots, jobs


def run(pool: str, seed: int, workers: int, self_play: bool) -> None:
    from rl import limits
    from rl.gpu_matrix import canon_of, chain_of, history_of, load_policy, shards_for
    from rl.remote import RemotePool
    out = S2 / f"{'self-' if self_play else ''}{pool}-s{seed}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists():
        return print(f"S2: {out.name} already done")
    decks, slots, jobs = jobs_and_decks(pool, seed)
    workers = limits.cap_workers(workers)
    limits.apply("cuda", workers)
    u1, _ = load_policy(U1, "cuda")
    other = u1 if self_play else load_policy(VRE, "cuda")[0]
    models = {0: u1, 1: other}
    rp = RemotePool(workers)
    rp.pace = 0.25
    t0 = time.time()
    try:
        replies = []
        for shards in shards_for(jobs, workers, keyed=True):
            msgs = [{"cmd": "games", "encoding": "tokens", "decks": decks, "slots": slots, "jobs": s, "greedy": True, "concurrency": 64, "valueAtTurn": 0,
                     "history": history_of(models), "chain": chain_of(models), "canon": canon_of(models), "roundTurns": 0, "koTrace": True}
                    for s in shards]
            replies += rp.collect(msgs, models, "cuda")
    finally:
        rp.close()
    res = [{"iSeat": r["iSeat"], "winner": r["winner"], "ending": r.get("ending"), "turns": r.get("turns"), "error": bool(r.get("error")),
            "koTrace": r.get("koTrace")} for rep in replies for r in rep["results"]]
    out.write_text(json.dumps({"pool": pool, "seed": seed, "self": self_play, "games": len(res), "seconds": round(time.time() - t0, 1),
                               "results": res}), encoding="utf-8")
    errs = sum(x["error"] for x in res)
    print(time.strftime("%Y-%m-%d %H:%M:%S ") + f"S2 {out.stem}: {len(res)} games, {errs} errors, {time.time() - t0:.0f} s", flush=True)
    if errs > 0.02 * len(res):
        sys.exit(2)


def share(res: list):
    """V-re's (iSeat's) share of decisive games, with its binomial SE; and the decisive count."""
    d = [x for x in res if not x["error"] and x["winner"] in (1, 2)]
    if not d:
        return float("nan"), float("nan"), 0
    h = sum(x["winner"] == x["iSeat"] for x in d) / len(d)
    return h, math.sqrt(h * (1 - h) / len(d)), len(d)


def first_prize(x: dict, seat: int):
    t = ((x.get("koTrace") or {}).get(str(seat)) or {}).get("turns") or []
    taken = [row[0] for row in t if len(row) > 3 and row[3] > 0]
    return taken[0] if taken else None


def check() -> int:
    f = S2 / "self-lists-s9201.json"
    res = json.loads(f.read_text(encoding="utf-8"))["results"]
    h, se, n = share(res)
    ok = n > 0 and abs(h - 0.5) <= 2 * se
    print(f"S2 pipeline check: U1 against U1 on the lists' mirrors, deal seed 9201: the first seat's share {h:.4f} (SE {se:.4f}; {n} decisive): "
          f"{'passed' if ok else 'FAILED'} (within 2 SE of 0.5)", flush=True)
    return 0 if ok else 1


def read() -> list:
    L = ["S2: V-re (the racer) against U1 (the staller), both greedy, untimed; H-lists: 8 lists' mirrors, 56 deals a list; H-pool: 224 pairs of the "
         "archived human-free loop's drafted decks, decks swapped between the pilots; deal seeds 9201 and 9202; V-re's share of decisive games"]
    if (S2 / "self-lists-s9201.json").exists():
        import contextlib
        import io
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            check()
        L.append(buf.getvalue().strip())
    S = {}
    for pool in ("lists", "pool"):
        for seed in (9201, 9202):
            f = S2 / f"{pool}-s{seed}.json"
            if not f.exists():
                L.append(f"{pool} {seed}: not run")
                continue
            res = [x for x in json.loads(f.read_text(encoding="utf-8"))["results"] if not x["error"]]
            h, se, n = share(res)
            S[(pool, seed)] = (h, se, res)
            dec = [x for x in res if x["winner"] in (1, 2)]
            by = {}
            for e in ("prizes", "deck-out", "no-pokemon"):
                g = [x for x in dec if x["ending"] == e]
                by[e] = (len(g), sum(x["winner"] == x["iSeat"] for x in g))
            fv = [first_prize(x, x["iSeat"]) for x in res]
            fu = [first_prize(x, 3 - x["iSeat"]) for x in res]
            mean = lambda v: float(np.mean([t for t in v if t is not None])) if any(t is not None for t in v) else float("nan")
            t = np.array([x["turns"] for x in res if x.get("turns") is not None], float)
            draws = sum(x["winner"] == 0 for x in res)
            cuts = sum(x["winner"] == -1 for x in res)
            L.append(f"{pool} {seed}: V-re's share {h:.4f} (SE {se:.4f}; {n} decisive of {len(res)}) | endings of decisive games: " +
                     ", ".join(f"{e} {c} (V-re won {w})" for e, (c, w) in by.items()) +
                     f" | first Prize taken: V-re turn {mean(fv):.1f}, U1 turn {mean(fu):.1f} | game turns mean {t.mean():.1f} | draws {draws}, cuts {cuts}")
    def ending_rates(res):
        """V-re's share of the Prize games, U1's share of the deck-out games, U1's wins by deck-out, V-re's wins by Prizes."""
        dec = [x for x in res if x["winner"] in (1, 2)]
        pz = [x for x in dec if x["ending"] == "prizes"]
        do = [x for x in dec if x["ending"] == "deck-out"]
        vw = [x for x in dec if x["winner"] == x["iSeat"]]
        uw = [x for x in dec if x["winner"] != x["iSeat"]]
        return (sum(x["winner"] == x["iSeat"] for x in pz) / max(len(pz), 1), sum(x["winner"] != x["iSeat"] for x in do) / max(len(do), 1),
                sum(x["ending"] == "deck-out" for x in uw) / max(len(uw), 1), sum(x["ending"] == "prizes" for x in vw) / max(len(vw), 1))
    for pool in ("lists", "pool"):                      # endings per side, both grounds (the auditor's change)
        for seed in (9201, 9202):
            if (pool, seed) in S:
                dec = [x for x in S[(pool, seed)][2] if x["winner"] in (1, 2)]
                side = lambda w: ", ".join(f"{e} {sum(x['ending'] == e for x in dec if (x['winner'] == x['iSeat']) == w)}" for e in ("prizes", "deck-out", "no-pokemon"))
                L.append(f"{pool} {seed} wins by ending: V-re {side(True)} | U1 {side(False)}")
    if not all(k in S for k in (("lists", 9201), ("lists", 9202), ("pool", 9201), ("pool", 9202))):
        L.append("S2 band: not read (both pools at both deal seeds needed)")
        return L
    hl = [S[("lists", s)] for s in (9201, 9202)]
    hp = [S[("pool", s)] for s in (9201, 9202)]
    el = [ending_rates(r) for _, _, r in hl]
    ep = [ending_rates(r) for _, _, r in hp]
    racer_l = all(h > 0.5 + 2 * se for h, se, _ in hl) and all(v > u for v, u, _, _ in el)
    pool_ok = all(h >= 0.5 - 2 * se for h, se, _ in hp) and all(vp > 0.5 for _, _, _, vp in ep)
    pool_lost = all(h < 0.5 - 2 * se for h, se, _ in hp)
    staller = all(h < 0.5 - 2 * se for h, se, _ in hl) and all(b > 0.5 for _, _, b, _ in el)
    band = ("no claim: both hold" if racer_l and pool_ok and staller else
            "R-racer-wins: a racer beats the staller untimed, on the lists and the human-free pool; the stall is no equilibrium of this game" if racer_l and pool_ok else
            "familiarity: V-re wins the lists' mirrors but loses P22's pool" if racer_l and pool_lost else
            "R-staller-wins: the stall beats this racer untimed, the first evidence for A2 (one racer)" if staller else "between, no claim")
    L.append(f"S2 band (the auditor's change: the pool banded beside the mirrors): {band} | lists V-re " + ", ".join(f"{h:.4f} (SE {se:.4f})" for h, se, _ in hl) +
             " | pool V-re " + ", ".join(f"{h:.4f} (SE {se:.4f})" for h, se, _ in hp) +
             " | lists: V-re's share of Prize games vs U1's of deck-out games, U1's wins by deck-out: " + "; ".join(f"{v:.3f} vs {u:.3f}, {b:.3f}" for v, u, b, _ in el) +
             " | pool: V-re's wins by Prizes " + ", ".join(f"{vp:.3f}" for _, _, _, vp in ep))
    return L


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", action="store_true")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--read", action="store_true")
    ap.add_argument("--pool", choices=("lists", "pool"), default="lists")
    ap.add_argument("--seed", type=int, choices=(9201, 9202), default=9201)
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--self", dest="self_play", action="store_true")
    a = ap.parse_args(sys.argv[1:] if argv is None else argv)
    if a.run:
        run(a.pool, a.seed, a.workers, a.self_play)
    elif a.check:
        sys.exit(check())
    elif a.read:
        emit(read(), S2 / "result.txt")
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()

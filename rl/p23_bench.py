"""Plan row P23 (evaluation only, no training): how four pilots thin their own deck in the untimed game, on V7's exact games.

The lists' level-0 games of V7 (D8's 8 lists in their field, 18 deals a field deck, deal seeds 9401 and 9402, greedy on both seats,
untimed), replayed with env/remote_worker.js's opt-in `deckTrace` on the lists' side. Per game it reports whether the side's deck
reached 7 cards, its voluntary thinning plays (a move after which its own deck was smaller) by the deck before, and, at main-phase
decisions with 7 cards or fewer, each legal option played out on a clone: a restraint decision has a thinning and a non-thinning
option. Only deck counts are used, never card names or types.

  .venv/Scripts/python -m rl.p23_bench --run --pilot V-free --seed 1 [--limit-bodies 1 --out-dir runs/P23/smoke --workers 4]
  .venv/Scripts/python -m rl.p23_bench --check V-free [--out-dir runs/P23/smoke]    replay check against V7's stored rows; exit 1 over 0.5%
  .venv/Scripts/python -m rl.p23_bench --read                                       the readout and the bands (runs/P23/result.txt)
"""
import argparse
import collections
import json
import math
import sys
import time
from pathlib import Path

import numpy as np

from rl.energy_bench import DEALS, OUT as D8, SEEDS
from rl.outcome_head import emit

ROOT = Path(__file__).resolve().parent.parent
P23 = ROOT / "runs/P23"
V7U = ROOT / "runs/V7/U"
PILOTS = {"V-free": "runs/P17/Vfree/checkpoint.pt", "V-re": "runs/P17/Vre/checkpoint.pt",
          "C49-sd": "runs/baseline/C49-sd/model_it00199.pt", "A150": "runs/P12/A/checkpoint.pt",
          # P21/P22's arms at their last checkpoint (research's ask, 12:05 CT 12-04): beside lines with no band, run with
          # --out-dir runs/P21/trace after P21's chain ends; they have no V7 rows, so --check does not apply to them
          "U1": "runs/P21/U1/checkpoint.pt", "U0": "runs/P21/U0/checkpoint.pt", "L1": "runs/P21/L1/checkpoint.pt"}
DEAL_N = 18                                        # V7's deals a field deck (of D8's 20)
BOOT = 1000
FAULT = 0.005                                      # --check fails when more than this share of games differs


def run(a) -> None:
    """Play one pilot's V7 lists games on one deal seed with deckTrace on; per body into <out-dir>/<pilot>/s<seed>.json."""
    from rl import limits
    from rl.gpu_matrix import canon_of, chain_of, history_of, load_policy, shards_for
    from rl.remote import RemotePool
    from rl.swap_bench import hold
    spec = json.loads((D8 / "spec.json").read_text(encoding="utf-8"))
    gs = SEEDS[a.seed]
    out = (ROOT / a.out_dir if a.out_dir else P23) / a.pilot / f"s{a.seed}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    cell = json.loads(out.read_text(encoding="utf-8")) if out.exists() else {"seed": a.seed, "game_seed": gs, "done": [], "results": [],
                                                                             "seconds": 0.0, "workers": a.workers}
    keep = list(range(8))[: a.limit_bodies or None]
    workers = limits.cap_workers(a.workers)
    limits.apply("cuda", workers)
    model, _ = load_policy(PILOTS[a.pilot], "cuda")
    models = {0: model}
    rp = RemotePool(workers)
    rp.pace = 0.25
    try:
        for bi in keep:
            b = spec["bodies"][bi]
            if bi in cell["done"]:
                continue
            if (ROOT / "runs" / "GPU-PAUSE").exists():
                print("GPU-PAUSE: saved, stopping at a body boundary", flush=True)
                return
            hold(print)
            t0 = time.time()
            decks, jobs, where = [b], [], {}
            for o in b["fields"]["lists"]:
                decks.append(spec["lists"][o])
            for oi, o in enumerate(b["fields"]["lists"]):
                for d in range(DEAL_N):
                    seed = gs * 1000003 + ((bi * 2 + 0) * 40 + oi) * DEALS + d      # energy_bench's seed, field "lists" (index 0)
                    where[seed] = (o, d)
                    jobs.append({"i": 0, "j": 1 + oi, "iSeat": 1 + d % 2, "seed": seed})
            replies = []
            for shards in shards_for(jobs, workers, keyed=True):
                msgs = [{"cmd": "games", "encoding": "tokens", "decks": decks, "jobs": s, "greedy": True, "concurrency": 64, "valueAtTurn": 0,
                         "history": history_of(models), "chain": chain_of(models), "canon": canon_of(models), "roundTurns": 0,
                         "deckTrace": True} for s in shards]
                replies += rp.collect(msgs, models, "cuda")
            n = err = 0
            for r in (x for rep in replies for x in rep["results"]):
                o, d = where[r["seed"]]
                cell["results"].append({"b": bi, "o": o, "d": d, "w": r["winner"], "seat": r["iSeat"], "ending": r.get("ending"), "t": r.get("turns"),
                                        "st": r.get("steps"), "error": bool(r.get("error")), "deckTrace": r.get("deckTrace")})
                n += 1
                err += bool(r.get("error"))
            assert n == len(jobs)
            cell["done"].append(bi)
            cell["seconds"] = round(cell["seconds"] + time.time() - t0, 1)
            out.write_text(json.dumps(cell), encoding="utf-8")
            print(time.strftime("%Y-%m-%d %H:%M:%S ") + f"P23 {a.pilot} s{a.seed}: body {bi} done, {n} games ({err} errors), "
                  f"{len(cell['done'])} of {len(keep)} bodies, {cell['seconds']:.0f} s", flush=True)
    finally:
        rp.close()


def load(pilot: str, folder: Path = None) -> dict:
    """{deal seed (1 or 2): cell file} of one pilot's P23 games."""
    f = (folder or P23) / pilot
    return {s: json.loads((f / f"s{s}.json").read_text(encoding="utf-8")) for s in (1, 2) if (f / f"s{s}.json").exists()}


def check(a) -> int:
    """The replay check: each game matched by (deal seed, body, opponent, deal) to V7's stored level-0 lists row; count the
    games whose ending or winner differ. Returns 1 when over 0.5% of the games differ."""
    bad = n = missing = 0
    for s, c in load(a.check, ROOT / a.out_dir if a.out_dir else None).items():
        v7 = json.loads((V7U / a.check / f"s{s}.json").read_text(encoding="utf-8"))["results"]
        ref = {(x["b"], x["o"], x["d"]): x for x in v7 if x["k"] == 0 and x["f"] == "lists"}
        for x in c["results"]:
            r = ref.get((x["b"], x["o"], x["d"]))
            if r is None:
                missing += 1
                continue
            n += 1
            bad += x["ending"] != r["ending"] or x["w"] != r["w"]
    print(f"P23 check {a.check}: {n} games matched to V7's rows ({missing} without a V7 row), {bad} differ in ending or winner "
          f"({bad / max(n, 1):.4%}; fault over {FAULT:.1%})")
    return 1 if n == 0 or bad > FAULT * n else 0


def boot_ratio(num: np.ndarray, den: np.ndarray) -> tuple:
    """sum(num) / sum(den) with a bootstrap SE over games resampled with replacement (1000 draws, rng seed 0)."""
    if den.sum() == 0:
        return float("nan"), float("nan")
    rng = np.random.default_rng(0)
    idx = rng.integers(len(num), size=(BOOT, len(num)))
    d = den[idx].sum(1)
    est = num[idx].sum(1)[d > 0] / d[d > 0]
    return float(num.sum() / den.sum()), float(est.std(ddof=1))


def stats(rows: list) -> dict:
    """One pilot-seed's measures from its error-free games."""
    T = [x["deckTrace"] for x in rows]
    n = len(rows)
    lost = np.array([x["ending"] == "deck-out" and x["w"] in (1, 2) and x["w"] != x["seat"] for x in rows])
    thin7 = np.array([t["thin7"] for t in T])
    p0 = np.array([t["thinPlays"][0] for t in T])
    den = np.array([t["restraint"][0] for t in T])
    num = np.array([t["restraint"][1] for t in T])
    a, se_a = boot_ratio(num, den)
    reach = np.array([t["reach7"] for t in T])
    tt = np.array([x["t"] for x in rows])[lost]
    t7 = np.array([t["turns7"] for t in T]).sum(0)
    return {"n": n, "a": a, "se_a": se_a, "den": int(den.sum()), "num": int(num.sum()), "b": reach.mean(), "se_b": math.sqrt(reach.mean() * (1 - reach.mean()) / n),
            "lost": int(lost.sum()), "thin7_lost": thin7[lost].mean() if lost.any() else float("nan"),
            "over_lost": p0[lost].mean() if lost.any() else float("nan"), "thin7_rest": thin7[~lost].mean(),
            "plays": np.array([t["thinPlays"] for t in T]).mean(0), "none": t7[1] / t7[0] if t7[0] else float("nan"), "t7": t7,
            "tmean": tt.mean() if len(tt) else float("nan"), "t95": np.percentile(tt, 95) if len(tt) else float("nan"),
            "probes": sum(t["probes"] for t in T), "perr": sum(t["probeErrors"] for t in T)}


def read(folder: Path = None) -> list:
    """The readout per pilot and deal seed, and the bands comparing V-free with V-re."""
    L = ["P23: the lists' level-0 games of V7 (8 lists, 23 field decks, 18 deals), untimed, greedy; the lists' side traced; deal seeds 9401 and 9402"]
    S = {}
    for name in PILOTS:
        for s, c in load(name, folder).items():
            rows = [x for x in c["results"] if not x["error"] and x["deckTrace"]]
            if not rows:
                continue
            m = S[(name, s)] = stats(rows)
            L.append(f"{name} s{s} ({m['n']} games, {len(c['results']) - m['n']} errors): (a) restraint {m['a']:.4f} (SE {m['se_a']:.4f}; {m['num']} of {m['den']} decisions) | "
                     f"(b) exposure {m['b']:.4f} (SE {m['se_b']:.4f}) | deck-out losses {m['lost']}: thin7 share {m['thin7_lost']:.4f}, deck-<=7 thinning plays a game "
                     f"{m['over_lost']:.4f} | thin7 share in the other games {m['thin7_rest']:.4f} | thinPlays a game [<=7, 8-15, >=16] "
                     f"{' '.join(f'{v:.3f}' for v in m['plays'])} | at <=7: turns with a thinning option {m['t7'][0]}, of them none taken "
                     f"{m['none']:.4f} | deck-out losses' game turns mean {m['tmean']:.1f}, 95th percentile {m['t95']:.0f} | probes {m['probes']}, probeErrors {m['perr']}")
    if all((p, s) in S for p in ("V-free", "V-re") for s in (1, 2)):
        over, attr = [], []
        for s in (1, 2):
            f, r = S[("V-free", s)], S[("V-re", s)]
            d, se = f["a"] - r["a"], math.hypot(f["se_a"], r["se_a"])
            db, seb = f["b"] - r["b"], math.hypot(f["se_b"], r["se_b"])
            over.append(d > 2 * se and d >= 0.10)
            attr.append(abs(d) <= 2 * se and db > 2 * seb)
            L.append(f"V-free minus V-re at s{s}: (a) {d:+.4f} (SE {se:.4f}) | (b) {db:+.4f} (SE {seb:.4f})")
        R1, R2 = all(over), all(attr)
        L.append(f"R-overdraw (a higher under V-free by more than 2 SE and at least 0.10, both seeds): {R1} | R-attrition (a within 2 SE, (b) higher "
                 f"under V-free by more than 2 SE, both seeds): {R2}")
        L.append("P23 band: " + ("both (R-overdraw and R-attrition)" if R1 and R2 else "R-overdraw" if R1 else "R-attrition" if R2 else "between, no claim"))
    else:
        L.append("P23 band: V-free and V-re not both read at both deal seeds, no claim")
    return L


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", action="store_true")
    ap.add_argument("--pilot", choices=list(PILOTS))
    ap.add_argument("--seed", type=int, choices=(1, 2), default=1)
    ap.add_argument("--workers", type=int, default=14)
    ap.add_argument("--limit-bodies", type=int, default=0, help="the first n of the 8 bodies (the smoke test)")
    ap.add_argument("--out-dir", help="the cells' folder (default runs/P23)")
    ap.add_argument("--check", choices=list(PILOTS), help="replay check of a pilot's games against V7's stored rows")
    ap.add_argument("--read", action="store_true")
    a = ap.parse_args(argv)
    if a.run:
        run(a)
    if a.check:
        sys.exit(check(a))
    if a.read:
        d = ROOT / a.out_dir if a.out_dir else P23
        emit(read(d if a.out_dir else None), d / "result.txt")


if __name__ == "__main__":
    main()

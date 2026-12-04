"""Plan row D9c (research 21:25 CT 11-30, A218 note's RESEARCH CALL 2; evaluation only and diagnostic: the lists as the field and
pilot-v2 as the judge both carry the human prior, so nothing it finds seeds the method): D9b's pilot-v2 climb from deck 117 with the
field varied alone, the 24 lists in place of D0's 12 loop decks (state in runs/D9c: rl/climb_bench.py --out runs/D9c --build --pilot
... --field lists), then under pilot-v2 both endpoints (D9b's, climbed against D0's field, and D9c's, against the lists') against both
fields, a 2 x 2 of endpoint by field (20 deals a field deck, deal seed 9699). The lists' games keep D9b's seed keys (0-23), so D9b's
endpoint replays its own games against the lists (0.5031 in #1316); D0's decks take keys 24-35.

  .venv/Scripts/python -m rl.d9c_bench --endpoints      (runs/D9c/endpoints.json)
  .venv/Scripts/python -m rl.d9c_bench --read
"""
import argparse
import collections
import json
import math
from pathlib import Path

import numpy as np

from rl.outcome_head import emit

ROOT = Path(__file__).resolve().parent.parent
D9B, D9C = ROOT / "runs/D9b", ROOT / "runs/D9c"
PILOT_V2 = "runs/baseline/pilot-v2/model_it00349.pt"
ENDPOINT_SEED, DEALS = 9699, 20                   # D9b's endpoint games
D9B_LISTS = 0.5031                                # D9b's endpoint against the 24 lists under pilot-v2 (#1316)
LISTS_MEDIAN = "13.5/28/18"


def state(d: Path) -> dict:
    return json.loads((d / "state.json").read_text(encoding="utf-8"))


def fields() -> dict:
    spec8 = json.loads((ROOT / "runs/D8/spec.json").read_text(encoding="utf-8"))
    return {f: [{"name": d["name"], "cards": d["cards"]} for d in spec8[k]] for f, k in (("the 24 lists", "lists"), ("D0's 12 decks", "d0"))}


def endpoints(workers: int) -> None:
    from rl import limits
    from rl.block_bench import CLOCK
    from rl.gpu_matrix import GpuMatrix, load_policy
    from rl.remote import RemotePool
    from rl.swap_bench import hold
    Fs = fields()
    opp = Fs["the 24 lists"] + Fs["D0's 12 decks"]
    n, nl = len(opp), len(Fs["the 24 lists"])
    decks = opp + [{"name": "D9b's endpoint", "cards": state(D9B)["base"]}, {"name": "D9c's endpoint", "cards": state(D9C)["base"]}]
    pairs = [(n + q, f) for q in (0, 1) for f in range(n)]
    keys = [f for _ in (0, 1) for f in range(n)]          # lists 0-23 as in D9b's endpoint games; D0's decks 24-35
    workers = limits.cap_workers(workers)
    limits.apply("cuda", workers)
    model, _ = load_policy(PILOT_V2, "cuda")
    hold(print)
    rp = RemotePool(workers)
    rp.pace = 0.25
    try:
        gm = GpuMatrix.attach(model, rp, workers, device="cuda")
        gm.play(decks, DEALS, ENDPOINT_SEED, pairs=pairs, pair_keys=keys, round_turns=CLOCK)
    finally:
        rp.close()
    games = [{"q": r["i"] - n, "f": r["j"], "field": "the 24 lists" if r["j"] < nl else "D0's 12 decks", "seed": r["seed"],
              "error": bool(r.get("error")), "s": 1.0 if r["winner"] == r["iSeat"] else 0.0 if r["winner"] in (1, 2) else 0.5} for r in gm.results]
    (D9C / "endpoints.json").write_text(json.dumps({"seed": ENDPOINT_SEED, "deals": DEALS, "judge": PILOT_V2, "games": games}), encoding="utf-8")
    print(f"D9c endpoints under pilot-v2: {len(games)} games, {sum(x['error'] for x in games)} errors", flush=True)


def read() -> list:
    import rl.climb_bench as cb
    _, _, card, _, pte, nbasic = cb.tools()
    trainers = lambda d: sum(card[c]["superType"] == 2 for c in d)
    L8 = fields()["the 24 lists"]
    dist = lambda d: min(60 - sum((collections.Counter(d) & collections.Counter(x["cards"])).values()) for x in L8)
    out = ["D9c: D9b's pilot-v2 climb from deck 117 with the field varied alone, the 24 lists in place of D0's 12 loop decks (evaluation "
           "only, diagnostic: the lists as the field and pilot-v2 as the judge both carry the human prior; nothing it finds seeds the method)"]
    if not (D9C / "state.json").exists():
        return out + ["D9c's climb: not started"]
    cb.OUT = D9C
    for line in cb.read()[1:]:
        if not line.startswith("D9 band"):             # D9's own band and prediction are not this row's
            out.append("lists' field climb | " + line.replace(" (the prediction written before the run: it does not fall)", ""))
    st, b9 = state(D9C), state(D9B)["base"]
    e, s0 = st["base"], st["deck117"]
    ended = bool(st.get("final"))
    out.append(f"lists' field {'endpoint' if ended else 'current base'}: P / T / E {pte(e)}, basic Energy {nbasic(e)}, Trainers {trainers(e)}, cards "
               f"from the nearest list {dist(e)} | D9b's endpoint (D0's field) {pte(b9)}, basic Energy {nbasic(b9)}, Trainers {trainers(b9)}, "
               f"{dist(b9)} from the nearest list | the start, deck 117, {pte(s0)}, basic Energy {nbasic(s0)}, Trainers {trainers(s0)} | the lists' "
               f"median {LISTS_MEDIAN} (evaluation only)")
    f = D9C / "endpoints.json"
    if f.exists():
        ep = json.loads(f.read_text(encoding="utf-8"))
        for fname in ("the 24 lists", "D0's 12 decks"):
            rows = [x for x in ep["games"] if x["field"] == fname]
            by = collections.defaultdict(dict)
            for x in rows:
                if not x["error"]:
                    by[(x["f"], x["seed"])][x["q"]] = x["s"]
            m = [float(np.mean([v[q] for v in by.values() if q in v])) for q in (0, 1)]
            d = np.array([v[1] - v[0] for v in by.values() if 0 in v and 1 in v])
            out.append(f"endpoints against {fname} under pilot-v2 ({ep['deals']} deals a field deck, deal seed {ep['seed']}; {len(rows)} games, "
                       f"{sum(x['error'] for x in rows)} errors): D9b's endpoint {m[0]:.4f}"
                       + (f" (its own run, #1316: {D9B_LISTS:.4f})" if fname == "the 24 lists" else "")
                       + f" | D9c's endpoint {m[1]:.4f} | D9c's minus D9b's, paired by deal {d.mean():+.4f} (SE {d.std(ddof=1) / math.sqrt(len(d)):.4f}; "
                       f"{len(d)} deals)")
    if not ended:
        return out + ["D9c band: read when the climb has ended (interim)"]
    after1 = any(x.get("applied") for x in st["cycles"] if x["cycle"] > 1)
    b0, t0, b, t = nbasic(s0), trainers(s0), nbasic(e), trainers(e)
    if not after1:
        band = "R-stalls: the lists'-field climb confirms nothing after its first cycle; no reading on shape"
    elif b <= b0 + 2 and t >= t0 - 3:
        band = ("R-field: against the lists' own field the climb does not go Energy-heavy, so the excess at D0's field is its field's; level D "
                "needs a field that co-evolves toward strength, not only a better judge")
    elif b >= b0 + 4 and t <= t0 - 4:
        band = ("R-not-field: the climb goes Energy-heavy against the lists' own field too, so the field is not what carries the direction at "
                "deck 117; the judge's residual (P12) or the spec (D8i) does")
    else:
        band = "between, no claim"
    out.append(f"D9c band (seed 1; a lead until seed 2 replicates it, charter 5.5): {band} | basic Energy {b0} to {b} (R-field at most {b0 + 2}, "
               f"R-not-field at least {b0 + 4}) | Trainers {t0} to {t} (R-field at least {t0 - 3}, R-not-field at most {t0 - 4}) | confirms after "
               f"its first cycle {after1} | seed 2 for both fields called for {band.startswith(('R-field', 'R-not-field'))}")
    return out


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--endpoints", action="store_true")
    ap.add_argument("--read", action="store_true")
    ap.add_argument("--workers", type=int, default=14)
    a = ap.parse_args(argv)
    if a.endpoints:
        endpoints(a.workers)
    if a.read:
        emit(read())


if __name__ == "__main__":
    main()

"""Plan row D9b (research 19:08 CT; evaluation only): the trust-region climb from deck 117 under two frozen judges, C49-sd (D9's
climb, state in runs/D9) and pilot-v2 (state in runs/D9b; rl/climb_bench.py --out runs/D9b --pilot ...), then the endpoint
readout: each climb's last base against the 24 lists in their own field under both judges (a 2 x 2 of endpoint by judge, 20 deals
a list, the two endpoints meeting each list on the same deals), each endpoint's distance to the nearest list (cards differing),
and the row's bands. pilot-v2 is a diagnostic judge only (its training decks are the lists' card pool, #1293); nothing it judges
seeds the method.

  .venv/Scripts/python -m rl.d9b_bench --endpoints      (runs/D9b/endpoints.json)
  .venv/Scripts/python -m rl.d9b_bench --read
"""
import argparse
import collections
import json
import math
from pathlib import Path

import numpy as np

from rl.outcome_head import emit

ROOT = Path(__file__).resolve().parent.parent
JUDGES = {"C49-sd": "runs/baseline/C49-sd/model_it00199.pt", "pilot-v2": "runs/baseline/pilot-v2/model_it00349.pt"}
ARMS = {"C49-sd": ROOT / "runs/D9", "pilot-v2": ROOT / "runs/D9b"}
ENDPOINT_SEED, DEALS = 9699, 20
LISTS_MEDIAN = "13.5/28/18"


def state(arm: str) -> dict:
    return json.loads((ARMS[arm] / "state.json").read_text(encoding="utf-8"))


def lists() -> list:
    return [{"name": d["name"], "cards": d["cards"]} for d in json.loads((ROOT / "runs/D8/spec.json").read_text(encoding="utf-8"))["lists"]]


def endpoints(workers: int) -> None:
    from rl import limits
    from rl.block_bench import CLOCK
    from rl.gpu_matrix import GpuMatrix, load_policy
    from rl.remote import RemotePool
    from rl.swap_bench import hold
    L = lists()
    E = {a: state(a)["base"] for a in ARMS}
    decks = L + [{"name": f"endpoint under {a}", "cards": E[a]} for a in ARMS]
    n = len(L)
    pairs = [(n + q, l) for q in range(len(ARMS)) for l in range(n)]
    keys = [l for _ in ARMS for l in range(n)]
    out = {"seed": ENDPOINT_SEED, "deals": DEALS, "arms": list(ARMS), "judges": {}}
    workers = limits.cap_workers(workers)
    limits.apply("cuda", workers)
    for jn, jp in JUDGES.items():
        model, _ = load_policy(jp, "cuda")
        hold(print)
        rp = RemotePool(workers)
        rp.pace = 0.25
        try:
            gm = GpuMatrix.attach(model, rp, workers, device="cuda")
            gm.play(decks, DEALS, ENDPOINT_SEED, pairs=pairs, pair_keys=keys, round_turns=CLOCK)
        finally:
            rp.close()
        out["judges"][jn] = [{"q": r["i"] - n, "l": r["j"], "seed": r["seed"], "error": bool(r.get("error")),
                              "s": 1.0 if r["winner"] == r["iSeat"] else 0.0 if r["winner"] in (1, 2) else 0.5} for r in gm.results]
        print(f"D9b endpoints under {jn}: {len(gm.results)} games, {sum(x['error'] for x in out['judges'][jn])} errors", flush=True)
    (ARMS["pilot-v2"] / "endpoints.json").write_text(json.dumps(out), encoding="utf-8")


def climbs(arm: str) -> tuple:
    """(the climb's lines from rl/climb_bench.py read, R-climbs or not, confirmed anything after cycle 1) for one arm."""
    import rl.climb_bench as cb
    cb.OUT = ARMS[arm]
    lines = cb.read()
    st = state(arm)
    applied = [x for x in st["cycles"] if x.get("applied")]
    ok_ratio = all(next(t for t in x["attempts"] if t["k"] == x["applied"]["k"])["ratio"] >= 0.5 for x in applied)
    f = st.get("final") or {}
    stalls = any(x["cycle"] > 1 and x["batch"] and not x.get("applied") for x in st["cycles"])
    r_climbs = bool(applied) and ok_ratio and f.get("gain", 0) > 2 * f.get("se", 1) and not stalls
    after1 = any(x.get("applied") for x in st["cycles"] if x["cycle"] > 1)
    return lines, r_climbs, after1


def read() -> list:
    from rl.climb_bench import tools
    _, _, card, basicE, pte, nbasic = tools()
    trainers = lambda d: sum(card[c]["superType"] == 2 for c in d)
    L = lists()

    def dist(d):                                        # cards differing from the nearest list (60 minus the multiset overlap)
        cd = collections.Counter(d)
        return min(60 - sum((cd & collections.Counter(x["cards"])).values()) for x in L)
    out = [f"D9b: the trust-region climb from deck 117 under two frozen judges (C49-sd, D9's climb; pilot-v2, diagnostic only), "
           f"evaluation only"]
    res = {}
    for arm in ARMS:
        if not (ARMS[arm] / "state.json").exists():
            out.append(f"{arm}'s climb: not started")
            continue
        lines, r_climbs, after1 = climbs(arm)
        st = state(arm)
        e = st["base"]
        res[arm] = {"deck": e, "basic": nbasic(e), "trainers": trainers(e), "dist": dist(e), "climbs": r_climbs, "after1": after1,
                    "stopped": st.get("stopped")}
        out += [f"{arm} climb | {l}" for l in lines[1:]]
        out.append(f"{arm} {'endpoint' if st.get('final') else 'current base'}: P / T / E {pte(e)}, basic Energy {nbasic(e)}, Trainers "
                   f"{trainers(e)}, cards from the nearest list "
                   f"{dist(e)} | deck 117 {pte(st['deck117'])} ({dist(st['deck117'])} from the nearest list) | the lists' median {LISTS_MEDIAN} "
                   + (f"| R-climbs {r_climbs}" if st.get("final") else "| R-climbs: read when this climb ends (interim)"))
    f = ARMS["pilot-v2"] / "endpoints.json"
    if f.exists():
        ep = json.loads(f.read_text(encoding="utf-8"))
        for jn, rows in ep["judges"].items():
            by = collections.defaultdict(dict)
            for x in rows:
                if not x["error"]:
                    by[(x["l"], x["seed"])][x["q"]] = x["s"]
            means = [np.mean([v[q] for v in by.values() if q in v]) for q in range(len(ARMS))]
            d = np.array([v[1] - v[0] for v in by.values() if 0 in v and 1 in v])
            out.append(f"endpoints against the 24 lists under {jn} ({DEALS} deals a list, deal seed {ep['seed']}): C49-sd's endpoint "
                       f"{means[0]:.4f} | pilot-v2's endpoint {means[1]:.4f} | pilot-v2's minus C49-sd's, paired by deal {d.mean():+.4f} "
                       f"(SE {d.std(ddof=1) / math.sqrt(len(d)):.4f}; {len(d)} deals)")
    ended = [a for a in res if state(a).get("final")]   # the chain's final confirmation ends a climb, whether it stopped itself or the stage's time did
    if len(res) == 2 and len(ended) < 2:                 # the band compares two ended climbs only (an interim readout printed one, 20:12 CT)
        out.append(f"D9b band: read when both climbs have ended (ended: {', '.join(ended) or 'none'})")
    if len(res) == 2 and len(ended) == 2:
        c, v = res["C49-sd"], res["pilot-v2"]
        toward = c["climbs"] and v["climbs"] and ((c["basic"] - v["basic"] >= 2 and v["trainers"] - c["trainers"] >= 2) or
                                                   c["dist"] - v["dist"] >= 4)
        same = abs(c["basic"] - v["basic"]) <= 1 and abs(c["trainers"] - v["trainers"]) <= 1 and abs(c["dist"] - v["dist"]) <= 2
        stalls = c["climbs"] and not v["after1"]
        band = ("R-toward-lists: once the judge prices the lists near their count, level D's machinery moves toward them" if toward else
                "R-pilot-v2-stalls: pilot-v2's climb confirms nothing after its first cycle while C49-sd's climbs; nothing read about shape"
                if stalls else
                "R-same-place: the judge's bias is not what keeps level D from the lists' shape at this start" if same else "between, no claim")
        out.append(f"D9b band (seed 1; a seed-1 result alone is a lead, not a finding, until seed 2 replicates it: charter 5.5, A217): {band} | "
                   f"basic Energy C49-sd {c['basic']} pilot-v2 {v['basic']} | Trainers {c['trainers']} {v['trainers']} | "
                   f"cards from the nearest list {c['dist']} {v['dist']} | both climbs R-climbs {c['climbs'] and v['climbs']} | the prediction "
                   f"written before the run: under C49-sd the climb does not lower Energy ({c['basic'] >= nbasic(state('C49-sd')['deck117'])})")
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

"""Plan row P24 (evaluation only, no training): at a pilot's own thin-deck decisions, does holding back win more, and does its value know?

P23's games replayed (V7's lists' level-0 games, deal seeds 9401 and 9402, greedy on both seats, untimed) with env/remote_worker.js's
opt-in `holdBranch`. At main-phase decisions of the lists' seat with a deck of 7 cards or fewer and both a thinning and a non-thinning
option legal, a copy is caught (a seeded coin per kind: thinned = the pilot's choice thins, held = it does not). The pilot's best
thinning option a_t and best non-thinning option a_h are each played on 8 shared re-deals of the hidden cards (env/game.js clone with
the seat as viewer), greedy on both seats to the game's end, and read as Q (win 1, loss 0, draw or cut 0.5), Q_train (a deck-out win
0.5) and the pilot's value at the seat's next asked decision (v in [-1, 1] mapped to [0, 1] by (v + 1) / 2). Deck counts only.

  .venv/Scripts/python -m rl.p24_bench --run --pilot V-free --seed 1 [--limit-bodies 1 --out-dir runs/P24/smoke --workers 3 --p-thin .15 --p-hold .015]
  .venv/Scripts/python -m rl.p24_bench --check [--pilot V-free]     pipeline check; exit 1 on any failure
  .venv/Scripts/python -m rl.p24_bench --read [--out-dir runs/P24/smoke]    the readout and the bands (<out-dir>/result.txt)
"""
import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np

from rl.energy_bench import DEALS, OUT as D8, SEEDS
from rl.outcome_head import emit
from rl.p23_bench import DEAL_N, P23, PILOTS, boot_ratio

ROOT = Path(__file__).resolve().parent.parent
P24 = ROOT / "runs/P24"
DETS = 8
N_THIN, N_HOLD = 600, 300                          # decisions a deal seed asks of V-free; V-re takes all its thinned ones
SALT = 0x24
CHECK_N = 20


def coins(pilot: str, seed: int) -> tuple:
    """(pThin, pHold) for a pilot and deal seed, from P23's counts: restraint [decisions with both kinds, those that thinned]."""
    if pilot == "V-re":
        return 1.0, 0.0
    den = num = 0
    for x in json.loads((P23 / pilot / f"s{seed}.json").read_text(encoding="utf-8"))["results"]:
        if not x["error"] and x["deckTrace"]:
            den += x["deckTrace"]["restraint"][0]
            num += x["deckTrace"]["restraint"][1]
    return min(1.0, N_THIN / num), min(1.0, N_HOLD / (den - num))


def body_jobs(spec: dict, bi: int, gs: int) -> tuple:
    """(decks, jobs, where) of body bi exactly as rl/p23_bench.py builds them."""
    b = spec["bodies"][bi]
    decks, jobs, where = [b], [], {}
    for o in b["fields"]["lists"]:
        decks.append(spec["lists"][o])
    for oi, o in enumerate(b["fields"]["lists"]):
        for d in range(DEAL_N):
            seed = gs * 1000003 + ((bi * 2 + 0) * 40 + oi) * DEALS + d
            where[seed] = (o, d)
            jobs.append({"i": 0, "j": 1 + oi, "iSeat": 1 + d % 2, "seed": seed})
    return decks, jobs, where


def setup(pilot: str, workers: int):
    """(models, pool, helpers) for a pilot: the GPU policy and its rollout workers."""
    from rl import limits
    from rl.gpu_matrix import canon_of, chain_of, history_of, load_policy
    from rl.remote import RemotePool
    workers = limits.cap_workers(workers)
    limits.apply("cuda", workers)
    model, _ = load_policy(PILOTS[pilot], "cuda")
    models = {0: model}
    rp = RemotePool(workers)
    rp.pace = 0.25
    extra = {"history": history_of(models), "chain": chain_of(models), "canon": canon_of(models)}
    return models, rp, workers, extra


def command(decks: list, jobs: list, extra: dict, hb: dict) -> dict:
    """One worker's games command: the pilot greedy on both seats, untimed, with the holdBranch catch."""
    return {"cmd": "games", "encoding": "tokens", "decks": decks, "jobs": jobs, "greedy": True, "concurrency": 64, "valueAtTurn": 0,
            "roundTurns": 0, "holdBranch": hb, **extra}


def run(a) -> None:
    """Play one pilot's V7 lists games on one deal seed with holdBranch on; per body into <out-dir>/<pilot>/s<seed>.json."""
    from rl.gpu_matrix import shards_for
    from rl.swap_bench import hold
    spec = json.loads((D8 / "spec.json").read_text(encoding="utf-8"))
    gs = SEEDS[a.seed]
    p_thin, p_hold = coins(a.pilot, a.seed)
    p_thin, p_hold = a.p_thin if a.p_thin is not None else p_thin, a.p_hold if a.p_hold is not None else p_hold
    out = (ROOT / a.out_dir if a.out_dir else P24) / a.pilot / f"s{a.seed}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    cell = json.loads(out.read_text(encoding="utf-8")) if out.exists() else {
        "seed": a.seed, "game_seed": gs, "pilot": a.pilot, "p": [p_thin, p_hold], "done": [], "rows": [], "eligible": [0, 0],
        "line_errors": 0, "seconds": 0.0, "workers": a.workers}
    keep = list(range(8))[: a.limit_bodies or None]
    models, rp, workers, extra = setup(a.pilot, a.workers)
    try:
        for bi in keep:
            if bi in cell["done"]:
                continue
            if (ROOT / "runs" / "GPU-PAUSE").exists():
                print("GPU-PAUSE: saved, stopping at a body boundary", flush=True)
                return
            hold(print)
            t0 = time.time()
            decks, jobs, _ = body_jobs(spec, bi, gs)
            hb = {"pThin": p_thin, "pHold": p_hold, "dets": DETS, "seed": gs * 31 + SALT}
            replies = []
            for shards in shards_for(jobs, workers, keyed=True):
                replies += rp.collect([command(decks, s, extra, hb) for s in shards], models, "cuda")
            games = sum(len(rep["results"]) for rep in replies)
            assert games == len(jobs)
            err = sum(bool(x.get("error")) for rep in replies for x in rep["results"])
            for rep in replies:
                h = rep["holdBranch"]
                cell["rows"] += [{"b": bi, **r} for r in h["rows"]]
                cell["eligible"][0] += h["eligible"]["thinned"]
                cell["eligible"][1] += h["eligible"]["held"]
                cell["line_errors"] += sum(r["errors"] for r in h["rows"])
            cell["done"].append(bi)
            cell["seconds"] = round(cell["seconds"] + time.time() - t0, 1)
            out.write_text(json.dumps(cell), encoding="utf-8")
            print(time.strftime("%Y-%m-%d %H:%M:%S ") + f"P24 {a.pilot} s{a.seed}: body {bi} done, {games} games ({err} errors), "
                  f"{len(cell['rows'])} decisions caught, {len(cell['done'])} of {len(keep)} bodies, {cell['seconds']:.0f} s", flush=True)
    finally:
        rp.close()


def check(a) -> int:
    """The pipeline check on one worker, body 0's first 60 games, every eligible decision caught until 20: (a) a re-deal changes no
    field the seat sees, and does change the hidden order in some cases; (b) with no re-deal, the actual chosen option played on the
    clone through the Runner reproduces the replay's winner and ending. Returns 1 on any failure."""
    spec = json.loads((D8 / "spec.json").read_text(encoding="utf-8"))
    models, rp, _, extra = setup(a.pilot, 1)
    try:
        decks, jobs, _ = body_jobs(spec, 0, SEEDS[1])
        hb = {"pThin": 1.0, "pHold": 0.3, "dets": DETS, "seed": 1 * 31 + SALT, "max": CHECK_N, "check": CHECK_N}
        rep = rp.collect([command(decks, jobs[:60], extra, hb)], models, "cuda")[0]["holdBranch"]
    finally:
        rp.close()
    c = rep["check"]
    ca, cb = c["a"], c["b"]
    print(f"P24 check {a.pilot}: caught {rep['caught']} decisions ({sum(r['kind'] == 'thinned' for r in rep['rows'])} thinned) in 60 games, "
          f"line errors {sum(r['errors'] for r in rep['rows'])} of {len(rep['rows']) * 2 * DETS}")
    print(f"(a) {ca['n']} decisions x {DETS} re-deals = {ca['redeals']}: seat-visible fields changed in {ca['seenDiff']} (must be 0); "
          f"hidden order changed in {ca['hiddenChanged']} (must be > 0)")
    print(f"(b) {cb['n']} decisions played on a plain clone: {cb['match']} reproduce the replay's winner and ending, {cb['errors']} errors; "
          f"mismatches {cb['bad']}")
    ok = ca["n"] >= CHECK_N and ca["seenDiff"] == 0 and ca["hiddenChanged"] > 0 and cb["n"] >= CHECK_N and cb["match"] == cb["n"]
    print("P24 check: " + ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


def load(folder: Path = None) -> dict:
    """{(pilot, deal seed): cell} of the P24 files."""
    f = folder or P24
    return {(p, s): json.loads((f / p / f"s{s}.json").read_text(encoding="utf-8")) for p in PILOTS for s in (1, 2) if (f / p / f"s{s}.json").exists()}


def decisions(rows: list) -> dict:
    """Per-decision arrays over the re-deals where both options' lines ran: D = option a_h minus a_t of Q, Q_train and V; the
    re-deal halves' D_Q (re-deals 0-3 and 4-7); the game (job seed); the share of a_h lines whose tie marker is 'thinned'."""
    f = lambda v: np.array([np.nan if x is None else x for x in v], float)
    out = {k: [] for k in ("game", "DQ", "DQt", "DV", "h1", "h2", "Qh", "Qt", "Vh", "tie")}
    for r in rows:
        ok = ~(np.isnan(f(r["q"]["t"])) | np.isnan(f(r["q"]["h"])))
        if not ok.any():
            continue
        d = lambda m, x=None: (f(r[m]["h"]) - f(r[m]["t"]))
        dq, dt, dv = d("q"), d("qt"), d("v")
        half = lambda lo, hi: np.nanmean(dq[lo:hi][ok[lo:hi]]) if ok[lo:hi].any() else np.nan
        out["game"].append(r["seed"])
        out["DQ"].append(dq[ok].mean())
        out["DQt"].append(dt[ok].mean())
        out["DV"].append(dv[ok].mean())
        out["h1"].append(half(0, 4))
        out["h2"].append(half(4, 8))
        out["Qh"].append(f(r["q"]["h"])[ok].mean())
        out["Qt"].append(f(r["qt"]["h"])[ok].mean())
        out["Vh"].append(f(r["v"]["h"])[ok].mean())
        out["tie"] += [x for x, g in zip(r["tie"], ok) if g and x is not None]
    return {k: (v if k == "tie" else np.array(v)) for k, v in out.items()}


def mean_se(x: np.ndarray, game: np.ndarray) -> tuple:
    """Mean of x over decisions with a bootstrap SE over games (a game holds several decisions; 1000 draws, rng seed 0)."""
    ids = np.unique(game, return_inverse=True)[1]
    num = np.bincount(ids, weights=x)
    den = np.bincount(ids).astype(float)
    return boot_ratio(num, den)


def agreement(dv: np.ndarray, dq: np.ndarray) -> float:
    """Among decisions with |D_Q| >= 0.25, the share where D_V has D_Q's sign."""
    m = np.abs(dq) >= 0.25
    return float((np.sign(dv[m]) == np.sign(dq[m])).mean()) if m.any() else float("nan")


def sample_stats(rows: list) -> dict:
    """One pilot-seed-kind sample's measures."""
    D = decisions(rows)
    n = len(D["DQ"])
    if n == 0:
        return {"n": 0}
    s = {"n": n, "games": len(set(D["game"])), "pos": float((D["DQ"] > 0).mean()), "agree": agreement(D["DV"], D["DQ"]),
         "agree_t": agreement(D["DV"], D["DQt"]), "corr": float(np.corrcoef(D["DV"], D["DQ"])[0, 1]) if n > 2 else float("nan"),
         "tie": float(np.mean(D["tie"])) if D["tie"] else float("nan"), "n_tie": len(D["tie"]),
         "bias": float((D["Vh"] - D["Qt"]).mean())}
    for k in ("DQ", "DQt", "DV"):
        s[k], s["se_" + k] = mean_se(D[k], D["game"])
    m = (D["h1"] != 0) & (D["h2"] != 0) & ~np.isnan(D["h1"]) & ~np.isnan(D["h2"])
    s["split"] = float((np.sign(D["h1"][m]) == np.sign(D["h2"][m])).mean()) if m.any() else float("nan")
    s["n_split"] = int(m.sum())
    return s


def read(folder: Path = None) -> list:
    """The readout per pilot and deal seed and the P24 band (V-free's two seeds)."""
    L = ["P24: V7's lists' level-0 games (deal seeds 9401, 9402), untimed, greedy; at the lists' decisions with deck <= 7 and both a thinning and a "
         "non-thinning option, a_t and a_h on 8 shared re-deals to the game's end; V = the pilot's value at the seat's next asked decision, "
         "(v + 1) / 2 on [0, 1]; D = a_h minus a_t; SEs bootstrap over games"]
    S = {}
    for (name, s), c in load(folder).items():
        for kind in ("thinned", "held"):
            rows = [r for r in c["rows"] if r["kind"] == kind]
            if not rows:
                continue
            m = S[(name, s, kind)] = sample_stats(rows)
            if not m["n"]:
                continue
            L.append(f"{name} s{s} {kind} ({m['n']} decisions, {m['games']} games; bodies {len(c['done'])}, line errors {c['line_errors']}; "
                     f"P23-style eligible thinned {c['eligible'][0]}, held {c['eligible'][1]}): mean D_Q {m['DQ']:+.4f} (SE {m['se_DQ']:.4f}), share D_Q > 0 {m['pos']:.4f} | "
                     f"mean D_Q_train {m['DQt']:+.4f} (SE {m['se_DQt']:.4f}) | mean D_V {m['DV']:+.4f} (SE {m['se_DV']:.4f}) | agreement with D_Q {m['agree']:.4f}, "
                     f"with D_Q_train {m['agree_t']:.4f} | corr(D_V, D_Q) {m['corr']:.4f} | split-half {m['split']:.4f} ({m['n_split']} decisions) | "
                     f"a_h lines thinning at the next turn {m['tie']:.4f} ({m['n_tie']} lines)"
                     + (f" | calibration where it held: V(a_h) minus Q_train(a_h) {m['bias']:+.4f}" if kind == "held" else ""))
    seeds = (1, 2)
    if all(S.get(("V-free", s, "thinned"), {"n": 0})["n"] for s in seeds):
        F = [S[("V-free", s, "thinned")] for s in seeds]
        pays = all(f["DQ"] > 2 * f["se_DQ"] for f in F)
        tie = all(abs(f["DQ"]) <= 2 * f["se_DQ"] for f in F)
        step1 = "R-hold-pays" if pays else "R-tie" if tie else "between"
        step2 = "n/a (Step 1 is not R-hold-pays)"
        if pays:
            knows = all(f["agree"] >= 0.70 and f["DV"] > 2 * f["se_DV"] for f in F)
            blind = all((f["agree"] <= 0.55 or abs(f["DV"]) <= 2 * f["se_DV"]) and f["agree_t"] <= 0.55 and f["split"] >= 0.70 for f in F)
            if knows:
                step2 = "R-value-knows"
            elif any(not f["split"] >= 0.70 for f in F):
                step2 = "between (split-half reliability under 0.70)"
            elif blind:
                step2 = "R-value-blind"
            else:
                step2 = "between"
            if any(f["agree_t"] > 0.55 and not f["agree"] > 0.55 for f in F):
                L.append("value knows its own payoff (the lever is P21's)")
        L.append(f"P24 band: Step 1 {step1}; Step 2 {step2}")
    else:
        L.append("P24 band: V-free not read at both deal seeds, no claim")
    return L


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", action="store_true")
    ap.add_argument("--pilot", choices=("V-free", "V-re"), default="V-free")
    ap.add_argument("--seed", type=int, choices=(1, 2), default=1)
    ap.add_argument("--workers", type=int, default=14)
    ap.add_argument("--limit-bodies", type=int, default=0, help="the first n of the 8 bodies (the smoke test)")
    ap.add_argument("--out-dir", help="the cells' folder (default runs/P24)")
    ap.add_argument("--p-thin", type=float, help="override the thinned coin (the smoke test)")
    ap.add_argument("--p-hold", type=float, help="override the held coin (the smoke test)")
    ap.add_argument("--check", action="store_true", help="the pipeline check")
    ap.add_argument("--read", action="store_true")
    a = ap.parse_args(argv)
    if a.run:
        run(a)
    if a.check:
        sys.exit(check(a))
    if a.read:
        d = ROOT / a.out_dir if a.out_dir else P24
        emit(read(d), d / "result.txt")


if __name__ == "__main__":
    main()

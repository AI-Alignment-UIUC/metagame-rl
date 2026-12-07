"""Plan row P28 (evaluation only, no training): does playing Computer Search pay with good picks, and not with A150's own?

A150's untimed games of V7's lists' level-0 deals (rl/p23_bench.py's jobs: D8c's 8 lists in their field, deal seeds 9401 and 9402, 18 deals a
field deck), replayed with env/remote_worker.js's opt-in `csBranch`. At the lists' main-phase decisions where playing Computer Search is a
legal option, a copy is caught (a seeded coin). Three branches are played on the same 8 evaluation re-deals, greedy on both seats to the
game's end (a win 1, a loss 0, a draw or cut 0.5, a deck-out win a win): n, the policy's own choice (where it is not Computer Search);
b, Computer Search with the policy's own discard and search picks; v, Computer Search with the value's best picks, chosen on 2 selection
re-deals (odd seeds; the evaluation seeds are even) by the value at the lists' next asked decision, factorized (discard pair, then target).

  .venv/Scripts/python -m rl.p28_bench --run --seed 1 [--limit-bodies 1 --out-dir runs/P28/smoke --workers 3 --device cpu --p 0.05 --deadline EPOCH]
  .venv/Scripts/python -m rl.p28_bench --check [--device cpu]            pipeline check; exit 1 on any failure
  .venv/Scripts/python -m rl.p28_bench --read [--out-dir runs/P28/smoke]  the readout and the bands (<out-dir>/result.txt)
"""
import argparse
import collections
import json
import sys
import time
from pathlib import Path

import numpy as np

from rl.energy_bench import OUT as D8, SEEDS
from rl.outcome_head import emit
from rl.p23_bench import PILOTS
from rl.p24_bench import body_jobs, mean_se

ROOT = Path(__file__).resolve().parent.parent
P28 = ROOT / "runs/P28"
PILOT = "A150"
DETS, SEL_DETS = 8, 2
P_COIN = 0.0058                                   # share of the eligible decisions caught: body 0 had 10849 eligible (314 chosen, 10535 other); 8 bodies x 10849 x 0.0058 is about 500 a deal seed
SALT = 0x28
CHECK_N = 20
GAME_FAULT, LINE_FAULT = 0.02, 0.005


def setup(workers: int, device: str):
    """(models, pool, workers, extra) for A150: the policy on `device` and its rollout workers."""
    from rl import limits
    from rl.gpu_matrix import canon_of, chain_of, history_of, load_policy
    from rl.remote import RemotePool
    workers = limits.cap_workers(workers)
    limits.apply(device, workers)
    model, _ = load_policy(PILOTS[PILOT], device)
    models = {0: model}
    rp = RemotePool(workers)
    rp.pace = 0.25
    extra = {"history": history_of(models), "chain": chain_of(models), "canon": canon_of(models)}
    return models, rp, workers, extra


def command(decks: list, jobs: list, extra: dict, cb: dict) -> dict:
    """One worker's games command: the pilot greedy on both seats, untimed, with the csBranch catch."""
    return {"cmd": "games", "encoding": "tokens", "decks": decks, "jobs": jobs, "greedy": True, "concurrency": 64, "valueAtTurn": 0,
            "roundTurns": 0, "csBranch": cb, **extra}


def run(a) -> None:
    """Play A150's V7 lists games on one deal seed with csBranch on; per body into <out-dir>/s<seed>.json (resumable)."""
    from rl.gpu_matrix import shards_for
    spec = json.loads((D8 / "spec.json").read_text(encoding="utf-8"))
    gs = SEEDS[a.seed]
    p = a.p if a.p is not None else P_COIN
    out = (ROOT / a.out_dir if a.out_dir else P28) / f"s{a.seed}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    cell = json.loads(out.read_text(encoding="utf-8")) if out.exists() else {
        "seed": a.seed, "game_seed": gs, "pilot": PILOT, "p": p, "done": [], "rows": [], "eligible": [0, 0], "games": 0, "game_errors": 0,
        "line_errors": 0, "lines": 0, "seconds": 0.0, "workers": a.workers, "stopped": None}
    keep = list(range(8))[: a.limit_bodies or None]
    models, rp, workers, extra = setup(a.workers, a.device)
    try:
        for bi in keep:
            if bi in cell["done"]:
                continue
            if (ROOT / "runs" / "GPU-PAUSE").exists():
                print("GPU-PAUSE: saved, stopping at a body boundary", flush=True)
                return
            if a.deadline and time.time() > a.deadline:
                cell["stopped"] = f"deadline before body {bi}: {len(cell['rows'])} decisions done"
                out.write_text(json.dumps(cell), encoding="utf-8")
                print("P28 " + cell["stopped"], flush=True)
                return
            if a.device == "cuda":
                from rl.swap_bench import hold
                hold(print)
            t0 = time.time()
            decks, jobs, _ = body_jobs(spec, bi, gs)
            cb = {"p": p, "dets": DETS, "selDets": SEL_DETS, "seed": gs * 31 + SALT, **({"max": a.max} if a.max else {})}
            replies = []
            for shards in shards_for(jobs, workers, keyed=True):
                replies += rp.collect([command(decks, s, extra, cb) for s in shards], models, a.device)
            games = sum(len(rep["results"]) for rep in replies)
            assert games == len(jobs)
            cell["games"] += games
            cell["game_errors"] += sum(bool(x.get("error")) for rep in replies for x in rep["results"])
            for rep in replies:
                h = rep["csBranch"]
                cell["rows"] += [{"b": bi, **r} for r in h["rows"]]
                cell["eligible"][0] += h["eligible"]["cs"]
                cell["eligible"][1] += h["eligible"]["other"]
                cell["line_errors"] += sum(r["errors"] for r in h["rows"])
                cell["lines"] += sum((3 if r["group"] == "other" else 2) * DETS for r in h["rows"])
            cell["done"].append(bi)
            cell["seconds"] = round(cell["seconds"] + time.time() - t0, 1)
            out.write_text(json.dumps(cell), encoding="utf-8")
            print(time.strftime("%Y-%m-%d %H:%M:%S ") + f"P28 {PILOT} s{a.seed}: body {bi} done, {games} games, {len(cell['rows'])} decisions caught "
                  f"(eligible: policy chose it {cell['eligible'][0]}, other {cell['eligible'][1]}), game errors {cell['game_errors']}, "
                  f"line errors {cell['line_errors']} of {cell['lines']}, {len(cell['done'])} of {len(keep)} bodies, {cell['seconds']:.0f} s", flush=True)
            if cell["game_errors"] > GAME_FAULT * cell["games"] or cell["line_errors"] > LINE_FAULT * max(cell["lines"], 1):
                cell["stopped"] = "fault: game or line errors over the stop rule"
                out.write_text(json.dumps(cell), encoding="utf-8")
                print("P28 STOP: " + cell["stopped"], flush=True)
                sys.exit(1)
    finally:
        rp.close()


def check(a) -> int:
    """The pipeline check on one worker, body 0's first 60 games, every eligible decision caught until 20: (a) with no re-deal, the actual
    chosen option played on a plain clone through the Runner reproduces the replay's winner and ending; (b) no selection re-deal seed
    equals an evaluation one. Returns 1 on any failure."""
    spec = json.loads((D8 / "spec.json").read_text(encoding="utf-8"))
    models, rp, _, extra = setup(1, a.device)
    try:
        decks, jobs, _ = body_jobs(spec, 0, SEEDS[1])
        cb = {"p": 1.0, "dets": DETS, "selDets": SEL_DETS, "seed": 1 * 31 + SALT, "max": CHECK_N, "check": CHECK_N}
        rep = rp.collect([command(decks, jobs[:60], extra, cb)], models, a.device)[0]["csBranch"]
    finally:
        rp.close()
    c, rows = rep["check"], rep["rows"]
    b, sd = c["b"], c["seeds"]
    lines = sum((3 if r["group"] == "other" else 2) * DETS for r in rows)
    print(f"P28 check {PILOT}: caught {rep['caught']} decisions ({sum(r['group'] == 'cs' for r in rows)} where the policy chose it) in 60 games, "
          f"line errors {sum(r['errors'] for r in rows)} of {lines}, selection errors {sum(r['selErrors'] for r in rows)}")
    print(f"(a) {b['n']} decisions played on a plain clone: {b['match']} reproduce the replay's winner and ending, {b['errors']} errors; mismatches {b['bad']}")
    print(f"(b) {sd['decisions']} decisions: {sd['seeds']} re-deal seeds ({DETS} evaluation, {SEL_DETS} selection each), selection seeds equal to an evaluation seed: {sd['overlap']} (must be 0)")
    ok = b["n"] >= CHECK_N and b["match"] == b["n"] and sd["overlap"] == 0
    print("P28 check: " + ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


def load(folder: Path = None) -> dict:
    """{deal seed: cell} of the P28 files."""
    f = folder or P28
    return {s: json.loads((f / f"s{s}.json").read_text(encoding="utf-8")) for s in (1, 2) if (f / f"s{s}.json").exists()}


def decisions(rows: list, group: str) -> dict:
    """Per-decision arrays of one group over the re-deals where its lines all ran. 'other': D_b = Q(b) - Q(n), D_v = Q(v) - Q(n),
    D_vb = Q(v) - Q(b); 'cs': D_vb only. Halves: re-deals 1-4 and 5-8 (h1, h2 per difference); game: the job seed."""
    f = lambda v: np.array([np.nan if x is None else x for x in v], float)
    names = ("Db", "Dv", "Dvb") if group == "other" else ("Dvb",)
    out = {k: [] for k in ("game", *names, *(k + h for k in names for h in ("1", "2")))}
    for r in rows:
        if r["group"] != group or not r["q"]["b"] or not r["q"]["v"] or len(r["q"]["v"]) < DETS or len(r["q"]["b"]) < DETS:
            continue
        n = f(r["q"]["n"]) if group == "other" else np.zeros(DETS)
        if group == "other" and len(r["q"]["n"]) < DETS:
            continue
        b, v = f(r["q"]["b"]), f(r["q"]["v"])
        ok = ~(np.isnan(n) | np.isnan(b) | np.isnan(v))
        if not ok.any():
            continue
        d = {"Db": b - n, "Dv": v - n, "Dvb": v - b}
        out["game"].append(r["seed"])
        for k in names:
            out[k].append(d[k][ok].mean())
            for h, (lo, hi) in (("1", (0, 4)), ("2", (4, 8))):
                m = ok[lo:hi]
                out[k + h].append(d[k][lo:hi][m].mean() if m.any() else np.nan)
    return {k: np.array(v) for k, v in out.items()}


def split(h1: np.ndarray, h2: np.ndarray) -> tuple:
    """Share of decisions where the two halves' differences have the same sign (both nonzero), and how many such decisions."""
    m = (h1 != 0) & (h2 != 0) & ~np.isnan(h1) & ~np.isnan(h2)
    return (float((np.sign(h1[m]) == np.sign(h2[m])).mean()) if m.any() else float("nan")), int(m.sum())


def names(keys: list) -> collections.Counter:
    """Counts of card names from option keys ('pick|Name')."""
    return collections.Counter(k[5:] for k in keys)


def read(folder: Path = None) -> list:
    """The readout per deal seed and the P28 band."""
    L = ["P28: A150's V7 lists' level-0 games (deal seeds 9401, 9402), untimed, greedy; at the lists' decisions where Computer Search is legal, "
         "n (the policy's choice), b (Computer Search, its own picks) and v (Computer Search, the value's best picks) on 8 shared re-deals to "
         "the game's end; Q: win 1, loss 0, draw or cut 0.5, deck-out win 1; D_b = Q(b) - Q(n), D_v = Q(v) - Q(n); SEs bootstrap over games (1000 draws)"]
    S = {}
    for s, c in load(folder).items():
        rows = [r for r in c["rows"] if r["val"] is not None and r["own"] is not None]
        D = decisions(c["rows"], "other")
        C = decisions(c["rows"], "cs")
        m = S[s] = {}
        L.append(f"s{s}: bodies {len(c['done'])}, games {c['games']} (errors {c['game_errors']}), decisions caught {len(c['rows'])} "
                 f"(eligible: policy chose it {c['eligible'][0]}, other {c['eligible'][1]}), line errors {c['line_errors']} of {c['lines']}, "
                 f"fallbacks {sum(r['fallbacks'] for r in c['rows'])}, {c['seconds']:.0f} s" + (f", STOPPED: {c['stopped']}" if c["stopped"] else ""))
        if len(D["game"]):
            for k in ("Db", "Dv", "Dvb"):
                m[k], m["se_" + k] = mean_se(D[k], D["game"])
                m["rel_" + k], m["nrel_" + k] = split(D[k + "1"], D[k + "2"])
            L.append(f"s{s} other group ({len(D['game'])} decisions, {len(set(D['game']))} games): D_b {m['Db']:+.4f} (SE {m['se_Db']:.4f}), "
                     f"D_v {m['Dv']:+.4f} (SE {m['se_Dv']:.4f}), D_v - D_b {m['Dvb']:+.4f} (SE {m['se_Dvb']:.4f}) | split-half sign reliability "
                     f"D_b {m['rel_Db']:.4f} ({m['nrel_Db']}), D_v {m['rel_Dv']:.4f} ({m['nrel_Dv']}), D_v - D_b {m['rel_Dvb']:.4f} ({m['nrel_Dvb']})")
        if len(C["game"]):
            e, se = mean_se(C["Dvb"], C["game"])
            rel, nrel = split(C["Dvb1"], C["Dvb2"])
            L.append(f"s{s} group where the policy chose Computer Search ({len(C['game'])} decisions, {len(set(C['game']))} games): D_v - D_b "
                     f"{e:+.4f} (SE {se:.4f}), split-half {rel:.4f} ({nrel})")
        if rows:
            dd = np.mean([sorted(r["own"]["discard"]) != sorted(r["val"]["discard"]) for r in rows])
            ds = np.mean([r["own"]["search"] != r["val"]["search"] for r in rows])
            L.append(f"s{s} the value's picks differ from the policy's: discard pair {dd:.4f}, search target {ds:.4f}, either "
                     f"{np.mean([sorted(r['own']['discard']) != sorted(r['val']['discard']) or r['own']['search'] != r['val']['search'] for r in rows]):.4f} "
                     f"({len(rows)} decisions; mean pairs scored {np.mean([r['pairs'] for r in rows]):.1f}, targets {np.mean([r['targets'] for r in rows]):.1f})")
            po, pv = names([r["own"]["search"] for r in rows]), names([r["val"]["search"] for r in rows])
            top = [k for k, _ in (po + pv).most_common(10)]
            L.append(f"s{s} search target by card name, policy | value: " + "; ".join(f"{k} {po[k]} | {pv[k]}" for k in top))
    if all(s in S and "Db" in S[s] for s in (1, 2)):
        F = [S[s] for s in (1, 2)]
        poor = all(f["Dvb"] > 2 * f["se_Dvb"] for f in F)
        pays = all(f["Db"] > 2 * f["se_Db"] for f in F)
        held = all(f["Db"] <= 2 * f["se_Db"] and f["Dv"] <= 2 * f["se_Dv"] for f in F)
        tags = [t for t, v in (("R-pick-poor", poor), ("R-cs-pays", pays), ("R-cs-held-rightly", held)) if v]
        L.append("P28 band: " + (" and ".join(tags) if tags else "between"))
    else:
        L.append("P28 band: not read at both deal seeds, no claim")
    return L


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", action="store_true")
    ap.add_argument("--seed", type=int, choices=(1, 2), default=1)
    ap.add_argument("--workers", type=int, default=14)
    ap.add_argument("--device", default="cuda")
    ap.add_argument("--limit-bodies", type=int, default=0, help="the first n of the 8 bodies (the smoke test)")
    ap.add_argument("--out-dir", help="the cells' folder (default runs/P28)")
    ap.add_argument("--p", type=float, help=f"the share of eligible decisions caught (default {P_COIN})")
    ap.add_argument("--max", type=int, help="most decisions a worker catches (the smoke test)")
    ap.add_argument("--deadline", type=float, help="epoch seconds: no new body starts after it")
    ap.add_argument("--check", action="store_true", help="the pipeline check")
    ap.add_argument("--read", action="store_true")
    a = ap.parse_args(argv)
    if a.run:
        run(a)
    if a.check:
        sys.exit(check(a))
    if a.read:
        d = ROOT / a.out_dir if a.out_dir else P28
        emit(read(d), d / "result.txt")


if __name__ == "__main__":
    main()

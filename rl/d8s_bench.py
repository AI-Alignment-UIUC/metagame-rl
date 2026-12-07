"""Plan row D8s (research 12:44 CT 12-06, A246's RESEARCH CALL; the auditor's two changes carried in): does the mirror's Energy price keep falling with
skill? D8r's bench (Haymaker mirror at +4 against its own list, rule any, deal seeds 9401 and 9402, W-s2's stage-2 checkpoint on both seats,
untimed) with the search one step deeper: H1 is D8r's S (one-turn search, leaf 'minus', maxSteps 40; its cells are runs/D8r/full/S, reused), H2 is
the same search at horizon 2 with maxSteps 150 (rl/d8p_bench.py's run; with 'minus' the leaf falls on the searcher's own next decision). H2 plays
deals 0-8 (stage 1, arm H2a) and 9-17 (stage 2, arm H2b) of each field slot. No existing file changes: the deal offset is a `range` patched into
energy_bench, the logging worker is env/tools/d8s_worker.js (over d8r_worker.js).

  .venv/Scripts/python -m rl.d8s_bench --pilot 20 --workers 2                   timing pilot: H2 on the first N games of seed 1's +4 cell
  .venv/Scripts/python -m rl.d8s_bench --stage 1 --workers W [--h2h-deals 400] [--deadline-min 30]
  .venv/Scripts/python -m rl.d8s_bench --stage 2 --workers W [--deadline-min 30]
  .venv/Scripts/python -m rl.d8s_bench --h2h N --workers W                      H2 against H1, level-0 mirror, deal seed 9801
  .venv/Scripts/python -m rl.d8s_bench --read [--root runs/D8s]                 runs/D8s/result.txt
"""
import argparse
import json
import math
import os
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

from rl import d8r_bench as d8r
from rl.d8r_bench import CKPT, ENDS, SIX, REDEALS, SEEDS, ROOT, BAND, mse, valid, rows, cell_file, cell_done, pause, h2h_stats
from rl.outcome_head import emit

D8S = ROOT / "runs/D8s"
WORKER = "env/tools/d8s_worker.js"
H2H_SEED, H2H_CHUNK = 9801, 100
HALF = 9                                     # deals 0-8 are stage 1, 9-17 stage 2
SENT = 1000                                  # --deals 1000 + hi with an offset lo: energy_bench plays range(lo, hi) (see cell)
H2 = {"horizon": 2, "maxSteps": 150}         # H1's are D8r's: horizon 1, maxSteps 40
LEAF_STATES = 200                            # the auditor's change 1: root decisions whose two leaves are logged


def cell(arm: str, s: int, lo: int, hi: int, workers: int, root: Path, limit: int = 0) -> None:
    """One cell in this process. Arm H2a/H2b: H2's search; H1rep: D8r's S cell settings. Deals lo..hi-1 of every field slot (energy_bench plays
    deals 0..n-1 only, so a lo above 0 patches its `range`); limit > 0 keeps the first `limit` field slots (the timing pilot, a few games)."""
    import rl.energy_bench as eb
    import rl.outcome_head as oh
    import rl.remote as remote
    from rl import d8o_bench, d8p_bench

    class RP(remote.RemotePool):
        def __init__(self, n, script=WORKER):
            super().__init__(n, script)
    remote.RemotePool = RP
    deals = hi
    if lo:
        import builtins
        deals = SENT + hi
        eb.range = lambda *a: builtins.range(lo, hi) if a == (deals,) else builtins.range(*a)
    if limit:
        class J:                                       # energy_bench's json, with the spec's list field cut to its first `limit` opponents
            def __getattr__(self, n):
                return getattr(json, n)

            @staticmethod
            def loads(x, *a, **k):
                r = json.loads(x, *a, **k)
                if isinstance(r, dict) and "bodies" in r:
                    for b in r["bodies"]:
                        b["fields"]["lists"] = b["fields"]["lists"][:limit]
                return r
        eb.json = J()
    out = root.relative_to(ROOT) / arm
    argv = ["--run", "--seed", str(s), "--bodies", "0", "--fields", "lists", "--levels=4", "--deals", str(deals), "--clock", "0",
            "--opponent", "self", "--pilot", CKPT, "--out-dir", str(out).replace("\\", "/"), "--out", f"s{s}-L4.json", "--workers", str(workers)]
    eb.FULL = {**eb.FULL, "dets": REDEALS}
    argv += [] if arm == "G" else ["--search", "full"]
    if arm == "G":                                     # not a row arm: greedy, to prove the deal offset against D8r's G cells
        eb.main(argv)
    elif arm == "H1rep":
        d8o_bench.run(argv)
    else:
        d8p_bench.run(argv + ["--horizon", "2", "--max-steps", "150"])


def stage(cells: list, workers: int, root: Path, deadline: float = 0, limit: int = 0) -> bool:
    """Each (arm, seed, lo, hi) not yet done as its own process, in order; stops at a cell boundary on GPU-PAUSE or the deadline. True if all done."""
    for arm, s, lo, hi in cells:
        if cell_done(root, arm, s, 4):
            continue
        if pause() or (deadline and time.time() > deadline):
            print("D8s: stopping at a cell boundary (GPU-PAUSE or the deadline)", flush=True)
            return False
        (root / arm).mkdir(parents=True, exist_ok=True)
        for f in (root / arm).glob(f"trace-s{s}-L4-*.jsonl"):       # a cell that died part way: its counts restart with it
            f.unlink()
        env = {**os.environ, "D8R_TRACE": str(root / arm / f"trace-s{s}-L4")}
        if arm == "H2a" and s == 1:                                  # the two leaves on the first searched root decisions (per worker process)
            (root / "leaves").mkdir(parents=True, exist_ok=True)
            for f in (root / "leaves").glob("leaf-*.jsonl"):
                f.unlink()
            env.update(D8S_LEAF=str(root / "leaves" / "leaf"), D8S_LEAF_N=str(-(-LEAF_STATES // workers)))
        t0 = time.time()
        subprocess.run([sys.executable, "-m", "rl.d8s_bench", "--cell", arm, str(s), str(lo), str(hi), str(workers), str(root), str(limit)],
                       cwd=ROOT, env=env, check=True)
        c = json.loads(cell_file(root, arm, s, 4).read_text(encoding="utf-8"))
        n, ss = len(c["results"]), c.get("search_stats", {})
        print(time.strftime("%Y-%m-%d %H:%M:%S ") + f"D8s cell {arm} seed {s} deals {lo}-{hi - 1}: {n} games in {time.time() - t0:.0f} s "
              f"({n / (time.time() - t0):.3f} games/s incl. start-up), {sum(x['error'] for x in c['results'])} errors", flush=True)
        print(f"  search lines {ss.get('lines', 0):.0f}, cut at maxSteps {ss.get('capped', 0):.0f}", flush=True)
    return True


def pilot(n: int, workers: int, root: Path) -> None:
    """H2's timing pilot: the first n games of seed 1's +4 cell (deal 0 of the first n field slots)."""
    t0 = time.time()
    stage([("H2a", 1, 0, 1)], workers, root, limit=n)
    wall = time.time() - t0
    c = json.loads(cell_file(root, "H2a", 1, 4).read_text(encoding="utf-8"))
    ss, g = c["search_stats"], len(c["results"])
    lines, cap = ss.get("lines", 0), ss.get("capped", 0)
    own, oth = ss.get("leafOwn", 0), ss.get("leafOther", 0)
    print(f"D8s pilot: H2, {g} games, {sum(x['error'] for x in c['results'])} errors, {workers} workers: {wall:.0f} s wall incl. start-up, cell {c['seconds']:.0f} s "
          f"({g / c['seconds']:.3f} games/s in the cell; {g / wall:.3f} incl. start-up) | search lines {lines:.0f}, capped {cap:.0f} ({cap / max(lines, 1):.4f}) | "
          f"leafOwn {own:.0f} of {own + oth:.0f} ({own / max(own + oth, 1):.3f})", flush=True)


def h2h(deals: int, workers: int, root: Path, deadline: float = 0) -> None:
    """H2 against H1 on the level-0 Haymaker mirror, untimed: deck 0 'H2' on slot 0, deck 1 'H1' on slot 1, the same weights, seats alternating
    with the deal; env/remote_worker.js merges judgeSearch.bySlot[slot] over the common settings, so a slot may carry its own horizon and
    maxSteps. Chunks of H2H_CHUNK deals, resumable by chunk (rl/d8r_bench.h2h's structure)."""
    from rl import limits
    from rl.energy_bench import FULL
    from rl.f0_common import bench_list
    from rl.gpu_matrix import canon_of, chain_of, history_of, load_policy, shards_for
    from rl.remote import RemotePool
    out = root / "h2h.json"
    root.mkdir(parents=True, exist_ok=True)
    cl = json.loads(out.read_text(encoding="utf-8")) if out.exists() else {"seed": H2H_SEED, "done": [], "results": []}
    L = bench_list()
    decks = [{"name": L["name"] + " (H2)", "cards": L["cards"]}, {"name": L["name"] + " (H1)", "cards": L["cards"]}]
    workers = limits.cap_workers(workers)
    limits.apply("cuda", workers)
    model, _ = load_policy(CKPT, "cuda")
    models = {0: model, 1: model}
    js = {**FULL, "leaf": "minus", "dets": REDEALS, "horizon": 1, "maxSteps": 40, "bySlot": {"0": dict(H2)}}
    rp = RemotePool(workers)
    rp.pace = 0.25
    try:
        for ci in range(-(-deals // H2H_CHUNK)):
            if ci in cl["done"]:
                continue
            if pause() or (deadline and time.time() > deadline):
                print("D8s h2h: stopping at a chunk boundary (GPU-PAUSE or the deadline)", flush=True)
                return
            t0 = time.time()
            ds = range(ci * H2H_CHUNK, min(deals, (ci + 1) * H2H_CHUNK))
            jobs = [{"i": 0, "j": 1, "iSeat": 1 + d % 2, "seed": H2H_SEED * 1000003 + d, "search": True} for d in ds]
            replies = []
            for shards in shards_for(jobs, workers, keyed=True):
                msgs = [{"cmd": "games", "encoding": "tokens", "decks": decks, "slots": [0, 1], "jobs": s, "greedy": True, "concurrency": 64,
                         "valueAtTurn": 0, "history": history_of(models), "chain": chain_of(models), "canon": canon_of(models), "roundTurns": 0,
                         "judgeSearch": {**js, "seed": (H2H_SEED * 7919 + ci) * 64 + w}} for w, s in enumerate(shards)]
                replies += rp.collect(msgs, models, "cuda")
            res = [{"seed": r["seed"], "iSeat": r["iSeat"], "winner": r["winner"], "ending": r.get("ending"), "error": bool(r.get("error"))}
                   for rep in replies for r in rep["results"]]
            cl["results"] += res
            cl["done"].append(ci)
            out.write_text(json.dumps(cl), encoding="utf-8")
            print(time.strftime("%Y-%m-%d %H:%M:%S ") + f"D8s h2h chunk {ci}: {len(res)} games, {sum(x['error'] for x in res)} errors, {time.time() - t0:.0f} s "
                  f"({len(res) / (time.time() - t0):.3f} games/s)", flush=True)
    finally:
        rp.close()


def repro_line(root: Path) -> tuple:
    """H1 reproduction, statistical (#1704: a searched game is not replayable, its worker's search stream is shared with the worker's other games, so the
    row's exact-match rule cannot hold; default sent to the auditor 13:19 CT 12-06): H1 re-run on deals 0-3 of every field slot, both seeds, paired by
    deal with runs/D8r/full/S; a fault when the mean score difference is not within 2 SE of 0. Returns (line, fault)."""
    new, old = rows(root, "H1rep", 4), rows(d8r.D8R / "full", "S", 4)
    if not new:
        return "H1 reproduction: not run", False
    ks = [k for k, x in new.items() if k in old and valid(x) and valid(old[k])]
    d = np.array([new[k]["s"] - old[k]["s"] for k in ks], float)
    m, se = mse(d)
    exact = sum(all(old[k].get(q) == new[k].get(q) for q in ("s", "ending", "t", "st")) for k in ks)
    fault = not (abs(m) <= 2 * se)
    return (f"H1 reproduction (statistical, #1704): re-run minus D8r's S, paired by deal, {m:+.4f} (SE {se:.4f}; {len(ks)} deals): "
            f"{'FAULT, not within 2 SE of 0: stop and report' if fault else 'reproduced (within 2 SE of 0)'}; at 184 games it catches only gross drift, greedy G's exact replay is the real pipeline check | beside: same score {int((d == 0).sum())} of {len(ks)}, "
            f"exact games {exact} (not expected: searched games are not replayable)"), fault


def g_replay_line(root: Path) -> tuple:
    """The real pipeline check (the auditor on #1704): greedy G on deals 0-1 of every slot of seed 1 replays D8r's G games exactly (greedy games are
    deterministic: 207 of 207 on deals 9-17 at the build). A fault when any game differs. Returns (line, fault)."""
    new, old = rows(root, "G", 4), rows(d8r.D8R / "full", "G", 4)
    if not new:
        return "G exact replay: not run", True
    ks = [k for k in new if k in old]
    exact = sum(all(old[k].get(q) == new[k].get(q) for q in ("s", "ending", "t", "st", "w")) for k in ks)
    fault = exact < len(ks) or not ks
    return (f"G exact replay (the pipeline check): {exact} of {len(ks)} games equal to runs/D8r/full/G (s, ending, t, st, w): "
            f"{'FAULT: stop and report' if fault else 'passed'}"), fault


def leaf_stats(root: Path):
    """The two leaves on the logged search lines of the first LEAF_STATES root decisions: (n lines, n states, h1, h2, share with d1 == 1) or None."""
    rs = []
    for f in sorted((root / "leaves").glob("leaf-*.jsonl")):
        rs += [(f.name, json.loads(x)) for x in f.read_text(encoding="utf-8").splitlines() if x]
    rs = [(f, r) for f, r in rs if r["dec"] < LEAF_STATES]
    if len(rs) < 2:
        return None
    h1, h2 = np.array([r["h1"] for _, r in rs]), np.array([r["h2"] for _, r in rs])
    keys = [(f, r["dec"]) for f, r in rs]
    return len(rs), len(set(keys)), h1, h2, float(np.mean([r["d1"] == 1 for _, r in rs])), keys


def read(root: Path = D8S) -> list:
    """The row's readout lines; the capped share first, then the arms, the pairing, the shares, the head to head, the bands."""
    L = [d8r.config_line().replace("D8r ", "D8s ", 1)]
    H = {a: rows(root, a, 4) for a in ("H2a", "H2b")}
    R2 = {**H["H2a"], **H["H2b"]}
    R1 = rows(d8r.D8R / "full", "S", 4)
    V2, V1 = {k: x for k, x in R2.items() if valid(x)}, {k: x for k, x in R1.items() if valid(x)}
    ss, secs = {}, 0.0
    for a in ("H2a", "H2b"):
        for s in SEEDS:
            f = cell_file(root, a, s, 4)
            if f.exists():
                c = json.loads(f.read_text(encoding="utf-8"))
                secs += c.get("seconds", 0)
                for q, v in (c.get("search_stats") or {}).items():
                    if isinstance(v, (int, float)) and not isinstance(v, bool):
                        ss[q] = ss.get(q, 0) + v
    lines, cap = ss.get("lines", 0), ss.get("capped", 0)
    fault = lines > 0 and cap > 0.01 * lines
    own, oth = ss.get("leafOwn", 0), ss.get("leafOther", 0)
    L.append(f"H2 lines cut at maxSteps 150: {cap:.0f} of {lines:.0f} ({cap / max(lines, 1):.4f}); line errors {ss.get('lineErrors', 0):.0f}"
             + (": FAULT (over 1%), reported before any read, bands not read" if fault else ": within the 1% limit"))
    L.append(f"D8s bench: Haymaker (V7's body 0) mirror at +4 against its own list, rule any, deal seeds 9401 and 9402, {CKPT} on both seats, untimed; M(0) = 0.5 by "
             f"construction; SE by deal; H1 = D8r's S cells (runs/D8r/full/S, one-turn, maxSteps 40, {REDEALS} re-deals), H2 = the same search at horizon 2 (maxSteps 150)")
    c = {}
    for arm, R, V in (("H1", R1, V1), ("H2", R2, V2)):
        if not R:
            L.append(f"{arm}: not run")
            continue
        sc = np.array([x["s"] - 0.5 for x in V.values()])
        c[arm] = mse(sc) + (len(sc),)
        split = "; ".join(f"{e} {np.mean([(x['s'] - 0.5) * (x['ending'] == e) for x in V.values()]):+.4f}" for e in ENDS)
        L.append(f"{arm}: {len(R)} games, {sum(x['error'] for x in R.values())} errors, {sum(x.get('w') == -1 for x in R.values())} cut at the step limit, "
                 f"{len(R) - len(V)} left out; c = M(+4) - M(0) {c[arm][0]:+.4f} (SE {c[arm][1]:.4f}; {c[arm][2]} deals) | S3 split of c by ending: {split}")
    dm = dse = float("nan")
    halves = {}
    if V2 and V1:
        both = sorted(set(V2) & set(V1))
        d = np.array([V2[k]["s"] - V1[k]["s"] for k in both])
        dm, dse = mse(d)
        h1on = mse(np.array([V1[k]["s"] - 0.5 for k in both]))
        L.append(f"c_H2 - c_H1 paired by deal, pooled: {dm:+.4f} (SE {dse:.4f}; {len(both)} deals) | H1's c on those deals {h1on[0]:+.4f} (SE {h1on[1]:.4f})")
        for name, sel in (("deals 0-8", lambda k: k[2] < HALF), ("deals 9-17", lambda k: k[2] >= HALF)):
            dd = np.array([V2[k]["s"] - V1[k]["s"] for k in both if sel(k)])
            halves[name] = mse(dd)
            L.append(f"  {name}: {halves[name][0]:+.4f} (SE {halves[name][1]:.4f}; {len(dd)} deals)" if len(dd) > 1 else f"  {name}: not run")
    sh = {"H2": {}, "H1": d8r.shares(d8r.D8R / "full", "S")}
    for a in ("H2a", "H2b"):
        for n, (x, y) in d8r.shares(root, a).items():
            t = sh["H2"].setdefault(n, [0, 0])
            t[0] += x
            t[1] += y
    for a in ("H2", "H1"):
        v = [sh[a][n][1] / sh[a][n][0] for n in SIX if n in sh[a] and sh[a][n][0]]
        L.append(f"{a} per-turn play shares, the base list's seat at +4 (turns that start with the card playable; played in the turn): " +
                 ("; ".join(f"{n} {sh[a][n][1] / sh[a][n][0]:.3f} of {sh[a][n][0]}" for n in SIX if n in sh[a] and sh[a][n][0]) or "none") +
                 (f" | median of the six {float(np.median(v)):.3f}" if len(v) == len(SIX) else ""))
    hh = h2h_stats(root)
    L.append(f"H2 against H1 head to head, level-0 Haymaker mirror, untimed, seats alternating with the deal, deal seed {H2H_SEED}: H2's share {hh[0]:.4f} "
             f"(SE by deal {hh[1]:.4f}; {hh[2]} games scored, {hh[3]} cut, {hh[4]} errors)" if hh else "H2 against H1 head to head: not played")
    gline, gfault = g_replay_line(root)
    L.append(gline)
    rline, rfault = repro_line(root)
    L.append(rline)
    g = len(R2)
    L.append(f"H2 cost: {secs / max(g, 1):.1f} s wall a game over {g} games ({g / max(secs, 1e-9):.3f} games/s in the cells; search worker-seconds "
             f"{ss.get('seconds', 0) / max(g, 1):.0f} a game); capped lines {cap:.0f} of {lines:.0f}; leaf on the searcher's own decision {own:.0f} of {own + oth:.0f} "
             f"({own / max(own + oth, 1):.3f})")
    lf = leaf_stats(root)
    mad = float("nan")
    if lf:
        n, ns, a1, a2, sh1, keys = lf
        mad_all = float(np.mean(np.abs(a2 - a1)))
        dd = a2 - a1                                  # within a decision a common offset cancels: the residual after each state's mean difference
        st_mean = {}
        for k, x in zip(keys, dd):
            st_mean.setdefault(k, []).append(x)
        st_mean = {k: float(np.mean(v)) for k, v in st_mean.items()}
        mad = float(np.mean(np.abs(dd - np.array([st_mean[k] for k in keys]))))   # the rule reads this (default sent to the auditor, #1704)
        cor = float(np.corrcoef(a1, a2)[0, 1]) if a1.std() > 0 and a2.std() > 0 else float("nan")
        L.append(f"the two leaves on the same {ns} searched root states ({n} lines; {sh1:.3f} of H1 leaves at the first decision after the turn changed): H2's leaf (the "
                 f"searcher's own value at its next decision) mean {a2.mean():+.4f} sd {a2.std(ddof=1):.4f} | H1's leaf (minus the opponent's value at the end of the "
                 f"searcher's turn) mean {a1.mean():+.4f} sd {a1.std(ddof=1):.4f} | mean absolute difference {mad_all:.4f} (mean offset H2 - H1 {float(dd.mean()):+.4f}), within a state (each state's mean difference removed; the rule reads this) {mad:.4f} | correlation {cor:+.4f}")
    else:
        L.append("the two leaves on the same 200 states: not logged")
    # the bands, as the row words them
    miss = not (hh and "H2" in c and "H1" in c and lf and len(halves) == 2 and all(len(v) == 3 and not math.isnan(v[0]) for v in halves.values()))
    if fault:
        L.append("D8s band: not read, over 1% of H2 lines cut at maxSteps 150 (fault)")
    elif gfault:
        L.append("D8s band: not read, greedy G's exact replay failed or is missing (a pipeline fault: stop and report)")
    elif rfault:
        L.append("D8s band: not read, the H1 reproduction faulted (stop and report)")
    elif miss or any(math.isnan(x) for x in (hh[1], dse, c["H2"][1])):
        L.append("D8s band: not read (the head to head, an arm, both halves or the leaves missing)")
    else:
        strong = hh[0] - 2 * hh[1] >= BAND
        info = (f"H2 head to head {hh[0]:.4f} (lower 2 SE bound {hh[0] - 2 * hh[1]:.4f}, needs {BAND}) | c_H2 {c['H2'][0]:+.4f} (2 SE {2 * c['H2'][1]:.4f}), "
                f"c_H1 {c['H1'][0]:+.4f}, c_H2 - c_H1 {dm:+.4f} (2 SE {2 * dse:.4f}), halves " + " and ".join(f"{v[0]:+.4f}" for v in halves.values()))
        falling = dm + 2 * dse < 0 and all(v[0] < 0 for v in halves.values())
        floor = c["H2"][0] - 2 * c["H2"][1] > 0 and not (dm + 2 * dse < 0)
        if not strong:
            L.append(f"D8s band: void (depth adds no strength here), no claim | {info}")
        elif falling:
            tag = ("R-keeps-falling reads 'depth or leaf', not depth: the two leaves differ within a state by more than the c difference "
                   f"(within-state mean absolute difference {mad:.4f} over |c_H2 - c_H1| {abs(dm):.4f})" if mad > abs(dm) else
                   "R-keeps-falling: the price keeps falling with skill")
            L.append(f"D8s band: {tag} | {info}")
        elif floor:
            L.append(f"D8s band: R-floor: the price stops falling at one-turn strength; D8r2 (the value-free leaf) gates any A2 report | {info}")
        else:
            ext = " | both halves negative: one extension of 828 fresh deals (seeds 9403, 9404) in both arms, banded on the pooled 1,656" if all(v[0] < 0 for v in halves.values()) else ""
            L.append(f"D8s band: between, no claim{ext} | {info}")
    return L


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--pilot", type=int, metavar="N", help="timing pilot: H2 on the first N games of seed 1's +4 cell, into runs/D8s/pilot")
    ap.add_argument("--stage", type=int, choices=(1, 2))
    ap.add_argument("--h2h", type=int, metavar="N", help="H2 against H1 head to head, N games")
    ap.add_argument("--read", action="store_true")
    ap.add_argument("--cell", nargs=7, metavar=("ARM", "SEED", "LO", "HI", "WORKERS", "ROOT", "LIMIT"), help="internal: one cell in this process")
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--h2h-deals", type=int, default=400, help="stage 1's head to head games (0: none)")
    ap.add_argument("--repro-workers", type=int, default=0, help="workers of stage 1's H1 re-run (default: --workers; D8r's cell used 6)")
    ap.add_argument("--deadline-min", type=float, default=0)
    ap.add_argument("--root", default="runs/D8s")
    a = ap.parse_args(argv)
    root = ROOT / a.root
    if a.cell:
        cell(a.cell[0], int(a.cell[1]), int(a.cell[2]), int(a.cell[3]), int(a.cell[4]), Path(a.cell[5]), int(a.cell[6]))
        return
    dl = time.time() + 60 * a.deadline_min if a.deadline_min else 0
    if a.pilot:
        pilot(a.pilot, a.workers, ROOT / (a.root if a.root != "runs/D8s" else "runs/D8s/pilot"))
    elif a.stage == 1:
        stage([("H2a", s, 0, HALF) for s in SEEDS], a.workers, root, dl)
        stage([("G", 1, 0, 2)], a.workers, root, dl)                                          # 46 greedy games, the exact replay (the pipeline check)
        stage([("H1rep", s, 0, 4) for s in SEEDS], a.repro_workers or a.workers, root, dl)     # 184 games, the statistical reproduction (#1704)
        if a.h2h_deals:
            h2h(a.h2h_deals, a.workers, root, dl)
        emit(read(root), root / "result.txt")
    elif a.stage == 2:
        stage([("H2b", s, HALF, 18) for s in SEEDS], a.workers, root, dl)
        emit(read(root), root / "result.txt")
    elif a.h2h:
        h2h(a.h2h, a.workers, root, dl)
    elif a.read:
        emit(read(root), root / "result.txt")
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()

"""Plan row D8r (research 08:45 CT 12-06, A245's RESEARCH CALL; the auditor's two changes carried in): is Haymaker's Energy price on the mirror the
game or the remaining skill gap? F1's mirror E_self bench (Haymaker, V7's body 0, against its own copies: rl/energy_bench.py --opponent self, rule
"any", deal seeds 9401 and 9402, 414 deals a seed, untimed, the spec's payoff, M(0) = 0.5 by construction), W-s2 at its stage-2 checkpoint on both
seats, in two arms on the same deals and variant draws: G (greedy) and S (P27's one-turn search at every main-phase decision: every legal move a
candidate (k 64 of the encoder's 128), REDEALS = 2 CRN re-deals, greedy to the end of the turn, the leaf 'minus' read from the side to move, no head).
S is rl/d8o_bench.py's run (energy_bench's searched judge with the leaf 'minus' and the head's wrap off); the re-deals are set here, on energy_bench.FULL
before it runs ("dets": 2; energy_bench's own is 4). No existing file changes: the per-turn Trainer counter of check 5 for searched games comes from
env/tools/d8r_worker.js (log-only hooks, then env/remote_worker.js unchanged).

  .venv/Scripts/python -m rl.d8r_bench --smoke --workers 2        a few deals at each cell, into runs/D8r/smoke (the timing pilot)
  .venv/Scripts/python -m rl.d8r_bench --stage1 --workers W [--deals 18] [--h2h-deals 400] [--deadline-min 30]
  .venv/Scripts/python -m rl.d8r_bench --stage2 --workers W [--deals 18]     levels -4 and +8 (seed 1), only if stage 1 reads
  .venv/Scripts/python -m rl.d8r_bench --read [--root runs/D8r]               runs/D8r/result.txt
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

from rl.outcome_head import emit

ROOT = Path(__file__).resolve().parent.parent
D8R = ROOT / "runs/D8r"
CKPT = "runs/F1w/W-s2/model_st2.pt"
WORKER = "env/tools/d8r_worker.js"
REDEALS = 2                                  # the row's 2 CRN selection re-deals (energy_bench.FULL has 4)
SEEDS = (1, 2)                               # energy_bench's deal-seed indexes -> 9401, 9402
ENDS = ("prizes", "no-pokemon", "deck-out")  # f0_eself's endings
SIX = ("Bill", "Professor Oak", "Computer Search", "PlusPower", "Gust of Wind", "Scoop Up")
REPRO = (0.1099, 0.0165)                     # W-s2's stage-2 pooled M(+4) - M(0) and its SE (runs/F1w/W-s2/st2/result.txt)
H2H_SEED, H2H_CHUNK = 9801, 100              # the head to head's own deal seed (apart from V7's 9401/9402 and F0's 9601)
BAND = 0.55


def pause() -> bool:
    return (ROOT / "runs" / "GPU-PAUSE").exists()


def cell_file(root: Path, arm: str, s: int, k: int) -> Path:
    return root / arm / f"s{s}-L{k}.json"


def cell_done(root: Path, arm: str, s: int, k: int) -> bool:
    f = cell_file(root, arm, s, k)
    return f.exists() and 0 in json.loads(f.read_text(encoding="utf-8")).get("done", [])


def cell(arm: str, s: int, k: int, deals: int, workers: int, root: Path) -> None:
    """One cell in this process (run through a subprocess by stage()): energy_bench's mirror run of body 0 at level k on seed s, arm G plain or
    arm S through d8o_bench.run (leaf 'minus', no head) with REDEALS re-deals; the workers are d8r_worker.js (the per-turn counter)."""
    import rl.energy_bench as eb
    import rl.remote as remote
    from rl import d8o_bench

    class RP(remote.RemotePool):
        def __init__(self, n, script=WORKER):
            super().__init__(n, script)
    remote.RemotePool = RP                    # energy_bench.run imports RemotePool at call time
    out = root.relative_to(ROOT) / arm
    argv = ["--run", "--seed", str(s), "--bodies", "0", "--fields", "lists", f"--levels={k}", "--deals", str(deals), "--clock", "0",
            "--opponent", "self", "--pilot", CKPT, "--out-dir", str(out).replace("\\", "/"), "--out", f"s{s}-L{k}.json", "--workers", str(workers)]
    if arm == "S":
        eb.FULL = {**eb.FULL, "dets": REDEALS}
        d8o_bench.run(argv + ["--search", "full"])
    else:
        eb.main(argv)


def stage(cells: list, deals: int, workers: int, root: Path, deadline: float = 0) -> bool:
    """Each (arm, seed, level) not yet done as its own process, in order; stops at a cell boundary on GPU-PAUSE or the deadline. True if all done."""
    for arm, s, k in cells:
        if cell_done(root, arm, s, k):
            continue
        if pause() or (deadline and time.time() > deadline):
            print("D8r: stopping at a cell boundary (GPU-PAUSE or the deadline)", flush=True)
            return False
        (root / arm).mkdir(parents=True, exist_ok=True)
        for f in (root / arm).glob(f"trace-s{s}-L{k}-*.jsonl"):     # a cell that died part way: its counts restart with it
            f.unlink()
        t0 = time.time()
        env = {**os.environ, "D8R_TRACE": str(root / arm / f"trace-s{s}-L{k}")}
        subprocess.run([sys.executable, "-m", "rl.d8r_bench", "--cell", arm, str(s), str(k), str(deals), str(workers), str(root)], cwd=ROOT, env=env, check=True)
        c = json.loads(cell_file(root, arm, s, k).read_text(encoding="utf-8"))
        n = len(c["results"])
        print(time.strftime("%Y-%m-%d %H:%M:%S ") + f"D8r cell {arm} seed {s} level {k:+d}: {n} games in {time.time() - t0:.0f} s ({n / (time.time() - t0):.3f} games/s incl. start-up)", flush=True)
    return True


def h2h(deals: int, workers: int, root: Path, deadline: float = 0) -> None:
    """S against G on the level-0 Haymaker mirror, untimed: deck 0 'S' on slot 0 (full search), deck 1 'G' on slot 1 (d8o_bench's one-candidate
    search, k 1: its top move, so greedy), the same weights, seats alternating with the deal; chunks of H2H_CHUNK deals, resumable by chunk."""
    from rl import limits
    from rl.energy_bench import FULL
    from rl.f0_common import bench_list
    from rl.gpu_matrix import canon_of, chain_of, history_of, load_policy, shards_for
    from rl.remote import RemotePool
    out = root / "h2h.json"
    cl = json.loads(out.read_text(encoding="utf-8")) if out.exists() else {"seed": H2H_SEED, "done": [], "results": []}
    L = bench_list()
    decks = [{"name": L["name"] + " (S)", "cards": L["cards"]}, {"name": L["name"] + " (G)", "cards": L["cards"]}]
    workers = limits.cap_workers(workers)
    limits.apply("cuda", workers)
    model, _ = load_policy(CKPT, "cuda")
    models = {0: model, 1: model}
    js = {**FULL, "leaf": "minus", "dets": REDEALS, "bySlot": {"1": {"k": 1, "dets": 1}}}
    rp = RemotePool(workers)
    rp.pace = 0.25
    try:
        for ci in range(-(-deals // H2H_CHUNK)):
            if ci in cl["done"]:
                continue
            if pause() or (deadline and time.time() > deadline):
                print("D8r h2h: stopping at a chunk boundary (GPU-PAUSE or the deadline)", flush=True)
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
            print(time.strftime("%Y-%m-%d %H:%M:%S ") + f"D8r h2h chunk {ci}: {len(res)} games, {sum(x['error'] for x in res)} errors, {time.time() - t0:.0f} s "
                  f"({len(res) / (time.time() - t0):.3f} games/s)", flush=True)
    finally:
        rp.close()


def mse(v: np.ndarray) -> tuple:
    return (float(v.mean()), float(v.std(ddof=1) / math.sqrt(len(v)))) if len(v) > 1 else (float("nan"), float("nan"))


def rows(root: Path, arm: str, k: int) -> dict:
    """{(seed idx, opponent slot, deal): row} of an arm's level-k cells, with errors kept."""
    out = {}
    for s in SEEDS:
        f = cell_file(root, arm, s, k)
        if f.exists():
            for x in json.loads(f.read_text(encoding="utf-8"))["results"]:
                out[(s, x["o"], x["d"])] = x
    return out


def valid(x: dict) -> bool:
    """A scored game: no error, not cut at the step limit, ending known (f0_eself.deals' rule)."""
    return not x["error"] and x.get("w") != -1 and x.get("ending") in ENDS


def shares(root: Path, arm: str) -> dict:
    """{card base name: [turns it was playable at the turn's first main-phase decision, turns played]} of the base list's seat, level +4 games."""
    tot = {}
    for f in sorted((root / arm).glob("trace-s*-L4-*.jsonl")):
        for line in f.read_text(encoding="utf-8").splitlines():
            for n, (x, y) in json.loads(line)["turns"].items():
                t = tot.setdefault(n, [0, 0])
                t[0] += x
                t[1] += y
    return tot


def h2h_stats(root: Path) -> tuple:
    """(S's share, SE by deal, games scored, cut, errors) from h2h.json: win 1, draw 0.5, loss 0 for S (the iSeat seat)."""
    f = root / "h2h.json"
    if not f.exists():
        return None
    R = json.loads(f.read_text(encoding="utf-8"))["results"]
    ok = [r for r in R if not r["error"] and r["winner"] != -1]
    v = np.array([1.0 if r["winner"] == r["iSeat"] else 0.0 if r["winner"] in (1, 2) else 0.5 for r in ok])
    m, se = mse(v)
    return m, se, len(ok), sum(r["winner"] == -1 for r in R), sum(r["error"] for r in R)


def config_line() -> str:
    """The first line (the auditor's change 1): the game W-s2's value was trained in, its lineage, and the leaf's side."""
    w = json.loads((ROOT / "runs/F1w/W-s2/config.json").read_text(encoding="utf-8"))
    u = json.loads((ROOT / "runs/P21/U1/config.json").read_text(encoding="utf-8"))
    start = (ROOT / "runs/F1w/W-s2/launch.log").read_text(encoding="utf-8").splitlines()[0]
    offset = any(c["round_turns"] != 0 or c["deckout_win"] != 1.0 for c in (w, u))
    return (f"D8r game and leaf: W-s2's value was trained in the spec's untimed game (config round_turns {w['round_turns']}, deck-out payoff "
            f"{w['deckout_win']} for a deck-out win, zero-sum); lineage: its launch.log says '{start}'; U1 (runs/P21/U1) config round_turns {u['round_turns']}, "
            f"deckout_win {u['deckout_win']}, init_from {u['init_from']}; the bench games run untimed (roundTurns 0) with the worker's default deck-out win 1; "
            f"the leaf is 'minus' with no outcome head (env/agents.js 481: l.score = own ? value : -value, the value being the model's for the side to move "
            f"at the line's end), so no round-rule offset enters: {'a round-rule offset is in the lineage, arm S VOID' if offset else 'none found, arm S stands'}; "
            f"S: k 64 (encoder max 128), {REDEALS} CRN re-deals, maxSteps 40, the search's second leaf 'seat' off")


def read(root: Path = D8R, stage2: bool = True) -> list:
    L = [config_line()]
    G, S = rows(root, "G", 4), rows(root, "S", 4)
    VG = {k: x for k, x in G.items() if valid(x)}
    VS = {k: x for k, x in S.items() if valid(x)}
    L.append(f"D8r bench: Haymaker (V7's body 0) mirror at +4 against its own list, rule any, deal seeds 9401 and 9402, {CKPT} on both seats, untimed; "
             f"M(0) = 0.5 by construction; SE by deal; both arms on the same deals and variant draws")
    c = {}
    for arm, R, V in (("G", G, VG), ("S", S, VS)):
        if not R:
            L.append(f"{arm}: not run")
            continue
        sc = np.array([x["s"] - 0.5 for x in V.values()])
        c[arm] = mse(sc) + (len(sc),)
        ss = {}
        for s in SEEDS:
            f = cell_file(root, arm, s, 4)
            if f.exists():
                for q, v in (json.loads(f.read_text(encoding="utf-8")).get("search_stats") or {}).items():
                    if isinstance(v, (int, float)) and not isinstance(v, bool):
                        ss[q] = ss.get(q, 0) + v
        split = "; ".join(f"{e} {np.mean([(x['s'] - 0.5) * (x['ending'] == e) for x in V.values()]):+.4f}" for e in ENDS) if V else "none"
        L.append(f"{arm}: {len(R)} games, {sum(x['error'] for x in R.values())} errors, {sum(x.get('w') == -1 for x in R.values())} cut at the step limit, "
                 f"{len(R) - len(V)} left out; c = M(+4) - M(0) {c[arm][0]:+.4f} (SE {c[arm][1]:.4f}; {c[arm][2]} deals) | S3 split of c by ending: {split}"
                 + (f" | search lines {ss.get('lines', 0):.0f}, line errors {ss.get('lineErrors', 0):.0f}, cut at maxSteps {ss.get('capped', 0):.0f}" if arm == "S" else ""))
    both = sorted(set(VG) & set(VS))
    d = np.array([VS[k]["s"] - VG[k]["s"] for k in both])
    dm, dse = mse(d)
    if "S" in c and "G" in c:
        L.append(f"c_S - c_G paired by deal: {dm:+.4f} (SE {dse:.4f}; {len(both)} deals)")
    fault = False
    if "G" in c:
        z = (c["G"][0] - REPRO[0]) / math.hypot(c["G"][1], REPRO[1])
        fault = abs(z) > 2
        L.append(f"reproduction check: G's c {c['G'][0]:+.4f} (SE {c['G'][1]:.4f}) against W-s2's stage-2 value on file {REPRO[0]:+.4f} (SE {REPRO[1]:.4f}): "
                 f"difference {c['G'][0] - REPRO[0]:+.4f} = {z:+.2f} SE of the difference: {'PIPELINE FAULT (off by more than 2 SE; stop and report)' if fault else 'reproduced'}")
    sh = {a: shares(root, a) for a in ("G", "S")}
    med = {}
    for a in ("G", "S"):
        v = [sh[a][n][1] / sh[a][n][0] for n in SIX if n in sh[a] and sh[a][n][0]]
        med[a] = float(np.median(v)) if len(v) == len(SIX) else float("nan")
        L.append(f"{a} per-turn play shares, the base list's seat at +4 (turns that start with the card playable; played in the turn): " +
                 ("; ".join(f"{n} {sh[a][n][1] / sh[a][n][0]:.3f} of {sh[a][n][0]}" for n in SIX if n in sh[a] and sh[a][n][0]) or "none") + f" | median of the six {med[a]:.3f}")
    hh = h2h_stats(root)
    if hh:
        L.append(f"S against G head to head, level-0 Haymaker mirror, untimed, seats swapped by deal, deal seed {H2H_SEED}: S's share {hh[0]:.4f} (SE by deal {hh[1]:.4f}; "
                 f"{hh[2]} games scored, {hh[3]} cut, {hh[4]} errors)")
    else:
        L.append("S against G head to head: not played")
    # the bands, as the row words them
    if not (hh and "S" in c and "G" in c) or any(math.isnan(x) for x in (hh[1], dse, c["S"][1], med["S"], med["G"])):
        L.append("D8r band: not read (an arm, the head to head or the shares missing, or too few deals)")
    elif fault:
        L.append("D8r band: not read, the reproduction check failed (pipeline fault)")
    else:
        strong = hh[0] - 2 * hh[1] >= BAND and med["S"] >= 2 * med["G"]
        info = (f"S head to head {hh[0]:.4f} (lower 2 SE bound {hh[0] - 2 * hh[1]:.4f}, needs {BAND}), six-card median S {med['S']:.3f} against G {med['G']:.3f} (needs twice G's)")
        if not strong:
            L.append(f"D8r band: void (no stronger player here), no claim on A2 | {info}")
        else:
            skill = dm + 2 * dse < 0 and c["S"][0] <= c["G"][0] / 2
            spec = c["S"][0] - 2 * c["S"][1] > 0 and not (dm + 2 * dse < 0)
            tag = ("R-skill (F3's side): stronger Trainer play cuts the copy's edge, so the price tracks skill" if skill else
                   "R-spec (A2 gains): the Energy-heavier copy still wins under the stronger player; reads 'the game or W-s2's value's Energy preference', so row D8r2 "
                   "(leaf replaced by greedy play-outs, +4 only) is written and read before A2 goes to Evan as a finding" if spec else "between, no claim")
            L.append(f"D8r band: {tag} | c_S {c['S'][0]:+.4f} (2 SE {2 * c['S'][1]:.4f}), c_G {c['G'][0]:+.4f}, c_S - c_G {dm:+.4f} (2 SE {2 * dse:.4f}) | {info}")
    if stage2:
        from rl.energy_bench import vertex_on
        LV = (-4, 0, 4, 8)
        for a, R4 in (("G", VG), ("S", VS)):
            m = {0: 0.5, 4: float(np.mean([x["s"] for x in R4.values()])) if R4 else float("nan")}
            for k in (-4, 8):
                r = [x["s"] for x in rows(root, a, k).values() if valid(x)]
                m[k] = float(np.mean(r)) if r else float("nan")
            if any(math.isnan(m[k]) for k in LV):
                L.append(f"stage 2 beside, {a}: not run")
                continue
            e, edge = vertex_on(LV, m)
            L.append(f"stage 2 beside, {a}: mean score by level " + ", ".join(f"{k:+d} {m[k]:.4f}" for k in LV) + f" (-4 and +8 on seed 1's 414 deals, +4 on both seeds) | fitted E {e:+.2f}"
                     f"{' (at the grid edge)' if edge else ''} (the vertex is beside, not the band, #1616)")
    return L


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage1", action="store_true")
    ap.add_argument("--stage2", action="store_true")
    ap.add_argument("--smoke", action="store_true")
    ap.add_argument("--read", action="store_true")
    ap.add_argument("--cell", nargs=6, metavar=("ARM", "SEED", "LEVEL", "DEALS", "WORKERS", "ROOT"), help="internal: one cell in this process")
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--deals", type=int, default=18, help="deals per field slot of 23 (18 = V7's 414 a seed)")
    ap.add_argument("--h2h-deals", type=int, default=400)
    ap.add_argument("--deadline-min", type=float, default=0, help="stop at the next cell boundary after this many minutes")
    ap.add_argument("--root", default="runs/D8r")
    a = ap.parse_args(argv)
    root = ROOT / a.root
    if a.cell:
        cell(a.cell[0], int(a.cell[1]), int(a.cell[2]), int(a.cell[3]), int(a.cell[4]), Path(a.cell[5]))
        return
    dl = time.time() + 60 * a.deadline_min if a.deadline_min else 0
    if a.smoke:
        root = D8R / "smoke"
        done = stage([("G", 1, 4), ("S", 1, 4)], 1, a.workers, root)
        h2h(6, a.workers, root)
        emit(read(root, stage2=False), root / "result.txt")
    elif a.stage1:
        root.mkdir(parents=True, exist_ok=True)
        # G first (cheap), then S, so a cut by the deadline leaves the readout's arms whole by seed; the head to head last
        stage([("G", s, 4) for s in SEEDS] + [("S", s, 4) for s in SEEDS], a.deals, a.workers, root, dl)
        h2h(a.h2h_deals, a.workers, root, dl)
        emit(read(root, stage2=False), root / "result.txt")
    elif a.stage2:
        r = read(root, stage2=False)
        if any("PIPELINE FAULT" in x or "band: void" in x or "band: not read" in x for x in r):
            sys.exit("D8r stage 2 holds: stage 1's conditions for a read are not met (see runs/D8r/result.txt)")
        stage([(arm, 1, k) for k in (-4, 8) for arm in ("G", "S")], a.deals, a.workers, root, dl)
        emit(read(root), root / "result.txt")
    elif a.read:
        emit(read(root), root / "result.txt")
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()

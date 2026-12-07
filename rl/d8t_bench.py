"""Plan row D8t (research 16:44 CT 12-06, A247's RESEARCH CALL; approved with two changes, A247 note 16:45): does play noise on both seats price the
mirror's Energy? W-s2 on both seats at +4 against its own list on D8r's bench, played greedy (G), sampled at temperature 1 (T1) or with epsilon 0.1
uniform over the legal moves (E); evaluation only, no training.

  .venv/Scripts/python -m rl.d8t_bench --cells [--workers W] [--deadline-min 30]   G, then T1 and E, both seeds (828 deals an arm)
  .venv/Scripts/python -m rl.d8t_bench --h2h N [--workers W] [--deadline-min 30]   T1 and E each against G, level-0 mirror, N games each
  .venv/Scripts/python -m rl.d8t_bench --read                                       runs/D8t/result.txt

How the noise is served (no shared file changes): the noisy games run with "greedy": false, so rl/remote.py samples each move from the softmax of
what the slot's model returns (remote.py 208-212). T1's model is W-s2 as is; E's returns rl.f2_train.mixture's log((1 - eps) pi + eps / L) over the
legal moves (F2's served exploration, its B2 check passed); in the head to head the greedy seat's model returns its logits x 10^6, so sampling from it
is its argmax up to exact ties. Deviation from the row's "draws seeded per deal": rl/remote.py samples from its process's torch stream, with no
per-game generator, so T1 and E share G's deals and variant draws but not their noise draws (pairing by deal still pairs the deals).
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
import torch

from rl import d8r_bench as d8r
from rl.d8r_bench import CKPT, ENDS, H2H_CHUNK, H2H_SEED, ROOT, SEEDS, cell_done, cell_file, h2h_stats, mse, rows, valid
from rl.outcome_head import emit

D8T = ROOT / "runs/D8t"
EPS = 0.1
NOISY = ("T1", "E")
SKILL = "D8r's skill step: S against G 0.8625 head to head, c_S - c_G -0.0628 (SE 0.0226; runs/D8r/full/result.txt)"


class _Wrap(torch.nn.Module):
    """A served model that passes every attribute through to W-s2 (rl/remote.py reads chain, memory and cfg) and changes only its logits."""
    def __init__(self, base):
        super().__init__()
        self.base = base

    def __getattr__(self, n):
        try:
            return super().__getattr__(n)
        except AttributeError:
            return getattr(self.base, n)


class Eps(_Wrap):
    def forward(self, *xs, **kw):
        from rl.f2_train import mixture
        logits, value = self.base(*xs, **kw)
        return mixture(logits, xs[6], EPS)[1], value          # xs[6] is n_cand (rl/remote.py TOKEN_INPUTS)


class Sharp(_Wrap):
    def forward(self, *xs, **kw):
        logits, value = self.base(*xs, **kw)
        return logits.float() * 1e6, value                    # sampled, this is the argmax up to exact ties


def pool(by_slot: dict):
    """rl.remote.RemotePool on D8r's worker (the per-turn counter) that, when by_slot names an arm per model slot, sends the games sampled
    ("greedy": false) and serves each slot's model through its arm's wrapper; an empty by_slot leaves the games greedy (G)."""
    import rl.remote as remote
    base = remote.RemotePool

    class RP(base):
        def __init__(self, n, script=d8r.WORKER):
            super().__init__(n, script)

        def collect(self, msgs, models, device):
            if by_slot:
                for m in msgs:
                    m["greedy"] = False
                models = {k: (Eps(v) if by_slot.get(k) == "E" else Sharp(v) if by_slot.get(k) == "G" else v) for k, v in models.items()}
            return super().collect(msgs, models, device)
    return RP


def cell(arm: str, s: int, deals: int, workers: int, root: Path) -> None:
    """One cell in this process (run by stage() as a subprocess): energy_bench's mirror run of body 0 at +4 on seed s, both seats W-s2 (slot 0)."""
    import rl.energy_bench as eb
    import rl.remote as remote
    remote.RemotePool = pool({} if arm == "G" else {0: arm})
    out = root.relative_to(ROOT) / arm
    eb.main(["--run", "--seed", str(s), "--bodies", "0", "--fields", "lists", "--levels=4", "--deals", str(deals), "--clock", "0", "--opponent", "self",
             "--pilot", CKPT, "--out-dir", str(out).replace("\\", "/"), "--out", f"s{s}-L4.json", "--workers", str(workers)])


def stage(cells: list, deals: int, workers: int, root: Path, deadline: float = 0) -> bool:
    for arm, s in cells:
        if cell_done(root, arm, s, 4):
            continue
        if d8r.pause() or (deadline and time.time() > deadline):
            print("D8t: stopping at a cell boundary (GPU-PAUSE or the deadline)", flush=True)
            return False
        (root / arm).mkdir(parents=True, exist_ok=True)
        for f in (root / arm).glob(f"trace-s{s}-L4-*.jsonl"):
            f.unlink()
        t0 = time.time()
        env = {**os.environ, "D8R_TRACE": str(root / arm / f"trace-s{s}-L4")}
        subprocess.run([sys.executable, "-m", "rl.d8t_bench", "--cell", arm, str(s), str(deals), str(workers), str(root)], cwd=ROOT, env=env, check=True)
        n = len(json.loads(cell_file(root, arm, s, 4).read_text(encoding="utf-8"))["results"])
        print(time.strftime("%Y-%m-%d %H:%M:%S ") + f"D8t cell {arm} seed {s}: {n} games in {time.time() - t0:.0f} s", flush=True)
    return True


def h2h(arm: str, deals: int, workers: int, root: Path, deadline: float = 0) -> None:
    """arm (T1 or E) against G on the level-0 Haymaker mirror, untimed: deck 0 the noisy arm on slot 0, deck 1 G on slot 1, the same weights, seats
    alternating with the deal (D8r's seed and chunks), into <root>/h2h-<arm>/h2h.json (rl.d8r_bench.h2h_stats reads it)."""
    from rl import limits
    from rl.f0_common import bench_list
    from rl.gpu_matrix import canon_of, chain_of, history_of, load_policy, shards_for
    out = root / f"h2h-{arm}" / "h2h.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    cl = json.loads(out.read_text(encoding="utf-8")) if out.exists() else {"seed": H2H_SEED, "done": [], "results": []}
    L = bench_list()
    decks = [{"name": L["name"] + f" ({arm})", "cards": L["cards"]}, {"name": L["name"] + " (G)", "cards": L["cards"]}]
    workers = limits.cap_workers(workers)
    limits.apply("cuda", workers)
    model, _ = load_policy(CKPT, "cuda")
    models = {0: model, 1: model}
    rp = pool({0: arm, 1: "G"})(workers)
    rp.pace = 0.25
    try:
        for ci in range(-(-deals // H2H_CHUNK)):
            if ci in cl["done"]:
                continue
            if d8r.pause() or (deadline and time.time() > deadline):
                print(f"D8t h2h {arm}: stopping at a chunk boundary (GPU-PAUSE or the deadline)", flush=True)
                return
            t0 = time.time()
            ds = range(ci * H2H_CHUNK, min(deals, (ci + 1) * H2H_CHUNK))
            jobs = [{"i": 0, "j": 1, "iSeat": 1 + d % 2, "seed": H2H_SEED * 1000003 + d} for d in ds]
            replies = []
            for shards in shards_for(jobs, workers, keyed=True):
                msgs = [{"cmd": "games", "encoding": "tokens", "decks": decks, "slots": [0, 1], "jobs": sh, "greedy": True, "concurrency": 64,
                         "valueAtTurn": 0, "history": history_of(models), "chain": chain_of(models), "canon": canon_of(models), "roundTurns": 0}
                        for sh in shards]
                replies += rp.collect(msgs, models, "cuda")
            res = [{"seed": r["seed"], "iSeat": r["iSeat"], "winner": r["winner"], "ending": r.get("ending"), "error": bool(r.get("error"))}
                   for rep in replies for r in rep["results"]]
            cl["results"] += res
            cl["done"].append(ci)
            out.write_text(json.dumps(cl), encoding="utf-8")
            print(time.strftime("%Y-%m-%d %H:%M:%S ") + f"D8t h2h {arm} chunk {ci}: {len(res)} games, {sum(x['error'] for x in res)} errors, "
                  f"{time.time() - t0:.0f} s", flush=True)
    finally:
        rp.close()


def read(root: Path = D8T) -> list:
    L = [f"D8t bench: Haymaker (V7's body 0) mirror at +4 against its own list, rule any, deal seeds 9401 and 9402, {CKPT} on both seats, untimed; "
         f"M(0) = 0.5 by construction; SE by deal; G greedy, T1 sampled at temperature 1, E epsilon {EPS} uniform over the legal moves (sampled from "
         f"(1 - eps) pi + eps / L); noise draws from the server's torch stream, not seeded per deal (a deviation from the row, stated before the run)"]
    R = {a: rows(root, a, 4) for a in ("G",) + NOISY}
    V = {a: {k: x for k, x in R[a].items() if valid(x)} for a in R}
    old = rows(d8r.D8R / "full", "G", 4)
    ks = [k for k in R["G"] if k in old]
    exact = sum(all(old[k].get(q) == R["G"][k].get(q) for q in ("s", "ending", "t", "st", "w")) for k in ks)
    gfault = not ks or exact < len(ks)
    L.append(f"G exact match against runs/D8r/full/G (s, ending, t, st, w): {exact} of {len(ks)}: {'FAULT: stop and report' if gfault else 'passed'}")
    fault = gfault
    c = {}
    for a in ("G",) + NOISY:
        if not R[a]:
            L.append(f"{a}: not run")
            continue
        n, err, cut = len(R[a]), sum(x["error"] for x in R[a].values()), sum(x.get("w") == -1 for x in R[a].values())
        bad = err > 0.02 * n or cut > 0.01 * n
        fault = fault or bad
        sc = np.array([x["s"] - 0.5 for x in V[a].values()])
        c[a] = mse(sc) + (len(sc),)
        split = "; ".join(f"{e} {np.mean([(x['s'] - 0.5) * (x['ending'] == e) for x in V[a].values()]):+.4f}" for e in ENDS)
        tl = np.mean([x["t"] for x in V[a].values() if x.get("t") is not None])
        L.append(f"{a}: {n} games, {err} errors, {cut} cut at the step limit{' (over the stop rule: fault)' if bad else ''}; c = M(+4) - M(0) "
                 f"{c[a][0]:+.4f} (SE {c[a][1]:.4f}; {c[a][2]} deals) | S3 split of c by ending: {split} | mean game length {tl:.1f} turns")
    diff = {}
    for a in NOISY:
        if a in c and "G" in c:
            both = sorted(set(V[a]) & set(V["G"]))
            d = np.array([V[a][k]["s"] - V["G"][k]["s"] for k in both])
            hv = {h: mse(np.array([V[a][k]["s"] - V["G"][k]["s"] for k in both if lo <= k[2] <= hi])) for h, (lo, hi) in (("0-8", (0, 8)), ("9-17", (9, 17)))}
            diff[a] = mse(d) + (len(d), hv)
            L.append(f"c_{a} - c_G paired by deal: {diff[a][0]:+.4f} (SE {diff[a][1]:.4f}; {len(d)} deals) | deals 0-8 {hv['0-8'][0]:+.4f} (SE {hv['0-8'][1]:.4f}), "
                     f"deals 9-17 {hv['9-17'][0]:+.4f} (SE {hv['9-17'][1]:.4f})")
    for a in NOISY:
        hh = h2h_stats(root / f"h2h-{a}")
        L.append(f"{a} against G head to head, level-0 Haymaker mirror, untimed, seats alternating with the deal, deal seed {H2H_SEED}: {a}'s share "
                 f"{hh[0]:.4f} (SE by deal {hh[1]:.4f}; {hh[2]} games scored, {hh[3]} cut, {hh[4]} errors)" if hh else f"{a} against G head to head: not played")
    L.append("beside (the auditor's change 2): " + SKILL)
    if fault:
        L.append("D8t band: not read (G's exact match failed or missing, or errors or cuts over the stop rule)")
    elif len(diff) < 2 or any(math.isnan(v[0]) for a in NOISY for v in diff[a][3].values()):
        L.append("D8t band: not read (an arm or a half of the deals missing)")
    else:
        up = all(diff[a][0] - 2 * diff[a][1] > 0 and all(v[0] > 0 for v in diff[a][3].values()) for a in NOISY)
        flat = all(abs(diff[a][0]) <= 2 * diff[a][1] for a in NOISY)
        down = all(diff[a][0] + 2 * diff[a][1] < 0 and all(v[0] < 0 for v in diff[a][3].values()) for a in NOISY)
        info = " | ".join(f"c_{a} - c_G {diff[a][0]:+.4f} (2 SE {2 * diff[a][1]:.4f}), halves {diff[a][3]['0-8'][0]:+.4f} and {diff[a][3]['9-17'][0]:+.4f}" for a in NOISY)
        tag = ("R-noise-prices: noisier play raises the copy's edge" if up else "R-noise-lowers: noisier play lowers the copy's edge" if down else
               "R-noise-flat: play noise does not price Energy" if flat else "between, no claim")
        L.append(f"D8t band: {tag} | {info}")
    return L


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--cells", action="store_true")
    ap.add_argument("--h2h", type=int, metavar="N")
    ap.add_argument("--read", action="store_true")
    ap.add_argument("--cell", nargs=5, metavar=("ARM", "SEED", "DEALS", "WORKERS", "ROOT"), help="internal: one cell in this process")
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--deals", type=int, default=18)
    ap.add_argument("--deadline-min", type=float, default=0)
    ap.add_argument("--root", default="runs/D8t")
    a = ap.parse_args(argv)
    root = ROOT / a.root
    if a.cell:
        cell(a.cell[0], int(a.cell[1]), int(a.cell[2]), int(a.cell[3]), Path(a.cell[4]))
        return
    dl = time.time() + 60 * a.deadline_min if a.deadline_min else 0
    if a.cells:
        root.mkdir(parents=True, exist_ok=True)
        stage([("G", s) for s in SEEDS] + [(arm, s) for arm in NOISY for s in SEEDS], a.deals, a.workers, root, dl)
        emit(read(root), root / "result.txt")
    elif a.h2h:
        for arm in NOISY:
            h2h(arm, a.h2h, a.workers, root, dl)
        emit(read(root), root / "result.txt")
    elif a.read:
        emit(read(root), root / "result.txt")
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()

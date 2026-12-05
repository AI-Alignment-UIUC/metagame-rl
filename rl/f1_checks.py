"""Plan rows F1 and F2 (design §F.3): F0's checks on one training checkpoint, into the stage's own folder, with F0's own code and readers.

Checks 1, 2, 4 and 5 every stage, 3 and 6 every second stage (the row). The checkpoint is registered under its name in the pilot tables the F0 modules
read (rl/f0_common.py's for rl/f0_bench.py, rl/p23_bench.py's for rl/p33_bench.py and rl/m0_bench.py), so no module changes; check 1 runs
rl/energy_bench.py's mirror form on the checkpoint's path. Check 5's endings come from the training log (the stage's iterations) and, every second
stage, the per-turn shares from check 3's games.

  .venv/Scripts/python -m rl.f1_checks --ckpt runs/F1/P-s2/model_st1.pt --name P-s2-st1 --out runs/F1/P-s2/st1 --log runs/F1/P-s2/log.jsonl \
      --iters 0-17 [--with-36] [--workers W]
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

from rl.outcome_head import emit

ROOT = Path(__file__).resolve().parent.parent
PY = sys.executable


def check1(ckpt: str, out: Path, workers: int) -> list:
    """E_self on the mirror (seeds 1 and 2, V7's 414 deals a level), read by rl/f0_eself.py's functions."""
    import numpy as np
    from rl import f0_eself
    for s in (1, 2):
        subprocess.run([PY, "-m", "rl.energy_bench", "--run", "--seed", str(s), "--bodies", "0", "--fields", "lists", "--levels=-4,-2,0,2,4,6,8",
                        "--deals", "18", "--clock", "0", "--opponent", "self", "--pilot", ckpt, "--out-dir", str((out / "eself").relative_to(ROOT)),
                        "--workers", str(workers)], cwd=ROOT, check=True)
    sets, cut = {}, 0
    for s in (1, 2):
        sets[f"s{s}"], c = f0_eself.deals(json.loads((out / "eself" / f"s{s}.json").read_text(encoding="utf-8"))["results"])
        cut += c
    sets["pooled"] = np.concatenate([sets["s1"], sets["s2"]])
    return [f"E_self: deals with a cut game, left out: {cut}"] + f0_eself.lines("E_self", sets)


def check24(name: str, out: Path, a) -> None:
    """The ablation (check 2) and the scripted opponents (check 4), 1,000 mirror deals each, with rl/f0_bench.py's cells."""
    from rl import f0_bench
    f0_bench.OUT = out / "play"
    for cond in ("mask", "pilot-tbot", "pilot-simple"):
        f0_bench.run_cell(cond, name, 1000, a)


def check36(name: str, out: Path, a) -> None:
    """A and A' (check 3, rl/p33_bench.py on the mirror, F0's coins) and P27's search with M0's contrasts (check 6, rl/m0_bench.py)."""
    from rl import m0_bench, p33_bench
    base = dict(seed=1, workers=a.workers, device="cuda", limit_bodies=0, deadline=None, bench="mirror", chunk=125, max=None, q_pick=None)
    for mode, p in (("A", 0.011), ("A2", 0.019)):
        p33_bench.run(SimpleNamespace(**base, mode=mode, pilot=name, p_pri=p, p_other=p, out_dir=str((out / "forced").relative_to(ROOT))))
    m0_bench.run(SimpleNamespace(**base, pilot=name, p=0.0065, batch=8, all_trainers=True, out_dir=str((out / "search").relative_to(ROOT))))


def endings(log: Path, iters: str) -> str:
    """Check 5: the training games' endings over the stage's iterations, from the run's log.jsonl (keys as the trainer writes them)."""
    lo, hi = (int(x) for x in iters.split("-"))
    tot = {}
    for line in log.read_text(encoding="utf-8").splitlines():
        r = json.loads(line)
        if lo <= r.get("iteration", -1) <= hi:
            for k, v in (r.get("endings") or {}).items():
                tot[k] = tot.get(k, 0) + v
            if r.get("cut"):
                tot["cut"] = tot.get("cut", 0) + r["cut"]
    n = sum(tot.values())
    return (f"check 5, training games' endings, iterations {iters}: " + ", ".join(f"{k} {v / n:.3f}" for k, v in sorted(tot.items())) + f" ({n} games)"
            if n else f"check 5, training games' endings, iterations {iters}: not in the log")


def gate(run: Path, k: int, per: int) -> str:
    """F1's stop rule before stage k + 1: 'continue', or 'stop: <why>'. Health over stage k's iterations (game errors over 2%, cuts over 1%, entropy
    under 0.1, a non-finite loss); the stall (deck-out over half the training games in stages k - 1 and k while the Prize share falls); no progress
    (the ablation win share of 4 straight stages within 2 SE of stage 2's, from the stages whose checks are on file)."""
    import math
    from rl import f0_bench
    rows = [json.loads(x) for x in (run / "log.jsonl").read_text(encoding="utf-8").splitlines()]
    def stage(j):
        return [r for r in rows if (j - 1) * per <= r.get("iteration", -1) < j * per]
    st = stage(k)
    g = sum(r.get("games", 0) for r in st) or 1
    if sum(r.get("errors", 0) for r in st) > 0.02 * g or sum(r.get("cut", 0) for r in st) > 0.01 * g:
        return "stop: game errors over 2% or cuts over 1% in stage %d" % k
    if any(r.get("entropy", 1) < 0.1 or not all(math.isfinite(r.get(x, 0) or 0) for x in ("pi_loss", "v_loss")) for r in st):
        return "stop: entropy under 0.1 or a non-finite loss in stage %d" % k
    def share(j, e):
        rr = stage(j)
        n = sum(sum((r.get("endings") or {}).values()) for r in rr)
        return sum((r.get("endings") or {}).get(e, 0) for r in rr) / n if n else float("nan")
    if k >= 2 and share(k, "deck-out") > 0.5 and share(k - 1, "deck-out") > 0.5 and share(k, "prizes") < share(k - 1, "prizes"):
        return "stop: the stall (deck-out over half for 2 stages while the Prize share falls)"
    abl = {}
    for j in range(2, k + 1):
        f = run / f"st{j}" / "play" / f"mask-{run.name}-st{j}-n1000.json"
        if f.exists():
            c = json.loads(f.read_text(encoding="utf-8"))
            if len(c["rows"]) >= c["n"]:
                t = f0_bench.tally(c)
                abl[j] = (t["share"], (t["ci"][1] - t["ci"][0]) / 3.92)
    if 2 in abl and all(j in abl for j in range(k - 3, k + 1)) and k - 3 > 2:
        if all(abs(abl[j][0] - abl[2][0]) <= 2 * math.hypot(abl[j][1], abl[2][1]) for j in range(k - 3, k + 1)):
            return "stop: no progress (the ablation win share within noise of stage 2's for 4 stages)"
    return "continue"


def main(argv=None) -> None:
    """Run the stage's checks and write <out>/result.txt (or, with --gate, print the stop rule's verdict)."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--gate", nargs=3, metavar=("RUN", "STAGE", "PER"), help="print the stop rule's verdict before the next stage")
    ap.add_argument("--ckpt")
    ap.add_argument("--name")
    ap.add_argument("--out")
    ap.add_argument("--log")
    ap.add_argument("--iters")
    ap.add_argument("--with-36", action="store_true", help="also checks 3 and 6 (every second stage)")
    ap.add_argument("--workers", type=int, default=1)
    a = ap.parse_args(argv)
    if a.gate:
        print(gate(ROOT / a.gate[0], int(a.gate[1]), int(a.gate[2])))
        return
    a.device = "cuda"
    from rl import f0_common, p23_bench
    from rl.f0_read import pilot_lines
    f0_common.PILOTS[a.name] = a.ckpt
    p23_bench.PILOTS[a.name] = a.ckpt
    out = ROOT / a.out
    out.mkdir(parents=True, exist_ok=True)
    L = [f"F1 stage checks: {a.name} ({a.ckpt}), Haymaker mirror, untimed, the spec's payoff; checks 1, 2, 4, 5" + (", 3, 6" if a.with_36 else "")]
    L += check1(a.ckpt, out, a.workers)
    check24(a.name, out, a)
    if a.with_36:
        check36(a.name, out, a)
    lines, tests = pilot_lines(a.name, out / "play", out / "forced", out / "search")
    L += lines + [endings(ROOT / a.log, a.iters)]
    L.append("F1 stage tests (F0's four, absolute; F1's relative bar is U1's F0 values): "
             + "; ".join(f"{k}: {'pass' if v[0] else 'fail'} {v[1]}" for k, v in tests.items()))
    emit(L, out / "result.txt")


if __name__ == "__main__":
    main()

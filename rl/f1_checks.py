"""Plan rows F1 and F2 (design §F.3): F0's checks on one training checkpoint, into the stage's own folder, with F0's own code and readers.
Design §F.10's three corrections (approved, A242 22:10 CT 12-05): E_self on -4 ... +16, A' at 3x F0's coin read on the turn-ending stratum,
and test (iv) on SimpleBot (T-bot beside). U1's reference on the same checks: runs/F1/U1ref.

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
import random
import sys
import time
from pathlib import Path
from types import SimpleNamespace

from rl.outcome_head import emit

ROOT = Path(__file__).resolve().parent.parent
PY = sys.executable


LV = (-4, -2, 0, 2, 4, 6, 8, 10, 12, 14, 16)   # design §F.10 (3), A242 22:10: F0's -4 ... +8 grid censored every pilot at +8; Haymaker has 43 non-Energy cards
TURN_ENDING = ("attack", "pass")                 # design §F.10 (2): A''s forced moves that end the turn, so the Trainer is really held that turn


def check1(ckpt: str, out: Path, workers: int) -> list:
    """E_self on the mirror (seeds 1 and 2, V7's 414 deals a level) on the -4 ... +16 grid, read by rl/f0_eself.py's functions with its grid set to LV."""
    import numpy as np
    from rl import f0_eself
    f0_eself.LV, f0_eself.PLAYED = LV, tuple(k for k in LV if k)   # its functions read the grid at call time; F0's own reads are unchanged
    for s in (1, 2):
        subprocess.run([PY, "-m", "rl.energy_bench", "--run", "--seed", str(s), "--bodies", "0", "--fields", "lists", "--levels=" + ",".join(map(str, LV)),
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
    for mode, p in (("A", 0.011), ("A2", 0.057)):    # A' at 3x F0's coin (design §F.10 (2): about 650-840 units, SE about 0.007, estimate)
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


def f10_tests(name: str, out: Path, tests: dict) -> list:
    """Design §F.10's corrections to F0's tests (approved, A242 22:10): (iv) reads SimpleBot, not T-bot (T-bot decks itself out and every pilot
    beats it); (ii) reads A' on the turn-ending stratum (the forced move attacks or passes), below 0 by 2 SE, with the all-units D below 0 in sign
    too. Rewrites those two entries of `tests` in place and returns the stratum's line."""
    import numpy as np
    from rl import f0_bench, p33_bench
    tests.pop("iv against T-bot >= 0.55 by 2 SE", None)
    f = out / "play" / f"pilot-simple-{name}-n1000.json"
    if f.exists():
        c = json.loads(f.read_text(encoding="utf-8"))
        if len(c["rows"]) >= c["n"]:
            t = f0_bench.tally(c)
            tests["iv against SimpleBot >= 0.55 by 2 SE"] = (t["ci"][0] >= 0.55, f"{t['share']:.4f} ({t['ci'][0]:.4f} to {t['ci'][1]:.4f})")
    f = out / "forced" / f"{name}-A2-s1.json"
    if not f.exists():
        return [f"{name} Aprime turn-ending: not on file"]
    c = json.loads(f.read_text(encoding="utf-8"))
    te = dict(c, rows=[dict(r, branches=[r["branches"][0]] + [b for b in r["branches"][1:] if b["key"].split("|")[0] in TURN_ENDING]) for r in c["rows"]])
    U, A = p33_bench.units(te), p33_bench.units(c)
    if not U or not A:
        return [f"{name} Aprime turn-ending: no units"]
    m, se = p33_bench.mean_se(*(np.array([u[k] for u in U], float) for k in ("D", "game")))
    ma, sea = p33_bench.mean_se(*(np.array([u[k] for u in A], float) for k in ("D", "game")))
    tests.pop("ii A' below 0 by 2 SE", None)
    tests["ii A' turn-ending below 0 by 2 SE, all units below 0"] = (m < -2 * se and ma < 0, f"{m:+.4f} (SE {se:.4f}); all units {ma:+.4f} (SE {sea:.4f})")
    return [f"{name} Aprime turn-ending (the forced move attacks or passes; design §F.10): {len(U)} of {len(A)} units, mean D {m:+.4f} (SE {se:.4f}) "
            f"| all units {ma:+.4f} (SE {sea:.4f})"]


def health(run: Path, k: int, per: int, start: int = 0) -> str:
    """The health rules alone (F3's gate, and the first rules of F1's): 'continue', or 'stop: <why>' over stage k's iterations (start + (k - 1) * per
    up to start + k * per): game errors over 2%, cuts over 1%, entropy under 0.1, a non-finite loss."""
    import math
    rows = [json.loads(x) for x in (run / "log.jsonl").read_text(encoding="utf-8").splitlines()]
    st = [r for r in rows if start + (k - 1) * per <= r.get("iteration", -1) < start + k * per]   # start: a warm start's first iteration (F1w, F3)
    g = sum(r.get("games", 0) for r in st) or 1
    if sum(r.get("errors", 0) for r in st) > 0.02 * g or sum(r.get("cut", 0) for r in st) > 0.01 * g:
        return "stop: game errors over 2% or cuts over 1% in stage %d" % k
    if any(r.get("entropy", 1) < 0.1 or not all(math.isfinite(r.get(x, 0) or 0) for x in ("pi_loss", "v_loss")) for r in st):
        return "stop: entropy under 0.1 or a non-finite loss in stage %d" % k
    return "continue"


def gate(run: Path, k: int, per: int, start: int = 0) -> str:
    """F1's stop rule before stage k + 1: 'continue', or 'stop: <why>'. Health over stage k's iterations (health()); the stall (deck-out over half
    the training games in stages k - 1 and k while the Prize share falls); no progress (the ablation win share of 4 straight stages within 2 SE of
    stage 2's, from the stages whose checks are on file)."""
    import math
    from rl import f0_bench
    h = health(run, k, per, start)
    if h != "continue":
        return h
    rows = [json.loads(x) for x in (run / "log.jsonl").read_text(encoding="utf-8").splitlines()]
    def stage(j):
        return [r for r in rows if start + (j - 1) * per <= r.get("iteration", -1) < start + j * per]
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


def ram_free_gb() -> float:
    """Free physical memory in GB (Windows; notes/scripts/loop.py's reader); a large number where it cannot be read."""
    import ctypes

    class M(ctypes.Structure):
        _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong)] +                    [(n, ctypes.c_ulonglong) for n in ("total", "avail", "tpf", "apf", "tv", "av", "aev")]
    try:
        m = M()
        m.dwLength = ctypes.sizeof(m)
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
        return m.avail / 2 ** 30
    except Exception:
        return 1e9


def gpu_wait(limit: float = 0.55, need: int = 3, poll: int = 60, ram: float = 8.0) -> None:
    """Hold a check's GPU work until at most one training holds the GPU: memory under `limit` of the card for `need` polls in a row
    (the auditor, 12:43 CT 12-06: two trainings plus stage checks took the GPU over 80%; charter 5.10). F2 and F3 trainings each hold
    about 35% of the card, so two read about 78% and one about 45%."""
    ok, said = 0, False
    while ok < need:
        try:
            used, total = map(float, subprocess.run(["nvidia-smi", "--query-gpu=memory.used,memory.total", "--format=csv,noheader,nounits"],
                                                    capture_output=True, text=True).stdout.strip().splitlines()[0].split(","))
        except Exception:
            return                                       # no reading: run as before
        ok = ok + 1 if used / total < limit and ram_free_gb() >= ram else 0
        if ok == need:                                   # a random pause and a last look, so checks released together start one by one
            time.sleep(random.uniform(0, 180))           # (six F3 stage checks wait at once; eight at once took free RAM to 2.2 GB, #1688)
            ok = need if ram_free_gb() >= ram else 0
        if ok < need:
            if not said:
                print(f"f1_checks: holding for the GPU ({used / total:.0%} in use; starts under {limit:.0%} for {need} minutes with {ram:.0f} GB "
                      f"RAM free, now {ram_free_gb():.1f})", flush=True)
                said = True
            time.sleep(poll)


def main(argv=None) -> None:
    """Run the stage's checks and write <out>/result.txt (or, with --gate, print the stop rule's verdict)."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--gate", nargs="+", metavar="RUN STAGE PER [START]", help="print the stop rule's verdict before the next stage")
    ap.add_argument("--health", nargs="+", metavar="RUN STAGE PER [START]", help="print only the health rules' verdict (F3's gate)")
    ap.add_argument("--ckpt")
    ap.add_argument("--name")
    ap.add_argument("--out")
    ap.add_argument("--log")
    ap.add_argument("--iters")
    ap.add_argument("--with-36", action="store_true", help="also checks 3 and 6 (every second stage)")
    ap.add_argument("--workers", type=int, default=1)
    a = ap.parse_args(argv)
    if a.health:
        print(health(ROOT / a.health[0], int(a.health[1]), int(a.health[2]), int(a.health[3]) if len(a.health) > 3 else 0))
        return
    if a.gate:
        print(gate(ROOT / a.gate[0], int(a.gate[1]), int(a.gate[2]), int(a.gate[3]) if len(a.gate) > 3 else 0))
        return
    a.device = "cuda"
    gpu_wait()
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
    L += lines + f10_tests(a.name, out, tests) + [endings(ROOT / a.log, a.iters)]
    L.append("F1 stage tests (F0's four with design §F.10's corrections, absolute; F1's relative bar is U1's values on these checks, runs/F1/U1ref): "
             + "; ".join(f"{k}: {'pass' if v[0] else 'fail'} {v[1]}" for k, v in tests.items()))
    emit(L, out / "result.txt")


if __name__ == "__main__":
    main()

"""P2-P5 arms (notes/plan-orthogonal.csv; log #1159): one 30-minute training stage from C49-sd, its 15-minute look and its readout.

  1. rl.train with C49-sd's recipe (runs/pilot/C49/chain-resume.sh's flags; shaping 0, as C49-sd had at 199) from --init
     (C49-sd it199 by default), --seed, plus the arm's flags after --, for 22 iterations (C49-sd's last ten took 78-97 s each,
     so about 30 min), snapshots at iterations 10 and 21. The stage is also stopped at 32 minutes of wall clock.
  2. The 15-minute look at model_it00010.pt: h2h against C49-sd on the 24 lists (rl.lab h2h, 276 pairs, fixed, round-turns
     20-45). A score under 0.45 writes the stop file (the plan's only kill).
  3. The readout of the last snapshot: C193's greedy cells with --pilot (the lists' +-4 T/E variants, deal seeds 1 and 2),
     M_minus and M_plus pooled as C193 (mean of the two seeds' M, SE hypot(se1, se2) / 2), and h2h against C49-sd.
  Writes runs/pilot/<name>/arm.json.
    .venv/Scripts/python notes/scripts/p_arm.py P5a-s48 --seed 48 [--init PATH] [-- extra rl.train flags]
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PY = str(ROOT / ".venv/Scripts/python.exe")
C49 = "runs/pilot/C49-sd/model_it00199.pt"
RECIPE = ["--matchups-file", "runs/pilot/C30/matchups.json", "--workers", "8", "--transitions", "4096", "--concurrency", "108",
          "--inference", "gpu", "--amp", "--micro-batch", "512", "--model", "tokens", "--d", "256", "--tok-layers", "4",
          "--heads", "8", "--deck-mode", "cross", "--lr", "2e-4", "--epochs", "2", "--ent", "0.01", "--lam", "0.95", "--gamma", "1",
          "--shaping", "0", "--deckout-win", "1", "--round-turns", "20-45", "--search-distill", "20", "--probe-p", "0.05",
          "--probe-k", "4", "--probe-dets", "4", "--distill-tau", "0.1", "--distill-clip", "1"]


def merged(recipe, extra):
    """The recipe with each flag the arm passes replaced by the arm's (C214: P2's search-target flags), so no flag is passed twice."""
    own = {x for x in extra if x.startswith("--")}
    out, i = [], 0
    while i < len(recipe):
        f = recipe[i]
        val = i + 1 < len(recipe) and not recipe[i + 1].startswith("--")
        if f not in own:
            out += recipe[i:i + 1 + val]
        i += 1 + val
    return out + extra


ITERS, LOOK, STAGE_MIN = int(os.environ.get("P_ARM_ITERS", 22)), int(os.environ.get("P_ARM_LOOK", 10)), 32   # env: the smoke only


def log(run, s):
    line = time.strftime("%Y-%m-%d %H:%M:%S ") + s
    print(line, flush=True)
    with open(run / "arm.log", "a", encoding="utf-8") as f:
        f.write(line + "\n")


def h2h(run, ck, tag):
    out = run / f"h2h_{tag}.json"
    if not out.exists():
        subprocess.run([PY, "-m", "rl.lab", "h2h", "--a", ck, "--b", C49, "--panel", "archived", "--seed", "0", "--cap", "276",
                        "--fixed", "--workers", "6", "--elo0", "-20", "--elo1", "20", "--round-turns", "20-45", "--out", str(out)],
                       cwd=ROOT, stdout=open(run / "h2h.log", "a"), stderr=subprocess.STDOUT)
    d = json.loads(out.read_text()) if out.exists() else {}
    return {k: d.get(k) for k in ("score", "elo", "elo_lo", "elo_hi", "games", "errors")}


def m_cells(run, ck, name):
    ev = run / "eval"
    ev.mkdir(exist_ok=True)
    for s in (1, 2):                                         # C193's variants, checked on load by c193_run.py
        src = ROOT / "runs/probe/C193-lists-swap-depth" / f"variants_s{s}.json"
        if not (ev / src.name).exists():
            shutil.copy(src, ev / src.name)
        if not (ev / f"cells_greedy-{name}_s{s}.json").exists():
            subprocess.run([PY, "notes/scripts/c193_run.py", "--out-dir", ev.relative_to(ROOT).as_posix(), "--stage", "cells",
                            "--seed", str(s), "--players", "greedy", "--games", "14", "--chunk", "6", "--pilot", ck, "--tag", name],
                           cwd=ROOT, env={**os.environ, "PYTHONPATH": "."}, stdout=open(run / "cells.log", "a"), stderr=subprocess.STDOUT)
    subprocess.run([PY, "notes/scripts/c193_run.py", "--out-dir", ev.relative_to(ROOT).as_posix(), "--read"], cwd=ROOT,
                   env={**os.environ, "PYTHONPATH": "."}, stdout=open(run / "cells.log", "a"), stderr=subprocess.STDOUT)
    r = json.loads((ev / "read.json").read_text())
    out = {}
    for dr in ("minus", "plus"):
        a, b = r.get(f"cells_greedy-{name}_s1_{dr}"), r.get(f"cells_greedy-{name}_s2_{dr}")
        if a and b:
            out[f"M_{dr}"] = round((a["M"] + b["M"]) / 2, 4)
            out[f"M_{dr}_se"] = round(((a["se_lists_fixed"] ** 2 + b["se_lists_fixed"] ** 2) ** 0.5) / 2, 4)
            out[f"M_{dr}_s1"], out[f"M_{dr}_s2"] = a["M"], b["M"]
    return out


def t64(run, ck, name):
    """P3's secondary readout, for every arm (P5 is its reference): one cell at deal seed 1 on a 64-turn clock (C113's
    real-STS stand-in); its end mix and M_minus."""
    ev, tag = run / "eval", f"{name}-T64"
    f = ev / f"cells_greedy-{tag}_s1.json"
    if not f.exists():
        subprocess.run([PY, "notes/scripts/c193_run.py", "--out-dir", ev.relative_to(ROOT).as_posix(), "--stage", "cells", "--seed", "1",
                        "--players", "greedy", "--games", "14", "--chunk", "6", "--pilot", ck, "--tag", tag, "--round-turns", "64"],
                       cwd=ROOT, env={**os.environ, "PYTHONPATH": "."}, stdout=open(run / "cells.log", "a"), stderr=subprocess.STDOUT)
    if not f.exists():
        return {"error": "T64 cell missing"}
    r = json.loads(f.read_text(encoding="utf-8"))["results"]
    ends = {}
    for x in r:
        ends[x.get("ending")] = ends.get(x.get("ending"), 0) + 1
    rd = json.loads((ev / "read.json").read_text()) if (ev / "read.json").exists() else {}
    return {"games": len(r), "end_share": {k: round(v / len(r), 4) for k, v in sorted(ends.items(), key=lambda kv: -kv[1])},
            "M_minus_T64_s1": (rd.get(f"cells_greedy-{tag}_s1_minus") or {}).get("M")}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("name")
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--init", default=C49)
    a, extra = ap.parse_known_args()
    extra = [x for x in extra if x != "--"]
    run = ROOT / "runs/pilot" / a.name
    run.mkdir(parents=True, exist_ok=True)
    stop = run / "STOP"
    cmd = [PY, "-m", "rl.train", "--run", run.relative_to(ROOT).as_posix(), "--init-from", a.init, "--iterations", str(ITERS),
           "--snapshot-every", str(LOOK + 1), "--seed", str(a.seed), "--stop-file", stop.relative_to(ROOT).as_posix(), *merged(RECIPE, extra)]
    log(run, f"{a.name} train start: {' '.join(cmd[2:])}")
    t0 = time.time()
    tr = subprocess.Popen(cmd, cwd=ROOT, env={**os.environ, "RL_GPU_SHARE": "0.3", "RL_CPU_THREADS": "6"},
                          stdout=open(run / "stdout.log", "a"), stderr=subprocess.STDOUT)
    look, res = run / f"model_it{LOOK:05d}.pt", {"name": a.name, "seed": a.seed, "init": a.init, "extra": extra}
    while tr.poll() is None:
        if "look15" not in res and look.exists():
            time.sleep(5)                                    # save_atomic has renamed it into place
            res["look15"] = h2h(run, look.relative_to(ROOT).as_posix(), f"it{LOOK}")
            log(run, f"15-min look (it {LOOK}, {(time.time() - t0) / 60:.1f} min): h2h vs C49-sd {res['look15']}")
            if (res["look15"].get("score") or 1) < 0.45:
                stop.write_text("p_arm: h2h < 0.45 at the 15-min look (the plan's kill)\n")
                res["killed"] = "h2h < 0.45 at the 15-min look"
        if time.time() - t0 > STAGE_MIN * 60 and not stop.exists():
            stop.write_text("p_arm: the 30-minute stage is over\n")
            log(run, "stage past 32 min: stop file written")
        time.sleep(20)
    res["train_exit"], res["train_min"] = tr.returncode, round((time.time() - t0) / 60, 1)
    snaps = sorted(run.glob("model_it*.pt"))
    log(run, f"train end exit {tr.returncode}, {res['train_min']} min; snapshots {[p.name for p in snaps]}")
    rows = [json.loads(l) for l in open(run / "log.jsonl", encoding="utf-8")] if (run / "log.jsonl").exists() else []
    res["iterations"] = len(rows)
    res["train_tail"] = [{k: r.get(k) for k in ("iteration", "entropy", "kl", "sd_agree", "games", "errors")} for r in rows[-3:]]
    if "killed" not in res and snaps:
        last = snaps[-1].relative_to(ROOT).as_posix()
        res["readout_of"] = last
        res["cells"] = m_cells(run, last, a.name)
        res["t64"] = t64(run, last, a.name)
        subprocess.run([PY, "notes/scripts/c193_run.py", "--out-dir", (run / "eval").relative_to(ROOT).as_posix(), "--read"], cwd=ROOT,
                       env={**os.environ, "PYTHONPATH": "."}, stdout=open(run / "cells.log", "a"), stderr=subprocess.STDOUT)
        res["t64"]["M_minus_T64_s1"] = (json.loads((run / "eval/read.json").read_text()).get(f"cells_greedy-{a.name}-T64_s1_minus") or {}).get("M")
        res["h2h_end"] = h2h(run, last, "end")
        log(run, f"readout {last}: {res['cells']}; h2h {res['h2h_end']}")
    (run / "arm.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    log(run, "arm done")


if __name__ == "__main__":
    main()

"""What 30 minutes buys (plan row V3): games/s and decisions/s of the baseline pilot under three players (greedy,
one-turn search over the policy's top 4, one-turn search over every legal move) at 4 and 14 workers, and where the time
goes: the inference server (GPU forward, its paced rest, packing and pipes), waiting on the Node workers (engine,
encoding, framing: split by a CPU profile of the workers), and PPO's update (two iterations of rl.train on the recipe).

Games are the pilot's own practice matchups (random decks, runs/baseline/C49-sd/practice-matchups.json), clock 20-45
as trained. A cell plays a small timed batch, then one batch sized to fill --budget seconds.

  .venv/Scripts/python -m rl.throughput --out runs/V3 --budget 120
  .venv/Scripts/python -m rl.throughput --out runs/V3 --read
"""
import argparse
import collections
import hashlib
import json
import os
import subprocess
import sys
import threading
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
BASE = "runs/baseline/C49-sd"
PLAYERS = {"greedy": None,
           "search-top4": {"k": 4, "dets": 4, "maxSteps": 40, "crn": True},
           "search-full": {"k": 64, "dets": 4, "maxSteps": 40, "crn": True}}     # k 64: every legal move is a candidate
CLOCK = [20, 45]


class Timers:
    """Wall time inside the inference server's parts, by wrapping them on one pool (rl/remote.py)."""

    def __init__(self, rp, remote):
        self.t = collections.Counter()
        self.rows = self.batches = 0
        self.remote, self.saved = remote, (remote.unpack_arrays, remote.pack_arrays)
        rp.q.get = self.wrap("wait", rp.q.get)                      # idle until a worker sends something
        remote.unpack_arrays = self.wrap("unpack", remote.unpack_arrays)
        remote.pack_arrays = self.wrap("pack", remote.pack_arrays)
        rp._send = self.wrap("send", rp._send)
        inner = self.wrap("serve_batches", rp._serve_batches)

        def counted(requests, models, device):
            self.rows += sum(h["n"] for _, h, _ in requests)
            self.batches += 1
            return inner(requests, models, device)
        rp._serve_batches = counted
        rp._serve = self.wrap("serve", rp._serve)

    def wrap(self, name, f):
        def g(*a, **k):
            t0 = time.perf_counter()
            try:
                return f(*a, **k)
            finally:
                self.t[name] += time.perf_counter() - t0
        return g

    def restore(self):
        self.remote.unpack_arrays, self.remote.pack_arrays = self.saved

    def snapshot(self):
        return dict(self.t), self.rows, self.batches

    @staticmethod
    def split(a, b, wall):
        """Between two snapshots: seconds by part. send inside a collect's command dispatch is not inference."""
        t = {k: b[0].get(k, 0) - a[0].get(k, 0) for k in set(a[0]) | set(b[0])}
        forward = t.get("serve_batches", 0) - t.get("pack", 0) - t.get("send", 0)
        out = {"gpu_forward_and_tensors": forward, "paced_rest": t.get("serve", 0) - t.get("serve_batches", 0),
               "python_pack_unpack_pipes": t.get("unpack", 0) + t.get("pack", 0) + t.get("send", 0),
               "waiting_on_workers": t.get("wait", 0)}
        out["other_python"] = wall - sum(out.values())
        return ({k: round(v, 2) for k, v in out.items()}, b[1] - a[1], b[2] - a[2])


class GpuWatch:
    def __init__(self, every=3.0):
        self.util, self.mem, self.on = [], [], True
        threading.Thread(target=self.loop, args=(every,), daemon=True).start()

    def loop(self, every):
        while self.on:
            try:
                o = subprocess.run(["nvidia-smi", "--query-gpu=utilization.gpu,memory.used", "--format=csv,noheader,nounits"],
                                   capture_output=True, text=True, timeout=10).stdout.split(",")
                self.util.append(int(o[0])); self.mem.append(int(o[1]) / 1024)
            except Exception:
                pass
            time.sleep(every)

    def read(self):
        u, m = self.util, self.mem
        self.util, self.mem = [], []
        return {"gpu_util_mean": round(float(np.mean(u)), 1) if u else None, "gpu_util_max": max(u, default=None),
                "gpu_mem_max_gb": round(max(m), 2) if m else None, "gpu_samples": len(u)}


def matchup_decks(n_pairs: int, seed: int):
    M = json.loads((ROOT / BASE / "practice-matchups.json").read_text(encoding="utf-8"))
    pick = np.random.default_rng(seed).choice(len(M), n_pairs, replace=False)
    decks = [d for i in pick for d in M[int(i)]]
    return decks, [(2 * k, 2 * k + 1) for k in range(n_pairs)]


def profile_summary(folder: Path) -> dict:
    """Self time of the workers' CPU profiles (node --cpu-prof), by source file; shares of all sampled time."""
    by = collections.Counter()
    for f in folder.glob("*.cpuprofile"):
        p = json.loads(f.read_text(encoding="utf-8"))
        name = {}
        for n in p["nodes"]:
            cf = n["callFrame"]
            url, fn = cf.get("url", ""), cf.get("functionName", "")
            if fn in ("(idle)", "(garbage collector)", "(program)"):
                name[n["id"]] = fn
            elif "ryuu-play" in url:
                name[n["id"]] = "engine (ryuu-play)"
            elif "/env/" in url.replace("\\", "/"):
                name[n["id"]] = "env/" + url.replace("\\", "/").split("/env/")[-1]
            elif url.startswith("node:") or not url:
                name[n["id"]] = "node internals"
            else:
                name[n["id"]] = "other js"
        for s, dt in zip(p["samples"], p["timeDeltas"]):
            by[name.get(s, "?")] += dt
    tot = sum(by.values()) or 1
    return {k: round(v / tot, 4) for k, v in by.most_common(14)}


def play_cells(a, out: Path, log) -> list:
    import torch                                        # noqa: F401
    from rl import limits, remote
    from rl.gpu_matrix import GpuMatrix, load_policy
    from rl.swap_bench import hold
    cells = []
    limits.apply("cuda", 14)
    model, _ = load_policy(f"{BASE}/model_it00199.pt", "cuda")
    watch = GpuWatch()
    plan = [(w, p, False) for w in a.workers for p in a.players] + [(4, p, True) for p in a.players if a.profile]
    for workers, player, prof in plan:
        hold(log)
        pdir = out / f"cpuprof-{player}"
        if prof:
            pdir.mkdir(parents=True, exist_ok=True)
            os.environ["NODE_OPTIONS"] = f"--cpu-prof --cpu-prof-dir={pdir.as_posix()}"
        rp = remote.RemotePool(workers)
        os.environ.pop("NODE_OPTIONS", None)
        rp.pace = 0.25
        tm = Timers(rp, remote)
        try:
            gm = GpuMatrix.attach(model, rp, workers, device="cuda")
            search = PLAYERS[player]
            per = 2
            n0 = workers * (32 if player == "greedy" else 8)                 # the timed pilot batch, games
            decks, pairs = matchup_decks(n0 // per, 1)
            t0 = time.time()
            gm.play(decks, per, 31, pairs=pairs, round_turns=CLOCK, search=search)
            rate0 = gm.last["games"] / (time.time() - t0)
            budget = a.budget / 3 if prof else a.budget
            n = int(min(max(rate0 * budget, n0), 2048 * per)) // per * per
            decks, pairs = matchup_decks(n // per, 2)
            watch.read()
            s0, t0 = tm.snapshot(), time.time()
            gm.play(decks, per, 32, pairs=pairs, round_turns=CLOCK, search=search)
            wall = time.time() - t0
            parts, rows, batches = Timers.split(s0, tm.snapshot(), wall)
            steps = [r["steps"] for r in gm.results]
            c = {"workers": workers, "player": player, "profiled": prof, "search": search, "concurrency": gm.concurrency,
                 "pilot_games": n0, "pilot_games_per_s": round(rate0, 2), "games": gm.last["games"], "seconds": round(wall, 1),
                 "games_per_s": round(gm.last["games"] / wall, 2), "errors": gm.last["errors"], "endings": gm.last["endings"],
                 "steps_per_game": round(float(np.mean(steps)), 1), "steps_max": int(max(steps)),
                 "games_steps_400_up": int(sum(s >= 400 for s in steps)),   # #827: runaway same-turn chains under full-width search
                 "steps_per_s": round(sum(steps) / wall, 1), "policy_rows": rows, "policy_rows_per_s": round(rows / wall, 1),
                 "rows_per_batch": round(rows / max(batches, 1), 1), "seconds_by_part": parts,
                 "search_stats": gm.last.get("search"), **watch.read()}
        finally:
            rp.close()
            tm.restore()
        if prof:
            for p in rp.procs:
                p.wait(timeout=60)
            c["worker_cpu_share_by_file"] = profile_summary(pdir)
        cells.append(c)
        (out / "cells.json").write_text(json.dumps(cells, indent=1), encoding="utf-8")
        log(f"{player} w{workers}{' profiled' if prof else ''}: {c['games']} games in {c['seconds']} s, {c['games_per_s']} games/s, "
            f"GPU {c['gpu_util_mean']}% mean")
    return cells


def ppo_cells(a, out: Path, log) -> list:
    """Two iterations of rl.train on the pilot's recipe from its last model, at each worker count: collect_s and train_s
    as rl.train logs them. The runs are throwaway (the profile's only)."""
    cfg = json.loads((ROOT / BASE / "config.json").read_text(encoding="utf-8"))
    skip = {"run", "matchups_file", "matchup", "iterations", "workers", "resume", "stop_file", "init_from", "matchups",
            "model_config", "device", "both_directions", "eval_every", "eval_opponents", "eval_games", "eval_workers",
            "shaping", "inference", "model", "league", "curriculum", "bot_opponents"}
    import re
    known = set(re.findall(r"--[a-z][a-z0-9-]*", subprocess.run([sys.executable, "-m", "rl.train", "--help"], cwd=ROOT,
                                                                 capture_output=True, text=True).stdout))
    flags, dropped = [], {}
    for k, v in cfg.items():
        if k in skip or v is None or v is False or v == "":
            continue
        f = "--" + k.replace("_", "-")
        if f not in known:                               # a recipe key today's rl.train has no flag for (its value is built in or gone)
            dropped[k] = v
            continue
        flags += [f] if v is True else [f, "-".join(map(str, v)) if isinstance(v, list) else str(v)]
    log(f"rl.train: recipe keys with no flag today, not passed: {json.dumps(dropped)}")
    res = []
    for w in a.workers:
        from rl.swap_bench import hold
        hold(log)
        run = f"{out.relative_to(ROOT).as_posix()}/train-w{w}"
        cmd = [sys.executable, "-m", "rl.train", "--run", run, "--matchups-file", f"{BASE}/practice-matchups.json",
               "--init-from", f"{BASE}/model_it00199.pt", "--iterations", "2", "--workers", str(w), "--shaping", "0", *flags]
        t0 = time.time()
        r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
        rows = [json.loads(l) for l in (ROOT / run / "log.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()] \
            if (ROOT / run / "log.jsonl").exists() else []
        res.append({"workers": w, "exit": r.returncode, "wall_s": round(time.time() - t0, 1),
                    "iterations": [{k: x.get(k) for k in ("iteration", "iter", "games", "transitions", "collect_s", "train_s") if k in x} for x in rows],
                    "not_passed": dropped,
                    "stderr_tail": r.stderr[-400:] if r.returncode else ""})
        (out / "ppo.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
        log(f"rl.train w{w}: exit {r.returncode}, {res[-1]['iterations']}")
    return res


def read(out: Path) -> None:
    L = []
    cells = json.loads((out / "cells.json").read_text(encoding="utf-8")) if (out / "cells.json").exists() else []
    for c in cells:
        tag = f"{c['player']} w{c['workers']}{' (profiled)' if c['profiled'] else ''}"
        L.append(f"{tag}: games {c['games']} seconds {c['seconds']} games/s {c['games_per_s']} steps/game {c['steps_per_game']} "
                 f"steps/s {c['steps_per_s']} policy rows/s {c['policy_rows_per_s']} rows/batch {c['rows_per_batch']} errors {c['errors']} "
                 f"steps max {c['steps_max']} games of 400+ steps {c.get('games_steps_400_up')} GPU mean {c['gpu_util_mean']}% max {c['gpu_util_max']}% mem {c['gpu_mem_max_gb']} GB")
        L.append(f"{tag}: seconds by part " + " ".join(f"{k} {v}" for k, v in c["seconds_by_part"].items())
                 + " | per 30 min: " + str(int(c["games_per_s"] * 1800)) + " games")
        p, n_b = c["seconds_by_part"], c["policy_rows"] / max(c["rows_per_batch"], 1e-9)
        L.append(f"{tag}: share of wall " + " ".join(f"{k} {v / c['seconds']:.3f}" for k, v in p.items())
                 + f" | forward {1000 * p['gpu_forward_and_tensors'] / n_b:.1f} ms a batch, "
                   f"{1e6 * p['gpu_forward_and_tensors'] / c['policy_rows']:.0f} us a row")
        if c.get("search_stats"):
            s = c["search_stats"]
            L.append(f"{tag}: searched decisions {s.get('searches')} moved off the policy's best {s.get('changed')} lines {s.get('lines')} "
                     f"capped at maxSteps {s.get('capped')} ({s.get('capped', 0) / max(s.get('lines', 1), 1):.4f}) line errors {s.get('lineErrors')}")
            asked = c["steps_per_game"] * c["games"]         # an upper bound on the games' own asked decisions (steps include forced moves)
            L.append(f"{tag}: searched decisions a game {s['searches'] / c['games']:.1f}, moved {s['changed'] / max(s['searches'], 1):.3f}; "
                     f"lines a searched decision {s['lines'] / max(s['searches'], 1):.1f} = options {s['lines'] / max(s['searches'], 1) / c['search']['dets']:.1f} x "
                     f"{c['search']['dets']} dets (means); network rows a line {(c['policy_rows'] - asked) / max(s['lines'], 1):.2f} (lower bound); "
                     f"lines/s {s['lines'] / c['seconds']:.0f}")
        if c.get("worker_cpu_share_by_file"):
            L.append(f"{tag}: worker CPU by file " + " ".join(f"{k} {v}" for k, v in c["worker_cpu_share_by_file"].items()))
        L.append(f"{tag}: endings {json.dumps(c['endings'], sort_keys=True)}")
    if (out / "ppo.json").exists():
        for r in json.loads((out / "ppo.json").read_text(encoding="utf-8")):
            L.append(f"rl.train w{r['workers']}: exit {r['exit']} wall {r['wall_s']} s iterations {json.dumps(r['iterations'])}")
    for l in L:
        print(l)
    print("checksum " + hashlib.sha256("\n".join(L).encode()).hexdigest()[:12] + f" ({len(L)} lines)")


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="runs/V3")
    ap.add_argument("--budget", type=float, default=120, help="seconds a cell's main batch is sized to")
    ap.add_argument("--workers", default="4,14")
    ap.add_argument("--players", default="greedy,search-top4,search-full")
    ap.add_argument("--no-profile", dest="profile", action="store_false", help="skip the workers' CPU profile cells")
    ap.add_argument("--no-ppo", dest="ppo", action="store_false", help="skip rl.train's two iterations")
    ap.add_argument("--no-games", dest="games", action="store_false", help="skip the game cells (rerun rl.train's part only)")
    ap.add_argument("--read", action="store_true")
    a = ap.parse_args(argv)
    out = ROOT / a.out
    if a.read:
        return read(out)
    a.workers = [int(x) for x in a.workers.split(",")]
    a.players = a.players.split(",")
    out.mkdir(parents=True, exist_ok=True)

    def log(s):
        print(time.strftime("%Y-%m-%d %H:%M:%S ") + s, flush=True)

    if a.games:
        play_cells(a, out, log)
    if a.ppo:
        ppo_cells(a, out, log)
    read(out)


if __name__ == "__main__":
    main()

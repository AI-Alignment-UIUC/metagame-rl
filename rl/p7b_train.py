"""Plan row P7b (research's row, approved A220 04:44 CT; A216's head regime): C49-sd's recipe (rl/train.py, run unchanged) with
P7's probes and seat leaf (rl/p7_train.py), the outcome head kept calibrated as the trunk moves. Before every iteration's
probes the head is refit, by rl/head_refit.py's own fit (V4's procedure: 7 in 10 games train, 1 in 10 picks the L2 weight, 2
in 10 are held out and read against V4's gate), on the run's last 4 iterations' training games. Those games are labelled
from the workers' results as V4's collection labels them (rl/outcome_head.py collect and outcome). The trunk is read from
the checkpoint rl.train saves after every iteration. The run's first iteration uses the start's head (--head0: V4's by default,
as P7's did; rebased on A150 by A228 12:45 CT 12-02, A150's own calibrated head from D8m). No flag is added to rl/train.py.

  0p:  --probe-k 4                        arm 0' (the control): C49-sd's recipe, top 4 and the incumbent soft target
  c20: --probe-k 64, t, clip 20           P7's arm 3 under this head regime
  c5:  --probe-k 64, t, clip 5            the bounded step

For the two t arms each iteration's search_distill row also carries the pushes at t >= 5 (the reference left out, as P7's
t >= c count) and the sign-flip null at |t| >= 5 on the same probes (rl/p7_checks.py t_null, 5 draws of the signs).
Each refit goes to <run>/refit.jsonl, and the head in use to <run>/head-latest.pt.

  .venv/Scripts/python -m rl.p7b_train --arm c5 -- <rl.train flags: the recipe, --run, --matchups-file, --seed, ...>
"""
import argparse
import json
import shutil
import sys
import time
from pathlib import Path

import numpy as np
import torch

from rl import p7_train, remote, train
from rl.outcome_head import CLASSES, ROOT, outcome

ARMS = {"0p": (["--probe-k", "4"], None), "c20": (["--probe-k", "64", "--distill-clip", "1e9"], 20.0),
        "c5": (["--probe-k", "64", "--distill-clip", "1e9"], 5.0)}
KEEP = 4                              # the refit's iterations of games
V4_HEAD = "runs/V4/head.pt"


def targets(c: float, tau: float, state: dict):
    """P7's arm-3 targets (rl/p7_train.py probe_targets_t, unchanged), with the pushes at t >= 5 and the sign-flip null at
    |t| >= 5 on the same probes added to the row."""
    from rl.p7_checks import t_null
    base = p7_train.probe_targets_t(c, tau)

    def probe_targets(replies: list, rolls: list, K: int):
        pc, pq, row = base(replies, rolls, K)
        rng = np.random.default_rng([73, state.get("it", 0)])
        push5 = n_null = null5 = 0
        for rep in replies:
            for p in rep.get("probes") or []:
                if "cands" not in p:
                    continue
                t = p7_train.t_of(p["scores"])
                if t is None:                            # as rl/p7_checks.py's null and P7's targets skip a probe
                    continue
                for _ in range(5):
                    for tv, _df in t_null(p["scores"], rng):
                        n_null += 1
                        null5 += abs(tv) >= 5
                cands = [(cd, ti) for cd, ti in zip(p["cands"], t) if ti is not None]   # as P7's t >= c count
                if len(cands) < 2:
                    continue
                push5 += sum(ti >= 5 for _, ti in cands[1:])
        row.update({"t_at_least_5": push5, "null_cands": n_null, "null_t_at_least_5": null5})
        return pc, pq, row
    return probe_targets


def labels(rep: dict, n_traj: int, key: int) -> dict:
    """One worker's games as V4's labels: per game id (a trajectory's id // 2, env/runner.js) the two seats' outcome classes and
    the game's key for rl/head_refit.py's split by game (its "seeds" field); a game with no result (cut off at the iteration's end)
    is left unlabelled (-1), as V4 leaves a cut-off game. The worker's collect results carry no deal seed (env/remote_worker.js), so
    the key is the game's own, key * 100000 + its id, with key = iteration * 10 + worker (unique in the run). Before this fix every
    game read seed -1, so the split put every row in train and none in validation or held-out, and no refit could pass its gate
    (found 12-01 18:06 CT in P7b's first two runs, which were set aside)."""
    res = rep.get("results") or []
    n = max([n_traj] + [int(r["id"]) + 1 for r in res if r.get("id") is not None])
    assert n < 100000, n
    cls, seeds = [[None, None] for _ in range(n)], [key * 100000 + g for g in range(n)]
    for r in res:
        if r.get("id") is None:
            continue
        g = int(r["id"])
        cls[g] = [outcome(r.get("winner"), r.get("ending"), seat) for seat in (1, 2)]
    return {"seeds": seeds, "classes": cls}


def keep_games(games: Path, it: int, msgs: list, replies: list) -> None:
    """Iteration it's rollouts (copied before the next iteration overwrites them) and their labels, as rollout-{it}{w}.bin and
    labels-{it}{w}.json; games from iterations before the last KEEP are deleted."""
    from rl.rollouts import read_rollout
    for w, (m, rep) in enumerate(zip(msgs, replies)):
        src = Path(rep.get("out") or m["out"])
        if not src.exists():
            continue
        k = it * 10 + w
        dst = games / f"rollout-{k}.bin"
        shutil.copyfile(src, dst)
        n_traj = int(read_rollout(str(dst))["traj"].max()) // 2 + 1
        (games / f"labels-{k}.json").write_text(json.dumps(labels(rep, n_traj, k)), encoding="utf-8")
    for p in list(games.glob("rollout-*.bin")) + list(games.glob("labels-*.json")):
        if int(p.stem.split("-")[1]) // 10 <= it - KEEP:
            p.unlink()


def main(argv=None) -> None:
    from rl.head_refit import fit
    argv = sys.argv[1:] if argv is None else argv
    rest = argv[argv.index("--") + 1:] if "--" in argv else []
    own = argv[:argv.index("--")] if "--" in argv else argv
    ap = argparse.ArgumentParser()
    ap.add_argument("--arm", required=True, choices=sorted(ARMS))
    ap.add_argument("--tau", type=float, default=0.1, help="C49-sd's distill tau (the t arms pass t through it unchanged)")
    ap.add_argument("--leaf", choices=("seat", "probe"), default="seat", help="seat: the outcome head's seat leaf, refit every iteration "
                    "(A216); probe: the recipe's own default probe leaf, no head served, no refit (the auditor's 18:08 CT 12-02 after P7c)")
    ap.add_argument("--frozen", action="store_true", help="P7c's L-frozen: the --head0 head held fixed for the run, no refit")
    ap.add_argument("--head0", default=V4_HEAD, help="the head for a fresh run's first iteration: V4's (C49-sd's, as P7's); A228: the "
                                                     "start's own calibrated head, runs/D8m/head-A150.pt")
    a = ap.parse_args(own)
    run = ROOT / rest[rest.index("--run") + 1]
    games = run / "games"
    games.mkdir(parents=True, exist_ok=True)
    hl = run / "head-latest.pt"
    seat = a.leaf == "seat"
    head = torch.nn.Linear(256, len(CLASSES))
    state = {"head_it": 0}
    if seat:                                              # the probe leaf serves no head (P7c's L-probe; the auditor's 18:08)
        saved = torch.load(hl, map_location="cpu") if hl.exists() else torch.load(ROOT / a.head0, map_location="cpu")
        head.load_state_dict(saved["head"])
        state["head_it"] = saved.get("iteration", 0)
    head.requires_grad_(False)
    served = {}
    orig = remote.RemotePool.collect

    def iteration() -> int:
        """The iteration about to run: one past the last logged (rl.train's log.jsonl); on a fresh run, one past its start
        checkpoint's (200 from C49-sd at 199, 466 from A150 at 465; A228)."""
        f = run / "log.jsonl"
        rows = [json.loads(l) for l in f.read_text(encoding="utf-8").splitlines() if l.strip()] if f.exists() else []
        its = [r["iteration"] for r in rows if "iteration" in r]
        if its:
            return its[-1] + 1
        if "start" not in state:
            state["start"] = int(torch.load(run / "checkpoint.pt", map_location="cpu", weights_only=False).get("iteration", 199)) + 1
        return state["start"]

    def refit(it: int, device) -> None:
        have = sorted({int(p.stem.split("-")[1]) // 10 for p in games.glob("rollout-*.bin")})
        if not have or state["head_it"] >= it:
            return
        t0 = time.time()
        h, lines, ok = fit(str(run / "checkpoint.pt"), games)
        with torch.no_grad():
            head.load_state_dict({k: v.to(head.weight.device) for k, v in h.state_dict().items()})
        state["head_it"] = it
        torch.save({"head": {k: v.cpu() for k, v in h.state_dict().items()}, "classes": CLASSES, "iteration": it, "gate": bool(ok),
                    "games_iterations": have}, hl)
        with open(run / "refit.jsonl", "a", encoding="utf-8") as f:
            f.write(json.dumps({"iteration": it, "gate": bool(ok), "games_iterations": have, "seconds": round(time.time() - t0, 1),
                                "lines": lines}) + "\n")
        print(f"P7b refit before iteration {it} on the games of iterations {have}: gate {'PASS' if ok else 'FAIL'} "
              f"({time.time() - t0:.0f} s) | {lines[0]}", flush=True)

    def collect(self, msgs, models, device):
        is_iter = any(m.get("cmd") == "collect" for m in msgs)
        if is_iter:
            state["it"] = iteration()
            if seat and not a.frozen:
                refit(state["it"], device)
        m0 = models.get(0)
        if seat and m0 is not None:
            if served.get("base") is not m0:
                served["base"], served["model"] = m0, p7_train.CriticHead(m0, head.to(device)).to(device)
            served["model"].eval()
            models = {**models, 0: served["model"]}
        for m in msgs:
            if seat and m.get("cmd") == "collect" and isinstance(m.get("probe"), dict):
                m["probe"]["leaf"] = "seat"
        replies = orig(self, msgs, models, device)
        if is_iter and seat:
            keep_games(games, state["it"], msgs, replies)
        return replies

    remote.RemotePool.collect = collect
    flags, c = ARMS[a.arm]
    if c is not None:
        train.probe_targets = targets(c, a.tau, state)
    if not seat:
        print(f"P7b arm {a.arm}: rl.train {' '.join(rest + flags)} | leaf probe: the recipe's own default probe leaf, no outcome head, "
              f"no refit (the auditor's 18:08 CT 12-02 after P7c)", flush=True)
        train.main(rest + flags)
        return
    print(f"P7b arm {a.arm}: rl.train {' '.join(rest + flags)} | leaf seat; the outcome head refit before every iteration's probes on "
          f"the run's last {KEEP} iterations' games (head in use from iteration {state['head_it'] or 'the start (' + a.head0 + ')'})"
          + ("; FROZEN: no refit, the start head held fixed (P7c)" if a.frozen else ""), flush=True)
    train.main(rest + flags)


if __name__ == "__main__":
    main()

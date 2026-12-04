"""Plan row P16 (research 14:07 CT 12-01; approved A222 note 14:14 CT; the null path's row 2): rl/train.py run unchanged, its games'
opponents widened to pilot-v2's league settings (its config: league on, self weight 0.5, up to 8 snapshots, a snapshot every 25
iterations): half the weight on the current pilot, half spread over up to 8 frozen snapshots of this run, C49-sd at 199 the first.
rl/train.py hardcodes self-play in its collect ("opponents": self), so this module, which only arm Lg loads (a part of the treatment,
A222), rewrites each collect's opponents and serves the snapshots as model slots 1..n (env/remote_worker.js "slot:k"). The worker
records only the learner's decisions, so the training update is unchanged. Snapshots are kept in <run>/snapshots, so a stage restart
keeps them.

  .venv/Scripts/python -m rl.p16_train <rl.train flags: the recipe, --run, --matchups-file, --seed, --iterations, --resume, ...>
"""
import sys

import torch

from rl import remote, train
from rl.outcome_head import ROOT

SELF_WEIGHT, MAX_SNAPSHOTS, EVERY, START_IT = 0.5, 8, 25, 199


def snapshot_due(last: int) -> bool:
    """A snapshot of the trunk after iteration `last`: the start (START_IT, 199 for P16's fine-tune from C49-sd) and every EVERY iterations
    after it. From scratch (START_IT -1, plan row P17) there is no start to hold: the first snapshot follows iteration 24, and the games
    before it are self-play."""
    return last >= max(START_IT, 0) and (last - START_IT) % EVERY == 0


def main(argv=None) -> None:
    from rl.gpu_matrix import load_policy
    argv = sys.argv[1:] if argv is None else argv
    run = ROOT / argv[argv.index("--run") + 1]
    snaps = run / "snapshots"
    snaps.mkdir(parents=True, exist_ok=True)
    held = {}

    def iteration() -> int:
        """The iteration rl.train is about to collect: one after the iteration checkpoint.pt holds (rl.train saves it after every
        iteration and resumes from it), START_IT + 1 with none. Read from the checkpoint, not the log: a kill between the log's row and
        the checkpoint's save leaves the log one ahead, the resumed run repeats that iteration, and a log-based count would then ask
        for a snapshot the checkpoint does not hold yet."""
        f = run / "checkpoint.pt"
        return torch.load(f, map_location="cpu", weights_only=False)["iteration"] + 1 if f.exists() else START_IT + 1

    def league(it: int, device) -> list:
        last = it - 1                                   # rl.train saved the trunk after `last` in checkpoint.pt
        f = snaps / f"snap-{last:05d}.pt"
        if snapshot_due(last) and not f.exists():
            ck = torch.load(run / "checkpoint.pt", map_location="cpu", weights_only=False)
            assert ck["iteration"] == last, f"checkpoint.pt holds iteration {ck['iteration']}, not {last}"
            torch.save({"model": ck["model"], "config": ck["config"], "iteration": last}, f)
        files = sorted(snaps.glob("snap-*.pt"))[-MAX_SNAPSHOTS:]
        for p in files:
            k = int(p.stem.split("-")[1])
            if k not in held:
                m, _ = load_policy(p.relative_to(ROOT).as_posix(), device)
                held[k] = m.eval()
        for k in [k for k in held if k not in {int(p.stem.split("-")[1]) for p in files}]:
            del held[k]
        return sorted(held)

    orig = remote.RemotePool.collect

    def collect(self, msgs, models, device):
        if models.get(0) is not None and any(m.get("cmd") == "collect" for m in msgs):
            it = iteration()
            its = league(it, device)
            n = len(its)
            opp = ([{"spec": "self", "weight": SELF_WEIGHT}] + [{"spec": f"slot:{j + 1}", "weight": (1 - SELF_WEIGHT) / n} for j in range(n)]
                   if n else [{"spec": "self", "weight": 1.0}])           # from scratch: self-play until the first snapshot
            for m in msgs:
                if m.get("cmd") == "collect":
                    m["opponents"] = opp
            models = {**models, **{j + 1: held[k] for j, k in enumerate(its)}}
            print(f"P16 league, iteration {it}: " + (f"the current pilot at {SELF_WEIGHT}, {n} snapshots (after iterations {its}) at "
                  f"{(1 - SELF_WEIGHT) / n:.4f} each" if n else "no snapshot yet, self-play only"), flush=True)
        return orig(self, msgs, models, device)

    remote.RemotePool.collect = collect
    print(f"P16 arm Lg: rl.train {' '.join(argv)} | league: self weight {SELF_WEIGHT}, up to {MAX_SNAPSHOTS} snapshots, one every {EVERY} "
          f"iterations from iteration {START_IT} (pilot-v2's settings)", flush=True)
    train.main(argv)


if __name__ == "__main__":
    main()

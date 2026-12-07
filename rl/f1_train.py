"""Plan rows F1 and F2 (design §F, Evan's row 151): P21's trainer from scratch on the Haymaker mirror, through rl/p17_train.py unchanged (count
features on, the league of snapshots from iteration 24), with two options rl/train.py has no flag for:

  --grown           arm G: §M's grown move stack (cross_layers 4, cand_self 1; B0 PASS, #1570) in place of U1's (cross_layers 1, cand_self 0)
  --keep-rollouts   copy every rollout file train.py reads into <run>/keep/ (F1's P arms, stages 1-2: the data of F2's B1, design §M.11)

  .venv/Scripts/python -m rl.f1_train [--grown] [--keep-rollouts] <rl.train flags: P21's recipe, --run, --matchups-file, --seed, --iterations, ...>
"""
import shutil
import sys
from pathlib import Path

from rl import p17_train, train


def main(argv=None) -> None:
    """Strip the two options, patch rl.train's model builder and rollout reader as asked, and run rl.p17_train."""
    argv = list(sys.argv[1:] if argv is None else argv)
    grown, keep = "--grown" in argv, "--keep-rollouts" in argv
    argv = [x for x in argv if x not in ("--grown", "--keep-rollouts")]
    if grown:
        orig_build = train.build_model

        def build_model(args, info):
            """U1's network with §M's grown move stack; rl.p17_train wraps this one for its count features."""
            args.cross_layers, args.cand_self = 4, 1
            return orig_build(args, info)
        train.build_model = build_model
    if keep:
        run = Path(argv[argv.index("--run") + 1])
        (run / "keep").mkdir(parents=True, exist_ok=True)
        orig_read, calls = train.read_rollout, [len(list((run / "keep").glob("r*")))]   # a resumed run numbers on, never over the kept files

        def read_rollout(path):
            """train.py's reader, keeping a copy of the file first (numbered by read, so no iteration overwrites another)."""
            calls[0] += 1
            shutil.copyfile(path, run / "keep" / f"r{calls[0]:06d}_{Path(path).name}")
            return orig_read(path)
        train.read_rollout = read_rollout
    print(f"F1: rl.p17_train from scratch on the mirror; grown move stack {'on' if grown else 'off'}; rollouts kept {'on' if keep else 'off'}", flush=True)
    p17_train.main(argv)


if __name__ == "__main__":
    main()

"""Plan row P14 arm C (research 12:34 CT 12-01; approved A222 12:44 CT): rl/train.py run unchanged but for the token model's ordered
count code (count_features), which rl/train.py builds from args but has no flag for; no flag is added to it (the project's rule). The
arm's checkpoint is C49-sd at iteration 199 with count_proj grown at zero and Adam's moments carried by name (rl/p14_bench.py --grow),
so it starts as exactly C49-sd (rl/p14_bench.py --check).

  .venv/Scripts/python -m rl.p14_train <rl.train flags: the recipe, --run, --matchups-file, --seed, --iterations, --resume, ...>
"""
import sys

from rl import train


def main(argv=None) -> None:
    argv = sys.argv[1:] if argv is None else argv
    orig = train.build_model

    def build_model(args, info):
        args.count_features = True
        return orig(args, info)
    train.build_model = build_model
    print(f"P14 arm C: rl.train {' '.join(argv)} | count features on (count_proj grown at zero onto C49-sd at 199)", flush=True)
    train.main(argv)


if __name__ == "__main__":
    main()

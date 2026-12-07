"""Plan row P17 (research 17:31 CT 12-01; branch B of design section P, A223): pilot-v2's recipe from scratch in the current trainer.
rl/train.py run unchanged with the recipe's flags (the chain gives them), plus the two settings it has no flag for, both from pilot-v2's
archived config: the token model's count features (count_features on: build_model patched, as rl/p14_train.py does) and the league
(rl/p16_train.py: self weight 0.5, up to 8 snapshots, one every 25 iterations). From scratch there is no start to snapshot: the first
snapshot follows iteration 24, and the games before it are self-play. No file the training loads changes; this module and
rl/p16_train.py are the treatment's own.

  .venv/Scripts/python -m rl.p17_train <rl.train flags: pilot-v2's recipe, --run, --matchups-file, --seed, --iterations, --resume, ...>
"""
import sys

from rl import p16_train, train


def main(argv=None) -> None:
    argv = sys.argv[1:] if argv is None else argv
    orig = train.build_model

    def build_model(args, info):
        args.count_features = True
        return orig(args, info)
    train.build_model = build_model
    p16_train.START_IT = -1
    print("P17: rl.train with count features on and pilot-v2's league from scratch (the first snapshot after iteration 24)", flush=True)
    p16_train.main(argv)


if __name__ == "__main__":
    main()

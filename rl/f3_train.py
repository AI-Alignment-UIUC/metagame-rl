"""Plan row F3 (design §F.11): rl/f1_train.py's trainer (P21's recipe on the Haymaker mirror, count features on), with one option:

  --search   arm S: P7's arm-3 probe target at clip 5 (P7b's c5): every legal move a candidate (--probe-k 64), target pi x exp(clip(t, +-5)), the KL
             toward it on probe decisions at P7's settings (--search-distill 20, --probe-p 0.05, --probe-dets 4, --distill-tau 0.1). The leaf is the
             native one: no outcome head is served and probe.leaf is not set, so env/agents.js scores a line that ends at the opponent's decision as
             minus the opponent's value (leaf 'minus'), the pilot's own critic read from the side to move.
  (none)     arm C: F1's P arm, unchanged.

P7's settings come first on the command line, so a flag the caller passes after them (e.g. --probe-p) overrides.

  .venv/Scripts/python -m rl.f3_train [--search] <rl.train flags: P21's recipe, --run, --matchups-file, --seed, --iterations, ...>
"""
import sys

from rl import f1_train, p7_train, train

CLIP, TAU = 5.0, 0.1                                   # P7b's c5, and C49-sd's distill tau
P7_FLAGS = ["--search-distill", "20", "--probe-p", "0.05", "--probe-k", "64", "--probe-dets", "4", "--distill-tau", str(TAU),
            "--distill-clip", "1e9"]                   # runs/P7/arm3-s1/config.json and runs/P7b/c5-s1/config.json


def main(argv=None) -> None:
    """Strip --search, replace rl.train.probe_targets by P7's t target at clip 5 and add P7's probe flags; then run rl.f1_train."""
    argv = list(sys.argv[1:] if argv is None else argv)
    search = "--search" in argv
    argv = [x for x in argv if x != "--search"]
    if search:
        train.probe_targets = p7_train.probe_targets_t(CLIP, TAU)
        argv = P7_FLAGS + argv
    print(f"F3: arm {'S' if search else 'C'}; " + (f"probe target pi x exp(clip(t, +-{CLIP:g})), flags {' '.join(P7_FLAGS)}, leaf: native (no head)"
                                                    if search else "PPO only, no probes"), flush=True)
    f1_train.main(argv)


if __name__ == "__main__":
    main()

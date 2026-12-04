"""Plan row P7 (design P.3, P.5 steps 4-5; P2 merged into it): C49-sd's recipe (rl/train.py, run unchanged) with the
probes' one-turn search scored by the seat leaf, and the four arms' targets. No flag is added to rl/train.py: this
module serves the trained model with V4's outcome head for the probes, adds the leaf to the probe messages, and for
arm 3 replaces rl.train.probe_targets.

  0: --probe-k 4             C49-sd's recipe: the policy's top 4, target pi x exp(clip((q - mean q) / 0.1, +-1))
  1: --probe-k 64            every legal move as a candidate, the same target
  2: --probe-k 64, clip c    the same target with clip c (--distill-clip c)
  3: --probe-k 64, t         design P.3: target pi x exp(clip(t, +-c)), t the candidate's mean paired difference from the
                             reference (the policy's own first choice) over one sd pooled across every candidate's paired
                             differences, divided by root n, floored at 0.01; no target under 4 pooled degrees of freedom

The leaf (taken by default for P7, row 115, written in the record): at a line that ends at the searcher's own decision,
the trained critic, as C49-sd's recipe reads it; at a line that ends at the opponent's decision, V4's head's estimate
of the searcher's points (its "other" column), V4's fix for the round rule's non-zero-sum payoffs. The head is frozen;
PPO's rollout values stay the trained critic's, so the recipe is unchanged but for the leaf at the opponent's decisions.

  .venv/Scripts/python -m rl.p7_train --arm 3 -- <rl.train flags: the recipe, --run, --matchups-file, --seed, ...>
"""
import argparse
import math
import sys

import numpy as np
import torch

from rl import remote, train
from rl.outcome_head import CLASSES, OTHER, ROOT

ARMS = {0: ["--probe-k", "4"], 1: ["--probe-k", "64"], 2: ["--probe-k", "64", "--distill-clip", "{c}"],
        3: ["--probe-k", "64", "--distill-clip", "1e9"]}


class CriticHead(torch.nn.Module):
    """The trained model with V4's head beside it: value [B, 2] = the trained critic's value (the mover's points: PPO's
    and the leaf's at the searcher's own decisions) and the head's estimate of the other seat's points (the seat leaf
    at the opponent's decisions)."""

    def __init__(self, base, head):
        super().__init__()
        self.base, self.head, self._feat = base, head, None
        self.register_buffer("other", torch.tensor(OTHER))
        base.value[2].register_forward_hook(lambda m, i, o: setattr(self, "_feat", o))

    def __getattr__(self, name):
        try:
            return super().__getattr__(name)
        except AttributeError:
            return getattr(super().__getattr__("base"), name)

    def forward(self, *a, **k):
        logits, v = self.base(*a, **k)
        p = torch.softmax(self.head(self._feat.float()), -1)
        return logits, torch.stack([v.reshape(-1).float(), p @ self.other], 1)


def t_of(scores: list):
    """Design P.3's t for every candidate against candidate 0 (the reference), as env/tools/p6_worker.js tOf: paired
    differences on the shared re-deals, one sd pooled over every candidate's differences around its own mean. None
    when the pooled degrees of freedom are under 4."""
    ref = scores[0]
    xs, ss, df = [None] * len(scores), 0.0, 0
    for a in range(1, len(scores)):
        x = [s - r for s, r in zip(scores[a], ref) if s is not None and r is not None]
        if not x:
            continue
        m = sum(x) / len(x)
        ss += sum((v - m) ** 2 for v in x)
        df += len(x) - 1
        xs[a] = x
    if df < 4:
        return None
    sd = math.sqrt(ss / df)
    t = [0.0] + [None] * (len(scores) - 1)
    for a in range(1, len(scores)):
        if xs[a]:
            t[a] = (sum(xs[a]) / len(xs[a])) / max(sd / math.sqrt(len(xs[a])), 0.01)
    return t


def probe_targets_t(c: float, tau: float):
    """rl.train.probe_targets for arm 3: q = tau x clip(t, +-c), so that rl.train's soft target with its clip unbound
    (--distill-clip 1e9) is pi x exp(clip(t, +-c)), normalised over the candidates (the mean it subtracts cancels)."""
    def probe_targets(replies: list, rolls: list, K: int):
        T = sum(len(ro["action"]) for ro in rolls)
        pc = np.full((T, K), -1, dtype=np.int64)
        pq = np.zeros((T, K), dtype=np.float32)
        base, n_pr, low_df, big, n_c, full = 0, 0, 0, 0, 0, 0
        for rep, ro in zip(replies, rolls):
            for p in rep.get("probes") or []:
                if "cands" not in p:
                    continue
                t = t_of(p["scores"])
                if t is None:
                    low_df += 1
                    continue
                cands = [(cd, ti) for cd, ti in zip(p["cands"], t) if ti is not None]
                if len(cands) < 2:
                    continue
                row = base + int(p["k"])
                for i, (cd, ti) in enumerate(cands[:K]):
                    pc[row, i], pq[row, i] = cd, tau * max(-c, min(c, ti))
                big += any(ti >= 2 for _, ti in cands[1:])
                n_c += len(cands) - 1                            # A215 addendum 2: candidates given a t, the reference left out,
                full += sum(ti >= c for _, ti in cands[1:])      # and those pushed at full strength (t >= c)
                n_pr += 1
            base += len(ro["action"])
        return pc, pq, {"probes": n_pr, "low_df": low_df, "t_at_least_2": big, "cands": n_c, "t_at_least_c": full}
    return probe_targets


def main(argv=None) -> None:
    argv = sys.argv[1:] if argv is None else argv
    rest = argv[argv.index("--") + 1:] if "--" in argv else []
    own = argv[:argv.index("--")] if "--" in argv else argv
    ap = argparse.ArgumentParser()
    ap.add_argument("--arm", type=int, required=True, choices=sorted(ARMS))
    ap.add_argument("--c", type=float, default=20.0, help="the clip, set once by design P.3's rule (P7's row: 20)")
    ap.add_argument("--tau", type=float, default=0.1, help="C49-sd's distill tau (arm 3 passes t through it unchanged)")
    ap.add_argument("--head", default="runs/V4/head.pt")
    a = ap.parse_args(own)
    head = torch.nn.Linear(256, len(CLASSES))
    head.load_state_dict(torch.load(ROOT / a.head, map_location="cpu")["head"])
    head.requires_grad_(False)
    served = {}
    orig = remote.RemotePool.collect

    def collect(self, msgs, models, device):
        m0 = models.get(0)
        if m0 is not None:
            if served.get("base") is not m0:
                served["base"], served["model"] = m0, CriticHead(m0, head.to(device)).to(device)
            served["model"].eval()
            models = {**models, 0: served["model"]}
        for m in msgs:
            if m.get("cmd") == "collect" and isinstance(m.get("probe"), dict):
                m["probe"]["leaf"] = "seat"
        replies = orig(self, msgs, models, device)
        lf = [r["probeLeaf"] for r in replies if isinstance(r, dict) and r.get("probeLeaf")]
        if lf:                                           # the leaf at work: the worker's own counts (env/remote_worker.js)
            n, both, differ = (sum(x.get(k) or 0 for x in lf) for k in ("searches", "both", "differ"))
            print(f"P7 leaf: {n} probes searched, {both} scored under both leaves, the old leaf would have chosen another move in {differ}", flush=True)
        return replies

    remote.RemotePool.collect = collect
    if a.arm == 3:
        train.probe_targets = probe_targets_t(a.c, a.tau)
    flags = [f.format(c=a.c) for f in ARMS[a.arm]]
    print(f"P7 arm {a.arm}: rl.train {' '.join(rest + flags)} | leaf seat (V4's head, frozen; the critic at own decisions)", flush=True)
    train.main(rest + flags)


if __name__ == "__main__":
    main()

"""Plan row P7d's offline gate (A234, 16:25 CT 12-03; approved as a collection pass, A234 note 16:28 CT): before G (c = 5 with a
dead band tau = 5) trains, read on searched decisions whether the band has anything to keep and whether it sharpens the target.

P7b stored no per-candidate rows (its replies, with each candidate's scores, are never written), so this module replays P7b c = 5's
own collection on A150 with no optimizer step: rl.train's collect message from runs/P7b/c5-s<seed>/config.json (the same probe:
k 64, 4 re-deals, maxSteps 40, the recipe's default probe leaf; the same worker and probe seeds), at iterations 466-469 of training
seeds 71 and 72, on workers 0 to W-1 only (their deals are P7b's workers' own). A150 serves every iteration (P7b's first did too;
its later ones served the trained policy). Per probe, as rl/p7_train.py probe_targets_t and rl/train.py's soft target:
t against candidate 0 (P.3's t_of), pi restricted to the candidates with a t, and the target pi x exp(clip(t, +-5)) with a
candidate's push set to 0 where |t| < tau (tau 0: P7b's c = 5; tau 5: G). Printed per seed: the share of searched-best moves
(the highest mean score, the search's own pick) with |t| >= 5, the share of candidates the band zeroes, and the mean entropy of
pi, of the tau = 0 target and of the tau = 5 target over the candidates. A234's skip rules, applied as written:
  - R-gate-starves predicted: the searched-best share at |t| >= 5 under 0.10 at both seeds -> skip G, go to P9's budget;
  - the band cannot be the fix: the tau = 5 target less than 0.3 nat sharper than tau = 0's (the mean over both seeds) -> skip G.
Evaluation only; nothing trains.

  .venv/Scripts/python -m rl.p7d_gate --workers 2          (runs/P7d/gate.txt by the caller; per-probe values in runs/P7d/gate.json)
"""
import argparse
import json
import math
import sys
import time
from pathlib import Path

import numpy as np
import torch

from rl.outcome_head import emit

ROOT = Path(__file__).resolve().parent.parent
START = "runs/P12/A/checkpoint.pt"      # A150 (P7b's start, A228)
ITS = (466, 467, 468, 469)              # P7b's first iterations from A150
C, TAU = 5.0, 5.0                       # P7b's c = 5 clip; the dead band (P7d's row, from P7b's sign-flip null)
OUT = ROOT / "runs/P7d"


def collect(seed: int, workers: int, model, pool) -> list:
    """P7b c = 5's collection at training seed `seed` (71 or 72), iterations ITS, workers 0..workers-1: (probe, rollout) pairs."""
    cfg = json.loads((ROOT / f"runs/P7b/c5-s{seed - 70}/config.json").read_text(encoding="utf-8"))
    assert cfg["seed"] == seed and cfg["probe_k"] == 64 and cfg["distill_clip"] >= 1e8, "not P7b's c = 5 run"
    run = OUT / "gate" / f"s{seed}"
    run.mkdir(parents=True, exist_ok=True)
    from rl.rollouts import read_rollout
    got = []
    for it in ITS:
        msgs = [{"cmd": "collect", "encoding": cfg["model"], "transitions": cfg["transitions"], "concurrency": cfg["concurrency"],
                 "deckoutWin": cfg["deckout_win"], "seed": cfg["seed"] * 1_000_003 + it * 1009 + w, "roundTurns": cfg["round_turns"],
                 "probe": {"p": cfg["probe_p"], "k": cfg["probe_k"], "dets": cfg["probe_dets"], "maxSteps": 40, "seed": cfg["seed"] * 7919 + it},
                 "matchups": cfg["matchups"], "opponents": [{"spec": "self", "weight": 1.0}], "out": str(run / f"rollout_w{w}.bin"),
                 "history": cfg["history"], "chain": cfg["chain"], "canon": int(getattr(model, "cfg", {}).get("state_canon", 0) or 0)}
                for w in range(workers)]                                    # rl/train.py's collect message, unchanged
        replies = pool.collect(msgs, {0: model.eval()}, "cuda")
        bad = [r for r in replies if not r.get("ok", True) or r.get("error")]
        if bad:
            sys.exit("STOP: a worker failed: " + str(bad[0].get("error"))[:800])
        for r in replies:
            ro = read_rollout(r["out"])
            got.append((it, [p for p in r.get("probes") or [] if "cands" in p], ro))
    return got


@torch.no_grad()
def read_probes(got: list, model) -> list:
    """Per probe with a t (as P7's targets): the searched-best's t, the candidates' t, and the entropies of pi and both targets."""
    from rl.p7_train import t_of
    from rl.remote import trim_inputs
    from rl.rollouts import concat
    from rl.train import legal_mask, model_inputs
    rows = []
    for it, probes, ro in got:
        if not probes:
            continue
        b = concat([ro])
        X = model_inputs(b, "tokens")
        offsets = torch.from_numpy(b["legal_offsets"].astype(np.int64)).cuda()
        ids = torch.from_numpy(b["legal_ids"].astype(np.int64)).cuda()
        keep = []
        for p in probes:
            t = t_of(p["scores"])
            if t is None:
                continue
            cands = [(cd, ti, sc) for cd, ti, sc in zip(p["cands"], t, p["scores"]) if ti is not None][:64]
            if len(cands) >= 2:
                keep.append((int(p["k"]), cands))
        if not keep:
            continue
        idx = torch.tensor([k for k, _ in keep], device="cuda")
        xs = [torch.from_numpy(np.ascontiguousarray(x[[k for k, _ in keep]])).cuda() for x in X]
        xs = [x.view(len(keep), -1) if i != 6 else x.view(-1) for i, x in enumerate(xs)]
        logits, _ = model(*trim_inputs(xs, model))                       # options cut to the longest list: pad back to the
        logits = torch.nn.functional.pad(logits.float(), (0, model.action_size - logits.shape[1]), value=-1e9)   # action size
        logits = logits.masked_fill(~legal_mask(idx, offsets, ids, model.action_size), -1e9)
        lp = torch.log_softmax(logits, -1).cpu().numpy()
        for (k, cands), lrow in zip(keep, lp):
            cd = np.array([c for c, _, _ in cands])
            t = np.array([ti for _, ti, _ in cands], dtype=np.float64)
            m = np.array([np.mean([x for x in sc if x is not None]) if any(x is not None for x in sc) else -np.inf for _, _, sc in cands])
            lpc = lrow[cd].astype(np.float64)
            lpc = lpc - np.logaddexp.reduce(lpc)                               # pi restricted to the searched moves

            def ent(z):
                lt = lpc + z
                lt = lt - np.logaddexp.reduce(lt)
                return float(-(np.exp(lt) * lt).sum())
            z0 = np.clip(t, -C, C)
            z5 = np.where(np.abs(t) >= TAU, z0, 0.0)
            best = int(np.argmax(m))                                           # the search's own pick: the highest mean score
            rows.append({"it": it, "k": k, "n": len(cands), "t_best": float(t[best]), "best_is_ref": best == 0,
                         "zeroed": float(np.mean(np.abs(t[1:]) < TAU)), "h_pi": ent(np.zeros_like(t)), "h0": ent(z0), "h5": ent(z5)})
    return rows


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=2)
    a = ap.parse_args(sys.argv[1:] if argv is None else argv)
    from rl import limits
    from rl.gpu_matrix import load_policy
    from rl.remote import RemotePool
    workers = limits.cap_workers(a.workers)
    limits.apply("cuda", workers)
    model = load_policy(START, "cuda")[0].eval()
    t0 = time.time()
    per = {}
    pool = RemotePool(workers)
    pool.pace = 0.25                                                           # the GPU held to about 80% (rl/remote.py)
    try:
        for seed in (71, 72):
            per[seed] = read_probes(collect(seed, workers, model, pool), model)
    finally:
        pool.close()
    (OUT / "gate.json").write_text(json.dumps({str(s): r for s, r in per.items()}), encoding="utf-8")
    L = [f"P7d gate (A234): P7b c = 5's own collection on A150 (training seeds 71 and 72, iterations {ITS[0]}-{ITS[-1]}, workers 0-{workers - 1}, "
         f"the same probe message and deals), no optimizer step; per probe the target pi x exp(clip(t, +-{C:.0f})) with pushes under |t| "
         f"{TAU:.0f} set to 0 (tau {TAU:.0f}) or kept (tau 0); {time.time() - t0:.0f} s"]
    share, sharp = {}, {}
    for seed, R in per.items():
        if not R:
            L.append(f"seed {seed}: no probe with a t")
            continue
        tb = np.array([r["t_best"] for r in R])
        h = {q: np.array([r[q] for r in R]) for q in ("h_pi", "h0", "h5")}
        share[seed] = float(np.mean(np.abs(tb) >= TAU))
        sharp[seed] = float(np.mean(h["h0"] - h["h5"]))
        se = lambda x: float(np.std(x, ddof=1) / math.sqrt(len(x))) if len(x) > 1 else float("nan")
        L.append(f"seed {seed}: {len(R)} probes ({np.mean([r['n'] for r in R]):.1f} candidates each with a t) | searched-best move at |t| >= {TAU:.0f} "
                 f"{share[seed]:.4f} (SE {se((np.abs(tb) >= TAU).astype(float)):.4f}; the searched-best is the reference itself in "
                 f"{np.mean([r['best_is_ref'] for r in R]):.4f}) | candidates the band zeroes {np.mean([r['zeroed'] for r in R]):.4f} | "
                 f"entropy over the candidates: pi {h['h_pi'].mean():.4f}, tau 0 target {h['h0'].mean():.4f}, tau {TAU:.0f} target {h['h5'].mean():.4f} "
                 f"nat; tau 0 minus tau {TAU:.0f} {sharp[seed]:+.4f} (SE {se(h['h0'] - h['h5']):.4f})")
    if len(share) == 2:
        starve = all(v < 0.10 for v in share.values())
        d = float(np.mean(list(sharp.values())))
        flat = d < 0.3
        v = ("skip G: R-gate-starves predicted (go to P9's budget)" if starve else "") + \
            ("; " if starve and flat else "") + (f"skip G: the band cannot be the fix (tau {TAU:.0f} target only {d:+.4f} nat sharper)" if flat else "")
        L.append(f"P7d gate (A234's rules): searched-best share at |t| >= {TAU:.0f} {share[71]:.4f} and {share[72]:.4f} (skip under 0.10 at both "
                 f"seeds); tau 0 minus tau {TAU:.0f} target entropy, the mean over both seeds, {d:+.4f} nat (skip under 0.3): "
                 + (v if (starve or flat) else "run G as written"))
    else:
        L.append("P7d gate (A234's rules): not read (a seed has no probes)")
    emit(L)


if __name__ == "__main__":
    main()

"""Plan row P7: build step 4's checks before arm 3 (design P.5 step 4 with the readings A215 accepted, #1250, #1252).
One stored buffer: one collect iteration of C49-sd's recipe with arm 3's probes (every legal move, 4 shared re-deals,
the seat leaf through V4's head, as rl/p7_train.py serves them), 2 workers, seed 73. Each check's pass rule is written
here before any run:
 (a) the formula: rl.train's own soft target (the policy restricted to the searched moves, times
     exp(clip((q - mean q) / tau)), renormalised) with arm 3's q = tau x clip(t, +-c) and its clip unbound equals the
     policy times exp(clip(t, +-c)) renormalised: the spread of log(target / policy) - clip(t) over a decision's
     candidates under 1e-3 at every probed decision; where every |t| < 1, no log-probability moves by 2 or more; a
     candidate with t >= c, policy probability at least e^-c and no other candidate above 0 reaches 0.5.
 (b) the sign-flip null: each candidate's paired differences given random signs and t recomputed the same way; the
     share of candidates with |t| >= 2 within half of its nominal rate (Student's t at the decision's pooled degrees of
     freedom) either way, and the share with |t| >= c under 0.001.
 (c) the overfit test of #1147: on the same buffer, C49-sd's policy trained on arm 3's distillation loss alone
     (rl.train's formula, weight 20, Adam at the recipe's lr) reaches 0.90 agreement, at the decisions where the first
     target's best move is not the policy's own first choice, between the policy's best searched move and that
     target's best move, within 128 steps.

  .venv/Scripts/python -m rl.p7_checks        (runs/P7/arm3-checks.txt; its last line "build step 4: PASS" or "FAIL")
"""
import json
import math
import sys
import time

import numpy as np
import torch
import torch.nn.functional as F

from rl.swap_bench import ROOT

OUT = ROOT / "runs/P7/arm3-checks.txt"
C, TAU, K = 20.0, 0.1, 64


def t_null(scores: list, rng) -> list:
    """rl.p7_train.t_of on sign-flipped paired differences: per candidate (t, pooled df), the reference excluded."""
    ref = scores[0]
    xs, ss, df = [], 0.0, 0
    for a in range(1, len(scores)):
        x = [(s - r) * (1 if rng.random() < 0.5 else -1) for s, r in zip(scores[a], ref) if s is not None and r is not None]
        if not x:
            continue
        m = sum(x) / len(x)
        ss += sum((v - m) ** 2 for v in x)
        df += len(x) - 1
        xs.append(x)
    if df < 4:
        return []
    sd = math.sqrt(ss / df)
    return [((sum(x) / len(x)) / max(sd / math.sqrt(len(x)), 0.01), df) for x in xs]


def main() -> None:
    from scipy.stats import t as student
    from rl import limits, train
    from rl.gpu_matrix import load_policy
    from rl.outcome_head import CLASSES
    from rl.p7_train import CriticHead, probe_targets_t, t_of
    from rl.remote import RemotePool
    from rl.rollouts import concat, read_rollout
    tmp = ROOT / "runs/P7/checks"
    tmp.mkdir(parents=True, exist_ok=True)
    L = [f"P7 build step 4, {time.strftime('%Y-%m-%d %H:%M')}: one collect of C49-sd with arm 3's probes (k {K}, 4 re-deals, the seat leaf), c {C:g}"]
    limits.apply("cuda", 2)
    model, _ = load_policy("runs/baseline/C49-sd/model_it00199.pt", "cuda")
    head = torch.nn.Linear(256, len(CLASSES))
    head.load_state_dict(torch.load(ROOT / "runs/V4/head.pt", map_location="cpu")["head"])
    served = CriticHead(model, head.cuda()).cuda().eval()
    matchups = json.load(open(ROOT / "runs/baseline/C49-sd/practice-matchups.json"))
    pool = RemotePool(2)
    pool.pace = 0.25
    try:
        msgs = [{"cmd": "collect", "encoding": "tokens", "transitions": 4096, "concurrency": 108, "deckoutWin": 1.0, "seed": 73 * 1_000_003 + w,
                 "roundTurns": train.round_turns("20-45"), "probe": {"p": 0.05, "k": K, "dets": 4, "maxSteps": 40, "seed": 73 * 7919, "leaf": "seat"},
                 "matchups": matchups, "opponents": [{"spec": "self", "weight": 1.0}], "out": str(tmp / f"rollout_w{w}.bin"),
                 "history": 0, "chain": 0, "canon": 0} for w in range(2)]
        replies = pool.collect(msgs, {0: served}, "cuda")
    finally:
        pool.close()
    rolls = [read_rollout(r["out"]) for r in replies]
    batch = concat(rolls)
    pc, pq, st = probe_targets_t(C, TAU)(replies, rolls, K)
    rows = np.flatnonzero(pc[:, 0] >= 0)
    lf = [r.get("probeLeaf") for r in replies if r.get("probeLeaf")]
    L.append(f"buffer: {len(batch['action'])} decisions, {sum(len(r['results']) for r in replies)} games, probes with a target {st['probes']}, "
             f"skipped for under 4 degrees of freedom {st['low_df']}, with a candidate at t >= 2 {st['t_at_least_2']}; the leaf: "
             f"{sum(x['both'] for x in lf)} of {sum(x['searches'] for x in lf)} searches scored under both leaves")

    # the policy's log-probabilities over each probed decision's searched moves, as rl.train's ppo_update gets them
    inputs = [torch.from_numpy(np.ascontiguousarray(x)) for x in train.model_inputs(batch, "tokens")]
    offsets = torch.from_numpy(batch["legal_offsets"].astype(np.int64)).cuda()
    ids = torch.from_numpy(batch["legal_ids"].astype(np.int64)).cuda()
    c_all = torch.from_numpy(pc[rows]).cuda()
    tc = torch.from_numpy(pq[rows] / TAU).cuda()                  # clip(t, +-c) per candidate, as arm 3's q carries it
    ok = c_all >= 0
    idx = torch.from_numpy(rows).cuda()

    def lpc_of(grad: bool, sl=slice(None)):
        """The policy restricted to each probed decision's searched moves, for the probed rows in sl, in chunks of 256."""
        out, sub = [], idx[sl]
        for m in range(0, len(sub), 256):
            j = sub[m:m + 256]
            xs = [x[j.cpu()].cuda() for x in inputs]
            kind = xs[1]
            Lt = int(((kind > 0).long() * torch.arange(1, kind.shape[1] + 1, device="cuda")).amax())
            xs[:3] = [x[:, :Lt] for x in xs[:3]]
            with torch.set_grad_enabled(grad):
                logits, _ = model(*xs)
                logits = logits.float().masked_fill(~train.legal_mask(j, offsets, ids, model.action_size), -1e9)
                out.append(F.log_softmax(logits, -1))
        lp = torch.cat(out).gather(1, c_all[sl].clamp(min=0)).masked_fill(~ok[sl], -1e9)
        return lp - torch.logsumexp(lp, 1, keepdim=True)

    def target_of(lpc, sl=slice(None)):                         # rl.train's soft target, arm 3's q, its clip unbound
        o = ok[sl]
        q = (tc[sl] * TAU).masked_fill(~o, 0.0)
        qm = q.sum(1, keepdim=True) / o.sum(1, keepdim=True).clamp(min=1)
        a_hat = ((q - qm) / TAU).clamp(-1e9, 1e9).masked_fill(~o, 0.0)
        lt = (lpc + a_hat).masked_fill(~o, -1e9)
        return lt - torch.logsumexp(lt, 1, keepdim=True)

    model.eval()
    with torch.no_grad():
        lpc = lpc_of(False)
        lt = target_of(lpc)
    # (a) the formula
    d = (lt - lpc - tc).masked_fill(~ok, 0.0)
    dmax = d.masked_fill(~ok, -1e9).amax(1)
    dmin = d.masked_fill(~ok, 1e9).amin(1)
    spread = float((dmax - dmin).max())
    small = ((tc.abs() < 1) | ~ok).all(1)
    move_small = float(((lt - lpc).abs().masked_fill(~ok, 0.0)).amax(1)[small].max()) if small.any() else 0.0
    big = []
    for r in range(len(rows)):
        o = ok[r]
        tr, lr = tc[r][o], lpc[r][o]
        for a in range(len(tr)):
            if tr[a] >= C and lr[a] >= -C and bool((torch.cat([tr[:a], tr[a + 1:]]) <= 0).all()):
                big.append(float(lt[r][o][a].exp()))
    ok_a = spread < 1e-3 and move_small < 2 and all(x >= 0.5 for x in big)
    L.append(f"(a) the formula: largest spread of log(target / policy) - clip(t) over a decision's candidates {spread:.2e} (under 1e-3) | decisions "
             f"with every |t| < 1: {int(small.sum())}, largest move of a log-probability {move_small:.4f} (under 2) | candidates with t >= {C:g}, "
             f"policy >= e^-{C:g} and no other above 0: {len(big)}, least target {min(big) if big else float('nan'):.4f} (0.5 or more) | "
             f"{'PASS' if ok_a else 'FAIL'}")
    # (b) the sign-flip null, on the probes' own per-re-deal scores
    rng = np.random.default_rng(73)
    T2, Tc, nom2, nomc, n = 0, 0, 0.0, 0.0, 0
    for _ in range(5):                                          # five draws of the signs, pooled
        for rep in replies:
            for p in rep.get("probes") or []:
                if "cands" not in p or t_of(p["scores"]) is None:
                    continue
                for tv, df in t_null(p["scores"], rng):
                    n += 1
                    T2 += abs(tv) >= 2
                    Tc += abs(tv) >= C
                    nom2 += 2 * student.sf(2, df)
                    nomc += 2 * student.sf(C, df)
    r2, rc, e2 = T2 / max(n, 1), Tc / max(n, 1), nom2 / max(n, 1)
    ok_b = 0.5 * e2 <= r2 <= 1.5 * e2 and rc < 0.001
    L.append(f"(b) the sign-flip null: {n} candidates (5 draws of the signs): |t| >= 2 in {r2:.4f} against a nominal {e2:.4f} (within half either way) | "
             f"|t| >= {C:g} in {rc:.5f} against a nominal {nomc / max(n, 1):.2e} (under 0.001) | {'PASS' if ok_b else 'FAIL'}")
    # (c) the overfit test: the distillation loss alone, rl.train's formula, until the policy's best searched move agrees
    best0 = lt.masked_fill(~ok, -1e9).argmax(1)
    moved = best0 != lpc.masked_fill(~ok, -1e9).argmax(1)
    opt = torch.optim.Adam(model.parameters(), lr=2e-4, eps=1e-5)
    model.train()
    agree, step = 0.0, 0
    for step in range(1, 129):
        opt.zero_grad()
        pred = []
        for m in range(0, len(rows), 128):                     # one full-batch step, its gradient accumulated by chunk
            sl = slice(m, m + 128)
            lpc_g = lpc_of(True, sl)
            with torch.no_grad():
                tgt = target_of(lpc_g, sl)
            kl = (tgt.exp() * (tgt - lpc_g)).masked_fill(~ok[sl], 0.0).sum(1).sum() / len(rows)
            (20.0 * kl).backward()
            pred.append(lpc_g.detach().masked_fill(~ok[sl], -1e9).argmax(1))
        torch.nn.utils.clip_grad_norm_(model.parameters(), 0.5)
        opt.step()
        agree = float((torch.cat(pred) == best0)[moved].float().mean()) if moved.any() else 1.0
        if agree >= 0.9:
            break
    ok_c = agree >= 0.9
    L.append(f"(c) the overfit test, as first written (the target recomputed from the moving policy at every step): {int(moved.sum())} "
             f"decisions where the first target's best move is not the policy's own; agreement {agree:.4f} after {step} steps (0.90 within "
             f"128) | {'PASS' if ok_c else 'FAIL'}")
    # (c2), written 13:06 CT after (c) read FAIL (#1255): #1147 fitted fixed labels, so its repeat fits the first target held
    # fixed (rl.train recomputes the target from the policy, but makes 2 epochs a batch, not 128 steps on one buffer);
    # the same optimizer, steps, rows and 0.90 rule. Which of (c) and (c2) gates arm 3 is the auditor's call.
    model, _ = load_policy("runs/baseline/C49-sd/model_it00199.pt", "cuda")
    opt = torch.optim.Adam(model.parameters(), lr=2e-4, eps=1e-5)
    model.train()
    agree2, step2 = 0.0, 0
    for step2 in range(1, 129):
        opt.zero_grad()
        pred = []
        for m in range(0, len(rows), 128):
            sl = slice(m, m + 128)
            lpc_g = lpc_of(True, sl)
            tgt = lt[sl]                                         # the first target, fixed
            kl = (tgt.exp() * (tgt - lpc_g)).masked_fill(~ok[sl], 0.0).sum(1).sum() / len(rows)
            (20.0 * kl).backward()
            pred.append(lpc_g.detach().masked_fill(~ok[sl], -1e9).argmax(1))
        torch.nn.utils.clip_grad_norm_(model.parameters(), 0.5)
        opt.step()
        agree2 = float((torch.cat(pred) == best0)[moved].float().mean()) if moved.any() else 1.0
        if agree2 >= 0.9:
            break
    ok_c2 = agree2 >= 0.9
    L.append(f"(c2) the overfit test with #1147's fixed labels (the first target held fixed): agreement {agree2:.4f} after {step2} steps "
             f"(0.90 within 128) | {'PASS' if ok_c2 else 'FAIL'}")
    L.append(f"build step 4 with (c) as first written: {'PASS' if ok_a and ok_b and ok_c else 'FAIL'} | with (c2): "
             f"{'PASS' if ok_a and ok_b and ok_c2 else 'FAIL'} (the auditor rules which gates arm 3; the chain waits for that line)")
    for f in tmp.glob("rollout_w*.bin"):
        f.unlink()
    OUT.write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L), flush=True)


if __name__ == "__main__":
    main()

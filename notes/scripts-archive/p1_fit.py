"""P1 (notes/plan-orthogonal.csv, #1136-#1137): can the pilot fit its own full-width search labels at all?

The buffer is `rl.metagame --dump-probes` run once with C137-s28's flags (C49-sd start, --probe-p 0.25 --probe-k 64
--probe-dets 2 --probe-trainer-only): one iteration's rollout files and each worker's probes, made by the start net, with
nothing updated. The labels are rebuilt here by rl/train.py's own probe_targets and C137's keep rule (ppo_update): the
searched move with the best mean score, kept where it beats cands[0] (the pilot's top-1) by --margin and is legal at its row.
  P1a, no training: the share of probes whose cands[0] is the start net's masked top-1 at row base+k (expect >= 0.98).
  P1b: cross-entropy on the kept rows only, train set = test set, nothing else in the loss. Agreement, CE and entropy at
       the kept rows each epoch. Stops at agreement >= 0.90, a plateau (best agreement up < 0.01 in 5 epochs) or --minutes.
    .venv/Scripts/python notes/scripts/p1_fit.py runs/probe/P1-distill-fit/gen --margin 0.02 [--lr 2e-4] [--minutes 30] [--cpu]
Writes <buffer>/p1_m<margin>.json (the read) and p1_m<margin>.jsonl (per epoch).
"""
import argparse
import hashlib
import json
import sys
import time
from pathlib import Path

import numpy as np
import torch
import torch.nn.functional as F

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from rl import limits                                                          # noqa: E402
from rl.rollouts import concat, read_rollout                                   # noqa: E402
from rl.train import legal_mask, load_grown, model_inputs, probe_targets, token_net   # noqa: E402


def forward(net, inputs, tok_len, rows, offsets, ids, device, bs=256, grad=False):
    """Masked log-probabilities at `rows` (a LongTensor), in chunks of bs (one chunk when grad)."""
    out = []
    for a in range(0, len(rows), bs if not grad else len(rows)):
        j = rows[a:a + bs] if not grad else rows
        xs = [x[j] for x in inputs]
        L = int(tok_len[j].max())
        xs[:3] = [x[:, :L] for x in xs[:3]]                                     # tokens fill from the front, as ppo_update
        with torch.set_grad_enabled(grad):
            logits, _ = net(*xs)
            logits = logits.float().masked_fill(~legal_mask(j, offsets, ids, net.action_size), -1e9)
            out.append(F.log_softmax(logits, dim=-1))
    return torch.cat(out)


def stats(lp, tgt):
    ce = -lp.gather(1, tgt[:, None]).squeeze(1)
    ent = -(lp.exp() * lp).masked_fill(lp < -1e8, 0.0).sum(1)
    return {"agree": round(float((lp.argmax(1) == tgt).float().mean()), 4), "ce": round(float(ce.mean()), 4),
            "entropy": round(float(ent.mean()), 4)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("buffer")
    ap.add_argument("--margin", type=float, default=0.02)
    ap.add_argument("--lr", type=float, default=2e-4)                          # C137's --lr
    ap.add_argument("--batch", type=int, default=256)
    ap.add_argument("--minutes", type=float, default=30.0)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--cpu", action="store_true")
    ap.add_argument("--force", action="store_true", help="run P1b although P1a is under 0.98")
    ap.add_argument("--plateau-steps", type=int, default=200, help="stop when CE hasn't improved 1%% in this many steps")
    a = ap.parse_args()
    device = "cpu" if a.cpu or not torch.cuda.is_available() else "cuda"
    limits.apply(device)
    torch.manual_seed(a.seed)
    d = ROOT / a.buffer
    meta = json.loads((d / "buffer.json").read_text(encoding="utf-8"))
    rolls = [read_rollout(str(d / w["bin"])) for w in meta["workers"]]
    replies = [{"probes": w["probes"]} for w in meta["workers"]]
    batch = concat(rolls)
    T = len(batch["action"])
    pc, pq, _ = probe_targets(replies, rolls, meta["probe_k"])                  # the training path's own labels

    init = torch.load(ROOT / meta["init_from"], map_location=device, weights_only=False)
    net = token_net(init["config"], meta["info"]).to(device)
    load_grown(net, init["model"])
    assert getattr(net, "memory", "none") == "none", "a pilot with memory trains on whole trajectories; not handled here"
    inputs = [torch.from_numpy(np.ascontiguousarray(x)).to(device) for x in model_inputs(batch, "tokens")]
    kind = inputs[1]
    tok_len = ((kind > 0).long() * torch.arange(1, kind.shape[1] + 1, device=device)).amax(1)
    offsets = torch.from_numpy(batch["legal_offsets"].astype(np.int64)).to(device)
    ids = torch.from_numpy(batch["legal_ids"].astype(np.int64)).to(device)

    # P1a: every probe with cands, at its row base + k, against the start net's top-1 there
    base, prow, first = 0, [], []
    for w, ro in zip(meta["workers"], rolls):
        for p in w["probes"]:
            if p.get("cands"):
                prow.append(base + int(p["k"]))
                first.append(int(p["cands"][0]))
        base += len(ro["action"])
    assert base == T
    net.eval()
    prow_t = torch.tensor(prow, dtype=torch.long, device=device)
    lp0 = forward(net, inputs, tok_len, prow_t, offsets, ids, device)
    first_t = torch.tensor(first, dtype=torch.long, device=device)
    match = lp0.argmax(1) == first_t
    top2 = lp0.topk(2, dim=1).values                                          # log-softmax gaps are logit gaps
    tie = (top2[:, 0] - top2[:, 1]) < 1e-3                                    # auditor (A180): a near-tie float noise can flip
    n_tie, n_far = int((~match & tie).sum()), int((~match & ~tie).sum())
    p1a = {"probes": len(prow), "top1_match": round(float(match.float().mean()), 4),
           "mismatch_near_tie": n_tie, "mismatch_margin_ge_1e-3": n_far,
           "top1_match_ex_ties": round(1 - n_far / max(1, len(prow) - n_tie), 4),   # the 0.98 bar reads this
           "cands0_legal": round(float(lp0.gather(1, first_t[:, None]).squeeze(1).gt(-1e8).float().mean()), 4)}
    print("P1a", p1a, flush=True)
    if p1a["top1_match_ex_ties"] < 0.98 and not a.force:                      # the plan: P1b runs only on an aligned buffer
        (d / f"p1_m{a.margin}.json").write_text(json.dumps({"buffer": a.buffer, "transitions": T, "P1a": p1a,
                                                            "band": "P1a misaligned: index fault; P1b not run"}, indent=1), encoding="utf-8")
        print("P1a under 0.98: index fault; P1b not run (--force runs it anyway)", flush=True)
        sys.exit(4)

    # the kept rows, as ppo_update keeps them
    rows = np.flatnonzero(pc[:, 0] >= 0)
    c, q = pc[rows], pq[rows]
    qx = np.where(c >= 0, q, -1e9)
    best = qx.argmax(1)
    tgt = c[np.arange(len(rows)), best]
    keep = (qx[np.arange(len(rows)), best] - q[:, 0]) >= a.margin
    rows_t = torch.from_numpy(rows).to(device)
    lp_r = forward(net, inputs, tok_len, rows_t, offsets, ids, device)
    legal = lp_r.gather(1, torch.from_numpy(tgt).to(device)[:, None]).squeeze(1).gt(-1e8).cpu().numpy()
    illegal = int((keep & ~legal).sum())
    keep &= legal
    kr = torch.from_numpy(rows[keep]).to(device)
    kt = torch.from_numpy(tgt[keep]).to(device)
    assert len(kr) > 0, "no kept rows"
    s0 = stats(forward(net, inputs, tok_len, kr, offsets, ids, device), kt)
    head = {"buffer": a.buffer, "margin": a.margin, "lr": a.lr, "transitions": T, "probed_rows": int(len(rows)),
            "kept": int(len(kr)), "kept_illegal_dropped": illegal, "P1a": p1a, "start": s0, "device": device}
    print("kept", {k: head[k] for k in ("probed_rows", "kept", "kept_illegal_dropped")}, "start", s0, flush=True)

    # P1b: cross-entropy on the kept rows only
    net.train()
    opt = torch.optim.Adam(net.parameters(), lr=a.lr, eps=1e-5)
    log = open(d / f"p1_m{a.margin}.jsonl", "w", encoding="utf-8")
    t0, ep, steps, s = time.time(), 0, 0, s0
    best_ce, best_step = s0["ce"], 0                                          # research + auditor 11-11: the plateau counts optimizer steps
    why = "minutes"
    while time.time() - t0 < a.minutes * 60:
        ep += 1
        perm = torch.randperm(len(kr), device=device)
        for b in range(0, len(kr), a.batch):
            j = perm[b:b + a.batch]
            lp = forward(net, inputs, tok_len, kr[j], offsets, ids, device, grad=True)
            loss = -lp.gather(1, kt[j][:, None]).mean()
            opt.zero_grad(set_to_none=True)
            loss.backward()
            torch.nn.utils.clip_grad_norm_(net.parameters(), 0.5)
            opt.step()
            steps += 1
        net.eval()
        s = stats(forward(net, inputs, tok_len, kr, offsets, ids, device), kt)
        net.train()
        row = {"epoch": ep, "steps": steps, "min": round((time.time() - t0) / 60, 2), **s}
        log.write(json.dumps(row) + "\n"); log.flush()
        print(row, flush=True)
        if s["ce"] <= 0.99 * best_ce:
            best_ce, best_step = s["ce"], steps
        if s["agree"] >= 0.90:
            why = "agreement >= 0.90"; break
        if steps - best_step >= a.plateau_steps:
            why = f"plateau (CE under 1% better in {a.plateau_steps} steps)"; break
    log.close()

    # the kept rows still unfit, and whether a duplicate state in the kept rows carries another label (auditor, A180)
    net.eval()
    with torch.no_grad():
        miss = (forward(net, inputs, tok_len, kr, offsets, ids, device).argmax(1) != kt).cpu().numpy()
    off_np, ids_np, krn, ktn = batch["legal_offsets"], batch["legal_ids"], kr.cpu().numpy(), kt.cpu().numpy()
    def key(r):                                                               # the row's whole input plus its legal options
        h = hashlib.sha1()
        for x in inputs:
            h.update(x[r].cpu().numpy().tobytes())
        h.update(np.asarray(ids_np[off_np[r]:off_np[r + 1]]).tobytes())
        return h.hexdigest()
    keys = [key(int(r)) for r in krn]
    by = {}
    for i, k in enumerate(keys):
        by.setdefault(k, []).append(i)
    unfit = [{"row": int(krn[i]), "target": int(ktn[i]),
              "dup_other_label": sum(1 for o in by[keys[i]] if o != i and ktn[o] != ktn[i]),
              "dup_same_label": sum(1 for o in by[keys[i]] if o != i and ktn[o] == ktn[i])} for i in np.flatnonzero(miss)]
    band = ("plumbing fine" if s["agree"] >= 0.90 else "not yet readable (plateau)" if why.startswith("plateau")  # auditor 11-11
            else "label/index bug: find it before any search-target training" if s["agree"] < 0.50 else "between")
    out = {**head, "epochs": ep, "steps": steps, "minutes": round((time.time() - t0) / 60, 2), "end": s, "stopped": why,
           "band": band, "unfit_n": len(unfit), "unfit_with_conflicting_duplicate": sum(1 for u in unfit if u["dup_other_label"]),
           "unfit": unfit[:300]}
    (d / f"p1_m{a.margin}.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print("P1b", out["end"], out["stopped"], band, flush=True)


if __name__ == "__main__":
    main()

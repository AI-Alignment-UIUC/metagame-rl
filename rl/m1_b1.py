"""Plan row M1's build check B1 (design §M.5 step 2, §M.3, §M.10): offline advantage head, tau, R2 bar and QV's Q-head warm start on U1's stored rollouts.

  .venv/Scripts/python -m rl.m1_b1 [--device cpu|cuda]     evaluation and offline fitting only: no games, no policy training
"""
import argparse
import json
import time
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn

from rl.outcome_head import emit

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "runs/M1"
FILES = [f"runs/P21/U1/rollout_w{i}.bin" for i in range(5)]
GAMMA, LAM = 1.0, 0.95


def load_rollouts() -> dict:
    """The five stored rollouts as one dict of model inputs and per-transition arrays; trajectory ids made unique per file."""
    from rl.rollouts import read_rollout
    keys = {"tok_card": "obs.tokCard", "tok_kind": "obs.tokKind", "tok_aux": "obs.tokAux", "glob": "obs.glob", "slots": "obs.slots", "cand": "obs.cand"}
    rs = [read_rollout(str(ROOT / f)) for f in FILES]
    out = {k: np.concatenate([r[v].reshape(len(r["action"]), -1) for r in rs]) for k, v in keys.items()}
    out["n_cand"] = np.concatenate([r["obs.nCand"] for r in rs])
    for k in ("action", "value", "reward", "done"):
        out[k] = np.concatenate([r[k] for r in rs])
    out["traj"] = np.concatenate([r["traj"].astype(np.int64) + (i << 32) for i, r in enumerate(rs)])
    return out


def run_model(d: dict, device: str, bs: int = 256) -> tuple:
    """The grown network over every state in batches: flat final vectors of every legal move [sum n_cand, 256], flat policy probabilities, recomputed value."""
    from rl.m1_build import grow
    from rl.remote import TOKEN_INPUTS, trim_inputs
    m, _ = grow("runs/P21/U1/model_st3.pt", device)
    cap = {}
    m.score[0].register_forward_hook(lambda mod, inp, out: cap.update(c=inp[0]))
    X, P, V = [], [], []
    with torch.no_grad():
        for i in range(0, len(d["action"]), bs):
            raw = [torch.from_numpy(np.ascontiguousarray(d[k][i:i + bs])).to(device) for k in TOKEN_INPUTS]
            logits, value = m(*trim_inputs(raw, m))
            c, nc = cap["c"].float(), raw[6].long()
            valid = torch.arange(c.shape[1], device=device)[None, :] < nc[:, None]
            p = torch.softmax(logits[:, :c.shape[1]].float(), -1)
            X.append(c[valid].cpu())
            P.append(p[valid].cpu())
            V.append(value.float().cpu())
    return torch.cat(X), torch.cat(P), torch.cat(V).numpy()


def gae(d: dict) -> tuple:
    """GAE advantages (gamma 1, lambda 0.95, bootstrapping from the stored values, done ending a trajectory) and lambda-returns G = A + V, per transition."""
    A = np.zeros(len(d["action"]))
    for t in np.unique(d["traj"]):
        idx = np.flatnonzero(d["traj"] == t)
        last = 0.0
        for k in range(len(idx) - 1, -1, -1):
            j = idx[k]
            end = bool(d["done"][j]) or k == len(idx) - 1       # the trajectory's last stored step bootstraps from nothing
            delta = float(d["reward"][j]) + (0.0 if end else GAMMA * float(d["value"][idx[k + 1]])) - float(d["value"][j])
            last = delta + (0.0 if end else GAMMA * LAM * last)
            A[j] = last
    return A, A + d["value"].astype(np.float64)


def make_head() -> nn.Module:
    """The §M.3 head: LayerNorm(256), Linear 256-256, GELU, Linear 256-1 (66,561 parameters)."""
    return nn.Sequential(nn.LayerNorm(256), nn.Linear(256, 256), nn.GELU(), nn.Linear(256, 1))


def train(head: nn.Module, loss_fn, tr: np.ndarray, ho: np.ndarray, seed: int = 0) -> tuple:
    """Adam 1e-3, minibatches of 512 over rows tr, early stopping on the held-out loss over rows ho (patience 5, at most 100 epochs); best weights restored."""
    g = torch.Generator().manual_seed(seed)
    opt = torch.optim.Adam(head.parameters(), lr=1e-3)
    best, best_sd, bad, ep = 1e30, None, 0, 0
    for ep in range(1, 101):
        head.train()
        perm = torch.from_numpy(tr)[torch.randperm(len(tr), generator=g)]
        for i in range(0, len(perm), 512):
            opt.zero_grad()
            loss_fn(head, perm[i:i + 512].numpy()).backward()
            opt.step()
        head.eval()
        with torch.no_grad():
            h = float(loss_fn(head, ho))
        if h < best - 1e-9:
            best, best_sd, bad = h, {k: v.clone() for k, v in head.state_dict().items()}, 0
        else:
            bad += 1
            if bad >= 5:
                break
    head.load_state_dict(best_sd)
    return head.eval(), best, ep


def r2_se(y: np.ndarray, pred: np.ndarray, traj: np.ndarray, draws: int = 1000) -> tuple:
    """Held-out R2 = 1 - SSE/SST and its SE bootstrapped over trajectories (1,000 draws, seed 0)."""
    ids, inv = np.unique(traj, return_inverse=True)
    st = np.stack([np.bincount(inv, w, len(ids)) for w in (np.ones(len(y)), y, y * y, (y - pred) ** 2)], 1)
    def r2(s):
        return 1 - s[3] / (s[2] - s[1] ** 2 / s[0])
    cnt = np.random.default_rng(0).multinomial(len(ids), np.ones(len(ids)) / len(ids), size=draws)
    return r2(st.sum(0)), float(np.std([r2(c @ st) for c in cnt]))


def main(argv=None) -> None:
    """The command line (see the module's docstring)."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--device", choices=("cuda", "cpu"), default="cpu")
    a = ap.parse_args(argv)
    from rl import limits
    limits.apply(a.device)
    from rl.lab import free_ram_gb
    free = free_ram_gb()
    assert free > 7, f"free RAM {free:.1f} GB is under 7 GB"
    t0 = time.time()
    OUT.mkdir(parents=True, exist_ok=True)
    d = load_rollouts()
    n = len(d["action"])
    X, P, V = run_model(d, a.device)
    del d["tok_card"], d["tok_kind"], d["tok_aux"], d["glob"], d["slots"], d["cand"]
    vdiff = float(np.abs(V - d["value"]).max())
    A, G = gae(d)
    off = np.concatenate([[0], np.cumsum(d["n_cand"])]).astype(np.int64)
    assert (d["action"] >= 0).all() and (d["action"] < d["n_cand"]).all() and off[-1] == len(X)
    taken = torch.from_numpy(off[:-1] + d["action"])
    traj = d["traj"]
    ids = np.unique(traj)
    perm = np.random.default_rng(0).permutation(ids)
    ntr = int(0.8 * len(ids))
    is_tr = np.isin(traj, perm[:ntr])
    tr, ho = np.flatnonzero(is_tr), np.flatnonzero(~is_tr)
    At = torch.from_numpy(A).float()

    def adv_loss(h, i):
        return 0.5 * ((h(X[taken[i]]).squeeze(-1) - At[i]) ** 2).mean()

    torch.manual_seed(0)
    head, _, ep1 = train(make_head(), adv_loss, tr, ho)
    print(f"advantage head: {sum(p.numel() for p in head.parameters()):,} parameters, {ep1} epochs", flush=True)
    with torch.no_grad():
        pred = head(X[taken[ho]]).squeeze(-1).numpy()
    r2, se = r2_se(A[ho], pred, traj[ho])
    bar = r2 - 2 * se
    # tau: two heads on disjoint halves of the training trajectories; sd of A1 - A2 over every legal move at the held-out decisions
    half = np.random.default_rng(1).permutation(perm[:ntr])
    hs = []
    for k, part in enumerate((half[:ntr // 2], half[ntr // 2:])):
        torch.manual_seed(10 + k)
        hs.append(train(make_head(), adv_loss, np.flatnonzero(np.isin(traj, part)), ho, seed=10 + k)[0])
    hid = torch.from_numpy(np.concatenate([np.arange(off[i], off[i + 1]) for i in ho]))
    with torch.no_grad():
        tau = float((hs[0](X[hid]) - hs[1](X[hid])).std())
    # QV warm start: V_Q(s) = sum_a pi(a|s) Q(s, a) against the lambda-returns
    Gt = torch.from_numpy(G).float()
    cnt = torch.from_numpy(d["n_cand"]).long()
    start = torch.from_numpy(off[:-1])

    def vq_of(h, i):
        it = torch.from_numpy(i)
        c = cnt[it]
        row = torch.repeat_interleave(torch.arange(len(it)), c)
        flat = torch.repeat_interleave(start[it], c) + (torch.arange(int(c.sum())) - torch.repeat_interleave(torch.cumsum(c, 0) - c, c))
        return torch.zeros(len(it)).index_add_(0, row, P[flat] * h(X[flat]).squeeze(-1))

    def q_loss(h, i):
        return 0.5 * ((vq_of(h, i) - Gt[i]) ** 2).mean()

    torch.manual_seed(2)
    qh, _, ep3 = train(make_head(), q_loss, tr, ho)
    with torch.no_grad():
        vq = vq_of(qh, ho).numpy()
    ev = lambda p: 1 - np.var(G[ho] - p) / np.var(G[ho])
    ev_q, ev_m = float(ev(vq)), float(ev(V[ho]))
    torch.save(head.state_dict(), OUT / "b1_head.pt")
    torch.save(qh.state_dict(), OUT / "b1_qhead.pt")
    verdict = "M1 does not run as designed" if r2 <= 0.002 else "PASS" if r2 > 2 * se else "FAIL (R2 above 0.002 but not above 2 SE)"
    (OUT / "b1.json").write_text(json.dumps({"tau": tau, "bar": bar, "r2": r2, "se": se, "ev_q": ev_q, "ev_mlp": ev_m, "verdict": verdict}), encoding="utf-8")
    L = [f"B1 data: {n} transitions, {len(ids)} trajectories, {len(X)} legal-move vectors (U1 rollouts w0-w4); train {len(tr)} transitions / {ntr} trajectories, "
         f"held out {len(ho)} / {len(ids) - ntr} (seed 0)",
         f"B1 value match: largest |recomputed - stored behaviour value| {vdiff:.2e}",
         f"B1 head: {sum(p.numel() for p in head.parameters()):,} parameters, stopped at epoch {ep1}; held-out R2 on GAE advantages {r2:.4f} (SE {se:.4f}, 1,000 bootstrap "
         f"draws over {len(ids) - ntr} held-out trajectories); R2 bar {bar:.4f}",
         f"B1 tau: {tau:.4f} (sd of A1 - A2 over {len(hid)} legal moves at the held-out decisions; two heads on disjoint halves of the training trajectories)",
         f"B1 QV: held-out EV of V_Q on lambda-returns {ev_q:.4f} against U1's value MLP {ev_m:.4f}; difference {ev_q - ev_m:+.4f}; within 0.01: "
         f"{'yes' if abs(ev_q - ev_m) <= 0.01 else 'no'} (Q head stopped at epoch {ep3})",
         "B1 not measured here: the correlation with P27-style Q1 gains at shared states (the stored rollouts keep no game states to search)",
         f"B1: {verdict}"]
    emit(L, OUT / "b1.txt")
    print(f"runtime {time.time() - t0:.0f} s", flush=True)


if __name__ == "__main__":
    main()

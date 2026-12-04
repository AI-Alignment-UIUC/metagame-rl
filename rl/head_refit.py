"""Plan row P7 (A215 addendum 5): before a run's stage 2, refit the outcome head on that run's own trunk, the trunk frozen
as V4 fitted it (rl/outcome_head.py's fit, with the pilot, the games and the output as arguments), on games the run's
stage-1 pilot plays; then read the refit head on fresh held-out games against V4's gate. A new module so that no file the
training process loads changes (A215 addendum 3's condition for P4): it imports rl/outcome_head.py and copies its fit.

  .venv/Scripts/python -m rl.head_refit --refit --pilot <stage-1 checkpoint> --data runs/P7/refit/<run> --out-head <head file>
  .venv/Scripts/python -m rl.head_refit --calib --pilot <checkpoint> --head-file <head file> --name <name>
"""
import argparse
import hashlib
import json
import sys

import numpy as np
import torch

from rl.outcome_head import CLASSES, OTHER, OWN, ROOT, collect, emit, features


def fit(pilot: str, data, steps: int = 500) -> tuple:
    """V4's fit (rl/outcome_head.py fit) on one pilot's own games: 7 in 10 games train, 1 in 10 picks the L2 weight, 2 in 10
    are held out; returns the head and the printed lines with V4's gate on the held-out games."""
    from rl.gpu_matrix import load_policy
    from rl.rollouts import read_rollout
    model, _ = load_policy(pilot, "cuda")
    X, V, Y, G = [], [], [], []
    for f in sorted(data.glob("rollout-*.bin"), key=lambda p: int(p.stem.split("-")[1])):
        r = read_rollout(str(f))
        lab = json.loads((data / f"labels-{f.stem.split('-')[1]}.json").read_text(encoding="utf-8"))
        cls = np.array([[-1 if c is None else c for c in g] for g in lab["classes"]])
        traj = r["traj"].astype(np.int64)
        y = cls[traj // 2, traj % 2]
        fx, v = features(model, r, bs=512)
        keep = torch.from_numpy(y >= 0)
        X.append(fx[keep]); V.append(v[keep]); Y.append(torch.from_numpy(y)[keep])
        G.append(torch.from_numpy(np.array(lab["seeds"])[traj // 2])[keep])
    X, V, Y, G = (torch.cat(z) for z in (X, V, Y, G))
    part = torch.from_numpy(np.array([int(hashlib.sha256(str(int(g)).encode()).hexdigest(), 16) % 10 for g in G]))
    train, val, held = part < 7, part == 7, part > 7
    Xt, Yt, Xv, Yv, Xh = X[train].cuda(), Y[train].cuda(), X[val].cuda(), Y[val].cuda(), X[held].cuda()
    ce = torch.nn.functional.cross_entropy

    def solve(l2):
        head = torch.nn.Linear(256, len(CLASSES)).cuda()
        torch.nn.init.zeros_(head.weight); torch.nn.init.zeros_(head.bias)
        opt = torch.optim.LBFGS(head.parameters(), max_iter=steps, history_size=20, line_search_fn="strong_wolfe")

        def closure():
            opt.zero_grad()
            loss = ce(head(Xt), Yt) + l2 * head.weight.pow(2).sum()
            loss.backward()
            return loss
        opt.step(closure)
        with torch.no_grad():
            return head, float(ce(head(Xv), Yv))
    tried = {l2: solve(l2) for l2 in (0.0, 1e-5, 1e-4, 1e-3, 1e-2, 1e-1)}
    l2 = min(tried, key=lambda q: tried[q][1])
    head = tried[l2][0]
    with torch.no_grad():
        ph = torch.softmax(head(Xh), -1).cpu()
    L = [f"refit {pilot}: rows {len(Y)} (train {int(train.sum())}, validation {int(val.sum())}, held-out {int(held.sum())}), games {len(set(G.tolist()))} | "
         f"L2 by validation NLL -> {l2:g}"]
    ok, L2 = gate(ph, Y[held], V[held], "refit, held-out games of its own collection")
    return head.cpu(), L + L2, ok


def gate(P, Y, V, label: str) -> tuple:
    """V4's gate: per class |mean predicted - frequency| at most 0.02 and calibration error (10 bins) at most 0.03."""
    L, ok = [], True
    for c, name in enumerate(CLASSES):
        p, hit = P[:, c], (Y == c).float()
        ece = 0.0
        for b in range(10):
            m = (p >= b / 10) & (p < (b + 1) / 10 if b < 9 else p <= 1.0)
            if m.sum():
                ece += abs(float(p[m].mean() - hit[m].mean())) * float(m.float().mean())
        good = abs(float(p.mean() - hit.mean())) <= 0.02 and ece <= 0.03
        ok &= good
        L.append(f"  {label}, class {name}: frequency {float(hit.mean()):.4f} mean predicted {float(p.mean()):.4f} calibration error {ece:.4f} "
                 f"{'ok' if good else 'NOT CALIBRATED'}")
    pts, quiet = P @ torch.tensor(OWN), P[:, 1:4].sum(1) < 0.2
    corr = float(np.corrcoef(pts[quiet].numpy(), V[quiet].numpy())[0, 1]) if int(quiet.sum()) > 10 else float("nan")
    L.append(f"  {label}, points (diagnosis): own points against the trunk's scalar value where P(time ending) < 0.2: correlation {corr:.4f}")
    return ok, L


def calib(pilot: str, head_file: str, name: str, a) -> list:
    """The head in head_file on pilot's trunk, on that pilot's own fresh games, against V4's gate (rl/outcome_head.py calib,
    with the head as an argument). The rollouts are deleted once read; the labels stay."""
    from rl.gpu_matrix import load_policy
    from rl.rollouts import read_rollout
    data = ROOT / a.calib_dir / name
    if not any(data.glob("labels-*.json")):
        collect(a, pilot=pilot, data=data)
    model, _ = load_policy(pilot, "cuda")
    head = torch.nn.Linear(256, len(CLASSES))
    head.load_state_dict(torch.load(ROOT / head_file, map_location="cpu")["head"])
    head = head.cuda().eval()
    P, Y, V = [], [], []
    for f in sorted(data.glob("rollout-*.bin"), key=lambda p: int(p.stem.split("-")[1])):
        r = read_rollout(str(f))
        lab = json.loads((data / f"labels-{f.stem.split('-')[1]}.json").read_text(encoding="utf-8"))
        cls = np.array([[-1 if c is None else c for c in g] for g in lab["classes"]])
        traj = r["traj"].astype(np.int64)
        y = cls[traj // 2, traj % 2]
        fx, v = features(model, r, bs=512)
        keep = torch.from_numpy(y >= 0)
        with torch.no_grad():
            P.append(torch.softmax(head(fx[keep].cuda()), -1).cpu())
        Y.append(torch.from_numpy(y)[keep]); V.append(v[keep])
    if not P:
        return [f"calib {name}: no rollouts (already read and deleted?)"]
    P, Y, V = torch.cat(P), torch.cat(Y), torch.cat(V)
    ok, L = gate(P, Y, V, f"calib {name} ({head_file})")
    for f in data.glob("rollout-*.bin"):
        f.unlink()
    return [f"calib {name}: the head {head_file} on {pilot}'s trunk, {len(Y)} rows of fresh games"] + L + \
           [f"calib {name} gate (V4's, per class: |mean predicted - frequency| <= 0.02, calibration error <= 0.03): {'PASS' if ok else 'FAIL: flagged'}"]


def calib_value(pilot: str, name: str, a) -> list:
    """The pilot's own scalar value, the recipe's default probe leaf (the mover's points), against the points its fresh games
    realised (OWN of each labelled seat's outcome class): mean predicted and realised, a 10-bin calibration error over [-1, 1] and
    the correlation. For the record, not a gate (P7b on the probe leaf: research and the auditor, 18:08-18:09 CT 12-02). The
    rollouts are deleted once read; the labels stay."""
    from rl.gpu_matrix import load_policy
    from rl.rollouts import read_rollout
    data = ROOT / a.calib_dir / name
    if not any(data.glob("labels-*.json")):
        collect(a, pilot=pilot, data=data)
    model, _ = load_policy(pilot, "cuda")
    own = np.array(OWN)
    Vs, Rs = [], []
    for f in sorted(data.glob("rollout-*.bin"), key=lambda p: int(p.stem.split("-")[1])):
        r = read_rollout(str(f))
        lab = json.loads((data / f"labels-{f.stem.split('-')[1]}.json").read_text(encoding="utf-8"))
        cls = np.array([[-1 if c is None else c for c in g] for g in lab["classes"]])
        traj = r["traj"].astype(np.int64)
        y = cls[traj // 2, traj % 2]
        _, v = features(model, r, bs=512)
        v = np.asarray(v.cpu() if hasattr(v, "cpu") else v, dtype=np.float64).reshape(-1)
        keep = y >= 0
        Vs.append(v[keep])
        Rs.append(own[y[keep]])
    if not Vs:
        return [f"value calib {name}: no rollouts (already read and deleted?)"]
    V, R = np.concatenate(Vs), np.concatenate(Rs)
    Vc, edges = np.clip(V, -1.0, 1.0), np.linspace(-1.0, 1.0, 11)
    ece = 0.0
    for b in range(10):
        m = (Vc >= edges[b]) & ((Vc < edges[b + 1]) if b < 9 else (Vc <= edges[b + 1]))
        if m.any():
            ece += abs(float(V[m].mean() - R[m].mean())) * float(m.mean())
    for f in data.glob("rollout-*.bin"):
        f.unlink()
    return [f"value calib {name}: {pilot}'s own scalar value (the recipe's probe leaf) on {len(V)} rows of fresh games: mean predicted "
            f"{V.mean():+.4f}, mean realised {R.mean():+.4f}, calibration error (10 bins over [-1, 1]) {ece:.4f}, correlation "
            f"{float(np.corrcoef(V, R)[0, 1]):.4f} (for the record, not a gate)"]


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--refit", action="store_true")
    ap.add_argument("--calib", action="store_true")
    ap.add_argument("--value", action="store_true", help="the pilot's own scalar value against its fresh games' points (for the record)")
    ap.add_argument("--pilot", required=True)
    ap.add_argument("--data", help="--refit: the folder for the pilot's games (rollouts deleted after the fit)")
    ap.add_argument("--out-head", help="--refit: the refit head's file")
    ap.add_argument("--head-file", default="runs/V4/head.pt", help="--calib: the head read on the trunk")
    ap.add_argument("--name", default="pilot")
    ap.add_argument("--calib-dir", default="runs/P7/calib")
    ap.add_argument("--games", type=int, default=3200)
    ap.add_argument("--game-seed", type=int, default=6401)
    ap.add_argument("--workers", type=int, default=8)
    a = ap.parse_args(argv)
    if a.refit:
        data = ROOT / a.data
        if not any(data.glob("labels-*.json")):
            collect(a, pilot=a.pilot, data=data)
        head, L, ok = fit(a.pilot, data)
        torch.save({"head": head.state_dict(), "classes": CLASSES, "pilot": a.pilot, "refit": True}, ROOT / a.out_head)
        for f in data.glob("rollout-*.bin"):
            f.unlink()
        emit(L + [f"refit gate on its own held-out games: {'PASS' if ok else 'FAIL'} (the head saved to {a.out_head})"])
    if a.calib:
        emit(calib(a.pilot, a.head_file, a.name, a))
    if a.value:
        emit(calib_value(a.pilot, a.name, a))


if __name__ == "__main__":
    main()

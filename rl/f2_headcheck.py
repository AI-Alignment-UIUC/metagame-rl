"""F2's head schedule check (the auditor's A245 ruling): does a head schedule reach the gate's bar on one iteration's data? Offline, no policy training.

X-s2's latest rollouts (runs/F2/X-s2/rollout_w*.bin) are read through X-s2's checkpoint (the grown stack): each taken move's detached final vector
(the score MLP's input) and its GAE advantage (rl.m1_b1.gae). Trajectories split 90/10 as rl.f2_train does (held-out rows in no head step). A fresh head
(last layer zero, Adam) is trained with each schedule; one "unit" is one PPO update's head steps (3 epochs of minibatches of 4096 over all rows, loss summed
over train rows / 4096, as in F2Net) plus K extra epochs (minibatches of 1024 over the train rows). The same iteration's data is repeated for 4 units.

  .venv/Scripts/python -m rl.f2_headcheck [--run runs/F2/X-s2] [--units 4] [--device cpu]

Walk-forward mode (A245 note 3, the buffer): --walk CACHE_DIR. X-s2 keeps no rollouts, so this is a PROXY: F1-P-s2's kept rollouts (runs/F1/P-s2/keep,
iterations 0-47), vectors from P-s2's model_st1.pt (iterations 0-23) and model_st2.pt (24-47), i.e. staleness approximated by stage. At each iteration t
the head (carried over, not reset) takes the PPO-equivalent steps on iteration t, then K extra epochs over the buffer (train rows of iterations t-N+1..t),
and the held-out R2 is read on iteration t's held-out trajectories only. Vectors are cached in CACHE_DIR (float16).
"""
import argparse
import time
from pathlib import Path

import numpy as np
import torch

from rl.f2_b1 import KEYS
from rl.f2_train import BAR, HELD, r2_of
from rl.m1_b1 import gae, make_head

ROOT = Path(__file__).resolve().parent.parent


def load(run: Path, device: str, seed: int = 0) -> tuple:
    """(X [n, 256] taken moves' vectors, A [n] advantages, held-out mask [n]) over the run's five rollout files."""
    from rl.gpu_matrix import load_policy
    from rl.remote import TOKEN_INPUTS, trim_inputs
    from rl.rollouts import read_rollout
    m, _ = load_policy(str((run / "checkpoint.pt").relative_to(ROOT)), device)
    cap = {}
    m.score[0].register_forward_hook(lambda mod, i, o: cap.update(c=i[0]))
    X, A, tid = [], [], []
    for w in range(5):
        r = read_rollout(str(run / f"rollout_w{w}.bin"))
        n = len(r["action"])
        d = {k: r[k] for k in ("action", "traj", "done", "reward", "value")}
        d["traj"] = r["traj"].astype(np.int64)
        A.append(gae(d)[0])
        tid.append(w * 100000 + d["traj"])
        arr = {k: r[v].reshape(n, -1) for k, v in KEYS.items()}
        with torch.no_grad():
            for i in range(0, n, 256):
                raw = [torch.from_numpy(np.ascontiguousarray(arr[k][i:i + 256] if k != "n_cand" else r["obs.nCand"][i:i + 256])).to(device) for k in TOKEN_INPUTS]
                m(*trim_inputs(raw, m))
                act = torch.from_numpy(r["action"][i:i + 256].astype(np.int64)).to(device)
                X.append(cap["c"].float()[torch.arange(len(act)), act].cpu())
    A, tid = np.concatenate(A), np.concatenate(tid)
    uniq = np.unique(tid)
    ho = np.isin(tid, np.random.default_rng(seed).choice(uniq, size=max(1, round(HELD * len(uniq))), replace=False))
    return torch.cat(X), A.astype(np.float32), ho


def run_schedule(X, A, ho, lr: float, k: int, units: int, device: str, seed: int = 0) -> list:
    """Held-out R2 after each unit (and after each extra epoch of the first), the steps per unit, and the seconds the extra epochs took per unit."""
    torch.manual_seed(seed)
    head = make_head().to(device)
    with torch.no_grad():
        head[3].weight.zero_(); head[3].bias.zero_()
    opt = torch.optim.Adam(head.parameters(), lr=lr)
    Xd, y, hod = X.to(device), torch.from_numpy(A).to(device), torch.from_numpy(ho).to(device)
    tr = torch.nonzero(~hod).squeeze(1)
    T = len(y)
    r2 = lambda: r2_of(A[ho].astype(np.float64), head(Xd[hod]).squeeze(-1).detach().cpu().numpy().astype(np.float64))
    out, steps, extra_t, curve = [], 0, 0.0, []
    for u in range(1, units + 1):
        for _ in range(3):                                              # PPO's update: 3 epochs, minibatches of 4096 over all rows
            perm = torch.randperm(T, device=device)
            for i in range(0, T, 4096):
                j = perm[i:i + 4096]
                opt.zero_grad()
                (0.5 * (((head(Xd[j]).squeeze(-1) - y[j]) ** 2) * (~hod[j])).sum() / 4096).backward()
                opt.step(); steps += 1
        ppo_steps = steps - (u - 1) * 0
        t0 = time.time()
        for e in range(k):                                              # --head-epochs: minibatches of 1024 over the train rows
            perm = tr[torch.randperm(len(tr), device=device)]
            for i in range(0, len(perm), 1024):
                j = perm[i:i + 1024]
                opt.zero_grad()
                (0.5 * ((head(Xd[j]).squeeze(-1) - y[j]) ** 2).mean()).backward()
                opt.step(); steps += 1
            if u == 1:
                curve.append(r2())
        extra_t += time.time() - t0
        out.append((u, steps, r2()))
    return out, curve, extra_t / units


def extract(it: int, ckpt: str, device: str) -> dict:
    """P-s2's kept rollouts of iteration `it` read through `ckpt`: taken-move vectors (float16), GAE advantages, trajectory ids."""
    from rl.gpu_matrix import load_policy
    from rl.remote import TOKEN_INPUTS, trim_inputs
    from rl.rollouts import read_rollout
    from rl.s6_read import iteration_files
    m, _ = load_policy(ckpt, device)
    cap = {}
    m.score[0].register_forward_hook(lambda mod, i, o: cap.update(c=i[0]))
    X, A, tid = [], [], []
    for w, f in enumerate(iteration_files(it, it)[it]):
        r = read_rollout(str(f))
        n = len(r["action"])
        d = {k: r[k] for k in ("action", "traj", "done", "reward", "value")}
        d["traj"] = r["traj"].astype(np.int64)
        A.append(gae(d)[0])
        tid.append((it * 5 + w) * 100000 + d["traj"])
        arr = {k: r[v].reshape(n, -1) for k, v in KEYS.items()}
        with torch.no_grad():
            for i in range(0, n, 256):
                raw = [torch.from_numpy(np.ascontiguousarray(arr[k][i:i + 256] if k != "n_cand" else r["obs.nCand"][i:i + 256])).to(device) for k in TOKEN_INPUTS]
                m(*trim_inputs(raw, m))
                act = torch.from_numpy(r["action"][i:i + 256].astype(np.int64)).to(device)
                X.append(cap["c"].float()[torch.arange(len(act)), act].half().cpu())
    return {"X": torch.cat(X).numpy(), "A": np.concatenate(A).astype(np.float32), "tid": np.concatenate(tid)}


def walk(cache: Path, device: str, first: int = 24, last: int = 46, step: int = 2) -> None:
    """The walk-forward table over N in 1, 2, 4, 8 and K in 1, 2, 4 (lr 1e-3). Cut by the auditor (A245, messages received about 10:09-10:10 CT 12-06) to fit 30 minutes:
    the head walks from iteration first - 8 (each scored iteration has its 8 predecessors) and is scored at every step-th iteration from first to last."""
    cache.mkdir(parents=True, exist_ok=True)
    start = first - 8
    data = {}
    for it in range(start, last + 1):
        f = cache / f"it{it:02d}.npz"
        if not f.exists():
            t0 = time.time()
            np.savez(f, **extract(it, "runs/F1/P-s2/model_st1.pt" if it < 24 else "runs/F1/P-s2/model_st2.pt", device))
            print(f"extracted iteration {it} in {time.time() - t0:.0f} s", flush=True)
        z = np.load(f)
        uniq = np.unique(z["tid"])
        ho = np.isin(z["tid"], np.random.default_rng(it).choice(uniq, size=max(1, round(HELD * len(uniq))), replace=False))
        data[it] = (torch.from_numpy(z["X"]), z["A"], ho)
    print("PROXY: F1-P-s2's kept rollouts (iterations 0-47), vectors from model_st1.pt (0-23) and model_st2.pt (24-47); staleness approximated by stage; "
          f"X-s2's own data are not kept. bar {BAR:.4f}; held-out R2 at every {step}th iteration from {first} to {last} (the head walks from iteration {start})", flush=True)
    for N in (1, 2, 4, 8):
        for K in (1, 2, 4):
            torch.manual_seed(0)
            head = make_head().to(device)
            with torch.no_grad():
                head[3].weight.zero_(); head[3].bias.zero_()
            opt = torch.optim.Adam(head.parameters(), lr=1e-3)
            buf, r2s, extra = [], {}, []
            for t in range(start, last + 1):
                X, A, ho = data[t]
                Xt, y, hod = X.float().to(device), torch.from_numpy(A).to(device), torch.from_numpy(ho).to(device)
                for _ in range(3):                                      # the PPO-equivalent steps
                    perm = torch.randperm(len(y), device=device)
                    for i in range(0, len(y), 4096):
                        j = perm[i:i + 4096]
                        opt.zero_grad()
                        (0.5 * (((head(Xt[j]).squeeze(-1) - y[j]) ** 2) * (~hod[j])).sum() / 4096).backward()
                        opt.step()
                buf = (buf + [(Xt[~hod], y[~hod])])[-N:]
                t0 = time.time()
                Xb, yb = torch.cat([b[0] for b in buf]), torch.cat([b[1] for b in buf])
                for _ in range(K):
                    perm = torch.randperm(len(yb), device=device)
                    for i in range(0, len(yb), 1024):
                        j = perm[i:i + 1024]
                        opt.zero_grad()
                        (0.5 * ((head(Xb[j]).squeeze(-1) - yb[j]) ** 2).mean()).backward()
                        opt.step()
                extra.append(time.time() - t0)
                if t >= first and (t - first) % step == 0:
                    with torch.no_grad():
                        r2s[t] = r2_of(A[ho].astype(np.float64), head(Xt[hod]).squeeze(-1).cpu().numpy().astype(np.float64))
            hit = next((t for t in r2s if r2s[t] > BAR), None)
            stays = hit is not None and all(r2s[u] > BAR for u in r2s if hit < u <= hit + 4)   # the scored points in the next 4 iterations
            verdict = "PASS" if stays else ("reached, then declined" if hit is not None else "not reached")
            print(f"N {N} K {K}: first >= bar: {hit if hit is not None else 'never'}; stays 4 iterations: {stays}; max {max(r2s.values()):+.4f}; {verdict}; "
                  f"extra epochs {np.mean(extra[first - start:]):.1f} s/iteration ({device})", flush=True)
            print(f"   R2 at it {first}-{last} every {step}: " + " ".join(f"{t}:{r2s[t]:+.3f}" for t in r2s), flush=True)


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", default="runs/F2/X-s2")
    ap.add_argument("--units", type=int, default=4)
    ap.add_argument("--device", default="cpu")
    ap.add_argument("--walk", help="cache dir: the walk-forward buffer check on P-s2's rollouts (a proxy)")
    a = ap.parse_args(argv)
    torch.set_num_threads(8)
    if a.device == "cuda":                                   # a small share of the shared GPU (training runs beside it at an 80% cap)
        torch.cuda.set_per_process_memory_fraction(0.15)
    if a.walk:
        return walk(Path(a.walk), a.device)
    t0 = time.time()
    X, A, ho = load(ROOT / a.run, a.device)
    print(f"{a.run}: {len(A)} decisions, {int(ho.sum())} held out, advantage sd {A.std():.4f}; bar {BAR:.4f}; loaded in {time.time() - t0:.0f} s", flush=True)
    for lr, k in [(1e-3, 0)] + [(lr, k) for lr in (1e-3, 3e-3) for k in (4, 8, 16)]:
        rows, curve, extra = run_schedule(X, A, ho, lr, k, a.units, a.device)
        per = rows[0][1]
        hit = next((f"unit {u} ({s} steps)" for u, s, r in rows if r is not None and r > BAR), "not reached")
        print(f"lr {lr:g} K {k:2d}: steps/unit {per}; held-out R2 by unit " + ", ".join(f"{r:+.4f}" for _, _, r in rows)
              + (f"; first unit by extra epoch " + ", ".join(f"{r:+.4f}" for r in curve) if k else "")
              + f"; bar {BAR:.4f}: {hit}; extra epochs {extra:.1f} s/unit ({a.device})", flush=True)


if __name__ == "__main__":
    main()

"""Plan row F2 (design §M, build steps B2-B3): rl.f1_train's G recipe (the grown stack from scratch on the mirror, P21's recipe) plus §M's parts,
switched by flags of this module only. rl/train.py and rl/remote.py are unchanged; this module patches them at run time.

  --head            the advantage head (LayerNorm, 256-256, GELU, 256-1: 66,561 parameters; last layer zero at start, so A = 0) on each move's final
                    vector (the input of the score MLP, detached: a readout, the trunk is not trained through it), trained at every learner decision
                    outside a fixed 10% of each iteration's trajectories with 0.5 x (A_head(s, a_t) - Â_t)^2, Â the GAE advantage rl.train computes
  --explore EPS     at the learner's decisions the move is drawn from mu = (1 - EPS) pi + EPS / L (EPS: a uniform legal move). The served model returns
                    log mu as its logits, so the server samples mu and stores log mu(a); PPO's update reads the same mixture, so its ratio is
                    mu_theta(a) / mu_old(a), 1 at the iteration's start
  --steer           beta 1.0 x KL(softmax(log pi + A_head / tau) || pi) at learner decisions with 2+ legal moves, pi detached in the target, tau
                    0.0896 (B1, runs/F2/b1/result.txt): 0 while the head is silent (the auditor's A245 ruling: §M.1's form, not log mu). The term is on
                    once the gate latches: 2 consecutive iterations' held-out R2 above the bar 0.1568 - 2 x 0.0055 (each iteration's R2 printed)
  --head-lr LR      the head's Adam rate (B1's, 1e-3)
  --head-epochs K   after each PPO update, K extra head-only epochs over the update's train rows (the taken move's detached final vector and Â, cached
                    during the update), shuffled minibatches of 1024, the head's own Adam; held-out rows are in no head step (0: off, the default)
  --head-buffer N   with --head-epochs: the extra epochs run over the pooled train rows of the last N iterations (this one and up to N-1 older; 0 or 1: this
                    one only). Held-out rows of this iteration are never trained on; the held-out R2 scores this iteration's held-out trajectories only.
                    The buffer is not saved: a resumed run starts it empty
  --b2-dump PATH    at iteration 1's update (the model is no longer uniform), write the stored batch's behaviour log-probs and the model's pi (rl/f2_checks_b23.py reads it)
  --gate-head RUN K PER   print "stop ..." or "go ..." for the head gate at stage K (mean held-out R2 over its PER iterations against the bar), with
                    the gate-on count, explored share and KL; no training

Each iteration's row goes to <run>/f2.jsonl; the head and its optimizer to <run>/head.pt (resumed with the run).

  .venv/Scripts/python -m rl.f2_train --grown [--head] [--explore 0.1] [--steer] <rl.train flags: F1's recipe, --run, --matchups-file, --seed, ...>
"""
import json
import sys
from collections import deque
import time
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn

from rl import f1_train, remote, train
from rl.m1_b1 import make_head

TAU, BETA = 0.0896, 1.0                       # B1's tau (runs/F2/b1/result.txt); the design's beta
BAR = 0.1568 - 2 * 0.0055                     # B1's held-out R2 less 2 SE
HELD = 0.10                                   # the share of each iteration's trajectories left out of the head's loss
CFG = {"head": False, "explore": 0.0, "steer": False, "head_lr": 1e-3, "head_epochs": 0, "head_buffer": 0, "dump": None}
ST = {"head": None, "opt": None, "r2_prev": None, "r2_hist": [], "buf": None}   # the head, its optimizer; the last 4 iterations' held-out R2 (the rolling gate)


def mixture(logits: torch.Tensor, n_cand: torch.Tensor, eps: float) -> tuple:
    """pi over the first n_cand columns, and mu = (1 - eps) pi + eps / L (L = n_cand) as log-probabilities; -1e9 outside the legal moves.
    Returns (log pi, log mu, valid mask, L)."""
    nc = n_cand.long().clamp(min=1)
    valid = torch.arange(logits.shape[1], device=logits.device)[None, :] < nc[:, None]
    logpi = torch.log_softmax(logits.float().masked_fill(~valid, -1e9), -1)
    L = nc.float()[:, None]
    logmu = torch.log((1 - eps) * logpi.exp() + eps / L).masked_fill(~valid, -1e9) if eps > 0 else logpi
    return logpi, logmu, valid, L


def steer_target(logpi: torch.Tensor, A: torch.Tensor, n_cand: torch.Tensor, eps: float, tau: float = TAU) -> torch.Tensor:
    """softmax(log pi + A / tau) over the legal moves (pi detached): the policy target, as probabilities [B, M]. Design §M.1's form, ruled by the
    auditor (A245 note, 09:15 CT 12-06): it equals pi while the head is silent, so the KL is 0 at A = 0; the earlier log mu form pulled toward uniform
    at strength about eps with a silent head. eps is kept in the signature for the callers; the target no longer uses it."""
    _, _, valid, _ = mixture(logpi.detach(), n_cand, eps)               # log_softmax of a log-probability row is itself
    return torch.softmax((logpi.detach().float() + A.float() / tau).masked_fill(~valid, -1e9), -1)


def steer_loss(logpi: torch.Tensor, A: torch.Tensor, n_cand: torch.Tensor, eps: float, gate: bool, tau: float = TAU, beta: float = BETA) -> tuple:
    """beta x the summed KL(target || pi) over decisions with 2+ legal moves, and each row's KL (0 where under 2 moves). The loss is 0 while the
    gate is shut; the row KLs are measured either way."""
    with torch.no_grad():
        tgt = steer_target(logpi, A, n_cand, eps, tau)
    kl = (tgt * (torch.log(tgt.clamp(min=1e-30)) - logpi)).masked_fill(tgt <= 0, 0.0).sum(-1)
    kl = kl * (n_cand.long() >= 2)
    return (beta * kl.sum() if gate else torch.zeros((), device=logpi.device)), kl.detach()


class F2Net(nn.Module):
    """The learner as the server and PPO's update use it: the model's logits replaced by log mu (exploration), and in the update the head's loss
    and the KL term, each backpropagated inside forward (the head's graph is its own; the KL's shares the trunk's, so it is retained for the
    main loss's backward). The update's batch carries four extra inputs after the seven token inputs: Â, the move taken, the held-out flag
    and the row id."""

    def __init__(self, base, args=None, sink=None):
        super().__init__()
        self.base, self.args, self.sink = base, args, sink
        if not hasattr(base, "_f2_cap"):                      # the final vector of every move: the input of the score MLP
            base._f2_cap = {}
            base.score[0].register_forward_hook(lambda m, i, o: base._f2_cap.update(c=i[0]))

    def __getattr__(self, name):
        try:
            return super().__getattr__(name)
        except AttributeError:
            return getattr(super().__getattr__("base"), name)

    def forward(self, *xs):
        logits, value = self.base(*xs[:7])
        _, logmu, valid, _ = mixture(logits, xs[6], CFG["explore"])
        if len(xs) == 7:                                      # serving the workers: exploration only
            return logmu, value
        adv, act, ho, rid = xs[7:]
        dt = logits.device.type
        with torch.autocast(dt, enabled=False):
            c = self.base._f2_cap["c"].detach().float()
            A = ST["head"](c).squeeze(-1).masked_fill(~valid, 0.0)
            a_t = A.gather(1, act[:, None]).squeeze(1)
            train_rows = ho < 0.5
            loss_h = 0.5 * (((a_t - adv) ** 2) * train_rows).sum() / self.args.minibatch
            loss_h.backward()
            if self.sink.get("vec") is not None:              # the cache for --head-epochs: each train row once (rows repeat across PPO epochs)
                tr = rid[train_rows]
                self.sink["vec"][tr] = c[train_rows][torch.arange(int(train_rows.sum()), device=c.device), act[train_rows]]
                self.sink["have"][tr] = True
            held = ho > 0.5
            self.sink["pred"][rid[held].cpu().numpy()] = a_t.detach()[held].cpu().numpy()
            self.sink["head_loss"] += float(loss_h.detach())
            if CFG["steer"]:
                logpi = torch.log_softmax(logits.float().masked_fill(~valid, -1e9), -1)
                loss_k, kl = steer_loss(logpi, A.detach(), xs[6], CFG["explore"], self.sink["gate"])
                if self.sink["gate"]:
                    (loss_k / self.args.minibatch).backward(retain_graph=True)
                self.sink["kl_sum"] += float(kl.sum())
                self.sink["kl_n"] += int((xs[6].long() >= 2).sum())
        return logmu, value


class OptWrap:
    """The update's optimizer plus the head's: zero_grad and step reach both."""

    def __init__(self, opt, head_opt):
        self.opt, self.head_opt, self.steps = opt, head_opt, 0

    def zero_grad(self, set_to_none=True):
        self.opt.zero_grad(set_to_none=set_to_none)
        self.head_opt.zero_grad(set_to_none=set_to_none)

    def step(self):
        self.opt.step()
        self.head_opt.step()
        self.steps += 1


def r2_of(y: np.ndarray, p: np.ndarray, w: np.ndarray = None):
    """1 - SSE/SST around the (weighted) mean of y; None under 2 rows or a zero total."""
    w = np.ones(len(y)) if w is None else w
    if len(y) < 2 or w.sum() <= 0:
        return None
    m = (w * y).sum() / w.sum()
    sst = (w * (y - m) ** 2).sum()
    return None if sst <= 0 else float(1 - (w * (y - p) ** 2).sum() / sst)


def dump_b2(model, batch, args, device, path: str, eps: float) -> None:
    """The stored batch against the model that collected it (still unchanged: the first update's start): the stored log-probabilities, pi and
    mu of the move taken, the legal ids' match to the first n_cand columns, and the ratio PPO starts from (fp32, and in the update's bf16)."""
    from rl.remote import trim_inputs
    T = len(batch["action"])
    inp = [torch.from_numpy(np.ascontiguousarray(x)).to(device) for x in batch["inputs"]]
    act = torch.from_numpy(batch["action"].astype(np.int64)).to(device)
    cols = {k: [] for k in ("logpi_a", "logmu_a", "L", "top", "pi_top", "logmu_amp_a")}
    pi_rows, mode = [], model.training
    model.eval()
    with torch.no_grad():
        for s in range(0, T, 1024):
            xs = [x[s:s + 1024] for x in inp]
            xs = trim_inputs(xs, model)
            a = act[s:s + 1024, None]
            logits, _ = model(*xs)
            logpi, logmu, _, L = mixture(logits, xs[6], eps)
            with torch.autocast(device, dtype=torch.bfloat16, enabled=bool(args.amp) and device == "cuda"):
                lg2, _ = model(*xs)                          # the update's own precision
            _, logmu2, _, _ = mixture(lg2, xs[6], eps)
            cols["logpi_a"].append(logpi.gather(1, a).squeeze(1).cpu())
            cols["logmu_a"].append(logmu.gather(1, a).squeeze(1).cpu())
            cols["logmu_amp_a"].append(logmu2.gather(1, a).squeeze(1).cpu())
            cols["L"].append(L.squeeze(1).cpu())
            cols["top"].append(logpi.argmax(1).cpu())
            cols["pi_top"].append(logpi.max(1).values.exp().cpu())
            if s < 1024:
                pi_rows.append(torch.nn.functional.pad(logpi.exp(), (0, 64 - logpi.shape[1])).cpu())
    model.train(mode)
    off, ids = batch["legal_offsets"].astype(np.int64), batch["legal_ids"]
    nc = batch["obs.nCand"].astype(np.int64)
    ok = np.array([len(ids[off[i]:off[i + 1]]) == nc[i] and set(ids[off[i]:off[i + 1]].tolist()) == set(range(nc[i])) for i in range(T)])
    np.savez(path, stored_logp=batch["logp"], action=batch["action"], n_cand=nc, legal_ok=ok, eps=eps,
             **{k: torch.cat(v).numpy() for k, v in cols.items()}, pi_first=torch.cat(pi_rows).numpy()[:1000])
    print(f"F2: B2 dump of {T} decisions written to {path}", flush=True)


def head_epochs(X: torch.Tensor, y: torch.Tensor, k: int, wrap, bs: int = 1024) -> None:
    """K head-only epochs over the pooled train rows (taken move's detached vector X, raw Â y; held-out rows were never cached): shuffled minibatches of
    1024, the head's own Adam, 0.5 x mean squared error. Adds to wrap.steps."""
    with torch.enable_grad():
        for _ in range(k):
            perm = torch.randperm(len(X), device=X.device)
            for i in range(0, len(perm), bs):
                j = perm[i:i + bs]
                ST["opt"].zero_grad()
                (0.5 * ((ST["head"](X[j]).squeeze(-1) - y[j]) ** 2).mean()).backward()
                ST["opt"].step()
                wrap.steps += 1


def update(orig, run: Path):
    """rl.train.ppo_update with the head's loss, the KL term and the mixture's ratio: builds the head on first use, adds the four extra inputs,
    runs the update through F2Net, then reads the held-out R2 and writes the iteration's row."""
    def ppo_update(model, opt, batch, args, device):
        if not CFG["head"]:
            return orig(F2Net(model, args, None) if CFG["explore"] > 0 else model, opt, batch, args, device)
        T = len(batch["action"])
        if ST["head"] is None:
            head = make_head().to(device)
            with torch.no_grad():
                head[3].weight.zero_()
                head[3].bias.zero_()
            ST["head"], ST["opt"] = head, torch.optim.Adam(head.parameters(), lr=CFG["head_lr"])
            f = run / "head.pt"
            if f.exists():
                s = torch.load(f, map_location=device, weights_only=False)
                head.load_state_dict(s["head"])
                ST["opt"].load_state_dict(s["opt"])
                ST["r2_prev"] = s.get("r2")
                ST["r2_hist"] = list(s.get("r2_hist", []))
            print(f"F2: head {sum(p.numel() for p in head.parameters()):,} parameters, grown model + head "
                  f"{sum(p.numel() for p in model.parameters() if p.requires_grad) + sum(p.numel() for p in head.parameters()):,}"
                  f"{', resumed' if f.exists() else ', last layer zero'}", flush=True)
        ck = run / "checkpoint.pt"
        it = torch.load(ck, map_location="cpu", weights_only=False)["iteration"] + 1 if ck.exists() else 0
        rng = np.random.default_rng([args.seed, it])
        traj = batch["traj"]
        uniq = np.unique(traj)
        ho = np.isin(traj, rng.choice(uniq, size=max(1, round(HELD * len(uniq))), replace=False))
        if CFG["dump"] and it == 1:                  # iteration 0 starts from exactly uniform logits (zero-initialised outputs), where mu = pi
            dump_b2(model, batch, args, device, CFG["dump"], CFG["explore"])
        hist = [x for x in ST["r2_hist"] if x is not None]
        gate = bool(CFG["steer"] and len(hist) == 4 and float(np.mean(hist)) >= BAR)   # rolling: the mean held-out R2 of the last 4 iterations at the bar or above (the auditor, A245 note 4; no latch)
        sink = {"pred": np.full(T, np.nan, dtype=np.float32), "head_loss": 0.0, "kl_sum": 0.0, "kl_n": 0, "gate": gate}
        if CFG["head_epochs"] > 0:
            sink["vec"], sink["have"] = torch.zeros(T, 256, device=device), torch.zeros(T, dtype=torch.bool, device=device)
        adv = batch["adv"].astype(np.float32)
        batch["inputs"] = list(batch["inputs"]) + [adv, batch["action"].astype(np.int64), ho.astype(np.float32), np.arange(T, dtype=np.int64)]
        t0 = time.time()
        wrap = OptWrap(opt, ST["opt"])
        out = orig(F2Net(model, args, sink), wrap, batch, args, device)
        steps_ppo, extra_s = wrap.steps, 0.0
        if CFG["head_epochs"] > 0:                    # extra head-only epochs on the cached train rows; the held-out predictions were taken during the PPO pass,
                                                      # before these epochs, so the held-out R2 reads the head as steering uses it, on data it has not fit (#1703)
            t1 = time.time()
            if ST["buf"] is None:
                ST["buf"] = deque(maxlen=max(CFG["head_buffer"], 1))
            have = sink["have"]
            ST["buf"].append((sink["vec"][have], torch.from_numpy(adv).to(device)[have]))
            del sink["vec"], sink["have"]
            head_epochs(torch.cat([b[0] for b in ST["buf"]]), torch.cat([b[1] for b in ST["buf"]]), CFG["head_epochs"], wrap)
            extra_s = round(time.time() - t1, 1)
        buf_rows, buf_its = (sum(len(b[0]) for b in ST["buf"]), len(ST["buf"])) if ST["buf"] else (0, 0)
        y, p = adv[ho].astype(np.float64), sink["pred"][ho].astype(np.float64)
        eps = CFG["explore"]
        p_exp = np.minimum((eps / np.maximum(batch["obs.nCand"].astype(np.float64), 1)) / np.exp(batch["logp"].astype(np.float64)), 1.0) if eps > 0 \
            else np.zeros(T)
        r2 = r2_of(y, p)
        row = {"iteration": it, "head_r2": r2, "heldout_decisions": int(ho.sum()), "heldout_trajectories": int(np.unique(traj[ho]).size),
               "r2_explored": r2_of(y, p, p_exp[ho]), "r2_onpolicy": r2_of(y, p, 1 - p_exp[ho]), "explored_share": float(p_exp.mean()),
               "gate": gate, "kl": sink["kl_sum"] / max(sink["kl_n"], 1) if CFG["steer"] else None, "head_loss": sink["head_loss"],
               "head_update_s": round(time.time() - t0, 1), "head_steps_ppo": steps_ppo, "head_steps": wrap.steps, "head_extra_s": extra_s, "buf_rows": buf_rows, "buf_iterations": buf_its}
        ST["r2_prev"] = r2
        ST["r2_hist"] = (ST["r2_hist"] + [r2])[-4:]                                   # the window the next iteration's gate reads
        hist = [x for x in ST["r2_hist"] if x is not None]
        nxt = bool(CFG["steer"] and len(hist) == 4 and float(np.mean(hist)) >= BAR)
        row.update(gate_window_mean=float(np.mean(hist)) if hist else None, gate_next=nxt)
        with open(run / "f2.jsonl", "a") as f:
            f.write(json.dumps(row) + "\n")
        train.save_atomic({"head": ST["head"].state_dict(), "opt": ST["opt"].state_dict(), "r2": r2, "iteration": it,
                           "r2_hist": ST["r2_hist"]}, run / "head.pt")
        print(f"F2 it {it}: head R2 {r2 if r2 is None else round(r2, 4)} (bar {BAR:.4f}), window mean {row['gate_window_mean'] if row['gate_window_mean'] is None else round(row['gate_window_mean'], 4)}, gate {'on' if gate else 'off'} (next {'on' if nxt else 'off'}), explored share "
              f"{row['explored_share']:.4f}, KL {row['kl']}, head steps {wrap.steps} ({steps_ppo} in PPO, extra {extra_s} s), buffer {buf_rows} rows / {buf_its} iterations", flush=True)
        return out
    return ppo_update


def gate_head(run: str, k: int, per: int) -> str:
    """The head gate at stage k: the stage's mean held-out R2 and the gate-on count so far; "gate not reached" when the gate was on in under 8 of
    the first 96 iterations (the auditor, A245 note 4, written before seed 3's launch), else "go"."""
    rows = [json.loads(l) for l in open(Path(run) / "f2.jsonl").read().splitlines() if l.strip()]
    st = [r for r in rows if per * (k - 1) <= r["iteration"] < per * k]
    rs = [r["head_r2"] for r in st if r["head_r2"] is not None]
    m = float(np.mean(rs)) if rs else float("nan")
    kl = [r["kl"] for r in st if r["kl"] is not None]
    upto = [r for r in rows if r["iteration"] < per * k]
    on = sum(bool(r["gate"]) for r in upto)                                  # gate-on iterations so far (A245 note 4: under 8 of the first 96 reads "gate not reached")
    verdict = "gate not reached" if (per * k >= 96 and on < 8) else "go"
    return (f"{verdict}: gate on in {on} of the first {len(upto)} iterations; head R2 over stage {k} {m:.4f} ({len(rs)} iterations) against the bar {BAR:.4f}; gate on in "
            f"{sum(bool(r['gate']) for r in st)} of {len(st)}; explored share {np.mean([r['explored_share'] for r in st]):.4f}; "
            f"KL {np.mean(kl) if kl else float('nan'):.4f}")


def main(argv=None) -> None:
    """Strip this module's flags, patch rl.train and rl.remote as asked, and run rl.f1_train."""
    argv = list(sys.argv[1:] if argv is None else argv)
    if "--gate-head" in argv:
        i = argv.index("--gate-head")
        print(gate_head(argv[i + 1], int(argv[i + 2]), int(argv[i + 3])))
        return
    for flag in ("--head", "--steer"):
        CFG[flag[2:]] = flag in argv
        argv = [x for x in argv if x != flag]
    for flag, key, kind in (("--explore", "explore", float), ("--head-lr", "head_lr", float), ("--head-epochs", "head_epochs", int), ("--head-buffer", "head_buffer", int), ("--b2-dump", "dump", str)):
        if flag in argv:
            i = argv.index(flag)
            CFG[key] = kind(argv[i + 1])
            del argv[i:i + 2]
    assert CFG["head"] or not CFG["steer"], "--steer needs --head"
    run = train.ROOT / argv[argv.index("--run") + 1]
    train.ppo_update = update(train.ppo_update, run)
    orig_collect = remote.RemotePool.collect

    def collect(self, msgs, models, device):
        """The learner's slot served as F2Net: the mixture's log-probabilities as its logits, so the server samples mu and stores log mu(a)."""
        m0 = models.get(0)
        if CFG["explore"] > 0 and m0 is not None and any(m.get("cmd") == "collect" for m in msgs):
            models = {**models, 0: F2Net(m0)}
        return orig_collect(self, msgs, models, device)
    remote.RemotePool.collect = collect
    print(f"F2: head {'on' if CFG['head'] else 'off'}, explore {CFG['explore']}, steer {'on' if CFG['steer'] else 'off'} (tau {TAU}, beta {BETA}, "
          f"bar {BAR:.4f}), on rl.f1_train", flush=True)
    f1_train.main(argv)


if __name__ == "__main__":
    main()

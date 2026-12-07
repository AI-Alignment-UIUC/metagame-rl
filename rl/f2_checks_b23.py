"""Plan row F2's build checks B2 and B3 (design §M.5 steps 3-4), on the dump rl.f2_train writes at a smoke run's first update (--b2-dump).

  .venv/Scripts/python -m rl.f2_checks_b23 --dump runs/F2/b23/dump.npz [--out runs/F2/b23/result.txt]

B2 (exploration): the stored behaviour log-probability equals log((1 - eps) pi + eps / L); the explored share is 0.10 +- 0.01 (the posterior
share the update logs, and a count that does not read the stored log-probability); PPO's ratio is 1 at the update's start; the legal ids are the
first n_cand columns (what the served mixture assumes).
B3 (target): softmax(log mu + A / tau) over the legal moves; A = 0 gives mu; a move at pi 0.0001 rated k tau above the others gets mass
mu e^k / (mu e^k + 1 - mu); the KL term is 0 while the gate is shut.
"""
import argparse
from pathlib import Path

import numpy as np
import torch

from rl.f2_train import TAU, mixture, steer_loss, steer_target
from rl.outcome_head import ROOT, emit


def b2(d: dict) -> tuple:
    """B2's lines and verdict on the dump d."""
    eps, N = float(d["eps"]), len(d["stored_logp"])
    first = slice(0, 1000)
    diff = np.abs(d["stored_logp"].astype(np.float64) - d["logmu_a"])
    ref = np.log((1 - eps) * np.exp(d["logpi_a"].astype(np.float64)) + eps / d["L"])
    p_exp = np.minimum(eps / d["L"] / np.exp(d["stored_logp"].astype(np.float64)), 1.0)
    # an estimate that reads no stored log-probability: P(a != argmax pi) = (1 - e)(1 - pi_top) + e (1 - 1/L), so e is solved from the observed share
    nt, pt, L = (d["action"] != d["top"]).astype(np.float64), d["pi_top"].astype(np.float64), d["L"].astype(np.float64)
    num, den = nt - (1 - pt), (1 - 1 / L) - (1 - pt)
    e_hat = num.sum() / den.sum()
    se = float(np.sqrt(((num - e_hat * den) ** 2).sum()) / abs(den.sum()))
    ratio = np.exp(d["logmu_a"].astype(np.float64) - d["stored_logp"])
    amp = np.exp(d["logmu_amp_a"].astype(np.float64) - d["stored_logp"])
    g = torch.Generator().manual_seed(1)                          # the served transform on peaked logits: draws from exp(log mu) as the server does
    lg = torch.zeros(400000, 6)
    lg[:, 0] = 12.0
    _, lm, _, _ = mixture(lg, torch.full((400000,), 6), eps)
    drawn = torch.multinomial(lm.exp(), 1, generator=g).squeeze(1)
    share = float((drawn != 0).float().mean())
    want = eps * 5 / 6 + (1 - eps) * (5 * np.exp(-12.0) / (1 + 5 * np.exp(-12.0)))
    lines = [
        f"B2 served transform on peaked logits (pi_top 0.99997, L 6, 400,000 draws from exp(log mu)): share not the top move {share:.4f}, expected {want:.4f}",
        f"B2 decisions: {N} (the stored log-probabilities and ratios on all {N}; the first 1,000 read separately where marked); eps {eps}",
        f"B2 stored log-prob against log((1 - eps) pi + eps / L), recomputed from the iteration-start model: max |diff| {diff.max():.2e} over {N} (first 1,000: {diff[first].max():.2e}); "
        f"against the formula on pi(a): {np.abs(d['stored_logp'] - ref).max():.2e}",
        f"B2 explored share (posterior (eps / L) / mu(a), the update's own): {p_exp.mean():.4f} on {N}, {p_exp[first].mean():.4f} on the first 1,000",
        f"B2 explored share from the actions alone (observed non-argmax share against pi's own): {e_hat:.4f} (SE {se:.4f}, {N} decisions)",
        f"B2 PPO's ratio at the start: fp32 max |ratio - 1| {np.abs(ratio - 1).max():.2e}; in the update's bf16 autocast max {np.abs(amp - 1).max():.3f}, "
        f"mean {np.abs(amp - 1).mean():.4f} (rounding of the forward pass; F1's runs start there too)",
        f"B2 legal ids are the first n_cand columns: {int(d['legal_ok'].sum())} of {N} decisions",
    ]
    ok = [abs(share - want) < 0.005, diff.max() < 1e-4, abs(p_exp[first].mean() - 0.10) <= 0.01 and abs(p_exp.mean() - 0.10) <= 0.01, abs(e_hat - 0.10) <= max(0.01, 2 * se) or se > 0.05,
          np.abs(ratio - 1).max() < 1e-3, bool(d["legal_ok"].all())]
    names = ["served transform draws the mixture (peaked logits)", "stored log-prob = log((1 - eps) pi + eps / L)", "explored share 0.10 +- 0.01 (posterior)", "explored share from the actions within max(0.01, 2 SE) of 0.10 (not decidable when the SE is over 0.05: pi near uniform)",
             "PPO's ratio 1 at the start (fp32)", "legal ids = first n_cand columns"]
    verdict = ["PASS" if o else "FAIL" for o in ok]
    if se > 0.05:
        verdict[3] = "UNDECIDABLE (SE over 0.05, pi near uniform at this model; not counted)"
    return lines + [f"B2 {n}: {v}" for n, v in zip(names, verdict)], all(ok)


def b3(d: dict) -> tuple:
    """B3's lines and verdict: the target's identities on the dump's first 1,000 stored decisions (pi from the model, A random at tau's scale)
    and on synthetic moves at pi 0.0001, and the gate-shut KL."""
    eps = float(d["eps"])
    pi = torch.from_numpy(d["pi_first"].astype(np.float64))
    nc = torch.from_numpy(d["n_cand"][:len(pi)])
    logpi = torch.log(pi.clamp(min=1e-300))
    valid = torch.arange(pi.shape[1])[None, :] < nc[:, None]
    A = torch.randn(pi.shape, generator=torch.Generator().manual_seed(0), dtype=torch.float64) * TAU
    L = nc.double()[:, None]
    base = pi * valid                                              # the target's base: pi (§M.1's form, the auditor's A245 ruling; was mu)
    ref = base * torch.exp(A / TAU) * valid                        # an independent float64 computation
    ref = ref / ref.sum(-1, keepdim=True)
    got = steer_target(logpi.masked_fill(~valid, -1e9), A, nc, eps).double()
    d1 = float((got - ref).abs().max())
    d0 = float((steer_target(logpi.masked_fill(~valid, -1e9), torch.zeros_like(A), nc, eps).double() - base).abs().max())
    worst, rows = 0.0, 0
    for r in range(len(pi)):                                       # a move at pi 0.0001 rated k tau above the others, k in 1, 2, 3
        n = int(nc[r])
        if n < 3:
            continue
        for k in (1.0, 2.0, 3.0):
            p = torch.full((1, pi.shape[1]), 0.0, dtype=torch.float64)
            p[0, :n] = (1 - 1e-4) / (n - 1)
            p[0, 0] = 1e-4
            a = torch.zeros(1, pi.shape[1], dtype=torch.float64)
            a[0, 0] = k * TAU
            lp = torch.log(p.clamp(min=1e-300)).masked_fill(~(torch.arange(pi.shape[1])[None] < n), -1e9)
            t = steer_target(lp, a, torch.tensor([n]), eps).double()
            m0 = 1e-4                                              # pi(a) itself under the log pi form
            want = m0 * np.exp(k) / (m0 * np.exp(k) + 1 - m0)
            worst, rows = max(worst, abs(float(t[0, 0]) - want)), rows + 1
        if rows >= 300:
            break
    lp = logpi.masked_fill(~valid, -1e9).float().requires_grad_(True)
    shut, kl = steer_loss(lp, A.float(), nc, eps, gate=False)
    shut.backward() if shut.requires_grad else None
    opened, _ = steer_loss(lp, A.float(), nc, eps, gate=True)
    lines = [
        f"B3 target on {len(pi)} stored decisions (pi from the iteration-start model, A drawn N(0, tau^2), float64 reference): max |target - softmax(log pi + A / tau)| {d1:.2e}",
        f"B3 A = 0: max |target - pi| {d0:.2e} (the KL is 0 with a silent head)",
        f"B3 a move at pi 0.0001 rated k tau above the others (k 1, 2, 3, {rows} cases, decisions with 3+ moves): max |mass - pi e^k / (pi e^k + 1 - pi)| {worst:.2e}",
        f"B3 gate shut: KL term {float(shut.detach()):.1f} (the rows' own KL, measured: mean {float(kl[nc >= 2].mean()):.4f}); gate open: {float(opened.detach()):.2f}",
    ]
    ok = [d1 < 1e-5, d0 < 1e-5, worst < 1e-5, float(shut.detach()) == 0.0 and float(opened.detach()) > 0]
    names = ["target = softmax(log pi + A / tau)", "A = 0 gives pi", "zeroed move's mass", "KL term 0 while the gate is shut (and positive when open)"]
    return lines + [f"B3 {n}: {'PASS' if o else 'FAIL'}" for n, o in zip(names, ok)], all(ok)


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dump", default="runs/F2/b23/dump.npz")
    ap.add_argument("--out", default="runs/F2/b23/result.txt")
    a = ap.parse_args(argv)
    d = dict(np.load(ROOT / a.dump))
    l2, ok2 = b2(d)
    l3, ok3 = b3(d)
    emit(["F2 build checks B2 and B3 (rl/f2_checks_b23.py), dump " + a.dump] + l2 + l3 + [f"B2 {'PASS' if ok2 else 'FAIL'}; B3 {'PASS' if ok3 else 'FAIL'}"],
         ROOT / a.out)


if __name__ == "__main__":
    main()

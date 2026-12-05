"""Plan row L0 (evaluation only; the stage-0 gate of L1 and L2): does the human-free line collapse on Trainer plays as it trains?

P27's code and search unchanged (rl/p27_bench.py run: k 64, every legal option, 4 CRN re-deals, horizon 1, the default leaf) at about 300
Trainer-legal main-phase decisions a checkpoint (coin 0.002 over the 8 bodies; P27 kept about 1,000 at 0.0064), at the lists' seat of each
checkpoint's own untimed greedy games of V7's lists' level-0 deals, deal seed 9401. Checkpoints in the auditor's order: U1's stage 3, V-free's
final, then V-free at iterations 24, 49 and 74. U1's leaf is valid zero-sum untimed; V-free's carries the deck-out-win-0 offset toward stalling
(#1532), so its searched-best is read with that caveat.

  .venv/Scripts/python -m rl.l0_bench --run --ckpt U1-st3 [--workers 4 --limit-bodies 1 --out-dir runs/L0/smoke --deadline EPOCH]
  .venv/Scripts/python -m rl.l0_bench --read [--out-dir runs/L0/smoke]       the readout and the band (<out-dir>/result.txt)
"""
import argparse
import json
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np

from rl.outcome_head import emit
from rl.p23_bench import PILOTS
from rl.p27_bench import bare, features
from rl import p27_bench

ROOT = Path(__file__).resolve().parent.parent
L0 = ROOT / "runs/L0"
CKPTS = {"U1-st3": "runs/P21/U1/model_st3.pt", "Vfree-final": "runs/P17/Vfree/checkpoint.pt", "Vfree-it24": "runs/P17/Vfree/model_it00024.pt",
         "Vfree-it49": "runs/P17/Vfree/model_it00049.pt", "Vfree-it74": "runs/P17/Vfree/model_it00074.pt"}
P_COIN = 0.002
CARDS = ("Bill", "PlusPower", "Computer Search", "Gust of Wind", "Scoop Up")
BOOT = 1000


def run(a) -> int:
    """One checkpoint through P27's run (deal seed 1 = 9401), into <out-dir>/<ckpt>/s1.json; a deadline is checked between checkpoints by
    the chain, and between bodies here through GPU-PAUSE as in P27."""
    PILOTS.update(CKPTS)                                 # the shared pilot table: P27's run loads PILOTS[a.pilot]
    ns = SimpleNamespace(pilot=a.ckpt, seed=1, workers=a.workers, limit_bodies=a.limit_bodies, out_dir=a.out_dir or "runs/L0", device=a.device,
                         p=a.p, batch=a.batch)
    return p27_bench.run(ns)


def stats(c: dict) -> dict:
    """One checkpoint's measures over its searched decisions, with bootstrap intervals over games for the median."""
    D = [(d, features(d)) for d in c["decisions"]]
    D = [(d, m) for d, m in D if m]
    tr = [(d, m) for d, m in D if m["tr_best"]]
    out = {"n": len(D), "tr_share": len(tr) / len(D) if D else np.nan}
    if not tr:
        return out
    pib = np.array([m["pi_best"] for _, m in tr], float)
    games = np.array([d["seed"] for d, _ in tr])
    ug = np.unique(games)
    idx = {g: np.where(games == g)[0] for g in ug}
    rng = np.random.default_rng(0)
    meds = [np.nanmedian(pib[np.concatenate([idx[g] for g in rng.choice(ug, len(ug))])]) for _ in range(BOOT)]
    trmass = lambda d: sum(p for k, p in zip(d["keys"], d["pi"]) if k.startswith("trainer|") and p is not None)
    a = [trmass(d) for d, m in D if m["tr_best"]]
    b = [trmass(d) for d, m in D if not m["tr_best"]]
    ent = [-sum(p * np.log(p) for p in d["pi"] if p) for d, _ in D]
    out.update(med=float(np.nanmedian(pib)), lo=float(np.percentile(meds, 2.5)), hi=float(np.percentile(meds, 97.5)), under10=float(np.mean(pib < 0.10)),
               ntr=len(tr), games=len(ug), sel=(np.mean(a) / np.mean(b)) if b and np.mean(b) > 0 else np.nan, sel_a=np.mean(a), sel_b=np.mean(b) if b else np.nan,
               ent=float(np.mean(ent)))
    for card in CARDS:
        v = [sum(p for k, p in zip(d["keys"], d["pi"]) if k.startswith("trainer|") and bare(k) == card and p is not None)
             for d, _ in D if any(k.startswith("trainer|") and bare(k) == card for k in d["keys"])]
        out[card] = (float(np.mean(v)), len(v)) if v else (np.nan, 0)
    return out


def read(folder: Path = None) -> list:
    """The readout per checkpoint and the L0 band."""
    f = folder or L0
    L = ["L0: P27's measure (k 64, 4 CRN re-deals, horizon 1, default leaf) at about 300 Trainer-legal decisions a checkpoint, the lists' seat of its "
         "own untimed greedy games of V7's lists' level-0 deals (deal seed 9401); the median is the policy's mass on the searched-best Trainer play "
         "(95% interval by bootstrap over games); selectivity = mean Trainer mass where the searched-best is a Trainer over where it is not; "
         "V-free's leaf carries the deck-out-win-0 offset (#1532). Beside: P27's V-free final 0.1557 at deal seed 9401"]
    S = {}
    for ck in CKPTS:
        p = f / ck / "s1.json"
        if not p.exists():
            L.append(f"{ck}: not run")
            continue
        c = json.loads(p.read_text(encoding="utf-8"))
        st, m = c["stats"], stats(c)
        S[ck] = m
        L.append(f"{ck}: bodies {len(c['done'])}, games {len(c['games'])} (errors {sum(g['error'] for g in c['games'])}), searched {m['n']}, lines "
                 f"{st['lines']} (errors {st['lineErrors']}, capped {st['capped']}), {c['seconds']:.0f} s")
        if "med" not in m:
            L.append(f"{ck}: no searched-best Trainer decisions")
            continue
        L.append(f"{ck}: searched-best is a Trainer at {m['tr_share']:.4f} ({m['ntr']} decisions, {m['games']} games); median mass on it {m['med']:.4f} "
                 f"(95% {m['lo']:.4f} to {m['hi']:.4f}), under 0.10 {m['under10']:.4f} | selectivity {m['sel']:.3f} ({m['sel_a']:.4f} over {m['sel_b']:.4f}) | "
                 f"mean entropy at Trainer-legal decisions {m['ent']:.3f} | mass by card where legal: "
                 + "; ".join(f"{k} {m[k][0]:.4f} ({m[k][1]})" for k in CARDS))
    side = lambda ck: None if ck not in S or "med" not in S[ck] else "below" if S[ck]["hi"] < 0.05 else "above" if S[ck]["lo"] >= 0.05 else "straddles"
    sides = {ck: side(ck) for ck in CKPTS}
    L.append("L0 sides of 0.05 (95% interval): " + ", ".join(f"{k} {v}" for k, v in sides.items()))
    if any(v is None for v in sides.values()):
        L.append("L0 band: not every checkpoint read, no claim")
    elif sides["U1-st3"] == "below" or (sides["Vfree-it24"] == "above" and any(sides[k] == "below" for k in ("Vfree-it49", "Vfree-it74", "Vfree-final"))):
        L.append("L0 band: R-collapses" + (" (U1 alone: the collapse came with P21's payoff; L1/L2 start from U1's start)" if sides["U1-st3"] == "below"
                 and all(sides[k] == "above" for k in CKPTS if k.startswith("Vfree")) else ""))
    elif all(v == "above" for v in sides.values()):
        L.append("L0 band: R-alive")
    else:
        L.append("L0 band: between, no claim (L1 and L2 wait, taken by default, row 115)")
    return L


def main(argv=None) -> None:
    """The command line (see the module's docstring)."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", action="store_true")
    ap.add_argument("--ckpt", choices=tuple(CKPTS), default="U1-st3")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--device", choices=("cuda", "cpu"), default="cuda")
    ap.add_argument("--limit-bodies", type=int, default=0)
    ap.add_argument("--out-dir")
    ap.add_argument("--p", type=float, default=P_COIN)
    ap.add_argument("--batch", type=int, default=8, help="decisions searched together (GPU memory; P27 used 32)")
    ap.add_argument("--read", action="store_true")
    a = ap.parse_args(argv)
    if a.run:
        sys.exit(run(a))
    if a.read:
        d = ROOT / a.out_dir if a.out_dir else L0
        emit(read(d), d / "result.txt")


if __name__ == "__main__":
    main()

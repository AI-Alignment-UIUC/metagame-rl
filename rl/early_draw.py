"""Plan row D2 (A214; evaluation only, no new game): does the shuffle work as a natural experiment for per-card credit?
The games are D6's stored base-deck games (loop deck 74 against D0's field less deck 74, C49-sd greedy, clock 20-45): in
every block the base deck plays one game, and its shuffle is recovered from the game's seed by replaying the setup with
no network (env/tools/redeal.js, which checks that the Prizes come off the recovered order). A card's early-draw effect
is the coefficient of its copies among the first 20 cards of that order (the opening hand, any mulligan draws, the
Prizes and the first draws) in a regression of the game's result (1 / 0.5 / 0) with a fixed effect per field deck and
seat; the shuffle randomizes positions, so the effect is causal for this deck and judge. Prices are known up to one
constant (20 cards are always early), fixed as D6's are: zero mean over the deck's 60 cards. The reference is D6's
out-prices of the same card names (r 1 and r 10 at both seeds, pooled by inverse variance); the band reads the rank
correlation's bootstrap interval over games, printed beside the reference's own ceiling (its seed 1 against seed 2).

  .venv/Scripts/python -m rl.early_draw --redeal          (the first 20 cards of every base-deck game, runs/D2/early.json)
  .venv/Scripts/python -m rl.early_draw --read            (the fit, the reference, rho and the band)
"""
import argparse
import json
import math
import subprocess
import time
from pathlib import Path

import numpy as np

from rl.outcome_head import emit
from rl.price_bench import fit
from rl.price_clock import CLOCKS  # noqa: F401  (only to fail early if D6b's module moved)

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "runs" / "D2"
CELLS = [f"runs/D6/r{r}-s{s}.json" for r in (1, 5, 10) for s in (1, 2)]
REF = [("r1-s1", 1), ("r1-s2", 2), ("r10-s1", 1), ("r10-s2", 2)]   # the reference's cells and their deal seed
EARLY, BOOT, PROCS = 20, 1000, 8


def games() -> tuple:
    """Every stored base-deck game: (deckA index, deckB index, seed, base seat), its field deck, its result, its cell."""
    spec = json.loads((ROOT / "runs/D6/spec.json").read_text(encoding="utf-8"))
    F = len(spec["field"])
    decks = [f["cards"] for f in spec["field"]] + [spec["base"]]
    jobs, meta = [], []
    for c in CELLS:
        cell = json.loads((ROOT / c).read_text(encoding="utf-8"))
        assert cell["complete"] and cell["spec"] == "runs/D6/spec.json"
        for b, y in enumerate(cell["y"]):
            if y[0] is None:
                continue
            f, seat, seed = b % F, 1 + (b // F) % 2, cell["game_seed"] * 1000003 + b   # rl/price_bench.py's block layout
            jobs.append([F, f, seed, 1] if seat == 1 else [f, F, seed, 2])
            meta.append({"f": f, "seat": seat, "y": y[0], "cell": Path(c).stem})
    return spec, decks, jobs, meta


def redeal() -> None:
    spec, decks, jobs, meta = games()
    OUT.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    parts = np.array_split(np.arange(len(jobs)), PROCS)
    procs = []
    for k, idx in enumerate(parts):
        (OUT / f"jobs-{k}.json").write_text(json.dumps({"decks": decks, "jobs": [jobs[i] for i in idx]}), encoding="utf-8")
        procs.append(subprocess.Popen(["node", "env/tools/redeal.js", str(OUT / f"jobs-{k}.json"), str(OUT / f"out-{k}.json"), str(EARLY), "--check"],
                                      cwd=ROOT, stdout=subprocess.PIPE, text=True))
    logs = [p.communicate()[0].strip() for p in procs]
    orders, bad = [], 0
    for k in range(PROCS):
        o = json.loads((OUT / f"out-{k}.json").read_text(encoding="utf-8"))
        orders += o["orders"]
        bad += o["bad"]
        (OUT / f"jobs-{k}.json").unlink()
        (OUT / f"out-{k}.json").unlink()
    assert len(orders) == len(meta)
    (OUT / "early.json").write_text(json.dumps({"early": EARLY, "games": [{**m, "first": o} for m, o in zip(meta, orders)]}), encoding="utf-8")
    print(f"redeal: {len(orders)} base-deck games from {len(CELLS)} cells in {time.time() - t0:.0f} s; {bad} failed the Prize check; {' | '.join(logs)}")


def spearman(a, b) -> float:
    ra, rb = np.argsort(np.argsort(a)), np.argsort(np.argsort(b))
    return float(np.corrcoef(ra, rb)[0, 1])


def early_fit(G: list, names: list, n: np.ndarray, w: np.ndarray = None) -> tuple:
    """The early-draw effects (gauge: zero mean over the 60 cards) and their HC1 SEs, with a fixed effect per field deck
    and seat. w: bootstrap weights (counts) per game, or None."""
    X = np.array([[g["first"].count(c) for c in names] for g in G], float)
    y = np.array([g["y"] for g in G], float)
    cell = np.array([g["f"] * 2 + g["seat"] - 1 for g in G])
    return _solve(X, y, cell, n, w)


def _solve(X, y, cell, n, w=None):
    w = np.ones(len(y)) if w is None else w
    Xd, yd = X.copy(), y.copy()
    for c in np.unique(cell):                            # the fixed effect: weighted demeaning within each field deck and seat
        m = cell == c
        sw = w[m].sum()
        if sw > 0:
            Xd[m] -= (w[m, None] * X[m]).sum(0) / sw
            yd[m] -= (w[m] * y[m]).sum() / sw
    N = np.linalg.svd(n[None, :].astype(float))[2][1:].T    # parameters with sum_j n_j d_j = 0
    Z = Xd @ N
    A = np.linalg.pinv((Z * w[:, None]).T @ Z)
    phi = A @ ((Z * w[:, None]).T @ yd)
    e = yd - Z @ phi
    S = (Z * (w * e)[:, None])
    k = len(y) - Z.shape[1] - len(np.unique(cell))
    V = N @ (A @ (S.T @ S) @ A * len(y) / max(k, 1)) @ N.T
    return N @ phi, np.sqrt(np.diag(V)), X, y, cell


def reference(spec: dict, names: list) -> tuple:
    """D6's out-prices of the deck's card names: pooled over the four cells, and per deal seed (for the ceiling)."""
    est = {}
    for stem, s in REF:
        cell = json.loads((ROOT / f"runs/D6/{stem}.json").read_text(encoding="utf-8"))
        F = fit(spec, [cell])
        K = F["K"]
        se = np.sqrt(np.diag(F["V"]))
        est[stem] = (np.array([F["theta"][K + F["names"].index(c)] for c in names]), np.array([se[K + F["names"].index(c)] for c in names]), s)

    def pool(keys):
        wts = np.array([1 / est[k][1] ** 2 for k in keys])
        m = np.array([est[k][0] for k in keys])
        return (wts * m).sum(0) / wts.sum(0), 1 / np.sqrt(wts.sum(0))

    allk = [k for k, _ in REF]
    return pool(allk), pool([k for k, s in REF if s == 1]), pool([k for k, s in REF if s == 2])


def read(only: list = None) -> list:
    """only: the D6 cells whose base games to use (None: all six). A check of independence: the r 5 cells share no game
    or deal with the reference's cells (r 1, r 10), whose base games also enter D6's block means."""
    spec = json.loads((ROOT / "runs/D6/spec.json").read_text(encoding="utf-8"))
    D = json.loads((OUT / "early.json").read_text(encoding="utf-8"))
    G = [g for g in D["games"] if only is None or g["cell"] in only]
    names = sorted(set(spec["base"]))
    n = np.array([spec["base"].count(c) for c in names])
    d, dse, X, y, cell = early_fit(G, names, n)
    (ref, ref_se), (r1, _), (r2, _) = reference(spec, names)
    rho = spearman(d, ref)
    ceiling = spearman(r1, r2)
    rng = np.random.default_rng(0)
    boot = []
    for _ in range(BOOT):
        wts = rng.multinomial(len(y), np.full(len(y), 1 / len(y))).astype(float)
        boot.append(spearman(_solve(X, y, cell, n, wts)[0], ref))
    lo, hi = np.percentile(boot, [2.5, 97.5])
    band = ("EFFECT: rho's interval lies above 0.4, use the early-draw effect as the builder's per-card signal" if lo > 0.4 else
            "NULL: rho's interval lies below 0.3" if hi < 0.3 else "underpowered: the interval spans 0.3-0.4 (add cards or games; no claim)")
    L = [f"D2: {len(G)} base-deck games of loop deck 74 from D6's cells {' '.join(sorted({g['cell'] for g in G}))}, re-dealt from their seeds (the Prize check is in the re-deal's log); early = the first {D['early']} cards "
         f"of the recovered order; a fixed effect per field deck and seat; {len(names)} card names in the deck: fewer than 30, so the bands are read as written (A214)"]
    order = np.argsort(-ref)
    L.append("per card, copies: early-draw effect (SE) | D6's out-price, pooled (SE): " + "; ".join(
        f"{names[i]} x{n[i]}: {d[i]:+.4f} ({dse[i]:.4f}) | {ref[i]:+.4f} ({ref_se[i]:.4f})" for i in order))
    L.append(f"rank correlation of the early-draw effects with D6's out-prices over {len(names)} cards: rho {rho:+.3f}, bootstrap 95% interval over games {lo:+.3f} to {hi:+.3f} "
             f"({BOOT} resamples) | the reference's ceiling (its seed 1 against seed 2): {ceiling:+.3f} | Pearson {np.corrcoef(d, ref)[0, 1]:+.3f}")
    L.append(f"D2 band: {band}")
    return L


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--redeal", action="store_true")
    ap.add_argument("--read", action="store_true")
    ap.add_argument("--only", nargs="+", help="the D6 cells whose base games to use (default all six)")
    a = ap.parse_args(argv)
    if a.redeal:
        redeal()
    if a.read:
        emit(read(a.only))


if __name__ == "__main__":
    main()

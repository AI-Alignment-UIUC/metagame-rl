"""Plan row T1 (design section T; approved with two changes, A214 addendum 2; evaluation only): does removing the luck of
the draw cut a card price's SE at equal compute? This module holds the row's covariate arm, which needs no game and no
forward pass: D6's fit on its r 10 cells (the first 3,750 blocks, 30,000 games, at each deal seed) with, as covariates,
each card name's copies among the first 20 cards of that game's own setup order (env/tools/redeal.js, which checks each
order against its Prizes), centred on 20 x copies / 60 for that game's deck. Raw (D6's fit as run) and covariate fits on
the same games; the readout compares their in-price SEs (a bootstrap over blocks gives the ratio's interval), their
in-prices (bias), D4's two blocks rebuilt by each, and the share of the outcome variance the covariates remove.

  .venv/Scripts/python -m rl.luck_bench --redeal          (every game's first 20 cards, runs/T1/early.json)
  .venv/Scripts/python -m rl.luck_bench --covariate       (the covariate arm's read)
"""
import argparse
import json
import math
import subprocess
import time
from pathlib import Path

import numpy as np

from rl.outcome_head import emit
from rl.price_bench import BLOCK, D4_GAIN, NAMED, PLACEBO

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "runs" / "T1"
CELLS = ("r10-s1", "r10-s2")
BLOCKS = 3750
EARLY, BOOT, PROCS = 20, 200, 8


def _basic():
    from rl.decks import Pool
    card = {c["fullName"]: c for c in Pool().cards}
    return lambda n: card[n]["superType"] == 1 and not card[n].get("evolvesFrom")


BASIC = None


def decks_of(spec: dict, cell: dict):
    """Per block: the 8 games' decks (the base, then its variants) and (field deck, seat, seed)."""
    F = len(spec["field"])
    base, cands = spec["base"], spec["cands"]
    for b in range(BLOCKS):
        sw, y = cell["sw"][b], cell["y"][b]
        decks = [base]
        for v in sw:
            d = list(base)
            for slot, c in v:
                d[slot] = cands[c]
            decks.append(d)
        yield b, decks, (b % F, 1 + (b // F) % 2, cell["game_seed"] * 1000003 + b), y


def redeal() -> None:
    spec = json.loads((ROOT / "runs/D6/spec.json").read_text(encoding="utf-8"))
    field = [f["cards"] for f in spec["field"]]
    OUT.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    games, decks, idx = [], list(field), {}
    for stem in CELLS:
        cell = json.loads((ROOT / f"runs/D6/{stem}.json").read_text(encoding="utf-8"))
        assert cell["r"] == 10 and cell["complete"]
        for b, ds, (f, seat, seed), y in decks_of(spec, cell):
            for q, d in enumerate(ds):
                key = tuple(d)
                if key not in idx:
                    idx[key] = len(decks)
                    decks.append(d)
                i = idx[key]
                games.append({"cell": stem, "b": b, "q": q, "job": [i, f, seed, 1] if seat == 1 else [f, i, seed, 2]})
    parts = np.array_split(np.arange(len(games)), PROCS)
    procs = []
    for k, part in enumerate(parts):
        (OUT / f"jobs-{k}.json").write_text(json.dumps({"decks": decks, "jobs": [games[i]["job"] for i in part]}), encoding="utf-8")
        procs.append(subprocess.Popen(["node", "env/tools/redeal.js", str(OUT / f"jobs-{k}.json"), str(OUT / f"out-{k}.json"), str(EARLY), "--check"],
                                      cwd=ROOT, stdout=subprocess.PIPE, text=True))
    logs = [p.communicate()[0].strip() for p in procs]
    first, bad = [], 0
    for k in range(PROCS):
        o = json.loads((OUT / f"out-{k}.json").read_text(encoding="utf-8"))
        first += o["orders"]
        bad += o["bad"]
        (OUT / f"jobs-{k}.json").unlink()
        (OUT / f"out-{k}.json").unlink()
    for g, o in zip(games, first):
        g["first"] = o
        del g["job"]
    (OUT / "early.json").write_text(json.dumps({"early": EARLY, "games": games}), encoding="utf-8")
    print(f"T1 redeal: {len(games)} games ({len(CELLS)} cells x {BLOCKS} blocks x {BLOCK}) in {time.time() - t0:.0f} s; {bad} failed the Prize check; {' | '.join(logs)}")


def expected_early(d: list, n: str, basic) -> float:
    """E[copies of n among the first 20 | the deck] under the mulligan rule (a hand of 7 is redealt until it holds a Basic
    Pokemon, so the final order is uniform given that the top 7 hold one; positions 8-20 are uniform given the hand)."""
    N, B, c = len(d), sum(basic(x) for x in d), d.count(n)
    pa = math.comb(N - B, 7) / math.comb(N, 7)               # P(no Basic in a hand of 7)
    eh = (7 * c / N) / (1 - pa) if basic(n) else (7 * c / N - pa * 7 * c / (N - B)) / (1 - pa)
    return eh + (EARLY - 7) * (c - eh) / (N - 7)


def design(spec: dict, cell: dict, early: dict, with_cov: bool, center: str = "uniform", basic=None):
    """D6's design on the first BLOCKS blocks (rl/price_bench.py fit), plus the centred early counts as covariates. center:
    "uniform" (the row's: 20 x copies / 60) or "mulligan" (expected_early: a diagnosis added after the row's read)."""
    base, cands = spec["base"], spec["cands"]
    names = sorted(set(base))
    K, J = len(cands), len(names)
    jx = {n: K + i for i, n in enumerate(names)}
    covn = sorted(set(base) | set(cands))
    cx = {n: i for i, n in enumerate(covn)}
    rows, ys, covs = [], [], []
    for b, ds, _, y in decks_of(spec, cell):
        if any(v is None for v in y):
            continue
        X = np.zeros((BLOCK, K + J))
        for q, s in enumerate(cell["sw"][b], start=1):
            for slot, c in s:
                X[q, c] += 1
                X[q, jx[base[slot]]] -= 1
        rows.append(X)
        ys.append(y)
        if with_cov:
            C = np.zeros((BLOCK, len(covn)))
            for q, d in enumerate(ds):
                f20 = early[(b, q)]
                for n in set(d):
                    C[q, cx[n]] = f20.count(n) - (EARLY * d.count(n) / 60 if center == "uniform" else expected_early(d, n, basic))
            covs.append(C)
    X, y = np.array(rows), np.array(ys, float)
    G = len(X)
    P = np.random.default_rng(12345).random((G, BLOCK, PLACEBO)) < min(0.5, (BLOCK - 1) / BLOCK * cell["r"] / max(K, 2))
    X = np.concatenate([X, P.astype(float)] + ([np.array(covs)] if with_cov else []), axis=2)
    w = np.zeros(X.shape[2])
    w[K:K + J] = [base.count(n) for n in names]
    return X, y, w, K, J, names


def solve(X, y, w, wt=None):
    """D6's estimator (block fixed effects, the out-price gauge, SE clustered by block), with optional block weights."""
    wt = np.ones(len(X)) if wt is None else wt
    Xd = X - X.mean(axis=1, keepdims=True)
    yd = y - y.mean(axis=1, keepdims=True)
    keep = np.abs(Xd).sum(axis=(0, 1)) > 0
    wk = w[keep]
    N = np.linalg.svd(wk[None, :])[2][1:].T
    Z = Xd[:, :, keep] @ N
    Zw = Z * np.sqrt(wt)[:, None, None]
    Zf, yf = Zw.reshape(-1, Z.shape[2]), (yd * np.sqrt(wt)[:, None]).reshape(-1)
    A = np.linalg.pinv(Zf.T @ Zf)
    phi = A @ (Zf.T @ yf)
    e = yd - Z @ phi
    S = np.einsum("gkp,gk->gp", Z, e) * wt[:, None]
    G = len(X)
    cov = N @ (A @ (S.T @ S) @ A * G / (G - 1)) @ N.T
    theta = np.full(X.shape[2], np.nan)
    V = np.full((X.shape[2], X.shape[2]), np.nan)
    theta[keep] = N @ phi
    V[np.ix_(keep, keep)] = cov
    return theta, V, float((e ** 2).sum()), float((yd ** 2).sum())


def block_gain(theta, V, spec, names, K, pair):
    v = np.zeros(len(theta))
    for c in spec["blocks"][pair]["in"]:
        v[spec["cands"].index(c)] += 1
    for c in spec["blocks"][pair]["out"]:
        v[K + names.index(c)] -= 1
    u = v != 0
    return float(v[u] @ theta[u]), float(math.sqrt(v[u] @ V[np.ix_(u, u)] @ v[u]))


def covariate(center: str = "uniform") -> list:
    global BASIC
    BASIC = _basic() if center == "mulligan" else None
    spec = json.loads((ROOT / "runs/D6/spec.json").read_text(encoding="utf-8"))
    E = json.loads((OUT / "early.json").read_text(encoding="utf-8"))
    L = [f"T1 covariate arm: D6's r 10 cells, the first {BLOCKS} blocks ({BLOCKS * BLOCK} games) at each deal seed; covariates: each card name's copies among the first {EARLY} "
         f"cards of that game's own setup order, centred on " + (f"{EARLY} x copies / 60 (the row's)" if center == "uniform" else "their expectation given the deck under the mulligan rule (a diagnosis added after the row's read)") + f"; no game and no forward pass, so its compute ratio is 1 and its effective ratio is its SE ratio"]
    rng = np.random.default_rng(0)
    for stem in CELLS:
        cell = json.loads((ROOT / f"runs/D6/{stem}.json").read_text(encoding="utf-8"))
        early = {(g["b"], g["q"]): g["first"] for g in E["games"] if g["cell"] == stem}
        Xr, y, w, K, J, names = design(spec, cell, early, False)
        Xc, _, wc, _, _, _ = design(spec, cell, early, True, center, BASIC)
        tr, Vr, ssr, sst = solve(Xr, y, w)
        tc, Vc, ssc, _ = solve(Xc, y, wc)
        ser, sec = np.sqrt(np.diag(Vr))[:K], np.sqrt(np.diag(Vc))[:K]
        ratio = float(np.nanmedian(sec) / np.nanmedian(ser))
        d = tc[:K] - tr[:K]
        boots = []
        for _ in range(BOOT):                            # a bootstrap over blocks: the SE ratio and the mean in-price difference
            wt = rng.multinomial(len(y), np.full(len(y), 1 / len(y))).astype(float)
            a, Va, _, _ = solve(Xr, y, w, wt)
            c, Vc2, _, _ = solve(Xc, y, wc, wt)
            boots.append((np.nanmedian(np.sqrt(np.diag(Vc2))[:K]) / np.nanmedian(np.sqrt(np.diag(Va))[:K]), np.nanmean(c[:K] - a[:K])))
        bt = np.array(boots)
        lo, hi = np.percentile(bt[:, 0], [2.5, 97.5])
        md, mse = float(np.nanmean(d)), float(np.std(bt[:, 1], ddof=1))
        blocks = {pr: (block_gain(tr, Vr, spec, names, K, pr), block_gain(tc, Vc, spec, names, K, pr)) for pr in NAMED}
        L.append(f"{stem}: median in-price SE raw {np.nanmedian(ser):.5f}, covariate {np.nanmedian(sec):.5f} | SE ratio {ratio:.3f} (bootstrap 95% {lo:.3f} to {hi:.3f}, {BOOT} "
                 f"resamples of blocks) | mean in-price, covariate minus raw, {md:+.5f} (SE {mse:.5f}; {md / mse:+.2f} SE) | outcome variance removed {1 - ssc / ssr:.4f} of the raw "
                 f"fit's residual | " + " | ".join(f"{pr}'s block raw {g[0][0]:+.4f} ({g[0][1]:.4f}), covariate {g[1][0]:+.4f} ({g[1][1]:.4f}), D4 {D4_GAIN[pr][0]:+.4f}"
                                                    for pr, g in blocks.items()))
        L.append(f"{stem}, the covariate arm's band line: effective ratio {ratio:.3f} at most 0.8 {ratio <= 0.8} | mean in-price within 2 SE of raw's {abs(md) <= 2 * mse}")
    return L + ["T1 band: not read here; the row reads both arms (the value arm is its own launch)"]


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--redeal", action="store_true")
    ap.add_argument("--covariate", action="store_true")
    ap.add_argument("--center", choices=["uniform", "mulligan"], default="uniform")
    a = ap.parse_args(argv)
    if a.redeal:
        redeal()
    if a.covariate:
        emit(covariate(a.center))


if __name__ == "__main__":
    main()

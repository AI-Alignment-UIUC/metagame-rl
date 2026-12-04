"""Plan row D7 (design D.5 step 3, the first cycle; approved with two changes, A214 addendum 1; evaluation only, C49-sd
greedy): from loop deck 74, does one price-list cycle over the whole pool give a batch of swaps that a fresh test
confirms, and where does it move the deck?

Two independent price lists at r 10 (rl/price_bench.py's sampler and blocks; deal seeds 9301 and 9302, 25,000 blocks or
200,000 games each) over every pool card one more copy of which is legal at deck 74; the fit is D6's (block fixed
effects, the out-price gauge, 48 placebo columns, SE clustered by block), done here in chunks of blocks. Shrinkage: each
pooled in-price toward 0 with a prior variance from the spread of the in-prices less their mean squared SE (floored at
0). The batch: in-candidates in descending shrunk in-price (one copy each, copy limits held), paired with the deck's
card copies in ascending out-price (a removal that would leave no Basic Pokemon skipped), a swap kept while its pooled
score (shrunk in-price minus out-price) is above 0 by more than 2 of its posterior SE and its unshrunk score has the
same sign at each seed, at most 15 swaps. Before any confirmation game: the same rule run on one seed's list alone and
scored on the other's (A214 addendum 1). Then the new deck (the batch at the removed cards' positions) against deck 74
on fresh coupled games (deal seed 9303) against the same field.

  .venv/Scripts/python -m rl.cycle_bench --build
  .venv/Scripts/python -m rl.price_bench --spec runs/D7/spec.json --r 10 --game-seed 9301 --blocks 25000 --out runs/D7/list-s1.json
  .venv/Scripts/python -m rl.cycle_bench --select                     (the batch, the out-of-sample check; runs/D7/batch.json)
  .venv/Scripts/python -m rl.cycle_bench --confirm --game-seed 9303    (the new deck against deck 74)
  .venv/Scripts/python -m rl.cycle_bench --read
"""
import argparse
import collections
import json
import math
import sys
import time
from pathlib import Path

import numpy as np

from rl.outcome_head import emit
from rl.price_bench import BLOCK, PLACEBO, legal_fn

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "runs" / "D7"
LISTS = ("list-s1", "list-s2")
MAX_SWAPS, CHUNK = 15, 2000
D4_CLEFABLE = 0.1257


def build() -> None:
    pool, legal = legal_fn()
    card = {c["fullName"]: c for c in pool.cards}
    D6 = json.loads((ROOT / "runs/D6/spec.json").read_text(encoding="utf-8"))
    base = D6["base"]
    have = collections.Counter(base)
    basicE = lambda n: card[n]["superType"] == 3 and card[n].get("energyType") == 0
    cands = sorted(c["fullName"] for c in pool.cards if have[c["fullName"]] < 4 or basicE(c["fullName"]))
    spec = {"name": "D7", "base_name": "loop deck 74", "base": base, "field": D6["field"], "cands": cands, "named": [], "blocks": {}}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "spec.json").write_text(json.dumps(spec, indent=1), encoding="utf-8")
    print(f"D7 spec: base loop deck 74, {len(spec['field'])} field decks, {len(cands)} candidates (the pool's {len(pool.cards)} less those deck 74 holds at 4: "
          f"{sorted(n for n, k in have.items() if k >= 4 and not basicE(n))})")


def fit_chunked(spec: dict, cell: dict) -> dict:
    """D6's fit (rl/price_bench.py fit) with the normal equations and the clustered meat summed over chunks of blocks."""
    base, cands = spec["base"], spec["cands"]
    names = sorted(set(base))
    K, J = len(cands), len(names)
    jx = {n: K + i for i, n in enumerate(names)}
    p = K + J + PLACEBO
    rate = min(0.5, (BLOCK - 1) / BLOCK * cell["r"] / max(K, 2))
    w = np.zeros(p)
    w[K:K + J] = [base.count(n) for n in names]
    sw, ys = [], []
    for s, y in zip(cell["sw"], cell["y"]):
        if all(v is not None for v in y):
            sw.append(s)
            ys.append(y)
    G = len(sw)
    P = np.random.default_rng(12345).random((G, BLOCK, PLACEBO)) < rate
    def chunk(i0, i1):
        X = np.zeros((i1 - i0, BLOCK, K + J), np.float32)
        for g in range(i0, i1):
            for q, v in enumerate(sw[g], start=1):
                for slot, c in v:
                    X[g - i0, q, c] += 1
                    X[g - i0, q, jx[base[slot]]] -= 1
        X = np.concatenate([X, P[i0:i1].astype(np.float32)], axis=2)
        X -= X.mean(axis=1, keepdims=True)
        y = np.array(ys[i0:i1], np.float64)
        return X.astype(np.float64), y - y.mean(axis=1, keepdims=True)
    used = np.zeros(p, bool)
    for i0 in range(0, G, CHUNK):
        X, _ = chunk(i0, min(G, i0 + CHUNK))
        used |= np.abs(X).sum(axis=(0, 1)) > 0
    N = np.linalg.svd(w[used][None, :])[2][1:].T
    ZZ, Zy = np.zeros((N.shape[1],) * 2), np.zeros(N.shape[1])
    for i0 in range(0, G, CHUNK):
        X, y = chunk(i0, min(G, i0 + CHUNK))
        Z = (X[:, :, used] @ N).reshape(-1, N.shape[1])
        ZZ += Z.T @ Z
        Zy += Z.T @ y.reshape(-1)
    A = np.linalg.pinv(ZZ)
    phi = A @ Zy
    M = np.zeros_like(ZZ)
    ss = 0.0
    for i0 in range(0, G, CHUNK):
        X, y = chunk(i0, min(G, i0 + CHUNK))
        Z = X[:, :, used] @ N
        e = y - Z @ phi
        S = np.einsum("gkp,gk->gp", Z, e)
        M += S.T @ S
        ss += float((e ** 2).sum())
    cov = N @ (A @ M @ A * G / (G - 1)) @ N.T
    theta, V = np.full(p, np.nan), np.full((p, p), np.nan)
    theta[used] = N @ phi
    V[np.ix_(used, used)] = cov
    return {"theta": theta, "V": V, "K": K, "J": J, "names": names, "blocks": G}


def spearman(a, b) -> float:
    ok = ~(np.isnan(a) | np.isnan(b))
    ra, rb = np.argsort(np.argsort(a[ok])), np.argsort(np.argsort(b[ok]))
    return float(np.corrcoef(ra, rb)[0, 1])


def batch_of(spec: dict, F: list, card) -> dict:
    """The row's rule on one list or on the pooled two. F: the fits to pool (inverse variance per price)."""
    K, J, names = F[0]["K"], F[0]["J"], F[0]["names"]
    cands, base = spec["cands"], spec["base"]
    th = np.array([f["theta"] for f in F])
    se = np.array([np.sqrt(np.diag(f["V"])) for f in F])
    Vs = [f["V"] for f in F]
    wt = 1 / se ** 2
    pooled = np.nansum(th * wt, 0) / np.nansum(wt, 0)
    pse = 1 / np.sqrt(np.nansum(wt, 0))
    inn, inse = pooled[:K], pse[:K]
    ok = ~np.isnan(inn)
    tau2 = max(0.0, float(np.nanvar(inn[ok], ddof=1) - np.nanmean(inse[ok] ** 2)))
    shrunk = inn * tau2 / (tau2 + inse ** 2)
    post = np.sqrt(tau2 * inse ** 2 / (tau2 + inse ** 2))
    out, outse = pooled[K:K + J], pse[K:K + J]
    order_in = [i for i in np.argsort(-np.nan_to_num(shrunk, nan=-9)) if ok[i]]
    copies = sorted([(out[names.index(n)], n, k) for n in set(base) for k in range(base.count(n))])
    have = collections.Counter(base)
    basic = lambda n: card[n]["superType"] == 1 and not card[n].get("evolvesFrom")
    deck = list(base)
    swaps, used_out = [], set()
    for ci in order_in:
        if len(swaps) >= MAX_SWAPS:
            break
        c = cands[ci]
        if have[c] >= 4 and not (card[c]["superType"] == 3 and card[c].get("energyType") == 0):
            continue
        j = next(((o, n, k) for o, n, k in copies if (n, k) not in used_out
                  and not (basic(n) and sum(basic(x) for x in deck) - 1 + basic(c) < 1)), None)
        if j is None:
            break
        o, n, k = j
        jo = names.index(n)
        score = shrunk[ci] - out[jo]
        sse = math.sqrt(post[ci] ** 2 + outse[jo] ** 2)
        ai = wt[:, ci] / np.nansum(wt[:, ci]); bo = wt[:, K + jo] / np.nansum(wt[:, K + jo])
        cov = float(sum(ai[k] * bo[k] * Vs[k][ci, K + jo] for k in range(len(F)))) * tau2 / (tau2 + inse[ci] ** 2)   # the shrunk in-price's covariance with the out-price
        per_seed = [f["theta"][ci] - f["theta"][K + jo] for f in F]
        if not (score > 2 * sse and all(x > 0 for x in per_seed)):
            break
        swaps.append({"in": c, "out": n, "score": float(score), "se": float(sse), "cov": cov,
                      "se_with_cov": float(math.sqrt(max(post[ci] ** 2 + outse[jo] ** 2 - 2 * cov, 0.0))), "per_seed": [float(x) for x in per_seed]})
        used_out.add((n, k))
        have[c] += 1
        have[n] -= 1
        deck[deck.index(n)] = c
    return {"swaps": swaps, "tau2": tau2, "pred": float(sum(s["score"] for s in swaps)), "pred_se": float(math.sqrt(sum(s["se"] ** 2 for s in swaps))),
            "deck": deck, "inn": inn, "inse": inse, "shrunk": shrunk}


def lists(spec):
    F = []
    for stem in LISTS:
        c = json.loads((OUT / f"{stem}.json").read_text(encoding="utf-8"))
        assert c["complete"], f"{stem} is not complete"
        F.append(fit_chunked(spec, c))
    return F


def select() -> list:
    pool, legal = legal_fn()
    card = {c["fullName"]: c for c in pool.cards}
    spec = json.loads((OUT / "spec.json").read_text(encoding="utf-8"))
    F = lists(spec)
    K = F[0]["K"]
    L = []
    for f, stem in zip(F, LISTS):
        se = np.sqrt(np.diag(f["V"]))
        t = f["theta"][K + f["J"]:] / se[K + f["J"]:]
        L.append(f"{stem}: {f['blocks']} blocks | placebo columns beyond 2 SE {np.mean(np.abs(t) > 2):.4f} of {len(t)} | in-price SE median {np.nanmedian(se[:K]):.5f}")
    L.append(f"rank correlation of the two lists' in-prices over {K} candidates: {spearman(F[0]['theta'][:K], F[1]['theta'][:K]):+.3f} (D6's ceiling at 24 candidates: 0.81)")
    # A214 addendum 1: the rule on one list alone, scored on the other, before any confirmation game
    for a, b in ((0, 1), (1, 0)):
        B = batch_of(spec, [F[a]], card)
        Kb = F[b]["K"]
        sc = [F[b]["theta"][spec["cands"].index(s["in"])] - F[b]["theta"][Kb + F[b]["names"].index(s["out"])] for s in B["swaps"]]
        L.append(f"out-of-sample: the batch picked from {LISTS[a]} alone ({len(B['swaps'])} swaps) predicts {B['pred']:+.4f} (SE {B['pred_se']:.4f}) there and scores "
                 f"{sum(sc):+.4f} on {LISTS[b]}" + (f" (shrink to {sum(sc) / B['pred']:.2f} of the prediction)" if B["swaps"] and B["pred"] else ""))
    B = batch_of(spec, F, card)
    assert legal(B["deck"]), "the new deck is not legal"
    pte = lambda d: tuple(sum(card[c]["superType"] == s for c in d) for s in (1, 2, 3))
    L.append(f"the batch (pooled, shrinkage prior variance {B['tau2']:.2e}): {len(B['swaps'])} swaps, predicted gain {B['pred']:+.4f} (SE {B['pred_se']:.4f}) | "
             + "; ".join(f"{s['in']} in for {s['out']} ({s['score']:+.4f}, SE {s['se']:.4f}; in-out covariance {s['cov']:+.2e}, SE with it {s['se_with_cov']:.4f})" 
                         for s in B["swaps"]))
    L.append(f"P / T / E: deck 74 {'/'.join(map(str, pte(spec['base'])))}, the new deck {'/'.join(map(str, pte(B['deck'])))}, the lists' median 13.5/28/18 (evaluation only)")
    top = np.argsort(-np.nan_to_num(B["inn"], nan=-9))[:10]
    L.append("the ten highest pooled in-prices (unshrunk, SE): " + "; ".join(f"{spec['cands'][i]} {B['inn'][i]:+.4f} ({B['inse'][i]:.4f})" for i in top))
    (OUT / "batch.json").write_text(json.dumps({"swaps": B["swaps"], "deck": B["deck"], "pred": B["pred"], "pred_se": B["pred_se"]}, indent=1), encoding="utf-8")
    return L


def confirm(a) -> None:
    """The new deck against deck 74, each against the same field on the same deals, the batch's cards at the removed cards' positions."""
    from rl import limits
    from rl.gpu_matrix import GpuMatrix, load_policy
    from rl.remote import RemotePool
    from rl.swap_bench import hold
    from rl.block_bench import CLOCK, PILOT
    spec = json.loads((OUT / "spec.json").read_text(encoding="utf-8"))
    B = json.loads((OUT / "batch.json").read_text(encoding="utf-8"))
    out = OUT / "confirm.json"
    if not B["swaps"]:
        out.write_text(json.dumps({"games": 0, "results": [], "complete": True}), encoding="utf-8")
        return print("D7 confirm: no swap cleared the rule (R-nothing); no game played")
    field, F = spec["field"], len(spec["field"])
    decks = field + [{"name": "loop deck 74", "cards": spec["base"]}, {"name": "loop deck 74 after one cycle", "cards": B["deck"]}]
    workers = limits.cap_workers(a.workers)
    limits.apply("cuda", workers)
    model, _ = load_policy(PILOT, "cuda")
    hold(print)
    rp = RemotePool(workers)
    rp.pace = 0.25
    t0 = time.time()
    try:
        gm = GpuMatrix.attach(model, rp, workers, device="cuda")
        gm.play(decks, a.deals, a.game_seed, pairs=[(F + q, f) for q in (0, 1) for f in range(F)], pair_keys=[f for _ in (0, 1) for f in range(F)], round_turns=CLOCK)
    finally:
        rp.close()
    res = [{"q": r["i"] - F, "f": r["j"], "seed": r["seed"], "iSeat": r["iSeat"], "s": 1.0 if r["winner"] == r["iSeat"] else 0.0 if r["winner"] in (1, 2) else 0.5,
            "ending": r.get("ending"), "error": bool(r.get("error"))} for r in gm.results]
    out.write_text(json.dumps({"game_seed": a.game_seed, "deals": a.deals, "games": len(res), "errors": sum(x["error"] for x in res), "seconds": round(time.time() - t0, 1),
                               "complete": True, "results": res}), encoding="utf-8")
    print(f"D7 confirm: {len(res)} games, {sum(x['error'] for x in res)} errors, {time.time() - t0:.0f} s")


def read() -> list:
    L = [f"D7: loop deck 74 is 5 / 34 / 21, a Pokemon-starved Trainer pile with a certified uphill (D4, D6), so this row tests the estimator where a climb exists, and its "
         f"P / T / E readout is not a read of the Energy minimum (A214 addendum 1)"]
    L += select()
    B = json.loads((OUT / "batch.json").read_text(encoding="utf-8"))
    c = json.loads((OUT / "confirm.json").read_text(encoding="utf-8")) if (OUT / "confirm.json").exists() else None
    if not B["swaps"]:
        return L + ["D7 band: R-nothing: no swap clears the rule at this resolution"]
    if not c:
        return L + ["D7: the confirmation games are not on file"]
    by = collections.defaultdict(dict)
    for x in c["results"]:
        by[(x["f"], x["seed"])][x["q"]] = x["s"]
    d = np.array([v[1] - v[0] for v in by.values() if 0 in v and 1 in v])
    g, gse = float(d.mean()), float(d.std(ddof=1) / math.sqrt(len(d)))
    half_ok = g >= B["pred"] / 2 - 2 * math.hypot(gse, B["pred_se"] / 2)
    L.append(f"confirmation, the new deck minus deck 74 on {len(d)} fresh coupled deals ({c['games']} games, {c['errors']} errors): {g:+.4f} (SE {gse:.4f}) | predicted "
             f"{B['pred']:+.4f} (SE {B['pred_se']:.4f}) | confirmed minus predicted {g - B['pred']:+.4f} | beside D4's Clefable block on this deck {D4_CLEFABLE:+.4f}")
    if g > 2 * gse and half_ok:
        band = "R-cycle-works: one cycle of the price list climbs from the loop's deck"
    elif not g > 2 * gse or not half_ok:
        band = "R-cycle-fails: " + ("the confirmed gain is not above 0 by 2 SE" if not g > 2 * gse else "the confirmed gain is below half the predicted gain by more than 2 SE")
    L.append(f"D7 band: a batch of {len(B['swaps'])} swaps | confirmed above 0 by 2 SE {g > 2 * gse} | not below half the predicted gain by more than 2 SE {half_ok} | reads: {band}")
    return L


def deck_k(spec: dict, B: dict, k: int) -> list:
    """Plan row D7b: deck 74 after the first k swaps of D7's batch, applied in its order as batch_of applies them."""
    deck = list(spec["base"])
    for sw in B["swaps"][:k]:
        deck[deck.index(sw["out"])] = sw["in"]
    return deck


def confirm_k(a) -> None:
    """Plan row D7b (A215 addendum 3): the first k swaps of D7's batch against deck 74 on fresh coupled deals, as confirm()."""
    from rl import limits
    from rl.gpu_matrix import GpuMatrix, load_policy
    from rl.remote import RemotePool
    from rl.swap_bench import hold
    from rl.block_bench import CLOCK, PILOT
    spec = json.loads((OUT / "spec.json").read_text(encoding="utf-8"))
    B = json.loads((OUT / "batch.json").read_text(encoding="utf-8"))
    D7B = ROOT / "runs" / "D7b"
    D7B.mkdir(parents=True, exist_ok=True)
    out = D7B / f"confirm-k{a.k}.json"
    if out.exists():
        return print(f"{out.name}: already complete")
    field, F = spec["field"], len(spec["field"])
    decks = field + [{"name": "loop deck 74", "cards": spec["base"]}, {"name": f"loop deck 74 with D7's first {a.k} swaps", "cards": deck_k(spec, B, a.k)}]
    workers = limits.cap_workers(a.workers)
    limits.apply("cuda", workers)
    model, _ = load_policy(PILOT, "cuda")
    hold(print)
    rp = RemotePool(workers)
    rp.pace = 0.25
    t0 = time.time()
    try:
        gm = GpuMatrix.attach(model, rp, workers, device="cuda")
        gm.play(decks, a.deals, a.game_seed, pairs=[(F + q, f) for q in (0, 1) for f in range(F)], pair_keys=[f for _ in (0, 1) for f in range(F)], round_turns=CLOCK)
    finally:
        rp.close()
    res = [{"q": r["i"] - F, "f": r["j"], "seed": r["seed"], "iSeat": r["iSeat"], "s": 1.0 if r["winner"] == r["iSeat"] else 0.0 if r["winner"] in (1, 2) else 0.5,
            "ending": r.get("ending"), "error": bool(r.get("error"))} for r in gm.results]
    out.write_text(json.dumps({"k": a.k, "game_seed": a.game_seed, "deals": a.deals, "games": len(res), "errors": sum(x["error"] for x in res),
                               "seconds": round(time.time() - t0, 1), "deck": decks[-1]["cards"], "results": res}), encoding="utf-8")
    print(time.strftime("%Y-%m-%d %H:%M:%S ") + f"D7b k {a.k}: {len(res)} games, {sum(x['error'] for x in res)} errors, {time.time() - t0:.0f} s", flush=True)


def read_b() -> list:
    """Plan row D7b's readout and bands: per k the predicted gain (the sum of its pooled swap scores as D7 printed them), the
    confirmed gain on fresh coupled deals, and their ratio with a delta-method SE; D7's k = 15 beside."""
    from rl.decks import Pool
    card = {c["fullName"]: c for c in Pool().cards}
    pte = lambda d: "/".join(str(sum(card[c]["superType"] == t for c in d)) for t in (1, 2, 3))
    spec = json.loads((OUT / "spec.json").read_text(encoding="utf-8"))
    B = json.loads((OUT / "batch.json").read_text(encoding="utf-8"))
    L = ["D7b: deck 74 is 5 / 34 / 21, Pokemon-starved: its first swaps add Basics to a 5-Pokemon deck, so R-step here shows saturation of that "
         "role, and the trust region's step sizes are read at this deck only (A215 addendum 3)"]
    R = {}

    def gain(path):
        c = json.loads(path.read_text(encoding="utf-8"))
        by = collections.defaultdict(dict)
        for x in c["results"]:
            by[(x["f"], x["seed"])][x["q"]] = x["s"]
        d = np.array([v[1] - v[0] for v in by.values() if 0 in v and 1 in v])
        return float(d.mean()), float(d.std(ddof=1) / math.sqrt(len(d))), len(d), c
    for k in (2, 4, 8, 15):
        f = (OUT / "confirm.json") if k == 15 else (ROOT / "runs" / "D7b" / f"confirm-k{k}.json")
        if not f.exists():
            L.append(f"k {k}: not on file")
            continue
        g, gse, n, c = gain(f)
        sw = B["swaps"][:k]
        pr = float(sum(x["score"] for x in sw))
        prse = float(math.sqrt(sum(x["se"] ** 2 for x in sw)))
        ratio = g / pr
        rse = abs(ratio) * math.sqrt((gse / g) ** 2 + (prse / pr) ** 2) if g else float("nan")
        R[k] = (ratio, rse)
        L.append(f"k {k}{' (D7, deal seed 9303)' if k == 15 else ''}: predicted {pr:+.4f} (SE {prse:.4f}) | confirmed {g:+.4f} (SE {gse:.4f}) on {n} coupled deals "
                 f"({c['games']} games, {c['errors']} errors) | ratio {ratio:.3f} (SE {rse:.3f}) | P / T / E {pte(deck_k(spec, B, k))} (deck 74 {pte(spec['base'])}) | "
                 f"swaps: " + "; ".join(f"{x['in']} for {x['out']}" for x in sw))
    if all(k in R for k in (2, 4, 8)):
        ok = lambda k: R[k][0] >= 0.8 or abs(R[k][0] - 1) <= 2 * R[k][1]
        falls = R[8][0] < R[4][0] - 2 * math.hypot(R[8][1], R[4][1]) or R[8][0] < 0.6
        if ok(2) and ok(4) and falls:
            band = "R-step: single prices hold for small steps and fail over large ones, so the cycle takes small steps and reprices"
        elif R[2][0] < 0.8 - 2 * R[2][1]:
            band = "R-inflated: the prices overstate even a small step, so the fault is the estimator, not the step"
        else:
            band = "between, no claim"
        L.append(f"D7b band: k 2 holds {ok(2)} | k 4 holds {ok(4)} | the ratio falls by k 8 {falls} | reads: {band}")
    return L


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--build", action="store_true")
    ap.add_argument("--select", action="store_true")
    ap.add_argument("--confirm", action="store_true")
    ap.add_argument("--game-seed", type=int, default=9303)
    ap.add_argument("--deals", type=int, default=455, help="deals a field deck for the confirmation (2 x 11 x 455 = 10,010 games)")
    ap.add_argument("--workers", type=int, default=14)
    ap.add_argument("--read", action="store_true")
    ap.add_argument("--confirm-k", dest="k", type=int, help="plan row D7b: confirm D7's first k swaps (deal seed --game-seed)")
    ap.add_argument("--read-b", action="store_true", help="plan row D7b's readout")
    a = ap.parse_args(argv)
    if a.build:
        build()
    elif a.select:
        emit(select())
    elif a.confirm:
        confirm(a)
    elif a.read:
        emit(read())
    elif a.k:
        confirm_k(a)
    elif a.read_b:
        emit(read_b())


if __name__ == "__main__":
    main()

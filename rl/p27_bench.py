"""Plan row P27 (evaluation only, no training): across many states, does A150's own value, one step ahead, prefer Trainer plays its policy does not make?

(Evan's row 144: why does the bot not play its Trainers. P25 found the plumbing clean; a policy gradient that has zeroed a play never samples it again.)

States: each pilot (A150, and V-free beside with no band) greedy on both seats in P23's games (V7's lists' level-0 deals: D8's 8 lists in
their field, 18 deals a field deck, deal seeds 9401 and 9402), at the lists' seat's main-phase decisions with a legal Trainer play and two
or more options. The opt-in worker hook `trainerSearch` (env/trainer_search.js) keeps about 1,000 of them a deal seed (a hash coin) and
searches each exactly as P7b's probe and P7d's gate did: k = 64 (every legal option a candidate), 4 re-deals shared by the options (common
random numbers), lines greedy to the end of the turn, scored by the recipe's default leaf. A candidate's Q1 is its mean score over the
re-deals; the searched-best is the highest mean.

  .venv/Scripts/python -m rl.p27_bench --run --pilot A150 --seed 1 [--limit-bodies 1 --out-dir runs/P27/smoke --device cpu --workers 3 --p 0.005]
  .venv/Scripts/python -m rl.p27_bench --read [--out-dir runs/P27/smoke]       the readout and the band (<out-dir>/result.txt)
"""
import argparse
import json
import re
import sys
import time
from pathlib import Path

import numpy as np

from rl.energy_bench import DEALS, OUT as D8, SEEDS
from rl.outcome_head import emit
from rl.p23_bench import DEAL_N, PILOTS
from rl.p25_bench import Ram

ROOT = Path(__file__).resolve().parent.parent
P27 = ROOT / "runs/P27"
P_COIN = 0.0064           # the hash coin: the smoke kept 97 of about 47 Trainer-legal decisions a game for one seat x 414 games at 0.005; 8 bodies -> about 1,000 a seed
BOOT = 1000
GAME_FAULT, LINE_FAULT = 0.02, 0.005                 # stop rules: game errors, line errors
CARDS = ("Computer Search", "PlusPower", "Gust of Wind", "Item Finder", "Bill", "Professor Oak")
MIN_CARD = 50


def run(a) -> int:
    """One pilot's V7 lists games on one deal seed with trainerSearch on; per body into <out-dir>/<pilot>/s<seed>.json (resumable).
    Returns 1 on a stop rule."""
    from rl import limits
    from rl.gpu_matrix import canon_of, chain_of, history_of, load_policy, shards_for
    from rl.remote import RemotePool
    spec = json.loads((D8 / "spec.json").read_text(encoding="utf-8"))
    gs = SEEDS[a.seed]
    out = (ROOT / a.out_dir if a.out_dir else P27) / a.pilot / f"s{a.seed}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    cell = json.loads(out.read_text(encoding="utf-8")) if out.exists() else {
        "seed": a.seed, "game_seed": gs, "p": a.p, "done": [], "games": [], "decisions": [], "seconds": 0.0, "workers": a.workers,
        "device": a.device, "stats": {"searches": 0, "lines": 0, "lineErrors": 0, "capped": 0}}
    keep = list(range(8))[: a.limit_bodies or None]
    workers = limits.cap_workers(a.workers)
    limits.apply(a.device, workers)
    model, _ = load_policy(PILOTS[a.pilot], a.device)
    model.eval()
    assert getattr(model, "memory", "none") == "none"
    models = {0: model}
    rp = RemotePool(workers)
    if a.device == "cuda":
        rp.pace = 0.25                                   # the GPU held to about 80% (rl/remote.py)
    try:
        for bi in keep:
            if bi in cell["done"]:
                continue
            if (ROOT / "runs" / "GPU-PAUSE").exists():
                print("GPU-PAUSE: saved, stopping at a body boundary", flush=True)
                return 0
            if a.device == "cuda":
                from rl.swap_bench import hold
                hold(print)
            t0 = time.time()
            b = spec["bodies"][bi]
            decks, jobs, where = [b], [], {}
            for o in b["fields"]["lists"]:
                decks.append(spec["lists"][o])
            for oi, o in enumerate(b["fields"]["lists"]):
                for d in range(DEAL_N):
                    seed = gs * 1000003 + ((bi * 2 + 0) * 40 + oi) * DEALS + d      # energy_bench's seed, field "lists" (index 0), as P23's
                    where[seed] = (o, d)
                    jobs.append({"i": 0, "j": 1 + oi, "iSeat": 1 + d % 2, "seed": seed})
            replies = []
            for shards in shards_for(jobs, workers, keyed=True):
                msgs = [{"cmd": "games", "encoding": "tokens", "decks": decks, "jobs": s, "greedy": True, "concurrency": 64, "valueAtTurn": 0,
                         "history": history_of(models), "chain": chain_of(models), "canon": canon_of(models), "roundTurns": 0,
                         "trainerSearch": {"p": a.p, "k": 64, "dets": 4, "maxSteps": 40, "seed": a.seed * 100 + bi,
                                          **({"batch": a.batch} if getattr(a, "batch", None) else {})}} for s in shards]   # L0: an optional smaller batch
                replies += rp.collect(msgs, models, a.device)
            n = err = 0
            for r in (x for rep in replies for x in rep["results"]):
                o, d = where[r["seed"]]
                cell["games"].append({"b": bi, "o": o, "d": d, "seed": r["seed"], "w": r["winner"], "seat": r["iSeat"], "error": bool(r.get("error"))})
                n += 1
                err += bool(r.get("error"))
            assert n == len(jobs)
            nd = 0
            for rep in replies:
                ts = rep["trainerSearch"]
                for k, v in ts["stats"].items():
                    cell["stats"][k] += v
                for row in ts["rows"]:
                    o, d = where[row["seed"]]
                    cell["decisions"].append({"b": bi, "o": o, "d": d, **row})
                    nd += 1
            cell["done"].append(bi)
            cell["seconds"] = round(cell["seconds"] + time.time() - t0, 1)
            out.write_text(json.dumps(cell), encoding="utf-8")
            st = cell["stats"]
            ge = sum(g["error"] for g in cell["games"]) / len(cell["games"])
            le = st["lineErrors"] / max(st["lines"], 1)
            print(time.strftime("%Y-%m-%d %H:%M:%S ") + f"P27 {a.pilot} s{a.seed}: body {bi} done, {n} games ({err} errors), {nd} searched decisions "
                  f"({len(cell['decisions'])} in all), lines {st['lines']} (errors {le:.4%}, capped {st['capped']}), {len(cell['done'])} of {len(keep)} "
                  f"bodies, {cell['seconds']:.0f} s", flush=True)
            if ge > GAME_FAULT or le > LINE_FAULT:
                print(f"STOP: game errors {ge:.3%} (over {GAME_FAULT:.0%}) or line errors {le:.3%} (over {LINE_FAULT:.1%})", flush=True)
                return 1
    finally:
        rp.close()
    return 0


def bare(key: str) -> str:
    """The card named in a trainer key ('trainer|Computer Search BS|0' -> 'Computer Search')."""
    return re.sub(r" [A-Z0-9]+$", "", key.split("|")[1])


def features(d: dict) -> dict:
    """One searched decision's measures: the searched-best, the policy's choice, their Q1 and split-half gap; None where the policy's
    choice or a score is missing."""
    keys = d["keys"]
    S = np.array([[np.nan if x is None else x for x in row] for row in d["scores"]], dtype=float)       # candidates x re-deals
    with np.errstate(all="ignore"):
        q = np.nanmean(S, 1)
    ok = ~np.isnan(q)
    if not ok.any() or d["chosen"] < 0 or not ok[d["chosen"]]:
        return None
    best = int(np.argmax(np.where(ok, q, -np.inf)))                  # the search's own pick: the first of the highest means
    ch = d["chosen"]
    pi = np.array([np.nan if x is None else x for x in d["pi"]])
    with np.errstate(all="ignore"):
        h1 = np.nanmean(S[best, :2]) - np.nanmean(S[ch, :2])
        h2 = np.nanmean(S[best, 2:]) - np.nanmean(S[ch, 2:])
    tr = np.array([k.startswith("trainer|") for k in keys])
    names = np.array([bare(k) if t else "" for k, t in zip(keys, tr)])
    return {"best": best, "ch": ch, "q": q, "pi": pi, "tr_best": bool(tr[best]), "pi_best": pi[best], "gain": q[best] - q[ch],
            "h1": h1, "h2": h2, "names": names, "differs": best != ch, "legal_eq": sorted(keys) == sorted(d["legal"]), "pi_sum": np.nansum(pi)}


def boot(groups: list, fn) -> float:
    """SE of fn(decision indices) with games resampled with replacement (1000 draws, default_rng(0)); groups: index arrays a game."""
    rng = np.random.default_rng(0)
    est = []
    for _ in range(BOOT):
        pick = rng.integers(len(groups), size=len(groups))
        v = fn(np.concatenate([groups[i] for i in pick]))
        est.append(v)
    est = np.array(est, dtype=float)
    return float(np.nanstd(est, ddof=1))


def cell_lines(pilot: str, s: int, c: dict) -> tuple:
    """The readout lines of one pilot-seed and its band inputs (None without decisions)."""
    bad = {g["seed"] for g in c["games"] if g["error"]}
    D = [d for d in c["decisions"] if d["seed"] not in bad]
    F = [(d, features(d)) for d in D]
    F = [(d, f) for d, f in F if f is not None]
    if not F:
        return [f"{pilot} s{s}: no searched decision"], None
    f = [x for _, x in F]
    seeds = np.array([d["seed"] for d, _ in F])
    groups = [np.flatnonzero(seeds == g) for g in np.unique(seeds)]
    tr_best = np.array([x["tr_best"] for x in f])
    pib = np.array([x["pi_best"] for x in f])
    under = (pib < 0.10).astype(float)
    n = len(f)
    share = tr_best.mean()
    med = float(np.nanmedian(pib[tr_best])) if tr_best.any() else float("nan")
    under_sh = float(np.nanmean(under[tr_best])) if tr_best.any() else float("nan")
    h1, h2 = np.array([x["h1"] for x in f]), np.array([x["h2"] for x in f])
    both = (h1 != 0) & (h2 != 0) & ~np.isnan(h1) & ~np.isnan(h2)
    same = (np.sign(h1) == np.sign(h2)).astype(float)
    rel = float(same[both].mean()) if both.any() else float("nan")
    differs = np.array([x["differs"] for x in f]).astype(float)

    def ratio(num, den):
        return lambda i: num[i].sum() / den[i].sum() if den[i].sum() > 0 else np.nan
    se_share = boot(groups, lambda i: tr_best[i].mean())
    se_med = boot(groups, lambda i: np.nanmedian(pib[i][tr_best[i]]) if tr_best[i].any() else np.nan)
    se_under = boot(groups, ratio(under * tr_best, tr_best.astype(float)))
    se_rel = boot(groups, ratio(same * both, both.astype(float)))
    se_diff = boot(groups, lambda i: differs[i].mean())
    ge = sum(g["error"] for g in c["games"])
    st = c["stats"]
    L = [f"{pilot} s{s} ({len(c['games'])} games, {ge} errors; {len(c['decisions'])} searched decisions, {n} read; {len(groups)} games with one; lines {st['lines']}, "
         f"errors {st['lineErrors']} = {st['lineErrors'] / max(st['lines'], 1):.4%}, capped {st['capped']}; mean {np.mean([len(d['keys']) for d, _ in F]):.1f} candidates; "
         f"candidates = engine's legal options in {sum(x['legal_eq'] for x in f)} of {n}; policy mass over candidates {np.mean([x['pi_sum'] for x in f]):.4f}):",
         f"  searched-best is a Trainer play in {share:.4f} of Trainer-legal decisions (SE {se_share:.4f}); on those {int(tr_best.sum())}: the policy's probability on it median "
         f"{med:.4f} (SE {se_med:.4f}), share under 0.10 {under_sh:.4f} (SE {se_under:.4f})",
         f"  split-half sign reliability of (Q1 searched-best minus Q1 policy's choice), re-deals 1-2 against 3-4: {rel:.4f} (SE {se_rel:.4f}; {int(both.sum())} of {n} decisions with both halves non-zero)",
         f"  searched-best is not the policy's choice in {differs.mean():.4f} of decisions (SE {se_diff:.4f}) (P7d comparison)"]
    cards = [x for x in CARDS] + sorted({nm for x in f for nm in x["names"] if nm and nm not in CARDS and
                                         sum(nm in y["names"] for y in f) >= MIN_CARD})
    for nm in cards:
        leg = np.array([nm in x["names"] for x in f]).astype(float)
        if leg.sum() == 0:
            L.append(f"  {nm}: never legal")
            continue
        isb = np.array([x["names"][x["best"]] == nm for x in f]).astype(float)
        mass = np.array([np.nansum(x["pi"][x["names"] == nm]) for x in f])
        gain = np.array([(np.nanmax(x["q"][x["names"] == nm]) - x["q"][x["ch"]]) if nm in x["names"] else 0.0 for x in f])
        i = leg > 0
        L.append(f"  {nm}: legal in {int(leg.sum())} decisions | searched-best {isb[i].mean():.4f} (SE {boot(groups, ratio(isb, leg)):.4f}) | policy's mean mass {mass[i].mean():.4f} "
                 f"(SE {boot(groups, ratio(mass, leg)):.4f}) | mean Q1 gain of its best play over the policy's choice {gain[i].mean():+.4f} (SE {boot(groups, ratio(gain, leg)):.4f})")
    return L, {"share": share, "med": med, "under": under_sh, "rel": rel}


def read(folder: Path = None) -> list:
    """The readout per pilot and deal seed, and A150's band."""
    folder = folder or P27
    L = ["P27: A150's (and V-free's) own one-step value against its policy at the lists' seat's Trainer-legal main-phase decisions of P23's games "
         "(D8's 8 lists in their field, 18 deals a field deck, untimed, greedy); search as P7b's probe / P7d's gate (k 64, 4 CRN re-deals, default leaf); SEs by game, bootstrap 1000"]
    M = {}
    for pilot in ("A150", "V-free"):
        for s in (1, 2):
            f = folder / pilot / f"s{s}.json"
            if not f.exists():
                continue
            lines, m = cell_lines(pilot, s, json.loads(f.read_text(encoding="utf-8")))
            L += lines
            if m:
                M[(pilot, s)] = m
    if all(("A150", s) in M for s in (1, 2)):
        pref = [M[("A150", s)]["share"] >= 0.10 and M[("A150", s)]["under"] >= 0.5 and M[("A150", s)]["rel"] >= 0.70 for s in (1, 2)]
        agree = [M[("A150", s)]["share"] < 0.03 or M[("A150", s)]["med"] >= 0.5 for s in (1, 2)]
        band = "between (both hold)" if all(pref) and all(agree) else "R-critic-prefers" if all(pref) else "R-critic-agrees" if all(agree) else "between"
        L.append(f"P27 band: {band} (A150 searched-best Trainer share s1 {M[('A150', 1)]['share']:.4f}, s2 {M[('A150', 2)]['share']:.4f}; policy under 0.10 on it "
                 f"{M[('A150', 1)]['under']:.4f}, {M[('A150', 2)]['under']:.4f}; split-half {M[('A150', 1)]['rel']:.4f}, {M[('A150', 2)]['rel']:.4f}; median policy prob "
                 f"{M[('A150', 1)]['med']:.4f}, {M[('A150', 2)]['med']:.4f})")
    else:
        L.append("P27 band: no claim (A150 not read at both deal seeds)")
    return L


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", action="store_true")
    ap.add_argument("--pilot", choices=("A150", "V-free"), default="A150")
    ap.add_argument("--seed", type=int, choices=(1, 2), default=1)
    ap.add_argument("--workers", type=int, default=14)
    ap.add_argument("--limit-bodies", type=int, default=0, help="the first n of the 8 bodies (the smoke test)")
    ap.add_argument("--out-dir", help="the cells' folder (default runs/P27)")
    ap.add_argument("--device", choices=("cuda", "cpu"), default="cuda")
    ap.add_argument("--p", type=float, default=P_COIN, help="the hash coin's share of qualifying decisions kept")
    ap.add_argument("--read", action="store_true")
    a = ap.parse_args(argv)
    if a.device == "cpu":
        import os
        os.environ["CUDA_VISIBLE_DEVICES"] = ""
    ram, t0, code = Ram(), time.time(), 0
    with ram:
        if a.run:
            assert ram.start >= 9.0, f"free RAM {ram.start:.1f} GB < 9 GB"
            code = run(a)
    if a.run:
        print(f"RAM: free at start {ram.start:.2f} GB, lowest {ram.low:.2f} GB (drop {ram.start - ram.low:.2f} GB, whole machine), {time.time() - t0:.0f} s", flush=True)
    if a.read:
        d = ROOT / a.out_dir if a.out_dir else P27
        emit(read(d), d / "result.txt")
    sys.exit(code)


if __name__ == "__main__":
    main()

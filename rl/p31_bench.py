"""Plan row P31 (evaluation only): at the turns where U1 passed up a known one-turn knockout, does taking it win more under U1's own play?

P29 (rl/p29_bench.py, runs/P29/G) found U1 (runs/P21/U1/model_st3.pt) declining known knockouts on D8o's untimed bench. P31 replays those games
(deterministic: P29's replay matched D8o's greedy cells 736 of 736) and, at the lists' first asked main-phase decision of each sampled turn,
on the true state: labels the options as P29 does (K = the first moves whose line takes a known knockout); a_take = the move in K the
policy ranks highest, a_dec = the move U1 played; runs D8o's search once there (k 64, 4 CRN re-deals, leaf 'minus'); and plays a_take and a_dec
on 8 shared re-deals, greedy U1 on both seats to the game's end (env/remote_worker.js koBranchCatch, driver flag `--ko-branch`).
Calibration: turns where U1 took a known knockout (a_take = a_dec, read against the best-ranked move that takes no Prize).

  .venv/Scripts/python -m rl.p31_bench --targets [--seed 21|22] [--bodies 0] [--n-declined 500] [--n-taken 200] [--out-dir runs/P31]
  .venv/Scripts/python -m rl.p31_bench --run --seed 21|22 [--workers 14] [--limit-bodies n] [--out-dir runs/P31]
  .venv/Scripts/python -m rl.p31_bench --check [--out-dir runs/P31]     the pipeline check (exit 1 on failure)
  .venv/Scripts/python -m rl.p31_bench --read [--out-dir runs/P31]      the readout and the bands (<out-dir>/result.txt)
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np

from rl.energy_bench import DEALS, OUT, SEEDS
from rl.outcome_head import emit

ROOT = Path(__file__).resolve().parent.parent
P29 = ROOT / "runs/P29"
PILOT = "runs/P21/U1/model_st3.pt"
BODIES = "0,1,2,4"
GAME_FAULT, LINE_FAULT, CHECK_FAULT = 0.02, 0.005, 0.005
BOOT, STRONG = 1000, 0.25
BUCKETS = ((1, 2), (3, 4), (5, 6))


def p29_games(idx: int, bodies=None) -> list:
    """P29's G cell games of the lists' field at deal-seed index idx that are usable (no error, no cut, with a koTrace)."""
    f = P29 / "G" / f"s{idx}.json"
    rs = [x for x in json.loads(f.read_text(encoding="utf-8"))["results"] if x["f"] == "lists" and x["k"] == 0]
    return [x for x in rs if not x["error"] and x.get("w") != -1 and x.get("koTrace") is not None and (bodies is None or x["b"] in bodies)]


def job_seed(spec: dict, idx: int, x: dict) -> int:
    """energy_bench's job seed of a lists-field game (field index 0): the game's identity in the worker."""
    oi = spec["bodies"][x["b"]]["fields"]["lists"].index(x["o"])
    return SEEDS[idx] * 1000003 + ((x["b"] * 2) * 40 + oi) * DEALS + x["d"]


def targets(idx: int, d: Path, bodies, n_declined: int, n_taken: int) -> None:
    """Writes <d>/targets-s<idx>.json: n_declined of the lists' declined known-knockout turns and n_taken of its taken ones, at random."""
    spec = json.loads((OUT / "spec.json").read_text(encoding="utf-8"))
    pool = {"declined": [], "taken": []}
    for x in p29_games(idx, bodies):
        s = x["koTrace"].get(str(x["seat"]))
        for turn, known, _, took in (s["turns"] if s else []):
            if known == 1:
                pool["taken" if took > 0 else "declined"].append((job_seed(spec, idx, x), turn, x["b"], x["o"], x["d"]))
    rng = np.random.default_rng(idx)
    chosen = []
    for kind, n in (("declined", n_declined), ("taken", n_taken)):
        p = pool[kind]
        chosen += [(*p[i], kind) for i in sorted(rng.choice(len(p), size=min(n, len(p)), replace=False))]
    t, meta = {}, {}
    for seed, turn, b, o, dl, kind in chosen:
        t.setdefault(str(seed), []).append([turn, kind])
        meta[str(seed)] = [b, o, dl]
    d.mkdir(parents=True, exist_ok=True)
    (d / f"targets-s{idx}.json").write_text(json.dumps({"idx": idx, "targets": t, "meta": meta}), encoding="utf-8")
    print(f"P31 targets s{idx}: declined {len(pool['declined'])} in the pool, taken {len(pool['taken'])}; sampled "
          f"{sum(k == 'declined' for *_, k in chosen)} + {sum(k == 'taken' for *_, k in chosen)} turns in {len(t)} games -> {d / f'targets-s{idx}.json'}", flush=True)


def run(a) -> None:
    """energy_bench's run on D8o's G bench for the games holding targets, with the worker's koBranch at the target turns."""
    import rl.energy_bench as eb
    bodies = ",".join(BODIES.split(",")[: a.limit_bodies or None])
    tf = (ROOT / a.out_dir / f"targets-s{a.seed}.json").relative_to(ROOT)
    argv = ["--run", "--seed", str(a.seed), "--bodies", bodies, "--fields", "lists", "--deals", "8", "--levels=0", "--clock", "0", "--workers", str(a.workers),
            "--pilot", PILOT, "--ko-branch", str(tf), "--out-dir", a.out_dir]
    print(f"P31: rl.energy_bench {' '.join(argv)}", flush=True)
    eb.main(argv)


def cell(d: Path, idx: int):
    f = d / f"s{idx}.json"
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else None


def faults(c: dict) -> list:
    """STOP lines: game errors over 2%, branch or label line errors over 0.5%."""
    out, rs = [], c["results"]
    if rs and sum(x["error"] for x in rs) > GAME_FAULT * len(rs):
        out.append(f"STOP: game errors {sum(x['error'] for x in rs)} of {len(rs)}, over 2%")
    lines = sum(s["labelLines"] + s["branchLines"] for s in c.get("koStats", []))
    errs = sum(s["labelErrs"] + s["branchErrs"] for s in c.get("koStats", []))
    if lines and errs > LINE_FAULT * lines:
        out.append(f"STOP: line errors {errs} of {lines}, over 0.5%")
    return out


def check(d: Path) -> int:
    """(a) the chosen option on a plain clone, to the end, against the replay's winner and ending; (b) the replayed games against P29's G cells."""
    ok, seen = True, 0
    for idx in (21, 22):
        c = cell(d, idx)
        if not c:
            continue
        seen += 1
        ck = c.get("koCheck", [])
        n, match, errs = sum(x["n"] for x in ck), sum(x["match"] for x in ck), sum(x["errors"] for x in ck)
        bad = [b for x in ck for b in x["bad"]][:5]
        ref = {(x["b"], x["o"], x["d"]): (x["w"], x["ending"]) for x in json.loads((P29 / "G" / f"s{idx}.json").read_text(encoding="utf-8"))["results"]
               if x["f"] == "lists" and x["k"] == 0}
        mine = [x for x in c["results"] if x["k"] == 0]
        diff = [(x["b"], x["o"], x["d"]) for x in mine if ref.get((x["b"], x["o"], x["d"])) != (x["w"], x["ending"])]
        good = n >= min(20, len(c.get("koBranch", []))) and n - match <= CHECK_FAULT * n and len(diff) <= CHECK_FAULT * len(mine) and bool(mine)
        print(f"P31 pipeline check s{idx}: a_dec continued with no re-deal against the replay's winner and ending: {match} of {n} match ({errs} errors, bad {bad}) | "
              f"{len(mine)} replayed games against P29's G cells: {len(diff)} differ in winner or ending (bad {diff[:10]}) | {'passed' if good else 'FAILED'}", flush=True)
        ok &= good
        for s in faults(c):
            print(s, flush=True)
            ok = False
    if not seen:
        print("P31 pipeline check: no cell file", flush=True)
    return 0 if ok and seen else 1


def cmean(v, g):
    """Mean of v pooled over decisions with a bootstrap SE clustered by game g (1000 draws, default_rng(0)): (mean, SE, n)."""
    v = np.asarray(v, float)
    if not len(v):
        return float("nan"), float("nan"), 0
    ids, inv = np.unique(g, return_inverse=True)
    s, n = np.bincount(inv, weights=v), np.bincount(inv).astype(float)
    idx = np.random.default_rng(0).integers(len(ids), size=(BOOT, len(ids)))
    return float(v.mean()), float((s[idx].sum(1) / n[idx].sum(1)).std(ddof=1)) if len(ids) > 1 else float("nan"), len(v)


def prep(r: dict):
    """One caught decision's measures: D_take, D_V, the half means, or None where no re-deal pair is usable."""
    q, v = r["q"], r["v"]
    ok = [i for i in range(len(q["take"])) if q["take"][i] is not None and q["dec"][i] is not None]
    if not ok:
        return None
    dq = {i: q["take"][i] - q["dec"][i] for i in ok}
    dv = np.mean([v["take"][i] - v["dec"][i] for i in ok])
    half = [np.mean([dq[i] for i in ok if (i < 4) == (h == 0)]) if any((i < 4) == (h == 0) for i in ok) else np.nan for h in (0, 1)]
    return {**r, "D": float(np.mean(list(dq.values()))), "DV": float(dv), "half": half}


def fm(m: tuple) -> str:
    return f"{m[0]:+.3f} (SE {m[1]:.3f}, n {m[2]})"


def block(rs: list, tag: str) -> tuple:
    """The readout lines of one sample of declined decisions (rs: prep'd rows) and its D_take triple."""
    if not rs:
        return [f"  {tag}: no decisions"], (float("nan"), float("nan"), 0)
    g = [r["seed"] for r in rs]
    D = np.array([r["D"] for r in rs])
    m = cmean(D, g)
    L = [f"  {tag}: {len(rs)} decisions in {len(set(g))} games | mean D_take {fm(m)} | share above 0 {fm(cmean(D > 0, g))} (below 0: {float((D < 0).mean()):.3f}, zero {float((D == 0).mean()):.3f})"]
    DV = np.array([r["DV"] for r in rs])
    st = np.abs(D) >= STRONG
    agree = np.sign(DV[st]) == np.sign(D[st])
    L.append(f"    mean D_V {fm(cmean(DV, g))} | sign agreement of D_V with D_take where |D_take| >= {STRONG}: "
             f"{fm(cmean(agree.astype(float), np.array(g)[st]))}")
    H = np.array([r["half"] for r in rs])
    both = ~np.isnan(H).any(1) & (H[:, 0] != 0) & (H[:, 1] != 0)
    L.append(f"    split-half sign reliability of D_take (re-deals 1-4 against 5-8, both halves nonzero): "
             f"{fm(cmean((np.sign(H[both, 0]) == np.sign(H[both, 1])).astype(float), np.array(g)[both]))}")
    p0 = np.array([r["p0"] for r in rs])
    by = [f"Prizes needed {lo}-{hi}: {fm(cmean(D[(p0 >= lo) & (p0 <= hi)], np.array(g)[(p0 >= lo) & (p0 <= hi)]))}" for lo, hi in BUCKETS]
    do = np.array([r["gameEnding"] == "deck-out" for r in rs])
    by += [f"game ended by deck-out {fm(cmean(D[do], np.array(g)[do]))}", f"not by deck-out {fm(cmean(D[~do], np.array(g)[~do]))}"]
    L.append("    D_take by " + " | ".join(by))
    ends = {}
    for o in ("take", "dec"):
        e = [x for r in rs for x in r["end"][o] if x is not None]
        ends[o] = ", ".join(f"{k} {sum(x == k for x in e) / len(e):.3f}" for k in ("prizes", "deck-out", "no-pokemon")) + f" (of {len(e)} lines)"
    L.append(f"    branch endings: a_take {ends['take']} | a_dec {ends['dec']}")
    return L, m


def verdict(m: tuple) -> str:
    return "R-take-pays" if m[0] > 2 * m[1] else "R-decline-pays" if m[0] < -2 * m[1] else "between"


def read(d: Path) -> list:
    L = ["P31: at the lists' declined known-knockout turns of U1 (runs/P21/U1/model_st3.pt, P29's G cells, deal seeds 9701 and 9702), a_take (the best-ranked move "
         "taking a known knockout) against a_dec (the move played) on 8 shared re-deals to the game's end, untimed; Q win 1, loss 0, draw or cut 0.5, deck-out win 1; "
         "D_take = mean Q(a_take) - mean Q(a_dec); SEs bootstrap over games",
         "P31 S's search leaf: minus the opponent's value at the first decision after the own turn (end-of-own-turn); one leaf",
         "P31 caveat: the continuations are greedy U1 on both sides, so a stall equilibrium among greedy players need not hold among searched ones"]
    M = {}
    for idx in (21, 22):
        c = cell(d, idx)
        if not c:
            L.append(f"s{idx} ({SEEDS[idx]}): not run")
            continue
        L += faults(c)
        rows = c.get("koBranch", [])
        sk = {}
        for r in rows:
            if r.get("skip"):
                sk[(r["kind"], r["skip"])] = sk.get((r["kind"], r["skip"]), 0) + 1
        tg = json.loads((d / f"targets-s{idx}.json").read_text(encoding="utf-8"))["targets"]
        L.append(f"s{idx} ({SEEDS[idx]}): {len(c['results'])} games replayed, {sum(x['error'] for x in c['results'])} errors | targets {sum(len(v) for v in tg.values())}, "
                 f"caught {len(rows)} | skipped {dict(sorted(sk.items())) or 'none'} | decisions with a search error {sum('sError' in r for r in rows)}")
        P = [p for p in map(prep, [r for r in rows if not r.get("skip")]) if p]
        dec = [p for p in P if p["kind"] == "declined"]
        tak = [p for p in P if p["kind"] == "taken"]
        S = [p for p in dec if "sDeclines" in p]
        sd = [p for p in S if p["sDeclines"]]
        L.append(f"  S (search, k 64, 4 CRN re-deals, leaf 'minus') also declines at {len(sd)} of {len(S)} declined decisions"
                 + (f" ({len(sd) / len(S):.3f})" if S else ""))
        for tag, rs in (("declined, full sample", dec), ("declined, S also declines", sd)):
            b, M[(idx, tag)] = block(rs, tag)
            L += b
        L += block(tak, "taken (calibration: taking against the best-ranked non-Prize move), beside")[0]
    for tag, name in (("declined, full sample", "full sample"), ("declined, S also declines", "S-also-declines subset")):
        seeds = [i for i in (21, 22) if (i, tag) in M]
        vs = [verdict(M[(i, tag)]) for i in seeds]
        band = vs[0] if len(set(vs)) == 1 and len(seeds) == 2 else "between" if seeds else "not run"
        L.append(f"P31 band ({name}): {band} | " + "; ".join(f"{SEEDS[i]}: {v}, mean D_take {M[(i, tag)][0]:+.3f} vs 2 SE {2 * M[(i, tag)][1]:.3f}" for i, v in zip(seeds, vs))
                 + ("" if len(seeds) == 2 else " | one seed only: not the band's two") + " | R-take-pays: mean D_take > 2 SE, R-decline-pays: < -2 SE, between otherwise, at both seeds")
    return L


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--targets", action="store_true")
    ap.add_argument("--run", action="store_true")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--read", action="store_true")
    ap.add_argument("--seed", type=int, choices=(21, 22), help="deal-seed index (21 is 9701, 22 is 9702); --targets without it writes both")
    ap.add_argument("--workers", type=int, default=14)
    ap.add_argument("--limit-bodies", type=int, default=0, help="the first n of bodies 0,1,2,4 (the smoke test: 1)")
    ap.add_argument("--bodies", help="--targets: only these spec bodies' games (the smoke test: 0)")
    ap.add_argument("--n-declined", type=int, default=500)
    ap.add_argument("--n-taken", type=int, default=200)
    ap.add_argument("--out-dir", default="runs/P31")
    a = ap.parse_args(argv)
    d = ROOT / a.out_dir
    if a.targets:
        for idx in ([a.seed] if a.seed else (21, 22)):
            targets(idx, d, {int(b) for b in a.bodies.split(",")} if a.bodies else None, a.n_declined, a.n_taken)
    if a.run:
        run(a)
    if a.check:
        sys.exit(check(d))
    if a.read:
        emit(read(d), d / "result.txt")
    if not (a.targets or a.run or a.check or a.read):
        sys.exit(__doc__)


if __name__ == "__main__":
    main()

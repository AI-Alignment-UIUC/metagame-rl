"""Plan row D8o (research 15:45 CT 12-04 after P24 and P27; approved with one change, the auditor's A236 note 15:46 CT): on the spec's
untimed game, does the human-free base U1 (runs/P21/U1/model_st3.pt, P21's stage-3 checkpoint) price the lists nearer their own Energy
count when it searches one step over its own value (S) than when it plays greedy (G), on the same deals? D8n's bench but for the
pilot and the clock: D8d's 4 lists at -4, 0, +4 and +8 basic Energy in D8d's field, 8 deals a field deck, deal seed 9701 (energy_bench's
index 21), untimed; S is energy_bench's full-width searched judge (k 64, 4 CRN re-deals, max 40 steps) with the recipe's own probe leaf
('minus', no outcome head, as D8n and P27; U1 is paid 1 for a deck-out win, so its game is zero-sum and the leaf reads the right side).
Games cut at the engine's step limit are left out of every score and counted. Evaluation only.

  .venv/Scripts/python -m rl.d8o_bench --run <rl.energy_bench --run arguments>   the searched arm (leaf 'minus', no head)
  .venv/Scripts/python -m rl.d8o_bench --check                                   the pipeline check's cells (runs/D8o/check), read
  .venv/Scripts/python -m rl.d8o_bench --h2h --seed 9201 [--deadline t]          S against G on the lists' mirrors, untimed
  .venv/Scripts/python -m rl.d8o_bench --read
"""
import json
import math
import sys
import time
from pathlib import Path

import numpy as np

from rl.outcome_head import emit

ROOT = Path(__file__).resolve().parent.parent
D8O = ROOT / "runs/D8o"
PILOT = "runs/P21/U1/model_st3.pt"
S_IDX = 21                                   # energy_bench's deal-seed index 21 -> 9701 (D8n's, D8m's A150 deals)
LV = (-4, 0, 4, 8)
PAIRS = ((0, 4), (0, -4), (4, 8))
LAB = {(0, 4): "+4 minus 0", (0, -4): "-4 minus 0", (4, 8): "+8 minus +4"}
AA, BOOT = 0.56, 1000
D8N_BESIDE = "D8n's A150 at the clock: +4 minus 0 +0.0156, -4 minus 0 -0.0639 (#1466)"


def run(argv: list) -> None:
    """energy_bench's run with the searched player's leaf set to the recipe's own ('minus') and no outcome head (D8n's run)."""
    import rl.energy_bench as eb
    import rl.outcome_head as oh
    eb.FULL = {**eb.FULL, "leaf": "minus"}
    oh.wrap = lambda model, head: model
    print(f"D8o: rl.energy_bench {' '.join(argv)} | search {eb.FULL} (the recipe's own probe leaf, no head)", flush=True)
    eb.main(argv)


def rows(arm: str) -> list:
    """All rows of an arm's cell files (S: one file a stage; G: one file), the 4 lists in their field, with errors kept for counting."""
    out = []
    for f in sorted((D8O / arm).glob("*.json")):
        c = json.loads(f.read_text(encoding="utf-8"))
        out += [dict(x, file=f.name) for x in c["results"] if x["f"] == "lists"]
    return out


def cells(rs: list) -> dict:
    """{list body: {(opponent, deal): {level: score}}}, games with an error or cut at the step limit left out."""
    c = {}
    for x in rs:
        if x["error"] or x.get("w") == -1:
            continue
        c.setdefault(x["b"], {}).setdefault((x["o"], x["d"]), {})[x["k"]] = x["s"]
    return c


def pair_diff(c: dict, a: int, b: int):
    """The lists' score at level b minus level a, paired by deal over the 4 lists: (per-deal values, keys)."""
    vals, keys = [], []
    for bi, deals in c.items():
        for k, dl in deals.items():
            if a in dl and b in dl:
                vals.append(dl[b] - dl[a])
                keys.append((bi, k))
    return np.array(vals), keys


def mse(v):
    return (float(v.mean()), float(v.std(ddof=1) / math.sqrt(len(v)))) if len(v) > 1 else (float("nan"), float("nan"))


def e_fit(cs: dict, cg: dict):
    """E per arm: each list's quadratic vertex over the 4 levels (its peak clamped to -4..+8, energy_bench's vertex_on), averaged
    over the lists, on the deals full in both arms; deal-clustered bootstrap with the same draws for both arms (paired)."""
    from rl.energy_bench import vertex_on
    full = lambda dl: all(q in dl for q in LV)
    common = {bi: sorted(k for k in cs.get(bi, {}) if full(cs[bi][k]) and full(cg.get(bi, {}).get(k, {}))) for bi in set(cs) | set(cg)}
    common = {bi: v for bi, v in common.items() if len(v) >= 10}
    if len(common) < 4:
        return None
    rng = np.random.default_rng(0)
    idx = {bi: [rng.integers(len(v), size=len(v)) for _ in range(BOOT)] for bi, v in common.items()}

    def E(c, boot=None):
        vs = []
        for bi, ks in common.items():
            M = np.array([[c[bi][k][q] for q in LV] for k in ks])
            vs.append(vertex_on(LV, dict(zip(LV, (M if boot is None else M[idx[bi][boot]]).mean(0))))[0])
        return float(np.mean(vs)), sum(v >= 7.99 for v in vs)
    (es, edge_s), (eg, edge_g) = E(cs), E(cg)
    bs = np.array([E(cs, b)[0] for b in range(BOOT)])
    bg = np.array([E(cg, b)[0] for b in range(BOOT)])
    return es, eg, bs, bg, sum(len(v) for v in common.values()), edge_s, edge_g


def length_line(rs: list) -> str:
    t = np.array([x["t"] for x in rs if x.get("t") is not None and not x["error"]], float)
    st = np.array([x["st"] for x in rs if x.get("st") is not None and not x["error"]], float)
    return f"game turns mean {t.mean():.1f} (95th percentile {np.percentile(t, 95):.0f}), decisions mean {st.mean():.1f}" if len(t) else "no length stored"


def endings_line(rs: list, k: int) -> str:
    g = [x for x in rs if x["k"] == k and not x["error"]]
    n = max(len(g), 1)
    cnt = {}
    for x in g:
        e = "cut" if x.get("w") == -1 else ("draw" if x.get("w") == 0 else (x.get("ending") or "none"))
        cnt[e] = cnt.get(e, 0) + 1
    return f"{k:+d}: " + ", ".join(f"{e} {v / n:.3f}" for e, v in sorted(cnt.items())) + f" ({len(g)})"


def h2h(seed: int, workers: int = 14, deadline: float = 0, deals: int = 0, lists: int = 0) -> None:
    """S against G on the lists' mirrors, untimed: each of practice_bench's 8 lists against itself, U1 searched (slot 0, k 64) against
    U1 with a one-candidate search (slot 1, k 1: its top move, so greedy), seats alternating, 56 deals a list (practice_bench's H2H_DEALS).
    One list at a time, stopping at a list boundary after `deadline`."""
    from rl import limits
    from rl import practice_bench as pb
    from rl.energy_bench import FULL
    from rl.gpu_matrix import canon_of, chain_of, history_of, load_policy, shards_for
    from rl.remote import RemotePool
    out = D8O / f"h2h-s{seed}.json"
    cell = json.loads(out.read_text(encoding="utf-8")) if out.exists() else {"seed": seed, "done": [], "results": []}
    L, _ = pb.lists_and_copies()
    n = len(pb.LISTS)
    decks = [{"name": L[i]["name"] + " (S)", "cards": L[i]["cards"]} for i in pb.LISTS] + [{"name": L[i]["name"] + " (G)", "cards": L[i]["cards"]} for i in pb.LISTS]
    slots = [0] * n + [1] * n
    workers = limits.cap_workers(workers)
    limits.apply("cuda", workers)
    model, _ = load_policy(PILOT, "cuda")
    models = {0: model, 1: model}
    js = {**FULL, "leaf": "minus", "bySlot": {"1": {"k": 1, "dets": 1}}}
    rp = RemotePool(workers)
    rp.pace = 0.25
    try:
        for li in range(lists or n):
            if li in cell["done"]:
                continue
            if (ROOT / "runs" / "GPU-PAUSE").exists() or (deadline and time.time() > deadline):
                print("D8o h2h: stopping at a list boundary (GPU-PAUSE or the deadline)", flush=True)
                break
            jobs = [{"i": li, "j": n + li, "iSeat": 1 + d % 2, "seed": seed * 1000003 + li * 1000 + d, "search": True} for d in range(deals or pb.H2H_DEALS)]
            replies = []
            for shards in shards_for(jobs, workers, keyed=True):
                msgs = [{"cmd": "games", "encoding": "tokens", "decks": decks, "slots": slots, "jobs": s, "greedy": True, "concurrency": 64,
                         "valueAtTurn": 0, "history": history_of(models), "chain": chain_of(models), "canon": canon_of(models), "roundTurns": 0,
                         "judgeSearch": {**js, "seed": (seed * 7919 + li) * 64 + w}} for w, s in enumerate(shards)]
                replies += rp.collect(msgs, models, "cuda")
            res = [{"list": pb.LISTS[li], "iSeat": r["iSeat"], "winner": r["winner"], "ending": r.get("ending"), "error": bool(r.get("error"))}
                   for rep in replies for r in rep["results"]]
            cell["results"] += res
            cell["done"].append(li)
            out.write_text(json.dumps(cell), encoding="utf-8")
            print(time.strftime("%Y-%m-%d %H:%M:%S ") + f"D8o h2h s{seed}: list {li} done, {len(res)} games, {sum(x['error'] for x in res)} errors", flush=True)
    finally:
        rp.close()


def h2h_line() -> str:
    dec = won = games = err = 0
    for f in sorted(D8O.glob("h2h-s*.json")):
        c = json.loads(f.read_text(encoding="utf-8"))
        for x in c["results"]:
            games += 1
            err += x["error"]
            if not x["error"] and x["winner"] in (1, 2):
                dec += 1
                won += x["winner"] == x["iSeat"]
    if not dec:
        return "beside: S against G head to head not played"
    h = won / dec
    return f"beside: S against G head to head on the lists' mirrors, untimed: {h:.4f} (SE {math.sqrt(h * (1 - h) / dec):.4f}; {dec} decisive of {games} games, {err} errors)"


def check() -> int:
    """The pipeline check on runs/D8o/check: S's smoke cells (body 0, level 0, 1 deal: 23 games) end without error, its lines end
    without error and its search ran; G's smoke twice gives identical games (the greedy arm is deterministic, so S with search off is G)."""
    ok = True
    s = json.loads((D8O / "check" / "S.json").read_text(encoding="utf-8"))
    ss = s.get("search_stats", {})
    errs = sum(x["error"] for x in s["results"])
    g1 = {(x["o"], x["d"], x["k"]): (x["w"], x["ending"], x["t"], x["st"]) for x in json.loads((D8O / "check" / "G1.json").read_text(encoding="utf-8"))["results"]}
    g2 = {(x["o"], x["d"], x["k"]): (x["w"], x["ending"], x["t"], x["st"]) for x in json.loads((D8O / "check" / "G2.json").read_text(encoding="utf-8"))["results"]}
    same = sum(g1[k] == g2.get(k) for k in g1)
    ok = errs == 0 and ss.get("lineErrors", 0) == 0 and ss.get("lines", 0) > 0 and same == len(g1) and len(g1) >= 20
    print(f"D8o pipeline check: S smoke {len(s['results'])} games, {errs} errors, search lines {ss.get('lines', 0)}, line errors {ss.get('lineErrors', 0)}, "
          f"cut at maxSteps {ss.get('capped', 0)} | G smoke run twice: {same} of {len(g1)} games identical (winner, ending, turns, steps): "
          f"{'passed' if ok else 'FAILED'}")
    return 0 if ok else 1


def read() -> list:
    from rl import p23_bench
    L = [f"D8o: U1 ({PILOT}) searched (S: full width, k 64, 4 CRN re-deals, the probe leaf 'minus', no head) against U1 greedy (G) on D8d's 4 "
         f"lists at -4, 0, +4, +8 in their field, 8 deals a field deck, deal seed 9701, untimed; games cut at the step limit left out; one "
         f"checkpoint, seed 9701 first"]
    if (D8O / "check" / "S.json").exists():
        import contextlib
        import io
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            check()
        L.append(buf.getvalue().strip())
    RS, RG = rows("S"), rows("G")
    cs, cg = cells(RS), cells(RG)
    for arm, R in (("S", RS), ("G", RG)):
        if not R:
            L.append(f"{arm}: not run")
            continue
        cut = sum(x.get("w") == -1 for x in R)
        L.append(f"{arm}: {len(R)} games, {sum(x['error'] for x in R)} errors, {cut} cut at the step limit ({cut / len(R):.4f}) | {length_line(R)}")
        L.append(f"{arm} endings of the lists' games by level: " + " | ".join(endings_line(R, k) for k in LV if any(x['k'] == k for x in R)))
        tr = [x for x in R if x["k"] == 0 and not x["error"] and x.get("deckTrace")]
        if tr:
            m = p23_bench.stats(tr)
            L.append(f"{arm} level 0, P23's trace: (a) restraint {m['a']:.4f} (SE {m['se_a']:.4f}; {m['num']} of {m['den']} decisions) | (b) exposure "
                     f"{m['b']:.4f} (SE {m['se_b']:.4f}) | probes {m['probes']}, probe errors {m['perr']}")
    diffs = {}
    for a, b in PAIRS:
        for arm, c in (("S", cs), ("G", cg)):
            v, _ = pair_diff(c, a, b)
            diffs[(arm, a, b)] = mse(v) + (len(v),)
        vs, ks = pair_diff(cs, a, b)
        vg, kg = pair_diff(cg, a, b)
        common = sorted(set(ks) & set(kg))
        ds = {k: v for k, v in zip(ks, vs)}
        dg = {k: v for k, v in zip(kg, vg)}
        sg = np.array([ds[k] - dg[k] for k in common])
        diffs[("S-G", a, b)] = mse(sg) + (len(sg),)
        L.append(f"{LAB[(a, b)]}: S {diffs[('S', a, b)][0]:+.4f} (SE {diffs[('S', a, b)][1]:.4f}; {diffs[('S', a, b)][2]} deals) | G {diffs[('G', a, b)][0]:+.4f} "
                 f"(SE {diffs[('G', a, b)][1]:.4f}; {diffs[('G', a, b)][2]} deals) | S minus G {diffs[('S-G', a, b)][0]:+.4f} (SE {diffs[('S-G', a, b)][1]:.4f}; "
                 f"{diffs[('S-G', a, b)][2]} deals)")
    L.append("beside: " + D8N_BESIDE)
    ef = e_fit(cs, cg)
    if ef:
        es, eg, bs, bg, n, edge_s, edge_g = ef
        se = float(np.std(bs - bg, ddof=1))
        lo_s, hi_s = np.percentile(bs, [2.5, 97.5])
        lo_g, hi_g = np.percentile(bg, [2.5, 97.5])
        L.append(f"E (the auditor's change): S {es:+.2f} (95% {lo_s:+.2f} to {hi_s:+.2f}; {edge_s} of 4 lists at the +8 edge) | G {eg:+.2f} (95% {lo_g:+.2f} to "
                 f"{hi_g:+.2f}; {edge_g} of 4 at the edge) | E_S minus E_G {es - eg:+.2f} (SE {se:.2f}; {n} deals, paired by deal)")
    L.append(h2h_line())
    need = [("S", 0, 4), ("S", 0, -4), ("G", 0, 4), ("S-G", 0, 4)]
    if ef is None or any(math.isnan(diffs[k][1]) for k in need):
        L.append("D8o band: not read (an arm or a level missing)")
        return L
    sp4, sp4se = diffs[("S", 0, 4)][:2]
    sm4, sm4se = diffs[("S", 0, -4)][:2]
    gp4, gp4se = diffs[("G", 0, 4)][:2]
    sgp4, sgp4se = diffs[("S-G", 0, 4)][:2]
    de, dese = es - eg, se
    near = (not sp4 > 2 * sp4se) and sm4 < -2 * sm4se and (gp4 > 0 or sgp4 < -2 * sgp4se)
    moves = de < -(2 * dese + AA) and sp4 > 0
    high = sp4 > 2 * sp4se and abs(de) <= 2 * dese + AA
    tags = [t for t, f in (("R-search-near", near), ("R-search-moves", moves), ("R-search-high", high)) if f]
    band = " and ".join(tags) + (" (both printed)" if len(tags) > 1 else "") if tags else "between, no claim"
    L.append(f"D8o band (seed 9701; an effect band is a lead until seed 9702): {band} | S +4 minus 0 {sp4:+.4f} (2 SE {2 * sp4se:.4f}), S -4 minus 0 {sm4:+.4f} "
             f"(2 SE {2 * sm4se:.4f}), G +4 minus 0 {gp4:+.4f}, S minus G on +4 minus 0 {sgp4:+.4f} (2 SE {2 * sgp4se:.4f}) | E_S minus E_G {de:+.2f} "
             f"(R-search-moves below {-(2 * dese + AA):+.2f}; R-search-high within {2 * dese + AA:.2f})")
    return L


def main(argv=None) -> None:
    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] == ["--run"]:
        run(argv)
    elif argv[:1] == ["--check"]:
        sys.exit(check())
    elif argv[:1] == ["--h2h"]:
        import argparse
        ap = argparse.ArgumentParser()
        ap.add_argument("--seed", type=int, default=9201)
        ap.add_argument("--workers", type=int, default=14)
        ap.add_argument("--deadline", type=float, default=0)
        ap.add_argument("--deals", type=int, default=0, help="the smoke test only")
        ap.add_argument("--lists", type=int, default=0, help="the smoke test only")
        ap.add_argument("--out", default="", help="the smoke test only")
        a = ap.parse_args(argv[1:])
        global D8O
        if a.out:
            D8O = ROOT / a.out
            D8O.mkdir(parents=True, exist_ok=True)
        h2h(a.seed, a.workers, a.deadline, a.deals, a.lists)
    elif argv[:1] == ["--read"]:
        emit(read(), D8O / "result.txt")
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()

"""The lists against their own swapped copies (plan rows V2, P3, S1): each of the 24 lists plays saved variants of
itself (4 Trainers out for 4 Energy, "minus"; 4 Energy out for 4 Trainers, "plus"), one pilot on both seats, deals
keyed by the list so every variant of a list sees the same deals, seats alternating. M is the lists' share of decisive
games, averaged over lists. Evaluation only: the lists never reach training (charter §1).

The cell runner and the readout are copied from the archived notes/scripts-archive/c193_run.py (C193, log #969), cut to
what the rows need; lists and variants are the files C193 saved, in runs/baseline/lists-4T4E/.

  .venv/Scripts/python -m rl.swap_bench --out runs/V2/fresh-s1.json --variants runs/baseline/lists-4T4E/variants_s1.json \
      --game-seed 2931 --clock 20-45
  .venv/Scripts/python -m rl.swap_bench --read runs/V2/fresh-s1.json runs/V2/fresh-s2.json
  .venv/Scripts/python -m rl.swap_bench --match runs/V2/same-s1.json <archived cell>
  .venv/Scripts/python -m rl.swap_bench --compare new1.json,new2.json ref1.json,ref2.json
"""
import argparse
import hashlib
import json
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "runs" / "baseline" / "lists-4T4E"
PILOT = "runs/baseline/C49-sd/model_it00199.pt"
ENDINGS = ("time", "prizes", "deck-out", "no-pokemon")


def hold(log) -> None:
    """At every chunk boundary (charter §5.10): stop on runs/GPU-PAUSE (the cell file keeps the finished chunks and the
    same command resumes it); wait while free RAM is under 2 GB or GPU memory over 80%."""
    sys.path.insert(0, str(ROOT / "notes" / "scripts"))
    import loop
    while True:
        if (ROOT / "runs" / "GPU-PAUSE").exists():
            log("GPU-PAUSE: saved, stopping at a chunk boundary")
            sys.exit(5)
        torch = sys.modules.get("torch")                 # this process's own cache must not count against it: a full-width cell
        if torch is not None and torch.cuda.is_available():   # held on its own 12.7 GB at its first boundary and never woke (log #1210)
            torch.cuda.empty_cache()
        free, _ = loop.ram_gb()
        g = loop.gpu_mem()
        if free >= 2 and g and g[0] <= 0.8 * g[1]:
            return
        log(f"holding: free RAM {free:.1f} GB, GPU {g}")
        time.sleep(60)


def run(a) -> None:
    from rl import limits
    from rl.gpu_matrix import GpuMatrix, load_policy
    from rl.remote import RemotePool
    from rl.train import round_turns
    out = ROOT / a.out
    out.parent.mkdir(parents=True, exist_ok=True)

    def log(s):
        print(time.strftime("%Y-%m-%d %H:%M:%S ") + f"{out.stem}: {s}", flush=True)

    L = json.loads((DATA / "lists.json").read_text(encoding="utf-8"))[: a.limit or None]
    V = [x for x in json.loads((ROOT / a.variants).read_text(encoding="utf-8"))
         if x["list"] < len(L) and x["dir"] in a.dirs.split(",")]
    assert all(x["legal"] and len(x["cards"]) == 60 for x in V)
    search = json.loads(a.search) if a.search else None
    head = {"variants": a.variants, "game_seed": a.game_seed, "games_a_pair": a.games, "clock": a.clock, "pilot": a.pilot,
            "search": search, "dirs": a.dirs.split(","), "workers": a.workers, "lists": len(L),
            **({"head": a.head} if a.head else {}), **({"key": a.key} if a.key != "list" else {})}
    cell = json.loads(out.read_text(encoding="utf-8")) if out.exists() else None
    if cell and cell["complete"]:
        return log("already complete")
    if cell:
        assert {k: cell[k] for k in head} == head, "the saved cell was run with other settings"
    else:
        cell = {**head, "done_lists": [], "games": 0, "errors": 0, "seconds": 0.0, "lines": 0, "capped": 0,
                "complete": False, "results": []}
    workers = limits.cap_workers(a.workers)
    limits.apply("cuda", workers)
    model, _ = load_policy(a.pilot, "cuda")
    if a.head:                                           # V4: the pilot with the outcome head (rl/outcome_head.py)
        from rl.outcome_head import wrap
        model = wrap(model, a.head)
    rp = RemotePool(workers)
    rp.pace = 0.25                                       # the inference server rests a quarter of each batch (GPU <= 80%)
    try:
        gm = GpuMatrix.attach(model, rp, workers, device="cuda")
        for c0 in range(0, len(L), a.chunk):
            ids = [i for i in range(c0, min(c0 + a.chunk, len(L)))]
            if set(ids) <= set(cell["done_lists"]):
                continue
            hold(log)
            t0 = time.time()
            vs = [x for x in V if x["list"] in ids]
            decks = [L[i] for i in ids] + [{"name": f"{L[x['list']]['name']} {x['dir']} {x['v']}", "cards": x["cards"]} for x in vs]
            pairs = [(ids.index(x["list"]), len(ids) + q) for q, x in enumerate(vs)]
            # deals keyed by the list (every variant of a list on the same deals, as C193), or by the variant (V4: more distinct deals)
            keys = [ids[i] for i, _ in pairs] if a.key == "list" else [x["list"] * 16 + (8 if x["dir"] == "plus" else 0) + x["v"] for x in vs]
            gm.play(decks, a.games, a.game_seed, pairs=pairs, pair_keys=keys, round_turns=round_turns(a.clock), search=search)
            by = {(i, j): x for (i, j), x in zip(pairs, vs)}
            for r in gm.results:
                x = by[(r["i"], r["j"])]
                cell["results"].append({"list": x["list"], "dir": x["dir"], "v": x["v"], "iSeat": r["iSeat"], "winner": r["winner"],
                                        "seed": r["seed"], "ending": r.get("ending"), "turns": r.get("turns"),
                                        "roundT": r.get("roundT"), "steps": r.get("steps"), "error": bool(r.get("error"))})
            st = gm.last.get("search") or {}
            cell["lines"] += st.get("lines", 0)
            cell["capped"] += st.get("capped", 0)
            for q, v in st.items():                      # every search counter, summed over the chunks
                if isinstance(v, (int, float)):
                    cell.setdefault("search_stats", {})[q] = cell.get("search_stats", {}).get(q, 0) + v
            cell["games"] += gm.last["games"]
            cell["errors"] += gm.last["errors"]
            cell["seconds"] = round(cell["seconds"] + time.time() - t0, 1)
            cell["done_lists"] += ids
            cell["complete"] = len(cell["done_lists"]) == len(L)
            out.write_text(json.dumps(cell), encoding="utf-8")
            log(f"lists {ids[0]}-{ids[-1]} done, {cell['games']} games, {cell['errors']} errors, {cell['seconds']:.0f} s"
                + (f", lines {cell['lines']}, capped {cell['capped']}" if search else ""))
            if cell["errors"] > 0.02 * cell["games"]:
                log("STOP: game errors over 2%")
                sys.exit(2)
    finally:
        rp.close()


def load(path: str) -> dict:
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


def stats(d: dict) -> dict:
    """One cell: the end mix (SE of the time share clustered by deal, since every variant of a list shares its deals), and
    M per direction as C193 read it (mean over lists of the list's decisive share; SE with lists fixed, variants random)."""
    r = d["results"]
    n = len(r)
    out = {"games": n, "errors": sum(bool(x.get("error")) for x in r), "deals": len({x["seed"] for x in r})}
    for e in ENDINGS:
        out[e] = sum(x["ending"] == e for x in r) / n
    out["other"] = 1 - sum(out[e] for e in ENDINGS)
    by_deal = {}
    for x in r:
        by_deal.setdefault(x["seed"], []).append(x["ending"] == "time")
    v = np.array([np.mean(g) for g in by_deal.values()])
    out["time_se"] = float(v.std(ddof=1) / np.sqrt(len(v)))
    for dr in ("minus", "plus"):
        vn = {}
        for x in r:
            if x["dir"] == dr and x["winner"] in (1, 2):
                c = vn.setdefault(x["list"], {}).setdefault(x["v"], [0, 0])
                c[0] += x["winner"] == x["iSeat"]
                c[1] += 1
        if len(vn) < 2:
            continue
        share = [sum(w for w, _ in g.values()) / sum(k for _, k in g.values()) for g in vn.values()]
        var_w = sum(np.var([w / k for w, k in g.values()], ddof=1) / len(g) for g in vn.values() if len(g) > 1)
        out[f"M_{dr}"] = float(np.mean(share))
        out[f"M_{dr}_se"] = float(np.sqrt(var_w) / len(vn))
        out[f"decisive_{dr}"] = int(sum(k for g in vn.values() for _, k in g.values()))
    return out


def pooled(paths: list) -> dict:
    """Seeds pooled as C193 did: the mean of the cells' values, SE hypot(se) / n."""
    S = [stats(load(p)) for p in paths]
    out = {}
    for k, se in (("time", "time_se"), ("M_minus", "M_minus_se"), ("M_plus", "M_plus_se")):
        if all(k in s for s in S):
            out[k] = (float(np.mean([s[k] for s in S])), float(np.sqrt(sum(s[se] ** 2 for s in S)) / len(S)), [s[k] for s in S])
    return out


def split(paths: list, bins=((20, 27), (28, 36), (37, 45)), boot: int = 500) -> list:
    """Plan row S0 (no games): stored cells split by the deal's drawn T and by ending. M here is the lists' share of all
    decisive minus games in the bin (pooled over lists: a bin holds too few deals a list for the mean over lists), its SE a
    bootstrap over deals (a deal is shared by a list's variants)."""
    R = [x for p in paths for x in load(p)["results"] if x["dir"] == "minus"]
    if any(x.get("roundT") is None for x in R):
        return ["split: the stored cells do not carry each deal's drawn T"]
    rng = np.random.default_rng(0)

    def m_se(rows):
        by = {}
        for x in rows:
            if x["winner"] in (1, 2):
                c = by.setdefault(x["seed"], [0, 0])
                c[0] += x["winner"] == x["iSeat"]
                c[1] += 1
        a = np.array(list(by.values()), float)
        if len(a) < 2:
            return float("nan"), float("nan"), 0, 0
        bs = [a[rng.integers(len(a), size=len(a))].sum(0) for _ in range(boot)]
        return a[:, 0].sum() / a[:, 1].sum(), float(np.std([b[0] / b[1] for b in bs], ddof=1)), int(a[:, 1].sum()), len(a)

    L = [f"split: {len(paths)} cells, {len(R)} minus games, {len({x['seed'] for x in R})} deals; drawn T from {min(x['roundT'] for x in R)} to {max(x['roundT'] for x in R)}"]
    for lo, hi in list(bins) + [(min(b[0] for b in bins), max(b[1] for b in bins))]:
        rows = [x for x in R if lo <= x["roundT"] <= hi]
        m, se, dec, deals = m_se(rows)
        n = max(len(rows), 1)
        dk = [x for x in rows if x["ending"] == "deck-out"]
        L.append(f"split T {lo}-{hi}: games {len(rows)} deals {deals} decisive {dec} M_minus {m:.4f} (SE {se:.4f}) | ends "
                 + " ".join(f"{e} {sum(x['ending'] == e for x in rows) / n:.4f}" for e in ENDINGS)
                 + f" | deck-outs {len(dk)}: the list decked out in {sum(x['winner'] != x['iSeat'] for x in dk)} ({sum(x['winner'] != x['iSeat'] for x in dk) / max(len(dk), 1):.4f})")
    dec = [x for x in R if x["winner"] in (1, 2)]
    tot = 0.0
    for e in ENDINGS:
        rows = [x for x in dec if x["ending"] == e]
        if not rows:
            continue
        w = sum(x["winner"] == x["iSeat"] for x in rows)
        part = (0.5 * len(rows) - w) / len(dec)             # this ending's share of the deficit 0.5 - (pooled decisive share)
        tot += part
        L.append(f"split ending {e}: decisive {len(rows)} ({len(rows) / len(dec):.4f} of decisive) the lists' share {w / len(rows):.4f} | "
                 f"its part of the deficit {part:+.4f}")
    L.append(f"split: deficit 0.5 - pooled decisive share = {tot:+.4f} (pooled share {0.5 - tot:.4f}; the mean over lists, M_minus, differs slightly)")
    return L


def emit(lines: list) -> None:
    for l in lines:
        print(l)
    print("checksum " + hashlib.sha256("\n".join(lines).encode()).hexdigest()[:12] + f" ({len(lines)} lines)")


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", help="the cell's file; a stopped cell resumes from it")
    ap.add_argument("--variants", default="runs/baseline/lists-4T4E/variants_s1.json")
    ap.add_argument("--game-seed", type=int, default=1)
    ap.add_argument("--clock", default="20-45", help='the round rule\'s cut: "T", or "A-B" drawn per deal')
    ap.add_argument("--search", default="", help="JSON for env/agents.js PolicySearchAgent on both seats (empty: greedy)")
    ap.add_argument("--pilot", default=PILOT)
    ap.add_argument("--head", default="", help="V4: an outcome head (runs/V4/head.pt) on the pilot; the search's \"leaf\" picks the side")
    ap.add_argument("--key", choices=["list", "variant"], default="list", help="what shares deals: a list's variants (C193), or nothing")
    ap.add_argument("--dirs", default="minus,plus")
    ap.add_argument("--games", type=int, default=14, help="deals a pair, even so seats balance")
    ap.add_argument("--chunk", type=int, default=6, help="lists a chunk (the hold and the save are per chunk)")
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--limit", type=int, default=0, help="the first N lists only (a timed pilot)")
    ap.add_argument("--read", nargs="+", help="cell files: print each one's end mix and M")
    ap.add_argument("--match", nargs=2, help="two cells on the same deals: the share of games with the same winner and ending")
    ap.add_argument("--compare", nargs=2, help="two comma-separated groups of cells: pooled difference over combined SE")
    ap.add_argument("--split", nargs="+", help="S0: stored cells split by the deal's drawn T (20-27, 28-36, 37-45) and by ending")
    a = ap.parse_args(argv)
    if a.split:
        emit(split(a.split))
    elif a.read:
        L = []
        for p in a.read:
            d = load(p)
            s = stats(d)
            L.append(f"{Path(p).stem}: games {s['games']} errors {s['errors']} deals {s['deals']} clock {d.get('clock', '20-45 (C193)')} "
                     f"seconds {d['seconds']} complete {d.get('complete', True)}")
            L.append(f"{Path(p).stem}: ends time {s['time']:.4f} (SE {s['time_se']:.4f}) prizes {s['prizes']:.4f} deck-out {s['deck-out']:.4f} "
                     f"no-pokemon {s['no-pokemon']:.4f} other {s['other']:.4f}")
            L.append(f"{Path(p).stem}: " + " ".join(f"M_{dr} {s[f'M_{dr}']:.4f} (SE {s[f'M_{dr}_se']:.4f}, decisive {s[f'decisive_{dr}']})"
                                                     for dr in ("minus", "plus") if f"M_{dr}" in s))
        emit(L)
    elif a.match:
        A, B = ({(x["list"], x["dir"], x["v"], x["seed"], x["iSeat"]): (x["winner"], x["ending"]) for x in load(p)["results"]}
                for p in a.match)
        both = sorted(set(A) & set(B))
        same = sum(A[k] == B[k] for k in both)
        emit([f"match {Path(a.match[0]).stem} vs {Path(a.match[1]).stem}: games {len(A)} and {len(B)}, on the same deal {len(both)}, "
              f"same winner and ending {same} ({same / max(len(both), 1):.4f})"])
    elif a.compare:
        P, Q = (pooled(g.split(",")) for g in a.compare)
        L = []
        for k in P:
            if k in Q:
                d, se = P[k][0] - Q[k][0], float(np.hypot(P[k][1], Q[k][1]))
                L.append(f"compare {k}: new {P[k][0]:.4f} (SE {P[k][1]:.4f}; cells {' '.join(f'{x:.4f}' for x in P[k][2])}) "
                         f"ref {Q[k][0]:.4f} (SE {Q[k][1]:.4f}; cells {' '.join(f'{x:.4f}' for x in Q[k][2])}) "
                         f"diff {d:+.4f} combined SE {se:.4f} z {d / se:+.2f} {'within 2 SE' if abs(d) <= 2 * se else 'OUTSIDE 2 SE'}")
        emit(L)
    else:
        run(a)


if __name__ == "__main__":
    main()

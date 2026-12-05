"""Plan row M0 (evaluation only; Evan's row 149, step 1 of design §M): do the pilot's logit and its one-step value for Scoop Up, Bill and
Computer Search move with the situations that should matter?

States: the pilot (A150, and U1 banded alike, A240 note 3) greedy on both seats in P27's games (V7's lists' level-0 deals, deal seeds 9401 and
9402), at the lists' seat's main-phase decisions with two or more options where a play of Scoop Up, Bill or Computer Search is legal (a hash
coin keeps a share). Each is searched exactly as P27 (env/trainer_search.js: k 64, every legal option, 4 CRN re-deals, greedy to the turn's
end, the default leaf; U1's leaf is valid zero-sum untimed, A150's carries the round rule's offset, fact 12), with the deciding seat's state
facts (`features`, descriptive, used only here). Per card: its logit relative to the mean logit over the legal options (its most likely key),
and its Q1 gain = Q1(card, its best key) - Q1(the policy's choice). Contrasts fixed before the read: Scoop Up, own Active damaged by at least
half its HP against undamaged; Bill, hand of 2 or fewer against 6 or more, deck 20 or more in both; Computer Search, empty Bench and no Basic in
hand against a Bench of 2 or more.

  .venv/Scripts/python -m rl.m0_bench --run --pilot A150 --seed 1 [--limit-bodies 1 --out-dir runs/M0/smoke --workers 4 --p 0.01]
  .venv/Scripts/python -m rl.m0_bench --read [--out-dir runs/M0/smoke]       the readout and the bands (<out-dir>/result.txt)
"""
import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np

from rl.energy_bench import DEALS, OUT as D8, SEEDS
from rl.outcome_head import emit
from rl.p23_bench import DEAL_N, PILOTS
from rl.p27_bench import bare

ROOT = Path(__file__).resolve().parent.parent
M0 = ROOT / "runs/M0"
CARDS = ("Scoop Up", "Bill", "Computer Search")
P_COIN = 0.04                                       # smoke (U1, body 0, 0.02): Bill's small-hand group 4, Computer Search's 8: 0.04 gives about 60 and 130 a seed
GAME_FAULT, LINE_FAULT = 0.02, 0.005
BOOT, MIN_N = 1000, 30


def situation(card: str, f: dict):
    """1 in the card's situation, 0 in its contrast group, None in neither (the row's contrasts, fixed before the read)."""
    if card == "Scoop Up":
        return 1 if f["hp"] and f["dmg"] * 2 >= f["hp"] else 0 if f["dmg"] == 0 else None
    if card == "Bill":
        return None if f["deck"] < 20 else 1 if f["hand"] <= 2 else 0 if f["hand"] >= 6 else None
    return 1 if f["bench"] == 0 and not f["basicInHand"] else 0 if f["bench"] >= 2 else None


def run(a) -> int:
    """One pilot's games on one deal seed with trainerSearch's M0 options; per body into <out-dir>/<pilot>/s<seed>.json (resumable)."""
    from rl import limits
    from rl.gpu_matrix import canon_of, chain_of, history_of, load_policy, shards_for
    from rl.remote import RemotePool
    spec = json.loads((D8 / "spec.json").read_text(encoding="utf-8"))
    gs = SEEDS[a.seed]
    p = a.p if a.p is not None else P_COIN
    assert p is not None, "no coin: pass --p (set from the smoke's counts)"
    out = (ROOT / a.out_dir if a.out_dir else M0) / a.pilot / f"s{a.seed}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    cell = json.loads(out.read_text(encoding="utf-8")) if out.exists() else {
        "seed": a.seed, "pilot": a.pilot, "p": p, "done": [], "games": 0, "game_errors": 0, "decisions": [], "seconds": 0.0,
        "stats": {"searches": 0, "lines": 0, "lineErrors": 0, "capped": 0}, "stopped": None}
    keep = list(range(8))[: a.limit_bodies or None]
    workers = limits.cap_workers(a.workers)
    limits.apply(a.device, workers)
    model, _ = load_policy(PILOTS[a.pilot], a.device)
    model.eval()
    models = {0: model}
    rp = RemotePool(workers)
    rp.pace = 0.25
    try:
        for bi in keep:
            if bi in cell["done"]:
                continue
            if (ROOT / "runs" / "GPU-PAUSE").exists():
                print("GPU-PAUSE: saved, stopping at a body boundary", flush=True)
                return 0
            if a.deadline and time.time() > a.deadline:
                cell["stopped"] = f"deadline before body {bi}: {len(cell['decisions'])} decisions done"
                out.write_text(json.dumps(cell), encoding="utf-8")
                print("M0 " + cell["stopped"], flush=True)
                return 0
            if a.device == "cuda":
                from rl.swap_bench import hold
                hold(print)
            t0 = time.time()
            if a.bench == "mirror":                  # plan row F0, check 6: Haymaker against itself, 8 chunks of the mirror deals
                from rl.f0_common import SEED0, mirror_jobs
                decks, jobs = mirror_jobs(a.chunk, seed0=SEED0 + a.seed - 1, first=bi * a.chunk)
            else:
                b = spec["bodies"][bi]
                decks, jobs = [b] + [spec["lists"][o] for o in b["fields"]["lists"]], []
                for oi, o in enumerate(b["fields"]["lists"]):
                    for d in range(DEAL_N):
                        jobs.append({"i": 0, "j": 1 + oi, "iSeat": 1 + d % 2, "seed": gs * 1000003 + ((bi * 2 + 0) * 40 + oi) * DEALS + d})   # P27's deals
            replies = []
            for shards in shards_for(jobs, workers, keyed=True):
                msgs = [{"cmd": "games", "encoding": "tokens", "decks": decks, "jobs": s, "greedy": True, "concurrency": 64, "valueAtTurn": 0,
                         "history": history_of(models), "chain": chain_of(models), "canon": canon_of(models), "roundTurns": 0,
                         "trainerSearch": {"p": p, "k": 64, "dets": 4, "maxSteps": 40, "seed": a.seed * 100 + bi, **({} if a.all_trainers else {"only": list(CARDS)}), "features": True, "batch": a.batch}}
                        for s in shards]
                replies += rp.collect(msgs, models, a.device)
            res = [x for rep in replies for x in rep["results"]]
            assert len(res) == len(jobs)
            cell["games"] += len(res)
            cell["game_errors"] += sum(bool(x.get("error")) for x in res)
            for rep in replies:
                ts = rep["trainerSearch"]
                for k, v in ts["stats"].items():
                    cell["stats"][k] += v
                cell["decisions"] += [{"b": bi, **row} for row in ts["rows"]]
            cell["done"].append(bi)
            cell["seconds"] = round(cell["seconds"] + time.time() - t0, 1)
            out.write_text(json.dumps(cell), encoding="utf-8")
            st = cell["stats"]
            print(time.strftime("%Y-%m-%d %H:%M:%S ") + f"M0 {a.pilot} s{a.seed}: body {bi} done, games {cell['games']} (errors {cell['game_errors']}), "
                  f"searched decisions {len(cell['decisions'])}, lines {st['lines']} (errors {st['lineErrors']}, capped {st['capped']}), "
                  f"{len(cell['done'])} of {len(keep)} bodies, {cell['seconds']:.0f} s", flush=True)
            if cell["game_errors"] > GAME_FAULT * cell["games"] or st["lineErrors"] > LINE_FAULT * max(st["lines"], 1):
                cell["stopped"] = "fault: game or line errors over the stop rule"
                out.write_text(json.dumps(cell), encoding="utf-8")
                print("M0 STOP: " + cell["stopped"], flush=True)
                return 1
    finally:
        rp.close()
    return 0


def measures(d: dict, card: str):
    """(game, group, relative logit, Q1 gain, the card's policy mass, searched-best is the card) of one decision for one card; None if the
    card is not legal there, the decision is in neither group, or a score is missing."""
    g = situation(card, d["f"])
    idx = [i for i, k in enumerate(d["keys"]) if k.startswith("trainer|") and bare(k) == card]
    if g is None or not idx or d["chosen"] < 0:
        return None
    S = np.array([[np.nan if x is None else x for x in row] for row in d["scores"]], float)
    with np.errstate(all="ignore"):
        q = np.nanmean(S, 1)
    lp = np.array([np.nan if x is None else x for x in d["lp"]], float)
    if np.isnan(q[d["chosen"]]) or np.all(np.isnan(q[idx])) or np.isnan(lp).all():
        return None
    top = idx[int(np.nanargmax(lp[idx]))]
    rel = lp[top] - np.nanmean(lp)
    gain = np.nanmax(q[idx]) - q[d["chosen"]]
    best = int(np.nanargmax(np.where(np.isnan(q), -np.inf, q)))
    return d["seed"], g, rel, gain, float(np.nansum(np.exp(lp[idx]))), best in idx


def contrast(rows: list, j: int, rng) -> tuple:
    """Mean in the situation minus mean in the contrast group of column j, with a bootstrap SE over games (both groups resampled together)."""
    games = sorted({r[0] for r in rows})
    by = {g: [r for r in rows if r[0] == g] for g in games}
    def diff(gs):
        x = [r for g in gs for r in by[g]]
        a, b = [r[j] for r in x if r[1] == 1], [r[j] for r in x if r[1] == 0]
        return np.mean(a) - np.mean(b) if a and b else np.nan
    pt = diff(games)
    bs = [diff([games[i] for i in rng.integers(len(games), size=len(games))]) for _ in range(BOOT)]
    return pt, float(np.nanstd(bs, ddof=1))


def read(folder: Path = None) -> list:
    """The readout per pilot, card and deal seed, and the M0 bands per pilot."""
    f = folder or M0
    L = ["M0: the pilot greedy in P27's games (V7's lists' level-0 deals, seeds 9401, 9402), at the lists' decisions where Scoop Up, Bill or Computer "
         "Search is legal, searched as P27 (k 64, 4 CRN re-deals, horizon 1, default leaf; A150's leaf carries fact 12's offset); relative logit = "
         "the card's most likely key's log-probability minus the mean over the legal options; Q1 gain = Q1(the card's best key) - Q1(the policy's "
         "choice); contrasts = situation minus contrast group; SEs bootstrap over games (1000 draws)"]
    for pilot in ("A150", "U1"):
        R = {}
        for s in (1, 2):
            p = f / pilot / f"s{s}.json"
            if not p.exists():
                continue
            c = json.loads(p.read_text(encoding="utf-8"))
            st = c["stats"]
            L.append(f"{pilot} s{s}: bodies {len(c['done'])}, games {c['games']} (errors {c['game_errors']}), searched decisions {len(c['decisions'])}, "
                     f"lines {st['lines']} (errors {st['lineErrors']}, capped {st['capped']}), coin {c['p']}, {c['seconds']:.0f} s"
                     + (f", STOPPED: {c['stopped']}" if c["stopped"] else ""))
            for card in CARDS:
                rows = [m for m in (measures(d, card) for d in c["decisions"]) if m]
                n1, n0 = sum(r[1] == 1 for r in rows), sum(r[1] == 0 for r in rows)
                if not n1 or not n0:
                    L.append(f"{pilot} s{s} {card}: situation {n1}, contrast {n0}: not read")
                    continue
                lc, lse = contrast(rows, 2, np.random.default_rng(0))         # a fresh rng a line, so an SE does not depend on which cells exist
                gc, gse = contrast(rows, 3, np.random.default_rng(1))
                grp = lambda g, j: np.mean([r[j] for r in rows if r[1] == g])
                R[s, card] = (lc, lse, gc, gse, min(n1, n0))
                L.append(f"{pilot} s{s} {card}: situation {n1}, contrast {n0}{' (under 30 in a group: a lead)' if min(n1, n0) < MIN_N else ''} | logit "
                         f"contrast {lc:+.3f} nat (SE {lse:.3f}) | Q1-gain contrast {gc:+.4f} (SE {gse:.4f}) | policy mass {grp(1, 4):.4f} against "
                         f"{grp(0, 4):.4f} | searched-best share {grp(1, 5):.4f} against {grp(0, 5):.4f}")
        if not any((ROOT / f / pilot / f's{s}.json').exists() for s in (1, 2)):
            continue
        if not all((s, k) in R for s in (1, 2) for k in CARDS):
            L.append(f"M0 band {pilot}: not read for every card at both seeds; cards read at both: "
                     f"{[k for k in CARDS if all((s, k) in R for s in (1, 2))]}")
        cnt = lambda fn: sum(all((s, k) in R and R[s, k][4] >= MIN_N and fn(R[s, k]) for s in (1, 2)) for k in CARDS)   # a group under 30 is a lead (the row)
        blind = cnt(lambda r: r[2] > 2 * r[3] and r[0] < 0.5)
        reads = cnt(lambda r: r[0] >= 1.0)
        both = cnt(lambda r: abs(r[2]) <= 2 * r[3] and r[0] < 0.5)
        tags = [t for t, v in (("R-policy-blind", blind >= 2), ("R-context-reads", reads >= 2), ("R-both-blind", both >= 2)) if v]
        L.append(f"M0 band {pilot}: " + (" and ".join(tags) if tags else "between, no claim") + f" (cards at both seeds: policy-blind {blind}, "
                 f"context-reads {reads}, both-blind {both}; 2 of 3 needed; a card with a group under 30 at a seed is a lead, not counted)")
    return L


def main(argv=None) -> None:
    """The command line (see the module's docstring)."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", action="store_true")
    ap.add_argument("--pilot", choices=("A150", "U1", "V-re"), default="A150")
    ap.add_argument("--bench", choices=("v7", "mirror"), default="v7", help="v7: P27's games; mirror: F0's Haymaker mirror")
    ap.add_argument("--chunk", type=int, default=125, help="mirror deals a chunk (8 chunks)")
    ap.add_argument("--all-trainers", action="store_true", help="every Trainer-legal decision qualifies (F0 check 6: selectivity too)")
    ap.add_argument("--seed", type=int, choices=(1, 2), default=1)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--device", choices=("cuda", "cpu"), default="cuda")
    ap.add_argument("--limit-bodies", type=int, default=0, help="the first n of the 8 bodies (the smoke test)")
    ap.add_argument("--out-dir", help="the cells' folder (default runs/M0)")
    ap.add_argument("--p", type=float, help="the hash coin's share of qualifying decisions kept")
    ap.add_argument("--deadline", type=float, help="epoch seconds: no new body starts after it")
    ap.add_argument("--batch", type=int, default=8, help="decisions searched together (GPU memory; P27 used 32)")
    ap.add_argument("--read", action="store_true")
    a = ap.parse_args(argv)
    if a.run:
        sys.exit(run(a))
    if a.read:
        d = ROOT / a.out_dir if a.out_dir else M0
        emit(read(d), d / "result.txt")


if __name__ == "__main__":
    main()

"""Plan row F0 (design §F, checks 2 and 4; build checks 2 and 3): T-bot, the Trainer mask and the scripted opponents on the Haymaker mirror. Evaluation only.

Every cell is mirror deals (rl/f0_common.py), one game a deal, untimed and greedy, played in chunks of CHUNK deals into runs/F0/play/<cell>.json
(resumable at a chunk boundary; stops on runs/GPU-PAUSE). A deal's score is deck 0's: win 1, draw 0.5, loss 0, a deck-out win a win.

  py -m rl.f0_bench --check-tbot | --check-mask [--device cpu]    build checks 2 and 3 (PASS/FAIL, exit 1 on FAIL)
  py -m rl.f0_bench --ablation U1 [--deals 1000]                  the pilot on both seats, deck 1's Trainer plays masked
  py -m rl.f0_bench --bots U1                                     the pilot (deck 0) against T-bot and against SimpleBot (deck 1)
  py -m rl.f0_bench --calib                                       T-bot (deck 0) against SimpleBot and against U1
  py -m rl.f0_bench --read                                        every cell's lines into runs/F0/result_play.txt
"""
import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np

from rl.f0_common import PILOTS, mirror_jobs
from rl.outcome_head import emit

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "runs/F0/play"
CHUNK = 100
BOTS = {"tbot": "T-bot", "simplebot": "SimpleBot"}
# condition -> (job fields, trainerMask deck or None, what deck 0 and deck 1 are)
COND = {"tbot-simple": ({"botI": "tbot", "bot": "simplebot"}, None, "T-bot vs SimpleBot"),
        "mask": ({}, 1, "pilot vs pilot, deck 1 masked"),
        "pilot-tbot": ({"bot": "tbot"}, None, "pilot vs T-bot"),
        "pilot-simple": ({"bot": "simplebot"}, None, "pilot vs SimpleBot"),
        "tbot-pilot": ({"botI": "tbot"}, None, "T-bot vs pilot")}


def setup(pilot: str, workers: int, device: str):
    """(models, pool, workers, extra) for one pilot: the policy on `device` and its rollout workers (as rl/p33_bench.py)."""
    from rl import limits
    from rl.gpu_matrix import canon_of, chain_of, history_of, load_policy
    from rl.remote import RemotePool
    workers = limits.cap_workers(workers)
    limits.apply(device, workers)
    model, _ = load_policy(PILOTS[pilot], device)
    models = {0: model}
    rp = RemotePool(workers)
    rp.pace = 0.25
    return models, rp, workers, {"history": history_of(models), "chain": chain_of(models), "canon": canon_of(models)}


def play_chunk(cond: str, pilot: str, first: int, n: int, a, ctx) -> tuple:
    """(rows, counters) for deals first..first+n of one condition; a row is [score or None, ending, kind (ok, cut, err)]."""
    from rl.gpu_matrix import shards_for
    models, rp, workers, extra = ctx
    fields, mask, _ = COND[cond]
    decks, jobs = mirror_jobs(n, first=first)
    jobs = [{**j, **fields} for j in jobs]
    cmd = {"cmd": "games", "encoding": "tokens", "decks": decks, "greedy": True, "concurrency": 64, "valueAtTurn": 0, "roundTurns": 0,
           **({"trainerMask": {"deck": mask}} if mask is not None else {}), **extra}
    reps = []
    for shards in shards_for(jobs, workers):
        reps += rp.collect([{**cmd, "jobs": s} for s in shards], models, a.device)
    rows, cnt = [], {"attackDecisions": 0, "attackWithTrainer": 0, "trainerPlays": 0, "maskPlays": 0, "maskedDecisions": 0}
    for rep in reps:
        for k, v in rep.get("tbotStats", {}).items():
            cnt[k] += v
        cnt["maskPlays"] += rep.get("trainerMask", {}).get("plays", 0)
        cnt["maskedDecisions"] += rep.get("trainerMask", {}).get("masked", 0)
        for r in rep["results"]:
            w = r["winner"]
            rows.append([None, None, "err"] if r.get("error") else [None, None, "cut"] if w == -1 else
                        [1.0 if w == r["iSeat"] else 0.5 if w == 0 else 0.0, r["ending"] or "draw", "ok"])
    assert len(rows) == n, (len(rows), n)
    return rows, cnt


def run_cell(cond: str, pilot: str, n: int, a) -> dict:
    """Play (or resume) one cell of n deals in chunks; returns the cell."""
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / f"{cond}-{pilot}-n{n}.json"
    cell = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {
        "cond": cond, "pilot": pilot, "n": n, "rows": [], "count": {}, "seconds": 0.0}
    if len(cell["rows"]) >= n:
        return cell
    from rl.swap_bench import hold
    ctx = setup(pilot, a.workers, a.device)
    try:
        while len(cell["rows"]) < n:
            hold(print)                                     # stops on runs/GPU-PAUSE; the cell keeps the finished chunks
            t0, first = time.time(), len(cell["rows"])
            rows, cnt = play_chunk(cond, pilot, first, min(CHUNK, n - first), a, ctx)
            cell["rows"] += rows
            for k, v in cnt.items():
                cell["count"][k] = cell["count"].get(k, 0) + v
            cell["seconds"] = round(cell["seconds"] + time.time() - t0, 1)
            path.write_text(json.dumps(cell), encoding="utf-8")
            print(time.strftime("%H:%M:%S ") + f"F0 {cond} {pilot}: {len(cell['rows'])} of {n} deals, {cell['seconds']:.0f} s", flush=True)
    finally:
        ctx[1].close()
    return cell


def tally(cell: dict) -> dict:
    """Games, errors, cuts, the win share of deck 0 with its 95% interval (bootstrap over deals, 2000 draws), endings by share."""
    ok = [r for r in cell["rows"] if r[2] == "ok"]
    s = np.array([r[0] for r in ok], float)
    out = {"games": len(cell["rows"]), "errors": sum(r[2] == "err" for r in cell["rows"]), "cuts": sum(r[2] == "cut" for r in cell["rows"]),
           "share": float(s.mean()) if len(s) else float("nan"), "ci": (float("nan"),) * 2, "ends": {}}
    if len(s):
        rng = np.random.default_rng(0)
        m = np.sort(rng.choice(s, (2000, len(s))).mean(1))
        out["ci"] = (float(m[49]), float(m[1949]))
        for e in sorted({r[1] for r in ok}):
            out["ends"][e] = sum(r[1] == e for r in ok) / len(ok)
    return out


def share_line(tag: str, cell: dict) -> str:
    """One readout line: deck 0's win share with its interval, cut games excluded and counted, endings, errors."""
    t = tally(cell)
    return (f"{tag}: deck 0 win share {t['share']:.4f} (95% CI {t['ci'][0]:.4f} to {t['ci'][1]:.4f}; win 1, draw 0.5, loss 0, deck-out win a win) over "
            f"{t['games'] - t['cuts'] - t['errors']} deals; cut {t['cuts']} (excluded); errors {t['errors']}; endings "
            + ", ".join(f"{e} {v:.3f}" for e, v in t["ends"].items()))


def check(name: str, cell: dict, key: str, total: str) -> int:
    """Print a build check's counts and PASS/FAIL (the counted plays must be 0, no errors, every game played); 1 on FAIL."""
    c, t = cell["count"], tally(cell)
    print(f"F0 {name}: {total} {c.get(key, 0)}" + (f", attack decisions {c['attackDecisions']}, with a Trainer legal {c['attackWithTrainer']}"
          if name == "check-tbot" else f", masked decisions {c['maskedDecisions']}") + f"; games {t['games']}, errors {t['errors']}, cut {t['cuts']}")
    bad = c.get(key, 0) != 0 or t["errors"] != 0 or t["games"] != cell["n"] or (name == "check-tbot" and c["attackDecisions"] == 0)
    print(f"F0 {name}: " + ("FAIL" if bad else "PASS"))
    return int(bad)


def read() -> list:
    """The readout of every cell on file, each with what its share means."""
    L = ["F0 play checks: Haymaker mirror, untimed, greedy, one game a deal, deck 0 at seat 1 + d % 2; a share is deck 0's (win 1, draw 0.5, loss 0, "
         "deck-out win a win), interval bootstrapped over deals, cut games excluded"]
    means = {"mask": "the unmasked pilot's share against its Trainer-masked copy (above 0.5: the Trainers help)",
             "pilot-tbot": "the pilot's share against T-bot", "pilot-simple": "the pilot's share against SimpleBot",
             "tbot-simple": "T-bot's share against SimpleBot", "tbot-pilot": "T-bot's share against the pilot"}
    for p in sorted(OUT.glob("*.json")):
        c = json.loads(p.read_text(encoding="utf-8"))
        if len(c["rows"]) < c["n"]:
            L.append(f"{p.stem}: unfinished, {len(c['rows'])} of {c['n']} deals")
            continue
        L.append(share_line(f"{c['cond']} {c['pilot']} n{c['n']} ({COND[c['cond']][2]})", c) + f" | means: {means[c['cond']]}")
        if c["cond"] == "mask":
            L.append(f"{p.stem}: masked seat's Trainer plays {c['count'].get('maskPlays', 0)} (must be 0)")
        if c["cond"].startswith("tbot"):
            L.append(f"{p.stem}: T-bot attack decisions {c['count']['attackDecisions']}, with a Trainer legal {c['count']['attackWithTrainer']} (must be 0)")
    return L


def main(argv=None) -> None:
    """The command line (see the module's docstring)."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--check-tbot", action="store_true")
    ap.add_argument("--check-mask", action="store_true")
    ap.add_argument("--ablation", choices=list(PILOTS))
    ap.add_argument("--bots", choices=list(PILOTS))
    ap.add_argument("--calib", action="store_true")
    ap.add_argument("--read", action="store_true")
    ap.add_argument("--deals", type=int, help="override the deal count (the smoke test)")
    ap.add_argument("--workers", type=int, default=1)
    ap.add_argument("--device", default="cuda")
    a = ap.parse_args(argv)
    rc = 0
    if a.check_tbot:
        cell = run_cell("tbot-simple", "U1", a.deals or 200, a)
        rc |= check("check-tbot", cell, "attackWithTrainer", "attack decisions with a Trainer legal")
    if a.check_mask:
        cell = run_cell("mask", "U1", a.deals or 200, a)
        rc |= check("check-mask", cell, "maskPlays", "masked seat's Trainer plays")
    if a.ablation:
        print(share_line(f"F0 ablation {a.ablation}", run_cell("mask", a.ablation, a.deals or 1000, a)), flush=True)
    if a.bots:
        for cond in ("pilot-tbot", "pilot-simple"):
            print(share_line(f"F0 bots {a.bots} {cond}", run_cell(cond, a.bots, a.deals or 1000, a)), flush=True)
    if a.calib:
        for cond in ("tbot-simple", "tbot-pilot"):
            print(share_line(f"F0 calib {cond}", run_cell(cond, "U1", a.deals or 1000, a)), flush=True)
    if a.read:
        emit(read(), ROOT / "runs/F0/result_play.txt")
    sys.exit(rc)


if __name__ == "__main__":
    main()

"""Plan row P33 (evaluation only, no training; Evan's rows 147-148): under A150's own follow-up, does playing a held Trainer pay?

A150's untimed games of V7's lists' level-0 deals (rl/p23_bench.py's jobs, as P28: D8c's 8 lists in their field, deal seeds 9401 and
9402, 18 deals a field deck), replayed with env/p33_branch.js (cmd.p33Branch). Sample A: at the lists' main-phase decisions where A150
attacks or ends its turn with a Trainer play legal, each distinct legal Trainer card is forced against the move it chose. Sample B: at
Trainer-legal decisions where A150's own one-turn search (P27's: k 64, every legal option, 2 CRN selection re-deals) picks a Trainer play
its policy did not choose, that play is forced against the policy's choice. Every branch is played on the same 8 evaluation re-deals,
greedy on both seats to the game's end, untimed, under the spec's payoff (win 1, loss 0, draw 0.5, a deck-out win a win); MAX_STEPS cuts
and moves missing in a re-deal are excluded and counted. D = Q(forced) - Q(chosen). Bill (A) and Scoop Up (B) are taken first by a higher
coin, so the pooled bands read the mean reweighted to each stratum's natural share of the eligible decisions (A240's change).

  .venv/Scripts/python -m rl.p33_bench --check [--device cpu]                  the pipeline check; exit 1 on any failure
  .venv/Scripts/python -m rl.p33_bench --run --mode A --seed 1 [--workers 4 --limit-bodies 1 --out-dir runs/P33/smoke --p-pri 1 --p-other 0.1]
  .venv/Scripts/python -m rl.p33_bench --run --mode turns --pilot U1 --seed 1   U1's per-turn play counts beside (no branches)
  .venv/Scripts/python -m rl.p33_bench --read [--out-dir runs/P33/smoke]        the readout and the bands (<out-dir>/result.txt)
"""
import argparse
import json
import re
import sys
import time
from pathlib import Path

import numpy as np

from rl.energy_bench import OUT as D8, SEEDS
from rl.outcome_head import emit
from rl.p23_bench import PILOTS, boot_ratio
from rl.p24_bench import agreement, body_jobs, mean_se
from rl.p28_bench import split

ROOT = Path(__file__).resolve().parent.parent
P33 = ROOT / "runs/P33"
DETS, SEL_DETS = 8, 2
PRI = {"A": "Bill", "B": "Scoop Up", "A2": "", "turns": ""}
COINS = {"A": (None, None), "B": (None, None), "A2": (None, None), "turns": (0.0, 0.0)}   # (pPri, pOther): set from the smoke's eligible counts before launch
Q_PICK = 1.0                                       # B: the share kept of the search's picks of a card other than PRI["B"] (set before launch)
SALT = 0x33
CHECK_N = 20
GAME_FAULT, LINE_FAULT = 0.02, 0.005
CARDS = ("Bill", "PlusPower", "Gust of Wind", "Computer Search", "Professor Oak", "Item Finder", "Scoop Up", "Super Energy Removal")
ENDS = ("prizes", "deck-out", "no-pokemon")


def base(name: str) -> str:
    """A card's name without its set code ('Bill BS' -> 'Bill'), as env/p33_branch.js baseOf."""
    return re.sub(r" [A-Z0-9]{2,3}$", "", name or "")


def setup(pilot: str, workers: int, device: str):
    """(models, pool, workers, extra) for one pilot: the policy on `device` and its rollout workers (as rl/p28_bench.py)."""
    from rl import limits
    from rl.gpu_matrix import canon_of, chain_of, history_of, load_policy
    from rl.remote import RemotePool
    workers = limits.cap_workers(workers)
    limits.apply(device, workers)
    model, _ = load_policy(PILOTS[pilot], device)
    models = {0: model}
    rp = RemotePool(workers)
    rp.pace = 0.25
    extra = {"history": history_of(models), "chain": chain_of(models), "canon": canon_of(models)}
    return models, rp, workers, extra


def command(decks: list, jobs: list, extra: dict, pb: dict) -> dict:
    """One worker's games command: the pilot greedy on both seats, untimed, with the p33Branch hook."""
    return {"cmd": "games", "encoding": "tokens", "decks": decks, "jobs": jobs, "greedy": True, "concurrency": 64, "valueAtTurn": 0,
            "roundTurns": 0, "p33Branch": pb, **extra}


def cell_path(folder: Path, pilot: str, mode: str, seed: int) -> Path:
    """Where one (pilot, mode, deal seed) cell is kept."""
    return folder / f"{pilot}-{mode}-s{seed}.json"


def run(a) -> None:
    """Play the pilot's V7 lists games on one deal seed with the hook on; per body into the cell (resumable, stops at a body boundary)."""
    from rl.gpu_matrix import shards_for
    spec = json.loads((D8 / "spec.json").read_text(encoding="utf-8"))
    gs = SEEDS[a.seed]
    pp, po = (a.p_pri, a.p_other) if a.p_pri is not None else COINS[a.mode]
    assert pp is not None and po is not None, "no coins: pass --p-pri and --p-other (set from the smoke's eligible counts)"
    out = cell_path(ROOT / a.out_dir if a.out_dir else P33, a.pilot, a.mode, a.seed)
    out.parent.mkdir(parents=True, exist_ok=True)
    cell = json.loads(out.read_text(encoding="utf-8")) if out.exists() else {
        "seed": a.seed, "game_seed": gs, "pilot": a.pilot, "mode": a.mode, "pri": PRI[a.mode], "p": [pp, po], "qPick": a.q_pick if a.q_pick is not None else Q_PICK, "done": [], "rows": [],
        "eligible": {"pri": 0, "other": 0}, "keptBy": {"pri": 0, "other": 0}, "turns": {},
        "sel": {"searched": 0, "picks": 0, "priPicks": 0, "kept": 0, "lines": 0, "lineErrors": 0, "seeds": 0, "overlap": 0},
        "count": {"lines": 0, "errors": 0, "missing": 0, "cuts": 0}, "games": 0, "game_errors": 0, "seconds": 0.0, "workers": a.workers,
        "stopped": None}
    keep = list(range(8))[: a.limit_bodies or None]
    models, rp, workers, extra = setup(a.pilot, a.workers, a.device)
    try:
        for bi in keep:
            if bi in cell["done"]:
                continue
            if (ROOT / "runs" / "GPU-PAUSE").exists():
                print("GPU-PAUSE: saved, stopping at a body boundary", flush=True)
                return
            if a.deadline and time.time() > a.deadline:
                cell["stopped"] = f"deadline before body {bi}: {len(cell['rows'])} decisions done"
                out.write_text(json.dumps(cell), encoding="utf-8")
                print("P33 " + cell["stopped"], flush=True)
                return
            if a.device == "cuda":
                from rl.swap_bench import hold
                hold(print)
            t0 = time.time()
            if a.bench == "mirror":                 # plan row F0: Haymaker against itself, the 8 'bodies' are 8 chunks of the mirror deals
                from rl.f0_common import SEED0, mirror_jobs
                decks, jobs = mirror_jobs(a.chunk, seed0=SEED0 + a.seed - 1, first=bi * a.chunk)
            else:
                decks, jobs, _ = body_jobs(spec, bi, gs)
            pb = {"mode": a.mode, "pri": PRI[a.mode], "pPri": pp, "pOther": po, "dets": DETS, "selDets": SEL_DETS,
                  "seed": (gs * 31 + SALT) & 0xFFFFFFFF, "k": 64, "maxSteps": 40, "qPick": a.q_pick if a.q_pick is not None else Q_PICK,
                  **({"max": a.max} if a.max else {})}
            replies = []
            for shards in shards_for(jobs, workers, keyed=True):
                replies += rp.collect([command(decks, s, extra, pb) for s in shards], models, a.device)
            games = sum(len(rep["results"]) for rep in replies)
            assert games == len(jobs)
            cell["games"] += games
            cell["game_errors"] += sum(bool(x.get("error")) for rep in replies for x in rep["results"])
            for x in (x for rep in replies for x in rep["results"]):      # F0 check 5: the games' endings (a cut has none)
                e = x.get("ending") or ("cut" if x.get("winner") not in (1, 2) else "none")
                cell.setdefault("endings", {})[e] = cell.setdefault("endings", {}).get(e, 0) + 1
            for rep in replies:
                h = rep["p33Branch"]
                cell["rows"] += [{"b": bi, **r} for r in h["rows"]]
                for k in ("pri", "other"):
                    cell["eligible"][k] += h["eligible"][k]
                    cell["keptBy"][k] += h["keptBy"][k]
                for n, (x, y) in h["turns"].items():
                    t = cell["turns"].setdefault(n, [0, 0])
                    t[0] += x
                    t[1] += y
                for k in cell["sel"]:
                    cell["sel"][k] += h["sel"][k]
                for k in cell["count"]:
                    cell["count"][k] += h["count"][k]
            cell["done"].append(bi)
            cell["seconds"] = round(cell["seconds"] + time.time() - t0, 1)
            out.write_text(json.dumps(cell), encoding="utf-8")
            c = cell["count"]
            print(time.strftime("%Y-%m-%d %H:%M:%S ") + f"P33 {a.pilot} {a.mode} s{a.seed}: body {bi} done, {games} games, eligible {cell['eligible']}, "
                  f"kept {cell['keptBy']}, rows {len(cell['rows'])}, lines {c['lines']} (errors {c['errors']}, missing {c['missing']}, cuts {c['cuts']}), "
                  f"game errors {cell['game_errors']}, {len(cell['done'])} of {len(keep)} bodies, {cell['seconds']:.0f} s", flush=True)
            if cell["game_errors"] > GAME_FAULT * cell["games"] or c["errors"] > LINE_FAULT * max(c["lines"], 1):
                cell["stopped"] = "fault: game or line errors over the stop rule"
                out.write_text(json.dumps(cell), encoding="utf-8")
                print("P33 STOP: " + cell["stopped"], flush=True)
                sys.exit(1)
    finally:
        rp.close()


def check(a) -> int:
    """The pipeline check on one worker, body 0's first 60 games, sample A, every eligible decision kept until 20: with no re-deal, the
    chosen move continued on a plain clone reproduces the replay's winner and ending. Returns 1 on any failure."""
    spec = json.loads((D8 / "spec.json").read_text(encoding="utf-8"))
    models, rp, _, extra = setup(a.pilot, 1, a.device)
    try:
        if a.bench == "mirror":                     # F0 build check 4: A' on the mirror
            from rl.f0_common import mirror_jobs
            decks, jobs = mirror_jobs(60)
        else:
            decks, jobs, _ = body_jobs(spec, 0, SEEDS[1])
        pb = {"mode": a.mode, "pri": PRI[a.mode], "pPri": 1.0, "pOther": 1.0, "dets": DETS, "selDets": SEL_DETS, "seed": 31 + SALT, "max": CHECK_N,
              "check": CHECK_N}
        rep = rp.collect([command(decks, jobs[:60], extra, pb)], models, a.device)[0]["p33Branch"]
    finally:
        rp.close()
    b, c = rep["check"], rep["count"]
    print(f"P33 check {a.pilot} mode {a.mode} bench {a.bench}: kept {rep['kept']} decisions in 60 games (eligible {rep['eligible']}), forced branches "
          f"{sum(len(r['branches']) - 1 for r in rep['rows'])}, lines {c['lines']} (errors {c['errors']}, missing {c['missing']}, cuts {c['cuts']})")
    print(f"(a) {b['n']} decisions continued on a plain clone: {b['match']} reproduce the replay's winner and ending, {b['errors']} errors; mismatches {b['bad']}")
    ok = b["n"] >= CHECK_N and b["match"] == b["n"]
    print("P33 check: " + ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


def units(cell: dict) -> list:
    """One unit per (decision, forced branch) with every re-deal where both lines ran: game, card, weight (1 / its inclusion probability:
    the stratum's coin, times B's second coin q2), the policy's mass on the card, D and D_V (means over those re-deals), D's halves (re-deals 1-4, 5-8), and per re-deal the
    chosen line's ending, D there, and whether each line ended by deck-out and whether the seat lost it by deck-out."""
    p = {"pri": cell["p"][0], "other": cell["p"][1]}
    U = []
    for r in cell["rows"]:
        b0 = r["branches"][0]
        for f in r["branches"][1:]:
            ok = [d for d in range(DETS) if d < len(f["q"]) and f["q"][d] is not None and b0["q"][d] is not None]
            if not ok:
                continue
            dq = [f["q"][d] - b0["q"][d] for d in ok]
            half = lambda lo, hi: np.mean([x for d, x in zip(ok, dq) if lo <= d < hi]) if any(lo <= d < hi for d in ok) else np.nan
            U.append({"game": r["seed"], "card": base(f["card"] or (r["chosen"].split("|")[1] if r["chosen"].startswith("trainer|") else "")), "w": 1.0 / (p[r["stratum"]] * (r.get("q2") or 1.0)), "mass": r["mass"].get(f["card"]),
                      "D": float(np.mean(dq)), "DV": float(np.mean([f["v"][d] - b0["v"][d] for d in ok])), "h1": half(0, 4), "h2": half(4, 8),
                      "pairs": [(b0["end"][d], f["q"][d] - b0["q"][d]) for d in ok],
                      "do": [(b0["end"][d] == "deck-out", f["end"][d] == "deck-out", b0["end"][d] == "deck-out" and b0["q"][d] == 0,
                              f["end"][d] == "deck-out" and f["q"][d] == 0) for d in ok]})
    return U


def wmean_se(x: np.ndarray, w: np.ndarray, game: np.ndarray) -> tuple:
    """The weighted mean of x with a bootstrap SE over games (rl/p23_bench.py boot_ratio on per-game sums)."""
    ids = np.unique(game, return_inverse=True)[1]
    return boot_ratio(np.bincount(ids, weights=w * x), np.bincount(ids, weights=w))


def cell_lines(tag: str, cell: dict, U: list) -> tuple:
    """The readout lines of one cell and {pooled, reweighted, card lines} for the bands."""
    c, s = cell["count"], cell["sel"]
    L = [f"{tag}: bodies {len(cell['done'])}, games {cell['games']} (errors {cell['game_errors']}), eligible {cell['eligible']}, coins (pri, other) "
         f"{cell['p']}, kept {cell['keptBy']}, decisions with branches {len(cell['rows'])}, units {len(U)}, lines {c['lines']} (errors {c['errors']}, "
         f"missing {c['missing']}, cuts {c['cuts']} excluded), {cell['seconds']:.0f} s" + (f", STOPPED: {cell['stopped']}" if cell["stopped"] else "")]
    if cell["mode"] == "B":
        L.append(f"{tag} selection: searched {s['searched']}, the search picked a Trainer the policy did not choose at {s['picks']} ({s['priPicks']} of "
                 f"{cell['pri']}), kept {s['kept']} (second coin {cell.get('qPick')}), search lines "
                 f"{s['lines']} (errors {s['lineErrors']}), selection seeds {s['seeds']}, equal to an evaluation seed {s['overlap']} (must be 0)")
    out = {}
    if not U:
        return L + [f"{tag}: no units"], out
    D, W, G = (np.array([u[k] for u in U], float) for k in ("D", "w", "game"))
    m, se = mean_se(D, G)
    wm, wse = wmean_se(D, W, G)
    mass = np.array([u["mass"] for u in U if u["mass"] is not None], float)
    out.update(pooled=(m, se), rew=(wm, wse))
    L.append(f"{tag} pooled: mean D {m:+.4f} (SE {se:.4f}), share above 0 {np.mean(D > 0):.4f}, below 0 {np.mean(D < 0):.4f} | reweighted to the "
             f"strata's natural shares (the band): {wm:+.4f} (SE {wse:.4f}) | the policy's mass on the forced card: mean {mass.mean() if len(mass) else np.nan:.4f}, "
             f"median {np.median(mass) if len(mass) else np.nan:.4f}, under 0.10 {np.mean(mass < 0.10) if len(mass) else np.nan:.4f} ({len(mass)} units)")
    cards = {}
    for u in U:
        cards.setdefault(u["card"], []).append(u)
    order = [k for k in CARDS if k in cards] + sorted(k for k in cards if k not in CARDS and len(cards[k]) >= 30)
    for k in order:
        V = cards[k]
        if len(V) < 30:
            L.append(f"{tag} card {k}: {len(V)} units (under 30, not read)")
            continue
        d, g = np.array([u["D"] for u in V]), np.array([u["game"] for u in V])
        cm, cse = mean_se(d, g)
        ms = [u["mass"] for u in V if u["mass"] is not None]
        out.setdefault("cards", {})[k] = (cm, cse, len(V))
        L.append(f"{tag} card {k}: {len(V)} units, {len(set(g))} games, mean D {cm:+.4f} (SE {cse:.4f}), share above 0 {np.mean(d > 0):.4f}, "
                 f"policy mass mean {np.mean(ms) if ms else np.nan:.4f}" + (" (under 100: a lead)" if len(V) < 100 else ""))
    P = [(u["game"], e, x) for u in U for e, x in u["pairs"]]
    parts = []
    for e in ENDS:
        sub = [(gm, x) for gm, ee, x in P if ee == e]
        if sub:
            em, ese = mean_se(np.array([x for _, x in sub]), np.array([gm for gm, _ in sub]))
            parts.append(f"{e} {len(sub) / len(P):.3f} of re-deals, D {em:+.4f} (SE {ese:.4f})")
    L.append(f"{tag} D by how the chosen line ended (per re-deal): " + "; ".join(parts))
    do = np.array([x for u in U for x in u["do"]], float)
    L.append(f"{tag} deck-outs per re-deal line: ended by deck-out chosen {do[:, 0].mean():.4f}, forced {do[:, 1].mean():.4f}; the seat lost by "
             f"deck-out chosen {do[:, 2].mean():.4f}, forced {do[:, 3].mean():.4f} ({len(do)} pairs)")
    rel, nrel = split(np.array([u["h1"] for u in U]), np.array([u["h2"] for u in U]))
    L.append(f"{tag} D_V (the value at the seat's next decision, beside; A150's value carries the round rule's offset, fact 12) mean "
             f"{np.mean([u['DV'] for u in U]):+.4f}; its sign agrees with D where |D| >= 0.25: {agreement(np.array([u['DV'] for u in U]), D):.4f} "
             f"({int(np.sum(np.abs(D) >= 0.25))} units) | split-half sign reliability of D {rel:.4f} ({nrel})")
    return L, out


def turn_lines(tag: str, turns: dict) -> list:
    """Per Trainer card: the seat's turns that began with a play of it legal, and the share of them where it was played."""
    rows = sorted(((n, x, y) for n, (x, y) in turns.items() if x >= 100 or n in CARDS), key=lambda t: -t[1])
    return [f"{tag} per-turn play share (turns that start with the card playable; an attack ends the turn, so played in the turn is played "
            f"before the attack): " + "; ".join(f"{n} {y / x:.3f} of {x}" for n, x, y in rows if x)]


def read(folder: Path = None) -> list:
    """The readout per deal seed and sample, the per-turn counts and the P33 bands."""
    f = folder or P33
    L = ["P33: A150's V7 lists' level-0 games (deal seeds 9401, 9402), untimed, greedy; forced Trainer play against A150's choice on 8 shared "
         "re-deals to the game's end; Q: win 1, loss 0, draw 0.5, a deck-out win a win; cuts and missing moves excluded; D = Q(forced) - Q(chosen); "
         "SEs bootstrap over games (1000 draws). The follow-up is A150's own greedy play, so 'loses' means 'loses under this player', not 'a weak card'"]
    S = {}
    for mode in ("A", "B"):
        for s in (1, 2):
            p = cell_path(f, "A150", mode, s)
            if not p.exists():
                continue
            cell = json.loads(p.read_text(encoding="utf-8"))
            lines, S[mode, s] = cell_lines(f"{mode} s{s}", cell, units(cell))
            L += lines
            if mode == "A":
                L += turn_lines(f"A150 s{s}", cell["turns"])
    for s in (1, 2):
        p = cell_path(f, "U1", "turns", s)
        if p.exists():
            L += turn_lines(f"U1 s{s} (beside)", json.loads(p.read_text(encoding="utf-8"))["turns"])
    pays = lambda x: x is not None and x[0] > 2 * x[1]
    loses = lambda x: x is not None and x[0] < -2 * x[1]
    for mode, name, card, cname in (("A", "R-before-attack-pays", "Bill", "R-bill-pays"), ("B", "R-situation-pays", "Scoop Up", "Scoop Up's line")):
        got = [S.get((mode, s), {}) for s in (1, 2)]
        if not all("rew" in g for g in got):
            L.append(f"P33 band {mode}: not read at both deal seeds, no claim")
            continue
        tag = name if all(pays(g["rew"]) for g in got) else "R-held-rightly" if all(loses(g["rew"]) for g in got) else "between"
        cs = [g.get("cards", {}).get(card) for g in got]
        ctag = ("no claim (under 30 units at a seed)" if not all(cs) else cname + (" (a lead: under 100 units a seed)" if min(c[2] for c in cs) < 100 else "")
                if all(pays(c) for c in cs) else "held rightly" if all(loses(c) for c in cs) else "between")
        L.append(f"P33 band {mode} (on the reweighted pooled mean, both seeds): {tag} | {card}: {ctag}")
    return L


def main(argv=None) -> None:
    """The command line (see the module's docstring)."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", action="store_true")
    ap.add_argument("--mode", choices=("A", "B", "A2", "turns"), default="A")
    ap.add_argument("--pilot", default="A150", choices=("A150", "U1", "V-re"))
    ap.add_argument("--bench", choices=("v7", "mirror"), default="v7", help="v7: P33's games; mirror: F0's Haymaker mirror (rl/f0_common.py)")
    ap.add_argument("--chunk", type=int, default=125, help="mirror deals a chunk (8 chunks)")
    ap.add_argument("--seed", type=int, choices=(1, 2), default=1)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--device", default="cuda")
    ap.add_argument("--limit-bodies", type=int, default=0, help="the first n of the 8 bodies (the smoke test)")
    ap.add_argument("--out-dir", help="the cells' folder (default runs/P33)")
    ap.add_argument("--p-pri", type=float, help="the share kept of the eligible decisions with the priority card legal")
    ap.add_argument("--p-other", type=float, help="the share kept of the other eligible decisions")
    ap.add_argument("--q-pick", type=float, help="B: the share kept of the search's picks of other cards than the priority card")
    ap.add_argument("--max", type=int, help="most decisions a worker keeps (the smoke test)")
    ap.add_argument("--deadline", type=float, help="epoch seconds: no new body starts after it")
    ap.add_argument("--check", action="store_true", help="the pipeline check")
    ap.add_argument("--read", action="store_true")
    a = ap.parse_args(argv)
    if a.run:
        run(a)
    if a.check:
        sys.exit(check(a))
    if a.read:
        d = ROOT / a.out_dir if a.out_dir else P33
        emit(read(d), d / "result.txt")


if __name__ == "__main__":
    main()

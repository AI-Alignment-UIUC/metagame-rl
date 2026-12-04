"""Plan row P13 (research 00:49 CT 12-01, A219's RESEARCH CALL; approved A220 04:44 CT for arm L; arm G waits for Evan's word, A145):
C49-sd's recipe from iteration 199 for 150,000 games with only its practice matchups changed. Arm L's 2,048 pairs are drawn from the
3,905 distinct human-free decks that the archived W loop runs drafted from iteration 9 on (research's pool, #1324). It is read against
P12's arm A at equal games (reused), on D8c's exact bench and head to head against C49-sd at 199, as P12. Evaluation of training only:
the lists judge, never train.

  .venv/Scripts/python -m rl.p13_bench --matchups     (writes runs/P13/L/matchups.json once; prints its exposure, sha256, precondition)
  .venv/Scripts/python -m rl.p13_bench --check        (the written file's exposure and sha256; exit 1 under the precondition)
  .venv/Scripts/python -m rl.p13_bench --read
"""
import argparse
import collections
import glob
import hashlib
import json
import math
import re
import sys
from pathlib import Path

import numpy as np

from rl.energy_bench import BOOT, LV8, OUT as D8, cells_of, vertex_on
from rl.outcome_head import emit

ROOT = Path(__file__).resolve().parent.parent
P12, P13 = ROOT / "runs/P12", ROOT / "runs/P13"
MATCH = P13 / "L" / "matchups.json"
RUNS = ["C171-W-s48", "C171-W-s49", "C188-W0-s48", "C188-W0-s49", "C188-W0S-s48", "C188-W0S-s49", "C188-WK-s48", "C188-WK-s49"]
FIRST_IT, SEED, PAIRS = 9, 13, 2048
PRECOND = 0.132                     # twice C30's 0.066: an arm whose practice set holds the draw engine less often is not run
START_IT, SEEDS = 199, (1, 2)
AA, SPREAD = 0.56, 0.0848           # P7's arm-0 seed spread in E (the A/A allowance) and P7's A/A spread in head to head
PV2 = [(136726, 7.03), (272795, 3.90)]
engine = lambda d: list(d).count("Professor Oak BS") + list(d).count("Bill BS") >= 4


def pool() -> list:
    """Research's pool (its practice_pool.py): distinct decks (sorted card lists) across the 8 runs' population snapshots in
    order, each with its first run and iteration, kept when first seen at iteration 9 or later."""
    import torch
    decks = {}
    for r in RUNS:
        for p in sorted(glob.glob(str(ROOT / f"runs/archive-2026-11/screens/{r}/population_it*.pt"))):
            it = int(re.search(r"population_it(\d+)", p).group(1))
            for a in torch.load(p, map_location="cpu", weights_only=False)["population"]:
                decks.setdefault(tuple(sorted(a["deck"])), (r, it))
    return [(d, r, it) for d, (r, it) in decks.items() if it >= FIRST_IT]


def exposure(path: Path) -> list:
    M = json.loads(path.read_text(encoding="utf-8"))
    flat = [x["cards"] for m in M for x in m]
    share = sum(map(engine, flat)) / len(flat)
    return [f"P13 arm L's matchups ({path.relative_to(ROOT).as_posix()}): {len(M)} pairs, {len(flat)} deck slots, "
            f"{len({tuple(c) for c in flat})} distinct decks | draw engine (Oak+Bill >= 4) in {share:.3f} of the slots | precondition "
            f"(at least {PRECOND}) {'passes' if share >= PRECOND else 'FAILS: the arm is not run'} | sha256 "
            f"{hashlib.sha256(path.read_bytes()).hexdigest()[:16]}"], share


def matchups() -> None:
    """Arm L's 2,048 pairs: each pooled deck once and 191 drawn a second time (seed 13), shuffled into pairs, no deck against itself."""
    from rl.price_bench import legal_fn
    if MATCH.exists():
        return print(f"{MATCH.relative_to(ROOT).as_posix()} exists: not rewritten")
    P = pool()
    _, legal = legal_fn()
    assert all(len(d) == 60 and legal(list(d)) for d, _, _ in P), "a pooled deck is not legal today"
    rng = np.random.default_rng(SEED)
    slots = list(range(len(P))) + [int(i) for i in rng.choice(len(P), size=2 * PAIRS - len(P), replace=False)]
    slots = [slots[i] for i in rng.permutation(len(slots))]
    pairs = [[slots[2 * i], slots[2 * i + 1]] for i in range(PAIRS)]
    for i in range(PAIRS):                       # a deck drawn twice may meet itself: swap its opponent with the next pair's
        if pairs[i][0] == pairs[i][1]:
            j = (i + 1) % PAIRS
            pairs[i][1], pairs[j][1] = pairs[j][1], pairs[i][1]
    assert all(a != b for a, b in pairs)
    deck = lambda k: {"name": f"loop-{P[k][1]}-it{P[k][2]}-{k}", "cards": list(P[k][0])}
    MATCH.parent.mkdir(parents=True, exist_ok=True)
    MATCH.write_text(json.dumps([[deck(a), deck(b)] for a, b in pairs]), encoding="utf-8")
    print(f"P13 pool: {len(P)} distinct human-free loop decks first seen at iteration {FIRST_IT} or later in {len(RUNS)} W runs, draw engine "
          f"{sum(engine(d) for d, _, _ in P) / len(P):.3f}; each once and {2 * PAIRS - len(P)} a second time (seed {SEED})")
    print(exposure(MATCH)[0][0])


def training(base: Path, arm: str) -> list:
    f = base / arm / "log.jsonl"
    if not f.exists():
        return []
    rows = [json.loads(l) for l in f.read_text(encoding="utf-8").splitlines() if l.strip()]
    return [(r["iteration"], r.get("games", 0), r.get("endings", {}), r.get("entropy")) for r in rows if "iteration" in r and r["iteration"] > START_IT]


def readouts(base: Path, arm: str) -> list:
    d = base / arm
    out = []
    for g in sorted(d.glob("g*")) if d.exists() else []:
        if g.is_dir() and g.name[1:].isdigit() and all((g / f"s{s}.json").exists() for s in SEEDS):
            out.append((int(g.name[1:]), g))
    return sorted(out)


def h2h(base: Path, arm: str, games: int):
    dec = won = 0
    for g in (9201, 9202):
        f = base / "h2h" / f"{arm}-g{games}-start-s{g}.json"
        if not f.exists():
            return None
        d = [x for x in json.loads(f.read_text(encoding="utf-8"))["results"] if x["winner"] in (1, 2)]
        dec += len(d)
        won += sum(x["winner"] == x["iSeat"] for x in d)
    h = won / max(dec, 1)
    return h, math.sqrt(h * (1 - h) / max(dec, 1)), dec


def arm_read(arm: str, base: Path, c49: dict):
    """One arm's readouts, computed exactly as rl/p12_read.py does (the same bootstrap draws, so arms pair deal by deal)."""
    full = lambda dl: all(q in dl for q in LV8)
    L, res, boots = [], {}, {}
    tr, rd = training(base, arm), readouts(base, arm)
    if not tr and not rd:
        return L, res, boots
    cum = np.cumsum([t[1] for t in tr]) if tr else []
    L.append(f"arm {arm}: {len(tr)} iterations after 199, {int(cum[-1]) if len(cum) else 0:,} training games so far")
    prev = 0
    for games, folder in rd:
        cells = cells_of([(s, folder / f"s{s}.json") for s in SEEDS], list(SEEDS))
        common = {bi: sorted(k for k, dl in cells.get(bi, {}).items() if full(dl) and full(c49.get(bi, {}).get(k, {}))) for bi in range(8)}
        common = {bi: v for bi, v in common.items() if len(v) >= 20}
        if len(common) < 8:
            L.append(f"arm {arm} at {games:,} games: {len(common)} of 8 lists on 20 or more shared deals, not read")
            continue
        rng = np.random.default_rng(0)
        idx = {bi: [rng.integers(len(v), size=len(v)) for _ in range(BOOT)] for bi, v in common.items()}

        def E_of(cl, boot=None):
            vs = []
            for bi, ks in common.items():
                M = np.array([[cl[bi][k][q] for q in LV8] for k in ks])
                vs.append(vertex_on(LV8, dict(zip(LV8, (M if boot is None else M[idx[bi][boot]]).mean(0))))[0])
            return float(np.mean(vs))
        Ea, Ec = E_of(cells), E_of(c49)
        Ba, Bc = np.array([E_of(cells, b) for b in range(BOOT)]), np.array([E_of(c49, b) for b in range(BOOT)])
        la, ha = np.percentile(Ba, [2.5, 97.5])
        lc, hc = np.percentile(Bc, [2.5, 97.5])
        r0 = [x for x in (y for f in (folder / f"s{s}.json" for s in SEEDS) for y in json.loads(f.read_text(encoding="utf-8"))["results"])
              if not x["error"] and x["k"] == 0]
        dout = sum(x.get("ending") == "deck-out" for x in r0) / max(len(r0), 1)
        hh = h2h(base, arm, games)
        seg = [t for t, c in zip(tr, cum) if prev < c <= games + 1e-9] if len(cum) else []
        sg = sum(t[1] for t in seg)
        se_ = lambda key: sum(t[2].get(key, 0) for t in seg) / max(sg, 1)
        ent = float(np.mean([t[3] for t in seg if t[3] is not None])) if seg else float("nan")
        res[games] = {"E": Ea, "lo": la, "hi": ha, "Ec": Ec, "lc": lc, "hc": hc, "h2h": hh, "dout_train": se_("deck-out"),
                      "time_train": se_("time"), "dse": float(np.std(Ba - Bc, ddof=1))}
        boots[games] = Ba
        L.append(f"arm {arm} at {games:,} games: E {Ea:+.2f} cards (95% {la:+.2f} to {ha:+.2f}) | C49-sd at 199 on the same "
                 f"{sum(len(v) for v in common.values())} deals {Ec:+.2f} (95% {lc:+.2f} to {hc:+.2f}) | minus C49-sd {Ea - Ec:+.2f} (SE "
                 f"{float(np.std(Ba - Bc, ddof=1)):.2f}) | head to head against C49-sd at 199 "
                 + (f"{hh[0]:.4f} (SE {hh[1]:.4f}; {hh[2]} decisive games)" if hh else "not played")
                 + f" | the lists' games ending by deck-out {dout:.3f} | training games since the last readout: {sg:,}, deck-out "
                 f"{se_('deck-out'):.4f}, time {se_('time'):.4f}, entropy {ent:.3f}")
        prev = games
    return L, res, boots


def read() -> list:
    c49 = cells_of([(s, D8 / f"s{s}.json") for s in SEEDS] + [(s, ROOT / "runs" / "D8b" / f"s{s}.json") for s in SEEDS], list(SEEDS))
    out = ["P13: C49-sd's recipe from iteration 199 with only its practice matchups changed, arm L (2,048 pairs from 3,905 human-free loop "
           "decks) against P12's arm A (reused) at equal games, on D8c's exact bench every about 40,000 games and head to head against "
           "C49-sd at 199; one seed an arm (a lead); pilot-v2 beside: " + ", ".join(f"about {g:,} games {e:+.2f}" for g, e in PV2) + " (D8h)"]
    if MATCH.exists():
        out += exposure(MATCH)[0]
    la, ra, ba = arm_read("A", P12, c49)
    ll, rl_, bl = arm_read("L", P13, c49)
    out += la + ll
    LA = {}
    for g in sorted(set(ra) & set(rl_)):                     # L minus A at equal games, paired by deal (the same draws)
        d, se = rl_[g]["E"] - ra[g]["E"], float(np.std(bl[g] - ba[g], ddof=1))
        hd = (rl_[g]["h2h"][0] - ra[g]["h2h"][0]) if rl_[g]["h2h"] and ra[g]["h2h"] else None
        LA[g] = (d, se, hd)
        out.append(f"L minus A at {g:,} games, paired by deal: {d:+.2f} cards (SE {se:.2f}; the A/A allowance {AA}) | head to head L minus A "
                   + (f"{hd:+.4f} (the A/A spread {SPREAD})" if hd is not None else "not read"))
    gs = sorted(LA)
    for i, g in enumerate(gs):                                # the stop rules, on L
        if rl_[g]["h2h"] and rl_[g]["h2h"][0] < 0.45:
            out.append(f"arm L at {g:,} games: STOP RULE: head to head against C49-sd at 199 under 0.45")
        if i >= 1 and gs[i - 1] >= 80000:
            pair = [gs[i - 1], g]
            if all(LA[x][0] > -2 * LA[x][1] for x in pair) and all(rl_[x]["h2h"] and rl_[x]["h2h"][0] < 0.5 for x in pair):
                out.append(f"arm L at {g:,} games: STOP RULE: two consecutive readouts from 80,000 games with E not below A's by 2 SE and "
                           f"head to head under 0.5")
    practice = any(i >= 1 and gs[i - 1] >= 80000 and all(LA[x][0] < -(2 * LA[x][1] + AA) and LA[x][2] is not None and LA[x][2] >= -SPREAD
                                                         for x in (gs[i - 1], g)) for i, g in enumerate(gs))
    end = [g for g in gs if g >= 150000 - 1]
    notp = bool(end) and abs(LA[end[-1]][0]) <= 1
    if rl_:
        band = ("R-practice: what the player practises moves the judge's bias at equal games (a second seed is called for)" if practice else
                "R-not-practice: at this exposure and budget what the player practises does not move the bias" if notp else
                "between, no claim (so far)")
        out.append(f"P13 band (one seed an arm: a lead): {band} | L's training deck-out share beside (A's: "
                   + ", ".join(f"{g:,} {ra[g]['dout_train']:.4f}" for g in sorted(ra)) + "): "
                   + ", ".join(f"{g:,} {rl_[g]['dout_train']:.4f}" for g in sorted(rl_)))
    return out


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--matchups", action="store_true")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--read", action="store_true")
    a = ap.parse_args(argv)
    if a.matchups:
        matchups()
    if a.check:
        lines, share = exposure(MATCH)
        print(lines[0])
        sys.exit(0 if share >= PRECOND else 1)
    if a.read:
        emit(read())


if __name__ == "__main__":
    main()

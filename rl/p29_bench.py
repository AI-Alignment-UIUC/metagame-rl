"""Plan row P29 (evaluation only): why the bot's games run to deck-out. Are one-turn knockouts available to the lists' side and passed up
(a closing fault), or seldom available (a set-up fault)? Game-agnostic: Prize counts and deck counts only, no card names or types.

U1 (runs/P21/U1/model_st3.pt) plays D8o's untimed bench with the worker's opt-in `koTrace` (env/remote_worker.js koCatch, driver flag
`--ko`): at the first asked main-phase decision of each own turn of both seats, every legal option is played on a plain clone of the true
state, then the pilot greedy on both seats to the end of that turn. A line takes a knockout if the seat's Prizes left fall by the turn's
end; it is known if the seat's deck count never fell before that fall was seen, else draw-dependent. The games' own cells hold, per
seat, turns [[turn, availKnown, availAny, Prizes taken that turn]] and the Prizes left at the end.

Arms, all untimed, on D8o's bench (--seed 21 is deal seed 9701, 22 is 9702); each arm's cells in <dir>/<arm>/s<seed>.json:
  G   .venv/Scripts/python -m rl.energy_bench --run --seed 21|22 --bodies 0,1,2,4 --fields lists --deals 8 --levels=0 --clock 0 --workers 14
          --pilot runs/P21/U1/model_st3.pt --ko --out-dir runs/P29/G
  S   .venv/Scripts/python -m rl.d8o_bench --run <the same, seed 21 only, --search full --out-dir runs/P29/S>
  G4  the G command with --levels=4 --seed 21 --out-dir runs/P29/G4     (beside: G at level +4)

  .venv/Scripts/python -m rl.p29_bench --check [--dir runs/P29]   G's level-0 games at index 21 against D8o's greedy cells (exit 1 over 0.5%)
  .venv/Scripts/python -m rl.p29_bench --read  [--dir runs/P29]   the readout and the bands (<dir>/result.txt)
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np

from rl.energy_bench import SEEDS
from rl.outcome_head import emit

ROOT = Path(__file__).resolve().parent.parent
D8O_G = ROOT / "runs/D8o/G/s21.json"
GAME_FAULT, LINE_FAULT, REPLAY_FAULT = 0.02, 0.005, 0.005
BOOT = 1000
CONV_BAND, DECLINE_BAND, BESIDE = 0.70, 1.0, 0.10
ARMS = (("G", 21), ("G", 22), ("S", 21), ("G4", 21))


def cells(d: Path, arm: str, idx: int) -> list:
    """The lists' field games of an arm's cell file at a deal-seed index ([] if the file is missing)."""
    f = d / arm / f"s{idx}.json"
    return [x for x in json.loads(f.read_text(encoding="utf-8"))["results"] if x["f"] == "lists"] if f.exists() else []


def usable(rs: list) -> list:
    """Games without an error or a cut at the engine's step limit, with a koTrace."""
    return [x for x in rs if not x["error"] and x.get("w") != -1 and x.get("koTrace") is not None]


def side(x: dict, mine: bool) -> dict:
    """One game's per-seat arrays for the lists' seat (mine) or its opponent: counts per game for the ratios and first turns."""
    seat = x["seat"] if mine else 3 - x["seat"]
    s = x["koTrace"].get(str(seat)) or {"turns": [], "prizesLeftEnd": 0}
    T = np.array(s["turns"], int).reshape(-1, 4)
    kn, an, tk = T[:, 1] == 1, T[:, 2] == 1, T[:, 3]
    first = lambda m: float(T[m, 0][0]) if m.any() else np.nan
    return {"turns": len(T), "known": int(kn.sum()), "any": int(an.sum()), "known_taken": int((kn & (tk > 0)).sum()), "declined": int((kn & (tk == 0)).sum()),
            "prizes": int(tk.sum()), "first_known": first(kn), "first_taken": first(tk > 0), "left": s["prizesLeftEnd"], "ending": x["ending"]}


def ratio(g: list, num: str, den: str):
    """sum(num) / sum(den) over games with a bootstrap SE clustered by game (1000 draws, default_rng(0))."""
    n = np.array([q[num] for q in g], float)
    d = np.array([q[den] for q in g], float)
    if not len(g) or d.sum() == 0:
        return float("nan"), float("nan")
    idx = np.random.default_rng(0).integers(len(g), size=(BOOT, len(g)))
    ds = d[idx].sum(1)
    b = n[idx].sum(1)[ds > 0] / ds[ds > 0]
    return float(n.sum() / d.sum()), float(b.std(ddof=1))


def mean(g: list, key: str):
    """Mean of a per-game value (games where it is missing left out) with a bootstrap SE over games; (mean, SE, n)."""
    v = np.array([q[key] for q in g], float)
    v = v[~np.isnan(v)]
    if not len(v):
        return float("nan"), float("nan"), 0
    idx = np.random.default_rng(0).integers(len(v), size=(BOOT, len(v)))
    return float(v.mean()), float(v[idx].mean(1).std(ddof=1)) if len(v) > 1 else float("nan"), len(v)


def summary(rs: list, mine: bool) -> dict:
    """The measures of one side of an arm's usable games."""
    g = [side(x, mine) for x in rs]
    do = [q for q in g if q["ending"] == "deck-out"]
    return {"n": len(g), "avail_known": ratio(g, "known", "turns"), "avail_any": ratio(g, "any", "turns"), "conv": ratio(g, "known_taken", "known"),
            "first_known": mean(g, "first_known"), "first_taken": mean(g, "first_taken"), "prizes_turn": ratio(g, "prizes", "turns"),
            "by_prizes": ratio([{"a": q["ending"] == "prizes", "b": 1} for q in g], "a", "b"), "do": len(do),
            "do_known": mean(do, "known"), "do_declined": mean(do, "declined"), "do_left": mean(do, "left")}


def fmt(m: tuple) -> str:
    return f"{m[0]:.3f} (SE {m[1]:.3f})"


def faults(rs: list) -> list:
    """STOP lines: game errors over 2%, koTrace line errors over 0.5%."""
    out = []
    if rs and sum(x["error"] for x in rs) > GAME_FAULT * len(rs):
        out.append(f"STOP: game errors {sum(x['error'] for x in rs)} of {len(rs)}, over 2%")
    lines = sum(s["lines"] for x in usable(rs) for s in x["koTrace"].values())
    errs = sum(s["lineErrs"] for x in usable(rs) for s in x["koTrace"].values())
    if lines and errs > LINE_FAULT * lines:
        out.append(f"STOP: line errors {errs} of {lines}, over 0.5%")
    return out


def check(d: Path) -> int:
    """G's level-0 games at index 21 against D8o's greedy cells (runs/D8o/G/s21.json, k == 0), deal by deal on winner and ending."""
    ref = {(x["b"], x["o"], x["d"]): (x["w"], x["ending"]) for x in json.loads(D8O_G.read_text(encoding="utf-8"))["results"] if x["f"] == "lists" and x["k"] == 0}
    mine = [x for x in cells(d, "G", 21) if x["k"] == 0]
    both = [x for x in mine if (x["b"], x["o"], x["d"]) in ref]
    bad = [x for x in both if (x["w"], x["ending"]) != ref[(x["b"], x["o"], x["d"])]]
    ok = len(both) > 0 and len(bad) <= REPLAY_FAULT * len(both)
    print(f"P29 replay check: {len(mine)} level-0 games at index 21, {len(both)} in D8o's greedy cells, {len(bad)} differ in winner or ending "
          f"({'passed' if ok else 'FAILED'}; bad {[(x['b'], x['o'], x['d']) for x in bad][:10]})", flush=True)
    for s in faults(mine):
        print(s, flush=True)
        ok = False
    return 0 if ok else 1


def read(d: Path) -> list:
    L = ["P29: U1 (runs/P21/U1/model_st3.pt) on D8o's untimed bench (4 lists, bodies 0,1,2,4, their field, 8 deals a field deck): at the first asked "
         "main-phase decision of each own turn, every legal option played on the true state (no re-deal) then greedy to the turn's end; known = the "
         "seat's deck count never fell before the Prize fall was seen; games with an error or cut at the step limit left out; SEs bootstrap over games"]
    S = {}
    for arm, idx in ARMS:
        rs = cells(d, arm, idx)
        if not rs:
            L.append(f"{arm} {SEEDS[idx]}: not run")
            continue
        us = usable(rs)
        L += faults(rs)
        chk = [sum(s["chk"][i] for x in us for s in x["koTrace"].values()) for i in (0, 1)]
        L.append(f"{arm} {SEEDS[idx]}: {len(rs)} games, {sum(x['error'] for x in rs)} errors, {sum(x.get('w') == -1 for x in rs)} cut, {len(us)} read | "
                 f"chosen option's line against the turn as played: {chk[1]} of {chk[0]} differ")
        for who, mine in (("lists", True), ("opponents", False)):
            m = S[(arm, idx, who)] = summary(us, mine)
            L.append(f"  {who}: availability known {fmt(m['avail_known'])}, any {fmt(m['avail_any'])} of own turns | known conversion {fmt(m['conv'])} | "
                     f"first known-available turn {m['first_known'][0]:.1f} (SE {m['first_known'][1]:.1f}; {m['first_known'][2]} games), first taken "
                     f"{m['first_taken'][0]:.1f} (SE {m['first_taken'][1]:.1f}; {m['first_taken'][2]}) | Prizes per own turn {fmt(m['prizes_turn'])} | games ending by Prizes "
                     f"{fmt(m['by_prizes'])}")
            L.append(f"  {who}, {m['do']} deck-out games: known-available turns per game {fmt(m['do_known'][:2])}, declined known knockouts per game "
                     f"{fmt(m['do_declined'][:2])}, Prizes still needed at the end {fmt(m['do_left'][:2])}")
    seeds = [i for i in (21, 22) if (("G", i, "lists") in S)]
    dec = [S[("G", i, "lists")]["conv"][0] < CONV_BAND and S[("G", i, "lists")]["do_declined"][0] >= DECLINE_BAND for i in seeds]
    rare = [S[("G", i, "lists")]["do_known"][0] < S[("G", i, "lists")]["do_left"][0] for i in seeds]
    tags = [t for t, f in (("R-declines", dec), ("R-ko-rare", rare)) if seeds and all(f)]
    band = " and ".join(tags) + (" (both hold)" if len(tags) > 1 else "") if tags else "between"
    note = f"seeds read {[SEEDS[i] for i in seeds]}" + ("" if len(seeds) == 2 else " (one seed only: not the band's two)") if seeds else "G not run"
    beside = []
    if ("S", 21, "lists") in S and ("G", 21, "lists") in S:
        diff = S[("S", 21, "lists")]["conv"][0] - S[("G", 21, "lists")]["conv"][0]
        beside.append(f"S's known conversion at 9701 minus G's {diff:+.3f}: " + ("the value does not prize it" if abs(diff) <= BESIDE else
                      "the value knows, search carries it" if diff > BESIDE else "S below G by more than 0.10"))
    if ("G4", 21, "lists") in S:
        m = S[("G4", 21, "lists")]
        beside.append(f"G at +4: known conversion {fmt(m['conv'])}, known-available per deck-out game {fmt(m['do_known'][:2])}, declined {fmt(m['do_declined'][:2])}")
    L.append("P29 band: " + band + " | " + note + " | " + "; ".join(
        f"G {SEEDS[i]}: conversion {S[('G', i, 'lists')]['conv'][0]:.3f} (under {CONV_BAND}), declined per deck-out game {S[('G', i, 'lists')]['do_declined'][0]:.3f} "
        f"(at least {DECLINE_BAND}), known-available {S[('G', i, 'lists')]['do_known'][0]:.3f} against Prizes needed {S[('G', i, 'lists')]['do_left'][0]:.3f}" for i in seeds)
        + (" | beside, no band: " + "; ".join(beside) if beside else ""))
    return L


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--read", action="store_true")
    ap.add_argument("--dir", default="runs/P29", help="the arms' folder (the smoke test: runs/P29/smoke)")
    a = ap.parse_args(argv)
    d = ROOT / a.dir
    if a.check:
        sys.exit(check(d))
    if a.read:
        emit(read(d), d / "result.txt")
    if not (a.check or a.read):
        sys.exit(__doc__)


if __name__ == "__main__":
    main()

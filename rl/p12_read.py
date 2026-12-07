"""Plan row P12 (research's rewrite, approved with two changes, A217 note 19:48 CT; evaluation of training runs): C49-sd's recipe
continued from iteration 199 for 150,000 games (arm A), the same at the charter's default clock spread T 20-64 (arm T), and the
conditional arms B and D. At each heavy readout (about every 40,000 games) the run's checkpoint has judged D8c's exact bench
(rl/energy_bench.py, the 8 lists in their field, levels -4 to +8, 18 deals a field deck, deal seeds 9401 and 9402) and played
C49-sd at 199 head to head on the lists' mirrors. This reads: per arm and readout, E with its bootstrap interval beside C49-sd's on
the same deals, the head to head, the lists' deck-out share; the training games' deck-out and time shares and entropy since the last
readout (A217: at every readout); E against games beside pilot-v2's and C49-sd's curves; T minus A at equal games, paired by deal;
the bands and the stop rules.

  .venv/Scripts/python -m rl.p12_read
"""
import collections
import json
import math
from pathlib import Path

import numpy as np

from rl.energy_bench import BOOT, LV8, OUT as D8, cells_of, vertex_on
from rl.outcome_head import emit

ROOT = Path(__file__).resolve().parent.parent
P12 = ROOT / "runs/P12"
ARMS = ("A", "T", "B", "D")
START_IT = 199
PV2 = [(30732, 5.12), (136726, 7.03), (272795, 3.90), (474012, 2.87)]      # D8h's E at pilot-v2's games (#1308, #1309's counts)
SEEDS = (1, 2)
AA = 0.56                                                             # P7's arm-0 seed spread in E (the row's A/A allowance)


def training(arm: str) -> list:
    """The arm's training log after iteration 199: (iteration, games, endings, entropy) per iteration."""
    f = P12 / arm / "log.jsonl"
    if not f.exists():
        return []
    rows = [json.loads(l) for l in f.read_text(encoding="utf-8").splitlines() if l.strip()]
    return [(r["iteration"], r.get("games", 0), r.get("endings", {}), r.get("entropy")) for r in rows if "iteration" in r and r["iteration"] > START_IT]


def readouts(arm: str) -> list:
    """The arm's heavy readouts on file: [(games, folder)] in order of games."""
    d = P12 / arm
    out = []
    for g in sorted(d.glob("g*")) if d.exists() else []:
        if g.is_dir() and g.name[1:].isdigit() and all((g / f"s{s}.json").exists() for s in SEEDS):
            out.append((int(g.name[1:]), g))
    return sorted(out)


def h2h(arm: str, games: int):
    dec = won = 0
    for g in (9201, 9202):
        f = P12 / "h2h" / f"{arm}-g{games}-start-s{g}.json"
        if not f.exists():
            return None
        d = [x for x in json.loads(f.read_text(encoding="utf-8"))["results"] if x["winner"] in (1, 2)]
        dec += len(d)
        won += sum(x["winner"] == x["iSeat"] for x in d)
    h = won / max(dec, 1)
    return h, math.sqrt(h * (1 - h) / max(dec, 1)), dec


def read() -> list:
    c49 = cells_of([(s, D8 / f"s{s}.json") for s in SEEDS] + [(s, ROOT / "runs" / "D8b" / f"s{s}.json") for s in SEEDS], list(SEEDS))
    full = lambda dl: all(q in dl for q in LV8)
    L = ["P12: C49-sd's recipe continued from iteration 199 (arm A), the same at T 20-64 (arm T), read on D8c's exact bench every about "
         "40,000 games against C49-sd at 199 on the same deals; one seed an arm (a lead); pilot-v2's curve beside it: "
         + ", ".join(f"{g:,} games {e:+.2f}" for g, e in PV2) + " (D8h); C49-sd's: +6.82 at iteration 129, +6.34 at 199 (about 118,000 games)"]
    res = collections.defaultdict(dict)
    boots = {}
    for arm in ARMS:
        tr = training(arm)
        rd = readouts(arm)
        if not tr and not rd:
            continue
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
            rng = np.random.default_rng(0)                    # the same draws for every arm, so arms pair deal by deal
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
            hh = h2h(arm, games)
            seg = [t for t, c in zip(tr, cum) if prev < c <= games + 1e-9] if len(cum) else []
            sg = sum(t[1] for t in seg)
            se_ = lambda key: sum(t[2].get(key, 0) for t in seg) / max(sg, 1)
            ent = float(np.mean([t[3] for t in seg if t[3] is not None])) if seg else float("nan")
            res[arm][games] = {"E": Ea, "lo": la, "hi": ha, "Ec": Ec, "lc": lc, "hc": hc, "h2h": hh, "dout_train": se_("deck-out"),
                               "time_train": se_("time"), "dse": float(np.std(Ba - Bc, ddof=1))}
            boots[(arm, games)] = Ba
            L.append(f"arm {arm} at {games:,} games: E {Ea:+.2f} cards (95% {la:+.2f} to {ha:+.2f}) | C49-sd at 199 on the same "
                     f"{sum(len(v) for v in common.values())} deals {Ec:+.2f} (95% {lc:+.2f} to {hc:+.2f}) | minus C49-sd {Ea - Ec:+.2f} (SE "
                     f"{float(np.std(Ba - Bc, ddof=1)):.2f}) | head to head against C49-sd at 199 "
                     + (f"{hh[0]:.4f} (SE {hh[1]:.4f}; {hh[2]} decisive games)" if hh else "not played")
                     + f" | the lists' games ending by deck-out {dout:.3f} | training games since the last readout: {sg:,}, deck-out "
                     f"{se_('deck-out'):.4f}, time {se_('time'):.4f}, entropy {ent:.3f}")
            prev = games
    for games in sorted(set(res["A"]) & set(res["T"])):                # T minus A at equal games, paired by deal (the same draws)
        d = res["T"][games]["E"] - res["A"][games]["E"]
        se = float(np.std(boots[("T", games)] - boots[("A", games)], ddof=1))
        L.append(f"T minus A at {games:,} games, paired by deal: {d:+.2f} cards (SE {se:.2f}; the A/A allowance {AA})")
        res["TA"][games] = (d, se)
    for arm in ARMS:                                                   # the stop rules, read at every heavy readout
        gs = sorted(res[arm])
        for i, g in enumerate(gs):
            r = res[arm][g]
            if r["h2h"] and r["h2h"][0] < 0.45:
                L.append(f"arm {arm} at {g:,} games: STOP RULE: head to head against C49-sd at 199 under 0.45")
            if i >= 1 and gs[i - 1] >= 80000:                          # two consecutive readouts, both from 80,000 games on
                pair = [res[arm][gs[i - 1]], r]
                flat = all(x["E"] - x["Ec"] > -2 * x["dse"] for x in pair) and all(x["h2h"] and x["h2h"][0] < 0.5 for x in pair)
                if flat:
                    L.append(f"arm {arm} at {g:,} games: STOP RULE: two consecutive readouts from 80,000 games with E not below the start by "
                             f"2 SE and head to head under 0.5")
    a, t = res.get("A", {}), res.get("T", {})
    length = any(g >= 80000 and r["E"] <= r["Ec"] - 1.5 and r["hi"] < r["lc"] and r["h2h"] and r["h2h"][0] >= 0.5 for g, r in a.items())
    tg = sorted(set(a) & set(t))
    clock = any(i >= 1 and all(t[g]["dout_train"] > 0.02 and res["TA"][g][0] < -(2 * res["TA"][g][1] + AA) for g in (tg[i - 1], tg[i]))
                for i in range(len(tg)))
    end_a = [r for g, r in a.items() if g >= 150000 - 1]
    end_t = [r for g, r in t.items() if g >= 150000 - 1]
    neither = bool(end_a and end_t) and abs(end_a[-1]["E"] - end_a[-1]["Ec"]) <= 1 and abs(end_t[-1]["E"] - end_t[-1]["Ec"]) <= 1
    if a or t:
        parts = []
        if length:
            parts.append("R-length (arm A): the human-free recipe sheds the bias with more games")
        if clock:
            parts.append("R-clock (arm T): training games that reach deck-outs teach what sheds the bias, within the charter's default clock")
        band = " | ".join(parts) if parts else ("R-neither: neither more games nor the default long clock sheds the bias in this span" if neither
                                               else "between, no claim (so far)")
        L.append(f"P12 band (one seed an arm: a lead): {band} | arm B's gate, T's training deck-out share above 2%: "
                 + (", ".join(f"{g:,} games {t[g]['dout_train']:.4f}" for g in sorted(t)) if t else "T not read yet"))
    return L


if __name__ == "__main__":
    emit(read())

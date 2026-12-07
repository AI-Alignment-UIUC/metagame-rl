"""Plan row F0's combined readout and band (design §F.3; also F1's per-stage readout, through `pilot_lines`).

Reads every part's cells with that part's own reader: check 1 rl/f0_eself.py; checks 2 and 4 rl/f0_bench.py (tally); check 3 rl/p33_bench.py (units,
cell_lines) on the mirror's A and A' cells; check 5 the same cells' endings and per-turn play shares; check 6 rl/l0_bench.py (stats: P27's measure and
selectivity) and rl/m0_bench.py (measures, contrast: M0's three contrasts). The band, per pilot (the row's): (i) the ablation win share at least 0.65
with its 95% interval above 0.60; (ii) A' below 0 by 2 SE; (iii) A not above 0 by 2 SE; (iv) the win share against T-bot at least 0.55 by 2 SE
(its 95% interval's lower end at least 0.55). R-general-passes if U1 or A150 meets all four, R-general-fails if no pilot does.

  .venv/Scripts/python -m rl.f0_read          writes runs/F0/result.txt
"""
import json
from pathlib import Path

import numpy as np

from rl.outcome_head import emit

ROOT = Path(__file__).resolve().parent.parent
F0 = ROOT / "runs/F0"
CARDS = ("Scoop Up", "Bill", "Computer Search")


def load(p: Path):
    """A cell, or None if it is not on file."""
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def pilot_lines(pilot: str, play: Path, forced: Path, search: Path, tag: str = None) -> tuple:
    """One pilot's lines for checks 2-6 and its four band tests {name: (passed or None, text)}."""
    from rl import f0_bench, p33_bench
    tag = tag or pilot
    L, T = [], {}
    for cond, key in (("mask", "ablation"), ("pilot-tbot", "tbot"), ("pilot-simple", "simple")):
        c = load(play / f"{cond}-{pilot}-n1000.json")
        if not c or len(c["rows"]) < c["n"]:
            L.append(f"{tag} {key}: not on file")
            continue
        t = f0_bench.tally(c)
        L.append(f0_bench.share_line(f"{tag} {key} ({f0_bench.COND[cond][2]})", c))
        if key == "ablation":
            T["i ablation >= 0.65, interval above 0.60"] = (t["share"] >= 0.65 and t["ci"][0] > 0.60, f"{t['share']:.4f} ({t['ci'][0]:.4f} to {t['ci'][1]:.4f})")
        if key == "tbot":
            T["iv against T-bot >= 0.55 by 2 SE"] = (t["ci"][0] >= 0.55, f"{t['share']:.4f} ({t['ci'][0]:.4f} to {t['ci'][1]:.4f})")
    for mode, name in (("A", "iii A not above 0 by 2 SE"), ("A2", "ii A' below 0 by 2 SE")):
        c = load(forced / f"{pilot}-{mode}-s1.json")
        if not c or (len(c["done"]) < 8 and not c.get("stopped")):
            L.append(f"{tag} {mode}: not on file")
            continue
        lines, out = p33_bench.cell_lines(f"{tag} {'A' if mode == 'A' else 'Aprime'}", c, p33_bench.units(c))
        L += lines
        if "pooled" in out:
            m, se = out["pooled"]
            T[name] = ((m <= 2 * se) if mode == "A" else (m < -2 * se), f"{m:+.4f} (SE {se:.4f})")
        if mode == "A":
            L += p33_bench.turn_lines(f"{tag} (check 5)", c["turns"])
            if c.get("endings"):
                n = sum(c["endings"].values())
                L.append(f"{tag} check 5, endings of the pilot's own mirror games (check 3's A games): "
                         + ", ".join(f"{e} {v / n:.3f}" for e, v in sorted(c["endings"].items())) + f" ({n} games)")
    c = load(search / pilot / "s1.json")
    if c and (len(c["done"]) == 8 or c.get("stopped")):
        from rl.l0_bench import CARDS as LC, stats
        from rl.m0_bench import contrast, measures
        m = stats(c)
        if "med" in m:
            L.append(f"{tag} check 6, P27's measure on {m['n']} searched decisions: searched-best is a Trainer at {m['tr_share']:.4f}; median mass on it "
                     f"{m['med']:.4f} (95% {m['lo']:.4f} to {m['hi']:.4f}); selectivity {m['sel']:.3f}; mean entropy {m['ent']:.3f}; mass by card where legal: "
                     + "; ".join(f"{k} {m[k][0]:.4f} ({m[k][1]})" for k in LC))
        for card in CARDS:
            rows = [x for x in (measures(d, card) for d in c["decisions"]) if x]
            n1, n0 = sum(r[1] == 1 for r in rows), sum(r[1] == 0 for r in rows)
            if n1 and n0:
                lc, lse = contrast(rows, 2, np.random.default_rng(0))
                gc, gse = contrast(rows, 3, np.random.default_rng(1))
                L.append(f"{tag} check 6, M0's {card}: situation {n1}, contrast {n0}{' (a group under 30: a lead)' if min(n1, n0) < 30 else ''} | logit "
                         f"contrast {lc:+.3f} nat (SE {lse:.3f}) | Q1-gain contrast {gc:+.4f} (SE {gse:.4f})")
            else:
                L.append(f"{tag} check 6, M0's {card}: situation {n1}, contrast {n0}: not read")
    else:
        L.append(f"{tag} check 6: not on file")
    return L, T


def read() -> list:
    """F0's readout: E_self, then each pilot's checks 2-6, the bots' calibration, and the band."""
    from rl import f0_bench, f0_eself
    L = ["F0: the instruments of design §F.3 on Haymaker in a mirror (untimed, the spec's payoff), for U1, A150 and V-re; the band reads (i)-(iv) per pilot"]
    L += [x for x in f0_eself.read()[1:]]
    T = {}
    for p in ("U1", "A150", "V-re"):
        lines, T[p] = pilot_lines(p, F0 / "play", F0 / "forced", F0 / "search")
        L += lines
    for cond, pilot in (("tbot-simple", "calib"), ("tbot-pilot", "U1")):
        for f in sorted((F0 / "play").glob(f"{cond}-*-n1000.json")):
            c = load(f)
            if len(c["rows"]) >= c["n"]:
                L.append(f0_bench.share_line(f"calibration {c['cond']} {c['pilot']} ({f0_bench.COND[c['cond']][2]})", c))
    for p, t in T.items():
        L.append(f"F0 band tests {p}: " + "; ".join(f"{k}: {'pass' if v[0] else 'fail' if v[0] is not None else 'n/a'} {v[1]}" for k, v in t.items()))
    full = {p: len(t) == 4 and all(v[0] for v in t.values()) for p, t in T.items()}
    if not all(len(T[p]) == 4 for p in ("U1", "A150")):
        L.append("F0 band: not every test read for U1 and A150, no claim")
    else:
        L.append("F0 band: " + ("R-general-passes (" + ", ".join(p for p in ("U1", "A150") if full[p]) + " meets all four)" if full["U1"] or full["A150"]
                                else "between, no claim (only V-re meets all four)" if full.get("V-re") else "R-general-fails (no pilot meets all four)"))
    return L


if __name__ == "__main__":
    emit(read(), F0 / "result.txt")

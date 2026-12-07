"""Plan row D8n (research 18:09 CT 12-02; approved, A229 note 18:09): D8m's machinery exactly on A150 (runs/P12/A/checkpoint.pt, deal
seed 9701, energy_bench's index 21) but for the leaf of its full-width search: the recipe's own default probe leaf ('minus': a line
ending at the other seat's decision scores minus that seat's value, env/agents.js; the leaf C49-sd's recipe distils, and P7b now
does) in place of A150's calibrated D8m head ('seat'). D8d's 4 lists at -4, 0, +4 and +8 basic Energy, 8 deals a field deck, the
full-width root and settings (k 64, 4 determinizations, max 40 steps, common random numbers), the searched arm in two stages under 30
minutes; the greedy arm reused from D8m on the same deals. Beside: D8m's A150 searched arm (the D8m head) and greedy arm, paired by
deal, and the difference between the two leaves. One checkpoint at one deal seed: a paired diagnostic for reading P7b's count band.
Evaluation only.

  .venv/Scripts/python -m rl.d8n_bench --run <rl.energy_bench --run arguments>    (the searched arm with the probe leaf)
  .venv/Scripts/python -m rl.d8n_bench --read
  .venv/Scripts/python -m rl.d8n_bench --check     (D8m's own head cells read as the probe arm: D8m's A150 lines reproduced)
"""
import json
import math
import sys
from pathlib import Path

import numpy as np

from rl.outcome_head import emit

ROOT = Path(__file__).resolve().parent.parent
D8N, D8M = ROOT / "runs/D8n", ROOT / "runs/D8m"
S = 21                                      # energy_bench's deal-seed index: 21 -> 9701, D8m's A150 arm
LV = (-4, 0, 4, 8)
PAIRS = ((0, 4), (4, 8), (0, -4))
LAB = {(0, 4): "+4 minus 0", (4, 8): "+8 minus +4", (0, -4): "-4 minus 0"}
D8M_LINE = {(0, 4): (-0.0183, 0.0202), (4, 8): (-0.0476, 0.0203), (0, -4): (-0.0822, 0.0208)}   # D8m's A150 full width, as printed (#1417)


def run(argv: list) -> None:
    """energy_bench's run with the searched player's leaf set to the recipe's own ('minus') and no outcome head served."""
    import rl.energy_bench as eb
    import rl.outcome_head as oh
    eb.FULL = {**eb.FULL, "leaf": "minus"}
    oh.wrap = lambda model, head: model         # energy_bench imports wrap inside run: the probe leaf reads the model's own value
    print(f"D8n: rl.energy_bench {' '.join(argv)} | search {eb.FULL} (the recipe's own probe leaf, no head)", flush=True)
    eb.main(argv)


def stages(base: Path) -> list:
    return [base / "full" / f"s{S}-{h}.json" for h in ("lo", "hi")]


def read(probe_base: Path = D8N / "A150") -> list:
    from rl.energy_bench import D8D_BODIES, SEEDS, cells_of
    se = lambda x: float(x.std(ddof=1) / math.sqrt(len(x))) if len(x) > 1 else float("nan")
    has = lambda src, bi, key: all(q in src.get(bi, {}).get(key, {}) for q in LV)
    sl = lambda src, ks, ab: np.array([src[bi][k][ab[1]] - src[bi][k][ab[0]] for bi in D8D_BODIES for k in ks[bi]])
    P = {"probe": cells_of([(S, f) for f in stages(probe_base)], [S]), "head": cells_of([(S, f) for f in stages(D8M / "A150")], [S]),
         "greedy": cells_of([(S, D8M / "A150" / "greedy" / f"s{S}.json")], [S])}
    L = [f"D8n: A150 (runs/P12/A/checkpoint.pt, deal seed {SEEDS[S]}) with one-turn full-width search over the recipe's own probe leaf "
         f"('minus'), on D8m's A150 deals and D8d's 4 lists at -4, 0, +4, +8; beside, D8m's A150 full width over the D8m head and its greedy "
         f"arm, paired by deal; one checkpoint, a lead; evaluation only"]
    errs = games = 0
    for f, lv in zip(stages(probe_base), ("-4 and 0", "+4 and +8")):
        if f.exists():
            c = json.loads(f.read_text(encoding="utf-8"))
            ss, e = c.get("search_stats", {}), sum(x["error"] for x in c["results"])
            errs, games = errs + e, games + len(c["results"])
            L.append(f"probe full width, levels {lv}: {len(c['results'])} games, {e} errors, {c['seconds']:.0f} s | search lines "
                     f"{ss.get('lines', 0)}, cut at maxSteps {ss.get('capped', 0)} ({ss.get('capped', 0) / max(ss.get('lines', 0), 1):.2%})")
    gk = {bi: sorted(k for k in P["greedy"].get(bi, {}) if has(P["greedy"], bi, k)) for bi in D8D_BODIES}
    pk = {bi: sorted(k for k in P["probe"].get(bi, {}) if has(P["probe"], bi, k) and has(P["greedy"], bi, k)) for bi in D8D_BODIES}
    short = [f"{bi} {len(pk[bi])} of {len(gk[bi])}" for bi in D8D_BODIES if P["probe"].get(bi) and len(pk[bi]) < len(gk[bi])]
    cut = bool(short) and all(f.exists() for f in stages(probe_base))
    if cut:
        L.append(f"probe full width: cells cut by the deadline (deals at all four levels against greedy's, by list): {'; '.join(short)}")
    elif short:
        L.append("probe full width: its second stage (+4 and +8) not yet run" if stages(probe_base)[0].exists() else
                 "probe full width: its first stage (-4 and 0) not yet run")
    if games and errs / games > 0.02:
        L.append(f"D8n: STOP RULE: game errors over 2% ({errs} of {games})")
    if any(len(v) < 20 for v in pk.values()):
        L.append(f"D8n band: not read (the probe arm on 20 or more shared deals for {sum(len(v) >= 20 for v in pk.values())} of 4 lists)")
        return L
    fp = {ab: sl(P["probe"], pk, ab) for ab in PAIRS}
    g = {ab: sl(P["greedy"], pk, ab) for ab in PAIRS}
    L.append("probe (the recipe's own leaf), over the 4 lists, paired by deal: full width "
             + ", ".join(f"{LAB[ab]} {fp[ab].mean():+.4f} ({se(fp[ab]):.4f})" for ab in PAIRS)
             + " | search minus greedy " + ", ".join(f"{LAB[ab]} {(fp[ab] - g[ab]).mean():+.4f} ({se(fp[ab] - g[ab]):.4f})" for ab in PAIRS))
    hk = {bi: [k for k in pk[bi] if has(P["head"], bi, k)] for bi in D8D_BODIES}
    if all(len(v) >= 20 for v in hk.values()):
        fh, fq = {ab: sl(P["head"], hk, ab) for ab in PAIRS}, {ab: sl(P["probe"], hk, ab) for ab in PAIRS}
        L.append("beside, on the deals both searched arms share: the D8m head's full width "
                 + ", ".join(f"{LAB[ab]} {fh[ab].mean():+.4f} ({se(fh[ab]):.4f})" for ab in PAIRS)
                 + " | probe minus head " + ", ".join(f"{LAB[ab]} {(fq[ab] - fh[ab]).mean():+.4f} ({se(fq[ab] - fh[ab]):.4f})" for ab in PAIRS))
    L.append("beside, as D8m printed them (#1417): A150 full width with the D8m head " + ", ".join(f"{LAB[ab]} {m:+.4f} ({s_:.4f})" for ab, (m, s_)
             in D8M_LINE.items()) + " | greedy +4 minus 0 +0.0312 (0.0174)")
    p4, s4, pm, sm = float(fp[(0, 4)].mean()), se(fp[(0, 4)]), float(fp[(0, -4)].mean()), se(fp[(0, -4)])
    if cut:
        band = "no claim: the deadline cut full-width cells"
    elif p4 > 2 * s4:
        band = ("R-probe-high: the recipe's own search still prefers 4 more Energy, so P7b's count readout distils a search that wants more, "
                "its null is expected and speaks to that search, and only a calibrated head's search prices near the lists")
    elif pm < -2 * sm:
        band = ("R-probe-near: the recipe's own search also prices the lists within about 2 cards, so P7b's count band reads as distilling a "
                "near-list search, and the cheaper leaf can stand in for the calibrated head when level D prices with search")
    else:
        band = "between, no claim"
    L.append(f"D8n band (one checkpoint, a lead): {band} | probe full width +4 minus 0 {p4:+.4f} (2 SE {2 * s4:.4f}), -4 minus 0 {pm:+.4f} "
             f"(2 SE {2 * sm:.4f})")
    return L


def check() -> list:
    """D8m's own A150 head cells read as the probe arm: its full-width lines must reproduce D8m's printed A150 line."""
    L = read(D8M / "A150")
    line = next((x for x in L if x.startswith("probe (the recipe's own leaf)")), "")
    want = [f"{LAB[ab]} {m:+.4f} ({s_:.4f})" for ab, (m, s_) in D8M_LINE.items()]
    ok = all(w in line for w in want)
    return [f"D8n reader check (D8m's head cells as the probe arm reproduce D8m's printed A150 full width {want}): {ok}"]


def main(argv=None) -> None:
    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] == ["--run"]:
        run(argv)
    elif argv[:1] == ["--read"]:
        emit(read())
    elif argv[:1] == ["--check"]:
        emit(check())
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()

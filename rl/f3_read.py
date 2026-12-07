"""Plan row F3 (design §F.11): the row's readout lines, per stage, arm and seed, from runs/F3/<arm>-s<seed>/st<K>/result.txt (rl/f1_checks.py's) and the
run's log.jsonl; then S against C paired by stage; then F1's own P-s<seed> stages 3 and 4 beside C (the audit's change 4). Written to runs/F3/result.txt.

Check 5's per-turn play shares exist only on the even stages (they come from check 3's games). The training log (rl.train's keys) gives S's probe
decisions: sd_kl (the KL of the target from the policy on the probes), sd_agree (the policy's top move among the searched ones is the search's best),
search_distill {probes, low_df, t_at_least_2, cands, t_at_least_c, t_at_least_5} and collect_s / train_s. The target's own mass on Trainer plays is not in
the log: probes carry move indices, not keys.

  .venv/Scripts/python -m rl.f3_read [--per 24] [--start 48] [--seeds 2 3]
"""
import argparse
import json
import math
import re
import statistics
from pathlib import Path

from rl.outcome_head import emit

ROOT = Path(__file__).resolve().parent.parent
SIX = ("Bill", "Professor Oak", "Computer Search", "PlusPower", "Gust of Wind", "Scoop Up")


def parse(path: Path) -> dict:
    """One result.txt: the check-5 shares {card: share}, and win shares {ablation, tbot, simple: (share, lo, hi)}, E_self pooled and the endings line."""
    d = {"shares": None, "wins": {}, "eself": None, "endings": None, "gap": None, "e": None}
    if not path.exists():
        return d
    for l in path.read_text(encoding="utf-8").splitlines():
        m = re.search(r"check 6, P27's measure on \d+ searched decisions: searched-best is a Trainer at (\d\.\d+); median mass on it (\d\.\d+) \(95% (\d\.\d+) to (\d\.\d+)\)", l)
        if m:
            d["gap"] = tuple(float(x) for x in m.groups())          # (search-best Trainer share, policy mass median, lo, hi): A243's gap
        m = re.search(r"E_self pooled \(\d+ deals\): E_self ([+-]\d+\.\d+) \(95% ([+-]\d+\.\d+) to ([+-]\d+\.\d+)\)", l)
        if m:
            d["e"] = tuple(float(x) for x in m.groups())             # (point, lo, hi): A244's E_self band
        if "(check 5) per-turn play share" in l:
            d["shares"] = {}
            for part in l.split("before the attack): ")[-1].split("; "):
                m = re.match(r"(.+) (\d\.\d+) of \d+", part)
                if m:
                    d["shares"][m.group(1)] = float(m.group(2))
        for key, tag in (("ablation", " ablation ("), ("tbot", " tbot ("), ("simple", " simple (")):
            m = re.search(r"win share (\d\.\d+) \(95% CI (\d\.\d+) to (\d\.\d+)", l)
            if tag in l and m:
                d["wins"][key] = tuple(float(x) for x in m.groups())
        if "E_self pooled (" in l and "beside" not in l:
            d["eself"] = l.split(": ", 1)[1][:60]
        if l.startswith("check 5, training games' endings"):
            d["endings"] = l.replace("check 5, training games' endings, ", "")
    return d


def median_six(shares) -> float:
    """The median of Evan's six cards' shares (cards missing from the line are left out)."""
    v = [shares[c] for c in SIX if shares and c in shares]
    return statistics.median(v) if v else float("nan")


def stage_rows(log: Path, lo: int, hi: int) -> list:
    """The training log's rows with lo <= iteration < hi."""
    if not log.exists():
        return []
    rows = [json.loads(x) for x in log.read_text(encoding="utf-8").splitlines() if x.strip()]
    return [r for r in rows if lo <= r.get("iteration", -1) < hi]


def probe_line(rows: list) -> str:
    """S's probe decisions over a stage: the log's keys averaged per iteration."""
    sd = [r["search_distill"] for r in rows if r.get("search_distill")]
    if not sd:
        return "no search_distill rows in the log"
    mean = lambda k: sum((r.get(k) or 0) for r in rows) / len(rows)
    tot = lambda k: sum((s.get(k) or 0) for s in sd)
    return (f"probes {tot('probes')} (low-df {tot('low_df')}), candidates with a t {tot('cands')}, t>=2 on {tot('t_at_least_2')}, pushed at the clip {tot('t_at_least_c')}; "
            f"sd_kl {mean('sd_kl'):.4f}, sd_agree {mean('sd_agree'):.4f}; collect {mean('collect_s'):.1f} s, train {mean('train_s'):.1f} s an iteration "
            f"(the search's own seconds are not logged: read collect against C's)")


def se(t: tuple) -> float:
    """SE from a 95% interval."""
    return (t[2] - t[1]) / 3.92


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--per", type=int, default=20)                # runs/F3/chain.sh's PER (S's timing pilot, #1609)
    ap.add_argument("--start", type=int, default=48)
    ap.add_argument("--seeds", type=int, nargs="+", default=[2, 3])
    a = ap.parse_args(argv)
    L = ["F3 readout (design §F.11): S (search target, clip 5, native leaf) against C (PPO only), Haymaker mirror, from F1's stage-2 checkpoints",
         "check 5's per-turn shares exist on even stages only (odd stages: ablation, SimpleBot, T-bot, E_self and the endings)"]
    got = {}
    for seed in a.seeds:
        for arm in ("C", "S"):
            run = ROOT / "runs" / "F3" / f"{arm}-s{seed}"
            for k in range(1, 4):                                  # at most 3 stages (A243)
                lo, hi = a.start + a.per * (k - 1), a.start + a.per * k
                f = run / f"st{k}" / "result.txt"
                if not f.exists():
                    continue
                d = parse(f)
                rows = stage_rows(run / "log.jsonl", lo, hi)
                got[(arm, seed, k)] = d
                tag = f"{arm}-s{seed} stage {k} (iterations {lo}-{hi - 1})"
                if d["shares"]:
                    d["med"] = median_six(d["shares"])
                    six = ", ".join("%s %.3f" % (c, d["shares"][c]) for c in SIX if c in d["shares"])
                    rest = ", ".join("%s %.3f" % (c, v) for c, v in d["shares"].items())
                    L.append(f"{tag}: per-turn play share, median of Evan's six {d['med']:.4f} ({six}); all {len(d['shares'])} cards: {rest}")
                else:
                    L.append(f"{tag}: check 5's per-turn shares: not read (odd stage or no result)")
                w = d["wins"]
                L.append(f"{tag}: " + "; ".join(f"{n} {w[key][0]:.4f} ({w[key][1]:.4f} to {w[key][2]:.4f})" for key, n in
                                               (("ablation", "ablation"), ("simple", "SimpleBot"), ("tbot", "T-bot beside")) if key in w)
                         + f"; E_self pooled {d['eself']}; training endings {d['endings']}")
                if arm == "S":
                    L.append(f"{tag}: probe decisions: {probe_line(rows)}")
                else:
                    L.append(f"{tag}: training time: collect {statistics.mean(r['collect_s'] for r in rows):.1f} s, train {statistics.mean(r['train_s'] for r in rows):.1f} s an iteration"
                             if rows else f"{tag}: no log rows")
    L.append("S against C, paired by stage, on the rebanded question (A243: the search-policy gap; A244: E_self). Per stage: R-closes-gap's conditions "
             "(S's check-6 policy mass on the search-best Trainer at least 3x C's, S's six-median share at least 2x C's, S's ablation not below C's by 2 SE); "
             "R-target-wrong's (S's shares up by that much but S's ablation or SimpleBot below C's by 2 SE); R-price-follows' (S lifts the six and S's E_self "
             "below C's by 2 SE). The bands need their conditions at 2 straight readouts at both seeds; R-no-gain otherwise")
    met = {}
    for seed in a.seeds:
        for k in range(1, 4):
            s, c = got.get(("S", seed, k)), got.get(("C", seed, k))
            if not s or not c:
                continue
            parts, below = [], {}
            for key, n in (("ablation", "ablation"), ("simple", "SimpleBot")):
                if key in s["wins"] and key in c["wins"]:
                    dd, ss = s["wins"][key][0] - c["wins"][key][0], math.hypot(se(s["wins"][key]), se(c["wins"][key]))
                    below[key] = dd < -2 * ss
                    parts.append(f"{n} {dd:+.4f} ({dd / ss:+.1f} SE)")
            gap_up = s["gap"] and c["gap"] and s["gap"][1] >= 3 * c["gap"][1]
            six_up = "med" in s and "med" in c and s["med"] >= 2 * c["med"]
            if s["gap"] and c["gap"]:
                parts.append(f"check-6 policy mass on the search-best Trainer S {s['gap'][1]:.4f} vs C {c['gap'][1]:.4f} (search-best a Trainer at {s['gap'][0]:.4f} / {c['gap'][0]:.4f})")
            if "med" in s and "med" in c:
                parts.append(f"median of Evan's six S {s['med']:.4f} vs C {c['med']:.4f}")
            e_below = None
            if s["e"] and c["e"]:
                de, sse = s["e"][0] - c["e"][0], math.hypot((s["e"][2] - s["e"][1]) / 3.92, (c["e"][2] - c["e"][1]) / 3.92)
                e_below = de < -2 * sse
                parts.append(f"E_self S {s['e'][0]:+.2f} vs C {c['e'][0]:+.2f} ({de / sse:+.1f} SE)")
            closes = bool(gap_up and six_up and not below.get("ablation", False))
            wrong = bool(gap_up and six_up and (below.get("ablation", False) or below.get("simple", False)))
            price = bool(six_up and e_below)
            met[(seed, k)] = (closes, wrong, price)
            L.append(f"s{seed} stage {k}: " + "; ".join(parts) + f" | this readout: R-closes-gap {closes}, R-target-wrong {wrong}, R-price-follows {price}")
    for band, i in (("R-closes-gap", 0), ("R-target-wrong", 1), ("R-price-follows", 2)):
        per = {seed: any(met.get((seed, k), (0, 0, 0))[i] and met.get((seed, k + 1), (0, 0, 0))[i] for k in (1, 2)) for seed in a.seeds}
        L.append(f"band {band}: 2 straight readouts at seed " + ", ".join(f"{s} {v}" for s, v in per.items()) + f" -> {'met' if all(per.values()) else 'not met (yet)'}")
    L.append("P-s2's own later stages beside C (F1's runs, plain PPO, the audit's change 4; F1 stage j covers iterations 24(j-1)-24j-1, so F1 stage 3 (48-71) spans F3 stage 1 (48-67 at 20 a stage) and the start of stage 2; stage 4 (72-95) the rest)")
    for seed in a.seeds:
        for j in (3, 4):
            f = ROOT / "runs" / "F1" / f"P-s{seed}" / f"st{j}" / "result.txt"
            if f.exists():
                w = parse(f)["wins"]
                L.append(f"F1 P-s{seed} stage {j}: " + "; ".join(f"{n} {w[key][0]:.4f} ({w[key][1]:.4f} to {w[key][2]:.4f})" for key, n in
                                                                (("ablation", "ablation"), ("simple", "SimpleBot")) if key in w))
    emit(L, ROOT / "runs" / "F3" / "result.txt")


if __name__ == "__main__":
    main()

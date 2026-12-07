"""Plan row S7 (training logs only, no games; A244's RESEARCH CALL, part 2): is self-play on the fixed mirror sliding back toward
deck-out games late in training, and does the list's Energy price follow the slide?

Per arm (runs/F1/<arm>): (a) each iteration's training-game ending shares from log.jsonl (deck-out, Prizes, no-Pokemon over its
games), the stage means (stage s = iterations 24 (s - 1) ... 24 s - 1) with SE across the stage's iterations, the deck-out share's
linear trend on iteration over stages 4-8 (iterations 72-191) per 24 iterations with a block-bootstrap SE (blocks of 4 consecutive
iterations, 1,000 draws), and stage 8 minus stage 5. The log does not split learner-against-learner games from games against
snapshots (one kind, "PP"), so the caveat stands unread. (b) steps per game by stage. (c) per stage, the E_self pooled line of
st<s>/result.txt: M(+4) - M(0) and its deck-out term, against the stage's training deck-out share, pooled over arms (OLS slope,
SE by bootstrap over (arm, stage) points). (d) beside: Bill's and Professor Oak's per-turn play shares where a stage prints check 5.

  .venv/Scripts/python -m rl.s7_read            writes runs/S7/result.txt
"""
import json
import re
from pathlib import Path

import numpy as np

from rl.outcome_head import emit

ROOT = Path(__file__).resolve().parent.parent
F1 = ROOT / "runs/F1"
ARMS = ("P-s2", "G-s2", "P-s3", "G-s3")
BANDED = ("P-s2", "G-s2")
ENDS = ("deck-out", "prizes", "no-pokemon")
STAGE = 24
BOOT = 1000


def log_rows(arm: str) -> list:
    """[(iteration, {ending: share}, steps per game)] for iterations with games."""
    out = []
    for line in (F1 / arm / "log.jsonl").read_text(encoding="utf-8").splitlines():
        x = json.loads(line)
        g = x.get("games") or 0
        if g and "endings" in x:
            out.append((x["iteration"], {e: x["endings"].get(e, 0) / g for e in ENDS}, x.get("steps_per_game", np.nan)))
    return out


def trend(it: np.ndarray, y: np.ndarray, rng) -> tuple:
    """(slope per 24 iterations, block-bootstrap SE) of y on iteration."""
    slope = lambda a, b: np.polyfit(a, b, 1)[0] * STAGE
    s = slope(it, y)
    nb = max(1, len(it) // 4)
    blocks = [np.arange(i * 4, min((i + 1) * 4, len(it))) for i in range(nb)]
    bs = []
    for _ in range(BOOT):
        idx = np.concatenate([blocks[j] for j in rng.integers(nb, size=nb)])
        if len(set(it[idx])) > 1:
            bs.append(slope(it[idx], y[idx]))
    return s, float(np.std(bs, ddof=1))


def stage_line(arm: str, s: int) -> dict:
    """The stage's E_self pooled numbers (M(+4) - M(0), its SE, the deck-out term) and Bill's and Oak's check-5 shares, if printed."""
    f = F1 / arm / f"st{s}" / "result.txt"
    if not f.exists():
        return {}
    t = f.read_text(encoding="utf-8")
    d = {}
    m = re.search(r"^E_self pooled \(\d+ deals\): E_self ([+-][\d.]+).*?M\(\+4\)-M\(0\) ([+-][\d.]+) \(SE ([\d.]+)\).*?deck-out ([+-][\d.]+) \(share", t, re.M)
    if m:
        d.update(E=float(m.group(1)), c4=float(m.group(2)), c4se=float(m.group(3)), do=float(m.group(4)))
    for card in ("Bill", "Professor Oak"):
        m = re.search(r"per-turn play share.*?" + card + r" ([\d.]+) of (\d+)", t)
        if m:
            d[card] = float(m.group(1))
    return d


def read() -> list:
    rng = np.random.default_rng(0)
    L = ["S7: the training games' endings by iteration on the fixed mirror (runs/F1/<arm>/log.jsonl) and the stage readouts' E_self split "
         "(st<s>/result.txt); stages of 24 iterations; trends over stages 4-8 (iterations 72-191), block-bootstrap SEs (blocks of 4 iterations); "
         "the log does not split learner-against-learner games from snapshot games (one kind, PP): that caveat is unread"]
    pts, verdict, p3_stages = [], {}, {}
    for arm in ARMS:
        if not (F1 / arm / "log.jsonl").exists():
            L.append(f"{arm}: no log")
            continue
        R = log_rows(arm)
        it = np.array([r[0] for r in R], float)
        Y = {e: np.array([r[1][e] for r in R]) for e in ENDS}
        steps = np.array([r[2] for r in R], float)
        st = (it // STAGE).astype(int) + 1
        L.append(f"{arm}: iterations {int(it.min())}-{int(it.max())} ({len(R)} with games)")
        full = [s for s in sorted(set(st)) if int((st == s).sum()) >= STAGE]
        p3_stages[arm] = max(full) if full else 0          # the last complete stage: a stage of 3 iterations is not reached
        sm = {}
        for s in sorted(set(st)):
            sel = st == s
            n = int(sel.sum())
            parts = []
            for e in ENDS:
                y = Y[e][sel]
                se = float(np.std(y, ddof=1) / np.sqrt(n)) if n > 1 else np.nan
                parts.append(f"{e} {y.mean():.3f} (SE {se:.3f})")
                if e == "deck-out":
                    sm[s] = (y.mean(), se, n)
            sl = stage_line(arm, s)
            extra = ""
            if "c4" in sl:
                extra = f" | E_self {sl['E']:+.2f}, M(+4)-M(0) {sl['c4']:+.4f} (SE {sl['c4se']:.4f}), its deck-out term {sl['do']:+.4f}"
                pts.append((arm, s, sm[s][0], sl["do"], sl["c4"]))
            for card in ("Bill", "Professor Oak"):
                if card in sl:
                    extra += f" | {card} {sl[card]:.3f}"
            L.append(f"{arm} stage {s} ({n} iterations): " + ", ".join(parts) + f" | steps per game {np.nanmean(steps[sel]):.1f}" + extra)
        late = (it >= 3 * STAGE) & (it < 8 * STAGE)
        if late.sum() >= 8 and len(set(st[late])) >= 2:
            b, se = trend(it[late], Y["deck-out"][late], rng)
            stages = sorted(set(st[late]))
            line = f"{arm} (a) deck-out trend over stages {stages[0]}-{stages[-1]}: {b:+.4f} a stage (block-bootstrap SE {se:.4f})"
            if 5 in sm and 8 in sm:
                d = sm[8][0] - sm[5][0]
                dse = float(np.hypot(sm[8][1], sm[5][1]))
                line += f" | stage 8 minus stage 5 {d:+.3f} (SE {dse:.3f})"
            if arm in BANDED and 5 in sm and 8 in sm:
                verdict[arm] = (b > 2 * se) and (d >= 0.10)
            elif arm not in BANDED and len(stages) >= 2:
                verdict[arm] = (b > 2 * se)                 # the replication: the trend alone (the auditor's change)
            L.append(line)
        else:
            L.append(f"{arm} (a) deck-out trend: fewer than 8 iterations past stage 3, not read")
    if len(pts) >= 4:
        x = np.array([p[2] for p in pts]); y = np.array([p[3] for p in pts]); c = np.array([p[4] for p in pts])
        sl = lambda a, b: np.polyfit(a, b, 1)[0]
        b1 = sl(x, y)
        bs = [sl(x[i], y[i]) for i in (rng.integers(len(pts), size=len(pts)) for _ in range(BOOT)) if len(set(x[i])) > 1]
        b2 = sl(x, c)
        bs2 = [sl(x[i], c[i]) for i in (rng.integers(len(pts), size=len(pts)) for _ in range(BOOT)) if len(set(x[i])) > 1]
        L.append(f"(c) pooled over {len(pts)} (arm, stage) points: the +4 contrast's deck-out term on the stage's training deck-out share, slope "
                 f"{b1:+.4f} (bootstrap SE {np.std(bs, ddof=1):.4f}) | the whole +4 contrast on it, slope {b2:+.4f} (SE {np.std(bs2, ddof=1):.4f})")
        prices = b1 > 2 * np.std(bs, ddof=1)
    else:
        L.append("(c) fewer than 4 (arm, stage) points with an E_self line: not read")
        prices = False
    if all(a in verdict for a in BANDED):
        # The auditor's change (A244 note, 04:48 CT 12-06): P-s2's and G-s2's figures were seen before the bands, so P-s3 is the binding
        # replication; R-slide needs P-s3's trend over stages 4-8 above 0 by 2 SE too, and P-s3 short of stage 8 reads between.
        slide = all(verdict[a] for a in BANDED)
        p3_full = p3_stages.get("P-s3", 0) >= 8
        p3_ok = verdict.get("P-s3", False)
        if not slide:
            band = "R-noise (P-s2 or G-s2: trend within 2 SE of 0, or stage 8 within 0.10 of stage 5)"
        elif not p3_full:
            band = f"between on the replication (P-s2 and G-s2 slide; P-s3 is short of stage 8, its last complete stage {p3_stages.get('P-s3', 0)}; its own trend above 0 by 2 SE: {p3_ok})"
        elif not p3_ok:
            band = "between (P-s2 and G-s2 slide; P-s3's trend over stages 4-8 is not above 0 by 2 SE)"
        else:
            band = "R-slide-prices" if prices else "R-slide (the price does not follow by 2 SE)"
        L.append(f"S7 band: {band} | per arm (P-s2, G-s2: trend above 0 by 2 SE and stage 8 minus 5 at least 0.10; P-s3: trend above 0 by 2 SE): "
                 + ", ".join(f"{a} {verdict[a]}" for a in verdict))
    else:
        L.append("S7 band: P-s2 or G-s2 lacks stages 5 and 8, no claim")
    return L


if __name__ == "__main__":
    out = ROOT / "runs/S7"
    out.mkdir(parents=True, exist_ok=True)
    emit(read(), out / "result.txt")

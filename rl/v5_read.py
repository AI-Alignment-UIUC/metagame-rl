"""Plan row V5 (A216 addenda 1 and 2; evaluation only): C103's 10-27 bench rerun on today's engine with the same weights
(C49-sd, bit-identical to C103's start pilot). The archived tool runs unchanged (`notes/scripts/trainer_value.py`, a copy
of `notes/scripts-archive/trainer_value.py`, C103's own path); this reads its output against C103's stored files: the
bench's identity (the tool's hash, the pair list, numpy's install), each pair's 64-game rate against the stored one, the
games' endings, and the curve by C103's own method (`c103_read.py`'s `curve`, copied) per seed and pooled, with the row's
bands.

  .venv/Scripts/python -m rl.v5_read
"""
import ast
import collections
import hashlib
import json
import os
import time
from pathlib import Path

import numpy as np

from rl.outcome_head import emit

ROOT = Path(__file__).resolve().parents[1]
OLD = ROOT / "runs/archive-2026-11/probe/C103-energy-curve"
NEW = ROOT / "runs/V5"
OLD_KEY, NEW_KEY = "ar/data/start.pt", "runs/archive-2026-11/ar/data/start.pt"
SEEDS = (91, 2)


def curve(pairs, per_pair, names):
    """c103_read.py's curve, copied unchanged: {shift: (pooled share, SE, {list: share})} with shift = +K / -K."""
    by = collections.defaultdict(list)
    for p, s in zip(pairs, per_pair):
        g = p["group"]
        by[int(g[6:].split("#")[0])].append((names[p["base"]], 1 - s))
    out = {}
    for k, xs in sorted(by.items()):
        v = np.array([x for _, x in xs])
        se = float(np.sqrt(sum(max(x * (1 - x), 1e-4) / 64 for x in v)) / len(v))
        per = collections.defaultdict(list)
        for n, x in xs:
            per[n].append(x)
        out[k] = (float(v.mean()), se, {n: round(float(np.mean(x)), 3) for n, x in per.items()})
    return out


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()[:16]


def runs_of(log: Path, key: str) -> list:
    """The pilot's run lines ({'games': ..., 'errors': ..., 'endings': ...}) in a trainer_value run log, in order."""
    out = []
    if log.exists():
        for line in log.read_text(encoding="utf-8", errors="replace").splitlines():
            if line.startswith(key + " {'games'"):
                out.append(ast.literal_eval(line[len(key) + 1:]))
    return out


def read() -> list:
    import numpy
    a, b = ROOT / "notes/scripts/trainer_value.py", ROOT / "notes/scripts-archive/trainer_value.py"
    dist = [d for d in os.listdir(Path(numpy.__file__).parents[1]) if d.startswith("numpy-") and d.endswith(".dist-info")]
    when = time.strftime("%Y-%m-%d", time.localtime(os.path.getmtime(Path(numpy.__file__).parents[1] / dist[0]))) if dist else "unknown"
    L = [f"V5 bench identity: the tool run ({a.relative_to(ROOT).as_posix()}) sha {sha(a)}, the archived one sha {sha(b)}: "
         f"{'the same file' if sha(a) == sha(b) else 'DIFFERENT'} | numpy {numpy.__version__}, installed {when} (C103 ran 2026-10-27) | C103 "
         f"stored no variant decks, so they are rebuilt by the same seeded function from the same deck file"]
    names = [d["name"] for d in json.loads((ROOT / "runs/archive-2026-11/probe/BENCH/decks_P.json").read_text(encoding="utf-8"))]
    old_runs, new_runs = runs_of(OLD / "run.log", OLD_KEY), runs_of(NEW / "run.log", NEW_KEY)
    reads, pooled = {}, collections.defaultdict(list)
    for i, s in enumerate(SEEDS):
        fo, fn = OLD / f"greedy_s{s}.json", NEW / f"greedy_s{s}.json"
        if not fn.exists():
            L.append(f"seed {s}: not run")
            continue
        o, n = json.loads(fo.read_text(encoding="utf-8")), json.loads(fn.read_text(encoding="utf-8"))
        po, pn = o["players"][OLD_KEY]["per_pair"], n["players"][NEW_KEY]["per_pair"]
        eq = sum(abs(x - y) < 1e-9 for x, y in zip(po, pn))
        L.append(f"seed {s}: the pair list (base, variant, group, replaced) equal to C103's stored one {o['pairs'] == n['pairs']} "
                 f"({len(n['pairs'])} pairs) | pairs whose 64-game rate equals the stored one: {eq} of {len(po)}")
        for tag, rs in (("today", new_runs), ("C103", old_runs)):
            if i < len(rs):
                r = rs[i]
                L.append(f"seed {s} {tag}: games {r['games']}, errors {r['errors']} ({r['errors'] / max(r['games'], 1):.2%}), cut {r.get('cut')}, "
                         f"endings {r.get('endings')}, decisions a game {r.get('decisions_per_game')}")
        co, cn = curve(o["pairs"], po, names), curve(n["pairs"], pn, names)
        L.append(f"seed {s}, the variant's share against its list (16 pairs a shift, 64 games a pair; C103's SE): "
                 + " | ".join(f"{k:+d} today {cn[k][0]:.4f} ({cn[k][1]:.4f}) C103 {co[k][0]:.4f} ({co[k][1]:.4f}), difference "
                              f"{cn[k][0] - co[k][0]:+.4f} ({(cn[k][0] - co[k][0]) / np.hypot(cn[k][1], co[k][1]):+.2f} combined SE)" for k in cn))
        reads[s] = {k: (cn[k][0] - co[k][0], float(np.hypot(cn[k][1], co[k][1]))) for k in (4, 6)}
        for k in cn:
            pooled[k].append((cn[k][0], cn[k][1]))
    if len(reads) == 2:
        stored = json.loads((OLD / "readout.json").read_text(encoding="utf-8")).get(OLD_KEY, {})
        L.append("pooled over the two seeds (C103's readout method), today against C103's readout.json: "
                 + " | ".join(f"{k:+d} today {np.mean([x[0] for x in v]):.4f} ({np.sqrt(sum(x[1] ** 2 for x in v)) / len(v):.4f}) C103 "
                              f"{stored[str(k)]['share']:.4f} ({stored[str(k)]['se']:.4f})" for k, v in sorted(pooled.items()) if str(k) in stored))
        errs = [r["errors"] / max(r["games"], 1) for r in new_runs[:2]]
        within = all(abs(d) <= 2 * se for s in SEEDS for d, se in reads[s].values())
        changed = all(all(abs(reads[s][k][0]) > 2 * reads[s][k][1] for s in SEEDS) and np.sign(reads[SEEDS[0]][k][0]) == np.sign(reads[SEEDS[1]][k][0])
                      for k in (4, 6))
        if any(e > 0.02 for e in errs):
            band = "STOP RULE: game errors over 2%; not read"
        elif within:
            band = ("R-reproduces: at both seeds the +4 and +6 shares sit within 2 combined SE of C103's; the engine since 10-27 does not "
                    "change what these weights say on this bench")
        elif changed:
            band = ("R-changed: the +4 and +6 shares differ from C103's by more than 2 combined SE, with the same sign at both seeds; an "
                    "engine change since 10-27 moves the price of Energy under the same weights")
        else:
            band = "between, no claim"
        L.append(f"V5 band: {band}")
    return L


if __name__ == "__main__":
    emit(read())

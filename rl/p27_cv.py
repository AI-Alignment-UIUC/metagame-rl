"""P27 cross-validated (implementation's check of the readout's selection bias): pick the searched-best on re-deals 1-2 only,
read it against the policy's choice on re-deals 3-4 only. Per pilot and deal seed: the share of decisions whose held-out-picked
best is a Trainer play; on those, the held-out gain over the policy's choice (mean, SE by game) and the share where it is above
0; the same over all decisions. Evaluation of stored scores only; nothing runs."""
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path("C:/Users/evanc/Desktop/333/metagame-rl/runs/P27")


def se_by_game(vals, games):
    g = {}
    for v, k in zip(vals, games):
        g.setdefault(k, []).append(v)
    keys = list(g)
    rng = np.random.default_rng(0)
    boots = []
    for _ in range(1000):
        pick = rng.integers(len(keys), size=len(keys))
        xs = [x for i in pick for x in g[keys[i]]]
        boots.append(np.mean(xs))
    return float(np.std(boots, ddof=1))


for pilot in ("A150", "V-free"):
    for s in (1, 2):
        f = ROOT / pilot / f"s{s}.json"
        if not f.exists():
            continue
        D = json.loads(f.read_text(encoding="utf-8"))["decisions"]
        rows = []
        for d in D:
            sc = np.array([[np.nan if v is None else v for v in r] for r in d["scores"]], float)   # candidates x re-deals
            if sc.shape[1] < 4:
                continue
            ch = d["keys"].index(d["chosen"]) if "chosen" in d and d["chosen"] in d["keys"] else int(np.argmax(d["pi"]))
            a = np.nanmean(sc[:, :2], 1)
            b = np.nanmean(sc[:, 2:4], 1)
            if np.isnan(a).all() or np.isnan(b[ch]):
                continue
            best = int(np.nanargmax(a))
            gain = b[best] - b[ch]
            rows.append((d["keys"][best].startswith("trainer|"), best != ch, gain, d["pi"][best], (d["seed"], d["b"], d["o"], d["d"])))
        tr = [r for r in rows if r[0]]
        allg = [r[2] for r in rows]
        trg = [r[2] for r in tr]
        print(f"{pilot} s{s}: {len(rows)} decisions | picked on re-deals 1-2: a Trainer play in {len(tr) / len(rows):.4f}, not the policy's choice in "
              f"{np.mean([r[1] for r in rows]):.4f} | read on re-deals 3-4, gain of the pick over the policy's choice: all {np.mean(allg):+.4f} (SE "
              f"{se_by_game(allg, [r[4] for r in rows]):.4f}), above 0 in {np.mean([x > 0 for x in allg]):.4f} | where the pick is a Trainer ({len(tr)}): "
              f"{np.mean(trg):+.4f} (SE {se_by_game(trg, [r[4] for r in tr]):.4f}), above 0 in {np.mean([x > 0 for x in trg]):.4f}, policy prob on it median "
              f"{np.median([r[3] for r in tr]):.4f}")

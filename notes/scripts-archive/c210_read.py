"""C210 (runs/probe/C210-target-reliability/record.md; log #1148, #1156): split-half reliability of stored search targets.
Usage: .venv/Scripts/python.exe -I notes/scripts/c210_read.py <dump dir>/buffer.json  (halves: first vs second half of each candidate's determinizations)"""
import json, sys
import numpy as np
buf = json.load(open(sys.argv[1], encoding="utf-8"))
rng = np.random.default_rng(0)
rows = []
for w in buf["workers"]:
    for p in w["probes"]:
        sc = p["scores"]; cands = p["cands"]
        both = [i for i, s in enumerate(sc) if s is not None and len(s) >= 2 and all(v is not None for v in s)]
        if len(both) < 2 or 0 not in both:
            continue
        h = min(len(sc[i]) for i in both) // 2; s1 = np.array([np.mean(sc[i][:h]) for i in both]); s2 = np.array([np.mean(sc[i][h:2*h]) for i in both])
        m = (s1 + s2) / 2
        z = both.index(0)
        t = int(np.argmax(m)); margin = float(m[t] - m[z])
        a = float(np.argmax(s1) == np.argmax(s2))
        a0 = float(np.mean([np.argmax(s1) == np.argmax(rng.permutation(s2)) for _ in range(200)]))
        sgn = float((s1[t] - s1[z] > 0) and (s2[t] - s2[z] > 0))
        rows.append((len(both), margin, a, a0, sgn, t == z))
r = np.array(rows, dtype=float)
print("probes with both dets:", len(r), " median candidates:", np.median(r[:, 0]))
for name, sel in [("all probes", np.ones(len(r), bool)), ("kept D 0.02", r[:, 1] >= 0.02), ("kept D 0.10", r[:, 1] >= 0.10)]:
    x = r[sel]
    if len(x) == 0:
        print(name, "none"); continue
    se = np.sqrt(x[:, 2].mean() * (1 - x[:, 2].mean()) / len(x))
    print(f"{name}: n {len(x)}  A {x[:,2].mean():.3f} (SE {se:.3f})  A0 {x[:,3].mean():.3f}  S {x[:,4].mean():.3f}"
          f"  median margin {np.median(x[:,1]):.4f}  median cands {np.median(x[:,0]):.0f}")

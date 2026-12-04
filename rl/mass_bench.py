"""Plan row P7's primary readout (evaluation only): a pilot's probability on the move one-turn full-width search (the
seat leaf, V4's head) prefers, at held-out decisions where that move starts outside C49-sd's top 4. P3's root lines held
no states, so the buffer is rebuilt the same way with its states (env/tools/mass_worker.js: P6's probes and search on a
fresh deal seed, the 24 lists and their 8 minus and 8 plus copies, clock 20-45), once, before any P7 run reads it.

  .venv/Scripts/python -m rl.mass_bench --build                    (runs/P7/mass-buffer.json)
  .venv/Scripts/python -m rl.mass_bench --mass <checkpoint> --name <arm-seed-stage>
A buffer for another pilot (P7b on A150, A228): --build --pilot <its checkpoint> --head <its calibrated head> --buf <path>; a read
on it is saved in a "mass" folder beside that buffer.
"""
import argparse
import json
import math
import sys
import time

import numpy as np
import torch

from rl.outcome_head import emit
from rl.remote import TOKEN_INPUTS, trim_inputs
from rl.swap_bench import DATA, ROOT

PILOT = "runs/baseline/C49-sd/model_it00199.pt"
HEAD = "runs/V4/head.pt"
CLOCK = [20, 45]
GAME_SEED = 9701                                          # P6 used 9401 and 9402; training draws its own deals
WORKER = "env/tools/mass_worker.js"
BUF = "runs/P7/mass-buffer.json"
OUT = ROOT / "runs/P7/mass"
FIELDS = {"tok_card": ("tokCard", np.int16), "tok_kind": ("tokKind", np.uint8), "tok_aux": ("tokAux", np.uint8), "glob": ("glob", np.uint8),
          "slots": ("slots", np.uint8), "cand": ("cand", np.int16), "n_cand": ("nCand", np.int32)}


def build(a) -> None:
    from rl import limits
    from rl.gpu_matrix import canon_of, chain_of, history_of, jobs_for, load_policy, shards_for
    from rl.outcome_head import wrap
    from rl.remote import RemotePool
    from rl.swap_bench import hold
    BUF = ROOT / a.buf
    if BUF.exists():
        return print(f"{a.buf} exists: the buffer is built once")
    BUF.parent.mkdir(parents=True, exist_ok=True)
    L = json.loads((DATA / "lists.json").read_text(encoding="utf-8"))[: a.limit or None]
    V = [x for x in json.loads((DATA / "variants_s1.json").read_text(encoding="utf-8")) if x["list"] < len(L)]
    decks = L + [{"name": f"{L[x['list']]['name']} {x['dir']} {x['v']}", "cards": x["cards"]} for x in V]
    pairs = [(x["list"], len(L) + q) for q, x in enumerate(V)]
    jobs = jobs_for(len(decks), a.games, a.game_seed, pairs=pairs, pair_keys=[x["list"] for x in V])
    workers = limits.cap_workers(a.workers)
    limits.apply("cuda", workers)
    models = {0: wrap(load_policy(a.pilot, "cuda")[0], a.head)}
    hold(print)
    rp = RemotePool(workers, script=WORKER)
    rp.pace = 0.25
    t0 = time.time()
    try:
        replies = []
        for r, shards in enumerate(shards_for(jobs, workers, keyed=True)):
            msgs = [{"cmd": "massbuf", "encoding": "tokens", "decks": decks, "jobs": s, "concurrency": 64, "history": history_of(models),
                     "chain": chain_of(models), "canon": canon_of(models), "roundTurns": CLOCK, "probeP": 0.05, "maxProbes": 4, "dets": 4,
                     "seed": (a.game_seed * 7919 + r) * 64 + w} for w, s in enumerate(shards)]
            replies += rp.collect(msgs, models, "cuda")
    finally:
        rp.close()
    bad = [x for x in replies if not x.get("ok")]
    if bad:
        sys.exit("STOP: a worker failed: " + str(bad[0].get("error"))[:800])
    buf = {"game_seed": a.game_seed, "games_a_pair": a.games, "seconds": round(time.time() - t0, 1),
           **{q: sum(x[q] for x in replies) for q in ("games", "gameErrors", "probes", "searched", "moved", "kept")},
           "states": [s for x in replies for s in x["states"]]}
    BUF.write_text(json.dumps(buf), encoding="utf-8")
    t = [s["t"] for s in buf["states"] if s["t"] is not None]
    print(time.strftime("%Y-%m-%d %H:%M:%S ") + f"mass buffer ({a.pilot}, leaf {a.head}): games {buf['games']} (errors {buf['gameErrors']}), "
          f"probes {buf['probes']}, searched {buf['searched']}, best not the policy's first {buf['moved']}, kept (best outside the policy's top 4) "
          f"{buf['kept']} ({buf['kept'] / max(buf['searched'], 1):.1%} of searched), of them t >= 2 {sum(x >= 2 for x in t)}; {buf['seconds']} s", flush=True)


@torch.no_grad()
def mass(a) -> list:
    from rl.gpu_matrix import load_policy
    buf = json.loads((ROOT / a.buf).read_text(encoding="utf-8"))
    S = buf["states"]
    model = load_policy(a.mass, "cuda")[0].eval()
    p_best, ent, p_first = [], [], []
    for i in range(0, len(S), 256):
        part = S[i:i + 256]
        inputs = [torch.from_numpy(np.stack([np.asarray(s["obs"][f], dtype=dt) if f != "nCand" else np.asarray([s["obs"][f]], dtype=dt)
                                             for s in part])).to("cuda") for _, (f, dt) in FIELDS.items()]
        inputs = [x.view(len(part), -1) if k != "n_cand" else x.view(-1) for k, x in zip(TOKEN_INPUTS, inputs)]
        logits, _ = model(*trim_inputs(inputs, model))
        mask = torch.zeros(logits.shape, dtype=torch.bool, device="cuda")
        for r, s in enumerate(part):
            mask[r, torch.tensor(s["legal"], device="cuda")] = True
        lp = torch.log_softmax(logits.float().masked_fill(~mask, -1e9), -1)
        p = lp.exp()
        for r, s in enumerate(part):
            p_best.append(float(p[r, s["best"]]))
            p_first.append(float(p[r, s["first"]]))
            ent.append(float(-(p[r] * lp[r]).masked_fill(~mask[r], 0.0).sum()))
    pb, en, t = np.array(p_best), np.array(ent), np.array([s["t"] if s["t"] is not None else -np.inf for s in S])
    games = np.array([s["gameSeed"] for s in S])

    def line(sel, label):
        x = pb[sel]
        g = games[sel]
        by = {}
        for v, k in zip(x, g):
            by.setdefault(k, []).append(v)
        m = float(x.mean())
        se = math.sqrt(sum((sum(v) - len(v) * m) ** 2 for v in by.values()) * len(by) / max(len(by) - 1, 1)) / len(x)
        return (f"{a.name} {label} ({len(x)} states): mass on the searched-best move {m:.4f} (SE {se:.4f}, clustered by game), median {np.median(x):.2e}, "
                f"share at 0.05 or more {np.mean(x >= 0.05):.4f}, under 0.01 {np.mean(x < 0.01):.4f} | entropy {en[sel].mean():.4f}")

    L = [line(np.ones(len(S), bool), "all kept"), line(t >= 2, "t >= 2")]
    out = (ROOT / a.buf).parent / "mass"                  # beside its buffer: runs/P7/mass for P7's (as OUT), runs/P7b/mass for A150's
    out.mkdir(parents=True, exist_ok=True)
    (out / f"{a.name}.json").write_text(json.dumps({"checkpoint": a.mass, "name": a.name, "p_best": p_best, "p_first": p_first, "entropy": ent}),
                                        encoding="utf-8")
    return L


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--build", action="store_true")
    ap.add_argument("--buf", default=BUF, help="the buffer's path (a pilot's elsewhere)")
    ap.add_argument("--pilot", default=PILOT, help="the pilot whose searched decisions make the buffer (A228: runs/P12/A/checkpoint.pt)")
    ap.add_argument("--head", default=HEAD, help="its calibrated leaf head (A228: runs/D8m/head-A150.pt)")
    ap.add_argument("--game-seed", type=int, default=GAME_SEED)
    ap.add_argument("--games", type=int, default=2, help="deals a pair (each list against each of its 16 copies)")
    ap.add_argument("--limit", type=int, default=0, help="the first lists only (a pilot)")
    ap.add_argument("--workers", type=int, default=14)
    ap.add_argument("--mass", help="a checkpoint or model file to read on the buffer")
    ap.add_argument("--name", default="pilot")
    a = ap.parse_args(argv)
    if a.build:
        build(a)
    if a.mass:
        emit(mass(a))


if __name__ == "__main__":
    main()

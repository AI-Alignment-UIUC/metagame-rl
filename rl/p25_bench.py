"""Plan row P25 (evaluation only, no optimizer step): is the Trainer plumbing, from the engine's options to the training loss, free of
implementation faults, before other rows read A150's play? Evan played A150 (runs/P12/A/checkpoint.pt) and found it does not use its
Trainer cards.

 (a) candidates, (b) prompts: A150's untimed greedy games on P23's deals (V7's lists' level-0 jobs: D8's 8 lists in their field,
     18 deals a field deck, deal seeds 9401 and 9402, both seats), with the opt-in worker hook `trainerCheck` (env/trainer_check.js):
     (a) each engine-legal Trainer play appears once among the token candidates with the play verb and the card the engine plays;
     (b) at prompt decisions opened by a Trainer: candidate count, listed-card flags, pick origin; zone tokens (hand, discard, unseen)
     against the engine's zones at every asked decision (split: after a Trainer play or not).
 (c) training: ONE collect iteration of A150's recipe (runs/P12/A/config.json, 4 workers, CPU inference, no probes, no optimizer step)
     into runs/P25/collect: the share of recorded decisions that are picks inside a Trainer against their share among all asked
     decisions, and whether each has a finite log-prob, a finite advantage and sampled 1 (so the policy loss weighs it); the share of
     Trainer plays likewise; the recorded log-probs recomputed through train.py's own input path.
 (d) the card table: Computer Search, PlusPower and Item Finder in notes/data/cards/pool.json and their cached text embedding against
     the engine's cards (a fresh env/tools/card_features.js table) and the text rl/play_vs_bot.py serves.

CPU only (CUDA_VISIBLE_DEVICES is emptied here), at most 4 workers.

  .venv/Scripts/python -m rl.p25_bench --run --seed 1 [--limit-bodies 1 --out-dir runs/P25/smoke]
  .venv/Scripts/python -m rl.p25_bench --collect [--transitions 4096]
  .venv/Scripts/python -m rl.p25_bench --cards
  .venv/Scripts/python -m rl.p25_bench --read [--out-dir runs/P25/smoke]       the readout and the band (runs/P25/result.txt)
"""
import os

os.environ["CUDA_VISIBLE_DEVICES"] = ""
import argparse
import ctypes
import json
import subprocess
import threading
import time
from pathlib import Path

import numpy as np

from rl.energy_bench import DEALS, OUT as D8, SEEDS
from rl.outcome_head import emit
from rl.p23_bench import DEAL_N, PILOTS

ROOT = Path(__file__).resolve().parent.parent
P25 = ROOT / "runs/P25"
FAULT = 0.005                                    # a check fails when more than this share of its decisions does
MAX_WORKERS = 4
MIN_FREE_GB = 9.0
KEEP_FAILS = 20                                  # failures listed a group
CARDS = ("Computer Search BS", "PlusPower BS", "Item Finder BS")


class Ram:
    """Samples the machine's free RAM (GB) every 2 s while a job runs; .low is the lowest seen, .start the first."""

    class _S(ctypes.Structure):
        _fields_ = [("len", ctypes.c_ulong), ("load", ctypes.c_ulong)] + [(n, ctypes.c_ulonglong) for n in
                    ("total", "avail", "tpf", "apf", "tv", "av", "ave")]

    def free(self) -> float:
        s = self._S()
        s.len = ctypes.sizeof(s)
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(s))
        return s.avail / 2 ** 30

    def __enter__(self):
        self.start = self.low = self.free()
        self._stop = threading.Event()
        self._t = threading.Thread(target=self._loop, daemon=True)
        self._t.start()
        return self

    def _loop(self):
        while not self._stop.wait(2.0):
            self.low = min(self.low, self.free())

    def __exit__(self, *a):
        self._stop.set()
        self._t.join()
        self.low = min(self.low, self.free())


def merge(into: dict, rep: dict) -> None:
    """Adds one worker's trainerCheck result (counts, names, fails) into `into`."""
    for k, v in rep["counts"].items():
        into["counts"][k] = into["counts"].get(k, 0) + v
    for n, v in rep["names"].items():
        t = into["names"].setdefault(n, [0, 0, 0])
        for i in range(3):
            t[i] += v[i]
    for f in rep["fails"]:
        if sum(1 for x in into["fails"] if x["group"] == f["group"]) < KEEP_FAILS:
            into["fails"].append(f)


def run(a) -> None:
    """A150's P23 games on one deal seed with trainerCheck on; per body into <out-dir>/s<seed>.json, until --target Trainer-legal decisions."""
    from rl import limits
    from rl.gpu_matrix import canon_of, chain_of, history_of, load_policy, shards_for
    from rl.remote import RemotePool
    spec = json.loads((D8 / "spec.json").read_text(encoding="utf-8"))
    gs = SEEDS[a.seed]
    out = (ROOT / a.out_dir if a.out_dir else P25) / f"s{a.seed}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    cell = json.loads(out.read_text(encoding="utf-8")) if out.exists() else {
        "seed": a.seed, "game_seed": gs, "done": [], "games": 0, "errors": 0, "counts": {}, "names": {}, "fails": [], "seconds": 0.0}
    keep = list(range(8))[: a.limit_bodies or None]
    workers = limits.cap_workers(min(a.workers, MAX_WORKERS))
    limits.apply("cpu", workers)
    model, _ = load_policy(PILOTS["A150"], "cpu")
    model.eval()
    models = {0: model}
    rp = RemotePool(workers)
    try:
        for bi in keep:
            if bi in cell["done"]:
                continue
            if cell["counts"].get("a.dec", 0) >= a.target:
                print(f"P25 s{a.seed}: {cell['counts']['a.dec']} Trainer-legal decisions >= target {a.target}, stopping", flush=True)
                break
            b = spec["bodies"][bi]
            t0 = time.time()
            decks, jobs = [b], []
            for o in b["fields"]["lists"]:
                decks.append(spec["lists"][o])
            for oi, o in enumerate(b["fields"]["lists"]):
                for d in range(DEAL_N):
                    seed = gs * 1000003 + ((bi * 2 + 0) * 40 + oi) * DEALS + d      # P23's (energy_bench's) seed, field "lists"
                    jobs.append({"i": 0, "j": 1 + oi, "iSeat": 1 + d % 2, "seed": seed})
            replies = []
            for shards in shards_for(jobs, workers, keyed=True):
                msgs = [{"cmd": "games", "encoding": "tokens", "decks": decks, "jobs": s, "greedy": True, "concurrency": 64, "valueAtTurn": 0,
                         "history": history_of(models), "chain": chain_of(models), "canon": canon_of(models), "roundTurns": 0,
                         "trainerCheck": True} for s in shards]
                replies += rp.collect(msgs, models, "cpu")
            n = err = 0
            for rep in replies:
                merge(cell, rep["trainerCheck"])
                for r in rep["results"]:
                    n += 1
                    err += bool(r.get("error"))
            assert n == len(jobs)
            cell["games"] += n
            cell["errors"] += err
            cell["done"].append(bi)
            cell["seconds"] = round(cell["seconds"] + time.time() - t0, 1)
            out.write_text(json.dumps(cell), encoding="utf-8")
            c = cell["counts"]
            print(time.strftime("%Y-%m-%d %H:%M:%S ") + f"P25 s{a.seed}: body {bi} done, {n} games ({err} errors), a.dec {c.get('a.dec', 0)} "
                  f"(fail {c.get('a.failDec', 0)}), b.dec {c.get('b.dec', 0)} (fail {c.get('b.failDec', 0)}), {cell['seconds']:.0f} s", flush=True)
    finally:
        rp.close()


def collect(a) -> None:
    """One iteration of A150's recipe, collected on the CPU with trainerCheck, no optimizer step; the rollout joined to the hook's rows."""
    import torch
    from rl import limits
    from rl.gpu_matrix import load_policy
    from rl.remote import RemotePool
    from rl.rollouts import concat, read_rollout
    from rl.train import TOKEN_FIELDS, advantages, legal_mask, model_inputs
    run_dir = P25 / "collect"
    run_dir.mkdir(parents=True, exist_ok=True)
    cfg = json.loads((ROOT / "runs/P12/A/config.json").read_text(encoding="utf-8"))
    ck = torch.load(ROOT / PILOTS["A150"], map_location="cpu", weights_only=False)
    it = ck["iteration"] + 1 if "iteration" in ck else cfg["iterations"]
    workers = limits.cap_workers(min(a.workers, MAX_WORKERS))
    limits.apply("cpu", workers)
    torch.manual_seed(cfg["seed"])
    model, _ = load_policy(PILOTS["A150"], "cpu")
    model.eval()
    lam_shape = cfg["shaping"] * max(0.0, 1.0 - it / max(cfg["shaping_iters"], 1))
    assert lam_shape == 0.0, f"iteration {it} still has prize shaping {lam_shape}; the check would need shape_rewards"
    pool = RemotePool(workers)
    t0 = time.time()
    try:
        msgs = [{"cmd": "collect", "encoding": "tokens", "transitions": a.transitions or cfg["transitions"], "concurrency": cfg["concurrency"],
                 "deckoutWin": cfg["deckout_win"], "seed": cfg["seed"] * 1_000_003 + it * 1009 + w, "roundTurns": cfg["round_turns"],
                 "matchups": cfg["matchups"], "opponents": [{"spec": "self", "weight": 1.0}], "out": str(run_dir / f"rollout_w{w}.bin"),
                 "history": cfg["history"], "chain": cfg["chain"], "canon": 0, "trainerCheck": True} for w in range(workers)]
        replies = pool.collect(msgs, {0: model}, "cpu")
    finally:
        pool.close()
    secs = time.time() - t0
    rolls = [read_rollout(r["out"]) for r in replies]
    batch = concat(rolls)
    T = len(batch["action"])
    tc = {"counts": {}, "names": {}, "fails": []}
    rows = []
    off = 0
    for r, rl_ in zip(replies, rolls):
        merge(tc, r["trainerCheck"])
        rr = r["trainerCheck"]["rows"]
        assert len(rr) == len(rl_["action"]) and all(k == i for i, (k, _) in enumerate(rr)), "hook rows do not line up with the rollout"
        rows += [c for _, c in rr]
        off += len(rr)
    cls = np.array(rows)
    batch["adv"], batch["ret"] = advantages(batch, cfg["gamma"], cfg["lam"])
    batch["inputs"] = model_inputs(batch, "tokens")
    adv, logp, smp = batch["adv"], batch["logp"], batch["sampled"]
    # PPO's weight of a row (ppo_update): the policy term sums sampled x clipped-ratio-advantage over the rows with sampled 1, the
    # advantage standardised over them; a row has policy weight when sampled is 1 and its advantage is finite
    sel = smp > 0
    an = (adv - adv[sel].mean()) / (adv[sel].std() + 1e-8)

    def part(mask: np.ndarray) -> dict:
        n = int(mask.sum())
        return {"n": n, "finite_logp": int(np.isfinite(logp[mask]).sum()), "logp_le0": int((logp[mask] <= 1e-6).sum()),
                "finite_adv": int(np.isfinite(adv[mask]).sum()), "sampled1": int((smp[mask] == 1).sum()),
                "weighted": int((np.isfinite(an[mask]) & (smp[mask] == 1) & np.isfinite(logp[mask])).sum()),
                "adv_nonzero": int((np.abs(adv[mask]) > 1e-9).sum()), "abs_adv_norm_sum": float(np.abs(an[mask]).sum()),
                "mean_abs_adv": float(np.abs(adv[mask]).mean()) if n else float("nan")}

    # the recorded log-probs recomputed through the training path: the batch's inputs -> model -> legal mask -> log-softmax
    rng = np.random.default_rng(0)
    pick = np.flatnonzero(cls & 6)
    idx = np.sort(np.unique(np.concatenate([pick[:1500], rng.choice(T, size=min(1500, T), replace=False)])))
    offsets = torch.from_numpy(batch["legal_offsets"].astype(np.int64))
    ids = torch.from_numpy(batch["legal_ids"].astype(np.int64))
    inputs = [torch.from_numpy(np.ascontiguousarray(x)) for x in batch["inputs"]]
    act = torch.from_numpy(batch["action"].astype(np.int64))
    diff = np.zeros(len(idx))
    with torch.no_grad():
        for s in range(0, len(idx), 256):
            j = torch.from_numpy(idx[s:s + 256])
            xs = [x[j] for x in inputs]
            L = int(((xs[1] > 0).long() * torch.arange(1, xs[1].shape[1] + 1)).amax(1).max())
            xs[:3] = [x[:, :L] for x in xs[:3]]
            logits, _ = model(*xs)
            mask = legal_mask(j, offsets, ids, model.action_size)
            lp = torch.log_softmax(logits.float().masked_fill(~mask, -1e9), -1).gather(1, act[j, None]).squeeze(1)
            diff[s:s + 256] = (lp.numpy() - batch["logp"][j.numpy()])
    cl = cls[idx]
    ad = np.abs(diff)
    recompute = {name: {"n": int(m.sum()), "max_abs": float(ad[m].max()) if m.any() else None, "mean_abs": float(ad[m].mean()) if m.any() else None}
                 for name, m in (("in_trainer_picks", (cl & 4) > 0), ("trainer_plays", (cl & 2) > 0), ("other", (cl & 6) == 0))}
    c = tc["counts"]
    summary = {"iteration": it, "device": "cpu", "workers": workers, "seconds": round(secs, 1), "transitions": T, "asked": c.get("asked", 0),
               "games": sum(r["games"] for r in replies), "errors": sum(1 for r in replies for g in r["results"] if g.get("error")),
               "in_trainer": part((cls & 4) > 0), "in_trainer_own": part((cls & 8) > 0), "trainer_plays": part((cls & 2) > 0),
               "trainer_legal": int(((cls & 1) > 0).sum()), "all": part(np.ones(T, bool)), "hook": {
                   "asked": c.get("asked", 0), "b.dec": c.get("b.dec", 0), "plays": c.get("plays", 0), "a.dec": c.get("a.dec", 0)},
               "recompute": recompute, "names": tc["names"], "sampled_mean": float(smp.mean())}
    (run_dir / "summary.json").write_text(json.dumps(summary, indent=1), encoding="utf-8")
    print(f"collect done: {T} transitions, {summary['games']} games, {secs:.0f} s on the CPU", flush=True)


def cards(a) -> None:
    """(d): the three cards' pool rows against a fresh engine table, the page's /cards text and the cached embedding."""
    P25.mkdir(parents=True, exist_ok=True)
    fresh = P25 / "pool-fresh.json"
    subprocess.run(["node", "env/tools/card_features.js", "--out", str(fresh)], cwd=ROOT, check=True, capture_output=True)
    pool = json.loads((ROOT / "notes/data/cards/pool.json").read_text(encoding="utf-8"))
    new = json.loads(fresh.read_text(encoding="utf-8"))
    from rl.play_vs_bot import card_texts
    page = card_texts()
    emb = np.load(ROOT / "notes/data/cards/text_emb.npy")
    from sentence_transformers import SentenceTransformer
    st = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2", device="cpu")
    byp = {c["fullName"]: c for c in pool["cards"]}
    byn = {c["fullName"]: c for c in new["cards"]}
    out = {"table_cards": len(pool["cards"]), "fresh_cards": len(new["cards"]), "table_equals_fresh": pool == new,
           "emb_rows": int(emb.shape[0]), "rows": {}}
    diff_cards = [n for n in byp if n not in byn or byp[n] != byn[n]] + [n for n in byn if n not in byp]
    out["cards_differing_from_fresh"] = diff_cards[:20]
    for n in CARDS:
        p, f = byp.get(n), byn.get(n)
        row = {"in_pool": p is not None, "in_engine": f is not None}
        if p and f:
            e = st.encode([f["description"]], normalize_embeddings=True)[0]
            txt = page[n]["text"] if n in page else None
            row.update({"id": p["id"], "name": p["name"], "superType": p["superType"], "trainerType": p["trainerType"],
                        "fresh_id": f["id"], "same_row": p == f, "description": p["description"], "fresh_description": f["description"],
                        "page_text": txt, "page_text_in_description": bool(txt) and txt in p["description"],
                        "cached_emb_cos_to_fresh_text": float(emb[p["id"]] @ e)})
        out["rows"][n] = row
    (P25 / "cards.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(json.dumps({k: v for k, v in out.items() if k != "rows"}), flush=True)


def rate(c: dict, group: str, dec: str) -> tuple:
    """(decisions checked, decisions failing, share) of one check group."""
    n, f = c.get(dec, 0), c.get(group + ".failDec", 0)
    return n, f, (f / n if n else float("nan"))


def read(folder: Path = None) -> list:
    """The readout per check and deal seed, the failures' states, and the band."""
    folder = folder or P25
    L = ["P25: A150's untimed greedy games on P23's deals (D8's 8 lists in their field, 18 deals a field deck, both seats), CPU; token candidates "
         "and prompts against the engine's options and zones"]
    worst, clean_n, cells = 0.0, {}, {}
    for s in (1, 2):
        f = folder / f"s{s}.json"
        if not f.exists():
            continue
        c = cells[s] = json.loads(f.read_text(encoding="utf-8"))
        k = c["counts"]
        L.append(f"s{s}: {len(c['done'])} bodies, {c['games']} games ({c['errors']} errors), {c['seconds']:.0f} s, {k.get('asked', 0)} asked decisions, "
                 f"{k.get('plays', 0)} Trainer plays chosen")
        for label, group, dec in (("(a) candidates, Trainer-legal decisions", "a", "a.dec"), ("(b) prompts opened by a Trainer", "b", "b.dec"),
                                  ("(z) zone tokens after a Trainer play", "zTr", "zTr.dec"), ("(z) zone tokens, other decisions", "zOther", "zOther.dec")):
            n, fl, r = rate(k, group, dec)
            worst = max(worst, 0.0 if n == 0 else r)
            why = {x[len(group) + 6:]: v for x, v in sorted(k.items()) if x.startswith(group + ".fail.")}
            L.append(f"  {label}: {n} decisions checked, {fl} failures ({r:.4%}) {why if why else ''}".rstrip())
            clean_n[(s, group)] = (n, fl)
        info = {x[7:]: v for x, v in sorted(k.items()) if x.startswith("b.info.")}
        L.append(f"  (a) Trainer plays checked {k.get('a.plays', 0)}; (b) flag checks {k.get('b.flagDec', 0)}, origin picks {k.get('b.originPicks', 0)}; "
                 f"prompts by type {({x[6:]: v for x, v in sorted(k.items()) if x.startswith('b.dec.')})}; not flag-checked "
                 f"{({x[9:]: v for x, v in sorted(k.items()) if x.startswith('b.noList.')})}; information {info}")
        L.append("  Trainer: [decisions with its play legal, plays, decisions inside its prompts] "
                 + "; ".join(f"{n} {v}" for n, v in sorted(c["names"].items(), key=lambda kv: -kv[1][0])[:14]))
        for fl in c["fails"]:
            L.append(f"  FAIL s{s} {json.dumps(fl)}")
    coll = folder / "collect/summary.json"
    c_fault = c_clean = None
    if coll.exists():
        m = json.loads(coll.read_text(encoding="utf-8"))
        T, it, pl, al = m["transitions"], m["in_trainer"], m["trainer_plays"], m["all"]
        L.append(f"(c) one collect iteration (it {m['iteration']}, {m['workers']} workers, CPU, no optimizer step): {T} recorded decisions in {m['games']} games "
                 f"({m['errors']} errors), {m['seconds']} s; the hook saw {m['hook']['asked']} asked decisions")
        L.append(f"  picks inside a Trainer: {it['n']} recorded ({it['n'] / T:.4%}) vs {m['hook']['b.dec']} of {m['hook']['asked']} asked "
                 f"({m['hook']['b.dec'] / max(m['hook']['asked'], 1):.4%}); finite log-prob {it['finite_logp']}, finite advantage {it['finite_adv']}, "
                 f"sampled 1 {it['sampled1']}, policy-weighted {it['weighted']}, advantage non-zero {it['adv_nonzero']} of {it['n']}")
        L.append(f"  Trainer plays: {pl['n']} recorded ({pl['n'] / T:.4%}) vs {m['hook']['plays']} of {m['hook']['asked']} asked "
                 f"({m['hook']['plays'] / max(m['hook']['asked'], 1):.4%}); finite log-prob {pl['finite_logp']}, finite advantage {pl['finite_adv']}, "
                 f"sampled 1 {pl['sampled1']}, policy-weighted {pl['weighted']}")
        L.append(f"  Trainer-legal decisions {m['trainer_legal']} ({m['trainer_legal'] / T:.4%}); mean |advantage| in-Trainer picks {it['mean_abs_adv']:.4f}, "
                 f"Trainer plays {pl['mean_abs_adv']:.4f}, all {al['mean_abs_adv']:.4f}; share of the policy weight (sum |standardised advantage|) "
                 f"in-Trainer picks {it['abs_adv_norm_sum'] / al['abs_adv_norm_sum']:.4%}, plays {pl['abs_adv_norm_sum'] / al['abs_adv_norm_sum']:.4%}; "
                 f"sampled mean {m['sampled_mean']:.4f}")
        L.append("  log-prob recomputed through the training input path minus the recorded one: "
                 + "; ".join(f"{k} n {v['n']} max |d| {v['max_abs']} mean |d| {v['mean_abs']}" for k, v in m["recompute"].items()))
        L.append("  Trainer: [decisions with its play legal, plays, decisions inside its prompts] "
                 + "; ".join(f"{n} {v}" for n, v in sorted(m["names"].items(), key=lambda kv: -kv[1][0])[:14]))
        c_fault = it["n"] > 0 and it["weighted"] == 0
        c_clean = it["n"] > 0 and it["weighted"] == it["n"] == it["finite_logp"] == it["finite_adv"] == it["sampled1"] and \
            m["hook"]["b.dec"] == it["n"] and m["hook"]["plays"] == pl["n"]
    else:
        L.append("(c) not run")
    cf = folder / "cards.json"
    d_fault = None
    if cf.exists():
        d = json.loads(cf.read_text(encoding="utf-8"))
        L.append(f"(d) card table: {d['table_cards']} cards in pool.json, {d['fresh_cards']} in a fresh engine table, table == fresh {d['table_equals_fresh']}, "
                 f"differing cards {d['cards_differing_from_fresh']}; embedding rows {d['emb_rows']}")
        d_fault = False                      # the three cards only; other cards differing from the fresh table are listed, not a fault
        for n, r in d["rows"].items():
            L.append(f"  {n}: {json.dumps(r)}")
            d_fault = d_fault or not r.get("in_pool") or not r.get("same_row") or not r.get("page_text_in_description") or r.get("cached_emb_cos_to_fresh_text", 0) < 0.999
    else:
        L.append("(d) not run")
    ready = len(cells) == 2 and c_fault is not None and d_fault is not None
    total_fail = sum(fl for _, fl in clean_n.values())
    a_ok = all(clean_n.get((s, "a"), (0, 0))[0] >= 2000 for s in (1, 2))
    if worst > FAULT or c_fault or d_fault:
        band = "R-impl-fault (a check fails on more than 0.5% of its decisions at a seed, or picks inside Trainers carry no loss weight, or the card table differs)"
    elif ready and total_fail == 0 and a_ok and c_clean:
        band = "R-impl-clean"
    elif not ready:
        band = "no claim (not every check and both seeds were read)"
    else:
        band = "between, no claim (failures under 0.5% are listed above, or fewer than 2,000 Trainer-legal decisions at a seed, or the in-Trainer picks' shares differ)"
    L.append("P25 band: " + band)
    return L


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", action="store_true")
    ap.add_argument("--seed", type=int, choices=(1, 2), default=1)
    ap.add_argument("--workers", type=int, default=MAX_WORKERS)
    ap.add_argument("--limit-bodies", type=int, default=0, help="the first n of the 8 bodies (the smoke test)")
    ap.add_argument("--target", type=int, default=2000, help="--run stops after the body that reaches this many Trainer-legal decisions")
    ap.add_argument("--out-dir", help="the folder (default runs/P25)")
    ap.add_argument("--collect", action="store_true")
    ap.add_argument("--transitions", type=int, default=0, help="--collect: per worker (default the recipe's 4096)")
    ap.add_argument("--cards", action="store_true")
    ap.add_argument("--read", action="store_true")
    a = ap.parse_args(argv)
    ram = Ram()
    with ram:
        assert ram.start >= MIN_FREE_GB or not (a.run or a.collect or a.cards), f"free RAM {ram.start:.1f} GB < {MIN_FREE_GB} GB"
        t0 = time.time()
        if a.run:
            run(a)
        if a.collect:
            collect(a)
        if a.cards:
            cards(a)
    if a.run or a.collect or a.cards:
        print(f"RAM: free at start {ram.start:.2f} GB, lowest {ram.low:.2f} GB (drop {ram.start - ram.low:.2f} GB, whole machine), {time.time() - t0:.0f} s", flush=True)
    if a.read:
        d = ROOT / a.out_dir if a.out_dir else P25
        emit(read(d), d / "result.txt")


if __name__ == "__main__":
    main()

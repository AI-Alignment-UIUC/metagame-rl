"""Plan row P26 (evaluation only, no optimizer step): can A150's network tell Computer Search apart from other Trainers at all?

Cards enter the network as structured features plus a frozen text embedding through learned layers. If the output barely changes
when Computer Search's identity is swapped for another Trainer's, play cannot teach it to use the card.

States: A150 greedy on both seats in P23's games (V7's lists' level-0 deals: D8's 8 lists in their field, 18 deals a field deck,
deal seeds 9401 and 9402), at main-phase decisions where a named Trainer's play is legal. The opt-in worker hook `stateDump`
(env/state_dump.js) writes the encoded observation there. At each state the card's identity is swapped for every Trainer of the
2000 pool (42 with the card itself, which is the unswapped state) in the HAND token and in the play candidate's row, on the arrays
in Python, and the frozen network is run forward: the swapped candidate's log-prob (log-softmax over the legal options) and the value.

CPU only (CUDA_VISIBLE_DEVICES is emptied here), at most 4 workers.

  .venv/Scripts/python -m rl.p26_bench --collect --seed 1 [--limit 1000] [--pilot A150] [--max-games 60]
  .venv/Scripts/python -m rl.p26_bench --swap --seed 1 [--pilot A150]
  .venv/Scripts/python -m rl.p26_bench --read                                  the readout and the band (runs/P26/result.txt)
"""
import os

os.environ["CUDA_VISIBLE_DEVICES"] = ""
import argparse
import base64
import json
import sys
import time
from pathlib import Path

import numpy as np

from rl.energy_bench import DEALS, OUT as D8, SEEDS
from rl.outcome_head import emit
from rl.p23_bench import DEAL_N, PILOTS
from rl.p25_bench import MAX_WORKERS, MIN_FREE_GB, Ram

ROOT = Path(__file__).resolve().parent.parent
P26 = ROOT / "runs/P26"
CS, PP, BILL = "Computer Search BS", "PlusPower BS", "Bill BS"
PER_GAME = {CS: 48, PP: 49, BILL: 19}              # P25's Trainer-legal decisions a game, to set the hook's probabilities
SIDE_LIMIT = 300                                   # PlusPower's and Bill's states a seed
INVALID = 0.005                                    # stop when more than this share of states cannot be swapped
VERB_TRAINER, KIND_HAND = 5, 6                     # env/tokens.js VERB.trainer, KIND.HAND
SHAPES = (("tok_card", np.int16, 256), ("tok_kind", np.uint8, 256), ("tok_aux", np.uint8, 256), ("glob", np.uint8, 82),
          ("slots", np.uint8, 240), ("cand", np.int16, 768))
JS_KEYS = ("tokCard", "tokKind", "tokAux", "glob", "slots", "cand")


def pool() -> tuple:
    """(card ids by full name, the Trainers' ids in pool order, id -> full name)."""
    cards = json.loads((ROOT / "notes/data/cards/pool.json").read_text(encoding="utf-8"))["cards"]
    return ({c["fullName"]: c["id"] for c in cards}, [c["id"] for c in cards if c["superType"] == 2], {c["id"]: c["fullName"] for c in cards})


def names_of(pilot: str) -> list:
    """The Trainers swapped at a pilot's states: Computer Search, and beside it PlusPower and Bill for A150."""
    return [CS, PP, BILL] if pilot == "A150" else [CS]


def collect(a) -> None:
    """The pilot's P23 games on one deal seed, one body at a time, with stateDump on; the dumped states into states-s<seed>.npz."""
    from rl import limits
    from rl.gpu_matrix import canon_of, chain_of, history_of, load_policy, shards_for
    from rl.remote import RemotePool
    spec = json.loads((D8 / "spec.json").read_text(encoding="utf-8"))
    gs = SEEDS[a.seed]
    out = P26 / a.pilot
    (out / "dump").mkdir(parents=True, exist_ok=True)
    names = names_of(a.pilot)
    want = {n: a.limit if n == CS else min(SIDE_LIMIT, a.limit) for n in names}
    workers = limits.cap_workers(min(a.workers, MAX_WORKERS))
    limits.apply("cpu", workers)
    model, _ = load_policy(PILOTS[a.pilot], "cpu")
    model.eval()
    models = {0: model}
    rp = RemotePool(workers)
    rows = {n: [] for n in names}
    t0 = time.time()
    try:
        for bi in range(8):
            b = spec["bodies"][bi]
            decks, jobs = [b], []
            for o in b["fields"]["lists"]:
                decks.append(spec["lists"][o])
            for oi, o in enumerate(b["fields"]["lists"]):
                for d in range(DEAL_N):
                    seed = gs * 1000003 + ((bi * 2 + 0) * 40 + oi) * DEALS + d      # P23's (energy_bench's) seed, field "lists"
                    jobs.append({"i": 0, "j": 1 + oi, "iSeat": 1 + d % 2, "seed": seed})
            if a.max_games:
                jobs = jobs[: a.max_games]
            # each eligible decision is dumped with probability p: about 1.5x the wanted states from this body's games
            prob = {n: min(1.0, 1.5 * want[n] / (PER_GAME[n] * len(jobs))) for n in names}
            files = []
            for ri, shards in enumerate(shards_for(jobs, workers, keyed=True)):
                msgs = []
                for w, s in enumerate(shards):
                    f = out / "dump" / f"s{a.seed}-b{bi}-r{ri}-w{w}.jsonl"
                    f.unlink(missing_ok=True)
                    files.append(f)
                    msgs.append({"cmd": "games", "encoding": "tokens", "decks": decks, "jobs": s, "greedy": True, "concurrency": 64,
                                 "valueAtTurn": 0, "history": history_of(models), "chain": chain_of(models), "canon": canon_of(models),
                                 "roundTurns": 0, "stateDump": {"file": str(f), "prob": prob, "seed": a.seed * 100 + bi}})
                replies = rp.collect(msgs, models, "cpu")
                assert all(not r.get("error") for rep in replies for r in rep["results"]), "a game errored"
            for f in files:
                if f.exists():
                    for line in f.read_text(encoding="utf-8").splitlines():
                        r = json.loads(line)
                        rows[r["name"]].append(r)
                    f.unlink()
            print(time.strftime("%Y-%m-%d %H:%M:%S ") + f"P26 {a.pilot} s{a.seed}: body {bi}, {len(jobs)} games, dumped "
                  + str({n: len(v) for n, v in rows.items()}) + f", {time.time() - t0:.0f} s", flush=True)
            if all(len(rows[n]) >= want[n] for n in names):
                break
    finally:
        rp.close()
    rng = np.random.default_rng(0)
    ids, _, _ = pool()
    arr = {k: [] for k, _, _ in SHAPES}
    meta = {"name": [], "seed": [], "seat": [], "turn": [], "action": [], "n_cand": []}
    for n in names:                                       # up to the wanted number of states a name, a random subset
        rs = rows[n]
        keep = np.sort(rng.choice(len(rs), size=min(want[n], len(rs)), replace=False)) if rs else []
        for i in keep:
            r = rs[i]
            for (k, dt, size), jk in zip(SHAPES, JS_KEYS):
                x = np.frombuffer(base64.b64decode(r[jk]), dtype=dt)
                arr[k].append(np.pad(x, (0, size - len(x))) if len(x) < size else x[:size])
            meta["name"].append(n); meta["seed"].append(r["seed"]); meta["seat"].append(r["seat"])
            meta["turn"].append(r["turn"]); meta["action"].append(r["action"]); meta["n_cand"].append(r["nCand"])
    np.savez_compressed(out / f"states-s{a.seed}.npz", **{k: np.stack(v) if v else np.zeros((0, s), dt) for (k, dt, s), v in
                        ((sh, arr[sh[0]]) for sh in SHAPES)}, name=np.array(meta["name"]), seed=np.array(meta["seed"]),
                        seat=np.array(meta["seat"]), turn=np.array(meta["turn"]), action=np.array(meta["action"]),
                        n_cand=np.array(meta["n_cand"], dtype=np.int32))
    print(f"P26 collect {a.pilot} s{a.seed}: {len(meta['name'])} states saved " + str({n: meta["name"].count(n) for n in names})
          + f", {time.time() - t0:.0f} s", flush=True)


def forward(model, X: dict, idx: np.ndarray, new_id: np.ndarray, hand_j: np.ndarray, cand_i: np.ndarray):
    """The network on states `idx` (one row each) with each row's hand token hand_j and candidate row cand_i set to card new_id.
    -> (log-prob of the candidate cand_i over the state's legal options, value) as float arrays."""
    import torch
    from rl.remote import trim_inputs
    n = len(idx)
    tok_card, cand = X["tok_card"][idx].copy(), X["cand"][idx].copy()
    r = np.arange(n)
    tok_card[r, hand_j] = new_id
    cand.reshape(n, -1, 6)[r, cand_i, 1] = new_id
    ins = [tok_card, X["tok_kind"][idx], X["tok_aux"][idx], X["glob"][idx], X["slots"][idx], cand, X["n_cand"][idx]]
    ins = trim_inputs([torch.from_numpy(np.ascontiguousarray(x)) for x in ins], model)
    with torch.no_grad():
        logits, value = model(*ins)
    if value.dim() == 2:
        value = value[:, 0]
    legal = torch.arange(logits.shape[1])[None, :] < torch.from_numpy(X["n_cand"][idx].astype(np.int64))[:, None]
    lp = torch.log_softmax(logits.float().masked_fill(~legal, -1e9), -1)
    return lp[torch.arange(n), torch.from_numpy(cand_i.astype(np.int64))].numpy(), value.float().numpy(), lp.argmax(-1).numpy()


def swap(a) -> int:
    """The swaps of one pilot's states at one deal seed -> swap-s<seed>.json; the Trainers' card vectors beside. Returns 1 when
    over 0.5% of the states cannot be swapped."""
    import torch
    from rl.gpu_matrix import load_policy
    torch.set_num_threads(4)
    out = P26 / a.pilot
    z = np.load(out / f"states-s{a.seed}.npz")
    X = {k: z[k] for k in z.files}
    ids, trainers, name_of = pool()
    model, _ = load_policy(PILOTS[a.pilot], "cpu")
    model.eval()
    assert getattr(model, "memory", "none") == "none"
    T = np.array(trainers)
    S = len(X["name"])
    t0 = time.time()
    res, bad, dup, fwd = [], 0, 0, 0.0
    for s in range(S):
        c0 = ids[str(X["name"][s])]
        hand = np.flatnonzero((X["tok_kind"][s] == KIND_HAND) & (X["tok_card"][s] == c0))
        rowc = np.flatnonzero((X["cand"][s].reshape(-1, 6)[:, 0] == VERB_TRAINER) & (X["cand"][s].reshape(-1, 6)[:, 1] == c0))
        rowc = rowc[rowc < X["n_cand"][s]]
        if len(hand) != 1 or len(rowc) != 1:            # no single hand token or play row to swap: counted, left out
            bad += 1
            res.append(None)
            continue
        # a swapped-in card the hand already holds makes a second HAND token of it (counted, kept: same position and copies)
        held = {int(c) for c in X["tok_card"][s][X["tok_kind"][s] == KIND_HAND]}
        dup += sum(int(t) in held and int(t) != c0 for t in T)
        tf = time.time()
        lp, v, am = forward(model, X, np.full(len(T), s), T, np.full(len(T), hand[0]), np.full(len(T), rowc[0]))
        fwd += time.time() - tf
        res.append({"name": str(X["name"][s]), "seed": int(X["seed"][s]), "turn": int(X["turn"][s]), "lp": np.round(lp, 5).tolist(),
                    "v": np.round(v, 5).tolist(), "own": int(np.flatnonzero(T == c0)[0]), "action": int(X["action"][s]),
                    "cand": int(rowc[0]), "argmax_own": int(am[int(np.flatnonzero(T == c0)[0])])})
    with torch.no_grad():                                # the card encoder's vector of each Trainer (after the projection)
        e = model._sc(model.card_emb(torch.from_numpy(T.astype(np.int64)))).float()
        e = torch.nn.functional.normalize(e, dim=-1)
        cos = (e @ e.t()).numpy()
    doc = {"pilot": a.pilot, "seed": a.seed, "trainers": [name_of[int(t)] for t in T], "states": [r for r in res if r], "invalid": bad,
           "total": S, "dup_hand": dup, "forward_rows": len([r for r in res if r]) * len(T), "forward_seconds": round(fwd, 1),
           "seconds": round(time.time() - t0, 1), "cos": np.round(cos, 4).tolist()}
    (out / f"swap-s{a.seed}.json").write_text(json.dumps(doc), encoding="utf-8")
    print(f"P26 swap {a.pilot} s{a.seed}: {S} states, {bad} invalid ({bad / max(S, 1):.3%}), {doc['forward_rows']} forward rows in "
          f"{fwd:.1f} s ({doc['forward_rows'] / max(fwd, 1e-9):.0f} rows/s), {doc['seconds']} s in all", flush=True)
    if bad > INVALID * S:
        print(f"STOP: {bad} of {S} states have no single hand token or play row to swap (over {INVALID:.1%})", flush=True)
        return 1
    return 0


def spread(M: np.ndarray) -> str:
    """Median and the 10th and 90th percentiles over states of each row's SD across identities (columns)."""
    sd = M.std(1)
    p = np.percentile(sd, [10, 50, 90])
    return f"median SD {p[1]:.4f} (10th {p[0]:.4f}, 90th {p[2]:.4f})"


def stats(doc: dict, name: str) -> dict:
    """One card's measures over its states in a swap file; None without states."""
    S = [r for r in doc["states"] if r["name"] == name]
    if not S:
        return None
    lp, v, own = np.array([r["lp"] for r in S]), np.array([r["v"] for r in S]), np.array([r["own"] for r in S])
    r_ = np.arange(len(S))
    # rank among the identities by log-prob (1 = highest), the card's own column being the unswapped state
    rank = 1 + (lp > lp[r_, own][:, None]).sum(1)
    mean_others = (lp.sum(1) - lp[r_, own]) / (lp.shape[1] - 1)
    g = lp.mean()
    ss_t = ((lp - g) ** 2).sum()
    ss_state = lp.shape[1] * ((lp.mean(1) - g) ** 2).sum()
    ss_id = lp.shape[0] * ((lp.mean(0) - g) ** 2).sum()
    return {"n": len(S), "sd": lp.std(1), "lp": lp, "v": v, "rank": rank, "I": lp.shape[1], "diff": lp[r_, own] - mean_others,
            "id_share": ss_id / ss_t, "state_share": ss_state / ss_t, "inter": 1 - (ss_state + ss_id) / ss_t,
            "agree": float(np.mean([r["argmax_own"] == r["action"] for r in S])), "own_best": float(np.mean(lp.argmax(1) == own))}


def card_line(doc: dict) -> list:
    """(a): the Trainers' card vectors: Computer Search's 5 nearest by cosine, and the share of Trainer pairs above 0.95."""
    cos, names = np.array(doc["cos"]), doc["trainers"]
    i = names.index(CS)
    order = [j for j in np.argsort(-cos[i]) if j != i][:5]
    iu = np.triu_indices(len(names), 1)
    return [f"  (a) card vectors of the {len(names)} Trainers: Computer Search's 5 nearest "
            + ", ".join(f"{names[j]} {cos[i, j]:.3f}" for j in order) + f"; share of Trainer pairs above 0.95: {np.mean(cos[iu] > 0.95):.4f} "
            f"({int((cos[iu] > 0.95).sum())} of {len(iu[0])}); median pair cosine {np.median(cos[iu]):.3f}"]


def read(folder: Path = None) -> list:
    """The readout per deal seed and the band."""
    folder = folder or P26
    L = ["P26: swap of Computer Search's identity (hand token and play row) for each Trainer of the pool, A150's network forward, "
         "CPU; states from A150's untimed greedy games on P23's deals (D8's 8 lists in their field, 18 deals a field deck, both seats)"]
    med = {}
    for s in (1, 2):
        f = folder / "A150" / f"swap-s{s}.json"
        if not f.exists():
            continue
        doc = json.loads(f.read_text(encoding="utf-8"))
        m = stats(doc, CS)
        if m is None:
            continue
        med[s] = float(np.median(m["sd"]))
        L.append(f"s{s} A150 Computer Search: {m['n']} states ({doc['invalid']} of {doc['total']} states unswappable, {doc['dup_hand']} swaps "
                 f"onto a card the hand already holds), {m['I']} identities (the card itself the unswapped one)")
        L.append(f"  log-prob of the swapped candidate, SD across identities: {spread(m['lp'])}; value, SD across identities: {spread(m['v'])}")
        L.append(f"  Computer Search's rank among the identities by log-prob: median {np.median(m['rank']):.0f} of {m['I']}, in the top quarter "
                 f"(rank <= {m['I'] // 4}) at {np.mean(m['rank'] <= m['I'] // 4):.4f} of states; its log-prob minus the other identities' mean: "
                 f"median {np.median(m['diff']):+.4f}, mean {m['diff'].mean():+.4f}; it is the best identity at {m['own_best']:.4f} of states")
        L += card_line(doc)
        L.append(f"  (b) two-way variance share of log-prob: identity {m['id_share']:.4f}, state {m['state_share']:.4f}, "
                 f"state x identity residual {m['inter']:.4f}")
        L.append(f"  unswapped argmax equals the greedy pick the game played at {m['agree']:.4f} of states (check); forward {doc['forward_rows']} rows "
                 f"in {doc['forward_seconds']} s")
        for n in (PP, BILL):
            k = stats(doc, n)
            if k:
                L.append(f"  beside, no band, {n}: {k['n']} states, log-prob SD across identities {spread(k['lp'])}; value {spread(k['v'])}; its rank "
                         f"median {np.median(k['rank']):.0f} of {k['I']}, top quarter {np.mean(k['rank'] <= k['I'] // 4):.4f}")
        vf = folder / "V-free" / f"swap-s{s}.json"
        if vf.exists():
            d2 = json.loads(vf.read_text(encoding="utf-8"))
            k = stats(d2, CS)
            if k:
                L.append(f"  beside, no band, V-free Computer Search: {k['n']} states, log-prob SD across identities {spread(k['lp'])}; value "
                         f"{spread(k['v'])}; its rank median {np.median(k['rank']):.0f} of {k['I']}, top quarter {np.mean(k['rank'] <= k['I'] // 4):.4f}")
    if len(med) == 2:
        band = ("R-rep-blind" if all(v < 0.25 for v in med.values()) else "R-rep-reads" if all(v > 1.0 for v in med.values()) else "between")
        L.append(f"P26 band: {band} (median within-state SD of Computer Search's log-prob: s1 {med[1]:.4f}, s2 {med[2]:.4f}; blind under 0.25 "
                 f"at both, reads over 1.0 at both)")
    else:
        L.append("P26 band: no claim (not both deal seeds read)")
    return L


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--collect", action="store_true")
    ap.add_argument("--swap", action="store_true")
    ap.add_argument("--read", action="store_true")
    ap.add_argument("--seed", type=int, choices=(1, 2), default=1)
    ap.add_argument("--pilot", choices=("A150", "V-free"), default="A150")
    ap.add_argument("--limit", type=int, default=1000, help="Computer Search's states (PlusPower's and Bill's at most 300)")
    ap.add_argument("--max-games", type=int, default=0, help="--collect: the first n games of each body (the smoke test)")
    ap.add_argument("--workers", type=int, default=MAX_WORKERS)
    a = ap.parse_args(argv)
    ram = Ram()
    code = 0
    with ram:
        assert ram.start >= MIN_FREE_GB or not (a.collect or a.swap), f"free RAM {ram.start:.1f} GB < {MIN_FREE_GB} GB"
        t0 = time.time()
        if a.collect:
            collect(a)
        if a.swap:
            code = swap(a)
    if a.collect or a.swap:
        print(f"RAM: free at start {ram.start:.2f} GB, lowest {ram.low:.2f} GB (drop {ram.start - ram.low:.2f} GB, whole machine), "
              f"{time.time() - t0:.0f} s", flush=True)
    if a.read:
        emit(read(), P26 / "result.txt")
    sys.exit(code)


if __name__ == "__main__":
    main()

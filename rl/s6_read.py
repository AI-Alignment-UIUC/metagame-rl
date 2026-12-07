"""Plan row S6 (CPU, no games, no training): how did plain PPO zero every Trainer on the fixed mirror? A reader of F1-P-s2's kept
rollouts (runs/F1/P-s2/keep/, 5 files per iteration, iterations 0-47): per Trainer card the play rate where legal, the mean advantage of
its sampled plays (as trained, and raw return minus value) with SE by trajectory, the fall times, and the three readings' bands
(runs/S6/record.md; written before reading). One iteration's files are in memory at a time.

  .venv/Scripts/python -m rl.s6_read --upto 23                          stage 1 -> runs/S6/result.txt
  .venv/Scripts/python -m rl.s6_read --upto 47                          stage 2 -> runs/S6/result_st2.txt
  .venv/Scripts/python -m rl.s6_read --iters 0-1 --out PATH             a quick test
  .venv/Scripts/python -m rl.s6_read --structural                       the stop rule's structural check alone (iterations 40-47 and 25)
"""
import argparse
import json
import re
import time
from pathlib import Path

import numpy as np

from rl.outcome_head import emit
from rl.rollouts import read_rollout
from rl.train import advantages

ROOT = Path(__file__).resolve().parent.parent
RUN = ROOT / "runs" / "F1" / "P-s2"
VERB_TRAINER, VERB_PASS, VERB_ATTACH, VERB_ATTACK = 5, 1, 2, 7
CARDS = ("Bill", "Professor Oak", "PlusPower", "Gust of Wind", "Switch", "Scoop Up", "Computer Search", "Item Finder",
         "Energy Removal", "Super Energy Removal", "Lass", "Nightly Garbage Run")
DRAW = ("Bill", "Professor Oak")
NONDRAW = ("PlusPower", "Gust of Wind", "Switch", "Scoop Up")
NGR = "Nightly Garbage Run"           # the one Trainer that returns cards to the deck: its own line, in neither class (auditor, 12-05)
OTHERS = tuple(c for c in CARDS if c not in DRAW + NONDRAW + (NGR,))
GROUPS = CARDS + ("draw", "nondraw")
GLOB_MY_DECK, GLOB_OPP_DECK = 4, 24    # glob bytes: the deciding player's and the opponent's deck count (env/tokens.js)
FIRST_WIN = (2, 15)                    # the iterations the bands are judged on (audit change 3)


def card_lut() -> np.ndarray:
    """Array mapping a pool card id to the index in CARDS of its Trainer card (-1 else)."""
    pool = json.loads((ROOT / "notes/data/cards/pool.json").read_text(encoding="utf-8"))
    lut = np.full(4096, -1, dtype=np.int64)
    for c in pool["cards"]:
        if c["name"] in CARDS and c["trainerType"] >= 0:
            lut[c["id"]] = CARDS.index(c["name"])
    return lut


def iteration_files(upto_lo: int, hi: int) -> dict:
    """Maps iteration -> its 5 kept files (r{n}_rollout_w{w}.bin, 5 per iteration in read order)."""
    files = sorted((RUN / "keep").glob("r*_rollout_w*.bin"))
    out = {}
    for it in range(upto_lo, hi + 1):
        grp = files[it * 5: it * 5 + 5]
        if len(grp) == 5:
            out[it] = grp
    return out


def traj_sums(traj: np.ndarray, rows: np.ndarray, *vals) -> tuple:
    """Per trajectory with a row in `rows`: the count of rows and the sums of each value over them."""
    if not rows.any():
        return (np.zeros(0),) * (1 + len(vals))
    u, inv = np.unique(traj[rows], return_inverse=True)
    return (np.bincount(inv).astype(float),) + tuple(np.bincount(inv, weights=v[rows].astype(float)) for v in vals)


def process(files: list, lut: np.ndarray, cfg: dict) -> dict:
    """Reads one iteration's files one at a time; returns its counts per card and group, rates of attach/attack/pass, and the (c) table."""
    rec = {"T": 0, "legal": np.zeros(len(CARDS)), "play": np.zeros(len(CARDS)), "grp": {g: [[], [], []] for g in GROUPS},
           "verb": np.zeros(4), "bo": {},
           "tl": np.zeros(len(CARDS)), "tp": np.zeros(len(CARDS))}      # verb: attach, attack, pass, decisions
    for f in files:
        r = read_rollout(str(f))
        T = len(r["action"])
        rec["T"] += T
        adv, _ = advantages(r, cfg["gamma"], cfg["lam"], cfg.get("lam_turn"), cfg.get("gamma_turn"))
        raw, _ = advantages(r, cfg["gamma"], 1.0, cfg.get("lam_turn"), cfg.get("gamma_turn"))     # lam 1: return minus value
        cand = r["obs.cand"].reshape(T, -1, 6)
        pos = np.arange(cand.shape[1])[None, :] < r["obs.nCand"][:, None]
        chosen = cand[np.arange(T), r["action"]]
        smp = r["sampled"] > 0
        isp = (cand[:, :, 0] == VERB_TRAINER) & pos
        idx = lut[np.clip(cand[:, :, 1], 0, 4095)]
        playc = np.where(chosen[:, 0] == VERB_TRAINER, lut[np.clip(chosen[:, 1], 0, 4095)], -1)
        masks = {}
        for c, name in enumerate(CARDS):
            leg = ((idx == c) & isp).any(1) & smp
            rec["legal"][c] += leg.sum()
            masks[name] = (playc == c) & smp
            rec["play"][c] += masks[name].sum()
            key = r["traj"].astype(np.int64) * 256 + r["obs.glob"].reshape(T, -1)[:, 0]      # (seat, game turn) units with the play legal
            rec["tl"][c] += len(np.unique(key[leg]))
            rec["tp"][c] += len(np.unique(key[leg & masks[name]]))
        masks["draw"] = np.logical_or.reduce([masks[n] for n in DRAW])
        masks["nondraw"] = np.logical_or.reduce([masks[n] for n in NONDRAW])
        for g in GROUPS:
            m, s_adv, s_raw = traj_sums(r["traj"], masks[g], adv, raw)
            rec["grp"][g][0].append(m); rec["grp"][g][1].append(s_adv); rec["grp"][g][2].append(s_raw)
        v = chosen[:, 0]
        rec["verb"] += [(smp & (v == VERB_ATTACH)).sum(), (smp & (v == VERB_ATTACK)).sum(), (smp & (v == VERB_PASS)).sum(), smp.sum()]
        # (c): per trajectory (one seat in one game): its Bill+Oak plays, its result, and its ending read off the last decision's deck counts
        bo = np.bincount(r["traj"], weights=(masks["draw"]).astype(float), minlength=int(r["traj"].max()) + 1)
        d = np.flatnonzero(r["done"])
        glob = r["obs.glob"].reshape(T, -1)
        win = r["reward"][d] > 0
        deckout = np.where(win, glob[d, GLOB_OPP_DECK] == 0, glob[d, GLOB_MY_DECK] == 0)
        n = bo[r["traj"][d]]
        for b, sel in (("0", n == 0), ("1-2", (n >= 1) & (n <= 2)), ("3+", n >= 3)):
            x = rec["bo"].setdefault(b, np.zeros(3))
            x += [sel.sum(), (sel & win).sum(), (sel & deckout).sum()]
        del r, cand, idx, isp
    rec["grp"] = {g: tuple(np.concatenate(p) if p else np.zeros(0) for p in v) for g, v in rec["grp"].items()}
    return rec


def mean_se(m: np.ndarray, s: np.ndarray) -> tuple:
    """Ratio mean sum(s)/sum(m) of per-trajectory sums with its SE by trajectory, and the number of plays and trajectories."""
    M = m.sum()
    if M == 0:
        return float("nan"), float("nan"), 0, 0
    mu = s.sum() / M
    return mu, float(np.sqrt(((s - mu * m) ** 2).sum()) / M), int(M), len(m)


def pool(recs: dict, its: list, g: str) -> tuple:
    """(mean advantage, SE, plays, trajectories, raw mean) of group g pooled over the iterations `its`."""
    parts = [recs[i]["grp"][g] for i in its if i in recs]
    if not parts:
        return float("nan"), float("nan"), 0, 0, float("nan")
    m, sa, sr = (np.concatenate([p[k] for p in parts]) for k in range(3))
    mu, se, n, k = mean_se(m, sa)
    return mu, se, n, k, (sr.sum() / m.sum() if m.sum() else float("nan"))


def rates(recs: dict) -> dict:
    """Per card and class (draw, nondraw) the play rate by iteration: (plays, legal-card-decisions)."""
    out = {}
    for c, name in enumerate(CARDS):
        out[name] = {i: (r["play"][c], r["legal"][c]) for i, r in recs.items()}
    for g, names in (("draw", DRAW), ("nondraw", NONDRAW)):
        out[g] = {i: (sum(r["play"][CARDS.index(n)] for n in names), sum(r["legal"][CARDS.index(n)] for n in names)) for i, r in recs.items()}
    return out


def fall(rt: dict, upto: int) -> tuple:
    """(first iteration whose rate is under a tenth of iteration 0's, first iteration from which it stays under), None where none."""
    its = sorted(i for i in rt if i <= upto)
    if 0 not in rt or rt[0][1] == 0 or rt[0][0] == 0:
        return "n/a", "n/a"
    thr = rt[0][0] / rt[0][1] / 10
    under = {i: (rt[i][1] > 0 and rt[i][0] / rt[i][1] < thr) for i in its}
    first = next((i for i in its if under[i]), None)
    stay = next((i for i in its if all(under[j] for j in its if j >= i)), None)
    return first, stay


def check5_shares() -> dict:
    """The per-turn play shares of runs/F1/P-s2/st2/result.txt's check 5 line, by card name."""
    for l in (RUN / "st2" / "result.txt").read_text(encoding="utf-8").splitlines():
        if "(check 5) per-turn play share" in l:
            body = l.split("):", 1)[1] if "):" in l else l
            return {m[0].strip(): float(m[1]) for m in re.findall(r"([A-Z][A-Za-z ]+?) (\d\.\d+) of \d+", body)}
    return {}


def f(x, nd=4):
    """A number as text, 'n/a' for nan."""
    return "n/a" if x is None or (isinstance(x, float) and np.isnan(x)) else (f"{x:.{nd}f}" if isinstance(x, float) else str(x))


def peak_mb() -> str:
    """This process's peak working set in MB, 'n/a' without psutil."""
    try:
        import psutil
        return f"{psutil.Process().memory_info().peak_wset / 2**20:.0f} MB"
    except Exception:
        return "n/a"


def report(recs: dict, log: dict, cfg: dict, lo: int, hi: int, grouping: list, secs: float) -> list:
    """The result lines: readout (a)-(e), the grouping check, the bands and the stop-rule decoding check."""
    L = [f"S6: F1-P-s2 kept rollouts, iterations {lo}-{hi}, CPU, no games; gamma {cfg['gamma']}, lam {cfg['lam']}, lam_turn {cfg.get('lam_turn')}, "
         f"gamma_turn {cfg.get('gamma_turn')}; adv = as trained (rl.train.advantages per file), raw = return minus value (lam 1); {secs:.0f} s, peak {peak_mb()}"]
    bad = [g for g in grouping if not g[3]]
    L.append(f"grouping check (5 files per iteration, sum of transitions vs log.jsonl): {len(grouping) - len(bad)} of {len(grouping)} iterations match"
             + ("" if not bad else "; MISMATCH " + "; ".join(f"it {g[0]}: files {g[1]} log {g[2]}" for g in bad)))
    rt = rates(recs)
    its = sorted(recs)
    L.append(f"classes: draw = {', '.join(DRAW)}; non-draw = {', '.join(NONDRAW)}; own line, in neither class: {NGR}; others beside: {', '.join(OTHERS)}")
    L.append("(a) play rate where legal = sampled plays / decisions with the card's play legal [plays/legal]; (b) mean adv of the sampled plays "
             "+- SE by trajectory (plays, trajectories); raw = mean return minus value")
    for part, sel in (("iterations 0-1 (the value is near random: not judged)", [i for i in its if i <= 1]),
                      ("iterations 2+ (the bands are judged on 2-15)", [i for i in its if i >= 2])):
        if not sel:
            continue
        L.append(f"-- {part}")
        for g in GROUPS:
            L.append(f" {g}{' (own line, in neither class)' if g == NGR else ''}:")
            for i in sel:
                p, lg = rt[g][i]
                mu, se, n, k, raw = pool(recs, [i], g)
                L.append(f"  it {i:2d}  rate {f(p / lg if lg else float('nan'))} [{int(p)}/{int(lg)}]  adv {f(mu)} +- {f(se)} (plays {n}, traj {k})  raw {f(raw)}")
    L.append("(d) fall time: first iteration whose rate is under a tenth of its iteration-0 rate (first / stays under from)")
    for g in GROUPS:
        L.append(f"  {g}: " + " / ".join(str(x) for x in fall(rt[g], hi)) + f"  (iteration-0 rate {f(rt[g][0][0] / rt[g][0][1] if 0 in rt[g] and rt[g][0][1] else float('nan'))})")
    L.append("(c) per block of 8 iterations: the seat's games by its Bill+Oak plays in the game: [games, win share, deck-out share]; "
             "deck-out read off the last decision (loser: own deck 0; winner: opponent's deck 0), not stored per game")
    for b0 in range(lo - lo % 8, hi + 1, 8):
        blk = [i for i in its if b0 <= i < b0 + 8]
        if not blk:
            continue
        cells = []
        for b in ("0", "1-2", "3+"):
            x = sum(recs[i]["bo"].get(b, np.zeros(3)) for i in blk)
            cells.append(f"{b}: [{int(x[0])}, win {f(x[1] / x[0] if x[0] else float('nan'), 3)}, deck-out {f(x[2] / x[0] if x[0] else float('nan'), 3)}]")
        L.append(f"  iterations {blk[0]}-{blk[-1]}: " + " | ".join(cells))
    L.append("(e) entropy (log.jsonl) and the attach, attack, pass share of sampled decisions by iteration")
    for i in its:
        v = recs[i]["verb"]
        L.append(f"  it {i:2d}  entropy {f(log[i]['entropy'])}  attach {f(v[0] / v[3])}  attack {f(v[1] / v[3])}  pass {f(v[2] / v[3])}  (decisions {int(v[3])})")
    # the bands
    L.append(f"bands (iterations {FIRST_WIN[0]}-{FIRST_WIN[1]}):")
    win = [i for i in range(FIRST_WIN[0], FIRST_WIN[1] + 1)]
    if not all(i in recs for i in win):
        L.append("  not judged: iterations 2-15 are not all loaded")
    else:
        dm, dse, dn, dk, _ = pool(recs, win, "draw")
        nm, nse, nn, nk, _ = pool(recs, win, "nondraw")
        dfall, nfall = fall(rt["draw"], hi)[0], fall(rt["nondraw"], hi)[0]
        L.append(f"  draw cards: mean adv {f(dm)} +- {f(dse)} (plays {dn}, traj {dk}); below 0 by 2 SE: {dm + 2 * dse < 0}")
        L.append(f"  non-draw cards (pooled): mean adv {f(nm)} +- {f(nse)} (plays {nn}, traj {nk}); below 0 by 2 SE: {nm + 2 * nse < 0}")
        L.append(f"  fall (first under a tenth): draw {dfall}, non-draw {nfall if nfall is not None else f'not by iteration {hi}'}")
        d_below, n_below = dm + 2 * dse < 0, nm + 2 * nse < 0
        if not isinstance(dfall, int):
            gap, gtxt = None, f"draw fall {dfall}: no gap"
        elif nfall is None:
            gap, gtxt = hi - dfall + 1, f"non-draw not fallen by {hi}: gap at least {hi - dfall + 1}"
        else:
            gap, gtxt = nfall - dfall, f"gap {nfall - dfall}"
        L.append(f"  non-draw fall minus draw fall: {gtxt}")
        shared = d_below and not n_below and gap is not None and gap <= 4
        punished = d_below and n_below
        # R-starved: the window where the non-draw cards fall = iterations 2 to their fall (to the last loaded one when not fallen)
        w_end = nfall if isinstance(nfall, int) else hi
        sm, sse, sn, sk, _ = pool(recs, list(range(2, max(w_end, 2) + 1)), "nondraw")
        near0 = abs(sm) < 2 * sse and abs(sm) < 0.01
        starved = gap is not None and gap > 8 and near0
        L.append(f"  non-draw window 2-{max(w_end, 2)}: mean adv {f(sm)} +- {f(sse)} (plays {sn}); near 0 (within 2 SE and |mean| < 0.01): {near0}")
        L.append(f"  R-draw-trap-shared: {shared} (draw below 0 by 2 SE {d_below}, non-draw not below {not n_below}, gap <= 4 {gap is not None and gap <= 4})")
        L.append(f"  R-each-punished: {punished} (draw below {d_below}, pooled non-draw below 0 by 2 SE {n_below})")
        L.append(f"  R-starved: {starved} (gap > 8 {gap is not None and gap > 8}, near 0 {near0}); a gap of 5-8 reads Between: {gap is not None and 5 <= gap <= 8}")
        L.append("  verdict: " + ("R-draw-trap-shared" if shared else "R-each-punished" if punished else "R-starved" if starved else "Between")
                 + (" (fall times from this stage's iterations only; the stage-2 run adds the later falls)" if hi < 47 else ""))
    # the stop-rule decoding check
    L.append("beside (not the stop rule; auditor A242 note 6): iterations 40-47 sampled play rate per decision vs st2 check 5's greedy per-turn play share, within 0.01")
    if not all(i in recs for i in range(40, 48)):
        L.append("  n/a: iterations 40-47 are not all loaded")
    else:
        sh = check5_shares()
        ok = bool(sh)
        for c, name in enumerate(CARDS):
            p = sum(recs[i]["play"][c] for i in range(40, 48)); lg = sum(recs[i]["legal"][c] for i in range(40, 48))
            rate = p / lg if lg else float("nan")
            ref = sh.get(name)
            good = ref is not None and lg > 0 and abs(rate - ref) <= 0.01
            ok &= good
            L.append(f"  {name}: rate {f(rate)} [{int(p)}/{int(lg)}] vs check 5 {f(ref, 3)}: {'pass' if good else 'FAIL'}")
        L.append(f"  check-5 comparison: {'pass' if ok else 'differs (Nightly Garbage Run: sampled against greedy, not shown)'}")
        L.append("  beside (diagnostic, not the stop rule's rate): per-turn play share here = (seat, turn) units with the card played / units with its play legal at some decision")
        for c, name in enumerate(CARDS):
            tl = sum(recs[i]["tl"][c] for i in range(40, 48)); tp = sum(recs[i]["tp"][c] for i in range(40, 48))
            L.append(f"  {name}: per-turn share {f(tp / tl if tl else float('nan'))} [{int(tp)}/{int(tl)}] vs check 5 {f(sh.get(name), 3)}")
    return L


def structural(lut: np.ndarray, log: dict) -> list:
    """The stop rule's structural check (A242 note 6): on iterations 40-47 every sampled Trainer play is legal under the stored mask and its
    card is in the acting player's hand tokens; and the stored logp of 200 learner decisions of iteration 25 matches the collecting weights."""
    L = ["structural check (does not depend on the policy):"]
    n = ok_legal = ok_hand = 0
    for it, grp in iteration_files(40, 47).items():
        for f_ in grp:
            r = read_rollout(str(f_))
            T = len(r["action"])
            cand = r["obs.cand"].reshape(T, -1, 6)
            chosen = cand[np.arange(T), r["action"]]
            rows = np.flatnonzero((chosen[:, 0] == VERB_TRAINER) & (r["sampled"] > 0))
            off = r["legal_offsets"].astype(np.int64)
            cnt = off[rows + 1] - off[rows]
            owner = np.repeat(np.arange(len(rows)), cnt)
            ids = r["legal_ids"][np.repeat(off[rows], cnt) + np.arange(cnt.sum()) - np.repeat(np.cumsum(cnt) - cnt, cnt)]
            legal = np.bincount(owner, weights=(ids == r["action"][rows][owner]), minlength=len(rows)) > 0
            kind, card = r["obs.tokKind"].reshape(T, -1)[rows], r["obs.tokCard"].reshape(T, -1)[rows]
            hand = ((kind == 6) & (card == chosen[rows, 1][:, None])).any(1)
            n += len(rows); ok_legal += int(legal.sum()); ok_hand += int(hand.sum())
    L.append(f"  (1) iterations 40-47, sampled Trainer plays (verb {VERB_TRAINER}) legal under the stored mask: {ok_legal} of {n} ({ok_legal / max(n, 1):.4%})")
    L.append(f"  (2) the same plays with the played card in the acting player's HAND tokens (tokKind 6): {ok_hand} of {n} ({ok_hand / max(n, 1):.4%})")
    lines, ok3 = logp_test(25)
    L += lines
    L.append(f"  structural check: {'pass' if n > 0 and ok_legal == n and ok_hand == n and ok3 else 'FAIL'} (needs 100%, 100% and 200 of 200 within 1e-3)")
    return L


def logp_test(it: int, per_file: int = 40, seed: int = 0) -> tuple:
    """(3) The stored logp of 200 learner decisions of iteration `it` (40 a file, fixed seed) against the weights that collected them
    (model_it00024.pt = snap-00024.pt, saved after iteration 24's update, so it collected iteration 25), recomputed on CUDA in fp32 as the server does."""
    import torch
    from rl import limits
    from rl.gpu_matrix import load_policy
    from rl.remote import trim_inputs
    from rl.train import TOKEN_FIELDS, legal_mask
    ck = f"runs/F1/P-s2/model_it{it - 1:05d}.pt"
    dev = "cuda" if torch.cuda.is_available() else "cpu"
    limits.apply(dev, 0, 0.05, watch=False)            # about 0.8 GB of the shared GPU, 50 rows a forward pass
    model, _ = load_policy(ck, dev)
    out = []
    for w, f_ in enumerate(iteration_files(it, it)[it]):
        r = read_rollout(str(f_))
        T = len(r["action"])
        pick = np.flatnonzero((r["sampled"] > 0) & (r["slot"] == 0))      # the learner's own sampled decisions (slot 0)
        pick = np.sort(np.random.default_rng(seed + w).choice(pick, size=per_file, replace=False))
        off = torch.from_numpy(r["legal_offsets"].astype(np.int64)).to(dev)
        ids = torch.from_numpy(r["legal_ids"].astype(np.int64)).to(dev)
        flds = [r[k].reshape(T, -1) if k != "obs.nCand" else r[k] for k in TOKEN_FIELDS]
        for s0 in range(0, len(pick), 50):
            j = pick[s0:s0 + 50]
            xs = trim_inputs([torch.from_numpy(np.ascontiguousarray(x[j])).to(dev) for x in flds], model)
            with torch.no_grad():
                logits, _ = model(*xs)
            mask = legal_mask(torch.from_numpy(j).to(dev), off, ids, logits.shape[1])
            lp = torch.log_softmax(logits.float().masked_fill(~mask, -1e9), -1)
            a = torch.from_numpy(r["action"][j].astype(np.int64)).to(dev)
            out.append(np.abs(lp.gather(1, a[:, None]).squeeze(1).cpu().numpy() - r["logp"][j]))
        del r
    d = np.concatenate(out)
    return [f"  (3) iteration {it}'s stored logp vs {ck} (confirmed equal to snapshots/snap-{it - 1:05d}.pt, collected iteration {it}), {len(d)} learner decisions "
            f"(slot 0, sampled, {per_file} a file, seed {seed}+file), {dev} fp32: |delta logp| max {d.max():.2e}, median {np.median(d):.2e}, "
            f"within 1e-3: {int((d < 1e-3).sum())} of {len(d)}; quantiles 90/99% {np.quantile(d, 0.9):.2e} / {np.quantile(d, 0.99):.2e}"], bool((d < 1e-3).all())


def main(argv=None) -> None:
    """Reads the iterations asked, one at a time, and writes the result with emit."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--upto", type=int, help="stage: iterations 0-N (23 -> runs/S6/result.txt, 47 -> runs/S6/result_st2.txt)")
    ap.add_argument("--iters", help="A-B, a quick test (with --out)")
    ap.add_argument("--out")
    ap.add_argument("--structural", action="store_true", help="only the structural check (iterations 40-47 and 25), printed")
    a = ap.parse_args(argv)
    if a.structural:
        for l in structural(card_lut(), None):
            print(l, flush=True)
        return
    if a.upto is not None:
        lo, hi = 0, a.upto
        out = a.out or {23: "runs/S6/result.txt", 47: "runs/S6/result_st2.txt"}.get(a.upto)
    else:
        lo, hi = (int(x) for x in a.iters.split("-"))
        out = a.out
    assert out, "give --out for this range"
    cfg = json.loads((RUN / "config.json").read_text(encoding="utf-8"))
    log = {j["iteration"]: j for j in (json.loads(l) for l in (RUN / "log.jsonl").read_text(encoding="utf-8").splitlines() if l.strip())}
    lut = card_lut()
    files = iteration_files(lo, hi)
    recs, grouping = {}, []
    t0 = time.time()
    for it, grp in files.items():
        recs[it] = process(grp, lut, cfg)
        names_ok = [f"_w{w}.bin" in g.name for w, g in enumerate(grp)]
        grouping.append((it, recs[it]["T"], log[it]["transitions"], recs[it]["T"] == log[it]["transitions"] and all(names_ok)))
        print(f"it {it} done {time.time() - t0:.0f} s", flush=True)
    out_path = Path(out) if Path(out).is_absolute() else ROOT / out
    out_path.parent.mkdir(parents=True, exist_ok=True)
    emit(report(recs, log, cfg, lo, hi, grouping, time.time() - t0) + (structural(lut, log) if a.upto is not None else []), out_path)


if __name__ == "__main__":
    main()

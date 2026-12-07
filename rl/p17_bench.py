"""Plan row P17 (research 17:31 CT 12-01; branch B of design section P, A223): pilot-v2's recipe from scratch, V-re on its own matchups
(the lists' 52 names, diagnostic) and V-free on C30's (human-free), each to 474,000 games (A225; V-free's bands restated at 08:33 CT
12-02), read on D8c's exact bench every about 40,000 games beside pilot-v2's archived curve, with P13's reader (rl/p13_bench.py arm_read:
P12's code and bootstrap draws, iterations counted from 0), and the row's bands: the reproduction on V-re, then R-recipe or R-pool on
V-free against V-re. The training-failure stop (a
non-finite logged value or entropy under 0.1) is read from each arm's log.

  .venv/Scripts/python -m rl.p17_bench --read
  .venv/Scripts/python -m rl.p17_bench --settings         (at V-re's start: what this trainer does differently on the five settings)
  .venv/Scripts/python -m rl.p17_bench --failed <arm>     (exit 1 on a training failure in the arm's log)
"""
import json
import math
import sys
from pathlib import Path

import numpy as np

from rl.outcome_head import emit

ROOT = Path(__file__).resolve().parent.parent
P17 = ROOT / "runs/P17"
AA = 0.56
AAH = 0.0848                # the head-to-head A/A spread (P7's seed spread): V-free's strength against V-re's (research, 17:1x CT 12-02)
PV2 = [(30732, 5.12), (136726, 7.03), (272795, 3.90), (474012, 2.87)]       # D8h: pilot-v2's E at its games
END = 273000
PV2_DIR = ROOT / "runs/baseline/pilot-v2"
REF2 = "r_474"      # case (2)'s verdict reference: pilot-v2's mean at 299, 324 and 349, matched on the games axis (the audit cell, A224
                    # 20:49 CT, holding research's #1379); r_late printed beside. The audit cell is the approval, so it breaks ties.
REF_NAME = {"r_474": "pilot-v2's mean at 299, 324 and 349", "r_late": "r_late (pilot-v2's mean at 274, 299, 324 and 349)"}
TRAINED = "2026-10-07"                    # pilot-v2's training (research 17:51 CT, in P17's audit cell; its log ends 10-08 00:04, #48)


def failure(arm: str) -> str:
    """The row's stop rule read from the arm's training log: a non-finite logged value, entropy under 0.1, or game errors over 2% of
    its training games; '' if none."""
    f = P17 / arm / "log.jsonl"
    rows = [json.loads(l) for l in f.read_text(encoding="utf-8").splitlines() if l.strip()] if f.exists() else []
    for r in rows:
        bad = [k for k, v in r.items() if isinstance(v, float) and not math.isfinite(v)]
        if bad:
            return f"iteration {r.get('iteration')}: non-finite {bad[:3]}"
        if isinstance(r.get("entropy"), (int, float)) and r["entropy"] < 0.1:
            return f"iteration {r.get('iteration')}: entropy {r['entropy']:.4f} under 0.1"
    g, e = sum(r.get("games", 0) for r in rows), sum(r.get("errors", 0) for r in rows)
    if g and e / g > 0.02:
        return f"game errors {e} of {g} training games ({e / g:.4f}), over 2%"
    return ""


def settings(run: Path = None) -> list:
    """The auditor's change (P17's audit cell, A223 note 17:50 CT): at V-re's start, beside the command diff, what the current trainer
    does differently on each of the five settings it cannot reproduce. Read from V-re's own files as rl.train wrote them (config.json,
    checkpoint.pt and its latest rollouts), against pilot-v2's archived config and checkpoint; nothing is trained or played."""
    import glob
    import subprocess
    import torch
    from rl import p16_train
    from rl.rollouts import read_rollout
    run = run or P17 / "Vre"
    pv = json.loads((PV2_DIR / "config.json").read_text(encoding="utf-8"))
    vr = json.loads((run / "config.json").read_text(encoding="utf-8"))
    skip = {"run", "matchups", "matchups_file", "iterations", "resume", "stop_file", "device", "model_config", "init_from"}
    diff = [f"{k} {pv[k]} -> {vr[k]}" for k in sorted(set(pv) & set(vr) - skip) if pv[k] != vr[k]]
    only_p = [f"{k} {pv[k]}" for k in sorted(set(pv) - set(vr) - skip)]
    only_v = [f"{k} {vr[k]}" for k in sorted(set(vr) - set(pv) - skip)]
    from rl.gpu_matrix import load_policy
    pm, vm = pv["model_config"], vr["model_config"]
    pl = load_policy((PV2_DIR / "model_it00349.pt").relative_to(ROOT).as_posix(), "cpu")[0].config()   # absent keys at the loader's defaults
    mdiff = [f"{k} {pl.get(k)} -> {vm.get(k)}" for k in sorted(set(pl) | set(vm)) if pl.get(k) != vm.get(k)]
    out = ["P17 settings at V-re's start (the auditor's change, A223 note 17:50 CT): what the current trainer does differently on each of "
           "the five settings it cannot reproduce; V-re's own config, checkpoint and latest rollouts against pilot-v2's archived files",
           f"command diff, pilot-v2's archived config.json against V-re's (run paths, iterations and resume left out): differing: "
           f"{'; '.join(diff) or 'none'} | model config, pilot-v2's as today's loader builds it (keys its archived config lacks at the "
           f"loader's defaults) against V-re's, differing: {'; '.join(mdiff) or 'none'} | matchups: "
           + ("the same " if pv["matchups"] == vr["matchups"] else "DIFFERENT, ") + f"{len(vr['matchups'])} pairs against {len(pv['matchups'])}",
           f"keys only in pilot-v2's config: {'; '.join(only_p) or 'none'}",
           f"keys only in V-re's (flags newer than pilot-v2): {'; '.join(only_v) or 'none'}"]
    T = big_t = big_c = mt = mc = 0
    for f in sorted(glob.glob(str(run / "rollout_w*.bin"))):
        r = read_rollout(f)
        t = r["header"]["T"]
        ntok, nc = (r["obs.tokKind"].reshape(t, -1) != 0).sum(1), r["obs.nCand"]
        T, big_t, big_c = T + t, big_t + int((ntok > pm["max_tok"]).sum()), big_c + int((nc > pm["max_cand"]).sum())
        mt, mc = max(mt, int(ntok.max())), max(mc, int(nc.max()))
    pck = torch.load(PV2_DIR / "model_it00349.pt", map_location="cpu", weights_only=False)["model"]
    vck = torch.load(run / "checkpoint.pt", map_location="cpu", weights_only=False)["model"]
    ps, vs = ({k: tuple(v.shape) for k, v in sd.items()} for sd in (pck, vck))
    shape = [f"{k} {ps[k]} -> {vs[k]}" for k in sorted(set(ps) & set(vs)) if ps[k] != vs[k]]
    n = lambda sd: sum(v.numel() for v in sd.values())
    out.append(f"1. token bound (unlikely, by V6): today's encoder sends up to {vm['max_tok']} tokens and pilot-v2's sent at most "
               f"{pm['max_tok']} (its network was sized from it); of V-re's {T} decisions in its latest rollouts, {big_t} had more than "
               f"{pm['max_tok']} tokens (the most {mt}); tensors whose shape differs from pilot-v2's: {'; '.join(shape) or 'none'}, and "
               f"max_tok reaches the forward pass only through lat_tau (cand_latent 3, off here), so the bound changes the input "
               f"lengths, not the network")
    out.append(f"2. candidate bound (possible): today's encoder offers up to {vm['max_cand']} candidates and pilot-v2's at most "
               f"{pm['max_cand']}; of the same {T} decisions, {big_c} offered more than {pm['max_cand']} (the most {mc}), options pilot-v2 "
               f"never saw; max_cand only widens the legal-move mask (rl/train.py legal_mask), no weight")
    try:
        eng = str(ROOT / "ryuu-play")
        commits = subprocess.run(["git", "-C", eng, "log", "--format=%h %cs %s", f"--since={TRAINED}"], capture_output=True,
                                 text=True, timeout=60).stdout.splitlines()
        dirty = subprocess.run(["git", "-C", eng, "status", "--porcelain", "--untracked-files=no"], capture_output=True, text=True,
                               timeout=60).stdout.splitlines()
        e = f"{len(commits)} engine commits since pilot-v2 trained: " + " | ".join(c[:110] for c in commits) + \
            f"; uncommitted changes to tracked engine files: {len(dirty)}" + (f" ({', '.join(d.strip() for d in dirty[:5])})" if dirty else "")
    except (OSError, subprocess.SubprocessError) as x:
        e = f"the engine's git history could not be read ({x})"
    out.append(f"3. engine (unlikely, by V6): pilot-v2 trained {TRAINED} to 10-08 00:04 (#48); {e}")
    out.append(f"4. legacy MLP fields (possible): pilot-v2's config holds hidden {pv.get('hidden')} and layers {pv.get('layers')}, the "
               f"defaults of rl/model.py's IdentityMLP (the old MLP model), which today's trainer has no flags for; built from "
               f"pilot-v2's own model config, today's token model loads its checkpoint "
               f"strictly (rl.gpu_matrix.load_policy, as every bench since V6), every one of its {len(ps)} tensors by name and shape, so "
               f"these fields shaped none of the weights pilot-v2 kept; V-re's network has {len(vs)} tensors and {n(vck):,} parameters "
               f"against pilot-v2's {len(ps)} and {n(pck):,}, names " + ("the same" if set(ps) == set(vs) else
               f"differing: only pilot-v2's {sorted(set(ps) - set(vs))[:6]}, only V-re's {sorted(set(vs) - set(ps))[:6]}"))
    out.append(f"5. the archived league's schedule (possible): its code (the old rl/train.py's snapshot league) is in no .py or .js file "
               f"here, so its sampling cannot be compared, only what runs now: rl/p16_train.py from pilot-v2's config (league on, "
               f"self weight {pv.get('self_weight')}, up to {pv.get('max_snapshots')} snapshots, snapshot_every {pv.get('snapshot_every')}): "
               f"each collect's opponents are the current pilot at {p16_train.SELF_WEIGHT} and the rest split evenly over up to "
               f"{p16_train.MAX_SNAPSHOTS} frozen snapshots, one after each {p16_train.EVERY}th iteration from iteration 24 (the oldest "
               f"dropped past {p16_train.MAX_SNAPSHOTS}), self-play only before the first; env/remote_worker.js draws each game's "
               f"opponent by these weights and the learner's seat at random, and records only the learner's decisions")
    return out


def band_of(x: float, lo: float, hi: float) -> str:
    """The reproduction band of a reading: reproduced at lo or below, not reproduced at hi or above, between otherwise."""
    return "reproduced" if x <= lo else "not reproduced" if x >= hi else "between"


def decision(rr: dict) -> tuple:
    """P17's reproduction verdict as amended (the audit cell: research's change accepted at 20:28 CT, amended at 20:29, before any reading)
    and what the chain does next. D8h2's queue rule applies first (rl/d8h2_bench.py queue_rule). In its case (3), the mean of V-re's
    readouts at 200,000, 240,000 and 273,000 games is read against r (pilot-v2's mean at 149, 174 and 199): reproduced at r + 0.6 or
    below, not reproduced at r + 1.6 or above, between otherwise; the single 273,000-game reading is read against +4.5 and +5.5 beside
    it, and where the two fall in different bands, no claim. In its case (2), V-re's last three readouts to 474,000 games (393,000,
    433,000, 474,000) are read with the same offsets against REF2: pilot-v2's mean at 299, 324 and 349, matched on the games axis as r
    is (the audit cell, A224 20:49 CT, holding research's #1379; r_late only decides whether case (2) applies and is printed beside). The auditor's 20:45 zone (r within 1 card of c,
    r_late 1 to 1.5 below) takes rule (1)'s action, so vfree and novfree come only with r more than 1 card below c. A225 (00:45 CT
    12-02): V-free runs only on a reproduced verdict, so case (3) at 273,000 continues V-re to 474,000 games on between or no claim,
    read there as case (2) is; at 474,000, between finishes without V-free. Research's band (00:48): at 474,000 the mean is paired
    with the single 474,000 reading against pilot-v2's 349 plus 0.6 and 1.6, no claim where they differ; reproduced runs V-free to
    474,000, not reproduced leads to the engine check, between or no claim returns the walk to Evan. rr: V-re's readouts, {games: E}. Returns (token,
    verdict, text): token one of hold, stop, continue, vfree, vfree474, between474, novfree; verdict one of reproduced, not
    reproduced, between, no claim, or None."""
    from rl.d8h2_bench import queue_rule
    q = queue_rule()
    if not q:
        return "hold", None, ("not read: D8h2's queue rule needs pilot-v2's checkpoints 149, 174, 274, 299 and 324 judged (D8h2 runs between "
                              "V-re and V-free); the decision goes to research and the auditor")
    head = f"c {q['c']:+.2f}, r {q['r']:+.2f}, r_late {q['r_late']:+.2f}; D8h2's queue rule {q['text']}"
    if q["code"] in (1, 4, 5):
        return "stop", None, head

    def at_474(pre: str) -> tuple:
        """V-re's continuation to 474,000 games (case (2), or case (3) when 273,000 reads between or no claim; A225, 00:45 CT 12-02): its
        last three readouts against REF2 with the same offsets; V-free runs only on reproduced, and between finishes without it (A225)."""
        last = [393000, 433000, 474000]
        if any(g not in rr for g in last):
            return "continue", None, pre + (f"; V-re continues to 474,000 games (its readouts so far end at {max(rr):,})" if rr else "")
        m, ref, alt = float(np.mean([rr[g] for g in last])), q[REF2], ("r_late" if REF2 == "r_474" else "r_474")
        vm = band_of(m, ref + 0.6, ref + 1.6)
        s, e349 = rr[474000], q["E"]["pv2-it349"]       # the single 474,000 reading against pilot-v2's 349 (research 00:48)
        vs = band_of(s, e349 + 0.6, e349 + 1.6)
        v = vm if vm == vs else "no claim"
        tok = "vfree474" if v == "reproduced" else "novfree" if v == "not reproduced" else "between474"
        return tok, v, (pre + f"; at 474,000 games the mean of V-re's readouts at 393,000, 433,000 and 474,000 {m:+.2f} against "
                        f"{REF_NAME[REF2]} {ref:+.2f} (reproduced at {ref + 0.6:+.2f} or below, not at {ref + 1.6:+.2f} or above): {vm}; "
                        f"beside, the single 474,000 reading {s:+.2f} against pilot-v2's 349 {e349:+.2f} (+0.6 {e349 + 0.6:+.2f}, +1.6 "
                        f"{e349 + 1.6:+.2f}): {vs}; so {v} (and {REF_NAME[alt]} {q[alt]:+.2f} would give "
                        f"{band_of(m, q[alt] + 0.6, q[alt] + 1.6)})")

    if q["code"] == 2:
        return at_474(head)
    need = [200000, 240000, 273000]
    if any(g not in rr for g in need):
        return "hold", None, head + "; V-re's readouts at 200,000, 240,000 and 273,000 games are not all read"
    m, s = float(np.mean([rr[g] for g in need])), rr[273000]
    vm, vs = band_of(m, q["r"] + 0.6, q["r"] + 1.6), band_of(s, 4.5, 5.5)
    v = vm if vm == vs else "no claim"
    text = (head + f"; the mean of V-re's readouts at 200,000, 240,000 and 273,000 games {m:+.2f} against r {q['r']:+.2f} (reproduced at "
            f"{q['r'] + 0.6:+.2f} or below, not at {q['r'] + 1.6:+.2f} or above): {vm}; beside, the single 273,000-game reading {s:+.2f} "
            f"against +4.5 and +5.5: {vs}; so {v} at 273,000 games")
    if v == "reproduced":
        return "vfree", v, text
    if v == "not reproduced":
        return "novfree", v, text
    tok, v474, t474 = at_474(text + " (A225: between or no claim continues V-re to 474,000 games)")
    return tok, (v474 or v), t474


def read() -> list:
    import rl.p13_bench as p13
    from rl.energy_bench import OUT as D8, cells_of
    c49 = cells_of([(s, D8 / f"s{s}.json") for s in (1, 2)] + [(s, ROOT / "runs" / "D8b" / f"s{s}.json") for s in (1, 2)], [1, 2])
    out = ["P17: pilot-v2's recipe from scratch (count features, joint deck mode, the league, untimed, deck-out wins paid 0, lr 3e-4, 3 "
           "epochs, 14 workers, no search distillation or shaping), seed 2: V-re on pilot-v2's own matchups (the lists' 52 names, diagnostic), "
           "V-free on C30's (human-free); D8c's exact bench every about 40,000 games; pilot-v2's curve beside: "
           + ", ".join(f"{g:,} games {e:+.2f}" for g, e in PV2) + " (D8h)"]
    keep = p13.START_IT
    p13.START_IT = -1                                 # from scratch: every logged iteration counts
    try:
        lr_, rr, br = p13.arm_read("Vre", P17, c49)
        lf, rf, bf = p13.arm_read("Vfree", P17, c49)
    finally:
        p13.START_IT = keep
    out += [l.replace("iterations after 199", "iterations from scratch") for l in lr_ + lf]
    for arm in ("Vre", "Vfree"):
        fl = failure(arm)
        if fl:
            out.append(f"arm {arm}: STOP RULE: training failure ({fl})")
    FV = {}
    for g in sorted(set(rr) & set(rf)):
        d, se = rf[g]["E"] - rr[g]["E"], float(np.std(bf[g] - br[g], ddof=1))
        FV[g] = (d, se)
        out.append(f"Vfree minus Vre at {g:,} games, paired by deal: {d:+.2f} cards (SE {se:.2f}; the A/A allowance {AA})")
    if rr:
        if not any(g >= END - 1 for g in rr):
            rep, reproduced = "not read yet (V-re's 273,000-game readout)", None
        else:
            tok, v, why = decision({g: rr[g]["E"] for g in rr})
            lead = {"hold": None, "stop": "the walk returns to Evan, V-free does not run",        # hold's reason starts "not read:"
                    "continue": "V-re continues to 474,000 games before its verdict, V-free waits"}.get(tok, v)
            tail = ("; V-free does not run; first one V-re run on the 10-07 engine (diagnostic only) and the record's weighing of the "
                    "settings this trainer cannot reproduce (runs/P17/settings.txt); A3 goes to Evan only when the reproduction is judged "
                    "faithful, after the strongest-judge check" if v == "not reproduced" else "; V-free runs" if tok in ("vfree", "vfree474") else
                    "; V-free does not run: it runs only on a reproduced verdict (A225)" if tok == "between474" else "")
            rep, reproduced = (f"{lead}: {why}{tail}" if lead else f"{why}{tail}"), v == "reproduced"
        out.append(f"P17 reproduction (V-re; one seed, a lead): {rep}")
        if rf:
            # V-free's bands at 474,000 games (P17's band_null and audit cell, settled 08:34 CT 12-02 after V-re reproduced, #1414), in
            # place of the 273,000-game R-recipe and R-pool: the mean of V-free's readouts at 393,000, 433,000 and 474,000 against
            # V-re's mean there. R-recipe: within 1 card of it or anywhere below. R-pool: above it by more than 2 SE plus 0.56 (the A/A
            # allowance), SE that of the difference of the two window means, from the paired draws (the same deals and resamples at
            # every readout). Between otherwise; both at once (only when SE is under 0.22) is no claim. Both arms' single 474,000
            # readings are printed beside, and the curve is the paired lines above.
            last = [393000, 433000, 474000]
            if reproduced is not True:
                band = "no band on V-free: V-re's reproduction has not read reproduced"
            elif any(g not in rf for g in last):
                band = f"not read yet (V-free's readouts at 393,000, 433,000 and 474,000 games; so far they end at {max(rf):,})"
            else:
                mr, mf = (float(np.mean([x[g]["E"] for g in last])) for x in (rr, rf))
                se = float(np.std(np.mean([bf[g] - br[g] for g in last], axis=0), ddof=1))

                def verdict(d: float) -> str:      # a lead (V-free minus V-re) against the bands; both holding: the auditor's 08:51
                    recipe, pool = d <= 1, d > 2 * se + AA
                    return "no claim" if recipe and pool else "R-recipe" if recipe else "R-pool" if pool else "between"
                v = verdict(mf - mr)
                hf, hr = [rf[g].get("h2h") for g in last], [rr[g].get("h2h") for g in last]
                # research's strength adjustment (12:33 CT 12-03, P17's band_null, A233's call, before the window): the lead minus 5 times
                # the head-to-head gap (V-re's window mean minus V-free's), read against the same thresholds; where the raw and adjusted
                # leads fall in different bands, between, no claim (the auditor's A233 note, 12:35 CT: the slope's SE is naive)
                if all(hf) and all(hr):
                    gap = float(np.mean([x[0] for x in hr])) - float(np.mean([x[0] for x in hf]))
                    adj = mf - mr - 5 * gap
                    va = verdict(adj)
                    claimed = va if va == v else "between, no claim"
                    adjt = (f"; strength-adjusted lead {mf - mr:+.2f} - 5 x {gap:.4f} (V-re's window head to head minus V-free's) = {adj:+.2f}: "
                            f"{va}" + (f", where the raw lead reads {v}: between, no claim (A233 note)" if va != v else ", as raw"))
                else:
                    claimed, adjt = v, "; no strength adjustment: a window readout has no head to head"
                sf3, sr3 = (", ".join(f"{x[g]['E']:+.2f}" for g in last) for x in (rf, rr))   # the readouts beside (the SE leaves out
                band = (f"{claimed}: the mean of V-free's readouts at 393,000, 433,000 and 474,000 games {mf:+.2f} ({sf3}) against V-re's "  # the swing)
                        f"{mr:+.2f} ({sr3}), "
                        f"V-free minus V-re {mf - mr:+.2f} (SE {se:.2f}; R-recipe at a lead of +1.00 or below, R-pool above {2 * se + AA:+.2f}"
                        f"; raw {v})" + adjt
                        + {"R-recipe": ": pilot-v2's recipe sheds the bias on human-free decks too",
                           "R-pool": ": the human card pool carries pilot-v2's smaller bias as the pilot forms"}.get(claimed, "")
                        + f"; beside, the single 474,000 readings: V-free {rf[474000]['E']:+.2f}, V-re {rr[474000]['E']:+.2f}")
                v = claimed
                # research's caveat (16:37 CT 12-02, P17's band_null, before the window): V-free's strength on the lists' mirrors beside
                # its count at each window readout; R-pool with V-free still weaker than V-re at equal games reads the pool's effect as
                # running at least partly through competence on the lists' own cards. The bands themselves are unchanged.
                if all(hf) and all(hr):
                    mhf, mhr = float(np.mean([x[0] for x in hf])), float(np.mean([x[0] for x in hr]))
                    seh = math.sqrt(sum(x[1] ** 2 for x in hf) + sum(x[1] ** 2 for x in hr)) / len(last)
                    sf3h, sr3h = ", ".join(f"{x[0]:.4f}" for x in hf), ", ".join(f"{x[0]:.4f}" for x in hr)
                    side = ("weaker" if mhf < mhr - AAH else "stronger" if mhf > mhr + AAH else "about as strong")   # research's margin (17:1x)
                    band += (f"; beside, the head to head against C49-sd at the window's readouts: V-free {sf3h} (mean {mhf:.4f}), V-re {sr3h} "
                             f"(mean {mhr:.4f}; V-free minus V-re {mhf - mhr:+.4f}, SE {seh:.4f}): V-free {side} (the head-to-head A/A spread "
                             f"{AAH})")
                    if v == "R-pool" and side == "weaker":
                        band += ("; read with research's caveat (16:37): R-pool with V-free weaker than V-re at equal games says the pool's "
                                 "effect runs at least partly through competence on the lists' own cards")
            out.append(f"P17 band (V-free against V-re; one seed, a lead): {band}")
    return out


def read_cached() -> list:
    """read(), reused while nothing it reads has changed. A relaunch of the chain re-reads every threshold already passed with no
    training between, about 2.5 minutes each with the same lines (the coordinator, 11:2x CT 12-03: 11:04-11:17 at 200,000 games). The
    key is each arm's training log, bench cells and head-to-head cells (path, size, mtime) and this module's source; the other inputs
    (C49-sd's cells, D8h2's) are fixed, and the training log changes every iteration, so a reuse never spans training."""
    import hashlib
    files = sorted(p for a in ("Vre", "Vfree") for p in [P17 / a / "log.jsonl", *(P17 / a).glob("g*/s*.json")] if p.exists())
    files += sorted((P17 / "h2h").glob("*.json"))
    key = hashlib.sha256((Path(__file__).read_text(encoding="utf-8") + "".join(
        f"{p.relative_to(ROOT).as_posix()} {p.stat().st_size} {p.stat().st_mtime_ns}\n" for p in files)).encode()).hexdigest()
    cache = P17 / "read-cache.json"
    if cache.exists():
        c = json.loads(cache.read_text(encoding="utf-8"))
        if c.get("key") == key:
            return c["lines"]
    lines = read()
    cache.write_text(json.dumps({"key": key, "lines": lines}), encoding="utf-8")
    return lines


def main(argv=None) -> None:
    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] == ["--read"]:
        emit(read_cached())
    elif argv[:1] == ["--settings"]:
        emit(settings())
    elif argv[:1] == ["--decision"]:              # for the decision chain: one token on the first line, the reason on the second
        import rl.p13_bench as p13
        from rl.energy_bench import OUT as D8, cells_of
        c49 = cells_of([(s, D8 / f"s{s}.json") for s in (1, 2)] + [(s, ROOT / "runs" / "D8b" / f"s{s}.json") for s in (1, 2)], [1, 2])
        keep, p13.START_IT = p13.START_IT, -1
        try:
            _, rr, _ = p13.arm_read("Vre", P17, c49)
        finally:
            p13.START_IT = keep
        tok, v, why = decision({g: rr[g]["E"] for g in rr})
        print(tok)
        print(f"P17 decision: {tok} ({v or 'no verdict'}): {why}")
    elif argv[:1] == ["--failed"]:
        fl = failure(argv[1])
        print(f"P17 arm {argv[1]}: " + (f"training failure ({fl})" if fl else "no training failure"))
        sys.exit(1 if fl else 0)
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()

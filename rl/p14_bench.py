"""Plan row P14 (research 12:34 CT 12-01; approved A222 12:44 CT; gated on D8j): C49-sd's recipe with the token model's ordered count
code (count_features), grown at zero onto C49-sd at iteration 199, for 150,000 games (arm C), against P12's arm A (reused) at equal
games, on D8c's exact bench and head to head against C49-sd at 199, as P12 and P13. Evaluation of training only.

  .venv/Scripts/python -m rl.p14_bench --grow      (runs/P14/C/checkpoint.pt: C49-sd's, count_proj at zero, Adam's moments by name)
  .venv/Scripts/python -m rl.p14_bench --check     (step 0: the grown checkpoint's outputs equal C49-sd's on 256 recorded states)
  .venv/Scripts/python -m rl.p14_bench --count-norms <out.json>   (count_proj's output against the copy-count rows; its decision-change share)
  .venv/Scripts/python -m rl.p14_bench --pv2-share  (pilot-v2's own decision-change share on a buffer of its own games, GPU, once)
  .venv/Scripts/python -m rl.p14_bench --read
"""
import json
import sys
from pathlib import Path

import numpy as np
import torch

from rl.outcome_head import emit

ROOT = Path(__file__).resolve().parent.parent
P12, P14 = ROOT / "runs/P12", ROOT / "runs/P14"
C49 = "runs/baseline/C49-sd/checkpoint.pt"
CK = "runs/P14/C/checkpoint.pt"
BUF = "runs/P12/A/rollout_w0.bin"                 # 256 recorded states of this recipe's games, for the step-0 check
AA, SPREAD = 0.56, 0.0848


def grow() -> None:
    from rl.gpu_matrix import load_policy
    from rl.train import remap_adam, save_atomic
    out = ROOT / CK
    if out.exists():
        return print(f"{CK} exists: not grown again")
    state = torch.load(ROOT / C49, map_location="cpu", weights_only=False)
    old, _ = load_policy(C49, "cpu")
    new, _ = load_policy(C49, "cpu", overrides={"count_features": True})      # count_proj missing from the checkpoint: zeroed (C152)
    assert float(new.count_proj.weight.abs().sum()) == 0 and float(new.count_proj.bias.abs().sum()) == 0
    opt = remap_adam(state["opt"], [n for n, _ in old.named_parameters()], new)
    out.parent.mkdir(parents=True, exist_ok=True)
    save_atomic({"model": new.state_dict(), "opt": opt, "iteration": state["iteration"], "config": new.config()}, out)
    n_old, n_new = len(list(old.parameters())), len(list(new.parameters()))
    print(f"P14 grow: {CK} from {C49} at iteration {state['iteration']} | parameters {n_old} -> {n_new} (count_proj's weight and bias, "
          f"at zero) | Adam's moments carried for {len(opt['state'])} of {n_new}, the new ones start without")


def step0() -> bool:
    """The grown checkpoint against C49-sd on 256 recorded states (forward outputs, CPU): equal at step 0."""
    from rl.gpu_matrix import load_policy
    from rl.remote import TOKEN_INPUTS, trim_inputs
    from rl.rollouts import read_rollout
    r = read_rollout(str(ROOT / BUF))
    keys = {"tok_card": "obs.tokCard", "tok_kind": "obs.tokKind", "tok_aux": "obs.tokAux", "glob": "obs.glob", "slots": "obs.slots",
            "cand": "obs.cand", "n_cand": "obs.nCand"}
    T = len(r["action"])
    raw = [torch.from_numpy(np.ascontiguousarray(r[keys[k]].reshape(T, -1)[:256] if k != "n_cand" else r[keys[k]][:256])) for k in TOKEN_INPUTS]
    out = {}
    for name, path in (("C49-sd", C49), ("grown", CK)):
        m, _ = load_policy(path, "cpu")
        with torch.no_grad():
            out[name] = m(*trim_inputs([x.clone() for x in raw], m))
    lg = [o[0].float() for o in out.values()]
    fin = torch.isfinite(lg[0]) & torch.isfinite(lg[1])
    dl = float((lg[0] - lg[1])[fin].abs().max())
    dv = float((out["C49-sd"][1].float() - out["grown"][1].float()).abs().max())
    same = float((lg[0].argmax(-1) == lg[1].argmax(-1)).float().mean())
    ok = dl < 1e-5 and dv < 1e-5 and same == 1.0
    print(f"P14 step 0: the grown checkpoint against C49-sd at 199 on 256 recorded states: largest |difference| in logits {dl:.2e}, in value "
          f"{dv:.2e} | the same first choice in {same:.3f} of states | {'EQUAL' if ok else 'NOT EQUAL: no training starts'}")
    return ok


def states(buf: str, n: int = 256) -> list:
    from rl.remote import TOKEN_INPUTS
    from rl.rollouts import read_rollout
    r = read_rollout(str(ROOT / buf))
    keys = {"tok_card": "obs.tokCard", "tok_kind": "obs.tokKind", "tok_aux": "obs.tokAux", "glob": "obs.glob", "slots": "obs.slots",
            "cand": "obs.cand", "n_cand": "obs.nCand"}
    T = len(r["action"])
    return [torch.from_numpy(np.ascontiguousarray(r[keys[k]].reshape(T, -1)[:n] if k != "n_cand" else r[keys[k]][:n])) for k in TOKEN_INPUTS]


def decision_change(path: str, buf: str = BUF, n: int = 256) -> tuple:
    """The share of n stored decisions whose greedy choice changes when count_proj's output is zeroed (weight and bias): whether the
    pilot uses the count code (P14's R-not-count, corrected 13:26 CT by research)."""
    from rl.gpu_matrix import load_policy
    from rl.remote import trim_inputs
    m, _ = load_policy(path, "cpu")
    raw = states(buf, n)
    with torch.no_grad():
        a = m(*trim_inputs([x.clone() for x in raw], m))[0].float().argmax(-1)
        m.count_proj.weight.zero_()
        m.count_proj.bias.zero_()
        b = m(*trim_inputs([x.clone() for x in raw], m))[0].float().argmax(-1)
    return float((a != b).float().mean()), int(len(a))


def pv2_share(games: int = 64, seed: int = 6501, workers: int = 8) -> None:
    """pilot-v2's own figure beside: a buffer of its own games (its training matchups from its config, untimed and with deck-out wins
    paid 0, as it trained; recorded), then its decision-change share on the buffer's first 256 decisions."""
    from rl import limits
    from rl.gpu_matrix import canon_of, chain_of, history_of, jobs_for, load_policy, shards_for
    from rl.remote import RemotePool
    from rl.swap_bench import hold
    data = P14 / "pv2-buffer"
    if not (data / "rollout-0.bin").exists():
        data.mkdir(parents=True, exist_ok=True)
        cfg = json.loads((ROOT / "runs/baseline/pilot-v2/config.json").read_text(encoding="utf-8"))
        M = cfg["matchups"]
        pick = np.random.default_rng(seed).choice(len(M), games // 2, replace=False)
        decks = [d for i in pick for d in M[int(i)]]
        pairs = [(2 * k, 2 * k + 1) for k in range(len(pick))]
        workers = limits.cap_workers(workers)
        limits.apply("cuda", workers)
        model, _ = load_policy("runs/baseline/pilot-v2/model_it00349.pt", "cuda")
        models = {0: model}
        hold(lambda x: print(x, flush=True))
        rp = RemotePool(workers)
        rp.pace = 0.25
        try:
            shards = shards_for(jobs_for(len(decks), 2, seed, pairs=pairs), workers)[0]
            msgs = [{"cmd": "games", "encoding": "tokens", "decks": decks, "jobs": sh, "greedy": False, "concurrency": 64, "valueAtTurn": 0,
                     "history": history_of(models), "chain": chain_of(models), "canon": canon_of(models), "roundTurns": 0, "deckoutWin": 0.0,
                     "out": str(data / f"rollout-{w}.bin")} for w, sh in enumerate(shards)]
            rp.collect(msgs, models, "cuda")
        finally:
            rp.close()
    share, n = decision_change("runs/baseline/pilot-v2/model_it00349.pt", (data / "rollout-0.bin").relative_to(ROOT).as_posix())
    (P14 / "pv2-share.json").write_text(json.dumps({"share": share, "n": n, "games": games, "seed": seed}), encoding="utf-8")
    print(f"P14: pilot-v2's own figure: zeroing its count_proj changes the greedy choice at {share:.3f} of {n} of its own recorded decisions "
          f"(its matchups, untimed, deck-out wins paid 0; {games} games, deal seed {seed})")


def count_norms(path: str = CK) -> dict:
    """count_proj's output for counts 1-20 against the copy-count table rows (the aux embedding) it is added to: the row's test of
    whether the arm learned to use the count code (R-not-count needs its mean norm at least the table's)."""
    from rl.gpu_matrix import load_policy
    from rl.token_model import count_features
    m, _ = load_policy(path, "cpu")
    n = torch.arange(1, 21)
    with torch.no_grad():
        cp = m.count_proj(count_features(n)).norm(dim=-1)
        tab = m.aux.weight[n].norm(dim=-1)
    share, nd = decision_change(path)
    return {"count_proj": [round(float(x), 4) for x in cp], "table": [round(float(x), 4) for x in tab],
            "mean_count_proj": round(float(cp.mean()), 4), "mean_table": round(float(tab.mean()), 4), "decision_change": share, "decisions": nd}


def read() -> list:
    from rl.p13_bench import arm_read
    from rl.energy_bench import OUT as D8, cells_of
    c49 = cells_of([(s, D8 / f"s{s}.json") for s in (1, 2)] + [(s, ROOT / "runs" / "D8b" / f"s{s}.json") for s in (1, 2)], [1, 2])
    out = ["P14: C49-sd's recipe from iteration 199 with the token model's ordered count code grown at zero (arm C) against P12's arm A "
           "(reused) at equal games, on D8c's exact bench every about 40,000 games and head to head against C49-sd at 199; one seed (a lead)"]
    la, ra, ba = arm_read("A", P12, c49)
    lc, rc, bc = arm_read("C", P14, c49)
    out += la + lc
    CA, grown = {}, {}
    fp = P14 / "pv2-share.json"
    pv2 = json.loads(fp.read_text(encoding="utf-8")) if fp.exists() else None
    for g in sorted(set(ra) & set(rc)):
        d, se = rc[g]["E"] - ra[g]["E"], float(np.std(bc[g] - ba[g], ddof=1))
        hd = (rc[g]["h2h"][0] - ra[g]["h2h"][0]) if rc[g]["h2h"] and ra[g]["h2h"] else None
        CA[g] = (d, se, hd)
        f = P14 / "C" / f"g{g}" / "count.json"
        cn = json.loads(f.read_text(encoding="utf-8")) if f.exists() else None
        grown[g] = cn
        out.append(f"C minus A at {g:,} games, paired by deal: {d:+.2f} cards (SE {se:.2f}; the A/A allowance {AA}) | head to head C minus A "
                   + (f"{hd:+.4f} (the A/A spread {SPREAD})" if hd is not None else "not read")
                   + (f" | zeroing count_proj changes the greedy choice at {cn['decision_change']:.3f} of the {cn['decisions']} stored decisions"
                      + (f" (pilot-v2's own figure {pv2['share']:.3f})" if pv2 else "")
                      + f"; count_proj's output for counts 1-20, mean norm {cn['mean_count_proj']:.3f} against the copy-count rows' "
                      f"{cn['mean_table']:.3f} (no band)" if cn else ""))
    gs = sorted(CA)
    for i, g in enumerate(gs):                                # the stop rules, on C
        if rc[g]["h2h"] and rc[g]["h2h"][0] < 0.45:
            out.append(f"arm C at {g:,} games: STOP RULE: head to head against C49-sd at 199 under 0.45")
        if i >= 1 and gs[i - 1] >= 80000:
            pair = [gs[i - 1], g]
            if all(CA[x][0] > -2 * CA[x][1] for x in pair) and all(rc[x]["h2h"] and rc[x]["h2h"][0] < 0.5 for x in pair):
                out.append(f"arm C at {g:,} games: STOP RULE: two consecutive readouts from 80,000 games with E not below A's by 2 SE and "
                           f"head to head under 0.5")
    count = any(i >= 1 and gs[i - 1] >= 80000 and all(CA[x][0] < -(2 * CA[x][1] + AA) and CA[x][2] is not None and CA[x][2] >= -SPREAD
                                                      for x in (gs[i - 1], g)) for i, g in enumerate(gs))
    end = [g for g in gs if g >= 150000 - 1]
    if rc:
        if count:
            band = "R-count: a pilot that reads counts in order prices the lists nearer their own count (a second seed is called for)"
        elif end and abs(CA[end[-1]][0]) <= 1:
            cn = grown.get(end[-1])
            band = ("R-not-count: reading counts in order does not move the bias in this budget, from a pilot trained without them"
                    if cn and cn.get("decision_change", 0) >= 0.05 else
                    "no claim: zeroing count_proj changes under 5% of the stored decisions, so the arm did not learn to use the code "
                    "(corrected 13:26 CT, before any game)")
        else:
            band = "between, no claim (so far)"
        out.append(f"P14 band (one seed: a lead): {band}")
    return out


def main(argv=None) -> None:
    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] == ["--grow"]:
        grow()
    elif argv[:1] == ["--check"]:
        sys.exit(0 if step0() else 1)
    elif argv[:1] == ["--count-norms"]:
        cn = count_norms()
        Path(argv[1]).parent.mkdir(parents=True, exist_ok=True)
        Path(argv[1]).write_text(json.dumps(cn), encoding="utf-8")
        print(f"P14 count_proj: zeroing it changes the greedy choice at {cn['decision_change']:.3f} of {cn['decisions']} stored decisions | "
              f"mean norm for counts 1-20 {cn['mean_count_proj']:.3f} against the copy-count rows' {cn['mean_table']:.3f}")
    elif argv[:1] == ["--pv2-share"]:
        pv2_share()
    elif argv[:1] == ["--read"]:
        emit(read())
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()

"""Plan row M1's build checks (design §M.5), starting with B0: the grown U1 loads and plays as U1.

The grown stack is U1's network with `cross_layers` 4 (3 more candidate-to-state cross blocks) and `cand_self` 1 (one move-to-move block),
the existing options of rl/token_model.py whose residual outputs start at zero, so the grown network computes U1's function until trained.
rl.gpu_matrix.load_policy's missing-key list does not name these blocks, so B0 loads them here (no change to the shared loader).

  .venv/Scripts/python -m rl.m1_build --b0 [--games 200 --workers 2 --device cpu]     B0: forward equality, then 200 greedy games, and the rate
"""
import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
import torch

ROOT = Path(__file__).resolve().parent.parent
U1 = "runs/P21/U1/model_st3.pt"                      # U1 at stage 3, iteration 345 (M1's start)
BUF = "runs/P21/U1/rollout_w0.bin"                   # U1's stored rollouts (states for the forward check)
GROW = {"cross_layers": 4, "cand_self": 1}
NEW = ("cross_extra.", "cand_blocks.")


def grow(path: str = U1, device: str = "cpu"):
    """U1's checkpoint as the grown network: built with GROW, U1's weights loaded, only the new blocks missing (they start as the identity)."""
    from rl.token_model import build_token_model
    state = torch.load(ROOT / path, map_location="cpu", weights_only=False)
    cfg = {**state["config"], **GROW}
    assert cfg.get("kind") == "TokenPointerNet"
    keys = ("count_features", "n_agents", "card_inputs", "deck_tokens", "slot_bind", "ability_text", "deck_mode", "deck_layers", "history",
            "memory", "value_tower", "value_query", "aux_heads", "chain", "cand_latent", "cand_latent_zone", "cand_latent_gate",
            "cand_latent_pick", "cand_latent_center", "state_canon", "state_key", "card_content", "emb_scale", "cand_origin")
    m = build_token_model(str(ROOT / "notes/data/cards/pool.json"), str(ROOT / "notes/data/cards/text_emb.npy"), cfg["n_names"], cfg["glob_f"],
                          cfg["slot_f"], cfg["max_tok"], cfg["max_cand"], d=cfg["d"], layers=cfg["layers"], heads=cfg["heads"],
                          cross_layers=cfg["cross_layers"], cand_self=cfg["cand_self"], **{k: cfg[k] for k in keys if k in cfg})
    missing, unexpected = m.load_state_dict(state["model"] if "model" in state else state["net"], strict=False)
    assert not unexpected and missing and all(k.startswith(NEW) for k in missing), (missing, unexpected)
    return m.to(device).eval(), cfg


def forward_check(n: int = 1024) -> tuple:
    """U1 against the grown network on n stored states (CPU): the largest |difference| in logits and value, and the share of the same first choice."""
    from rl.gpu_matrix import load_policy
    from rl.p14_bench import states
    from rl.remote import trim_inputs
    raw = states(BUF, n)
    a, _ = load_policy(U1, "cpu")
    b, _ = grow(U1, "cpu")
    with torch.no_grad():
        oa = a(*trim_inputs([x.clone() for x in raw], a))
        ob = b(*trim_inputs([x.clone() for x in raw], b))
    la, lb = oa[0].float(), ob[0].float()
    fin = torch.isfinite(la) & torch.isfinite(lb)
    return (float((la - lb)[fin].abs().max()), float((oa[1].float() - ob[1].float()).abs().max()),
            float((la.argmax(-1) == lb.argmax(-1)).float().mean()), int(la.shape[0]))


def play(model, games: int, workers: int, device: str) -> tuple:
    """The first `games` jobs of V7's body 0 (deal seed 9401), the model greedy on both seats, untimed: per game (seed, winner, ending, turns,
    steps), and games a second."""
    from rl import limits
    from rl.energy_bench import OUT as D8, SEEDS
    from rl.gpu_matrix import canon_of, chain_of, history_of, shards_for
    from rl.p24_bench import body_jobs
    from rl.remote import RemotePool
    spec = json.loads((D8 / "spec.json").read_text(encoding="utf-8"))
    decks, jobs, _ = body_jobs(spec, 0, SEEDS[1])
    jobs = jobs[:games]
    workers = limits.cap_workers(workers)
    limits.apply(device, workers)
    models = {0: model.to(device)}
    rp = RemotePool(workers)
    t0 = time.time()
    try:
        res = []
        for shards in shards_for(jobs, workers, keyed=True):
            res += rp.collect([{"cmd": "games", "encoding": "tokens", "decks": decks, "jobs": s, "greedy": True, "concurrency": 64, "roundTurns": 0,
                                "history": history_of(models), "chain": chain_of(models), "canon": canon_of(models)} for s in shards], models, device)
    finally:
        rp.close()
    out = sorted((x["seed"], x["winner"], x["ending"], x["turns"], x["steps"]) for rep in res for x in rep["results"])
    return out, len(out) / (time.time() - t0)


def b0(a) -> int:
    """B0 (design §M.5 step 1): forward equality on stored states, 0 differences over 200 greedy games on fixed seeds, and the rate. 1 on failure."""
    from rl.gpu_matrix import load_policy
    dl, dv, same, n = forward_check()
    print(f"B0 forward: U1 against the grown network on {n} stored states: largest |difference| in logits {dl:.2e}, in value {dv:.2e}; the same "
          f"first choice in {same:.4f}", flush=True)
    g, cfg = grow(U1, a.device)
    print(f"B0 sizes: U1 {sum(p.numel() for p in load_policy(U1, 'cpu')[0].parameters() if p.requires_grad):,} trainable; grown "
          f"{sum(p.numel() for p in g.parameters() if p.requires_grad):,} (cross_layers {cfg['cross_layers']}, cand_self {cfg['cand_self']})", flush=True)
    u, _ = load_policy(U1, a.device)
    ru, su = play(u, a.games, a.workers, a.device)
    rg, sg = play(g, a.games, a.workers, a.device)
    diff = [x for x, y in zip(ru, rg) if x != y]
    print(f"B0 games: {len(ru)} greedy games of V7's body 0 (deal seed 9401), untimed: games differing (winner, ending, turns or steps) {len(diff)}"
          f"{' ' + str(diff[:5]) if diff else ''} | U1 {su:.2f} games/s, grown {sg:.2f} games/s ({a.workers} workers, {a.device}; grown/U1 {sg / su:.3f})",
          flush=True)
    ok = dl < 1e-5 and dv < 1e-5 and same == 1.0 and not diff and len(ru) == len(rg) == a.games
    print("B0: " + ("PASS" if ok else "FAIL"), flush=True)
    return 0 if ok else 1


def main(argv=None) -> None:
    """The command line (see the module's docstring)."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--b0", action="store_true")
    ap.add_argument("--games", type=int, default=200)
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--device", choices=("cuda", "cpu"), default="cpu")
    a = ap.parse_args(argv)
    if a.b0:
        sys.exit(b0(a))


if __name__ == "__main__":
    main()

"""Plan row V6 (A217 note; amended 11-30 18:59 CT before its games, #1298): pilot-v2 at iteration 349 against SimpleBot on the
400 games its own run evaluated it on (rl/train.py at 6e065c7: evaluate.js --d1 all --d2 all --games 400 --seed 356, so game i
is archived deck floor(i/2) mod 24 played in mirror, pilot-v2 in seat 1 when floor(i/2) is even, deal seed 356 x 1000003 + i,
greedy, no round rule), played through today's Python pool: rl/gpu_matrix.load_policy builds pilot-v2 at its own 128 tokens, as
D8c and P11 judge with it, and SimpleBot sits in env/remote_worker.js's bot seat (deck j of a job with bot: "simplebot"; each
archived deck is listed twice so the mirror's two sides are distinct decks). The archived ONNX file cannot be fed by today's
evaluate.js, whose token encoder is 256 wide (runs/V6/eval.log: "Got invalid dimensions for input: tok_card ... Got: 256
Expected: 128").

  .venv/Scripts/python -m rl.v6_bench --run      (runs/V6/eval-pool.json)
"""
import argparse
import json
import math
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PILOT = "runs/baseline/pilot-v2/model_it00349.pt"
SEED, GAMES = 356, 400


def summary(rows: list) -> dict:
    n = len(rows)
    p = sum(r["x_wins"] for r in rows) / max(n, 1)
    return {"n": n, "xWinRate": p, "ci95": 1.96 * math.sqrt(p * (1 - p) / max(n, 1)), "cut": sum(r["cut"] for r in rows),
            "errors": sum(r["error"] for r in rows)}


def run(workers: int) -> None:
    from rl import limits
    from rl.decks import Pool, archived_decks
    from rl.gpu_matrix import canon_of, chain_of, history_of, load_policy, shards_for
    from rl.remote import RemotePool
    pool = Pool()
    D = [{"name": n, "cards": pool.names(v)} for n, v in archived_decks(pool)]
    decks = D + [{"name": d["name"] + " (SimpleBot)", "cards": d["cards"]} for d in D]
    jobs = []
    for i in range(GAMES):
        k = (i // 2) % len(D)
        jobs.append({"i": k, "j": len(D) + k, "iSeat": 1 if (i // 2) % 2 == 0 else 2, "seed": SEED * 1000003 + i, "bot": "simplebot"})
    workers = limits.cap_workers(workers)
    limits.apply("cuda", workers)
    model, _ = load_policy(PILOT, "cuda")
    models = {0: model}
    import torch
    from rl import remote
    tok = {"rows": 0, "over": 0, "longest": 0}      # the auditor's print (A217, 19:01 CT): states past pilot-v2's own 128 tokens
    trim = remote.trim_inputs                       # cuts a batch to its longest state, not to a model's max_tok

    def counted(inputs, mdl):
        live = ((inputs[1] > 0).long() * torch.arange(1, inputs[1].shape[1] + 1, device=inputs[1].device)).amax(1)
        tok["rows"] += int(live.numel())
        tok["over"] += int((live > 128).sum())
        tok["longest"] = max(tok["longest"], int(live.max()) if live.numel() else 0)
        return trim(inputs, mdl)
    remote.trim_inputs = counted
    rp = RemotePool(workers)
    rp.pace = 0.25
    t0 = time.time()
    try:
        replies = []
        for shards in shards_for(jobs, workers):
            msgs = [{"cmd": "games", "encoding": "tokens", "decks": decks, "jobs": s, "greedy": True, "concurrency": 8, "valueAtTurn": 0,
                     "history": history_of(models), "chain": chain_of(models), "canon": canon_of(models)} for s in shards]
            replies += rp.collect(msgs, models, "cuda")
    finally:
        rp.close()
    rows = []
    for r in (x for rep in replies for x in rep["results"]):
        i = r["seed"] - SEED * 1000003
        rows.append({"i": i, "x_wins": 1.0 if r["winner"] == r["iSeat"] else 0.0 if r["winner"] in (1, 2) else 0.5,
                     "cut": r["winner"] not in (1, 2), "error": bool(r.get("error")), "ending": r.get("ending")})
    assert len(rows) == GAMES, f"{len(rows)} results for {GAMES} jobs"
    out = {"pilot": PILOT, "seed": SEED, "games": GAMES, "workers": workers, "seconds": round(time.time() - t0, 1), "path": "today's Python pool",
           "tokens": {"pilot_max_tok": int(model.max_tok), "decisions": tok["rows"], "over_128": tok["over"], "longest": tok["longest"]},
           "all": summary(rows), "dir1": summary([r for r in rows if r["i"] % 2 == 0]), "dir2": summary([r for r in rows if r["i"] % 2 == 1]),
           "rows": sorted(rows, key=lambda r: r["i"])}
    (ROOT / "runs/V6/eval-pool.json").write_text(json.dumps(out), encoding="utf-8")
    print(f"V6 games: {GAMES}, {out['all']['errors']} errors, {out['seconds']:.0f} s, win share {out['all']['xWinRate']:.4f}", flush=True)


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", action="store_true")
    ap.add_argument("--workers", type=int, default=6)
    a = ap.parse_args(argv)
    if a.run:
        run(a.workers)


if __name__ == "__main__":
    main()

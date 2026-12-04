"""Plan row D9 (design D.11; approved in A216; evaluation only, C49-sd greedy): from deck 117, the loop population's
median-shaped deck (13 / 24 / 23), does a price-list climb with a trust region keep confirming gains cycle after cycle,
and where does it stop? Its P / T / E is a read of the machinery, not of the ground truth, while this judge carries a
6-card Energy bias at the lists (A216).

A cycle prices the base deck (rl/price_bench.py's sampler and blocks at r 10, against D0's 12-deck field; cycle 1 over
every pool card one more copy of which is legal, 25,000 blocks or 200,000 games; cycles 2-4 a targeted list over the last
list's top 40 candidates by shrunk in-price plus 20 drawn from the rest of the legal pool, 6,250 blocks or 50,000 games),
fits it as D7 did (rl/cycle_bench.py fit_chunked: D6's fit with 48 placebo columns) and takes D7's batch rule on the one
list (batch_of: shrunk in-price minus out-price above 0 by 2 posterior SE, at most 15 swaps). The trust region (D.11):
the first k swaps (k starts at 4) against the cycle's base on 5,004 fresh coupled deals (417 deals x 12 field decks; the
row's 5,005 was D7's 455 x 11); applied if the gain is above 0 by 2 SE, and then k doubles at a ratio (confirmed /
predicted) of 0.75 or more, halves under 0.5, else stays (1 to 15); a batch that does not confirm is not applied, k
halves and the same list's first k swaps are confirmed afresh, down to k 1 (the row's R-stalls). Fresh deal seeds from
9601 upward for every list and confirmation. State in runs/D9/state.json, so a GPU-PAUSE (exit 5) or a crash resumes.
Plan row D9c: --build --field lists makes the 24 lists the field (a confirmation keeps D9's 5,004 coupled deals: 209 x 24,
so 5,016); --deadline ends a stage, a price list stopping at a chunk boundary past it and no confirmation starting within 3
minutes of it (exit 6, state saved), so the next stage resumes the same cycle rather than cutting it (A218).

  .venv/Scripts/python -m rl.climb_bench --build
  .venv/Scripts/python -m rl.climb_bench --cycle      (the next cycle: its list, fit, batch and confirmations)
  .venv/Scripts/python -m rl.climb_bench --final      (the last base against deck 117 on fresh coupled deals)
  .venv/Scripts/python -m rl.climb_bench --read
"""
import argparse
import collections
import json
import math
import sys
import time
from pathlib import Path

import numpy as np

from rl.outcome_head import emit

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "runs" / "D9"
R, BLOCKS1, BLOCKSN = 10, 25000, 6250
TOP, DRAW = 40, 20
DEALS = 417
K0, KMAX, CYCLES = 4, 15, 4
SEED0 = 9601
LISTS_MEDIAN = "13.5/28/18"


def tools():
    from rl.price_bench import legal_fn
    pool, legal = legal_fn()
    card = {c["fullName"]: c for c in pool.cards}
    basicE = lambda n: card[n]["superType"] == 3 and card[n].get("energyType") == 0
    pte = lambda d: "/".join(str(sum(card[c]["superType"] == s for c in d)) for s in (1, 2, 3))
    nbasic = lambda d: sum(basicE(c) for c in d)
    return pool, legal, card, basicE, pte, nbasic


def load() -> dict:
    return json.loads((OUT / "state.json").read_text(encoding="utf-8"))


def save(st: dict) -> None:
    (OUT / "state.json").write_text(json.dumps(st, indent=1), encoding="utf-8")


def seed(st: dict) -> int:
    s = st["next_seed"]
    st["next_seed"] += 1
    save(st)
    return s


def build(pilot: str = None, field_name: str = "d0") -> None:
    spec8 = json.loads((ROOT / "runs/D8/spec.json").read_text(encoding="utf-8"))
    deck = next(b["cards"] for b in spec8["bodies"] if b["name"] == "deck 117")
    field = [{"name": f["name"], "cards": f["cards"]} for f in spec8[field_name]]   # D0's 12 decks (deck 117 is not one); D9c: "lists"
    OUT.mkdir(parents=True, exist_ok=True)
    assert not (OUT / "state.json").exists(), "runs/D9/state.json exists: the climb has started"
    from rl.block_bench import PILOT
    st = {"deck117": deck, "field": field, "base": deck, "k": K0, "cycle": 1, "next_seed": SEED0, "stopped": None, "cycles": [], "current": None,
          "pilot": pilot or PILOT, "field_name": field_name}      # plan row D9b: the climb's frozen judge; D9c: its field
    save(st)
    _, legal, _, _, pte, nbasic = tools()
    assert legal(deck)
    print(f"climb state in {OUT.relative_to(ROOT).as_posix()}: base deck 117 ({pte(deck)}, {nbasic(deck)} basic Energy), {len(field)} field decks ({field_name}), "
          f"k {K0}, deal seeds from {SEED0}, judge {st['pilot']}")


def confirm(base: list, deck: list, field: list, game_seed: int, workers: int, pilot: str = None) -> dict:
    """The step's deck against the base, each against the same field on the same deals (cycle_bench.confirm_k's games)."""
    from rl import limits
    from rl.block_bench import CLOCK, PILOT
    from rl.gpu_matrix import GpuMatrix, load_policy
    from rl.remote import RemotePool
    from rl.swap_bench import hold
    F = len(field)
    decks = field + [{"name": "base", "cards": base}, {"name": "step", "cards": deck}]
    workers = limits.cap_workers(workers)
    limits.apply("cuda", workers)
    model, _ = load_policy(pilot or PILOT, "cuda")
    hold(print)
    rp = RemotePool(workers)
    rp.pace = 0.25
    try:
        gm = GpuMatrix.attach(model, rp, workers, device="cuda")
        gm.play(decks, math.ceil(DEALS * 12 / F), game_seed, pairs=[(F + q, f) for q in (0, 1) for f in range(F)], pair_keys=[f for _ in (0, 1) for f in range(F)],
                round_turns=CLOCK)
    finally:
        rp.close()
    by = collections.defaultdict(dict)
    errors = 0
    for r in gm.results:
        errors += bool(r.get("error"))
        if not r.get("error"):
            by[(r["j"], r["seed"])][r["i"] - F] = 1.0 if r["winner"] == r["iSeat"] else 0.0 if r["winner"] in (1, 2) else 0.5
    d = np.array([v[1] - v[0] for v in by.values() if 0 in v and 1 in v])
    return {"seed": game_seed, "gain": float(d.mean()), "se": float(d.std(ddof=1) / math.sqrt(len(d))), "deals": int(len(d)),
            "games": len(gm.results), "errors": errors, "seconds": gm.last.get("seconds")}


def stage_end(a, st: dict, what: str) -> None:
    """Plan row D9c: no confirmation starts within 3 minutes of the stage's end (--deadline); exit 6 with the state saved, and the
    next stage resumes the same cycle at the same k."""
    if getattr(a, "deadline", 0) and time.time() + 180 > a.deadline:
        save(st)
        print(f"stage time: saved before {what}", flush=True)
        sys.exit(6)


def apply(base: list, swaps: list) -> list:
    """The base after the swaps, in batch_of's order (cycle_bench.deck_k)."""
    deck = list(base)
    for sw in swaps:
        deck[deck.index(sw["out"])] = sw["in"]
    return deck


def cycle(a) -> None:
    from rl import price_bench
    from rl.cycle_bench import batch_of, fit_chunked
    st = load()
    if st["stopped"]:
        return print(f"D9: stopped ({st['stopped']}); no cycle")
    pool, legal, card, basicE, pte, nbasic = tools()
    c, base = st["cycle"], st["base"]
    d = OUT / f"c{c}"
    if st["current"] is None:                                     # the cycle's spec and list seed, saved before any game
        have = collections.Counter(base)
        ok = sorted(x["fullName"] for x in pool.cards if have[x["fullName"]] < 4 or basicE(x["fullName"]))
        if c == 1:
            cands = ok
        else:
            top = [n for n in st["cycles"][-1]["top"] if n in ok][:TOP]
            rest = [n for n in ok if n not in top]
            drawn = [rest[i] for i in np.random.default_rng([SEED0, c]).choice(len(rest), size=min(DRAW, len(rest)), replace=False)]
            cands = top + sorted(drawn)
        d.mkdir(parents=True, exist_ok=True)
        spec = {"name": f"D9 cycle {c}", "base_name": f"D9 base at cycle {c}", "base": base, "field": st["field"], "cands": cands, "named": [], "blocks": {}}
        (d / "spec.json").write_text(json.dumps(spec, indent=1), encoding="utf-8")
        st["current"] = {"cycle": c, "list_seed": None, "blocks": BLOCKS1 if c == 1 else BLOCKSN, "attempts": [], "kk": None, "k_in": st["k"]}
        st["current"]["list_seed"] = seed(st)
        save(st)
    cur = st["current"]
    spec = json.loads((d / "spec.json").read_text(encoding="utf-8"))
    rel = lambda p: p.relative_to(ROOT).as_posix()
    price_bench.run(argparse.Namespace(spec=rel(d / "spec.json"), r=R, game_seed=cur["list_seed"], blocks=cur["blocks"], out=rel(d / "list.json"),
                                       workers=a.workers, chunk=400, pilot=st.get("pilot"), deadline=getattr(a, "deadline", 0)))
    cell = json.loads((d / "list.json").read_text(encoding="utf-8"))
    F = fit_chunked(spec, cell)
    K, J = F["K"], F["J"]
    t = F["theta"][K + J:] / np.sqrt(np.diag(F["V"])[K + J:])
    plac = float(np.mean(np.abs(t) > 2))
    B = batch_of(spec, [F], card)
    order = [i for i in np.argsort(-np.nan_to_num(B["shrunk"], nan=-9)) if not np.isnan(B["shrunk"][i])]
    rec = {"cycle": c, "base_pte": pte(base), "base_basic": nbasic(base), "cands": len(spec["cands"]), "list_seed": cur["list_seed"],
           "games": cell["games"], "list_errors": cell["errors"], "list_seconds": cell["seconds"], "placebo_share": plac, "tau2": B["tau2"],
           "batch": B["swaps"], "top": [spec["cands"][i] for i in order[:TOP]], "attempts": cur["attempts"], "k_in": cur["k_in"]}
    if cell["errors"] > 0.02 * cell["games"]:
        st["stopped"] = f"game errors over 2% in cycle {c}'s list"
    elif plac > 0.15:
        st["stopped"] = f"placebo share {plac:.3f} above 0.15 at cycle {c}"
    elif not B["swaps"]:
        st["stopped"] = f"no swap clears the rule at cycle {c}"
    else:
        kk = cur["kk"] or min(st["k"], len(B["swaps"]))
        while True:
            cur["kk"] = kk
            done = [x for x in cur["attempts"] if x["k"] == kk]
            if done:
                res = done[-1]
            else:
                deck = apply(base, B["swaps"][:kk])
                assert legal(deck), "the step's deck is not legal"
                stage_end(a, st, "a confirmation")
                res = confirm(base, deck, st["field"], seed(st), a.workers, st.get("pilot"))
                res.update({"k": kk, "pred": float(sum(s["score"] for s in B["swaps"][:kk])),
                            "pred_se": float(math.sqrt(sum(s["se"] ** 2 for s in B["swaps"][:kk])))})
                res["ratio"] = res["gain"] / res["pred"]
                cur["attempts"].append(res)
                save(st)
            if res["errors"] > 0.02 * res["games"]:
                st["stopped"] = f"game errors over 2% in cycle {c}'s confirmation"
                break
            if res["gain"] > 2 * res["se"]:
                rec["applied"] = {"k": kk, "swaps": B["swaps"][:kk]}
                st["base"] = apply(base, B["swaps"][:kk])
                st["k"] = min(KMAX, 2 * kk) if res["ratio"] >= 0.75 else max(1, kk // 2) if res["ratio"] < 0.5 else kk
                break
            if kk == 1:
                st["stopped"] = f"cycle {c}'s batch does not confirm at k 1"
                st["k"] = 1
                break
            kk = max(1, kk // 2)
            st["k"] = kk
    rec["attempts"] = cur["attempts"]
    rec["k_out"] = st["k"]
    rec["new_pte"], rec["new_basic"] = pte(st["base"]), nbasic(st["base"])
    st["cycles"].append(rec)
    st["current"] = None
    st["cycle"] += 1
    if not st["stopped"] and st["cycle"] > CYCLES:
        st["stopped"] = f"{CYCLES} cycles done"
    save(st)
    for line in cycle_lines(rec):
        print(line, flush=True)


def final(a) -> None:
    st = load()
    if st.get("final"):
        return print("D9 final: on file")
    if st["base"] == st["deck117"]:
        st["final"] = {"gain": 0.0, "se": 0.0, "deals": 0, "games": 0, "errors": 0, "note": "no step applied"}
    else:
        stage_end(a, st, "the final confirmation")
        st["final"] = confirm(st["deck117"], st["base"], st["field"], seed(st), a.workers, st.get("pilot"))
    save(st)
    print(f"D9 final: {st['final']}")


def cycle_lines(x: dict) -> list:
    L = [f"cycle {x['cycle']}: base {x['base_pte']} ({x['base_basic']} basic Energy), {x['cands']} candidates, list deal seed {x['list_seed']}, "
         f"{x['games']} games ({x['list_errors']} errors, {x['list_seconds']:.0f} s), placebo columns beyond 2 SE {x['placebo_share']:.3f} "
         f"(stop above 0.15), shrinkage prior variance {x['tau2']:.2e} | {len(x['batch'])} swaps clear the rule; k in {x['k_in']}"]
    for t in x["attempts"]:
        L.append(f"cycle {x['cycle']}, k {t['k']}: confirmed {t['gain']:+.4f} (SE {t['se']:.4f}) on {t['deals']} fresh coupled deals (deal seed {t['seed']}, "
                 f"{t['games']} games, {t['errors']} errors) | predicted {t['pred']:+.4f} (SE {t['pred_se']:.4f}) | ratio {t['ratio']:.2f} | "
                 f"{'applied' if t['gain'] > 2 * t['se'] else 'not above 0 by 2 SE: not applied'}")
    if x.get("applied"):
        L.append(f"cycle {x['cycle']}, applied: " + "; ".join(f"{s['in']} in for {s['out']} ({s['score']:+.4f}, SE {s['se']:.4f})" for s in x["applied"]["swaps"])
                 + f" | the new base {x['new_pte']} ({x['new_basic']} basic Energy); k out {x['k_out']}")
    return L


def read() -> list:
    st = load()
    _, _, _, _, pte, nbasic = tools()
    L = ["D9: from deck 117, the loop population's median-shaped deck, a price-list climb with a trust region (design D.11) under C49-sd greedy; "
         "its P / T / E is a read of the machinery, not of the ground truth, while this judge carries a 6-card Energy bias at the lists (A216)"]
    for x in st["cycles"]:
        L += cycle_lines(x)
    L.append(f"stopped: {st['stopped']}" if st["stopped"] else f"ended before cycle {st['cycle']} by the chain's stage time (no stop rule "
             f"fired)" if st.get("final") else f"running: cycle {st['cycle']} next")
    f = st.get("final")
    if f:
        L.append(f"the last base against deck 117 on {f['deals']} fresh coupled deals ({f['games']} games, {f['errors']} errors): cumulative gain "
                 f"{f['gain']:+.4f} (SE {f['se']:.4f}) | P / T / E: deck 117 {pte(st['deck117'])}, the last base {pte(st['base'])}, the lists' median "
                 f"{LISTS_MEDIAN} (evaluation only) | basic Energy {nbasic(st['deck117'])} to {nbasic(st['base'])} (the prediction written before the run: "
                 f"it does not fall)")
        applied = [x for x in st["cycles"] if x.get("applied")]
        ok_ratio = all(next(t for t in x["attempts"] if t["k"] == x["applied"]["k"])["ratio"] >= 0.5 for x in applied)
        stalls = any(x["cycle"] > 1 and x["batch"] and not x.get("applied") for x in st["cycles"])
        early = any(x["cycle"] > 1 and not x["batch"] for x in st["cycles"])
        if applied and ok_ratio and f["gain"] > 2 * f["se"] and not stalls:
            band = "R-climbs: every applied batch confirms with a ratio of at least 0.5, and the cumulative gain is above 0 by 2 SE"
        elif stalls:
            band = "R-stalls: a cycle after the first finds swaps that clear the rule but its batch does not confirm at k 1"
        elif early:
            band = "R-converges early: no swap clears the rule after the first cycle"
        else:
            band = "between, no claim"
        L.append(f"D9 band: {band} | applied batches {len(applied)}, each with a ratio of at least 0.5 {ok_ratio} | cumulative gain above 0 by 2 SE "
                 f"{f['gain'] > 2 * f['se']} | the basic-Energy count does not fall {nbasic(st['base']) >= nbasic(st['deck117'])}")
    return L


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--build", action="store_true")
    ap.add_argument("--cycle", action="store_true")
    ap.add_argument("--final", action="store_true")
    ap.add_argument("--read", action="store_true")
    ap.add_argument("--workers", type=int, default=14)
    ap.add_argument("--out", help="the climb's state folder (default runs/D9; plan row D9b's pilot-v2 arm: runs/D9b)")
    ap.add_argument("--pilot", help="--build: the climb's frozen judge (default C49-sd; plan row D9b: pilot-v2)")
    ap.add_argument("--field", default="d0", choices=("d0", "lists"), help="--build: the climb's field (default D0's 12 decks; D9c: the 24 lists)")
    ap.add_argument("--deadline", type=float, default=0, help="the stage's end in seconds since the epoch (plan row D9c; exit 6 at it)")
    a = ap.parse_args(argv)
    if a.out:
        globals()["OUT"] = ROOT / a.out
    if a.build:
        build(a.pilot, a.field)
    if a.cycle:
        cycle(a)
    if a.final:
        final(a)
    if a.read:
        emit(read())


if __name__ == "__main__":
    main()

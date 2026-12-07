"""Plan rows F0-F2 (design §F, Evan's row 151): the fixed-deck bench, shared by the F0 checks.

The bench list is Andrew Marshall's Haymaker (15+ #1, 13 / 30 / 17; V7's body 0, rl/energy_bench.py's spec), played as a mirror: the list on
both seats. As in V7's bench, a deal is one game and the checked side's seat alternates with the deal (1 + d % 2); the worker keys games by their
seed, so a seed is never played twice in one command. Every condition (masked or not, pilot or bot) uses the same deals, so comparisons pair by deal.
Seeds come from their own range (9601...), apart from V7's 9401/9402 and E-b's.
"""
import json

from rl.energy_bench import OUT as D8

SEED0 = 9601                     # mirror deals: SEED0 * 1000003 + d
PILOTS = {"U1": "runs/P21/U1/model_st3.pt", "A150": "runs/P12/A/checkpoint.pt", "V-re": "runs/P17/Vre/checkpoint.pt"}


def bench_list() -> dict:
    """The bench deck ({name, cards}) from V7's spec: body 0, Andrew Marshall's Haymaker."""
    b = json.loads((D8 / "spec.json").read_text(encoding="utf-8"))["bodies"][0]
    assert "Haymaker" in b["name"] and len(b["cards"]) == 60, b["name"]
    return {"name": b["name"], "cards": b["cards"]}


def mirror_jobs(n: int, seed0: int = SEED0, first: int = 0) -> tuple:
    """(decks, jobs): n mirror deals from deal `first`, the checked side (deck 0) at seat 1 + d % 2."""
    L = bench_list()
    decks = [L, {"name": L["name"] + " (mirror)", "cards": L["cards"]}]
    jobs = [{"i": 0, "j": 1, "iSeat": 1 + d % 2, "seed": seed0 * 1000003 + d} for d in range(first, first + n)]
    return decks, jobs

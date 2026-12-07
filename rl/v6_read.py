"""Plan row V6 (A217 note; evaluation only): pilot-v2 at iteration 349 against SimpleBot, rerun on today's engine exactly as
its own training run evaluated it on 10-07 (rl/train.py at commit 6e065c7: evaluate.js, every archived deck on both sides,
400 games, 6 workers, concurrency 8, seed 1 x 7 + 349 = 356, the round rule off, the ONNX export of that evaluation), against
the number that run logged (runs/archive-2026-11/pilot-v2/log.jsonl, iteration 349).

  .venv/Scripts/python -m rl.v6_read
"""
import json
import math
from pathlib import Path

from rl.outcome_head import emit

ROOT = Path(__file__).resolve().parent.parent


def read() -> list:
    rows = [json.loads(l) for l in (ROOT / "runs/archive-2026-11/pilot-v2/log.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    then = next(r["eval"]["simplebot"] for r in rows if r.get("iteration") == 349 and "eval" in r)
    f = ROOT / "runs/V6/eval-pool.json"                  # amended 18:59 CT (#1298): the archived ONNX cannot run in today's evaluate.js
    if not f.exists():
        return [f"V6: no games on file; the logged number at iteration 349: {then}"]
    r = json.loads(f.read_text(encoding="utf-8"))
    a = r["all"]
    se_now, se_then = a["ci95"] / 1.96, then["ci95"] / 1.96
    d = a["xWinRate"] - then["all"]
    cse = math.hypot(se_now, se_then)
    L = [f"V6: pilot-v2 at iteration 349 ({r['pilot']}, greedy, through {r['path']} at its own 128 tokens) against SimpleBot in the worker's "
         f"bot seat, on the 400 games of its run's own evaluation (the 24 archived decks in mirror, seed 356), today's engine; the "
         f"archived ONNX file cannot be fed by today's evaluate.js (its encoder is 256 tokens wide; runs/V6/eval.log)",
         f"today: win share {a['xWinRate']:.4f} (95% CI half-width {a['ci95']:.4f}; games {a.get('n', 'n/a')}, errors {a.get('errors', 'n/a')}, cut off "
         f"{a.get('cut', 'n/a')}) | directions {r['dir1']['xWinRate']:.4f} and {r['dir2']['xWinRate']:.4f}",
         f"10-07, as its run logged it: win share {then['all']:.4f} (95% CI half-width {then['ci95']:.4f}) | directions {then['dir1']:.4f} and "
         f"{then['dir2']:.4f}",
         f"today minus 10-07: {d:+.4f} ({d / cse:+.2f} combined SE; combined SE {cse:.4f})"]
    t = r.get("tokens")
    if t:                                                # the auditor's print (A217, 19:01 CT), no band
        L.append(f"pilot-v2's decisions whose state has more than 128 live tokens under today's encoder: {t['over_128']} of {t['decisions']} "
                 f"({t['over_128'] / max(t['decisions'], 1):.2%}; the longest {t['longest']}) | its 10-07 encoder cut a state at 128; today's pool "
                 f"gives it the whole state (rl/remote.py trim_inputs cuts a batch to its longest state, and the model's max_tok "
                 f"{t['pilot_max_tok']} cuts nothing), so these are states longer than any it trained on")
    band = ("STOP RULE: game errors over 2%; not read" if a.get("errors", 0) > 0.02 * max(a.get("n", 1), 1) else
            "R-reproduces: pilot-v2 plays on today's engine as it did, and may serve as a diagnostic judge" if abs(d) <= 2 * cse else
            "R-changed: something between 10-07 and today changed pilot-v2's play; found before any row reads it as a judge")
    L.append(f"V6 band: {band}")
    return L


if __name__ == "__main__":
    emit(read())

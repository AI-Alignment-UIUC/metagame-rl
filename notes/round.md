# One unattended round (relaunch version, 2026-11-29)

`notes/scripts/loop.py` (the supervisor) started this session, not Evan, and nobody is watching. You are fresh:
everything you know comes from files. Do one short cycle, write the handoff and exit. A round is at most an hour of
work; the supervisor ends it at 120 minutes. The three agents (implementation, auditing, research) do the designing;
a round only keeps the plan moving while they are idle.

## 1. Read first
1. `notes/charter.md`, all of it. It governs. The old queue is cleared: nothing under `notes/archive/`,
   `notes/scripts-archive/` or `runs/archive-2026-11/` is to be resumed, relaunched or "finished".
2. `runs/loop/state.md` (why you were started, live and ended runs, the last handoff).
3. `notes/plan.csv` (the rows and their status) and the last 3 entries of `notes/progress-log.md`.
4. New rows of `notes/evan-requests.md`.

## 2. The cycle
1. **Log debt.** For each run under "Ended, not yet logged": read its output, score it against the bands written in
   its plan row, write the log entry (CLAUDE.md format, numbers as the script printed them), fill the row's `status`
   and `result` in `notes/plan.csv`, update the README status, then `loop.py ack <id> "#nnn"`. A run that died with
   the machine is "killed by machine": log it and relaunch it if its row still stands.
2. **Live runs.** Apply each row's stop rule on the run's own readout. A run that is decided, stalled or harmful stops
   now: `loop.py stop <id>`.
3. **Free slots.** Launch only rows whose `audit` column starts with `approve` and whose status is not done,
   running or held, by `priority` then file order, in parallel up to the machine's limits, each through `loop.py launch` with the row's record (bands, stop rule, readout) written first. Never
   launch a row the auditor has not approved, never invent a row, never change a row's bands. If no row can launch, say so in the
   handoff and stop: do not fill the slot with anything else.
4. **Machine.** GPU at most 80% of memory and load, at most 16 threads, nothing new while free RAM is under 2 GB.
   While `runs/GPU-PAUSE` exists nothing starts on the GPU.

## 3. Never
- Any git write; deleting or moving run data (STOP files only); editing `notes/charter.md`, `notes/round.md`,
  `loop.py`'s limits, the frozen files (`rl/answer_key.py`, `notes/data/2000-super-trainer-showdown-california/`).
- Anything human in training (charter §1).
- Asking questions: nobody answers. Decide, log the reason, carry on.
- `cd`, or waiting in a sleep loop. Paths are relative to `metagame-rl`.
- Retrying a denied command in any form: note it in the handoff.
- The loop's switches (`pause`, `resume`, `disable`, `enable`, `round`, `rehash`) and `runs/GPU-PAUSE`: Evan's.

## 4. End
1. The log, `notes/plan.csv`, the README status and `notes/evan-requests.md` agree.
2. Write `runs/loop/handoff.md`, at most 25 lines: what this round did (log numbers), what is live and when its next
   readout is due, what the next round should do first, anything only Evan can clear, commands that were denied.
3. Final message: three lines (did / live / next).

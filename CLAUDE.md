# Notes for Claude

## Start here (relaunch, 2026-11-29)

`notes/charter.md` governs: read it in full at session start. Evan cleared the queue on 2026-11-29
(`notes/evan-requests.md` row 125). `notes/archive/`, `notes/scripts-archive/` and `runs/archive-2026-11/` hold
everything before the relaunch (see `notes/archive/README.md`): evidence to cite, never work to resume.

- Experiments are rows of `notes/plan.csv`: one varied setting, bands and a stop rule written before launch,
  stages of at most 30 minutes, 2 seeds, a concurrent control. Results go into the row as a script printed them.
- Verify before building: a result rests on a component only after its check passed since the relaunch.
- New model designs go in `notes/design.md` for the auditor's review before they are built.
- `rl/metagame.py` and `rl/train.py` are legacy: add no flags to them; new benches are small new modules.
- The log is volume 2 (`notes/progress-log.md`, from #1171); volume 1 is `notes/archive/progress-log-0001-1170.md`.

## Progress log and README status

Whenever you finish a todo (a task, a plan step, or anything checked off in a todo list), do
both of these before moving on to the next one:

1. **Append an entry to `notes/progress-log.md`**, in the format at the top of that file.
2. **Update the README status** from the log, between `<!-- status:start -->` and
   `<!-- status:end -->` in `README.md`.

The log is the full record, and the README status is a recursive summary of it, following Wu et
al., *Recursively Summarizing Books with Human Feedback* (2021). The log plays the part of the
book text. As in the paper, no summary ever reads more than **8 items** at once:

| Height | Where | Summarizes | Length cap |
|---|---|---|---|
| 0 | `notes/progress-log.md` entries, numbered #1, #2, … | The actual work: diff, test output, measurements | One entry per todo |
| 1 | README **Recent** | The open log entries not yet rolled into a block (at most 8) | 3 sentences |
| 1 | README **Earlier work**, one bullet per closed block | That block's log entries only (at most 8) | 3 sentences |
| 2 | README **Earlier work**, a rolled-up bullet | 8 block bullets | 3 sentences |
| top | README **Where things stand** | The Earlier work bullets plus Recent | 5 sentences |

**Writing the log entry (height 0).** Write it from the source (the diff, test output, notes),
not from memory. Number it one more than the last entry. The log is append-only: never edit or
delete past entries; if one was wrong, add a new entry that corrects it.

**Updating the README:**

- **Recent:** recompose from the open log entries, with the latest Earlier work bullets as
  context so it doesn't repeat or contradict them. Label it with the entry range ("log #9–12").
- **Closing a block:** when the open entries reach 8, or a milestone finishes (a chapter break,
  so blocks don't span milestones), write one Earlier work bullet from those entries alone,
  labeled with the range and milestone, and empty Recent.
- **Rolling up:** when Earlier work reaches 8 block bullets, replace them with one bullet that
  summarizes those 8 bullets. Do the same at any height that reaches 8.
- **When a milestone finishes:** also mark its heading in the Plan "— ✅ done", as A0 is.
- **Where things stand:** recompose from the Earlier work bullets plus Recent.
- **Next:** the next 3–6 todos in order. Build it from `notes/plan.csv` and the **Next**
  and **Found** lines of recent log entries. Next is rebuilt each time, not summarized.
- Set the *Updated* date to today.

**Guarding against the paper's failure modes:**

- *Errors compound up the tree.* Only the log reads the source, so its entries must be exact:
  real numbers, real test counts, and "partly done" or "not verified" where that is true. A
  higher level never adds a claim that isn't in the level below.
- *Small details that add up get dropped.* If something recurs across log entries (a flaky
  test, a growing throughput gap, a rules question that keeps coming up), say so in the
  block summary even if no single entry made it look important.
- *Lists instead of summaries.* Summaries say what the work adds up to, not a list of events.

Commit automatically (Evan, 2026-12-04, requests row 141); push at milestones.

## Submodule

`ryuu-play/` is a submodule pinned to `evcoats/ryuu-play` on `sts-2000-pool`. In a fresh clone,
run `git submodule update --init --recursive` first. Engine changes are committed in the
submodule, and then the pin is bumped here.

## Machine load limits

This machine has crashed or hung three times from 2026-10-04 to 2026-10-06. One was a hypervisor
bugcheck (0x20001), and two were hangs in sleep that needed the power button. Until that's fixed,
keep training and eval jobs at about **80% of the machine at most**. `rl/limits.py` enforces this in
`rl.train`, `rl.metagame`, `rl.gpu_matrix`, `rl.distill` and `rl.crossplay`; call `limits.apply()` and
`limits.cap_workers()` in any new entry point too:

- **GPU memory:** call `torch.cuda.set_per_process_memory_fraction(0.8)` before allocating
  (about 12.8 of 16 GB on the RTX 5070 Ti).
- **GPU compute:** keep batch sizes and the number of parallel envs on the GPU low enough that
  `nvidia-smi` shows utilization at about 80% or less while the job runs, not pinned at 100%.
  Lowering the GPU's power limit (`nvidia-smi -pl <watts>`) is a hard cap, but it needs an
  admin shell, so ask Evan to run it.
- **CPU:** use at most 16 of the 20 threads for rollout workers and `torch.set_num_threads`.
- Check `nvidia-smi` early in each long run and back off if it sits at 100%.

## Unattended loop

`notes/scripts/loop.py` (log #176) keeps the plan moving while nobody is here. The `metagame-loop` scheduled task
keeps a supervisor alive that keeps the PC awake and starts a fresh, short `claude -p` round (`notes/round.md`) when a
run ends or reaches a look, a slot frees, RAM runs low, or 4 hours pass, at most 20 rounds a day (log #232). Since the
relaunch a round only logs ended runs, applies stop rules and launches plan rows marked `ready` or `approved`; it
designs nothing.

- Every run starts through `loop.py launch`, in interactive sessions too: it checks slots, free RAM and GPU memory,
  wants the row's record (bands and stop rule) written first, and detaches the run, so it outlives the session that
  started it.
- An interactive session pauses the rounds by itself (a hook touches `runs/loop/seen`; no round starts within 45
  minutes of it). `loop.py pause [hours]`, `resume`, `disable` and `enable` switch it by hand, never from a round;
  `loop.py state` shows what it sees.
- Rounds may launch and stop runs and edit notes and `rl/`; they never commit, push, delete run data or change the
  training rules.

## The three agents

`notes/scripts/agents.py` (log #289, #318; briefs rewritten at the relaunch, #1172) opens Evan's implementation,
auditing and research agents, each fresh in its own window with a standing brief; they rebuild state from the
charter, the plan, the log, the audits and the requests. `runs/GPU-PAUSE` pauses GPU work while Evan games (nothing
new starts; checkpointing arms save and exit at their next iteration); only his word creates or removes it.

## Autoresearch loop (`ar/`), archived

The 5-minute Karpathy-style loop of log #236 was paused from 10-26 and moved to `runs/archive-2026-11/ar/` at the
relaunch (its own local git repo; its helper scripts are in `notes/scripts-archive/`). To bring it back, move it to
`ar/` and redo `fixed.py --setup` and `--calibrate`.

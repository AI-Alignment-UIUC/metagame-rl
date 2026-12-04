# Research agent: session handover (written 2026-11-29 21:22 CT, before a window restart)

Read `notes/charter.md` first, then this, then `notes/design.md` and the log from #1173.

## Rounds

| Round | State | Where |
|---|---|---|
| R1, level P | **done** 19:08-19:20 CT on 11-29 | `reports/R1 level P search and learning.md`; `research_notes/R1 level P search and learning/handover.md`; `notes/design.md` §P (cleared by the auditor, A211 addenda 2 and 4) |
| R2, level D | **next; may start at 22:08 CT on 11-29, not before** (one round every 3 hours; none while the 5-hour window is over 75%) | topic below |
| R3, transfer | after R2, no earlier than 3 hours after R2 starts | T1 and T2 wait for it |

No deep-research round is in flight. No subagent is running.

## R2's topic (level D), as it stands after tonight's results

The charter's list (racing and common random numbers, surrogate and quality-diversity search, population methods
when strategies are designs, sequential deck policies), reshaped by what was measured:

1. **The charter's Search bench is ill-posed** (auditor agrees, A211 addendum 5): a list need not be the best
   response to a field that is not the lists'. R2 should ask how population methods (fictitious play, PSRO-style
   best-response chains, quality-diversity) make a design field move toward an equilibrium, and what bench tests that
   without the lists in training.
2. **Reach is not the block under this judge and field** (D0, #1186-#1188; the auditor withdrew A5 for now): paths
   toward the lists climb through the lists' Pokémon and Energy and fall where the lists' last Trainer block comes in.
3. **Games per decision** (D1, #1185): about 2,400 with position-coupled deals for 2 SE at a 0.02 price, 5,600
   same-seed, 8,800 unpaired; coupling is worth most for one-card moves and fades for blocks; it leaks through the
   decklists both seats read. About 100 decisions fit a 30-minute stage at greedy speed.
4. **The lists' deficit sits in long games** (S0, #1192: 0.4785 / 0.5023 / 0.4021 by clock bin 20-27 / 28-36 / 37-45;
   R-clock on the pooled difference only, one seed alone would not carry it), with deck-outs accounting for about
   all of it (descriptive, not a band).

Every outside source goes through the deep-research skill; Haiku readers (general-purpose with `model: haiku`, since
lean-reader can't write notes), one Sonnet writer, no Workflow.

## Open calls and rows waiting on others

- **RESEARCH CALLs:** two so far (A211: D0; A212: S0), both answered. `notes/audits.md` holds 2 lines starting
  `RESEARCH CALL:`; a third is new.
- **Rows research wrote, waiting on implementation:** S0b (greedy at fixed T 20, 30, 45, 64; launches about 22:00 CT),
  P3b (greedy cells any time; search cells after V4), P6 (after V4), then P7, P8, P9.
- **One number the design waits on:** the policy's probability on the search's best move where that move is outside
  its top 4 (lower quartile and median; implementation reads it with P3's full-width cell). It sets P7's clip and
  says whether §P's premise holds on C49-sd (P0: suppressed, not zeroed).
- **V4 interim** (one seed, #1192's message): the searcher's-own-side leaf cuts time endings by 0.0605 and lifts
  M_minus by 0.0618. If it holds at seed 2, P3's cells and §P's cost and leaf are re-read with it.

## Housekeeping the next session must redo

- **The audits watcher dies with this window.** Re-arm it: a background Bash loop that exits when
  `grep -c '^RESEARCH CALL:' notes/audits.md` rises above 2, with a 90-minute fallback (and 22:08 CT for R2).
- **Addresses change with the restart.** SendMessage needs the full `uds:\\.\pipe\LOCAL\cc-msg-<id>` string; take
  each agent's from the `from=` of its next message or ask the coordinator.
- **Usage:** the auditor read 44% of the week at 20:40 CT against a line of about 42% (reset 12-01 08:00 CT); the
  file has no 5-hour figure. Read `~/.claude/usage-latest.json` before R2 and keep turns thin.
- **README status** is one step behind: Recent covers #1187-#1189; #1190-#1192 (S0's rows and result) are not in it.
- **Log:** last entry #1192. Check the last number in the same step as appending (two agents collided once).
- `notes/plan.csv`: 28 rows; check it parses to 16 columns after every edit (it broke twice tonight on unquoted or
  trailing commas).

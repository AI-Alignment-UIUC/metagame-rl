# Archive (closed at the 2026-11-29 relaunch)

Evan, 2026-11-29: "Clear the queue ... clear up clutter that is distracting or pushing you towards doing old
experiments in the repo." Everything here was moved, nothing deleted. It is evidence to cite, not work to resume:
an old idea returns only as a new row of `notes/plan.csv` that `notes/charter.md` calls for.

| Here | What it was |
|---|---|
| `progress-log-0001-1170.md` | Log volume 1, 2026-10-04 to 2026-11-19. Cite entries by number. |
| `hypotheses.md` | The mechanism ledger built 10-21 to 10-24: 119 families (H01-H119), standing facts S01-S37. `grep "^### H"` lists the families with their verdicts. |
| `method-2026-10.md`, `round-2026-10.md` | The method and round instructions the charter replaces. |
| `plan-lab.md`, `plan-rediscovery.md`, `plan-cycle1.md`, `plan-orthogonal-2026-11-08.csv` | Earlier plans. The last one's rows P2-P6 were built and never launched. |
| `audits-to-2026-11-20.md` | Audits A1-A210. |
| `evan-requests-001-124.md` | Evan's messages, rows 1-124. |
| `analysis-2026-10-06.md`, `design-action-sequence-search.md`, `tcg-rl-research-notes.md` | Early analyses and design notes. |
| `readme-status-2026-11-19.md` | The README status block as it stood before the relaunch (six rolled-up summaries). |

Elsewhere:

- `notes/scripts-archive/`: 198 one-off experiment scripts (`c1xx_*`, `queue_*`, `probe_*`, the lab's tools, `audit/`
  with the goldfish and pace workers). They sit at the same depth as `notes/scripts/`, so root-relative paths inside
  them still resolve; paths that name `notes/scripts/` or `runs/` do not.
- `runs/archive-2026-11/`: every run before the relaunch at its old relative path (`pilot/C49-sd`, `screens/...`,
  `probe/...`), the old loop state (`loop/registry.json`, `HOLD-SCREENS`, handoffs, rounds), the paused `ar/` loop
  and the root `cardref_*` scratch arrays. To bring something back, move it to its old path.
- Tracked changes as they stood before the cleanup: `git show refs/backup/pre-relaunch-2026-11-29`.

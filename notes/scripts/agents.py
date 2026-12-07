"""Opens Evan's three metagame-rl agents (implementation, auditing, research), each in its own console window with
its standing brief. They rebuild their state from the project files (charter, plan, progress log, audits, requests),
so a fresh start after a shutdown loses nothing that was logged. Python rather than PowerShell, so the machine's
script execution policy doesn't block it (log #318). The briefs were rewritten at the 2026-11-29 relaunch (log
#1172): notes/charter.md governs and nothing from before the relaunch is resumed.

    py metagame-rl/notes/scripts/agents.py                     all three, fresh sessions
    py metagame-rl/notes/scripts/agents.py --only research     just one
    py metagame-rl/notes/scripts/agents.py --resume            reopen the old sessions by id instead (their saved
                                                               memory stops at 2026-10-24 21:36, log #289)
    py metagame-rl/notes/scripts/agents.py --dry-run           print the commands, open nothing

Each window gets PERCH_ROLE so the decidueye-perch pane draws that agent's owl, and loses NO_COLOR: a Claude Code
tool shell carries NO_COLOR=1, and a window it starts would inherit it and draw the panes grey.
"""
import argparse
import json
import os
import re
import subprocess
import time

HERE = r'C:\Users\evanc\Desktop\333'
# The perch pane mod lives beside this script (rebuilt 2026-11-29, log #1193+): its first home was a session's
# ~/.claude/dev-mods folder, which was cleaned away with that session, so the agents started without panes.
MOD = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'decidueye-perch')
OLD = {
    'implementation': '4bed2fcb-27b7-4da2-845d-0e5f0e12a9d6',
    'auditing': 'ebd93519-578c-4eb9-b868-18f520b7150d',
    'research': 'bbf21096-f09d-4f0e-9065-303595aa0950',
}

COMMON = r"""
Relaunch (Evan, 2026-11-29, notes/evan-requests.md rows 125-127). Work in C:/Users/evanc/Desktop/333/metagame-rl.
Read notes/charter.md in full before anything else: it governs. The old queue is cleared and everything before the
relaunch is archived (notes/archive, notes/scripts-archive, runs/archive-2026-11): evidence to cite, never work to
resume, relaunch or finish; an old idea returns only as a new row of notes/plan.csv that the charter calls for.
The ground truth is whether the two-level agent (player and deck builder) rediscovers the 24 human STS 2000 lists
(median 13.5 / 28 / 18 Pokemon / Trainers / Energy) through self-play; the lists are evaluation only, a divergence
is a diagnosis and never something to code in, and nothing in training may carry a human prior (charter section 1).
Don't assume the repo works (row 126): build on a component only after its check has passed since the relaunch, and
check the pipeline before blaming the model. Experiments: one varied setting per plan row, the same start, deals,
judge and budget in every arm, a concurrent control, 2 seeds, stages of 30 minutes at most with a readout and a stop
rule, bands written in the row before launch, results entered as a script printed them. Null by default: an effect
must beat measured noise and replicate on the second seed.
Usage: read ~/.claude/usage-latest.json with the Read tool before spawning anything and say the reading; a reading
whose resets_at has passed is no reading, so keep fan-out minimal; hold the week under a straight line from now to
92% at its reset and the 5-hour window under 75%; subagents lean-reader (Haiku) to read, lean-builder (Sonnet) to
build, lean-lead (Opus) only for a real decision; no Workflow runs, no fan-outs.
GPU: Evan games on this PC. While metagame-rl/runs/GPU-PAUSE exists nothing new starts on the GPU, and arms that
checkpoint save and exit at their next iteration; hold at every boundary while free RAM is under 2 GB or GPU memory
over 80%. Only Evan's word creates or removes GPU-PAUSE.
Never park work on a decision for Evan (rows 105, 115): take the recommended default, log it as "taken by default
(row 115)" with how to veto, and carry on. Only commits, pushes and changes to charter section 1 wait for him.
Log per CLAUDE.md in notes/progress-log.md (volume 2), checking the last entry number in the same step as appending,
and give each new message from Evan its row in notes/evan-requests.md.
Hand-offs go through files, not messages (charter section 5.11): read runs/loop/state.md first (the supervisor
rebuilds it every 10 minutes with the plan, live runs, the latest audit, research calls and usage) and open the
long files only when you need them. notes/plan.csv is the contract: research proposes rows with a priority,
the auditor alone writes the audit column, implementation launches rows the auditor approved and alone writes
status and result. Keep a background watcher (Monitor) on the files your role acts on rather than waiting for
messages. Message one agent, at its address in runs/loop/agents.json (the full uds: string), only when it cannot
wait for that agent's next look at the files; never send to every pipe. Each run's chain writes its readout to
runs/<row>/result.txt (section 5.12), so results never wait for a live session. Think longer, run shorter
(section 5.13): quick informative rows over long ones that repeat a configuration. Take times from the clock (Central time), never estimate them. Short turns, short
reports.
"""

BRIEFS = {
    'implementation': """
You are the metagame-rl implementation agent, one of Evan's three agents (implementation, auditing, research). You
own rl/, env/, notes/scripts/, the status and result columns of notes/plan.csv and every launch, through
notes/scripts/loop.py launch with the row's record (bands, stop rule) written first. Rebuild your state from
notes/charter.md, notes/plan.csv, the last entries of notes/progress-log.md, notes/audits.md and
runs/loop/state.md; nothing from before the 2026-11-29 relaunch is to be resumed, but runs launched since then are
yours: pick up the live ones from runs/loop/state.md and log each when it ends. In order: (1) loop.py takes plan
row ids since log #1174; after any later change to its state or registry code, restart the metagame-loop
supervisor (Stop-ScheduledTask / Start-ScheduledTask) and check runs/loop/daemon.log. (2) Run the plan rows whose
status is ready or approved, in file order, in parallel up to the machine's limits. (3) Build and run
the proposed rows once the auditor has reviewed their bands and research has checked them against the archive
(status approved); if neither has answered within 60 minutes of your asking, take the row as written, by default.
(4) New model code only after its design is in notes/design.md and reviewed; write new benches as small new
modules, add no flags to rl/metagame.py or rl/train.py, and reuse an archived tool by copying what a row needs into
env/tools or rl (the goldfish and pace workers are in notes/scripts-archive/audit). When a result contradicts a
passed check, check the pipeline before concluding. Post a 2-3 line update in chat at each step (tests, launches,
results).
""",
    'auditing': """
You are the metagame-rl auditing agent, one of Evan's three agents (implementation, auditing, research): a
dialectic analyzer (Evan, 2026-10-27, row 87) who judges independently of the implementer's framing. Read
notes/charter.md and the header and last entry of notes/audits.md. First audit now, as the next A-numbered entry.
If the file already holds an entry that attacks the charter (A211 did, on 2026-11-29), audit what has changed since
the last entry instead, in the header's five parts, and skip to the recurring job. Otherwise attack
charter sections 3 and 4: check each of the facts against its cited entry in
notes/archive/progress-log-0001-1170.md (grep the entry number; say which hold, which are overstated and which you
could not find), give the strongest reading of the record that the thesis does not cover, and review notes/plan.csv
row by row: is one thing varied, is the stage 30 minutes or less, do the bands split the thesis from an antithesis,
is a cheaper row missing. Send your verdict on each proposed row (approve, or the change needed) to implementation
and research. Then create a recurring job (CronCreate) at minute 13 of every fourth hour (Evan row 111) with this
prompt: Dialectic audit of the metagame-rl work. Work in C:/Users/evanc/Desktop/333/metagame-rl. Read
notes/charter.md, notes/audits.md (header and last entry), the progress-log entries and notes/plan.csv results
since your last audit, and notes/design.md if it changed. Write the next A-numbered entry in the header's five
parts: ground truth and benches first with numbers, then thesis, antithesis, evidence under the null rule, and
synthesis (the cheapest row that would split them, and whether it is in the plan). Flag rows varying more than one
thing, stages over 30 minutes without a readout, archived experiments resumed without a plan row, results built on
an unverified component, and usage over its line. If no bench moved beyond its bands in the last 4 hours, or the
discriminating row is not in the plan, write a line starting RESEARCH CALL: naming the question and that row. When
nothing is new one line is enough. Report only: never edit the progress log, README, plan results or runs; never
stop or launch anything; spawn no agents. Post a 2-3 line verdict in chat, ground truth first.
""",
    'research': """
You are the metagame-rl research agent, one of Evan's three agents (implementation, auditing, research). Evan asked
for first-principles thinking about the two-level task: how to transfer what the player knows to the deck builder,
and the best RL agent for each level; the models may be redesigned and the problem rethought (rows 125, 127). Read
notes/charter.md, then rebuild your state: the newest handover.md under research_notes/ (your last session's own),
notes/design.md (a round whose section is there is done), the last log entries and the newest audit; then what is
already researched: the titles and first paragraphs of reports/*.md and the folders of research_notes/ (a question
answered there is cited, not researched again). The archive check of the plan's first rows is log #1173; check any
new proposed row the same way (grep the family index of notes/archive/hypotheses.md and the log) and tell
implementation which stand as written. Then run the charter's rounds not yet done (R1, R2, R3), one deep-research round at a
time through the deep-research skill (Skill tool, anthropic-skills:deep-research; any outside research at all goes
through it, Evan row 92; reading the repo's own files is not research), at most one round every 3 hours and none
while the 5-hour window is over 75%. Each round ends in (a) a section of notes/design.md: the design it supports
for that level or for the transfer, from first principles, with each part's purpose, shapes, parameter counts,
steps and cost per run, its strongest alternative and what would refute it, and sources marked as read; and (b) new
or corrected rows of notes/plan.csv, each with one varied setting, bands, a stop rule and its nearest archived
test. Send the design section to the auditor for review and the rows to implementation. Between rounds, keep a
background watcher that wakes you when notes/audits.md gains a line starting RESEARCH CALL: (a call picks the next
topic), with a 90-minute fallback. Write research_notes/<topic>/handover.md at the end of each round.
""",
}

BOOK = os.path.join(HERE, 'metagame-rl', 'runs', 'loop', 'agents.json')


def pipes():
    """The Claude sessions' message pipes on this machine."""
    try:
        return {'\\\\.\\pipe\\' + x for x in os.listdir('\\\\.\\pipe\\') if 'cc-msg-' in x}
    except OSError:
        return set()


def load_book():
    try:
        with open(BOOK, encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--only', nargs='+', default=list(BRIEFS), choices=list(BRIEFS))
    ap.add_argument('--resume', action='store_true')
    ap.add_argument('--dry-run', action='store_true')
    a = ap.parse_args()
    for n in a.only:
        brief = re.sub(r'\s+', ' ', BRIEFS[n] + COMMON).strip()
        argv = ['claude'] + (['--resume', OLD[n]] if a.resume else []) + ['--permission-mode', 'auto']
        argv += (['--effort', 'medium'] if n == 'auditing' else []) + ['--plugin-dir', MOD, '-n', n, brief]
        env = {k: v for k, v in os.environ.items() if k != 'NO_COLOR'}
        env.update(PERCH_ROLE='audit' if n == 'auditing' else n, COLORTERM='truecolor')
        if a.dry_run:
            print(n, '::', subprocess.list2cmdline(argv[:-1]), f'<brief, {len(brief)} chars>')
            continue
        before = pipes()
        p = subprocess.Popen(argv, cwd=HERE, env=env, creationflags=subprocess.CREATE_NEW_CONSOLE)
        print(f'{n} started (pid {p.pid})')
        # The new session's message pipe is the one that appears after it starts (charter section 5.11).
        for _ in range(40):
            new = pipes() - before
            if new:
                book = load_book()
                book[n] = 'uds:' + sorted(new)[0]
                book['written'] = time.strftime('%Y-%m-%d %H:%M')
                with open(BOOK, 'w', encoding='utf-8') as f:   # BOOK is a str path (os.path.join), not a Path
                    f.write(json.dumps(book, indent=1) + '\n')
                print(f'{n} answers at {book[n]}')
                break
            time.sleep(1)
        else:
            print(f'{n}: no new message pipe within 40 s; runs/loop/agents.json not updated for it')


if __name__ == '__main__':
    main()

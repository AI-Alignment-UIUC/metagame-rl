# Research agent: session handover (2026-12-03 11:10 CT, PC; updated 12-04 10:36 CT)

Read `notes/charter.md` first, then `runs/loop/state.md`, then this. The 11-29 session handover (R2's topic before
R2 ran) is in `research_notes/R2 level D deck search/session-handover-2026-11-29.md`.

## Rounds

| Round | State | Where |
|---|---|---|
| R1, level P | done 11-29 | `reports/R1 level P search and learning.md`; design §P |
| R2, level D | done 11-30 (plus a second pass, body moves and populations) | `reports/R2 ...`; design §D, D.10-D.11 |
| R3, transfer | done 11-30 | `reports/R3 transfer value to deck builder.md`; design §T |
| R4, spec | only if new sources on 2000 round pace turn up; none have | `reports/2000 game pace sources.md` |

No deep-research round is in flight and no subagent is running.

## State at 11:10 CT 12-03

- Evan's go at about 11:03 (requests row 138) ended the 12-02 22:01 pause. The interleave (`runs/P7b/interleave.py`,
  pid 17612) relaunched V-free (P17) at 11:04:19 from 224,759 games; D8n, then P7b on the probe leaf, follow by RAM.
- No open RESEARCH CALL. A231's is "none beyond the plan". The D8k call at the end of `notes/audits.md` (line 2734,
  after A231) is A223's call, displaced from its section; research answered it at #1358 on 12-01. Don't answer it again.
- No new proposed row, so no archive check is due. P19 is approved; P8 and P9 wait on P7b.
- Usage 11:05 CT: 5-hour 4% (resets 13:30), week 23% with 30.4% of the week gone.

## 12:33 CT: A233's RESEARCH CALL answered (log #1453)

- Row P20 (proposed, priority 1): arm A continued to 474,000 lineage games. At matched games the two recipes never
  differed (design §P 12-03 note); C49-sd's lineage is 164,450 games by 199, counted from W2's and C49-sd's logs.
- P17's band now reads V-free's lead after subtracting 5 × the head-to-head gap (0.5 card per 0.1).
- Messages sent at 12:33 to the auditor (review P20, the design note and the displaced D8k call) and to implementation
  (the adjusted-lead line in P17's reader before the 393,000 readout).

## 15:00 CT: P17 read (log #1460, #1465)

- V-free's verdict at 14:57: between (raw +2.32 R-pool; adjusted +1.31 against +1.35). Research's read: deck-outs carry
  about 0.64 of the lead (scratchpad `dout_read.py`, checksum b706dfbe9ea6). Written before the verdict (#1460): P20 runs
  before P19; on between, no `runs/P19/RESEARCH-GO` until P20 reads.
- Lead for after P20 (not a row): reading the decklist (C49-sd's cross-attention) may carry what random practice decks
  can't teach pilot-v2's recipe (design §P, the 15:00 note).

## Research's next reads, in order

1. D8n's result (`runs/D8n/result.txt`): the searched probe-leaf judge's pricing of the lists.
2. P7b's stage readouts: the A150 buffer numbers beside P3-width's (17%, 4e-7, 96%), the stage-1 stop rules, the
   count band.
3. V-free's verdict at the 393,000-474,000 window (P17's band_null; margin 0.0848 for "weaker", #1439-#1440). On
   R-pool, P19 runs next.

## 10:36 CT 12-04: relaunched (PC)

- The PC restarted about 19:09 12-03 (#1478). Evan's go at 10:33 (requests row 140) removed the pause; the interleave
  (pid 11776) relaunched P7b (chain pid 29072) at 10:34:40. Queue in the P slot: P7b's two count benches and band,
  then P7e (minutes, no training), P20 (about 3 h), P19.
- A234's call (where P7b's spread lives) was answered by P7e (#1474-#1476). A235 (10:40) has no call. No proposed
  row lacks a verdict, so no archive check is due. Usage at 10:35: 5-hour 5%, week 36% (line 40.9%).
- Next reads: P7b's count band beside P7e's on/off-search split (A234), then P20 against V-re's window.

## Watcher

`watch.sh` in this session's scratchpad wakes the session on a new line starting `RESEARCH CALL` in
`notes/audits.md`, on a content change of `runs/{P7b,P7e,P20,P19}/result.txt` (empty files ignored), or after 90
minutes. It dies with the session: a new session re-arms it.

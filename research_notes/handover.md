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

## 10:40-10:49 CT 12-04 (by the clock): Evan's row 141, the game is untimed (log #1484)

- Charter §2 Spec row and §4 T4 rewritten: untimed, ending by deck-out; a training cap is a truncation the learner
  bootstraps through (default taken, open to veto); fact 12's bias leaves with the round rule. §1 untouched.
- P20 dropped (#1483). V7 (untimed count bench on C49-sd, A150, V-re, V-free; about 80 min) approved with three
  changes (A235 note 10:51), carried in (#1486), and T4 gained the auditor's two cap conditions. Implementation builds it.
- The 12-03 19:08 stop was a user logoff, not a machine restart (#1479 corrects #1478).
- P7b ended between, with counts within about a card of A150 (#1481). P7e put the spread on every searched decision
  (#1482). Both are old-clock mechanism studies.
- After V7: pick level P's base pilot on the untimed game, since none on file trained on it. Rewrite or drop P19
  (it pays deck-out wins 0). Decide whether P20's A1 question returns untimed.
- Correction owed in my next log entry: #1484's "10:50-11:10 CT" was estimated; by the clock it was 10:40-10:49.
  Take every time from `date`.

## 11:40-11:46 CT 12-04: V7 read, P21 and P22 proposed (log #1489)

- V7 (#1488): between, no claim. Untimed raises every pilot's E by about a card (8 of 8 seed differences positive). Human-free
  pilots' games are deck-out games (59-75%); V-re's end by Prizes (59%). Untimed costs about 1.3 times the decisions: no cap.
- V-re is a diagnosis (practice on the lists' card names), never a base. The human-free base is V-free (+6.31).
- Pilot-v2's recipe paid the decking side 0 and the decked side -1 (`env/game.js:172`). V-free's practice games rarely
  deck out (0.033-0.053), V-re's often (0.106-0.208).
- P21 (payoff 1 against 0) and P22 (loop decks against random, at payoff 1) form one three-arm run from V-free, about
  160 min. P21 approved, P22 approved with an offline gate (11:46). P19 stays gated until they read.
- 11:48: P23 proposed for the auditor's call (eval only): are V-free's extra deck-outs over-drawing (thin-deck thinning
  plays) or attrition? Order, taken by default: P22's gate, P23, then the run (#1490).
- 11:49: P23 approved, bands now restraint per decision (a) and exposure (b); P21 says U1 is the human-free base
  (V-free trained under --deckout-win 0, #51), never U0 (#1492). P22's gate passed, 0.0859 against 0.0430 (#1491).
- 12:04: P23 between (#1493). Research's read (#1494): V-free's extra deck-outs are mostly over-drawing (74-79% carry a
  thin-deck thinning play; they end 7-8 game turns earlier than V-re's); A150 keeps attrition open. I asked implementation for
  P23's (a) and (b) as beside lines in the P21/P22 run's final readout.
- 12:06: my RAM estimate for the three arms (7.5 GB, scaled by workers) fed a RAM incident (#1495): each arm holds
  4.6-5.0 GB whatever its workers. Corrected in P21/P22 (#1496). Write only measured footprints in rows.
- The P21/P22 chain (pid 48456, from 12:05:29) trains U1, U0 and L1 in turns, 16 iterations an arm a stage, about 2.6 h.
  P23's (a) and (b) for each arm run after it ends.
- 12:42: P24 proposed for A236's call (#1497). At V-free's thin-deck thinning decisions it compares the thinning and
  holding options on 8 shared re-deals: Q (Monte Carlo under its own play) and V (its value). R-tie means consistent
  restraint must be trained; R-value-knows means search fixes it (T1); R-value-blind means a training/target fix.
- 12:44: P24 approved with three changes, carried in (#1498): Q_train (deck-out win 0, V-free's training payoff)
  beside Q and an R-own-payoff reading; split-half ceiling at 0.70 or more for R-value-blind; SEs by game.
- 12:59: P21/P22 stage 1 (interim, #1500): U1-U0 -0.33 (SE 0.38), L1-U1 -0.59 (SE 0.38); the bench deck-out share
  falls 0.099 under U1 (the R-manage direction) and 0.066 more under L1. V-free's practice games end 82% by no-pokemon
  (bench-out), as C49-sd's did at 64-65% (the V3 entry of 11-29): known, not new. Nothing to add before stage 3.
- 13:25: Evan's row 144 (A150 held Computer Search in his game; implementation, representation or exploration?) became
  P25 (plumbing to the loss, incl. whether in-Trainer picks are trained), P26 (identity swap), P27 (value's one-step
  preference by card) and P28 (Computer Search with good picks against the bot's) (#1501). All with the auditor, ahead of
  P24. The key prior is C195 (#981, CS hold right by the pilot's own picks, -0.059), and P28 tests those picks.
- 13:27: P25 approved; P26-P28 approved with one change each, carried in (#1503): P26 bands on the within-state SD
  (blind under 0.25 nat, reads over 1.0); P27 reuses P7d's code with V-free beside (fourth cause: A150's clocked
  training); P28's selection re-deals disjoint from its evaluation ones. They run when P21/P22 ends (#1502).
- 13:49: P25 R-impl-clean (runs/P25/result.txt, checksum 3ce54266b207): 0 failures over about 96k Trainer-legal and 19k
  prompt decisions; in-Trainer picks trained at their game rate (13.24%). Gaps: 'Choose pokemon' prompts count-checked,
  not flag-checked; card table differs on Omanyte FO (not a Trainer). Play rates where legal: CS about 3%, Item Finder 0.1%,
  Scoop Up and Lass 0. Cause (i) ruled out; (ii)-(iii) are P26-P28.
- 13:54: P26's pilot (30 states, seed 1 only; no band): within-state log-prob SD across identities median 4.23 nat
  (reads threshold 1.0), value SD 0.012; CS median rank 20 of 42, never best, +0.95 nat over the mean identity. Lead:
  not representation. Full run pending.
- 14:01: P21/P22 stage 2 (interim): U1-U0 +0.79 (SE 0.48), L1-U1 +0.14 (SE 0.43), both sign-flipped from stage 1, so
  E is noise so far (U0 against V-free moved -0.02 to -1.01 between stages). Stable: the spec's payoff cuts the lists'
  bench deck-out share about 0.10 at both stages (0.438 against 0.538). Lead: the ending mix moves, the price doesn't.
- 14:12: P26 R-rep-reads (runs/P26/result.txt, checksum dc6cd88d7e89): within-state SD 4.03 and 4.10 nat. A150 reads
  identity but ranks CS median 21 of 42 (top quarter 4.9%, never best); Bill 7th (top quarter 67%), PlusPower 23rd.
  V-free beside: 1.00 nat. Evan's causes (i) and (ii) are ruled out for A150; (iii) is P27/P28, with the clock cause beside.
- 15:16: P21 R-none, P22 R-no-practice (seed set 1; #1508). U1 is the human-free base. The payoff cut the lists' bench
  deck-outs at all 3 stages (-0.099, -0.100, -0.079) without moving E; L1's practice ran out of cards twice as often, but
  its bench deck-outs rose. P19 stays gated until P24, P27 and P28 read (taken by default).
- 15:22: heads to head (#1510): U1 beat U0 0.6306 (wins 0.709 of deck-out games, 0.600 of Prize games); L1 against U1
  0.4743 (Prizes 0.557, deck-out 0.393). The payoff teaches the deck-out race, the loop's decks teach Prizes, and a 0.13
  strength gain left E unchanged. Tally rule: a win when `winner == iSeat` (rl/p21_bench.py).
- 15:26: P27 R-critic-prefers (#1511): A150's one-step value picks a Trainer as best in 51% of Trainer-legal decisions;
  the policy gives it a median 0.002 (under 0.10 in 76-78%). The gap is on PlusPower (best 20%, mass 0.05), Item Finder,
  Lass and Gust; for Computer Search the value mostly agrees to hold (best about 9%, mean gain -0.03). V-free zeroes far
  less (median 0.15). P27 can't split the clock (fourth cause) from the recipe's lower entropy. README block #1504-#1511
  closed.
- 15:32: P28 R-cs-held-rightly (#1513, #1514): CS costs about 3 points of win rate under A150's own play, with its own picks
  or the value's (D_v - D_b about 0). Row 144 answered and sent to the coordinator. The lever is the follow-up play (tempo
  cards zeroed), not CS. Not proposed: CS under a searched follow-up (C195 Amendment 1), about 1-2 h at the plausible effect
  size; left for the auditor.
- 15:44: P24 Step 1 R-hold-pays, Step 2 between (#1516, #1517): holding pays about 3 points, and V-free's value leans right but
  weakly (agreement 0.64-0.67, corr 0.10). P23 on the P21 arms (#1515): U1 thins more than U0 but reaches a thin deck less.
- 15:45: D8o proposed (#1517): U1 searched (P27's search) against U1 greedy, untimed, on D8n's bench (4 lists at -4, 0, +4, +8),
  deal seed 9701 first. T1 on the spec's game. With the auditor; implementation builds meanwhile. P19 gated until it reads.
- 15:46: D8o approved with one change, carried in (#1518): E fitted per arm (quadratic, peak clamped to -4..+8), E_S - E_G
  paired; R-search-moves added (E_S below E_G by 2 SE + 0.56 though +4 minus 0 stays above 0); S against G head to head beside.
- 16:33: D8o interim (S at 0, +4, -4): searched U1 still wants more Energy (S +4 minus 0 +0.0815; -4 minus 0 -0.1155),
  though search halves restraint (0.036 against 0.080) and games run longer (51.5 against 42.6 turns). Leans R-search-high.
- 16:41: P29 proposed for A237's call (#1520): knockouts available (any first move, greedy to the end of turn, takes a
  Prize, in hindsight) against taken, lists' level-0 turns, G at seeds 9701 and 9702, S at 9701. R-declines (conversion
  under 0.70) against R-ko-rare (availability under 0.20). With the auditor. README block #1512-#1519 closed.
- 16:42: P29 approved with two changes, carried in (#1521): known against draw-dependent knockout lines, bands on known
  ones; R-declines = known conversion under 0.70 and at least 1.0 declined known knockout per deck-out game; R-ko-rare =
  known-available turns per deck-out game fewer than the Prizes those games still needed.
- 16:44: D8o R-search-high, seed 9701 (#1522): E_S +6.51 against E_G +7.33 (-0.82, SE 1.05). T1 fails on the spec's game
  at U1; the lever is the value's data or target. P19 and any value-target design (a design note first, section 5.8)
  wait for P29.
- 17:03: P29 R-declines at both G seeds: known conversion 0.676 and 0.687; 1.58 and 1.61 declined known knockouts per
  deck-out game, with about 2.9 Prizes still needed; known-available 4.4-4.6 per deck-out game (so not R-ko-rare). At +4:
  availability up (0.235), conversion down (0.653). S (live, seed 9701) pending: it splits value from policy.
  Working hypothesis for the next row: V-free/U1's practice ends 82% by bench-out, so its value never learned the Prize
  race (A4). L1's loop-deck practice taught Prize play (P22: 0.557 of Prize games) but not the price at 26k games.
- 17:19: P29's S arm: known conversion 0.574 against G's 0.676, 3.29 declined per deck-out game, first knockout taken at turn
  19.5 against 16.0; D8o head to head S beat G 0.7567 (#1523). Read (#1525): a stall equilibrium. U1's value prefers long
  games; strength means stalling better; long games price Energy high.
- 17:20: P30 proposed (#1525): U0 (paid 0) searched against S-U1 at level 0, seed 9701. R-payoff-stalls (U0 converts more
  by more than 0.10) against R-stall-anyway (within 0.05). With the auditor.
- After P30: a design note in notes/design.md on what makes stalling lose for a human-free learner (level D's racing decks
  as practice, the co-evolving seats of D.10), before any training row. P19 gated until then.
- 17:21: P30 approved as written (A237 note). The auditor's rival: declining may be right against stallers (S declines more
  and wins more). If P30 reads R-payoff-stalls, write a paired take-versus-decline row on S-U1's declined known knockouts
  (P24's line code) before any racing-practice row. V-re searched against S-U0 is the pool contrast for R-stall-anyway.
- 17:38: P30 between (#1526): searched U0 converts 0.434 against S-U1's 0.574, so the payoff does not cause declining (it
  helps). S-V-re beside still to print. P31 proposed (17:39): take against decline at greedy U1's declined known knockouts,
  500 per seed, P24's line code. R-take-pays means the value misprices (lever: practice); R-decline-pays means the stall is
  the population's equilibrium (lever: racing opponents).
- 17:39: P31 approved with one change, carried in (#1527): S's choice recorded at each sampled state, and the bands also
  read on the subset where S declines (the rival's reading). The continuation stays greedy U1. README block #1520-#1527
  closed.
- 17:50: P30 final (#1528, checksum 281a4a0177bf; P31's citation corrected). S-V-re converts 0.641 against S-U0's 0.434,
  so the lists' pool teaches knockout-taking. But S-V-re ends 0.734 by deck-out (greedy V7: 0.236). Flag (#1529): the
  one-step search, with its leaf after the opponent's reply, may itself lengthen games. A horizon split (leaf at the end of
  own turn, or two-turn) of P29's S arm is about 15 min. I asked the auditor where it belongs.
- 17:52: the auditor's call: P31 first with a tag (the end-of-own-turn leaf's searched choice), then the horizon row.
  D8o h2h read (#1530): S against G ends 0.562 by deck-out (greedy-greedy 0.475) and S wins 0.877 of those, so the searched
  side drives the stall and it pays against greedy. P32 proposed: U1 searched with the end-of-own-turn leaf (valid for U1
  only, zero-sum untimed), level 0, against S-U1. R-horizon against R-value-declines.
- 17:54: correction (#1532). The searches (D8o, P27, P29, P30) score minus the opponent's value at the end of the own turn
  (env/agents.js:404-456), not the value at the own next decision as my rows said. P32 dropped, P31's tag withdrawn. Clean:
  U1 (zero-sum). Biased toward stalling: U0, V-free, V-re (deck-out win paid 0), and A150 (round rule). P30 reads greedy
  (-0.036). Quote a search's leaf from env/agents.js with line numbers in any future row.
- 17:58: P31 (#1533, #1534): R-take-pays on greedy declines (+0.066, +0.043; value blind, D_V about 0); a tie where search
  also declines. So search corrects the costly declines, and the searched player's price comes from the long game it wins.
- 17:59: D8p proposed (#1534): horizon-2 search on U1 (the leaf reads its own value, valid under any payoff), half of D8o's
  deals, -4, 0, +4, about 55 min; maxSteps raised. R-depth-near against R-depth-high. With the auditor.
- If R-depth-high: write the design note (notes/design.md) on escaping the stall equilibrium (racing opponents and practice,
  the co-evolving seats of D.10) before any training row.
- Usage 17:58: 5-hour 29%, week 45% at its line. Thin turns.
- 18:00: D8p approved with two changes, carried in (#1535): levels 0 and +4 at full deals with the band on H2 minus H1
  paired by deal; -4 at half beside; maxSteps 150 for H2 only; R-depth-high reads "not within two turns". About 80 min.
  README block #1528-#1535 closed.
- 18:18: D8p interim, H2 level 0 (368 games): conversion 0.598, first knockout turn 20.6, 52.4 turns, deck-out 0.402,
  all about H1's. Depth doesn't speed closing. 0 capped lines. The price band needs +4.
- 19:56: D8p between (#1538): H2 +4 minus 0 +0.0272 against H1 +0.0815, paired -0.036 (2 SE 0.078); -4 and E pending.
- 19:58: design §E written (notes/design.md): the stall equilibrium is archive S24/H03 met again on the untimed game. A1/A4
  against A2. E-a, a racing exploiter (U1 copy fine-tuned to beat frozen U1 on drafted decks), then E-b, the seats. E-c: the
  clock fork to Evan via the coordinator, default untimed. With the auditor; no plan row until cleared.
- 20:00: §E cleared for E-a with three changes and S2 first (#1539): A2 as a trend (price against strength across G, H1, H2);
  E-a judged on V7's bench, with which pool decks it wins with; asymmetric refutation. S2 proposed: V-re against U1, greedy,
  untimed, lists' mirrors and P22's pool, about 10 min.
- 20:01: S2 approved with one change, carried in: R-racer-wins also needs V-re not below 0.5 on P22's pool (neutral ground),
  mostly by Prizes; mirrors-only reads "familiarity". Log entry owed for this change (fold into S2's read).
- 20:02: D8p final band R-depth-high (#1540; +0.0476, 2 SE 0.0456). #1538's "between" came from a partial +4 stage, now
  corrected. Log a band only after its stage's end line. Strength trend (+4 contrast): G +0.0645, H1 +0.0815, H2 +0.0476,
  so A2 doesn't gain.
- 20:19: D8p ended (#1542). E (clamped to +4, D8p's own grid): H2 +2.21, H1 +3.25, G +2.95; H2 - H1 -1.05 (SE 1.25). The
  price doesn't rise with strength, so A2 gets no support.
- 20:30: S2 "familiarity" (#1543, #1544): V-re beats U1 on the lists' mirrors 0.75/0.79 (mostly by Prizes, and most deck-out
  games too), and U1 beats V-re on P22's pool (V-re 0.31/0.34; short bench-out games). Read: A4 (the judge prices what it
  can't play), against A2 on the lists' decks. I recommended E-b (the seats, D.10) over E-a to the auditor; the default if no
  call is to write E-b's design detail in §E next. README block #1536-#1543 closed. Usage 20:31: week 47% (line 46.3%), so
  thin turns.
- 20:32-20:37: E-a dropped; E-b's ceiling is V-re's +4.58 (familiarity worth about 1.73 cards). D8q proposed and approved
  with one change (#1545): V-re at H2 against V-re greedy on D8p's bench, -4 at half deals, bands on fitted E (near: E_H2 below
  E_G by 2 SE + 0.56 with its interval reaching +2). §E.3c written (E-b in full: U1's 3,236,354 parameters, 8 seats, practice
  file of seats plus ancestors with 0.25 on U1's own pool, start spread over Energy 10-24, first row U1-S against U1-C over
  4 pairs). Its build waits for D8q. The archive against it: S28, #1120.
- 20:36: §E.3c's three changes carried in (#1546): seat start 9-33 from the generator (511 decks, p5 9, median 21, p95 33),
  so seats at 9, 12, 16, 19, 23, 26, 30, 33; asymmetric reading; about 48 min a cycle. D10 proposed: the D-only pilot under
  frozen U1, one or two cycles; R-drift-spread against R-drift-heavy (D9b's prior). Order: D8q, then D10, then E-b's first row.
- 20:37: D10 approved with one change (#1548): sign counts across the 8 seats (heavy if 7 or more of 8 up in basic Energy, or
  the low seats past 20, or Trainers down more than 4 in 6 or more of 8); stop after cycle 1 if heavy.
- 20:40: the auditor's conditional RESEARCH CALL (audits.md line 3255): if D8q reads high, write the deck-out-margin row before
  E-b's build. Under searched V-re, by level: the lists' deck-out share and the Energy copy's win rate in deck-out games.
- 22:32: D8q between (#1551, #1552): E (clamped) H2-V +2.00 against G-V +2.09, paired -0.09 (SE 1.01). The conditional
  deck-out-margin row isn't triggered (it was for a high reading). Read: the remaining untimed gap is the game's length (D8l
  near at the clock; D8i's price rises with T). Sent to the coordinator for Evan's fork (22:52), default untimed.
- watch2.sh was broken ("0 0" from grep -c plus the fallback); D8q's band was seen 18 min late. watch3.sh (tested) replaces it.
- 12-05 00:22: D10 after cycle 1 (interim): R-drift-spread by its band. All 8 seats applied 4 swaps, every one Trainer out and
  Basic Pokémon in (Lickitung, Tauros, Kangaskhan, Snorlax and others), so P +4, T -4, basic Energy +0 everywhere. The random
  starts are Pokémon-starved (1-8). Not D9b's Energy-for-Trainers pattern; T -4 moves the seats above 28 toward the lists.
  Games got longer (33-47 turns against 15-26). Cycle 1 cost 480,080 games, 64 min. Cycle 2 is running; the read comes after it.
  The watcher had missed the band line (prefix "after cycle 1:"), so the pattern is fixed.
- 00:41: the auditor's call (audits.md line 3290): cycle 1's band is vacuous on Energy; read cycle 2's. If cycle 2 also moves
  no Energy, write a third cycle before E-b's coupling. Usage: week 49% against a line of 48.6%; thin turns.
- 02:04: D10 done (#1555, #1556). Band: no claim (Trainers -7 to -12 in all seats, all swaps to Pokémon; Energy +2 in the 2
  lowest seats only). Matrix: c0 the low-Energy seat led (0.717); c2 the order follows basic Energy (Spearman about 0.95),
  seat 7 (15/9/36) at 0.729. U1's Energy preference is intact, and E-b coupled would centre on Energy-heavy seats. Offered the
  auditor (a) a third cycle (about 100 min), (b) replaying the c2 matrix at the round's cut (about 15 min, evidence for Evan's
  fork), (c) E-b with a counterweight design. Recommended (b) then (a); default (b) if no call.
- 02:06: the auditor's call: neither (a) nor (b). Its decomposition of D10's matrix: Prizes 0.60, deck-out 0.09, leaders winning by
  Prizes, so Energy buys attacks among these decks and it isn't a stall (my "walls" read overreached). T4 proposed (#1557): E-b's
  first row, seats from D10's c2 decks (4 by default: 0, 2, 5, 7), U1-S against U1-C, readouts at pairs 2 and 4, banded against
  +4.58, relative drift stop. I asked whether its "or" stall trigger was meant as "and".
- 02:08: T4 approved with two changes and renamed E-b1 (A239 note): a cheap readout every stage (D cycles in 25-min stages), a
  futility stop at pair 2 (U1-S minus U1-C at or above 0 stops, reads between); "and" confirmed. Implementation builds it.
  Log entry owed: the rename and changes, with E-b1's first readout.
- 02:10: free RAM 3.4 GB of 31.4 (Evan's Chrome 10.6 GB, Brave 2.3, Claude 2.6; nothing of ours running). Claude Code reaped
  my watcher (watch5.sh) for low memory. Not restarted, per its note. E-b1 waits for loop.py's RAM check; told implementation.
- Next: E-b1's stage readouts (the drift check each stage, E at pairs 2 and 4), once RAM allows; re-arm watch5.sh when asked
  or when memory recovers; then P24 (built, queued behind P21/P22, #1499), then P21 and P22's stage readouts (L1 minus U1 on E, then restraint).
  The watcher covers P19, P21, P22 and P24-P28.

## 12-05 10:34 CT (by the clock): new session, PC

- R1-R3 done; no RESEARCH CALL open (A239's two calls are answered: D8q read, D10 read, E-b1 written). No proposed row lacks
  a verdict, so no archive check is due. P8 and P9 (old-clock, P7-dependent) are stale candidates to drop.
- Usage at 02:12 CT: week 51% against a line of 54.0% (98.6 of 168 h × 92%); the 5-hour reading is stale (reset 06:37 passed).
- E-b1 stage D, pair 1 (run.log, as printed): seat 0 9/37/14 -> 10/34/16 (T -3, basic +1); seat 1 13/26/21 -> 15/24/21 (T -2).
  Trainers keep draining as in D10. The readout's label "after level-D cycle 2 (pair 0)" at 10:30:59 is mid-cycle (cosmetic).
- Timing (estimate): a D seat costs about 12.5 min (60k games), a cycle about 50 min; P21's recipe ran about 1.1 min an
  iteration, so 96 iterations a pair about 105 min. Pair about 155 min, so the pair-2 futility readout about 15:45 CT, pair 4
  about 21:00 CT, not the row's 5 hours. Confirm on the first U1-S half (about 11:25), then log the correction.

- 10:45: P33 proposed (#1559), Evan's rows 147-148 via the coordinator 333-c7: forced Trainer plays under A150's own play,
  sample A (before the attack; Bill first) and B (search-named situations; Scoop Up first), split by ending. Sent to the auditor
  (with the E-b1 timing estimate) and answered the coordinator. Next: carry in the auditor's changes, if any.

- 10:45-11:03 (by the clock):
  - P33 approved (A240 note, carried in).
  - S3 proposed, approved and run by implementation at 10:52: U1 between. Research's read is #1563, and the auditor says say
    "overlapping", not "the same +4". Training rows print S3's split beside E; implementation runs it on E-b1's pair-2 and
    pair-4 benches.
  - Design §M (Evan's row 149) written, with M.10 (QV, addendum 2). M0 approved; M1 approved with A240 notes 3 and 4 carried in.
  - Evan's row 150 (a longer run with proper exploration): the coordinator runs the deep-research round in its session. Research
    writes the long-run row from that report and picks no method before it lands; M1 waits behind it.
  - Log: my #1559 and #1561 were erased by a third writer that restored older copies twice (10:44-10:47 and 10:55-11:00).
    Implementation, the auditor and the coordinator each say they only appended or never wrote it; the cause is unexplained.
    I've stopped investigating; commits are the safeguard. Re-recorded as #1564 and #1565, and
    everything is committed in 09001d8. Append with bash `>>` after checking the last number in the same step.
  - P33 running since 11:05:39 CT (pid 23232, check 20 of 20). B is stratified on the search's pick, weighted by 1/inclusion.
  - Usage: week 51% at 02:12 (line 54%); no subagents spawned this session.

- 11:10-11:13: the coordinator's exploration report landed (`reports/Exploration for card game self play.md`), and I've read it.
  - L1 (an entropy floor under PPO) and L2 (§M's steering against the head trained, not steering) proposed from V-free at iteration
    24, 16 stages and 2 seeds each, sent to the auditor (#1567).
  - M1 is now priority 2.
  - 11:13-11:15: the auditor (A240 note 6) changed L1 and L2. The human-free line may never collapse (P27: V-free's final 0.15).
    L0, an eval-only premise check on U1 and V-free at 24, 49, 74 and the final, now gates both (#1568). That answers A240 note 6's
    RESEARCH CALL (audits.md line 3404). On R-alive, tell Evan exploration is not where this line is stuck, and rewrite L2 from U1
    or merge it with M1.
  - 11:16: L0 approved (A240 note 7), with changes carried in. Order: U1, V-free's final, then 24, 49, 74. If only U1 collapses,
    L1 and L2 start from U1's start (V-free at 474,000 games, iteration 297 per P21's record; the auditor wrote 299).
  - Next: L0's result, P33's band, M0's band; log the L0 order change in the next entry.
  - 11:17: P33 seed 1 interim (`runs/P33/result.txt`, checksum cf27b288bf00).
    - A: reweighted -0.0504 (SE 0.0091). Every card at or below 0 except PlusPower 0.000; Bill -0.054 (SE 0.017); Oak -0.200;
      Scoop Up -0.107. The loss is larger in Prize-ended re-deals (-0.113) than in deck-out ones (-0.034).
    - B: +0.0271 (SE 0.0189); Scoop Up +0.027 (SE 0.020, 83 units); D_V sign agreement 0.41.
    - Read after seed 2's band: held rightly at the moments A150 declines; the search-named situations lean positive but sit
      inside noise so far.
  - 11:24: P33 band A is R-held-rightly at both seeds (s2 reweighted -0.0293, SE 0.0101); Bill between. B's s1 grew to 269
    units and reads reweighted -0.0021 (SE 0.0138): the 11:17 figure of +0.027 was an interim count of 199. B waits for s2.
  - 11:29: P33 final. A R-held-rightly (Bill between); B between (Scoop Up +0.020 at both seeds, inside noise). The value does not
    know which forced plays win. Research's read is #1571, and the answer for rows 147-148 went to the coordinator.
  - Implementation: #1569 (P33 relaunched at GPU headroom; M0 and L0 built and queued), #1570 (M1's B0 PASS).
  - Next: M0's and L0's bands.
- 12:35-12:42 (by the clock): Evan's row 151 (the fixed-deck player first; deck-level rows wait).
  - Design §F (line 1508) and rows F0, F1, F1w, F2. Bench: Andrew Marshall's Haymaker mirror. Checks: E_self, a Trainer-mask
    ablation, P33's forced plays both ways (A′ new), T-bot and SimpleBot, endings and play shares, selectivity and M0's contrasts.
  - Auditor (A240 note 8): F0 approved; F1 and F2 approved with two changes, carried in. F1w (U1 warm-started on the mirror) is the
    auditor's lead, priority 2, gated on F0 R-general-fails.
  - Reads: B1 failed on one iteration (#1573); research ruled it underpowered (§M.11: 10x data, a ridge bar, r ≥ 0.2 with check 3's
    measured D, else the hybrid). M0 between (Scoop Up policy-blind in both, #1574). L0 between: no clear collapse; L1 and L2 held
    (#1575, #1578). The answers to rows 149-151 went to the coordinator.
  - Log entries this stretch: #1577 (§F), #1578 (reads), #1579 (§F review). Every time is from `date`; I wrote estimated times twice
    and corrected them.
  - Next: F0's band (the watcher wakes on F0, F1, F1w and F2 band lines and on F1w's audit).
  - 12:44: §M.11's gate re-powered (A240 note 9: head minus ridge paired; r / sqrt(D's reliability) ≥ 0.3), and F1w approved (#1580).
    Watch out: Python on Windows writes CRLF unless `newline="\n"` is given or the file is written as bytes. Two files slipped and were
    fixed.
  - 12:45: the auditor's RESEARCH CALL (practice pool against learner) answered by S4 (#1581, no games): the training games end by
    bench-out about 80% and by Prizes about 14%, flat from iteration 25; the Prize share does not track L0's mass. The case for F1's
    mirror. Only one watcher should run: two ran in parallel from 12:00 to 12:44 by mistake.
  - 12:46: S4 approved after the fact (A241 note). F1 prints its stage-1 ending mix beside S4's 0.13. Process rule (the auditor's):
    put a row in for its verdict before reading, even with no games.

## Watcher

`watch.sh` in the 12-05 session's scratchpad (restarted 11:12 CT; it also wakes on L1 or L2's audit cell): a new `RESEARCH CALL`; an E-b1 STOP / end / lists'-E /
band line; a band line in `runs/{S3,P33,M0}/result.txt`; a new folder or report under `research_notes/` or `reports/` (the
exploration report); or 90 minutes. Earlier watchers this session (10:35, 10:44): a new `RESEARCH CALL` line, P33's audit cell written,
an E-b1 STOP / end / lists'-E / band line in `runs/Eb1/launch.log`, or 90 minutes. Earlier: `watch3.sh` in its session's scratchpad (22:52 CT) wakes the session on a new line starting `RESEARCH CALL` in
`notes/audits.md`, on a D10 band or STOP line that is read (not "not read"), on a change of `runs/P19/result.txt`,
or after 90 minutes. It skips interim readout rewrites. It dies with the session: a new session re-arms it.

## 12-05 21:21 CT (by the clock): new session, PC (relaunched with the three agents)

- `runs/GPU-PAUSE` was gone by 21:21; F0's chain resumed by itself (U1's A at body 5 of 8). E-b1's stage is still suspended; its
  resume was denied to implementation and waits for Evan (#1585).
- R1-R3 done; no RESEARCH CALL open; every proposed row has a verdict. P8 and P9 dropped as superseded (#1586). #1587 corrects
  #1586's V-re E_self quote: pooled +8.00 (`runs/F0/result_eself.txt`), Prize-carried at both seeds.
- Usage 21:21: 5-hour 1% (resets 02:10 12-06), week 57% against a line of 59.9%. No subagents.
- Watcher: `watch.sh` in this session's scratchpad (a new RESEARCH CALL or audit header, F0's band or chain end/STOP, an F1 band
  line, or 90 minutes).
- Next: F0's band; then F1 by its band (F1w only on R-general-fails).
- 22:03: F0 R-general-fails (I ran `rl.f0_read`; result.txt checksum 656ef97d6db9; #1591). Every pilot fails A′ only. Design §F.10 is
  with the auditor (sent 22:02): (iv) on SimpleBot, not T-bot (T-bot decks itself out); A′ at 3 times the coin, banded on turn-ending
  forced moves; E_self grid to +16 (every pilot is censored at +8). Watcher: `watch2.sh` (RESEARCH CALL, audit header, F1/F1w audit
  cell, F1/F1w band line, 90 minutes). Next: carry the auditor's verdict into §F.10 and F1's readout; read F1's stage 1.
- 22:04-22:12: A242's call (armour or race price?) answered by S5 (stored games, `rl/s5_read.py`, between, #1592) and
  S5b (the opponents' removal count set to 0 or 4, approved with two changes, carried in, #1594; implementation builds). §F.10 approved
  with conditions (F1w waits for U1's A′ at 3 times). The auditor's note times run 2-6 minutes ahead of the clock. README is
  implementation's tonight; its stale "Recent (superseded, log #1584-#1589)" paragraph is still there. Watcher: `watch3.sh`.
- 23:42-23:45: F1-P-s2 zeroed every Trainer from scratch by iteration 47 (#1599). S6 proposed (#1600): its kept rollouts, to tell
  a draw trap spread through the moves' shared input, from each Trainer punished on its own, from starvation. Suggested an earlier stop
  for P-s2 to the auditor. S5b approved, not yet built. Usage 23:30: week 59% (line about 61%). Watcher: `watch4.sh`.
  After S6: the training row its band points to (per-move exploration on the mirror, or the practice opponents, or an entropy floor),
  written as one variable against P on F1's bench.
- 23:55-00:00 (12-05 to 12-06): S6 read R-each-punished (#1603 implementation's, #1604 research's, #1605 corrects my Found 3:
  the rare draw plays never turned good in this run). Design §F.11 and row F3 (revival by a search target over every legal move from
  P-s2's stage-2 checkpoint; P7b's clip 5, since clip 1 lifts a move at most 2.7 times) with the auditor (#1606).
- 00:04: Claude Code stopped watcher 7 (`watch7.sh`) for critically low system memory. Per its note it is NOT restarted until
  asked or memory recovers. Until then no background wake: a RESEARCH CALL or the F1/F1w/S5b/F3 bands are read at the next turn.
- 00:52: P-s2 revived its Trainers by stage 4 under plain PPO (all four tests, one seed; E_self +4.84 against U1's +10.57). My S6
  "no samples bring them back" and §F.11's premise were wrong (#1614). F3 set to priority 2. S5b between, confounded (#1611). Next: P-s3
  replication; P-s2 stage 6; the E_self-by-stage curve as the deck-level lead. Watcher still off (memory).
- 00:53: #1616 corrects #1614: no within-pilot support that Trainer use cuts the Energy price (P-s2's curves are flat at every
  stage; the gap from U1 is familiarity-confounded). The auditor now messages RESEARCH CALLs directly while my watcher is down.
- 04:44-04:47: A244's RESEARCH CALL (by message): part 1 = F3 (rebanded); part 2 = S7 (late deck-out drift, logs only; row written
  before reading; waits for the verdict; I write rl/s7_read.py). The auditor truncated plan.csv at 04:43; research restored F2 (git), S5,
  S5b, S6, F3 (own record) via a checked temp file (#1637). Write plan.csv only through a checked temp file.
- 04:49: S7 read R-noise by the letter (G-s2 stage 8 only +0.073 over stage 5), though every arm's trend over stages 4-8 is above 0;
  the price doesn't follow (#1639). Reader fault declared (P-s3 counted at stage 8 with 3 iterations). Lead: late +4 contrasts near +0.05.
  Open for research: none. F3 (A244 part 1) and P-s3's stages 7-8 next. Watcher still off (memory); the auditor messages calls directly.
- 04:50: S7's wording per the auditor (#1640): real, replicated drift, short of the size bar only, not the price. Reader fixed (complete
  stages only). TODO when P-s3 ends: re-run `.venv/Scripts/python -m rl.s7_read` and log the replication read.
- 08:45: A245's call (the price: the game or the skill gap?) answered by row D8r (#1661): W-s2 searched against greedy on the mirror's
  +4 contrast, read only if the search is stronger and plays the six more. With the auditor.
- 08:46: D8r approved with two changes, carried in (#1662). On R-spec, write D8r2 (play-out leaf, level +4, ~30 min) before A2 goes to Evan.
- 09:21: D8r stage 1 valid, leaning R-skill on half deals (z about 2.2; #1673). Asked implementation for stage 1b (other 414 deals, h2h to 400,
  pooled band plus both halves negative). If it holds: the price tracks skill (against A2); lever = F3 side. Then stage 2.
- 09:22: D8r stage 1b queued by implementation (runs/D8r/full: 828 deals at +4, h2h to 400, replication line = deals 0-8 against
  9-17 of each slot, i.e. the first-read half against the fresh half; both negative to count). Launches after F2's G-h-s2 takes its slot.
  Research reads it when it lands (no watcher: implementation or the auditor messages).
- 12:44: D8r R-skill replicated by halves (#1694, #1697). A246's call (does the price keep falling with skill?) answered by row D8s
  (H2 against H1 on D8r's +4 contrast, read only if H2 is stronger; #1699), with the auditor.
- 16:45: A247's call (price tracks play noise?) answered by lean row D8t (#1729): W-s2 greedy against T1 and ε 0.1 on D8r's +4 contrast.
  Usage over its line (71% against 70.5% per the auditor): lean rows, no fan-out.

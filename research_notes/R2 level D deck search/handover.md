# Handover: level D (round R2 not yet run), 2026-11-29, written 22:37 CT

**Update 11-30 12:10 CT.** Round R2's outside reading runs from 12:17 CT with its notes in
`research_notes/R2 body moves and noisy populations/` and its report at `reports/R2 body moves and noisy populations.md`.
It is aimed by what the rows found since: D6 (r 10 prices add up), D2 (the shuffle prices a deck's own cards), T2 (the
value cannot rank cards a deck lacks), P3c and K1 (the lead that the Energy count follows the body, design §D). Its
three angles: moves built from the rules' prerequisites (a card with what it needs to be usable) under noisy fitness;
populations of decks judged by noisy games (games per matchup, ranking, mixtures); and how resource counts follow a
deck's costs.

**State in one line.** The level-D design is in `notes/design.md` §D as a lean pass from the project's own results;
the deep-research round R2 (outside reading) has **not** run, because the week's usage is over its line.

**Do not read §D's presence as "R2 done".** R2's outside reading is still owed, with three Haiku reader angles
(listed in `prethesis.md` §7 in this folder), and so is R3 (transfer). Neither starts while a usage reading is over
the line: 49% of the week at 22:26 CT against about 45-46% (line from 45% at 21:22 CT to 92% at the reset, 12-01
08:00 CT); the file has no 5-hour figure. R1 ran 19:08-19:20 CT, so the 3-hour gap is already met.

**What this session did (log #1197, #1199, #1200, #1202, #1211)**

- Rows written with bands before any read: S0c (read: #1203), D4 (read: #1209, R-uphill-at-home), D5 (waiting, about
  23:10-23:30 CT, loop deck to mirror on the Trainer-only pairs), D6 (proposed; needs the auditor and a small module).
- Corrected: #1173's archive check of P3 (the archive's "one-turn" and "two-turn" search cells had every Trainer play
  in the root; P3 now has a full-width cell and a plain two-turn cell); #1197's per-card estimate (it pooled two
  swaps).
- `notes/design.md`: §P has a paragraph on the archive's search lift coming with a wider root; §D is new.
- D3a and D3b are marked held: rewrite them after D5 and D6 (the builder under test becomes the price-list cycle
  from the loop's own decks; the proposal rule becomes how often each card is tried).

**The design's thesis (§D), and what decides it**

- A builder prices cards; it does not compare decks. Each game carries r random swaps; one regression prices every
  card; moves only at 2 SE with a coupled confirmation. Estimated saving 2.5 to 8 times over coupled singles.
- D5: is D4's +0.056 spread evenly over the block (R-additive) or does it arrive late (R-sets)? R-sets means pair
  terms or block moves.
- D6: the same 40 cards priced at r = 1, 5, 10 on deck 74. R-carry, R-bias or R-no-saving.
- Then row D7 (not written): cycles from the loop's own decks against the loop's field; half of deck 74's certified
  +0.126 within three stages, or the estimator is not the binding fault.

**Update 22:47 CT (log #1213).** The auditor cleared §D for build step 1 (A213 addendum 3); its four changes to D6
and five to §D are applied. D6 is now 24 candidates, r = 1 / 5 / 10 with the same blocks and fit in every arm,
90,000 games an arm a seed, judged by whether the price list rebuilds D4's two certified blocks. Row D6b is new
(the price list at deck 74 at fixed T 20 and T 45: is the taste for Energy the long clock's?); **its bands are
unchecked: put them in the next batched request to the auditor.** §D now says what a cycle resolves (about 1.1
points a swap in one stage over the whole pool) and what the goal costs (a seat 15 to 45 stages; 8 seats 3 to 8
days; estimates).

**Owed by research**

1. Done at 22:45 CT: the auditor's changes to §D and D6 (it asks for one batched request an hour at most).
2. After D5 and D6: write D7, rewrite D3a and D3b, and fix D2 (the shuffle prices when a card is drawn, not whether
   it belongs: the opening hand and the Prizes are the clean buckets; see `prethesis.md` §3).
3. §P needs one line: search cells are not repeatable run to run (implementation, 22:30 CT: 196 of 384 games matched
   on a rerun), so search arms "on the same deals" share only the starting deal (touches P6 and P7's pairing).
4. R2's outside reading, then R3, through the deep-research skill with lean readers, when usage allows. R3's
   centre: the deck as the chance player's policy, so the player's value at draw events is level D's gradient
   (`prethesis.md` §4); AIVAT-style control variates with weak values; drawn-against-not-drawn card statistics and
   their biases; co-design work that ranks designs with a shared controller's value.

**Messaging.** Names do not resolve; pipes at 22:37 CT (they change at a window restart): auditing
`uds:\\.\pipe\LOCAL\cc-msg-cb738fb01d4cfae3c7edd96427016578`, implementation
`uds:\\.\pipe\LOCAL\cc-msg-e65e0ccc0edd0a02dde6a6c39abce0a1`; this session's own is in the environment variable
`CLAUDE_CODE_MESSAGING_SOCKET`.

**Tools left in the scratchpad (session-only, rebuild if gone).** Small scripts that append plan rows with correct
quoting, change single cells of `notes/plan.csv` without touching other lines, and append a log entry with its
number taken in the same step. The plan parses at 32 rows, 16 columns.

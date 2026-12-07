# Handover: round R3, transfer (2026-11-30, 09:07-09:17 CT)

**Question.** How should what the player knows (its value, its encoder) reach the deck builder, so deck decisions
need fewer games without being biased?

**Where things are**

- Report: `reports/R3 transfer value to deck builder.md` (3 Haiku readers, a Sonnet writer; the notes are in this
  folder). Usage before the round: 54% of the week at 09:08 CT, under its line (about 60%); no 5-hour figure.
- Design: `notes/design.md` §T, for the auditor's review. Nothing is built.
- Plan rows rewritten on it: T1 (priority 2: the shuffle as a centred covariate, and the frozen value's chance
  corrections, against the raw result in D6's price fit at equal compute) and T2 (priority 1: does the value's
  draw-advantage rank the cards a deck lacks like D6's in-prices). Both have "change: waits for R3" in their audit
  cells from A214; they need a new verdict.

**What the round found**

1. AIVAT-style corrections are unbiased for any value (read): a weak value costs variance, never bias. Poker cuts:
   69-75% with the players' action terms, 18-34% from chance alone (MIVAT), 99.9% only with exact values. A greedy
   player has no action randomness, so here only the chance terms count; with greedy on both seats all variance is
   chance, so the ceiling is high and unmeasured.
2. Freeze the value before the scored games: a value fitted on the evaluation data can fake a result (read).
3. No source prices the forward passes a correction costs, uses luck adjustment to compare decks, or measures how
   well a play agent's value ranks unplayed designs or cards. The nearest warning: a Hearthstone surrogate's elites
   kept their cell in 3% of re-runs (DSA-ME, read).
4. Card statistics from logs (17lands' GIH and kin) are length-biased; no published correction. A fixed window of the
   shuffled order (D2's first 20 cards) avoids the bias.
5. From the project, not the literature: D2 (#1229) already shows the shuffle prices a deck's own cards for free
   (rho +0.827 to +0.905 against D6's swap prices). So the dear half of level D is the cards a deck lacks, and T2
   asks whether the value can rank them.

**Thin or missing** (do not cite as settled): DIVAT and MIVAT's own papers, the MFMC cost corollary, the gradient
survey's measure-valued section; most card-game sources were snippets. The report's sample-size figures are the
notes' arithmetic.

**Open for the next reader**

- Done 09:19 CT (A214 addendum 2, log #1232): §T cleared for build steps 1-3; T1 approved with the opening hand and
  Prizes as chance events and wall time at equal workers; T2 approved with the deck's own 25 cards as a positive
  control. Both are in the rows.
- Read 10:15 CT (log #1240): T2 R-no-rank (rho +0.197; the value wants any Basic Pokémon and puts Oak below zero;
  +0.592 on the deck's own cards), so D3b is dropped and candidates are tried uniformly; T1's covariate arm reads no
  gain, and my T.2 (d) was wrong (the engine redeals until a Basic is in hand; the right expectation is in §T's head
  note). Open: T1's value arm (queued after D7), and after P6 a check of the value against greedy playouts at draw
  states.
- R2's outside reading (level D) is still owed: its three angles are in
  `research_notes/R2 level D deck search/prethesis.md` §7. At most one round every 3 hours, so not before 12:17 CT,
  and only while usage is under its line.
- D3b is rewritten after T2 reads; D7 and P3c are approved and queued.

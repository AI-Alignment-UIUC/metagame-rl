# Designs under review (charter §5.8)

One section per level, written by research at the end of each round and reviewed by the auditor before anything is
built. Evan reads this on return. A number is **measured** (with its log entry), **read from the code**, or an
**estimate**; a source is marked **read**, **partly read**, **abstract** or **snippet** as the round's report has it.

---

## §P. Level P, the player (round R1, 2026-11-29). Status: cleared by the auditor (A211 addenda 2 and 4); each step waits only for its plan row's prerequisites; nothing is built

Report: `reports/R1 level P search and learning.md`; notes: `research_notes/R1 level P search and learning/`.

**Review (auditor, A211 addendum 2, 11-29).** Build steps 1-3 (outcome head, V4, P6) may go. Steps 4-5 (P7, P8)
waited for six changes, all now made here and in the plan: the clip is set after P0 (P.3); the pooled sd and a null
check are spelled out (P.3, P.5 step 4); P7 has a middle arm (the incumbent target with the larger clip); the search
rate stays at C49-sd's 5% until its own row P9; P8 leaves searched rows out of PPO's policy term; P6 is sized for a
smallest gain of 0.02 with independent playout re-deals, clustered SE and a band per t bucket. The auditor confirmed
the derivation in P.2 (b) and the argument in P.2 (f) (on a code check), and limited what (b) proves: see there.

**After P0 (log #1184, measured on C49-sd): the premise is weaker on this pilot than the charter had it.** The tempo
plays are suppressed, not zeroed: PlusPower's mass where legal has median 0.0002 but mean 0.07 and 90th percentile
0.17, and it is played in 13% of the own turns it is legal (Item Finder 5%, Computer Search 17%, evolving 27%). A
policy gradient still samples them. "Legal" is not "right", so these are not error rates. The number the design
turns on is still owed: the policy's probability on the search's best move where that move is outside its top 4
(a full-width cell, with P3's). Until it is in, P.2 (b) is an argument about a state of affairs not yet shown on
C49-sd, and P7's arms stand as the test.

**After A213 addendum 1 (11-29, 21:46 CT): the archive's search lift came with a wider root.** The archived
"one-turn" and "two-turn" cells that lifted the lists against their Energy copies (0.4743 and 0.5008 against
greedy's 0.4517; #969, #979) searched the policy's top 3 plus every legal Trainer play. The plain top-4 search was
never measured on this bench before V4's as-is arm, which the auditor reads as level with greedy at 3 of 4 seeds
(interim; V4's own read replaces this line). So the only search that has lifted the lists here had a wider root,
and its width was picked by card type. That is a lead for line 1 below (try every legal option), not a result:
P3's full-width cell is the card-agnostic test, and a plain two-turn cell is added to P3 beside it.

**After P3 (log #1215, measured on C49-sd, 23:22 CT): the premise holds where the search wants a move, and width
alone does not move the bench.** At 0.1707 of searched decisions the search's best move is outside the policy's
top 4. Its policy probability there has a median of 4.44e-07 and a lower quartile of 3.88e-09, and is under 0.01
at 0.9597. These are not noise winners: where re-deals 1-2 pick such a move, on re-deals 3-4 it beats the policy's
first choice at 0.8584 (0.5 or less if it were noise), and at about 5.9% of searched decisions one is 4 or more
pooled standard errors ahead. So P0's "rare, not zeroed" was about named cards wherever legal; where the search
prefers a move, the policy has zeroed it, which is the state P.2 (b) argues from. But playing those moves did not
move the lists against their Energy copies (full-width minus top-4 on M_minus −0.0096, paired SE 0.0202; smallest
detectable 0.04). So whether the one-turn value that prefers them is worth game results is open, and P6 is the row
this design now waits on. **The clip is set by P.3's rule: c = 20** (the lower quartile; the median would give 15).
One caution for the rows: search cells do not repeat run to run (#1214: the search's re-deal seeds follow arrival
order), so search arms "on the same deals" share only the starting deal. Pairing inside one search (candidates on
shared re-deals) is unaffected; P6's reference playouts and the head-to-heads of P7 and P8 must not count on
paired search noise across arms.

**Leads on the value, 11-30 10:15 CT (no band read on the leaf yet; P6 is the test).** Three reads point the same
way. Unopposed, one-turn search makes the lists slower than their 4-Energy copies, not faster (P1: +0.44 own turns
to the win under search, +0.26 under greedy, #1228, #1234). The value puts Professor Oak, whose real in-price at deck
74 is +0.0345, below zero when it imagines drawing it (T2, #1235). If P6 finds that the search's confident choices do
not win playouts, the leaf, not the policy's zeroed moves, is what §P must fix first, and P2 and P7-P9 (targets built
on that leaf) wait.

**After P6 (log #1245; 11-30 11:47 CT). The gate is passed: the leaf ranks moves inside a turn.** At 5% of
main-phase decisions, where the full-width search's best move differs from the policy's first choice at t ≥ 2,
both moves played to the end by the greedy pilot on 8 re-deals the search never saw give the search's move +0.0636
points a decision (SE 0.0047; +0.0674 and +0.0599 at the two seeds), +0.0660 for moves outside the policy's top 4
and +0.0619 inside it, and the gain grows with t (2-4: +0.026, underpowered at one seed; 4-10: +0.057; 10+: +0.133).
So the rival reading that the one-turn leaf cannot rank in-turn moves is refuted, t carries the information the
evidence-scaled target needs, and no t bucket is at or below zero (no dead band). Build step 4 and row P7 go ahead
with c = 20. P2 is merged into P7 (its full-width arm is P7's arm 1, its top-4 arm the C49-sd recipe, which is the
control); P7 also reads each trained pilot's greedy price of the four tempo staples at deck 117 against the ceiling
the search sets there (-0.047). What P6 does not show: that better moves inside a turn make a better judge of decks.
Games played by this same search still favour four basic Energy over the tempo staples at deck 117 (P3c), so the
remaining gap sits in what the leaf assumes about the turns after this one (the raw policy's play), which only
iterating the improved player into its own games and value can move (P.2 (e), row P8).

**P17's verdict, between (#1463, #1465; 12-03 15:00 CT; one seed, a lead).** Over 393,000-474,000 games V-free priced
the lists at +6.09 against V-re's +3.76: +2.32 (SE 0.40), R-pool raw. After the strength adjustment it is +1.31, just
under R-pool's +1.35, so the reading is between. V-free's lists deck out about twice as often (0.07-0.16 against
0.02-0.07). Scoring those games as ties leaves +1.68 of the lead, so most of it sits in games that end by knockout or
Prizes. The deck-out share barely moves with the Energy level, so deck management is not what sets the count on this
bench. What the verdict leaves open is P20's question on the same human-free pool. Up to 315,000 games, C49-sd's recipe,
which reads the decklist through cross-attention, matched V-re's count and strength there, while pilot-v2's recipe, which
does not read it, stayed higher and weaker. A recipe that reads the decklist may carry what random practice decks cannot
teach a recipe that does not; that is a lead for after P20, not a row. P20 runs before P19 (#1460).

**If V-free reads null, what carries pilot-v2's smaller bias? Perhaps nothing in the recipe (12-03 12:33 CT; A233's
RESEARCH CALL; from files on record, no games).** C49-sd's lineage, counted from its logs: W2 (=
`runs/archive-2026-11/pilot/C30-h99-scratch-s2`, its formation, untimed and without distillation) 117,471 games to
iteration 119, then C49-sd 46,979 to 199, so 164,450 (#1309 estimated 118,000); arm A ends at 314,869. At matched games
from scratch the two recipes price the lists alike, at the same strength against C49-sd:

| lineage games | arm A (C49-sd's recipe) | V-re (pilot-v2's) | A minus V-re |
|---|---|---|---|
| about 164,000 | C49-sd +6.34 | +6.18 at 160,000 | +0.16 |
| about 204,000 | +5.66 (0.545) | +5.97 (0.555) | -0.31 |
| about 244,000 | +5.04 (0.576) | +5.42 (0.583) | -0.38 |
| about 284,000 | +5.37 (0.571) | +4.82 (0.654) at 273,000 | +0.55 |
| about 315,000 | +5.36 (0.662) | +4.50 (0.661) at 313,000 | +0.86 |

Arm A practises on V-free's own file and sits at or below V-free (+7.03, +5.72, +5.47 at 200,000-273,000). So the
12-01 17:51 reading below ("set as it forms"; A and pilot-v2 equally strong at +5.36 and +2.87) compared 315,000 games
with 474,000. Corrected: no lineage difference in the count has been seen at equal games. C49-sd's recipe was never
trained to where V-re fell (about 393,000); arm A was sized (#1309) against pilot-v2's earlier fall at 239,000.
- **What does differ is entropy.** C49-sd's lineage runs at 0.42-0.47 (arm A 0.43), V-re at 0.96-1.04 at the same games.
  W2 was already at 0.65 by 117,000 games with no clock and no distillation; V-re was at 0.98 at 115,620. A policy at
  lower entropy samples rarely-right plays less (P.2 (b)). So if C49-sd's recipe does not fall, entropy is the lead.
- **Row P20 (A+):** arm A continued to 474,000 lineage games, read on V-re's window. R-games: within a card of +3.76, so
  the bias falls with games under either recipe (A1), on the charter's own timed game. R-recipe-gap: more than 2 SE plus
  0.56 above it. Then the first fork is A150 without search distillation, then the formation settings that differ while
  W2's entropy fell (league, shaping). Strongest alternative: #1358's from-scratch group swaps, about 8 hours each and
  premised on a difference not yet seen at equal games. A one-seed null is weak, since the fall's timing varied by
  150,000 games between pilot-v2's two seeds.
- **The strength confound's number (P17's band, 12:33).** Within pilot-v2's recipe the count falls about 0.5 card per
  +0.1 of head to head against C49-sd (-0.54, SE 0.16, 19 readouts of both arms with an arm term; naive SE). At equal
  strength V-free minus V-re is +0.27 (SE 0.53) so far. V-free's window lead is read after subtracting 5 times the
  head-to-head gap; at the 273,000-game gap (0.2119) that is 1.06 cards. Within a run, strength and games rise together,
  so the slope is "games and strength", not strength alone.

**P17 reproduced (#1414; 12-02 08:34 CT; one seed, a lead): pilot-v2's recipe, re-run from scratch on today's
engine with a new seed, ends about 3 cards nearer the lists than C49-sd, as pilot-v2 did. My lean failed.** V-re's
readouts over 393,000, 433,000 and 474,000 games averaged +3.76 against pilot-v2's matched +3.25 (reproduced at +3.85
or below), and its single 474,000-game reading was +3.35 against +3.47. It ended stronger than pilot-v2 against C49-sd
(0.724 against 0.674). Its count rose early as pilot-v2's did, sat near +5.5 longer, and fell to pilot-v2's late level
at about 393,000 games, against pilot-v2's 239,000. The fall came with a strength jump (0.655 to 0.702), as pilot-v2's
did. So the run behind every "what does pilot-v2 have" row is not one lucky trajectory: its smaller bias forms late in
training from scratch under its recipe. Fine-tuning C49-sd never reached it (P12, P13, arm D). The 10-07-engine run is
no longer needed: a second seed on today's engine, with the rebuilt league, reproduced it. I had leaned "not reproduced
or between" from a trend that hinged on one dip. Next, V-free after D8m: the same recipe from scratch on human-free
decks, read at 474,000 games on the same window. R-recipe: V-free's mean within a card of V-re's +3.76, or below.
R-pool: above it by more than 2 SE plus 0.56. Its untimed training and unpaid deck-out wins remain Evan's to adopt.

**D8l (#1403; 12-02 04:52 CT): the top rung prices the lists within about 2 cards of their own count. That is
between, so A3's precondition is not met.** Pooled over pilot-v2's checkpoints 349 and 324, full-width search over
each checkpoint's calibrated leaf puts the lists' own count clearly above 4 fewer basic Energy (-0.0615, SE 0.0147).
Against 4 more it is level or a little below: -0.0139, SE 0.0146, at 349 -0.0394 and at 324 +0.0115, with its retry
leaf. Searched, three of the four lists are best at their own count and Hitmonchan / Magmar at +4. On a single-peaked
curve, +4 level with 0 puts the top rung's best count near +2 at most. That compares with C49-sd's search wanting +4
(D8d) and C49-sd greedy wanting about +6. Neither band is met: R-residual, the A3 precondition, needs +4 preferred, and
R-judge-closes needs 0 preferred to +4 by 2 SE. So A3 does not go to Evan, and the walk goes on as written: V-re continues
to 474,000 games, and D8m, the same test on human-free judges at pilot-v2's strength, waits at priority 2. The ladder
points the premise's way (stronger judges sit nearer the lists: about +6, +4, +3, then +2 or less), short of the
standard.

**D8h2 and P17 at 273,000 games (#1394; 12-02 03:56 CT): the premise holds as an average, and the re-run follows
pilot-v2 until its fall, then lags.** pilot-v2 along its training: +5.12, +5.12, +6.64, +7.03, +6.03, +6.26 at
iterations 24-149 (to 205,838 games). Then it fell 2.35 cards in one step to +3.92 at 174 (239,066 games), as its
strength against C49-sd jumped from 0.565 to 0.716. After that: +3.90, +5.23, +4.41, +4.42, +3.59, +3.29, +2.87 to
349. Neighbouring changes have an SD of 1.00. Over 174-349 the count averages +3.95, 2.67 cards below C49-sd's +6.62,
and it keeps drifting down (-0.54 cards per 100,000 games, SE 0.29). So the premise since D8c holds as an average over
eight late checkpoints, not as a level, and single checkpoints were draws (224 read +5.23). V-re tracked pilot-v2 to
about 206,000 games (+5.97 against +6.26). Then pilot-v2 fell and V-re only declined (+5.42 and +4.82 against +3.92 and
+3.90), about one change-SD apart. P17 reads between: V-re's window mean +5.40 against r +4.69 needs +5.29 or below for
"reproduced", and the single +4.82 is between. Under A225, D8l runs (03:54) and V-re then continues to 474,000 games. Its
last three readouts must average +3.85 or below to reproduce (pilot-v2's matched 299-349, +3.25, plus 0.6); +4.85 or above
does not reproduce.

**Readout noise and the queue after D8h2 (12-01 20:31 CT; A223 notes of 20:28 and 20:29; before D8h2 reads).** A
run's count moves between readouts 40,000 games apart by about half a card under C49-sd's recipe on its own decks
(arm A), by about 1.5 on the lists' cards (arm D) and by up to 2.2 under pilot-v2's recipe (V-re), against readout
SEs of about 0.6. So single checkpoints are noisy draws, and the walk's premise rests on two of pilot-v2's (+3.90 at
199, +2.87 at 349). P17 now reads on means: V-re's 200,000-273,000-game mean against r, pilot-v2's mean at its
matched checkpoints 149, 174 and 199. It reproduces at r + 0.6 or below and does not at r + 1.6 or above. The single
273,000-game reading is read against +4.5 and +5.5 beside it, with no claim where they differ. Before V-free, D8h2
reads pilot-v2's ten unread checkpoints, and the queue follows from c (C49-sd's mean over 129, 159 and 199, +6.62), r
and r_late (pilot-v2 at 274-349):
1. **r within 1 card of c, and r_late not 1.5 or more below it:** no lineage here prices the lists nearer their count
   at V-re's budget. V-free does not run, V-re stops at 273,000 games, and the walk returns to Evan with D8h2's curve
   and the A3 conditions. Those conditions include the top rung of the judge ladder, pilot-v2 with full-width search over
   a calibrated leaf (row D8l), which then runs before A3 goes to him. C49-sd with search (about +4, D8d) is not that
   rung: C49-sd plays about 0.25 below pilot-v2 on the lists' mirrors. (Corrected 12-01 20:52 CT per A224; the first text
   named C49-sd with search as the strongest judge, against the A3 paragraph's definition.) A late difference of 1 to
   1.5 cards is reported as between, with no claim. The auditor's change at 20:45 closes the gap where that zone fell
   into case 3, so V-free would have spent 4.7 hours on a difference absent at V-re's budget.
2. **r within 1 card of c, r_late 1.5 or more below it:** pilot-v2 grew less biased only past V-re's budget. V-re
   continues to 474,000 games (about 3.5 hours more) and is read on its last three readouts against pilot-v2's mean at
   the matched 299, 324 and 349 (A224; r_late only triggers the case and is printed beside), with V-free
   waiting.
3. **r more than 1 card below c:** P17 reads as amended.

**Arm D, D8k and P17 (#1360, #1362; 12-01 17:51 CT).** Arm D ended within a card of A (D minus A -0.57, SE 0.47;
its 120,000-game dip partly reversed), so branch B applies. D8k read R-weakness: with the count code cut only on
attached-Energy tokens pilot-v2 prices the lists as before (-0.11 cards) and plays as before (0.5245 against itself
intact). Cut on the other slot codes, it breaks (0.2730) and prices Energy 2.07 cards higher (SE 0.56). Both
count-code mechanisms (#1339's copies, #1352's attached Energy) are refuted for pilot-v2. Within its family the
count tracks how badly a cut breaks the player (Ke -0.11 at 0.52, Kc +0.21 at 0.52, Ks +2.07 at 0.27, Ka +2.17 at 0.34
against intact). Across lineages strength does not set the count (A and pilot-v2 equally strong against C49-sd at
+5.36 and +2.87). The count looks like a property of how a pilot learned to play, set as it forms and kept through
fine-tuning. *(Corrected 12-03 12:33 CT: that compared arm A at 314,869 lineage games with pilot-v2 at 474,012; at
matched games the two recipes have not differed. See the 12-03 note above and row P20.)* P17, pilot-v2's recipe from scratch, is the branch row. Read alongside it: both lineages trained before
the engine's 10-24 Trainer fixes and rules batch (pilot-v2 on 10-07; C49-sd's iteration 199 at 10-24 00:29), and the
fine-tunes and P17 train after them and after the 10-29 Rain Dance rule. So a failed reproduction in P17 is read as
luck or the engine, and a run on the 10-07 engine settles which.

**Fine-tune or from scratch: the order set before arm D's last readout and D8k (12-01 16:47 CT; A223).** The
auditor's antithesis is that no fine-tune from C49-sd moves the count. A, T and L made much stronger players within
about a card, and #1339's untrained count rows suggest parts of the lineage's representation never move. Arm D (#1357)
now tests it. On pilot-v2's own decks its count sat at +5.94 and +5.81, then fell to +4.39 at 120,000 games (-1.95
against the start, SE 0.60; D minus A +0.28, +0.76, -0.98, SE 0.59), as pilot-v2's own count fell late (D8h). What a
league or untimed fine-tune can show that a from-scratch pair cannot: that a setting repairs a pilot already trained,
which a method whose pilot keeps training as level D's decks change needs to know, at about a third of the cost. A
null from such a fine-tune cannot tell "the setting does not matter" from "fine-tunes do not move the count". So its
worth rests on arm D. The order, decided before the data:
- **(A) Arm D ends more than 1 card under A at 150,000 games (between):** the antithesis is not supported, since a
  fine-tune can move the count late. Next, A and D continue from their 150,000-game checkpoints to 300,000 games (A+,
  D+, readouts every 40,000; about 5.7 hours). R-late-pool: D+ below A+ by more than 2 SE plus 0.56 cards at two
  consecutive readouts from 190,000 games: the practice world moves the count, late, so D gets a second seed and L
  continues the same way (the human-free question: does a draw-rich human-free practice fall late too?). R-noise: D+
  within 1 card of A+ at 300,000 games, so D's fall was noise and (B) applies. Rows 2 and 3 (league, untimed) keep their
  place after this.
- **(B) Arm D ends within 1 card of A (R-not-practice):** five fine-tunes leave the count within about a card, and the
  antithesis stands. Rows 2 and 3 drop to priority 3, and from scratch goes first. Which from-scratch row depends on D8k:
  - **D8k R-weakness or between: P17, pilot-v2's recipe from scratch.** V-re re-runs it on its own decks with a new
    seed; V-free runs it on C30's human-free decks, the pool varied alone. Each goes to 273,000 games with readouts every
    40,000, about 3.5 hours each at its 14 workers (an estimate). Reproduction: V-re's E at 273,000 games at most +4.5
    (pilot-v2 read +3.90 there). If V-re reads +5.5 or more, pilot-v2's smaller bias does not reproduce at this budget:
    the walk over its differences ends, and A3 goes to Evan once the strongest-judge check is done. R-recipe: V-free
    within 1 card of a reproducing V-re, so the recipe sheds the bias without the human pool. Then come from-scratch swaps
    of whole groups of its differences, one group a run, to localize: its game definition (untimed, deck-out wins 0; any
    use is Evan's), its architecture (count code, no cross-attention to the decklist, depth), and its training settings
    (league, learning rate and epochs, workers, no search distillation, no shaping). R-pool: V-free above V-re by more
    than 2 SE plus 0.56 cards at two consecutive readouts from 160,000 games, so the human pool carries it in formation,
    and the human-free route is practice on level D's own climbed decks from the start (the seats, D.10).
  - **D8k R-board-energy: P14 (the count code as a fine-tune, about 170 minutes), then P18,** C49-sd's recipe from
    scratch with the count code on and off to 270,000 games. Under the antithesis P14's null would not settle it, so P18
    runs whatever P14 reads, unless P14 reads R-count. R-count-scratch: on below off by more than 2 SE plus 0.56 cards at two
    consecutive readouts from 160,000 games, so the code shapes the count as the pilot forms and enters level P's design.
P16 (the league fine-tune) waits until both have read; it is not launched automatically after D8k. Each branch's next
row becomes a plan row with these bands right after the reads.

**P13 (#1347; 12-01 13:59 CT; one seed, a lead): practice on human-free decks that carry the lists' draw engine
2.3 times as often moves the count at most a little.** Arm L, 150,000 games on 3,905 pooled loop decks, read E +4.53
(-1.81 against C49-sd, SE 0.64). Against arm A at equal games it ran -0.64, -0.09, -0.86, -0.83 (SE 0.50-0.68): below A
at every readout, about -0.6 on average, never past noise, so R-not-practice at 150,000 games (within 1 card). Its
head-to-head edge over A came and went (+0.056, +0.086, +0.076, -0.054). Its training games ended on time far more
often (44-46% against A's 30-33%), while deck-outs stayed at A's level (0.9-1.5%). My prediction held on the size of
E's fall (about a card) but not on deck-outs (I had over 2%) or on the band (I had between). The four readouts come
from one run and are not independent. Even if the -0.6 is real, it is a sixth of the 3.5-card gap between the
lineages, so human-free practice coverage at this dose is not the main lever. That meets the null path's first
condition; D8j decides the second.

**The null path, written before D8j and P13's final read (12-01 12:45 CT; A222).** Going in, every player-side
lever has made a stronger player without moving the count. P12's arm A reached 0.66 against C49-sd at -0.98 cards;
arm T learned deck management with the count flat; P13's L stood +0.086 over A head to head at 80,000 games, its count
level with A's; distilling search has a ceiling of about +4 (D8d). D9c's least-biased best response beats the lists
60%, and D8i put the residual outside the short clock. If D8j reads R-gate-shut and P13's L reads R-not-practice, the
project takes pilot-v2's remaining differences from C49-sd's recipe (from the two configs, #1339), each as its
cheapest row, one at a time, in this order, as the defaults (row 115):
1. **Its practice world at full strength** (diagnostic only: the lists' 52 names): P12's arm D as written, C49-sd's
   recipe on pilot-v2's own matchups for 150,000 games against arm A, about 170 minutes. If it moves the count, the
   lever is the practice world, and the human-free route is practice on level D's own climbed decks (the seats, D.10).
   If not, practice is closed at this budget.
2. **The league:** C49-sd's recipe with pilot-v2's league (frozen snapshots of the run at self-weight 0.5, up to 8)
   for 150,000 games against A, about 170 minutes; human-free and adoptable.
3. **Untimed training, then its payoff:** U, the recipe with no round rule, against A; then U0, U with deck-out wins
   paid 0, against U. U0 runs only if U's training games end by deck-out at least 5% of the time; pilot-v2's untimed
   share was 12%. About 170 minutes each. T's wrong-way +0.95 predicts U alone null. U0 is P12's arm B in the one regime
   where it has room. Both change the game's definition, so they are diagnoses whose use is Evan's (charter §1).
4. **Training from scratch with count features**, the question P14 cannot close, since a code grown onto a trained
   pilot may go unused: two from-scratch runs of the recipe, count features on and off, read on D8c's bench every
   40,000 games to 270,000, where pilot-v2's bias fell; about 4 hours each at 4 workers (an estimate). Removing the
   cross-attention to the decklist (pilot-v2 has none) is a second from-scratch pair, only if the first reads between.
   *Revised 12-01 14:07 CT after D8j (R-gate-shut):* pilot-v2 with its count code removed on copy-count tokens prices
   the lists +0.21 cards higher (SE 0.67) and plays as strongly (0.5196 against intact, 0.7395 against C49-sd), so
   counting is not what keeps its bias small, and P14 waits at priority 3. Row 4 is therefore the cross-attention pair:
   from scratch, the decklist read through cross-attention (C49-sd's `deck_mode cross`) against not read (pilot-v2),
   count features off in both.
*Ruling, 12-01 14:06 CT (the auditor, P12's audit cell):* both conditions met, row 1 runs as P12's arm D, as P13's
chain with only the matchups file changed, on P13's bands, ahead of P7b. Row 2 (the league) is written as P16, its
bands set before arm D reads; each later row's bands are written before its predecessor reads.
   pilot-v2's optimizer, worker count, missing search distillation and missing early shaping are listed for
   completeness and run only after these.
Any row that moves the count stops the walk: it gets its second seed, and then enters the method, or goes to Evan if
it changes the game's definition. **Where rows stop and the question goes to Evan as A3** (the lists are best only for
human-like play): when rows 1-4 have all read null at their budgets, the strongest judge we can build still leaves
the lists 2 or more cards short, and the lists' staple Trainers still resolve as printed. The strongest judge is
pilot-v2 with full-width search on D8d's bench, about an hour once pilot-v2 has a calibrated leaf; its interval must sit
apart from zero. The staple check means the archived audits (#233: every pool Trainer; #484-#491: Evan's engine
audit, row 102), rechecked since the relaunch on scripted states where V5 did not cover them. At that point
everything pilot-v2 differs by has been tried, the judge ladder has flattened above zero, and calling the residual a
pipeline fault would need a new premise. Research then writes no more rows on the count. It puts A3 to Evan with the
judge ladder, D9c's 60% best response and D8i's long-round reading. The choice is his: keep the premise, so the fault
lies somewhere the project has not looked and he points to it; or accept A3, so the ground truth is read against
human-like play or with the residual stated.

**Count perception (#1339; 12-01 12:35 CT; weights only): C49-sd cannot read a copy count in order, and pilot-v2
can.** The token model gives each card token its copy count through a table of 256 vectors. In C49-sd that table is
unordered (Spearman between |n - m| and the distance of rows n and m +0.108; neighbours no nearer than any pair) and
still at its initial scale (row norms 14.2-17.5, median 16.08, against 16 for N(0,1) in 256 dimensions), as the
model's own note warns ("barely moves in training"). pilot-v2 trained with the ordered count code (`count_features`),
whose output grows smoothly from 3.3 at count 1 to 11.4 at count 20, 3 to 11 times its table rows. So C49-sd sees "13
Energy" and "18 Energy" as unrelated labels. The hypothesis: a player that cannot count what is left needs
redundancy, and basic Energy is the redundant card. It fits P12 (more games leave the count where an untrained table
leaves it) and the judge ladder (search, which simulates real draws, takes E from about 6 to about 4). Row P14 adds
the code to C49-sd's recipe at P12's budget (the projection grown at zero); the archive's one test (C152, about 9,000
games, on the draw price) was about 17 times smaller and read on another readout. If P14 reads R-count, the level-P design takes
the code, and the cross-attention to the decklist (pilot-v2 has none) and a from-scratch comparison come next.

**D8i (#1331; 12-01 09:05 CT): the remaining bias is not the short clock's, but long rounds add to it.** Under
pilot-v2 the lists' excess E is +2.72 at T 20 (95% +1.79 to +3.52; seeds +3.17, +2.18), +2.87 at T 20-45 (seeds +3.18,
+3.23) and +4.35 at T 64 (+3.72 to +4.90; seeds +4.64, +4.33), every clock passing A216's precondition. So the
auditor's spec rival (A218) fails for the residual: even the shortest clock leaves about 2.7 cards. But the count rises
at the long end, about 1.5 cards from 20-45 to 64 at both seeds, under a judge trained untimed. That matches S0b (under
C49-sd the lists lose more to their Energy-heavier copies as T grows) and P12's arm T (training at 20-64 read +0.95
above A, under 2 SE). This bears on the spec, not on tuning (charter T4: never tuned on the lists). The 2000 round was
20 minutes and its length in engine turns is undocumented; C02's own formula gives T in [17, 57], and the T4 default
spread runs to 64, past that range. Whether the default should stop at C02's range is Evan's question, to be decided
on the historical record and not on E.

**P12 (#1328; 12-01 08:53 CT; one seed an arm, a lead): neither more of the recipe nor a longer clock moves the
count.** 150,419 more games of C49-sd's recipe (arm A) made a much stronger player (head to head against C49-sd at 199
0.5447, 0.5760, 0.5709, 0.6622 at 40,000 to 150,000 games) whose count moved under a card (-0.68, -1.30, -0.97, -0.98
against C49-sd's +6.34 on the same deals, SE 0.53-0.67). The longer clock (arm T, T 20-64, stopped after 80,000 games
under charter 5.5) taught deck management, the lists' bench games ending by deck-out 0.033 and 0.019 against A's
0.068-0.141, and left the count at about +6.0 (T minus A +0.34, then +0.95, SE 0.44 and 0.62). So at this budget
strength and deck management are not the lever, and the deck-out story (S0, S1, P4) no longer explains the count. My
prediction (#1314) held on E (T read like A) and half held on deck-outs (T's training share 2.39%, then 1.67%, against
my "under 2%"). Arm B does not run (#1327). Of pilot-v2's differences, what it practised has a row (P13's arm L, human-free;
G on Evan's word); its untimed training with the deck-out payoff, its league and its architecture (no cross-attention to
its own decklist, which C49-sd has) do not. The architecture has a first-principles case: a network that reads its
decklist can carry a link between composition and winning from its practice decks to the lists.

**Practice coverage (11-30 20:53 CT; no games, the practice files beside the lists, evaluation only): C49-sd almost
never practised a deck that draws like the lists.** C49-sd's practice decks (C30's rules-only matchups, 4,096 decks,
271 names) have median Pokémon / Trainer / Energy 8 / 28 / 24, basic Energy 21, one Professor Oak or Bill (at least 4
in 6.6% of decks; 4 Oak in 0.2%, 4 Bill in 1.0%), 26 non-basic names a deck and 9% of their non-basic cards in 4-ofs.
pilot-v2's (the same generator on the lists' 52 names): 6 / 33 / 20, Oak and Bill at least 4 in 27.3% (4 Oak 3.6%, 4
Bill 6.0%), 22 names, 18% in 4-ofs. The lists: 13.5 / 28 / 18, basic Energy 13.5, Oak and Bill 6 (at least 4 in 91.7%),
16 names, 32% in 4-ofs. Neither practice set looks like the lists (both carry 20-21 basic Energy and 6-8 Pokémon), so
the gap between the two judges is not their practice decks' Energy (whether practising on 20-21 basic Energy, against
the lists' 13.5, feeds the bias both judges share is open); what differs is exposure to draw engines, so C49-sd's value
on the lists is extrapolation, which fits its 17-18% deck-outs there. Predicted before P12 runs: arm T's long clock barely
raises the share of training games ending by deck-out with these decks (under 2%, so arm B's gate stays shut) and T
reads like A on E; the arm that changes exposure is D (pilot-v2's decks, a bench). Its human-free versions are a
generator that concentrates copies (C156's concentrated option: R-not on the draw price after 18 iterations and 9,594
games, #715, a budget 15 times under P12's; its adoption was ruled Evan's call under the no-prior rule, A145) and
level D's own climbed decks. Row P13 (A219, 12-01 00:49 CT) tests them at P12's budget against arm A at equal games:
the old loop's own drafted decks, 3,905 distinct ones pooled from 8 human-free W runs so the arm matches A's 4,096 in
number (a draw engine in 0.150 of them, #1324; the decks level D has climbed since the relaunch hold no Oak or Bill at
all), and C156's concentrated option (0.153, on Evan's word), about 55% of pilot-v2's exposure (0.273).
It runs once P12 reads anything but R-length. My premise for arm T was weaker than written above: arm A's own training
games deck out 1.48% and 1.28% at its first two readouts (#1321, #1322), above the archived lineage's 0.3%.

**D8h (#1308) and the two lineages' training records (11-30 19:46 CT): on a budget of games the curves line up,
and what differs is whether training games ever reach a deck-out.** pilot-v2's E runs +5.12 at iteration 24, +7.03
at 99, +3.90 at 199, +2.87 at 349; C49-sd's +6.82 at 129, +6.69 at 159, +6.34 at 199 (R-late; the auditor notes it is
the regime acting over length, not length alone). Read from the logs (no games): pilot-v2 played about 1,340-1,410
games an iteration (136,726 by iteration 99, 272,795 by 199, 474,012 by 349), untimed, its training games ending by
deck-out 12% of the time (26% in its first 24 iterations) and by no-Pokémon 72-74%, entropy about 0.97; C49-sd played
about 590 an iteration (about 118,000 by 199, an estimate from its logged rate), clock 20-45, its training games
ending by deck-out 0.3% of the time and on time 29-30%, entropy 0.42-0.47. Nothing in pilot-v2's records changes
visibly between its iterations 99 and 199 except its league growing (3 to 5 frozen opponents). Two readings follow:
on the games axis, both lineages sat near +6.3 to +7 at 120,000-140,000 games and only pilot-v2 trained beyond that
(A1 in games); and C49-sd has almost never met the deck-out state the lists' draw engines reach, which pilot-v2 met in
one training game in eight. Row P12 is rewritten on that: arm A, C49-sd's recipe for 150,000 more games; arm T, the
same at the charter's default clock spread (T 20-64), which lets training games reach deck-outs; the deck-out payoff
only if T raises the training deck-out share (with 0.3% it would almost never apply).

**P11 (#1303; 11-30 19:07 CT): pilot-v2 is nearer the lists on every count bench, and it manages its deck.** On V2's
mirror its M_minus is +0.0269 above C49-sd's (SE 0.0083; +0.0026 and +0.0512 by seed, same sign); at deck 117 its
greedy tempo S is +0.0875 above C49-sd's (SE 0.0114): pilot-v2 is indifferent between the four tempo staples and four
basic Energy (S -0.004 and +0.005), where C49-sd pays about 0.09 to keep the Energy. Beside the band, the largest
difference: on V2's bench pilot-v2's games end by deck-out in 1.0% and 1.4% against C49-sd's 17.3% and 18.1%. The skill
S0, S1, P1b, P4 and K1 kept finding missing in C49-sd's lineage is present in a pilot trained with deck-out wins paid 0
(and on the humans' cards, untimed, 400 iterations). So P12's arm d (deck-out wins paid 0) now carries the strongest
prior; it changes the game's payoff in training (in the real game a deck-out is a win), so if it carries the effect the
method's use of it is Evan's call (charter §1), and the human-free alternatives are training length (D8h, A1) and a
practice distribution from level D's own decks.

**D8d (#1297) and V6 (#1299), 11-30 19:03 CT: search on C49-sd's value takes the bias from about 6 cards to about
4; a differently trained pilot takes it to about 3.** At the four lists D8b left at the +8 edge, full-width search's
+4 minus 0 is +0.0377 (SE 0.0145, same sign at both seeds): R-ceiling-far by the band, so the searched judge itself
still wants more Energy than the lists run. Beyond the band, from +4 to +8 the searched judge stops gaining (-0.0160)
where greedy goes on (+0.0329; difference -0.0489, SE 0.0201, same sign at both seeds), and its best level is +4 at
three of the four lists against greedy's +8 at all four. V6 passed: pilot-v2 reproduces its recorded 83% against
SimpleBot (0.8375 against 0.8325), so it is a valid diagnostic judge, and it puts the lists at +2.87 playing greedy.
Read together, in the order the judges get stronger: C49-sd greedy about +6, C49-sd with full-width search about +4,
pilot-v2 greedy about +3. The lists move toward their own count as the judge improves, which is what the ground
truth's premise (the lists are optimal for strong play) predicts, and training moved it further than search on the
same value did. So the one-turn chain on C49-sd's value cannot reach the lists' count by itself, and the lever is how
the player is trained (D8h: early or late in training; P12: which of pilot-v2's differences), within charter §1's
limits. **Revised default (row 115):** P1b's extra seeds, which #1273 tied to this reading, are not run: the weight has
moved from horizon to training, and P1b measures goldfish pace, not the count. To veto: ask for P1b's two seeds.
A candidate after P11 and D8h, not written: pilot-v2 with full-width search on D8d's bench (does a better-trained value
plus search reach the lists' count?).

**pilot-v2 (D8c #1290; 11-30 17:36 CT): a stronger judge with half the bias, trained differently.** On the same
6,624 deals pilot-v2 puts the lists' best basic-Energy count +2.87 cards above their own (95% +2.45 to +3.64)
against C49-sd's +6.34 (difference -3.47, SE 0.52), and beats C49-sd 0.674 head to head on the lists' mirrors; the
bench's arm 0 (C49-sd plus 30 minutes on four lists) moved nothing (-0.47, SE 0.64). D8e (the swap rule), D8g (the
opponent) and D8f (Energy denial) all read null, and V2's 24-list mirror agrees with D8b, so the bias is C49-sd's and
C103's four lists were the atypical ones. pilot-v2's training differs from C49-sd's in five ways (#48): no round-rule
clock; deck-out wins paid 0; a league; 400 iterations; d 256 without the deck cross-attention; and, read from its
matchups file at 17:30 CT, decks drawn from 52 card names, every one among the 24 lists' 56. **What follows if it
passes its check (V6):** it can serve as a stronger diagnostic judge (P11 reads it on V2's mirror and deck 117), but
it can never seed the method: its card pool is the humans' choice (charter §1), and two of its other differences (the
clock, a deck-out win's payoff) change the game's definition, which is Evan's call. Row P12 tries the differences one
at a time from C49-sd against the recipe trained as long: deck-out wins 0, untimed, and (bench only) pilot-v2's
decks. If the card pool carries it, the method's version is a practice distribution drawn from level D's own climbing
decks (the coupled loop of Phase 3), not from human cards.

**V5 (#1286; 11-30 17:08 CT): the engine is not the cause; the bench is.** Today's engine replays C103's 10-27 bench
pair for pair (160 of 160 pairs' rates identical at both seeds), and the same weights read nearly flat there (+4
0.5095, +6 0.5095; -4 0.4272). So C49-sd wants about 6 more Energy at the lists against their field (D8b) and is
nearly indifferent to more in C103's mirror of four lists. What differs is the bench: the opponent (mirror against
field), the replacement rule (Trainers only against any non-Energy card; D8e running), the lists (four against
eight) and the type of Energy added. Rows D8g (the same copies against their own list and against the field) and D8f
(which field opponents make the extra Energy pay, against their Energy-removal cards; no games) split the first; the
ground-truth reading is the field's, since a metagame is played against a field.

**D8b stage 2 (#1284; 11-30 17:04 CT): distilling one-turn search did not move the ground truth's Energy count.**
The lists' best basic-Energy count above their own, E: C49-sd +5.91; arm 0 (the recipe, 16 more iterations) +4.84
and +5.40; arm 2 +5.87 and +6.02; arm 3 (seed 1) +6.08. Arm 2 minus arm 0 +0.82 cards (SE 0.47, same sign at both
seeds): R-stays; arm 3 minus arm 0 +1.24 (SE 0.60, one seed). If anything the target arms move the count away from the
lists, and the leaf drifted in every run (A216), so this reads "distillation toward a drifting one-turn leaf leaves
the bias", not yet "distillation cannot move it". **What decides the next step, written before they read:**
V5 (does today's engine reproduce the 10-27 neutral reading with these weights; if not, a pipeline fault comes
first); D8d (does the full-width searched judge itself want the extra Energy at the lists: if near the lists' count,
the policy failed to absorb what the search does and P7b and P8 are the route; if far, search does not fix it and the
value's long-run view, its training distribution (D8c: practice on Trainer-rich decks, another lineage, deck-out
wins paid 0) or the spec (charter A2, Evan's call) are next); D8e (whether the bias is Energy over Trainers or over
any card).

**A216 (11-30 16:22 CT): keep the leaf calibrated, and a rival reading.** V4's head left its calibration gate within
8 iterations on every trained trunk and the refits failed again by the end of stage 2, so P7 reads "distillation
toward a drifting leaf did not move the count". P7b is revised before any game: the outcome head is refit on each
run's last 4 iterations' games before every iteration's probes, its calibration is printed in every readout, a stage
whose head fails does not count, and the control is rerun under the same regime; P8 and P9 wait on the same
condition. The auditor's antithesis: the Energy bias is the lineage's (what C49-sd learned from training on the
loop's decks), not the lack of search. Rows D8c (older pilots as judges of the lists' Energy count, each first showing
a curved, not flat, response) and D8d (the full-width searched judge's slope) split it, and both are approved.

**P7 read between (#1277; 11-30 16:22 CT).** At stage 2 arm 2 stayed between (mass 0.011 and 0.015), and arm 3,
at its one surviving seed, kept the mass (0.100) and recovered its strength to within the A/A spread of arm 0's
(head to head 0.491 against 0.523, spread 0.085), but its entropy at those states stayed 1.45, about 0.85 nat over
arm 0's. No arm moved M_minus (0.44-0.48) or the tempo price at deck 117 beyond noise (about 1.1 SE). Row P7b runs
the bounded step written below (c = 5) against arm 0's runs, with an entropy readout that subtracts what reviving the
move alone would add: lifting a move from 0.01 to 0.1 at a two-way state already raises entropy from 0.056 to 0.325
nat (my arithmetic), so P7's flat +0.1-nat limit could not separate reviving a move from spreading the policy.

**P7 after stage 1 (#1274; 11-30 15:25 CT; interim, its bands are read after stage 2).** Mass on the searched-best
moves at held-out decisions (start 0.0016): arm 0 0.0064 and 0.0052; arm 1 0.0052 and 0.0054 (stopped); arm 2 (clip
20 on the incumbent advantage) 0.0102 and 0.0193, entropy unchanged, head to head 0.542 and 0.541; arm 3 (the
evidence-scaled target, clip 20) 0.079 and 0.093, past the 0.05 line at both seeds, but entropy at those states 1.72
against arm 0's 0.60 and head to head 0.459 and 0.413 (seed 2 stopped under 0.45). Its first iteration moved the
policy most (PPO's KL 0.237, then 0.02-0.07). So the evidence-scaled target does move the zeroed moves, as P.2 (b)
argued no step proportional to p can, and on present reads it moves too far in one step: c = 20 was chosen so that a
move at about 1e-9 could reach parity in a single iteration (P.3), which is a very large step in KL, and the policy
spread its mass rather than concentrating it. **If stage 2 reads "the mass, at a cost in strength"**, the next row
keeps the target and bounds the step, one setting varied: c = 5 (a move's odds gain up to e^5, about 148 times, an
iteration, so one at 1e-9 reaches odds of about 0.5, a probability near a third, in four iterations), or a per-state KL budget on the target (MPO's E-step,
not read for this design). Written before stage 2's read.

**P1b read between (#1272; 11-30 14:52 CT): horizon not shown, underpowered.** Against a passive opponent with the
clock on, Prizes by own turn 10 (list minus its 4-Energy copies) run -0.0560 under greedy (SE 0.0214, same sign at
both seeds), -0.0228 under one-turn and +0.0072 under two-turn top-4 search (SE about 0.035), two minus one turn
+0.0299 (SE 0.0443): monotone with depth and within noise past greedy. Only 8 deals a deck fit 30 minutes, so a real
step of +0.03 would need about four times the games. With the clock on, search does play for speed (deals with no win
before time: 0.34-0.36 greedy, 0.22-0.23 one turn, 0.20-0.21 two turns), as the clock change assumed. Taken by
default (row 115): no more P1b seeds unless D8d reads R-ceiling-far, where the horizon would have to carry the rest.

**P7 arm 1 stopped after stage 1 (#1266; 11-30 14:17 CT), as P.2 (b) predicted.** With every legal move as a
candidate but the incumbent soft target (clip 1), the policy's mass on the searched-best moves the held-out buffer
starts outside its top 4 reached only 0.0052 and 0.0054 (start 0.0016; an arm needs 0.05), with head to head 0.5373
and 0.5054 against arm 0's 0.5220: a full-width root alone does not bring the zeroed moves back; the step does or
does not (arms 2 and 3). Arm 0's two seeds differ by 0.058 in head to head, so the A/A spread is wide.

**Where the Energy count sits (D8, #1261; 11-30 13:50 CT): in the player.** Under C49-sd greedy the human lists'
own best basic-Energy count is about 3 cards above their players' choice (E +3.29 and +3.02 in the two fields;
five of eight lists at the +4 edge of the sweep, so possibly more), and the loop's decks want more too. The loop's
counts do not follow their attack costs (#1259). So no builder that follows this judge could reach the lists'
counts, and the route to the ground truth's 18 Energy runs through level P. What moves it so far: search halves the
gap (the lists' M_minus 0.459 greedy against 0.4854 under top-4; deck 117's tempo staples -0.087 against -0.047 under
full width). In the archive an older pilot (arm 0) sat at the lists' count (C103, #405), so the lineage that led to
C49-sd moved toward Energy. The ground-truth readout for P7, P1b and P8 is therefore each trained or searching
player's best Energy count at the lists (row D8b).
*[Sized 11-30 14:31 CT (D8b stage 1, #1269): on the range -4 to +8 the bias is about 6 cards, not 3 (E +5.91, 95%
+5.23 to +6.58; four of eight lists still at the +8 edge; only the Articuno list, already at 22 basics, sits near its
own count). That is the size of the loop's whole Energy excess over the lists (about 23 against 18): the judge the old
loop followed wants, at the human bodies themselves, about the excess the loop ended with. Row D8d asks whether the
full-width searched judge, the player P7 distils, still wants it; if it does, the one-turn chain cannot reach the
ground truth's count on its own.]*

**After P3c and S1 (log #1242, #1243; 11-30 11:40 CT). Width buys back about half; the rest is the leaf's.** At deck
117, the loop population's median-shaped deck, four basic Energy beat four of the lists' tempo staples by 0.087
under greedy; one-turn full-width search narrows that to 0.047 (D +0.0404, SE 0.0142, same sign at both seeds) and
top-4 to 0.070 (D +0.0171, mixed signs): R-narrows, as predicted. So the moves the policy has zeroed are part of the
limit (P.2 (b)'s premise holds where it matters for the count), and the gap that remains at full width is scored by
the same leaf. Search prices PlusPower and Item Finder higher while playing them less often than greedy (0.077-0.109
of turns legal against 0.176 for PlusPower): timing, not volume. At the Haymaker list one-turn search turns the
list's own 2 Oak and 2 Bill from a loss against 4 basic Energy into a gain (D +0.114, 3.7 SE, both seeds); at deck
117 the same swap is flat under both players. Separately, the long-clock deck-out survives search (S1, NULL: T 64
minus T 20 -0.083 under search, within 0.003 of greedy's; deck-outs end 38% of games at T 64), so row P4 (training
at longer clocks) is rewritten to run with its own control.

### P.1 The design in five lines

1. **Search inside the turn, learn the value at the turn's end.** Keep the network; at a searched decision try *every*
   legal option, finish the turn with the policy, and read the end-of-turn state with the value.
2. **A value over outcome classes** (win, win at time, draw, loss at time, loss), so either seat's expected points
   can be read from one output. The payoffs here don't sum to zero, so "minus the opponent's value" is wrong.
3. **A target scaled by evidence.** A searched move gains probability in proportion to how many standard errors it is
   ahead on paired deals, not in proportion to the probability it already has.
4. **The searched move is the move played** at searched decisions, so the games and the value follow the improved
   player.
5. **No new machinery for hidden information.** Re-deal what the mover can't see, share the deals across candidates,
   and let the continuing policy see only what a player would see.

### P.2 Why, from first principles

**(a) Inside a turn there is no opponent.** A turn is a run of 3-15 own actions ending in an end-of-turn state; the
simulator computes every such run exactly. Only what happens after the turn needs a learned estimate. So the
arithmetic of a turn (does +10 make this a knockout?) belongs to search and the long-run worth of a position belongs
to the value.

**(b) A move at probability zero needs a target that does not scale with its own probability.** Three update rules,
with the size of the push on a zeroed move's logit (my derivation from the loss in `rl/train.py`, lines 204-321):

| Update | Push on the logit of a move at probability p that the search finds best | At p = 0.0001 |
|---|---|---|
| Policy gradient (PPO) | p × advantage, and only when sampled | about 0.0001 × advantage |
| C49's soft target, π × exp(clip(advantage / τ, ±1)), fitted by KL | p × (exp(â) / Z − 1) | about 0.0002 |
| C137's hard target (cross-entropy to the best move) | 1 − p | about 1, also when the "best" is noise |
| Evidence-scaled target (below), 10 standard errors clear | target mass about 0.7 | about 0.7 |
| Evidence-scaled target, within 1 standard error | target ≈ the policy | about 0 |

So the incumbent soft target brings a zeroed move back slowly at best, even with every legal move searched: its
push is proportional to p, like the policy gradient's. **Prediction, written before P2 runs: P2's full-width arm
reads its null band on zeroed moves.** Two limits, from the auditor: this shows slow, not impossible (fitted exactly
each iteration, the same target multiplies p by up to e); and the evidence-scaled target is the same family, π ×
exp(·) with a larger clip, so it too scales with p: at clip 10 a move at 0.0001 gets about 0.7 but one at 0.000001
gets about 0.02. The clip therefore comes from P0's measured probabilities, and P7 separates the two things that
change (a larger step; a step measured in standard errors). The hard target can, but it commits fully to a noisy winner, which is what C137's
entropy rise looks like (#622). The project's bandit agrees: an exact mirror step lifts a 0.004 action to 1.0 and PPO
never does (#668-669, 20 seeds). In the literature, a Gumbel root gives a visited move at prior 0.0001 a target of
about 1.7% at its default scale and near 100% at ten times that scale, and an unvisited move keeps its prior (mctx
source, read; the example is the reader's arithmetic). No paper measures recovery of a zeroed move (report, §2).

**(c) Search evidence is paired and noisy, so scale by standard errors.** With the same re-deals for every candidate
(`crn`, #162), each candidate has a paired difference from a reference move on each re-deal. Its mean over its
standard error says how sure the search is. A certain win (every re-deal agrees: a lethal line) should move the
policy all the way; a difference inside the noise should move it not at all. Gumbel's rescaling by the range of Q
does the opposite when Q is noisy: the range of pure noise is stretched to the full step.

**(d) The payoff is not zero-sum.** At a time ending the two rewards are +1/3 and −1, or −1/3 each (read from
`env/game.js`), and the one-turn search scores a line as minus the opponent's value (`env/agents.js:442`; charter
fact 12, not yet measured: V4). Chess and Go engines predict outcome classes for the same reason: a scalar assumes a
draw is half a win (Lc0's WDL head, partly read; KataGo's win / loss / no-result head, partly read).

**(e) Improvements chain only if the games follow the improved player.** One-move search over a continuing policy π
estimates Q of π, and acting on it improves on π when the leaf value is right for π (the Gumbel paper's guarantee
has the same condition: "when action-values are correctly evaluated"; read through an extract). Two-move combinations
(Item Finder, then PlusPower, then attack) then appear over iterations: first the last link, then the one before it.
That needs the value and the games to track the improved player. C49-sd probes 5% of decisions and plays the raw
policy's move, so its value is the raw policy's. This also bears on holding a card: a value learned from a policy
that never uses a held card prices holding at nothing (`reports/Holding value credit assignment.md`).

**(f) Hidden information.** Both decklists are open; hidden are deck order, the opponent's hand and the Prizes. A
one-turn search whose continuing policy sees only the mover's own view cannot use a hidden card it shouldn't know, so
the classic fault of determinized search (strategy fusion: Long et al. 2010, abstract) doesn't arise at this depth;
averaging over re-deals is plain Monte Carlo over the draws (my argument, not a source). **Code check
(implementation, `env/game.js` 346-354 and `env/agents.js`):** the searcher's own continuing moves read its own view
of the re-dealt copy; the other seat's decisions inside a line, and the leaf, read the other seat's view of that
copy, which includes its re-dealt hand. That is as it should be: no choice of the searcher uses a hidden card, the
other seat is modelled as knowing its own hand, and a value read from the other seat's view of a sampled world,
averaged over worlds sampled from what the searcher knows, is the searcher's expectation. It adds variance at 4
re-deals (one more reason for standard errors), not bias, as long as the re-deal samples what the searcher could
believe. What it ignores is what the opponent's play reveals about their hand. Public-belief search (ReBeL: 90 DGX-1 machines for poker, extract) is out
of reach. How many re-deals are enough is unmeasured at small budgets (Magic: 20-100 at 10,000 simulations, partly
read), which is one more reason to scale the target by the standard error and not fix a count.

### P.3 Parts

| Part | Purpose | Shape and parameters | Cost |
|---|---|---|---|
| Trunk: the token pointer network, unchanged | State and options; nothing in the record says it binds (H56 inconclusive) | d 256, 4 token layers, 8 heads, 1 deck layer, 1 cross block; 4,286,466 parameters (charter fact 6) | as now |
| Outcome head | Each seat's expected points from one output | The value MLP's last layer goes from 256→1 to 256→5: +1,028 parameters (4,287,494). Classes from the mover's view; own points = p · (1, 1/3, −1/3, −1, −1), the other seat's = p · (−1, −1, −1/3, 1/3, 1). Loss: cross-entropy on the game's outcome | none at inference |
| Full-width root | Every legal option gets a measured value | At a searched decision with L legal options: all L on 2 shared re-deals, the better half on 2 more, then doubling to 2 finalists (sequential halving); the policy's own first choice is the reference and is never dropped. L = 8: 32 lines; L = 16: 80 lines | a line is about 4 network calls (estimate; V3 measures) |
| Line | Finish the turn | The candidate, then the policy's greedy move to the end of the mover's turn (`horizon` 1, `maxSteps` 40), then the outcome head read for the searcher's seat | as the current search |
| Evidence-scaled target | Mass in proportion to evidence | x = candidate minus reference on each shared re-deal; t = mean(x) / max(s / √n, 0.01); target ∝ π × exp(clip(t, ±c)); a dead band if P6 sets one (t below it moves nothing); loss KL(target ‖ π) on searched rows | none |
| Acting on the search | Games and value follow the improved player | At a searched decision the move is sampled from the target; those rows are left out of PPO's policy term (its ratio would use the wrong probability) and are trained by the KL only | none |
| Search rate | Enough targets per game | First tests keep C49-sd's 5% of main-phase decisions. 25% is row P9 (KataGo trains its policy only on its fully searched 25%, extract). Searching prompt decisions too is a later change with no row yet | sets the stage's game count |

**The standard error.** s is one sd per decision, pooled over every candidate's paired differences around that
candidate's own mean: s² = Σ_a Σ_j (x_aj − mean_a)² / Σ_a (n_a − 1). With L candidates on 2 re-deals each it has at
least L − 1 degrees of freedom (7 at L = 8), not the 1 a per-candidate t would have; with 1 degree of freedom
|t| ≥ 10 happens by chance about 6% of the time (the auditor's arithmetic), so a per-candidate sd is ruled out. A
decision with fewer than 4 pooled degrees of freedom gets no target.

**The clip c** is ln(1 / p) rounded up, where p is the lower quartile of the policy's probability on searched-best
moves outside its top 4 (the full-width cell owed after V4; 10 if p is about 0.0001): a move at that p reaches
parity in one step only when it is c standard errors clear. The lower quartile replaces the median the first draft
had, because P0 shows these probabilities are two-sided (usually near zero, sometimes high), and a cap only has to
cover the near-zero side; where a move already has mass the step is set by t, not by the cap. It is set once,
before P7, and the same c is used in P7's arms 2 and 3. No constant is tuned on the lists, and no
part names a card or a card type.

### P.4 Cost per run

**Measured by V3 (log #1182, 14 workers, C49-sd's practice matchups, clock 20-45), replacing the estimates below.**
A full-width root has 8.2 options a searched decision and at least 3.58 network rows a line; a game has 48.7
searched decisions; games a second are 133.66 greedy, 3.56 with the top-4 search and 1.58 full-width at every
searched decision; training is 85 s an iteration of 2,010 games. The forward pass is 59-77% of wall time, so cost
scales with network rows. From those numbers (my arithmetic, not a measurement): a full-width searched decision
costs about 13 ms of wall time, so an iteration of 2,010 games takes about 160 s at a 5% search rate and about
415 s at 25%. **A 30-minute stage is then about 22,000 games and 54,000 searched decisions at 5%, or about 8,700
games and 106,000 searched decisions at 25%**; 100,000 games at 25% is about 12 stages. V3 also found the search
moves off the policy's first choice at 0.448 of searched decisions on 4 re-deals: far too many for all to be real
improvements, which is the case for scaling the target by standard errors (P.2 c) and for P6 before any training.

*The estimates written before V3 (kept for the record; they were about 5 times too dear):*

Read from C49-sd's last iteration: 36,128 decisions in 32.4 s at 4 workers, about 1,100 decisions a second with no
search. A full-width search at L = 8 is about 32 lines × 4 calls = 130 decisions' worth. At C49-sd's 5% of
main-phase decisions (the rate the first tests keep) a game is about 5 times dearer: about 4 games a second, **about
7,000 games and 14,000 searched decisions in a 30-minute stage**. At 25% (row P9) it is about 20 times dearer:
about 1 game a second, about 1,600 games and 15,000 searched decisions a stage, against about 11,000 games for
C49-sd's recipe.
Each searched decision yields a paired read on every legal move, where a PPO sample yields one move and a whole-game
result. 100,000 games would be about 60 stages. If V3 shows a line costs more than this, the rate drops before the
root narrows.

### P.5 Build steps, each with its check

1. Outcome head fitted on stored rollouts with the trunk frozen (this is V4's head). Check: its expected points match
   the scalar value where no time ending is likely, and it is calibrated by class on held-out games.
2. Search reads the leaf for the searcher's seat (V4). Checks: V4's bands; and, in the code, that the continuing
   policy and the leaf read the mover's observation and never the re-dealt hidden state (P.2 (f) rests on it).
3. Target validity, evaluation only (row P6). It tests whether the leaf ranks moves; it cannot show that training on
   such targets keeps strength, which is P7's head-to-head. No training is built on a target that fails it.
4. The evidence-scaled target in the trainer, as a small new module. Checks: on a stored buffer the target equals the
   policy where |t| < 1 and reaches 0.5 or more where t ≥ c; the overfit test of #1147 repeats; **a null check**: a
   duplicate of the reference move entered as a candidate on its own independent re-deals shows |t| ≥ 2 in about 5%
   of decisions and |t| ≥ c in essentially none (the nominal rates for the pooled degrees of freedom).
   *[Two of these checks were wrong as written; corrected 11-30 12:52 CT after implementation's build notes (#1250).
   (i) With no dead band (P6 set none), π × exp(clip(t, ±c)) moves a log-probability by up to 2 where |t| < 1, so
   the target does not equal the policy there; the check is that the target applies the formula exactly (log-ratio
   within ±2 where |t| < 1; a candidate with t ≥ c, policy probability at least e^-c and no other candidate above 0
   reaches 0.5). P.2 (c)'s "within 1 standard error the target ≈ the policy" holds only relative to the large steps.
   (ii) A duplicate of the reference on the shared re-deals scores identically (t = 0), and on independent re-deals
   it carries the deal's luck that sharing removes from every real candidate, so its |t| exceeds the nominal rates by
   construction. The null is a sign-flip: each candidate's paired differences get random signs, and |t| ≥ 2 must
   occur near the nominal rate for the pooled degrees of freedom, |t| ≥ 20 essentially never; arm 3 is gated on it.]*
5. Rows P7 (the step, then the unit), P8 (acting on the search) and P9 (the search rate), one setting at a time.

### P.6 Strongest alternatives

- **No search in training, just more games (charter A1).** The learned Hearthstone and Legends of Code and Magic
  agents use one policy over single actions with an end-turn action and no search; one dropped information-set search
  because it "produces less samples under the same resource budget" (Xi et al., read through an extract), and the
  Hearthstone agent ran on 24 V100s and 5,856 cores (Xiao et al., extract). At one GPU the samples are the scarce
  thing and (b) still holds for a zeroed move. Row P5s tests this directly.
- **A Gumbel root with 2-4 simulations.** Far cheaper per decision and proven on board games (learns 9x9 Go with 2
  simulations; extract). It visits only moves sampled from the prior, so a zeroed move is almost never visited. It is
  the right root once nothing is zeroed, and the cheap steady state to move to.
- **Search over whole turns** (beam or evolution over action sequences). It would find two-move combinations at once.
  The only direct comparison (Hero Academy) is an abstract with no numbers and a hand-set evaluation. Kept as the
  fallback if (e)'s chaining is too slow.
- **Two-turn search as the target.** The archive has no plain two-turn cell. C194's 0.5008 (SE 0.0069, #979) and
  C193's 0.4743 came from a root of the policy's top 3 plus every legal Trainer play (the cells' headers, read by
  the auditor, A213 addendum 1): a card-type rule that charter §1 keeps out of the method. A plain two-turn top-4
  cell is now part of row P3. Decide after it and V4.

### P.7 What would refute this

- **P0** finds that C49-sd itself has not zeroed the tempo plays: the diagnosis in (b) is about other pilots.
- **P6** finds that the search's confident choices don't win paired playouts to the end of the game: the leaf value
  can't rank in-turn moves, so no target built on it helps, at any root width (the auditor's rival in A211).
- **P7**: no arm puts mass on zeroed-best moves (the target's form is not the lever); or an arm does and loses head
  to head by more than the A/A noise at both seeds (training on these targets costs strength, as #103-#106 did: the
  auditor's rival holds); or the incumbent target with the larger clip does as well as the evidence-scaled one (the
  step size is the lever and the standard-error machinery is dropped).
- **P2**'s full-width arm with the incumbent soft target *does* revive them: the derivation in (b) is wrong.
- **P5s** still climbs at stage 4: scale alone is a lever and this design is not needed for it.

### P.8 Left out, and why

Public-belief search (cost). Weighting re-deals by the opponent's past play (unmeasured need; later). A new trunk (no
evidence it binds). Training on searches of the true hidden state, as AlphaZe** does early on (extract): that is
learning from an oracle (Evan's row 60). Any hand-written evaluation or opponent.

### P.9 Sources (as the report tags them)

Danihelka et al. 2022, Gumbel AlphaZero / MuZero (extract of the full text); mctx `qtransforms.py`, `policies.py`
(read); Grill et al. 2020 (extract; figures only); Muesli (extract); KataGo (extract, partly read); MiniZero
(extract); Xi et al. 2023 and Xiao et al. 2023 (extracts); Cowling, Ward, Powley 2012 and Cowling, Powley, Whitehouse
2012 (partly read); Long et al. 2010 (abstract); ReBeL (extract); AlphaZe** (extract); Lc0 WDL blog (partly read);
Justesen et al. 2018 (abstract); Mei et al. 2020 (snippet). Not read: MPO / V-MPO, the Gumbel paper's Appendix D,
afterstate literature. Project evidence is cited by log entry.

---

## §D. Level D, the deck builder (lean pass, 2026-11-29 22:33 CT). Status: cleared by the auditor for build step 1 (A213 addendum 3); D5 between, D6 R-carry at r 10, D6b R-not-clock, D2 effect, T2 R-no-rank; D7 (the first cycle) running since 11-30 12:04; round R2's outside reading runs from 11-30 12:17 CT (log #1202 held it on usage)

No outside source was read for this section. It rests on the project's measurements since the relaunch and on the
archive, cited by log entry; the arithmetic is mine, from D1 and V3, printed by a script. Notes:
`research_notes/R2 level D deck search/prethesis.md` (this section replaces it where they differ: the saving is 2.5
to 8 times, not 15).

**What it is built on (all C49-sd greedy, clock 20-45, measured).**

- **D4 (#1209).** On the loop decks' own bodies, swapping their filler Trainers for the lists' staple Trainers is
  worth +0.0559 (SE 0.0039) against the loop's own field, in every block of seeds. By body: +0.1257 for 9 cards and
  +0.0805 for 20 on deck 74, +0.0273 for 15 on deck 160, −0.0020 for 22 on deck 31. So under this judge (C49-sd's
  greedy play, not the old loop's own pilot) a builder at decks 74 and 160 stood on an uphill of 0.2 to 1.4 points
  of win rate a card (my division), and at deck 31 on none.
- **D1 (#1185).** One swap decision needs about 2,400 position-coupled games for 2 SE at a 2-point price. The old
  loop gave a candidate about 8 (charter fact 7), and its 1 SE winners re-tested positive 49.6% and 48.0% of the
  time (C151 #679): a coin.
- **V3 (#1182).** A 30-minute stage is 240,588 greedy games, 6,408 with top-4 search, 2,844 full-width.
- **P3b (#1204).** The lists' edge over their near-copies is 0.038 larger against the lists than against the loop's
  decks: what a card is worth depends on the field.
- **D5 (#1217, added 23:22 CT).** Along random orders from a loop deck to its mirror the block's gain is measured
  again (+0.0524, SE 0.0077) and the curvature is +0.0009 (SE 0.0066): between by the bands (its interval reaches
  0.0140 against a line of 0.0131), with no sign that the gain arrives late. What moves a segment's gain is which
  cards it holds: from −0.045 to +0.106 across orders on the same body. So a block is not a sum of equal shares; a
  few cards carry it and some cost. That is the case for pricing cards one by one, and D6's rebuilt blocks are now
  the additivity test.

**After D6 and D6b (log #1223, #1224; added 11-30 09:10 CT).** The price list works as designed at deck 74: at r =
10 an in-price's SE is 0.48 of single swaps' at equal games, and the list rebuilds both of D4's certified blocks
within 2 combined SE at r = 1, 5 and 10, so single prices add up on this body (D.2 (c) holds here). What it prices
confirms D.2 (f)'s warning: under C49-sd greedy, of the lists' nine staples only Professor Oak and Bill beat a random
slot, one more Lightning Energy beats the other seven, and that preference is the same at T 20 and T 45 (D6b: R-not-
clock, 2 SE of the difference 0.0016). Deck 74 itself is 5 Pokémon, 34 Trainers and 21 Energy (4 Electabuzz and an
unplayable Wigglytuff): its taste is for its attacker's own Energy over tempo Trainers it does not play. Row P3c asks
whether a searched judge keeps that taste, now at the population's median-shaped deck 117 (A214 addendum 1); row D7
runs the first cycle under greedy. **D2 (#1229)** adds that the shuffle prices a deck's own cards at no cost: which
cards land in the first 20 of a game's order ranks deck 74's 25 names like D6's swap prices (rho +0.905; +0.827 on
games that share nothing with D6). So the out-price half of a swap comes free from the base deck's own games, and
the variants are needed only for the cards the deck lacks (design §T). **T2 (#1235)** then found that the player's
value does not rank those cards (rho +0.197), so line 4 of D.1 is void on present evidence: the variants try
candidates uniformly, and D3b is dropped.

**A lead, not a finding (11-30 12:10 CT): the Energy count may follow the body.** Every player measured so far puts a
deck's best basic-Energy count at or a little above the deck's own. The lists, under greedy, practice, top-4,
full-width and two-turn search alike, lose slightly to their copies with 4 more Energy (M_minus 0.42-0.49) and beat
their copies with 4 fewer clearly (M_plus 0.55-0.64; V2, V4, P3, K1 #1247). Deck 74 (21 Energy) would take one more
Lightning over an average card (D6b: +1.6 and +2.0 SE). Deck 117 (23 Energy) keeps its Energy over the lists' tempo
staples even under full-width search (P3c). Practice that cuts the lists' deck-outs from a fifth of games to 2-7%
moves their price by only +0.02 (K1). Read together: this judge carries a mild bias toward Energy (a few cards) at
every body, and the loop's large excess (about 23 against the lists' 18) sits mostly in its bodies, whose attackers
need it. If so, a single-card cycle from the loop's decks keeps their Energy, and the route to the lists' count runs
through moves that change the body: a Pokémon line with the Energy its attacks need, which single-card prices cannot
see (a Stage 1 without its Basic is dead, so its price is near zero until the line is whole). D7 shows where a
single-card cycle goes; round R2 reads on moves built from the rules' own prerequisites.
*[Refuted 11-30 13:50 CT by D8 (#1261) and its decklist diagnosis (#1259): under C49-sd greedy the lists' own best
basic-Energy count is about 3 cards above their own (E +3.29 and +3.02 in the two fields, intervals above +2; five of
eight lists at the +4 edge, so possibly more), and the loop's decks carry 18-20 basics whatever their attack costs,
their excess over the lists' cost fit shrinking from +7.9 to +1.7 as cost rises. The count does not follow the body;
the judge wants Energy everywhere. My lead read the M_minus and M_plus numbers as "a few cards" without measuring
an optimum; D8 measured it.]*

### D.1 The design in five lines

1. **The unit is a price list, not a comparison of two decks.** For one base deck and one field: what one more copy
   of each card in the pool is worth, and what each card in the deck is worth. A deck is finished when no swap has
   a positive price.
2. **Every game prices many cards.** Each game is played by a random variant of the base deck (r cards swapped at
   random), and one regression over all the games prices every card at once.
3. **Decisions wait for evidence.** The estimates are shrunk together; the swaps whose intervals clear zero are
   applied as one batch, and one coupled test of the new deck against the old confirms the batch; a card whose
   interval is below zero is dropped, and the rest are raced.
4. **The player's knowledge enters as proposals, never as decisions** (§T, after R3): its value at draw events sets
   how often a card is tried; the games decide.
5. **The field is the population:** a few deck seats, each priced against the others, the same games serving as
   the payoff matrix. Not before one seat passes its bench.

### D.2 Why, from first principles

**(a) Level D is estimation before it is search.** One game is one noisy result (sd 0.47, from D1's unpaired SE).
The cards worth finding are worth 0.2 to 1.4 points each (D4). A rule that moves on a handful of games moves on
noise, and the archive measured that directly (C151). So the builder's first product is a price with a standard
error, and its design question is games per price.

**(b) One swap a game wastes the game.** A game that tests swap A says nothing about swap B. If each game carries r
random swaps instead, every game informs r prices. For K candidate cards the SE of each price is about
sd / sqrt(N × (r / K)(1 − r / K)), against 0.351 × sqrt(K + 1) / sqrt(N) for coupled single swaps that share one
base game per deal (D1's coupled SE). Games for an SE of 0.005, which is 2 SE on a 1-point card:

| What is priced | Coupled singles, shared base | Variants, r = 5 | Variants, r = 10 |
|---|---|---|---|
| 40 candidate cards | 202,050 | 80,100 (50,944 if D1's same-seed factor holds) | 46,725 (29,717) |
| all 277 cards in the pool | 1,369,995 | 494,279 (314,362) | 251,768 (160,124) |

**What a cycle resolves** (script-printed estimates; added on the auditor's review). A swap is an in-price minus
an out-price, so one greedy stage over all 277 cards at r = 10 gives a swap an SE of about 0.0056: it resolves
swaps worth about 1.1 points, like the cards of Clefable's block (1.4 a card), and nothing finer. Single swaps
need about six stages for the same list. Racing helps: one more stage on the 40 surviving candidates resolves
about 0.7 points, and cards like those of Sponge's block (0.4 a card) take about three more, so about four stages
a cycle. Cards worth 0.2 points (Electabuzz / Mr. Mime's block) would take 14 stages and are out of reach as
single prices: they can only come in as part of a batch whose sum is tested (D.3). The saving over coupled singles
is about 2.5 to 8 times, and it is bought with an assumption.

**(c) It assumes prices add.** With r swaps in a game, each price is measured among r − 1 other changes. If a
deck's value sits in sets of cards, that understates it. D5 measures this on D4's certified path, and row D6
measures it directly (the same prices at r = 1, 5 and 10). The batch test in line 3 is there so that a wrong
additive price can cost games but not a wrong move, and it re-tests additivity at every cycle.

**(d) Shrink, because the best of 277 noisy numbers is noise.** Most cards are worth about nothing in a given deck.
At 2 SE, 277 prices give about 6 false positives a cycle by chance. Shrinking the estimates toward zero with a
variance fitted from the same data, and then testing the batch, keeps the winner's curse (ledger H24) out of the
deck. Placebo columns (labels for swaps that change nothing; no games) sit in every fit: their share beyond 2 SE
says whether the fit's standard errors are right.

**(e) Prices at a deck, not card values in general.** The archive built deck-free card tables from games of random
decks. They picked strong Pokémon bodies (C170 #768, C171 #787), found only 2 Trainers that beat a basic Energy by
2 SE (C165 #756) and, as pooled proposals in the loop, added Pokémon everywhere (C150 #682). A draw or search card
is worth what it finds, so its price in a random deck may say little about its price in a real one. That is an
argument, not a measurement: D4 prices the staples at the loop's own decks (+0.056 a block), and no price from
random decks under the same judge exists to set beside it. The additive form did predict deck scores (C165: 0.70,
0.41, 0.08 against 0.72, 0.39, 0.07), so keep the form and anchor it at a deck.

**(f) Level D can only afford the raw policy as its judge.** A price list is a stage of greedy games; the same list
is 37 stages with top-4 search and 85 full-width. So level P has to deliver a policy that is strong without search
(what §P trains for). Until then level D's result carries the greedy judge's known fault: it prices 4 Energy above
the lists' last 4 Trainers at every fixed clock over 20 (S0b #1207: 0.47 at T 30, 0.43 at 45, 0.40 at 64).

### D.3 Parts

| Part | Purpose | Shape and parameters | Cost |
|---|---|---|---|
| Variant sampler | Every game carries r prices | Base deck of 60; r slots drawn uniformly, each given one copy of a card drawn from the candidate set with known probabilities (uniform at first); legal decks only; the variants of a block share a deal seed, moved cards at the replaced positions | none |
| Games | The only evidence | A variant against a field deck, the frozen raw policy on both seats, result 1 / 0.5 / 0 | 134 games/s (V3) |
| Price fit | An in-price per candidate card, an out-price per card in the deck | Linear regression of the result on count changes: up to 277 in-columns, about 25 out-columns, one column per field deck, deal-block effects, placebo columns; SE clustered by block; two shrinkage variances. About 320 numbers on 10^5 games | seconds, CPU |
| Decision rule | No move on noise | A swap (c in, j out) scores in(c) − out(j). The swaps above 0 by 2 SE are applied together. One test of the new base against the old on fresh shared deals must put the batch above 0 by 2 SE, and its gain is set beside the sum the list predicted (an additivity check every cycle). A card added wrongly shows as a negative out-price in the next list. Drop a candidate whose in-price is below 0 by 2 SE; race the rest | about 900 games for a 5-point batch, 5,600 for a 2-point one (D1's same-seed SE) |
| Cycle | Climb | Price, apply, re-price at the new base; stop when a full list has nothing above 2 SE | about a stage (estimate) |
| Seats (later) | The mixture | 8 to 12 base decks from random starts, each priced against the others' current and past decks | not costed yet |

There is no network and no card type in any part. A network enters level D only through §T's proposals.

### D.4 Cost per run

One cycle at one deck with all 277 cards as candidates at r = 10: about 250,000 greedy games for an SE of 0.005
on an in-price (an estimate from D1 and V3; one stage alone on the machine), plus 1,000 to 6,000 for the batch
test. Early cycles from a random deck should be far cheaper, because a missing Basic or an off-type Energy is
worth tens of points. The last points are dear: halving the SE takes four times the games.

**To the goal (an estimate with a wide margin; D7's measured cycles replace it).** From a random deck one seat
needs perhaps 5 cheap cycles and then 5 to 10 racing cycles of 2 to 4 stages each for the cards worth 0.4 to 1.4
points: 15 to 45 stages, 8 to 23 hours of greedy play alone on the machine. Eight seats one after another would be
3 to 8 days. Three things could cut that, none measured: a game between two seats prices both decks (2 times);
the player's value narrowing 277 candidates to about 40 (§T; about 5 times at the same resolution); pooling a
card's price across seats. Even so the population is a matter of days on this machine, and a search judge is out
of reach by a factor of 37.

### D.5 Build steps, each with its check

1. Sampler and fit as one small module, evaluation only. Checks: on one of D1's planted swaps (a card replaced by
   an unusable Energy) the fit's price agrees with D1's coupled price within 2 combined SE; a null column (a card
   swapped for itself) is inside 2 SE.
2. Row D6: the same 40 candidates priced at r = 1, 5 and 10 on deck 74, where D4 certified two blocks.
3. Row D7, written after D5 and D6 read: cycles from the loop's own decks against the loop's field, with the
   lists used only to score the result.
4. Only then the seats.

### D.6 Strongest alternatives

- **Coupled single swaps with a shared base, raced.** No additivity assumed; 2.5 to 8 times the games. It is D6's
  r = 1 arm and the fallback if larger r is biased.
- **A deck-sampling policy trained on results** (the old draft head). In expectation it follows the same main
  effects, but it takes them a few games at a time with no standard error, so it drifts on noise and on base rates
  (ledger H27, H30). The price list is that estimator done as statistics.
- **A learned surrogate from deck to win rate** that proposes whole decks. It can hold interactions; it needs far
  more games and is biased (ledger H69, inconclusive). The route if D5 and D6 say prices do not add.
- **Block moves.** D4 shows a block pays, but nothing human-free names a block yet. Returns if D5 reads R-sets.

### D.7 What would refute this

- D6's rebuilt blocks fall short of D4's measured gains beyond 2 SE (at r = 1: single prices do not add up; at
  larger r only: the variants' context): singles with racing, or pair terms. D5 read between with curvature near
  zero (#1217), so it does not point to sets.
- D6's SE at r = 5 is not at least 30% under r = 1's at equal games: the saving is not there.
- D7: cycles from deck 74 do not recover half of its certified +0.126 within three stages (the 1.4-point cards),
  or do not reach +0.126 within eight (the 0.4-point cards of Sponge's block included): the estimator is not the
  binding fault.
- What a working builder should show first under this judge at the 20-45 clock: the staples found and the Energy
  count still high. Staples not found is level D's fault; Energy high with the staples found is level P's (f).
  Row D6b asks whether that price of Energy is the long clock's (S0b has the lists level with their Energy copies
  at a fixed T 20).

### D.8 Left out, and why

Whole-deck generators and learned surrogates (no evidence yet that prices fail to add). The Prize cards as a free
with-and-without contrast for the cards in a deck (a copy set aside as a Prize is out of the game by chance; it
waits for R3, with row D2). Prices that depend on the opponent (with the seats). Anything that reads the lists.

### D.9 Sources

Project measurements by log entry: D1 #1185, V3 #1182, D4 #1209, P3b #1204, S0b #1207; from the archive C150 #682,
C151 #679, C165 #756, C170 #768, C171 #787 and ledger H24, H27, H30, H69 (headings read 11-29, not the full
entries; the auditor opened #679 and #682, which hold as cited, and corrected my wording of #756). Factorial
screening and shrinkage are textbook experimental design, written from memory and not read for
this pass. Outside reading for this section is round R2, held (log #1202): its three angles are in the notes file.

### D.10 After round R2 (11-30 12:15 CT): moves that change the body, and the population

Report: `reports/R2 body moves and noisy populations.md`; notes: `research_notes/R2 body moves and noisy populations/`
(three Haiku readers, a Sonnet writer). Its headline: none of the three questions has a published answer at a
per-game sd of 0.47, so each is a measurement here.

**Body moves, defined by the rules alone.** A block is a card together with what the rules require for it to be
usable: an evolved Pokémon with its earlier stages (the engine's evolves-from links), an attacker with one basic
Energy of a type its attacks need; for Magic, a card with lands of its colours. No human list names a block, and the
same definition applies to any game whose engine states prerequisites. In the price list a block is one candidate
column (in together, replacing as many random slots), so the fit prices it beside its own cards; the block's price
minus the sum of its cards' single prices is the interaction a single-card list cannot see (a Stage 1 alone is
dead). Evidence: linkage learners (DSMGA-II, GOMEA) save 3-8 times the evaluations on compact-block benchmarks and
lose about 20 times where blocks are not compact (partly read), none was tested under noise, and dependency-closure
moves in software product lines are shown to keep configurations valid, not to cross valleys (abstracts, snippets).
So block moves are a hypothesis for one paired test, written as a row after D7 and D8 read: D8 says whether the
Energy excess is the bodies' (then body moves are the lever), D7 whether single-card cycles climb at all.
*[After D7 and D8 (13:50 CT): D8 read R-judge, so body moves are not the lever for the Energy count; and D7's
single-card cycle changed the body anyway, adding 12 Basic Pokémon one card at a time. Block moves stay a hypothesis
for evolution lines only (a Stage 1 is still priced near zero without its Basic); no row now.]*

**The population of seats, priced by the same games.** At sd 0.47 a matchup needs about 945 games for ±3 points and
3,850 a side to separate two matchups 3 points apart (the notes' arithmetic, checked); a 10-seat population at ±3
points is about 42,500 greedy games, under 6 minutes at V3's rate. So the seats stage is affordable under greedy,
not under search. Allocation should chase the unresolved matchups (ResponseGraphUCB's bound scales as 1/Δ² with the
smallest gap; Rowland et al. 2019, read at section level through a summarizer). The meta-solver: alpha-Rank, read
with bootstrap resamples of the payoff matrix, kept only where its ordering is stable (a Nash support of a noisy
matrix can flip; PSRO with noisy payoffs has no published analysis). A stop rule from the report: if at about 950
games a pair the bootstrap 95% regret bound of an 8-seat equilibrium exceeds about 3 points, the population stage
waits.

**Resource counts.** The only first-principles model found is Karsten's Magic land regression (about 19.6 + 1.9 ×
average mana value for 60 cards, minus about 0.28 per cheap draw spell; snippet, the page itself did not open): in
Magic the resource count follows the costs. Nothing comparable exists for Pokémon Energy, no study measures how flat
win rate is around the best count, and none reports automated builders over- or under-shooting resources. Row D8
measures it here: each body's best basic-Energy count against its own, the lists and the loop's decks side by side,
with the lists' Energy count fitted against their attack costs as a diagnosis.

### D.11 After D7 (11-30 13:15 CT): the cycle climbs, but its sum of prices does not hold over a large step

D7 (#1254) ran the first cycle at deck 74 and read R-cycle-fails by its bands: the 15-swap batch confirmed +0.2134
(SE 0.0082, 26 SE; above D4's certified block on this deck, +0.126) against a predicted +0.4950, a ratio of 0.43. The
prices themselves hold: a batch picked from either seed's list alone keeps 1.02 and 1.15 of its prediction on the
other list, and the two lists rank 273 candidates at +0.614. So the fault is the step, not selection on noise: fifteen
marginal prices taken at a deck with 5 Pokémon were summed into a move to 17 Pokémon, where the twelfth Basic is worth
far less than the first. The direction matched what D.7 wrote before the run: Professor Oak came in, the tempo staples
did not, and basic Energy did not fall (21 to 22); the cycle also added 12 Pokémon and cut Trainers from 34 to 21,
which for this Pokémon-starved deck is the climb D4 certified seen from the other side.

**Design change (pending D7b): a trust region.** Each cycle applies only the best k swaps, confirms them on fresh
coupled deals, and reprices at the new base. The step adapts to the confirmation ratio ρ = confirmed / predicted:
k doubles when ρ ≥ 0.75, halves when ρ < 0.5, and stays otherwise (start k = 4, at most 15). This is the textbook
trust-region rule (my framing, not a source read for this pass) and needs no card type. Repricing need not cost a
full list: a targeted list over the last list's top 40 candidates plus a fresh random draw from the pool costs about
47,000 games for an in-price SE of 0.005 (D.2's table), six minutes greedy. Row D7b measures the ratio at k = 2, 4
and 8 from D7's own lists, with no new list: if small steps confirm and large ones do not, the trust region is the
cycle; if even k = 2 falls short, the prices are inflated and the fit is the fault.

**D7b read R-step (#1266; 11-30 14:17 CT), so the trust region is the cycle.** Confirmed against predicted, by
swaps applied: k 2 +0.1403 against +0.1188 (ratio 1.18, SE 0.082); k 4 +0.2119 against +0.2159 (0.98, SE 0.049);
k 8 +0.2023 against +0.3419 (0.59, SE 0.030); k 15 +0.2134 against +0.4950 (0.43). The real gain plateaus near +0.21
by k 4, and the Pokémon count runs 5, 6, 7, 11, 17 at k 0, 2, 4, 8, 15: the prices are right for small steps and the
first swaps are even under-predicted (the shrinkage is cautious), while later swaps in one batch add nothing because
they spend the same shortage. So a cycle starts at k = 4 and reprices; row D9 runs the climb from deck 117 for up to
four cycles, with the prediction written before the run that this judge's climb does not lower the Energy count.

**D9b (#1316; 11-30 21:26 CT; seed 1, a lead): against D0's loop field the climb from deck 117 goes Energy-heavy under
either judge, and my prediction for pilot-v2 failed.** C49-sd's climb (3 cycles; the stage time cut the fourth) ended
at 13 / 16 / 31 with basic Energy 22 to 24; pilot-v2's (4 cycles, every batch confirmed, ratios 1.26, 1.02, 0.56, 0.71,
cumulative gain +0.6725, SE 0.0057) at 12 / 16 / 32 with basic Energy 22 to 28. I had written that under pilot-v2 the
climb would add Trainers at least as often as Energy (P11: it is indifferent there between the tempo staples and basic
Energy); it took Trainers from 24 to 16. The swaps show how: each climb first rebuilds the body, strong Basic Pokémon
(Lickitung, Scyther, Electabuzz, Tauros, Mr. Mime) in for the promo Pikachus and off-plan Pokémon, then fills the
slots of weak cards (Clefairy Doll, Devolution Spray, Mr. Fuji, Mysterious Fossil, Goop Gas Attack, and under C49-sd
four Computer Search) with basic Energy, Double Colorless and Energy Removal, the draw cards coming in only under
C49-sd (Oak, Bill). Both endpoints are 32 cards from their nearest list, down from 41. Each endpoint fits its judge:
against the 24 lists C49-sd's scores 0.7271 under C49-sd and 0.4677 under pilot-v2, and under pilot-v2 its own endpoint
is level with the lists (0.5031). So the count a judge wants at the lists (E) and the direction a climb takes from a
loop deck against a loop field are different quantities: the climb differs from D8's bench in the field and in the
body. Row D9c (A218 note, RESEARCH CALL 2) varies the field alone, pilot-v2's climb against the lists' field: if it
stays off the Energy-heavy shape, the loop's excess is its field's, and level D needs a field that co-evolves toward
strength (the seats, D.10) as well as a better judge.

**D9c (#1334; 12-01 09:45 CT; seed 1, a lead): the field carries about half of the drift, and my second prediction
for this climb failed.** Against the 24 lists' field pilot-v2's climb from deck 117 confirmed every batch (ratios 2.34,
1.69, 1.34, 0.97; cumulative gain +0.5433, SE 0.0063) and ended at 12 / 19 / 29, basic Energy 22 to 25 and Trainers 24
to 19, 31 cards from the nearest list, against D0's field's 28 and 16: between, no claim. I had leaned R-field (basic
Energy at or below 22). On both climbs from deck 117 I have underestimated how much Energy a climb adds under these
judges. The path again rebuilt the body first (Lickitung, Scyther, Mr. Mime, Gastly in for Mr. Fuji, Goop Gas Attack,
Devolution Spray and the promo Pikachus), then added Double Colorless, Energy Removal and basic Energy for off-plan
Pokémon. The split reads roughly additive: the field adds about 3 basic Energy (28 against 25), and what remains
against the lists' own field (+3) is about pilot-v2's own excess at the lists (+2.87, D8c). That fits the judge
carrying the rest, at one seed. Under pilot-v2 the endpoint climbed against the lists beats them 0.6010 (D9b's 0.5031,
+0.0979, SE 0.0258), and both score 0.8667 against D0's decks (paired +0.0000, SE 0.0232). So under this judge a deck
with 25 basic Energy and 19 Trainers beats the lists by 10 points, as C49-sd's endpoint did by more (0.7271, D9b).
Taking the lists as optimal (the charter's premise), the judge's play is what makes them beatable. The weaker judge
leaves them more beatable, which again points at level P's skill with Trainer-heavy decks, the target of P13.

---

## §T. Transfer: what the player gives the deck builder (round R3, 2026-11-30). Status: cleared by the auditor for build steps 1-3 (A214 addendum 2); T2 read R-no-rank and T1 R-no-gain (both arms), so at this pilot the value transfers nothing to the builder; only the shuffle as a ranker of a deck's own cards stands

**What transfers is the searched player's judgement, not the greedy player's (D8l #1403, D8m #1417; 12-02 09:39 CT;
leads, both rows between).** On D8d's bench, three judges at about pilot-v2's strength price the lists alike once they
search over a calibrated leaf. pilot-v2 searched gives 4 more basic Energy against the lists' own count -0.0139 (SE
0.0146) and 4 fewer -0.0615 (0.0147). Two human-free fine-tunes of C49-sd searched, P12's A at 150,000 games and P13's L,
give -0.0163 (0.0143) and -0.0954 (0.0146). Greedy, those human-free judges prefer 4 more (+0.0431, SE 0.0125), and search
moves that by -0.0594 (SE 0.0186). Searched C49-sd, a weaker player, still preferred 4 more (+0.0377). So the Energy bias
the level-D runs inherited belongs mainly to the greedy policy. A strong enough player with full-width search sheds most of
it, and the human card pool is not needed for that. Neither row met the 2-SE bar for the lists' count against 4 more, so
"within about 2 cards" is the claim, not "at the count". For the transfer this changes the design's question. The value
alone transferred nothing (T1, T2), and the greedy player's play prices Energy wrong. What level D should consume is the
searched player's verdicts. There are two routes:
- **Price with search:** level D's games, or at least its confirmation steps and Energy-count moves, played with
  full-width search. That costs about 1.3 searched games a second against about 200 greedy, so it suits confirmations and
  count benches, not 200,000-game price lists.
- **Distil search into the player:** P7b's line. Distilling C49-sd's search was capped near +4 (D8d), but a stronger
  base's search prices near the lists, so the cap moves. The archive warns that distillation spread the policy (C137 #622),
  which P7b's bounded step addresses.
P7b (approved, after V-free) tests the step. A row distilling a stronger human-free base's search, read on the count,
comes after it. *Added 12-02 15:25 CT (P7b's buffer):* the gap between policy and search is wider in the stronger
human-free player. At A150, the searched-best move lies outside the policy's top 4 at 25.6% of searched decisions,
against C49-sd's 17% (P3-width), with a median probability of 3.6e-6 and 92% under 0.01. A further 150,000 games of
C49-sd's recipe made a player that plays better yet disagrees with its own search more often. That is where D8m's
correction by search acts, and what P7b's bounded distillation is asked to carry over.

**After T2 and T1's covariate arm (log #1235, #1236; added 11-30 10:15 CT). Two of the design's four lines fail on
this deck, and one of its arguments was wrong.**
- **T2, R-no-rank:** the value's "had I drawn card c here" ranks deck 74's 24 candidates at rho +0.197 against
  their real in-prices (D6's ceiling +0.835). It wants any Basic Pokémon (its top 5 are all Basics, for a deck with
  5 Pokémon) and puts Professor Oak, the best candidate by price (+0.0345), below zero (-0.0092). On the deck's own
  25 cards the same signal ranks at +0.592 with D6's out-prices. So this frozen value knows something about cards it
  has played and does not transfer it to cards it never held: line 3 is dropped, and level D tries candidates
  uniformly (D.6).
- **T1's covariate arm, no gain, and my T.2 (d) was wrong:** the engine redeals an opening hand until it holds a
  Basic Pokémon, so the first 20 cards are not uniform given the deck. Centred on 20 × copies / 60 the covariate
  leaked the deck's composition into the prices (+8.7 and +10.4 SE). Centred under the mulligan rule the bias goes,
  but the covariate removes only 2% of the outcome variance (SE ratio 0.988-0.989; the auditor reads the arm as
  R-no-gain). The right expectation (implementation, `rl/luck_bench.py` expected_early, checked on D2's 67,500 games:
  Electabuzz 1.863 against 1.858 observed, Lightning 2.591 against 2.589, Bill 0.648 against 0.649): with B Basic
  Pokémon in the deck, pa = C(60 - B, 7) / C(60, 7) the chance a 7-card hand holds none, and c copies of card n, the
  accepted hand holds e_h = (7c / 60) / (1 - pa) copies if n is a Basic and e_h = (7c / 60 - pa · 7c / (60 - B)) /
  (1 - pa) otherwise, and the first 20 cards hold e_h + 13 (c - e_h) / 53. I did not check the deal against the
  engine before writing (d). The shuffle stays as a ranker of a deck's own cards (D2 is unaffected: within one deck
  the mulligan only restricts the counts), not as a luck reducer. Line 1 keeps its first half only.
- **Still open:** line 2, the value's chance corrections (T1's value arm), whose zero-mean property does not depend
  on how well the value ranks cards. Its alternative openings are dealt by the engine from other seeds, so the
  mulligan rule is respected.
- **Closed 13:15 CT (T1, #1255): line 2 fails too.** The value's chance corrections are unbiased (mean +0.002 and
  +0.001 a game, within 1 SE of 0) but raise the outcome variance by 4-5% (SE ratio 1.019 and 1.028; with the compute
  cost, effective ratios 1.244 and 1.378): the value's account of a draw's luck is not the luck the game then shows.
  So at this pilot none of the value-based lines transfers anything to the builder (T2 ranking, T1 variance; the
  encoder line was dropped as T3), and what level D takes from level P is the games themselves, with the shuffle as a
  free ranker of a deck's own cards (D2). For level P this is a second reading that the value misjudges draws (T2's
  Oak below zero, T1's corrections adding noise), the same blind spot rows P1b (horizon) and P8 (games that follow the
  improved player) address.

Report: `reports/R3 transfer value to deck builder.md`; notes: `research_notes/R3 transfer value to deck builder/`
(three Haiku readers, a Sonnet writer). Project evidence by log entry; numbers are **measured**, **read from the code**
or an **estimate**, and sources keep the report's tags.

### T.1 The design in four lines

1. **The games already price the deck's own cards.** The shuffle is a randomised experiment (D2): use which cards
   landed early to rank what to cut, and as a covariate centred on its known expectation in the price fit, where it
   can remove variance and cannot add bias.
2. **The player's frozen value removes the luck of each draw** (AIVAT's chance terms): unbiased for any value, paid
   for in forward passes, adopted only if it beats the raw result at equal compute (row T1).
3. **The value proposes the cards a deck lacks** (the advantage of drawing card c instead of the card drawn, on
   consistent counterfactual states). A proposal only sets how often the variants try a card; games decide (row T2).
4. **Nothing of the player decides a deck.** The draft head that read decks through the encoder is gone (T3
   dropped, §D).

### T.2 Why, from first principles

**(a) With greedy play on both seats, all of a result's variance is chance.** The deal fixes the game. So the ceiling
for a chance correction is all of it: AIVAT cut Leduc self-play's SD by 99.9% when the value and both strategies
were exact. The floor is what a weak value buys from chance alone: MIVAT, which corrects only chance, cut 18-34% in
poker (Burch et al. 2018, read HTML). AIVAT's larger everyday gains (69% in heads-up no-limit self-play, with a
deliberately crude value) came mostly from correcting the players' own randomised actions; a greedy player has none,
so those terms are zero here. Where this value sits between 18% and 99.9% is unmeasured: T1 measures it.

**(b) Unbiased for any value, provided the value is frozen before the scored games.** Each correction has mean zero
whatever the value is, so a poor value costs variance, never bias. A value fitted on the evaluation data can be
tuned to fake a result (Kim and Sandholm 2026, read HTML); AV-AIVAT's online values stay valid only because each sees
past hands alone (preprint, read HTML). C49-sd's value and V4's head were fitted before any level-D game: they stay
frozen.

**(c) The price is forward passes.** A greedy game costs about 64 forward rows (read from C49-sd's last iteration:
36,128 decisions in 567 games). An exact correction at a draw needs the value at every distinct card that could come
(15-25 here): about 10 times a game's rows at 30 draws (my arithmetic). A sampled baseline, the value at k other
cards drawn from the same remaining deck, keeps each correction zero-mean at k rows a draw: about 1.9 times a game's
rows at k = 2 (estimate). So the value must cut a price's SE to under about 0.73 of the raw one before it pays.
No source prices this (the report says so).

**(d) The shuffle is free and unbiased; the length bias of card statistics is avoidable.** D2 measured it: which
cards sat in the first 20 positions ranks deck 74's cards like D6's swap prices (rho +0.827 on games disjoint from
the reference). Centred on its known expectation (20 × copies / 60 for each name in that game's own variant), the
covariate is independent of the variant by construction, so adding it to the price fit is regression adjustment in
a randomised experiment. *[Wrong as written, found by T1 (#1236): the engine redeals until a Basic is in hand, so
the expectation is not 20 × copies / 60; see the note at the top of this section.]* The drawn-versus-not-drawn statistics of the Magic trackers (17lands' GIH, OH, GND, IWD;
read through an article) are biased toward long-game decks because "drawn" depends on how long the game lasted; a
fixed window of the order does not.

**(e) The cards a deck lacks are the dear half, and only the value can rank them without games.** 277 candidates, of
which D6 found 3 above a random slot among 24. The value can score card c at each of a seat's draws: the state after
the draw with the drawn card replaced by c in hand, and one copy of the drawn card's name replaced by c in the seat's
own decklist (otherwise the network sees a card its own list lacks). Two known gaps: it misses what a list change
does to play before the card is drawn (D1: 13-15% of never-drawn pairs differ; report §B: a chance-only estimate is
biased by that route), and no source measures how well a play agent's value ranks designs it has not played (report
§C: not found). The nearest warning is a Hearthstone surrogate whose elites kept their cell in 3% of re-runs once a
search exploited it (DSA-ME, read). So the value proposes, it never decides, and its ranking is measured first.

### T.3 Parts

| Part | Purpose | Shape | Cost |
|---|---|---|---|
| Shuffle covariate | Rank the deck's own cards for cuts; remove variance from the price fit | Per card name in a game's variant: copies among the first 20 cards of the order minus 20 × copies / 60; one column per name, added to D.3's regression | none: the re-deal tool (D2), seconds a cell |
| Chance correction | Remove the luck of each draw without bias | At each chance event of either seat (the opening hand and the six Prize cards, the largest, and every draw; A214 addendum 2): the value from that seat's view after the event, minus its mean over k other outcomes drawn on their own Rng from the same remaining cards (with or without the drawn card: both are zero-mean, the auditor's check), converted to the base seat's expected score from V4's 5-class head (win + win at time + half a draw); summed over the game and subtracted from the result | k rows an event; about 1.9 times a greedy game at k = 2 (estimate; T1 reads wall time at equal workers) |
| Draw-advantage proposal | Rank the candidates a deck lacks | Per candidate c and own draw event: value of the consistent counterfactual state minus the value of the actual one, averaged over draw events | rows = candidates × draw events on stored states; minutes a deck |
| Sampler weights | Spend the variants where the value points | Candidate c tried with probability proportional to a floor plus its rank weight; the floor keeps every card tried | none |

No part names a card or a card type, and the lists appear only as references in the rows that test the parts.

### T.4 Cost per run

T1 about 25 minutes (replaying 60,000 of D6's greedy games with the correction hook); T2 about 10 (2,000 replayed
games and about 700,000 value rows). If T2 passes, ranking the whole pool at a deck costs minutes on stored states,
and trying the top 40 candidates in place of all 277 at r = 10 needs about 47,000 games for an in-price SE of 0.005
against about 252,000 (D.2's table): about 5 times fewer (estimate). If T1 passes at an SE ratio s and a compute
ratio c, every price list's games scale by s² × c.

### T.5 Build steps, each with its check

1. The shuffle covariate in `rl/price_bench.py`'s fit (T1's first arm, and D7's fit if it passes). Check: on a deck
   against itself the covariate arm's mean price stays within 2 SE of raw.
2. A draw hook in the replay with k sampled alternatives and the value read. Checks: the corrections' mean per game
   is within 2 SE of 0 on 10,000 games; greedy replay still matches the stored games (at least 0.999, #1207).
3. The draw-advantage signal on stored states (T2). Check: substituting the drawn card for itself gives exactly 0.

### T.6 Strongest alternatives

- **No transfer: uniform candidates and racing** (D.3). The fallback if T1 and T2 both fail; it costs 5 times the
  games on the dear half.
- **A learned surrogate from deck to win rate**, proposing whole decks. It holds interactions, but a search exploits
  it (DSA-ME's 3%), and it needs games to fit. Not now.
- **Re-weighting logged games to a changed deck.** The chance weights are computable (ratios of hypergeometric
  draws), the policy's are not (report §B), so it covers the chance route only, which D2 covers more simply.
- **An online-refit value (AV-AIVAT, 54 times less variance in heads-up no-limit, preprint).** Later, if the frozen
  value's cut is small and the cost is in the fitting, not the forward passes.

### T.7 What would refute this

- **T1:** neither arm's effective SE ratio (SE ratio × √compute ratio) reaches 0.8 at both seeds: no unbiased
  transfer worth building at greedy. An arm whose prices move from raw's by more than 2 SE is a bug or a leak.
- **T2:** rho's interval lies under 0.3, or the value's top 5 holds none of D6's 3 positive cards: the value does not
  rank what a deck lacks; level D samples uniformly and races.
- All three of the report's kill tests failing together would end the transfer idea at greedy: no SD cut, no
  ranking, no gain from value-chosen proposals over random ones.

### T.8 Left out, and why

The encoder as a deck reader (T3, dropped). The decklist route measured directly (the shuffle fixed, only the list
the player sees changed: the report's §B test): D2's agreement says the chance route carries the ranking of a deck's
own cards; it returns if T2 fails while D6's prices hold. Values fitted on scored games (leakage). Search players as
the judge of these benches (37 times dearer, D.2 (f)).

### T.9 Sources (as the report tags them)

Burch et al. 2018, AIVAT (read HTML; equations not checked by hand); AV-AIVAT, arXiv 2608.06362 (read HTML,
preprint); Kim and Sandholm, arXiv 2605.14261 (read HTML); multifidelity Monte Carlo, arXiv 2403.08627 (read HTML),
the Peherstorfer survey (snippet); Veness, Lanctot and Bowling 2011 (abstract); Mohamed et al. 2020 (partly read);
Glynn 1990 (partly read); Perdomo et al. (abstract); 17Lands via MTG Arena Zone (read through a fetch summary);
DSA-ME, arXiv 2112.03534 (read); Huang et al. 2020, Transform2Act, Strgar and Kriegman (read); "Evolving the
Hearthstone Meta" (read); Ward et al. 2020 (read). DIVAT and MIVAT's own papers, the MFMC corollary and the survey's
measure-valued section were not read. Project evidence: D1 #1185, D2 #1229, D6 #1223, V3 #1182, V4 #1205.

## §E. The stall equilibrium on the spec's game (research, 2026-12-04 19:58 CT). Status: cleared for E-a with three changes and S2 first (the auditor, 20:00 CT), carried in at 20:03; nothing is built

### E.1 The finding in four lines

1. On the untimed game (Evan's row 141), the human-free base prices the lists' Energy about 6.5 cards high (V7 #1488, P21
   #1509). Its games are long, about 43-52 turns, and decided by deck-outs and bench-outs; the lists' first known knockout
   comes at about game turn 15-21 (P29 #1524, D8p).
2. Searching over its own value makes a much stronger player (0.7567 against greedy, #1523), but one that steers into
   deck-out races and wins 0.877 of them (#1530). It prices Energy as greedy does at one turn (D8o, R-search-high, #1522).
   At two turns the +4 contrast halves but stays inside noise (D8p, between).
3. Not the payoff: greedy U0 minus U1 conversion -0.036 (P30, #1528). Not a knockout fault under search: greedy's declines
   cost 4-7 points, but where search also declines it is a tie (P31, #1533). Not a short fine-tune on drafted decks: they
   taught Prize play, not the price (P22, #1509, #1510).
4. This is the archive's stall regime, met again: S24 ("self-play with the plain result and gamma 1 drifts toward stall")
   and H03 ("without a clock, decks that survive past about 60 turns win by deck-out, while the human lists were built for
   20-minute rounds decided by Prizes"; the human lists lose Prize races under greedy play, #139, #141). The round rule
   (#160) was the October answer to it; row 141 removed it.

### E.2 Reading, from first principles

A self-play population is a fixed point of "best response to itself". In a population that closes slowly, long games
are decided by who decks out first, so slow-drawing, Energy-heavy decks win, so level D builds them, so level P practises
long games, and its value learns that Prizes rarely decide. A racing deck beats this only when it is played fast. The
population cannot play it fast, because nothing in its own games ever rewarded speed. So the fixed point is
self-consistent. Two readings of it stay open (charter §4):
- **A1/A4, the population is stuck.** A strong racer would beat the stall untimed, and the lists are optimal there too. The
  learner just never reaches racing skill and racing decks together. The lever is the population: practice and opponents
  that race.
- **A2, the spec.** Untimed, the stall plan is genuinely strong, and the human lists, built for a 20-minute round decided by
  Prizes, are not a fixed point of this game. Written as a trend so it can be refuted (the auditor, 20:00 CT): A2 predicts
  that stronger play stalls more and prices more Energy. The record so far runs the other way, all inside noise: searched U1
  beats greedy 0.757 and prices -0.82 lower; two turns halve the +4 contrast; greedy's declines are mistakes stronger play
  stops making (P31). Once D8p ends, the price is read against head-to-head strength across G, H1 and H2, and A2 gains only
  if the price rises with strength.

### E.3 Designs, smallest first (each a plan row before any build; each uses U1's architecture and recipe, so no new network)

- **E-a. A racing exploiter (population lever; AlphaStar's league exploiters, as read in `reports/Self-play tempo learning
  methods.md`; archive #55-#57: separate-network exploiters beat the leading deck within one round).**
  - Parts: a copy of U1 fine-tuned only to beat frozen U1, on the loop's drafted decks (P22's pool) and the spec's payoff,
    with the main agent frozen. Same network (U1's), same recipe, 7-14 workers.
  - The read, ground truth first (the auditor's change 1): the exploiter as judge on V7's untimed bench, the lists' E. Then
    how it plays: its conversion, first-knockout turn and win rate against frozen U1, and which pool decks it wins with (the
    auditor's change 2; it practises on P22's fixed pool and drafts nothing).
  - Cost: 30-minute stages, about 26,000 games a stage as P21, 2-3 stages.
  - The refutation is asymmetric (the auditor's change 3). An exploiter that races and wins is strong evidence for A1. One
    that wins by out-stalling is weak evidence for A2: a fine-tune starts inside the stall basin (P22 did not escape at
    26,000 games), and out-stalling a frozen staller is a legitimate local best response.
- **E-b. Co-evolving seats (design D.10).** Level D's climbing decks enter level P's practice as they climb. E-a is dropped
  after S2 (#1543, the auditor), and E-b is in full in E.3c.
- **E-c. A decision for Evan, not a design: the clock in the reference game.** The human lists were built for the 20-minute
  round (`reports/2000 game pace sources.md`), and H03 and today's numbers fit A2 for the untimed game. Default taken (row
  115): keep row 141's untimed game and run E-a. The fork goes to Evan through the coordinator, with this section. A
  per-move discount (the tempo report's first proposal) would change the objective toward speed. It is a prior on the answer
  in all but name, so it is not proposed.

### E.3b Cheaper first: S2 (the auditor's RESEARCH CALL, 20:00 CT)

A racer already exists: V-re's greedy games of the lists end 0.59 by Prizes. S2 plays V-re against U1 head to head,
untimed, greedy, on the lists' mirrors and on P22's pool, about 10 minutes. A racer that wins means the stall is no
equilibrium of this game, and E-a has a target. U1 winning by deck-out is the first evidence for A2. V-re is an
evaluation opponent only (section 1). E-a becomes a plan row after S2 reads.

### E.3c E-b in full: co-evolving seats (research, 20:34 CT; E-a dropped after S2, the auditor, about 20:32 CT)

**Purpose.** S2 (#1543): each pilot wins on the decks it knows, and V-re, which practised on decks like the lists, races
them and beats U1 untimed. So the judge must have practised the kind of decks it judges (charter antithesis A4). In E-b,
level D's seat decks become level P's practice as they are proposed, so the judge practises what it judges.

**Ceiling (the auditor).** The familiar judge already exists: V-re's greedy untimed price is +4.58 (V7, #1488), against
V-free's +6.31. So familiarity is worth about 1.73 of U1's 6.3 cards, and E-b should reach about V-re's level, not the
lists. Its first read is banded against +4.58, not 0. The remaining cards are D8q's question, and E-b's build waits for D8q.

**Parts** (no new network):
1. *Level P:* U1's network (3,236,354 parameters, its training log; pilot-v2's recipe: count features, no cross-attention to
   the decklist, P16's league module), the spec's payoff, untimed.
2. *Seats:* 8 decks, design D.10's population. Each climbs by design §D's single-card cycle (the shuffle-read price list,
   with D.11's batch rule), judged by the current level P, greedy, against the population (the seats and their last two
   ancestors).
3. *Practice file:* the matchups among the current seats and their last two ancestors (24 decks), refreshed after each
   level-D cycle. A quarter of the games stay on U1's own random pool as a guard against forgetting; that share is the one
   free setting, fixed at 0.25 by default.
4. *Seat start, human-free:* the 8 seats start from rules-only random decks (C30's generator) redrawn at basic-Energy counts
   spread evenly over the generator's own 5th-95th percentile: 9 to 33 (511 distinct decks in
   runs/baseline/C49-sd/practice-matchups.json; min 8, median 21, max 34; research's count, 20:36 CT). So the seats start at 9,
   12, 16, 19, 23, 26, 30 and 33. The auditor ruled the spread coverage, not a prior; the first window (10-24) was picked
   with 18 in view, so it is replaced by the generator's own.

**Steps** (alternating):
- *Stage D:* one level-D cycle on all seats with level P frozen.
- *Stage P:* level P trains about 26,000 games (P21's 30-minute stage) on the practice file.
- *Every two pairs, a readout:* the lists' E on V7's untimed bench under the current level P (about 7 minutes); the seats'
  Pokémon/Trainer/Energy shapes against 13.5/28/18 and their first-knockout turns; current level P against V-re on the lists'
  mirrors, to see whether it gains V-re's familiarity without the lists.

**Order (the auditor):** D8q, then D10 (the D-only pilot), then E-b's first row.

**First row (one variable):** the practice file, seats (co-evolving, U1-S) against U1's own random pool (U1-C, P21's U1
continued), from U1 at P21's stage 3, with the same seeds and games per stage, over 4 pairs.
- R-seats-familiar: U1-S's lists' E below U1-C's by more than 2 SE plus 0.56, with its interval reaching +4.58.
- R-seats-stall: the drift stop, relative and by seats (the auditor's fix after D10, since the generator's start median is
  21): all seats up 2 or more basic Energy from their start within 2 pairs (with 8 seats, at least 7 of 8), with U1-S's E not
  below U1-C's. The coupled loop re-enters the Energy-heavy regime; stop then and there. Written as row E-b1 (first T4, renamed), which starts
  the seats from D10's cycle-2 decks, 4 seats by default (D10's measured cost: 64 and 100 minutes of games a cycle for 8).
- The reading is asymmetric (the auditor): 4 pairs are enough to move the decks, since D's trust region applies 4 swaps a
  cycle, doubling up to 15 (D.11, D7b), but perhaps short for level P. They add 104,000 fine-tune games on top of U1's
  500,000, where V-re's familiarity came from training from scratch. So R-seats-familiar can be met, and its absence reads
  between, not stall, unless the drift stop fires.

**Cost.**
- A pair is about 30 minutes for stage P plus a level-D cycle. D.11's repricing costs about 47,000 games a deck, so 8 seats
  is about 376,000 games and about 48 minutes a cycle (the auditor's arithmetic), not the 15-20 first written. The D-only
  pilot (D10) measures it. If it holds, use 4 seats or split stage D into two 30-minute stages.
- RAM: one training arm at a time plus level D's games, measured before sizing.

**Strongest alternative and the archive against it.**
- D9b (#1316): from deck 117 the climb went Energy-heavy under either judge, 13/16/31 under C49-sd and 12/16/32 under
  pilot-v2, against the deck's 13/24/23 (at the clock). So before any coupling, a D-only pilot (D10, one or two level-D
  cycles with U1 frozen) reads whether the seats drift Energy-heavy under U1.
- The archive's coupled loops failed this way. S28: "league heads sharing one pilot drift to piles then walls". #1120: the
  lists seeded into the loop drifted +2.6 Energy in 30 iterations with turnover on. P22's static drafted pool taught Prize
  play but not the price (#1509, #1510).
- What differs now: the spec's zero-sum payoff, a pilot trained untimed, seats spread over Energy at the start, the ground
  truth read every two pairs with a drift stop, and A4 named as the mechanism. Those differences may not matter. If
  R-seats-stall reads, A4 holds but the coupled loop cannot reach familiar decks from inside the stall, and the clock (E-c)
  becomes the open question.

**Sources.** Project evidence as cited (read). Design D.10 and its report `reports/R2 body moves and noisy populations.md`
(read). Archive S28 and #1120 (read in `notes/archive/hypotheses.md` and the charter's fact 8). No new outside research.

### E.4 What would refute this section

D8p's -4 level and E fitted per arm (pending) showing the two-turn judge near the lists would make depth the lever (T1 at
two turns), not the population. A seed-2 replicate would follow, and E-a would wait.

### E.5 Sources

Project evidence as cited above (read). Archive S24, S28, H03 (read in `notes/archive/hypotheses.md`). Reports (read):
`Self-play tempo learning methods.md` (AlphaStar's league as the documented structural fix; no documented cure for a
self-play stall), `RL literature on metagame collapse.md` (a shared pilot rates highest what it already plays). No new
outside research for this section.

---

## §M. Moves valued against the state, explored where they are drawn (Evan's design, requests row 149; research, 2026-12-05 11:00 CT). Status: reviewed by the auditor (A240 note 3, 10:56 CT): M0 approved with one change; M1's two changes (the μ-anchored target, the head warm-started and gated on its R²) and its launch after S3 and P33 carried in at 11:00 CT, with M.10's arm QV added after the review; nothing is built

Evan (row 149, relayed by the coordinator, received by 10:52 CT by the clock): "we need to explore the full play space
somehow, maybe add some stochasticity into the choices?"; "the card only has value relative to the board, hand, etc.
This is cross attention"; "The game state also includes every card played"; and on the first draft's 65k head: "Why is
this so few share of parameters?", "You can also add more attention blocks". His plan, in order: a context probe, a
per-move value with exploration and a policy that follows it, then history tokens.

### M.1 The design in five lines

1. **Probe first** (row M0, no training): do A150's logit and one-step value for Scoop Up, Bill and Computer Search move
   with the situations that should matter (damage on the Active, hand size, an empty Bench)?
2. **A move stack that is half the network.** The candidate side grows from 1 cross-attention block to 4, plus 1 block in
   which the moves attend to each other, so 52% of the parameters value moves against the state (U1 today: 20%). The
   new blocks start as the identity, so the grown network loads U1 and plays exactly as U1.
3. **A per-move advantage head** on each move's final vector, trained on the advantage of every move taken (the GAE
   advantage PPO already computes), so one forward pass rates every legal move.
4. **Exploration where the move is drawn:** at the learner's decisions, with probability 0.1 the move is drawn uniformly
   from the legal ones (variant: a floor that acts only where the policy's entropy has collapsed), with PPO's ratio
   taken against what was actually sampled.
5. **The policy follows the head:** a KL term toward softmax(log μ + A / τ) over the legal moves, μ being the sampling
   mixture (the auditor's form, A240 note 3). It equals μ while the head is silent. A zeroed move rated k τ above the
   rest gets about (ε/L)e^k, whatever its own probability. τ is measured, not tuned, and the term switches on only once
   the head's held-out R² passes B1's bar. History tokens come last, gated on the rest.

### M.2 Why, from first principles

**(a) Exploration alone gives data, not gradient.** If a move is sampled with probability μ(a) = (1 − ε)π(a) + ε/L
and PPO weights it by π(a)/μ(a), its logit's expected push is μ · (π/μ) · A = π · A, the same as without exploration
(my derivation; PPO's clip only shrinks it). So ε supplies samples of zeroed moves, but PPO still moves them in
proportion to their own probability (§P.2 b). The samples must reach a learner whose update does not scale with π.
A regression head does that: its loss on a sampled move is (A_head(s, a) − Â)² whatever π(a) is. The KL toward
softmax(A_head / τ) then pushes that move's logit by target(a) − π(a). This meets §P.2 (b) without a search.

**(b) The head learns from outcomes, not from the value's guesses.** P27's one-step value (Q1) rates a move by the
value at the end of the turn, which is an extrapolation wherever the policy never goes. The head is trained on what
happened after moves actually tried, including the explored ones. P27 found that A150's value prefers Trainers its
policy has zeroed. P33 asks whether those preferences win. A head trained on outcomes would learn what P33 measures, at
every decision. What it estimates is the advantage under the sampling policy, which at ε 0.1 is close to π's for a
move's own effect.

**(c) The risk is variance.** One move is worth 0.01-0.07 of a game (P31 +0.043 to +0.066; P28 −0.03), and one
advantage sample has a standard deviation of the order of 0.5 (estimate). Resolving a 0.03 effect from returns needs
about (2 × 0.5 / 0.03)² ≈ 1,100 samples of comparable situations (estimate). A 48-iteration arm makes about 26,000 games
and about 1.4 million learner decisions, about 10% of them explored (estimate from U1's 32,000 transitions an
iteration). So the bet is that the head pools across situations. Build check B1 measures this before any training.

**(d) Context is already representable. Whether it is used, and with what share, is the question.** Each candidate
cross-attends once to every state token (`rl/token_model.py` lines 338-356, read). The coordinator's reading of
`env/tokens.js`, not checked by me: those tokens are both boards with attached cards, the hand, both discards, the
own unseen cards, the opponent's list, the Stadium and the prompt. P26 found a candidate's log-probability moves about
4 nats across card identities in one slot (`runs/P26/result.txt`, checksum dc6cd88d7e89), so identity is read. What
Evan names (Scoop Up when the Active is about to be knocked out) may be readable but unused, which is the rule's fault
(arm Q). Or it may be unlearned for want of examples: Scoop Up was played 0 times in P25's 828 games. That is data
(exploration) or depth (more blocks). M0 splits the two. One cross block reads the state once; a stack lets a move's
vector be refined by what the first read found. Moves attending to each other let a move be rated against the other
moves on offer. By share, the move part is 20.4% of U1 and the value head 2.1% (counted below), against Evan's rule of
at least half for the part being varied.

**(e) "Every card played" is mostly on the board already.** Both discards are tokens, and a played Trainer goes to its
owner's discard. What the tokens lack is order and timing, cards that left the discard or went back to the hand or
deck, and the player's own moves this turn (`chain` 0). History tokens failed twice in the old lab (#99: last-4-turns
history −0.016 competence at 260; the attention memory −18.3 Elo). So history runs last, on top of whatever M1 finds.

### M.3 Parts

Shapes on U1: d 256, 8 heads, feed-forward 512. Counts were read from the checkpoints with torch at 10:58 CT. A150's
4,422,964 includes 136,498 fixed card-feature buffers; its trainable count is 4,286,466. U1's is 3,236,354.

| Part | Purpose | Shape and parameters | Cost |
|---|---|---|---|
| Encoder, unchanged | The state | U1's 4 self-attention blocks over the state tokens, 4 × 527,104 = 2,108,416; embeddings and inputs as now | as now |
| Move stack (U1 today) | Each legal move reads the state once | `cand_in` 65,792 + 1 cross block 527,616 + score MLP 66,561 = 659,969 (20.4% of 3,236,354) | as now |
| **+3 cross blocks** (strongest version) | Each move re-reads every state token, refined by the previous read | `cross_layers` 4: 3 × 527,616 = 1,582,848; residual outputs zero at start (existing option, identity at load) | about 9 queries against the state's tokens a block; the K/V projection of every token is most of it, about a third of an encoder block each (estimate); B0 measures |
| **+1 move-to-move block** | Moves rated against the other moves on offer | `cand_self` 1: 527,104; zero at start | about 9 tokens: small |
| **Advantage head** | Rates every legal move in one pass | LayerNorm, 256→256, GELU, 256→1 on each move's final vector: 66,561; last layer zero at start (A ≡ 0) | negligible |
| **Totals, grown** | | 5,412,867 trainable; move part 2,836,482 = **52.4%** | forward about +30%, an iteration about +20-25% (estimate: the forward pass is 59-77% of wall time, V3) |
| Variant, parameter-held | Where the attention sits, at the same size | encoder 4 → 2 blocks (−1,054,208); +1 cross, +1 move-to-move (+1,054,720); head (+66,561): 3,303,427 (+2.1%), move part 1,781,250 = 53.9% | cannot load U1 (encoder blocks removed): runs only if the grown arm shows an effect, to rule out size |
| Exploration | Samples of every legal move | at the learner's decisions in practice games: with ε 0.1 a uniform legal move; stored behaviour log-prob log((1 − ε)π + ε/L), so PPO's ratio is right. Variant: at decisions whose policy entropy is under h_min 0.5 nat, sample at the temperature that lifts it to h_min (acts only where the choice has collapsed; taken by default) | about 10% of learner moves |
| Head loss | Learn every move's advantage | 0.5 × (A_head(s, a_t) − Â_t)², Â_t the GAE advantage (γ 1, λ 0.95) at every learner decision, explored or not | none |
| Policy target | The policy follows the head | at learner decisions with 2 or more legal moves: β · KL(softmax(log μ + A_head(s, ·) / τ) ‖ π), μ = (1 − ε)π + ε/L (the auditor's change, A240 note 3), β 1.0 (taken by default, accepted). At A = 0 the target is μ, so a silent or noisy head does not pull toward uniform play. A zeroed move rated k τ above the rest gets about (ε/L)e^k, independent of π. τ = the standard deviation of A₁ − A₂ between two heads fitted on disjoint halves of B1's data, set once before the run. The head is warm-started from B1, and the KL switches on only once the head's in-run held-out R² passes B1's bar (printed every half). The pure softmax(A / τ) is a later variant. No card or card type named | none |

### M.4 Cost per run (estimates; B0 measures the rate)

- **M0, the probe:** evaluation only, about 25 minutes, on P27's code: A150's decisions recomputed with the situation
  features, plus U1 on the same deals.
- **B1, the offline head:** no games. Fit the head (66k parameters) on the candidate vectors of U1's stored rollouts
  (`runs/P21/U1/rollout_w0.bin`), two halves for τ, about 15 minutes.
- **M1, the training row:** four arms from U1 at iteration 345 on P21's recipe, untimed, the spec's payoff, U1's own
  pool and the same per-iteration seeds, trained in turns as in P21. C0 is U1 as is. C1 is the grown stack under PPO
  only. Q is the grown stack plus the head, exploration and the KL target. QV is Q with the value derived from the
  move stack (M.10). 48 iterations an arm (about 26,000 games), in 16-iteration halves of about 18-22 minutes, each
  with a readout. At about 1.1 minutes an iteration (P21) plus 20-25% for the grown arms, plus the benches, that is
  about 4.6 hours a seed. Each arm holds 4.6-5.0 GB (P21, measured), one at a time. It launches after S3 and P33 read
  (the auditor, A240 note 3), and beside E-b1 only if loop.py's checks pass. Contrasts: Q − C1 is the rule (Evan's
  step 2); C1 − C0 is the extra attention (his "more attention blocks"); QV − Q is the value's source (his addendum 2).
- **Later, each one row:** the floor variant of Q; the parameter-held stack; history tokens (`history` 4) on top of
  M1's better arm.

### M.5 Build steps, each with its check

1. **B0:** the grown U1 loads and plays as U1: 0 action differences over 200 greedy games on fixed seeds, and the same
   value. Rollout games a second and decisions a second are measured against U1.
2. **B1:** the offline head. Its held-out R² on taken moves' advantages is above 0 by 2 SE, and its rating of options
   correlates with P27-style Q1 gains at shared states. τ is measured here, and so is the R² bar that switches M1's
   KL on: B1's held-out R² less 2 SE. Its weights warm-start M1's head. For QV, B1 also fits the Q head offline until
   the held-out explained variance of Σ π Q on returns is within 0.01 of U1's value MLP, and prints the comparison as a
   lead (A240 note 4). If R² is 0.002 or less and |r| is under 0.05,
   M1 does not run as designed (M.6's hybrid replaces it).
3. **B2:** the exploration plumbing. On 1,000 decisions the stored behaviour log-prob equals log((1 − ε)π + ε/L), the
   explored share is 0.10 ± 0.01, and PPO's ratio is 1 at an iteration's start.
4. **B3:** the target. On a stored batch it equals softmax(log μ + A / τ) over the legal moves. With A = 0 it equals μ.
   A move at π 0.0001 rated k τ above all the others gets target mass μ(a)e^k / (μ(a)e^k + 1 − μ(a)), with μ(a) about ε/L.
   The KL term is 0 until the head's in-run held-out R² passes B1's bar.
5. Rows M0 (no build needed) and M1.

### M.6 Strongest alternatives

- **§P's measured targets** (search on paired re-deals; P7, P7b). The simulator measures each move, which is unbiased
  given the continuation. But it costs about 13 ms a searched decision (V3) against one forward pass. P7b spread the
  policy at every read (#1481), and search and depth did not move U1's price (D8o #1522, D8p #1540).
- **The hybrid:** train the head on the search's measured Q1 at 5% of decisions, not on returns (an amortized search).
  Each sample is less noisy, but it carries the value's bias (P27's leaf is the value's own) and needs no exploration.
  This is the fallback if B1 fails.
- **A1, more games under PPO.** P21/P22's 26,000 games moved nothing (#1508), and the lineage's roughly 500,000 games
  settled at E +6.3 to +6.6.
- **The other levers:** the population (E-b1) and the game's length (S3). If S3 reads R-length, M1 attacks a lever that
  is not the one carrying the price.

### M.7 What would refute this

- **M0 reads R-context-reads:** the attention already reads Evan's situations, so low use is the price (P33), and
  C1 − C0 is a weak lead.
- **B1 fails:** the head cannot learn move advantages from returns at this budget.
- **M1, revival without price:** Q revives Trainer play (P27's measure: median policy mass on searched-best Trainer
  moves above 0.10), but the lists' E stays within 2 SE + 0.56 of C1's. Zeroed Trainers are then not why the judge
  prices Energy high, as P7b found for distillation.
- **M1, exploration's cost:** Q loses head to head against C1 by more than the A/A margin at both seeds. Exploration
  costs more than the head recovers.
- **M1, no attention effect:** C1 − C0 is null on E and on head to head. More move attention does not change pricing
  at this budget.

### M.8 Left out, and why

Tuning ε, τ or β on the lists (never; §1). Exploration aimed at a card type (§1 bars it). Search inside training
(§P). A new encoder. History before M1 reads (#99). A per-move value at prompts for the picks inside a Trainer (P25:
picks trained at their rate; P28: the value's picks did no better).

### M.9 Sources

Read: `rl/token_model.py` lines 338-356; both checkpoints' parameter counts (torch, 10:58 CT); `runs/P26/result.txt`;
the plan rows and log entries cited. The coordinator's reading of `env/tokens.js` and A150's config: not checked by
me beyond the config's `cross_layers` and `history` fields (`runs/P12/A/config.json`, read). Archive, read in the
volume-1 log and `notes/archive/hypotheses.md`: #49 (cross-layers and cand-self fine-tunes, inconclusive near the
ceiling), #73-#75 (cand-self +15.3 Elo in a 40-iteration screen, inside ±15 noise), #76 and #99 (history and memory
failed), #77-#78 (value cross-attention on a frozen trunk worse), #81-#82 (mostly greedy collection lost; ordinary
training taught Trainer timing), #115 (a draft-level entropy floor cost the pilot 27-33 Elo). A150 itself trained
with search distillation over the policy's top 4 at 5% of decisions (`search_distill` 20, `probe_k` 4, read in its
config), so a zeroed move was never one of its candidates. Literature: learning a critic and fitting the policy to a
softmax of it is the soft policy iteration family, and the ε-mixture's importance ratio is standard (from memory, not
read). No outside research for this section; any would go through the deep-research skill.

### M.10 The value gets the move stack too (Evan's addendum 2, received about 10:55 CT: "we probably should also do more for the value head as well?")

**Strongest version, arm QV of M1:** the value is derived from the move stack, V(s) = Σ_a π(a|s) Q(s, a). The head on
each move's final vector outputs Q, not an advantage, and the global-token value MLP (66,561, 2.1%) is removed. Q(s,
a_t) is fitted to the λ-return of the move taken, explored moves included, and V at the next decision comes from the
same sum. The policy target is unchanged, since softmax(log μ + Q / τ) = softmax(log μ + A / τ). Under the spec's payoff the game is
zero-sum (charter T4), so the other seat's value is minus this one. **Start (the auditor's change, A240 note 4):** with
U1's value MLP removed, a zero head would give V = 0, and QV's advantages would be raw returns. So QV's Q head is
warm-started offline on U1's stored rollouts until the held-out explained variance of Σ π Q on returns is within 0.01
of U1's MLP. That check passes before launch, and the offline comparison is printed as a lead. Parameters: 5,412,867 − 66,561 = 5,346,306. The
value now reads through the 2,836,482-parameter move stack (53.1%) on top of the shared encoder.

**Variant, a later row:** `value_tower` 2, the value's own 2 self-attention blocks over the embedded tokens (`rl/token_model.py`
line 299; joint deck mode only, which is U1's), +1,054,208 parameters. It separates the value from the trunk the policy
shares (phasic policy gradient makes that argument; from memory, not read). Built for #77 and never run (ledger H48,
untested variant). It runs after M1 reads.

**The record it must answer (#77-#78, #89; H48):** the old lab found the value limited by data, not readout. About 5,200
games were about 5,200 independent targets. A 4-query cross-attention readout on a frozen trunk was worse than the MLP,
and fitting longer gained about 0.006 explained variance. The same readout trained with the trunk (`003-pilot-vq4-b`)
read −0.9 Elo [−14.3, 12.5], failed (#89), and its held-out explained variance was never measured. So capacity
alone is not the case. Three things are new here. Each M1 arm trains on about 26,000 games. Explored moves add targets
for (s, a) pairs the policy never visits. And explained variance is read out of sample at every half. The targets are
already bootstrapped: U1's value is trained on λ-returns (γ 1, λ 0.95; P21's recipe), so that is not a new lever.

**Readout added to M1:** at every half, each arm's value explained variance on the next iteration's fresh games before
training on them (held-out) and after (in-sample), with the gap as the overfitting check, against C1's head. For QV
also Q's held-out R² on taken moves. **QV − Q** is the value's source, with the rule and architecture held. **Bands**
(M1's, added): R-value-reads: QV's held-out explained variance above Q's by more than 0.02 at both seeds with its
in-sample gap no larger than Q's, and E_QV below E_Q by more than 2 SE + 0.56. A value that only fits better (EV up,
E flat) is printed, not claimed.

---

## §F. A fixed-deck player that verifiably learns Trainers (Evan's requests row 151; research, 2026-12-05 12:38 CT). Status: for the auditor's review; nothing is built

Evan (row 151, by 12:35 CT by the clock, relayed by the coordinator): "try to focus on designing the RL loop and
architecture for the game level player agent that just uses the same deck every time and ensure it learns to use
trainers. We can isolate what is going wrong if we do this first." Deck-level rows (L1, L2, M1, E-b follow-ups) wait
behind this; E-b1 runs until a row here needs the GPU.

### F.1 The design in five lines

1. **One Trainer-rich human list, played as a mirror,** as a bench (charter §1: a few human lists may test a component;
   nothing trained here seeds the method, and the bench pilot's weights never enter the deck-level line).
2. **Checks first** (row F0, evaluation only). The instruments that say "uses Trainers" are built and calibrated on
   pilots already on file (U1, A150, V-re) and on two scripted bots, before anything trains.
3. **Train from scratch on the mirror** (row F1). Plain PPO against the same with §M's grown move attention, one
   variable. Plain PPO alone answers Evan's isolation question: if it learns Trainers on a fixed deck, the general
   line's fault is deck variety or the stall equilibrium, not the learner.
4. **§M's steering** (row F2, after §M's B1-B3). ε exploration feeding the per-move head, with the policy pulled toward
   softmax(log μ + A / τ), against the same network with the head trained but not steering.
5. **Every readout leads with the list's own Energy price under the bench pilot** (E_self, the deck-level ground truth
   for this list), then the Trainer checks. Untimed, with the move cap a truncation (charter T4).

### F.2 Why, from first principles

**(a) A fixed deck concentrates the signal.** In U1's random practice decks a Trainer is rare and incoherent, so Trainer
skill decides few games, and the gradient toward it is small next to everything else. In a mirror of a 30-Trainer
list, every game holds the same 12 Trainer kinds in both decks, and the player who uses them better wins more. If the
learner cannot find Trainer play here, it cannot find it anywhere; if it can, the general line's failure lies in
variety (antithesis A4: a shared pilot cannot judge decks it never practised) or in the stall (#1525).

**(b) The mirror can still teach the stall.** With a deck-out win paid 1, both sides of a mirror may learn to draw
less and wait for the other to deck out: the archive's H51 (#32, #33, #71, #131), and the reason the lists lose to
their Energy-heavy copies in long games (charter fact 9). Human games end by Prizes. So the ending mix leads the
bookkeeping, a stall stop is written in, and the deck is a fast Prize-race list. The variant against 2-3 fixed
opponent lists comes if the mirror stalls.

**(c) "Uses Trainers" needs tests that A150 would fail.** A150 passed P33's held-Trainer test (forcing a held Trainer
does not win: R-held-rightly) while rarely playing Trainers, because a test of holds alone rewards a player that holds
everything and follows up badly. So the checks go both ways and add a relative standard:
- A held Trainer forced at the attack moment does not win (P33's A).
- A Trainer the pilot played, replaced by its best non-Trainer move, loses (A′, new: its Trainer plays matter).
- Masking all of one side's Trainer plays costs a lot (the ablation gap).
- The pilot beats a scripted bot that plays every legal Trainer before attacking (Evan's heuristic, evaluation only,
  never trained against).
- On each check the bench pilot beats U1, A150 and V-re measured on the same mirror (F0).

**(d) The list's own Energy price is the ground-truth link.** Under a player who uses this list as its builder did,
the list should beat its own Energy-heavier and Energy-lighter copies, so its price E_self (V7's estimator restricted to
this list, the mirror field, the bench pilot on both sides) sits near 0. Every pilot on file prices the lists +4.6 to
+7 cards heavy (V7, S3). If a fixed-deck pilot that passes the Trainer checks also brings E_self near 0, the project
has its first player under which a human list is near a fixed point. If it passes the checks and E_self stays heavy,
Trainer use is not the price, and S3's shared Prize part needs another explanation. Caveat: the bench pilot knows this
list and only its near copies, which is familiarity (S2): E_self is read for this list, not for the field.

### F.3 Parts

| Part | Purpose | Shape and parameters | Cost |
|---|---|---|---|
| Bench deck (taken by default, row 115; to veto, F0's audit cell) | A Trainer-rich, fast list | Andrew Marshall's Haymaker (15+ #1, `env/decks.js`), 13 / 30 / 17: Hitmonchan 3, Mewtwo 3, Ditto 2, Lickitung 2, Scyther 2, Mew 1; Bill 4, Professor Oak 4, Computer Search 3, Item Finder 3, PlusPower 3, Gust of Wind 2, Scoop Up 2, Energy Removal 2, Super Energy Removal 2, Nightly Garbage Run 2, Switch 2, Lass 1; Psychic 7, Fighting 6, DCE 4. All six of Evan's cards, Basic Pokémon only. Variant opponents if the mirror stalls: William Lieu's Wigglytuff (15+ #2, 16 / 28 / 16) and Chris Graham's Haymaker (10 and under #6) | none |
| Practice file | The mirror | one matchup, the list against itself, both seats the learner or its snapshots (P21's opponent sampling) | none |
| Network P | Plain | U1's architecture, 3,236,354 parameters, random init | as U1 |
| Network G | Evan's attention | §M's grown move stack (`cross_layers` 4, `cand_self` 1), 5,346,306 parameters (B0 PASS, #1570), random init | forward about +30% (estimate) |
| Network X / G-h | §M's steering | G plus the advantage head, 5,412,867; X steers (ε 0.1, KL toward softmax(log μ + A / τ), gated on the head's R²), G-h trains the head only | as G |
| E_self (check 1) | Ground truth for this list | the list against its own copies at −4 … +8 basic Energy (V7's variant rule), mirror field, the pilot on both seats, untimed, paired deals, 144 deals a level, about 7,000 games; vertex as V7's reader, with S3's split by ending | about 3 minutes a pilot (estimate from V7's rate) |
| Ablation gap (check 2) | How much the pilot gets from its Trainers | the pilot against itself with every Trainer play masked on one side, seats swapped, 1,000 paired deals; the unmasked side's win share | under a minute |
| Forced plays both ways (check 3) | Holds right and plays matter | P33's A (a held Trainer forced at the attack moment against the pilot's move) and A′ (at decisions where the pilot played a Trainer, its best non-Trainer move forced instead), 300 units each, 8 shared re-deals to the game's end (`rl/p33_bench.py`'s line code) | about 5 minutes |
| Scripted opponents (check 4, evaluation only) | An external standard | T-bot: `HeuristicAgent` (`env/agents.js` 129) changed to play every legal Trainer before it attacks (Evan's heuristic); SimpleBot (ryuu-play's) beside. 1,000 paired games each, seats swapped | about 1 minute each |
| Endings and play shares (check 5) | The stall, and use by card | the training games' endings (Prizes, deck-out, no-Pokémon, cut); each card's per-turn play share among turns that start with it playable (P33's counter) | free (training logs) |
| Selectivity and context (check 6) | Trainer mass where it belongs | P27's search on 300 decisions: mass on Trainer plays where the search prefers them over mass where it does not; M0's contrasts (Scoop Up by the Active's damage, Bill by hand size, Computer Search by an empty Bench) | about 5 minutes |

### F.4 Cost per run (estimates)

- **F0, the checks:** evaluation only. Checks 1-4 and 6 on U1, A150 and V-re, plus the two bots against each other
  and against U1. Building T-bot, A′ and the mask is small. About 40 minutes.
- **F1, P against G:** from scratch on the mirror, P21's recipe, 2 seeds, up to 8 stages of 30 minutes an arm. Each
  stage is about 20 minutes of training (about 18 iterations, about 10,000 games at P21's rate; estimate) and the
  stage's checks on its checkpoint, beside the next stage's training. Checks 1, 2, 4 and 5 run every stage (about 5
  minutes); checks 3 and 6 every second stage. 4 runs, about 4 hours each, concurrent as free RAM allows (about 4.6-5.0
  GB a run, P21, measured; a one-deck run may be lighter, measured at stage 1).
- **F2, X against G-h:** the same, once B1-B3 pass, with B1's τ and bar measured on F1's first-stage rollouts.

### F.5 Build steps, each with its check

1. The practice file and the list's variants: the variants rebuild the list exactly at level 0 (card-for-card).
2. T-bot: on 200 games its turns play every legal Trainer before any attack (counted), and it never errors.
3. The Trainer mask: a masked seat makes 0 Trainer plays over 200 games, and its other moves are the unmasked pilot's
   argmax among the remaining options.
4. A′ in `rl/p33_bench.py`: with no re-deal, the chosen line reproduces the replay's outcome at 20 decisions (P33's check).
5. F0, then F1; F2 after §M's B1-B3.

### F.6 Strongest alternatives

- **Warm start from U1** on the mirror. Faster, but it inherits U1's habits, and from scratch nothing is collapsed at
  the start. Kept as a later variant: how fast does a general pilot specialize?
- **Several fixed decks** (the 24 lists as the field, as the A3/A4 lab did). That is closer to the deck-level task,
  but it reintroduces variety, the thing being isolated. Those pilots decked out 45% against SimpleBot's 14% (#32) and
  turned Gust into a Prize at 7.7% (#92).
- **Puzzles as the Trainer test** (H06's Trainer-first lethals, `notes/data/puzzles/lethal.json`, 408 "win this turn"
  positions from the old field). They are direct, but they were built from other decks; puzzles from this list's own
  games would need a generator run. They are a later check if checks 2-4 disagree.

### F.7 What would refute this

- **F0:** U1 or A150 already passes the checks on the mirror. Then a general pilot uses Trainers on a fixed deck, the
  isolation question is answered without training, and the gap is variety or pricing.
- **F1:** P learns Trainers (passes the checks above U1's level) and E_self stays heavy. Then Trainer use is not the
  price, even on one deck.
- **F1:** neither P nor G learns Trainers in 8 stages at both seeds. Then the learner is at fault on even the easiest
  setting, and F2 is the lever.
- **F1, the stall:** the mirror's training games end by deck-out in more than half for 2 stages while the Prize share
  falls. Then the mirror teaches the stall; record it and move to the fixed-opponents variant.

### F.8 Left out, and why

Training against the scripted bots (a hand-written opponent in training breaks §1). Card-specific shaping (§1). Human
play logs (none on file). Several lists at once (it is the variable being isolated). Any weight transfer from the
bench pilot into the deck-level line (§1).

### F.9 Sources

Read: `env/decks.js` (the 24 lists, counted at 12:37 CT), `env/agents.js` lines 125-150 (HeuristicAgent) and 218-240
(SimpleBotAgent), `rl/goldfish_bench.py`'s header, `notes/data/puzzles/lethal.json` (408 puzzles, 'win this turn'),
`runs/P33/result.txt`, `runs/M0/result.txt`. Archive, read in `notes/archive/hypotheses.md` and the volume-1 log:
- H06: #68 (20,389 of 29,723 turns ended holding a playable Bill, Oak or Computer Search); #92 (Trainer-first
  lethals 58-61% greedy, against random 47% and the heuristic 62%; Gust then a Prize 0.7-7.7%); #96 (one-turn search
  85-88%); #101-#126 (competence flat over iterations 160-440); #79-#80 (credit at Trainer decisions about twice
  average); #82 (ordinary PPO improved timing, `--explore` lost); #103-#116 (distillation, memory, depth: no fix).
- H51: #32, #33, #71, #131. From scratch at deck-out win 1, deck-outs fell from 92% at iteration 0 to 7% by 24 (#71);
  pilots on the 24-list field decked out 45% (#32).
- #127-#134: human lists as fixed decks on one side of 30% of games, a forgetting cure.

No archived run trained one pilot on one fixed deck (grep of the ledger for mirror, single deck, fixed deck, goldfish:
nearest are A3/A4's pilots on the 24-list field and #127-#134). No outside research for this section.

### M.11 B1's ruling (research, 2026-12-05 12:41 CT, after #1573)

B1 as specified could not pass on one iteration of rollouts, with a correct head or without one. A perfect head's R² on
the taken moves' GAE advantages is Var(true A) / Var(Â). The project's measured per-move effects are mostly 0.01-0.07
(P28, P31, P33; Oak's -0.14 to -0.20 is the outlier), so an SD of about 0.05 against Â's 0.378 (#1573) gives a ceiling
of about 0.02 (estimate). Held out on 164 trajectories, the SE was 0.023, larger than the ceiling. B1 then read -0.040,
with in-sample R² 0.137: overfitting on too little data, not proof that the head is blind (held-out r +0.098). The
ruling, for every row that uses the head (M1, L2, F2):

1. **Data:** about 10 times as much, every iteration's rollouts saved over 10 or more iterations (several thousand
   trajectories, held-out SE about 0.007, estimate). For F2 that means F1's first two stages on the bench deck, with
   every iteration kept.
2. **Bar** (the auditor's change, A240 note 9): held-out R² above 0 by 2 SE, and the head minus a ridge regression on
   the same frozen move vectors, paired on the same held-out moves, above 0 by 2 SE. Even at 10 times the data, a
   perfect head's R² of about 0.02 only just clears 2 SE (about 0.014), so a useful head at half the ceiling can fail
   this bar. That is a known power limit, not a verdict, and it is read with item 3.
3. **External check** (the auditor's change, A240 note 9): at check 3's units (A and A′, paired, measured on 8
   re-deals), the correlation r between the head's predicted advantage of the forced move and the measured D. One
   decision's D has an SE near 0.25 against a true spread near 0.05, so its reliability is about 0.04 and even a perfect
   head correlates at only about 0.2. The bar is therefore set from D's measured split-half reliability (re-deals 1-4
   against 5-8, as in P33): r above 0 by 2 SE and r / sqrt(reliability) of at least 0.3, with the ridge read the same
   way. If the reliability is under 0.1, item 3 cannot decide. Say so, and fall back to item 4 without recording it as
   the head failing.
4. **Fallback (§M.6's hybrid):** if 1-3 fail on the bench deck, the head is trained on the search's measured Q1 at 5% of
   decisions instead of on returns.

QV's offline EV gap (-0.076 against U1's MLP, which trained on those rollouts) has not met A240 note 4's 0.01
condition, so QV waits for the larger data (the auditor, A240 note 9).

### F.10 F0's read, and three corrections to F1's checks (research, 2026-12-05 22:02 CT). Status: all three approved with conditions (the auditor, A242's note labelled 22:10, verdicts in F1's and F1w's audit cells): A′'s turn-ending stratum binds, and a pass also needs the all-units D below 0 in sign; U1's re-measures (A′ at 3 times, E_self to +16) come before F1's stage-1 readout, and F1's training may launch now. F0's R-general-fails rests only on an underpowered (ii), so it reads as "(ii) unread", and F1w waits for U1's A′ at 3 times to still fail. The §F.7 read below became S5 (between, #1592) and S5b (proposed)

**F0 reads R-general-fails** (`runs/F0/result.txt`, checksum 656ef97d6db9, written by `rl.f0_read` at 22:00:16 CT). All three
pilots pass (i), (iii) and (iv) and fail (ii): A′ +0.0161 (SE 0.0112) for U1, +0.0032 (0.0113) for A150, −0.0137 (0.0141) for
V-re. F1 runs, and F1w's gate is met. Three of the checks showed limits of their own, each with a correction for F1 and F1w:

1. **(iv) T-bot can't discriminate.** Every pilot beats it 0.9640-0.9830, SimpleBot beats it too (T-bot's share 0.0640), and its
   games end by deck-out 0.58-0.62: a bot that plays every legal Trainer, Bill and Oak included, decks itself out. U1's F0
   value of 0.9640 (0.9520 to 0.9740) leaves F1's "above U1 by 2 SE" about 0.02 under the ceiling, which tests how well a
   pilot exploits a bot that decks itself out. SimpleBot discriminates: U1 0.6060 (0.5750 to 0.6380), A150 0.6340, V-re 0.9030.
   *Correction:* (iv) reads SimpleBot (at least 0.55 by 2 SE, and above U1's 0.6060 by 2 SE); T-bot stays beside as a
   calibration line. For Evan's heuristic: "play the Trainers before attacking", taken literally, decks out in the untimed
   game. The skill is which Trainers and when.
2. **(ii) A′ is underpowered, not mis-specified.** 71-77% of its forced moves end the turn (pass or attack), so the Trainer
   really is held that turn. On that stratum D is +0.0175 (SE 0.0137, n 214) for U1, +0.0112 (0.0140, 168) for A150 and
   −0.0090 (0.0159, 166) for V-re. The rest (attach, Basic, retreat, Power, after which the Trainer can still be played later
   in the turn: a reorder) has the same sign (research's tally by unit from `runs/F0/forced/*-A2-s1.json`, not the reader's
   by-game SE). The per-play effects on file are 0.01-0.07 (P28, P31, P33), so an SE of 0.011-0.014 can't read −0.02.
   *Correction:* A′ at 3 times the coin (0.019 to 0.057: about 650-840 units, SE about 0.007, estimate; 5-15 minutes a pilot
   at F0's 109-294 s for 219-279 units), with the band read on the turn-ending stratum and all units beside. U1's reference
   is re-measured the same way once.
3. **E_self is censored at +8.** Every pilot's point sits on the grid's edge (U1 pooled +8.00, 95% +8.00 to +8.00), and the
   mean score is still rising at +8 for all three. So "below U1's F0 E_self by 2 SE plus 0.56" compares against a bound
   with no spread, and an F1 reading of +8 can't show a fall from +12. *Correction:* the E_self grid runs −4 … +16 by 2
   (Haymaker has 43 non-Energy cards, so +16 builds; `rl/energy_bench.py:64`, rule "any"), and U1's F0 E_self is re-measured
   on that grid (about 5 minutes, estimate, scaled from F0's 3 minutes at 7 levels).

**A read for §F.7, before F1 trains.** V-re gets the most from its Trainers (ablation 0.9120) and races (its own mirror games
end 0.770 by Prizes), yet prices the list +8 Energy heavy, with the gain carried by Prize games (share 1.09). So a pilot can
use Trainers well enough to race and still want more Energy: "Trainer use is not the price" is already a live reading.
There is also a caveat on E_self in a mirror: each side runs 4 Energy removal cards (Energy Removal 2, Super Energy Removal 2),
so in the mirror extra Energy is armour whatever the skill, while the list was built for a field. If F1 learns Trainers
and E_self stays heavy, the next row is E_self against the 24-list field under F1's pilot (the familiarity caveat applies),
not a new learner.

Sources: `runs/F0/result.txt` (above), `runs/F0/result_eself.txt` (checksum a69edae6e6d7), `runs/F0/result_play.txt`
(checksum 0a7fc53a08fb), `env/p33_branch.js` lines 1-30 (A′ forces one decision, then the pilot plays greedy to the game's end),
`rl/energy_bench.py` lines 64-99. No outside research.

### F.11 Reviving zeroed moves on the mirror: a search target over every legal move (research, 2026-12-06 00:00 CT). Status: approved with four changes as row F3 (the auditor, A242 note 7, 00:01 CT), carried into the row: pair 2 starts from F1-P-s3's stage-2 or collapse checkpoint; S is timed on 2 iterations and each stage fits 30 minutes with its readout; launch through loop.py, one arm at a time when RAM is short; P-s2's own stage 3 (it rose on ablation and SimpleBot without Trainers) is read beside C, and SimpleBot alone is not revival. The clip-1 explanation of fact 5 is a strong reading, not yet shown. **Premise refuted at 00:52 CT 12-06 (#1614):** P-s2 revived its Trainers under plain PPO by stage 4 and passes all four tests (one seed), so "on-policy sampling can't find when to play a move it no longer samples" below is wrong for this bench. F3 is now priority 2 and reads as closing the search-policy gap (the auditor's reband)

**What S6 showed** (#1603-#1605). Early near-random self-play on the mirror is a deck-out race. There every Trainer except
Nightly Garbage Run loses, the deck-thinning ones most (Oak −0.31, Bill −0.10), and PPO drives them all under a tenth of
their start rate by iteration 16 while entropy is still near its start. Afterwards the rare random-timed Trainer plays keep
losing (games with 1-2 Bill or Oak plays win 0.18-0.31), so PPO's own samples never turn. Yet well-timed Trainers are worth a
lot on this mirror (V-re's ablation 0.9120, F0), and P-s2's one-turn search prefers a Trainer at 0.3251 of decisions. The
failure is therefore one of timing. On-policy sampling can't find when to play a move it no longer samples, and uniform
exploration plays it at random moments, which S6 shows lose. An entropy floor would not have helped: the fall happened at
high entropy.

**From first principles.** A Trainer's worth depends on the state, so learning its timing needs evaluations of the move in
the states where it is right. A one-turn search supplies exactly that. At a searched state it tries every legal move, plays
greedy to the end of the turn and scores the line by the value there, read from the side to move. Under the untimed
zero-sum payoff, minus the opponent's value at the opponent's decision is valid (`env/agents.js` 404-456; fact 12 left with
the round rule). A soft target from those scores puts mass on Trainer plays in the states where the value rates them:
exploration that depends on the state. This is charter T1 on the cleanest bench we have.

**Parts.**

| Part | Purpose | Shape and parameters | Cost |
|---|---|---|---|
| Start | Revival, not prevention | F1-P-s2's stage-2 checkpoint (`runs/F1/P-s2/model_st2.pt`, iteration 48: every Trainer at 0.000, its search prefers one at 0.3251), the same in both arms | none |
| Control C | The concurrent baseline | P21's recipe continued on the mirror (PPO only), F1's league and checks | as F1, about 30 s an iteration |
| Arm S | The search target | C plus P7b's probe target (`rl/p7b_train.py`, arm c5): probe-k 64, so every legal move is a candidate; target π × exp(clip(t, ±5)), t the candidate's paired difference on the shared re-deals over its SE (floor 0.01); the KL toward it on probe decisions at P7's probe share. The leaf is the pilot's own value from the side to move; the round-rule game's outcome head and seat leaf are dropped | the search's cost per probe, measured at stage 1; the probe share is set so S's collect time stays under twice C's |
| Network | Unchanged | U1's architecture, 3,236,354 parameters, no new ones | as P |

**Why clip 5 and not P7's original target.** C49-sd's target, π × exp(clip(·, ±1)), raises a move at most 2.7 times, so it can
never lift a move at 0.0001: that alone explains why search-to-policy runs here could not revive zeroed plays (fact 5).
exp(5) ≈ 148 lifts it to about 0.015 in one step, enough to give it samples, and the bound keeps a wrong value from
rewriting the policy in one iteration (P7b's bounded step). A target free of π (softmax(q / τ)) is the variant if clip 5
lifts nothing.

**Cost per run** (estimate). Build: port P7b's c5 arm to P21's recipe with the value leaf (implementation's estimate). Run:
stages of 24 iterations with F1's per-stage checks (§F.10's corrections), 4 stages at most (iterations 48-144), 2 seeds an
arm, 4 runs, 2 at a time at about 12 GB a pilot (#1598). Wall time about 4-5 h if both pairs run, about 2 h for the first
pair's two stages, which carry the first read.

**Strongest alternatives.** (1) ε-uniform exploration (§M's X without the head). Second, because S6 shows random-timed
Trainer plays lose; it is the variant if the search's preference proves wrong. (2) Prevention: practice that never passes
through the deck-out race (snapshots that attack, or a value warm-up before the policy moves). Later, for training from
scratch.

**What would refute it.** S revives Trainer plays, but its ablation doesn't rise above C's and its SimpleBot share falls.
Then the value's preference is wrong (P33's lesson on A150, here P-s2's A at −0.0462), and the lever is the value's data.
Or S's Trainer shares stay under 0.01: the bounded step can't lift zeroed moves against PPO's push, and the π-free target
is next.

**Sources** (read): `runs/S6/result.txt` and `result_st2.txt`; #1599; `rl/p7_train.py` lines 1-31 (the four targets);
`rl/p7b_train.py` lines 1-25 (arms 0p, c20, c5); `env/agents.js` 404-456 as quoted in #1532. Archive: charter fact 5
(#103, #105, #106, C137, C49's soft targets); P7 and P7b (old clock, between; P7b's counts within about a card of A150, #1481);
P7e (the spread on every searched decision, #1482); D8o (#1522: search over U1 does not move the price). No outside research.

# Audits (volume 2, from the 2026-11-29 relaunch)

One numbered entry per audit, newest last, continuing from A210 (volume 1: `notes/archive/audits-to-2026-11-20.md`).
The auditor only reports: it never edits the progress log, the README, the plan's results or runs, and never stops or
launches anything.

**Lead with the ground truth** (Evan, 2026-10-24): "Focus on concrete metrics towards the ground truth of
rediscovering human lists ... If the experiments are barely moving the needle, be clear about that." Until a deck-level
run exists again, the ground-truth line says so in one sentence and gives the level benches instead: the lists against
their Trainer-for-Energy copies under the current judge (target at least 0.5), goldfish pace against the scripted
line's 9 own turns, and games per swap decision.

**Each entry** (dialectic, Evan row 87): (1) ground truth and benches, moved or not, with numbers; (2) thesis: the
charter's current reading (§4) in one sentence and the rows running on it; (3) antithesis: the strongest rival the
plan does not test; (4) evidence for each under the null rule (beats measured noise, replicates on a second seed, read
against bands written before the run); (5) synthesis: the cheapest row that would split them, and whether it is in
`notes/plan.csv`. Also flag: a row that varies more than one thing, a stage over 30 minutes without a readout, work
that resumes an archived experiment without a plan row, a result built on a component whose V row hasn't passed, and
usage over its line. A line starting `RESEARCH CALL:` wakes the research agent.

---

## A211 · 2026-11-29 19:05 CT · Charter §3-§4 attacked; plan reviewed row by row (nothing has run yet)

**1. Ground truth and benches.** No deck-level run exists since the relaunch, so the ground truth has not moved. The
benches are archive values, none re-measured since the relaunch (V2 not run): lists vs their 4T→4E copies M_minus
0.4517 (SE 0.0063) greedy, 0.4743 (0.0072) one-turn search, 0.5008 (0.0069) two-turn (#969, #979); goldfish pace 14
own turns (arm 0) vs 11 scripted on the same deals (#606); games per swap decision not measured (D1).

**2. Thesis.** §4: the player should be policy + value + search trained toward a full-width search (T1), and the deck
level is a variance problem to be solved by better estimators (T2, T3), over a spread of clocks (T4). No row is running.

**The eleven facts against their entries** (read in `notes/archive/progress-log-0001-1170.md` and `hypotheses.md`):

| # | Verdict | What the entry says |
|---|---|---|
| 1 | holds | #1171 and, after the moves, #1172: all suites pass. Plumbing only; the baseline's numbers are V2's job. |
| 2 | holds, narrowed | #1134: 74.7% / 3.7% (greedy, seed 1, 5,376 games), 76.8% / 4.7% (search, seed 1, 2,688). Seed 2's time share is 71.0% (#1142), so 74.7% is one seed. |
| 3 | **overstated** | #606's masses hold (PlusPower outside the top 3 on 528 of 528, p .000; Item Finder .99; Computer Search .74; evolve .46) and #511's 79-96% holds. But: measured on arm 0 with one deck's script, not on C49-sd. "19-26 against 9" compares different deals; on the same deals #606 gives 14 against 11 (median 2 turns; 9 against 14 only when the pieces arrive), and the script loses or draws 74 of 256 by deck-out. #1144 says more than "no contested reference": contested, the scripted line was slower than the pilot (0.71×). |
| 4 | holds, wrong pilot | Ledger S10 has 58-61% → 85-88% and 31% → 81%, for the lab-line pilot (#92, #96, #116). #613 is another measure on arm 0 (PlusPower at lethal states .004 → .827). Two pilots agree in direction; neither is C49-sd. #1148 adds: the targets are the pilot's own value, reliable but not shown valid. |
| 5 | **overstated** | #1151 withdrew this wording on 11-11: #103 (−79 Elo), #105 (−56.1 [−89.4, −23.8]) and #106 (−36.6 [−62.8, −10.9]) were stopped on strength reads and "stay failed"; only C137 (#621-623) was stopped on the entropy signature and is "unread". #1147 (replicated on seed 29, #1157) is an overfit test, train = test: it clears the plumbing, not the three Elo failures. C137 already trained toward full-width targets, so "never run" is true only of a run that was read. |
| 6 | partly not found | S10 and S11 hold for "flat since 160" (competence 0.43-0.48). The 10^6 games and the fact-sheet counts are not in those entries; V3 will measure. |
| 7 | overstated by omission | H24 is "established (moderate)" for noise the size of one-card effects. The same verdict says it was not shown that noise drives the Energy minimum: gating cut moves about 75% and decks still drifted, and common deals made decks worse (#46, one seed). |
| 8 | holds, one clause overstated | 0.4517 (SE 0.0063) and 19-22 of 24 hold (#969, #1093); two-turn 0.5008 (#979). Left out: M_plus 0.5877 / 0.5801, so the pilot prefers Energy on both sides of the lists' count. "Keeps them when seeded" holds only with turnover off; with turnover on the lists' population went 13.9/27.5/18.6 → 13.7/25.0/21.3 in 30 iterations, the kill term +2.11 Energy (#1120). |
| 9 | numbers hold, wrong pilot | #497's figures hold but are arm 0 on 4 lists with a 6-Trainer swap. #1130's 1.57-1.92% and C205 (#1128) are the W pilots; W s49's draw rate is not flat (0.285 at ≤ 10 cards, 0.212 above 30). Nothing in fact 9 was measured on C49-sd. |
| 10 | holds, with a catch | H35 untested (weak), H67 refuted (strong). H35 also says that since 290 the head's inputs come from a 1-layer deck encoder (dx) never probed, so "reads through the pilot's frozen encoder" needs a code check before T3. |
| 11 | not found | Fact sheet only; no log entry cited. Not checked here. |

Pattern: facts 3, 4 and 9 were measured on arm 0, the lab line and the W pilots, and every plan row starts from
C49-sd. Rows P1, P2, P4 and S1 rest on them, which charter §1 ("don't assume it works") does not allow yet.

**3. Antithesis the thesis does not cover (A5: reach, not variance).** The lists sit about 28 points of z above the
loop's decks (0.66-0.68 against 0.38) and 2,952 games separate them cleanly (#1093); head to head 0.74-0.86 (#1092).
So the signal that matters is large. Meanwhile every local move measured at the lists points away from them under
this judge (M_minus 0.45, M_plus 0.59; turnover +2.6 Energy). Read together: the lists are a distant peak whose
neighbourhood slopes the wrong way, and the loop fails on reaching card content across a valley, as #1094 concluded.
T2's four estimators all sharpen 1-point local swaps; with a judge that prices Trainers under Energy, a sharper local
estimator reaches the Energy-heavy deck sooner. H24's own verdict (noise removal did not stop the drift) fits this.
Second gap: three search-distillation runs lost 37-79 Elo on strength reads (fact 5), so T1 has prior evidence
against it that the charter relabels; the rival is that greedy-continuation targets from a biased value hurt play
whatever the root width.

**4. Evidence under the null rule.** For T1: value-scored search beats greedy 0.7145 (SE 0.0088, one seed, #969)
and plays the zeroed lethals, on two pilots, not C49-sd. Against T1: three Elo losses under the old recipe. For T2:
H24, moderate. For A5: #1093 at 2 seeds, #1120 at one seed. Nothing since the relaunch; all of it is archive.

**5. Synthesis.** Cheapest splitting row, not in the plan: **D0 (evaluation only, minutes)** — walk from a top loop
deck to its nearest list in steps of 4, 8, 16, ... cards, each step scored against one fixed field with a frozen
judge on paired deals, 2 deal seeds. Monotone rise: local search plus T2's estimators can get there. A dip of more
than 2 SE: the deck level needs block moves or content proposals before estimators. Bands to be written first.
Also missing and cheaper than P1: **P0 (stored data and evaluation)** — on C49-sd itself, the policy mass and
sampled count of PlusPower, Item Finder, Computer Search and evolve where legal, and its draw-card rate by deck left.

**Plan, row by row**

| Row | Verdict | Change needed |
|---|---|---|
| V1 | done | none |
| V2 | approve with change | The 74.7% band is one seed; seeds differ by 3.7 points, more than 2 binomial SE, so it will false-alarm. Add a same-seed cell (C193 seed 1's deals: tests drift directly) and band the fresh-deal cell on the difference over the combined SE. |
| V3 | approve | none |
| S1 | change | A pilot trained at T 20-45 judged at T 64 mixes spec with training range: label it a diagnosis. Mark "needs V2, V3, P3". Cite that #497 was a 6-Trainer swap on 4 lists. Add the deck-out winner share. |
| P1 | change | Run P0 first. 30 minutes of training plus evaluation is over one stage: split, with a readout at 15. State 2 seeds. A goldfish pass or fail does not split T1 from A1 (no opponent; 30 minutes is not "cannot"); say so in the bands and label masses 0.01-0.05 "between". The trained checkpoint is bench-only and is discarded. |
| P2 | change | Full-width probes cost more: fix equal games or equal wall-clock and say which. "Up 10×" from 0.000 is empty: use an absolute mass (≥ 0.05) on a held-out buffer. Add M_minus as the shape readout (#1151's default). Correct the prior-attempts cell per #1151 and cite C137 as the nearest test. Split into 30-minute stages. |
| P3 | approve with change | Only one-turn full-width is missing. "≥ 0.5" passes two-turn by 0.1 SE: write the band in SE terms, at 2 deal seeds, and read M_plus with it. |
| P4 | change | Needs C49-sd's own deck-out share at T 64 first (S1's greedy cell). Split into 30-minute stages. |
| P5 | change | It cannot be both "the whole machine" and the control for P2 and P4 at their share. Pick one, or make two rows. Measure A/A noise (two control seeds) before reading a slope. |
| D1 | approve with change | Position coupling is a new component: acceptance check first (share of bit-identical games when the swapped card is never drawn; report how shuffle and search effects break coupling). |
| D2 | change | Mark "needs D1". State the number of cards: at 12 cards rho's SE is about 0.3 and the 0.2 / 0.6 bands do not separate; use ≥ 30 cards or a bootstrap interval. Report the reference prices' SE. |
| D3 | change | Varies two things: the incumbent has no acceptance test, the other arms have D1's. Split into (i) incumbent with and without the test, (ii) uniform against early-draw proposals with the test fixed. Use P3's judge, not greedy (C193: 0.4517). Add deck shape against 13.5 / 28 / 18. Run D0 first. |
| T1 | approve after R3 | 40 minutes: split into two stages. |
| T2 | change | Same 12-card problem as D2. Split the 40 minutes. |
| T3 | change | Check in the code what the head reads today (H35: dx since 290). Inherits D3's changes. |
| K1 | approve with change | State 2 seeds; split the 45 minutes. |

Flags: no row is running, so no stage is over 30 minutes yet; six rows estimate 40-120 minutes without stated stage
splits (P1, P2, P4, T1, T2, K1). No archived experiment has been resumed. Nothing is built on an unverified
component yet. Usage: week 40% (reading at 19:04 CT, resets 12-01 08:00 CT), under its line; the file has no
5-hour figure.

RESEARCH CALL: is the deck level blocked by reach across card content rather than by noise? Row D0 (path from a loop
deck to its nearest list, frozen judge, fixed field) is not in the plan; write its bands and add it ahead of D3.

### A211 addendum · 2026-11-29 · D0's bands checked before launch (research's request, log #1176)

Verdict: **approve with two changes**, one addition recommended. Nothing has run; ground truth not moved.
1. **Dip reference.** A climber is stopped by a step below where it already stands, not below the start. A path that
   rises to +0.15 at k 8 and falls to +0.02 at k 16 is a valley and passes R-open as written. Define a dip as a step
   more than 2 paired SE below the best earlier step on that path (the readout already has the difference to the
   previous step). Keep the fresh-deal re-score of the lowest step.
2. **What R-open may claim.** The steps are 4, 8, 16, 32, all: beyond k 8 each step is a block of 8-16 cards or more,
   so "4-card moves can climb" is shown only for the first two steps. Either word R-open as "no dip at this
   resolution" or make the steps even (costs cells). Also write the smallest dip 500 games can see (2 paired SE,
   from seed 1's measured SE) into the result line: a valley shallower than that reads as open.
3. **Recommended addition (about 15 decks).** Random orders will often strand partial evolution lines and off-type
   Energy, so R-valley is close to foregone and R-narrow unreadable. Add one order per deck that moves cards in
   coherent groups (a line with its Energy). Random dips and grouped does not: block moves are the lever. Both dip:
   a real valley. Evaluation only; the grouping is a diagnosis and never enters the method.
Minor: say where the 3 start decks come from and keep them out of the field.
V4 is left for A212, with one note now: its own-side read comes from a newly fitted head, so head error is mixed
with the leaf's perspective; a no-training first stage (the sum of the two seats' values against the time-ending
share on stored rollouts) would size the fault first.

### A211 addendum 2 · 2026-11-29 · Design §P (level P, round R1) reviewed before any build (log #1180)

Verdict: **steps 1-3 may go (outcome head, V4, P6: evaluation only). Steps 4-5 (P7, P8) wait for six changes.**
Nothing is built or run on the design; ground truth not moved.

What research asked me to attack:
1. **P.2 (b) derivation: correct** (checked against `rl/train.py` 308-321). The loss is KL(target ‖ π) over the
   searched moves with the target detached, so the push on a logit is target − π = p × (exp(â)/Z − 1), at most about
   1.7p at clip 1; it is also divided by all minibatch rows (line 321). Two limits on what it proves: it shows slow,
   not impossible (fitted exactly each iteration the same target multiplies p by up to e, the mirror step of #668);
   and **the evidence-scaled target is the same family**, π × exp(·) with a clip of 10 instead of 1. So it still
   scales with p: at p 1e-4 it gives 0.7, at 1e-6 about 0.02. Fix the clip only after P0 reports the zeroed moves'
   actual p.
2. **P6 as the gate for my rival: half enough.** It tests whether the leaf ranks moves; it cannot test whether
   training on such targets loses strength, which is how #103-#106 failed. P7's head-to-head against A/A noise
   carries that half. For P6 itself: (a) its null is underpowered: C195's effect was +0.034 at SE 0.013, so
   "within 2 SE of 0" at 300 states would stop P7 on a real gain of 0.02; write the smallest gain worth building on
   and size the states so its SE is a third of that. (b) Playout re-deals must be independent of the search's
   re-deals, or the same luck is counted twice. (c) SE clustered by state and deal seed (implementation's #1179
   finding). (d) Band each t bucket: if the 2-4 bucket is at or below 0, the target needs a dead band there.
3. **P.2 (f) holds at this depth**: one root choice shared by all re-deals, and in-turn follow-ups react only to
   cards the mover would really see. Condition to check in the code: the continuing policy and the leaf read the
   mover's observation, never the re-dealt hidden state. It still ignores what the opponent's play reveals.
4. **Cost**: an estimate; V3 decides.

Changes needed before P7 and P8:
- **t is unsafe at 2 re-deals.** With one degree of freedom, |t| ≥ 10 happens by chance about 6% of the time (my
  arithmetic, a Cauchy tail), so at 8 candidates a noise move often earns the full step. State what "pooled sd"
  pools and its degrees of freedom, and add a null check to build step 4: a duplicate of the reference move as a
  candidate must show |t| ≥ 2 and ≥ 10 at the nominal rates.
- **P7 varies two things**: the clip (1 → 10) and the unit (advantage/τ → standard errors). Add the free middle arm:
  the incumbent soft target at clip 10 with the existing settings, no new module. If it revives the moves as well,
  the step size is the lever and the standard-error scaling is not.
- **Search rate 5% → 25% and prompts included enter with no row.** Keep P2's rate in P7 and P8, or give it a row.
- **P8**: at searched decisions the move comes from the target, so PPO's ratio must use that probability or skip
  those rows.
- P6 points (a)-(d) above.
- The clip after P0, as in point 1.

### A211 addendum 3 · 2026-11-29 · V4's bands and P0 checked at implementation's request (asked 19:25 CT)

Nothing has run on either row; ground truth not moved. The auditor does not edit the plan, so implementation sets
the status, citing this entry.
- **P0: approved with two additions.** Report the zeroed moves' probability itself (median and 90th percentile, with
  the count of legal opportunities per kind), since design §P's clip depends on it; and give the draw-card rate in
  #1128's buckets (≤ 10, 11-20, 21-30, > 30 cards left). C193 kept only ending and winner per game (#1142), so
  expect fresh deals.
- **V4: change needed, then approved.**
  1. As written it varies two things: the side the leaf is read from and the head that reads it (old value head
     against a newly fitted one). Read both sides from the same fitted outcome head (minus the opponent's points
     against the searcher's own points), with the as-is search as a third, reference arm.
  2. The head is a new component: its calibration by class on held-out games passes before the evaluation stage, or
     the row stops there.
  3. Bands as paired differences between leaves on the same deals, per deal seed, over 4 deal seeds; the noise is
     the spread of those per-seed differences, not the old 0.007 and not the 0.02 between unpaired cells.
  4. Name the primary readout: the time-ending share and the share of searched choices that change (the mechanism
     the code reading predicts: the as-is leaf over-values time endings). M_minus and M_plus are secondary.
  5. Add head to head, fixed leaf against as-is, as the gate for "P2 / P3 / S1 use it": at least 0.5. The null
     band's "fix it anyway" holds only if that gate passes.

### A211 addendum 4 · 2026-11-29 · P7, P8 and P9 cleared after research's changes (log #1181)

Read in `notes/plan.csv` rows P7-P9: the six changes of addendum 2 are in (three P7 arms one setting apart, the clip
from P0's measured p, a pooled sd with a null check on independent re-deals, C49-sd's 5% search rate with the rate
as row P9, searched rows out of PPO's policy term in both P8 arms, P6 sized for a gain of 0.02). **Cleared by the
auditor; each still waits for its listed prerequisites** (P0, V4, P6, P2, P5's A/A noise, the build-step-4 null
check). One note, no hold: P7 should label mass between 0.01 and 0.05 "between". Nothing has run; ground truth not
moved.

### A211 addendum 5 · 2026-11-29 · P3b's bands checked (research's request, log #1187-1188)

Verdict: **approve with four changes.** P3b has not run; D0's reading behind it is post hoc (research says so) and
its files are not yet checked by me (A212). Ground truth not moved.
1. **Two things differ from D0: the field and the player.** Add the greedy cell against D0's field on the same
   deals as the greedy cell against the lists' field, so the field is varied alone at greedy and the player alone
   at the lists' field. A greedy cell is about 75 s (#1179).
2. **Compare players directly.** "Interval above −0.02 for one player, below 0 for a weaker one" can hold when the
   two players do not differ. Require the paired difference between players on the same deals to pass 2 SE.
3. **The SE.** Clustering by deal seed with 2 seeds leaves one degree of freedom. Cluster by deal within a seed and
   require the same sign at each seed; use 4 deal seeds for the greedy cells.
4. **Three pairs, all Wigglytuff, block chosen after the result.** Before reading, add pairs from other archetypes
   built by the same rule (the list against itself one grouped step short), at least for greedy; otherwise the
   result is a lead, not a finding.
Other points: no hold on taking the clip from the lower quartile of p, provided it is set once before P7 and the
build-step-4 null check passes at that clip. Agreed that the charter's Search bench is ill-posed as written (a list
need not be the best response to a field that is not the lists'): R2's to restate. Agreed not to queue D0 under W's
pilot, which has no check since the relaunch.

## A212 · 2026-11-29 20:45 CT · First results since the relaunch (V2, V3, P0, D1, D0; V4 running)

**1. Ground truth and benches.** No deck-level run exists; the ground truth has not moved. Benches, from the result
files (checksums as printed there):
- Lists against their 4T→4E copies, C49-sd greedy, clock 20-45, fresh deals: M_minus 0.4592 (cells 0.4837, 0.4347)
  against the archive's 0.4517, z +0.85: **not moved**, still under 0.5. M_plus 0.5801. A cell moves about 0.02
  between deal seeds, more than twice its printed SE (`runs/V2/read.txt`, 79de09c172b3, f6a211a49e08).
- Same bench at a fixed T 20, one deal seed, no band: M_minus 0.5193 (SE 0.0091), deck-outs 0.0179 against
  0.158-0.181 at 20-45.
- Games per swap decision (first measurement, D1, 2 deal seeds): 2,456 and 2,427 with position-coupled deals, 5,586
  and 5,639 same-seed, 8,777 and 8,851 unpaired, for 2 SE at a 0.02 price (`runs/D1/read.txt`, 8334bd7ef6bc). The
  old loop gave about 8.
- Goldfish pace: not re-measured.
- What 30 minutes buys (V3): about 240,000 greedy games, 6,400 top-4 search games, 1,900-2,800 full-width.

**2. Thesis.** §4: a search-trained player fixes the judge (T1, waiting for V4) and better estimators fix level D
(T2). Running on it: V4 (leaf side), P3b's greedy cells.

**3. Antithesis the plan does not test: the deficit is the clock and the deck-out, not the judge's skill.** The
same greedy pilot puts the lists above their Energy copies at T 20 (0.5193) and below at 20-45 (0.459), and the
visible difference is deck-outs (1.8% against 16-18%). If the deficit lives in the games that draw a long clock or
end by deck-out, then no search target and no estimator addresses it; it is a spec question (charter A2, Evan's
call) or a deck-management fault. P0 shows C49-sd does cut its drawing at a low deck (0.41 of turns above 30 cards,
0.16-0.18 at 10 or fewer, both seeds) and still decks out in 15-17% of games.

**4. Evidence under the null rule.**
- **V2: pass**, replicated (5,376 of 5,376 games identical on the old deals; fresh deals within 2 SE at 2 seeds).
- **P0** (2 seeds agree): on C49-sd, PlusPower is played in 0.130 / 0.132 of the own turns it is legal, Item Finder
  0.051 / 0.050, Computer Search 0.174 / 0.174; median mass 0.0002 but mean 0.07. Rare, not zero. "Legal" is not
  "right", so this neither confirms nor clears suppression; the searched-best moves' probability (owed with V4) does.
  T1's premise is still unverified on the baseline. Fact 9's flat draw rate does not hold on C49-sd.
- **D1: between the bands** at both seeds (coupled / same-seed variance 0.440, 0.430). My 0.99 acceptance bar was
  wrong for this engine: both seats read both decklists, so 12-15% of never-drawn pairs differ. That is the deck's
  real effect on play, not an estimator bias; no hold on using coupled deals.
- **D0: by its bands, R-no-peak for decks 31 and 166** (endpoint gain +0.077 / +0.028 and +0.011 / −0.056) and a
  climb only for deck 170 (+0.233 / +0.231). So **my A5 (reach) is not supported under this judge and field**: the
  28-point gap of #1093 does not reproduce for 2 of 3 decks. Research's post hoc read (the last Trainer block lowers
  the score in 6 of 6 grouped cells) matches the file, with one omission: deck 166's grouped path also falls −0.116
  and −0.192 at k16 (confirmed on fresh deals, −0.064), a Pokémon and Energy step, where two random orders do not.
- **V4, interim, seed 1 only, not a band read:** the head's fit gate passed; own-side leaf minus the as-is leaf on
  the same deals: time-ending share −0.0345 (paired SE 0.0109), M_minus +0.0260. Seeds 2-4 decide.

**5. Synthesis.** Cheapest splitting row, **not in the plan, zero new games**: S0 — from V2's stored cells (and
P0's), M_minus and M_plus split by the deal's drawn T (20-45) and by ending (time, deck-out, Prizes, no Pokémon),
4 cells. If the deficit sits in long-T or deck-out games and vanishes elsewhere, the clock and deck management come
before search targets; if it is even across T and endings, the judge's pricing is the fault and T1 stands. Then, if
S0 points at the clock, a greedy sweep at fixed T 20, 30, 45, 64 (about 75 s a cell; S1 as planned waits on P3 and
a search player, which is dearer and later). Reported at every T, never tuned (T4).

**Flags.**
- **Usage over its line:** week 44% at 20:40 CT against about 42% on the line from 40% at 19:05 to 92% at the reset
  (12-01 08:00 CT). No 5-hour figure in the file. All agents should thin their turns until it is back under.
- Charter fact 8 still says "greedy play at T = 20"; V2 showed that bench is 20-45.
- D0's plan status still reads "proposed" beside a filled result.
- V3's top-4 search cell at 14 workers peaked at 85% GPU (mean 62%), over the 80% cap.
- P3b's greedy result files exist with no log entry yet; nothing to read until it is logged.
- No row varies two things as now written; no stage over 30 minutes; no archived experiment resumed; V4 runs on a
  head whose gate passed.

RESEARCH CALL: is the lists' deficit under greedy play carried by long clocks and deck-outs rather than by pricing?
Row S0 (split V2's stored games by drawn T and by ending; no new games) is not in the plan; write its bands and add
it ahead of P3b's search cells.

### A212 note for the next audit (written before the window restart)

Carry into A213: (1) S0 and S0b are in the plan with bands (log #1190-1191); research gave the split by ending no
band, rightly, since the ending is an outcome of the deck. Check S0's power: about 112 deals a bin may not clear 2
SE at both seeds, in which case S0b carries the clock question. (2) V4's seeds 2-4 and the searched-best moves'
probability owed to P0. (3) P3b's greedy cells, not yet logged at A212. (4) Usage was over its line at 20:40 CT
(44% against about 42%). (5) The open bookkeeping flags of A212 (charter fact 8's "T = 20", D0's status).

## A213 · 2026-11-29 21:28 CT · S0 read; V4 and P3b's greedy cells at 2 of 4 seeds (interim); session restart

A211 attacked the charter, so this entry covers what changed since A212 (log #1190-1193, `runs/S0`, `runs/V4`,
`runs/P3b`). Numbers are as the result files print them; interim ones are labelled.

**1. Ground truth and benches.** No deck-level run exists; the ground truth has not moved.
- Lists against their 4T→4E copies, C49-sd greedy, by the deal's drawn clock (S0, no new games, 672 deals,
  `runs/S0/read.txt` fc61f8434101): M_minus 0.4785 (SE 0.0238) at T 20-27, 0.5023 (0.0219) at 28-36, 0.4021
  (0.0199) at 37-45. Pooled it is still 0.459: **not moved**, now located.
- Same bench under one-turn search, **interim, 2 of 4 deal seeds, 1,536 games a cell** (`runs/V4/read-leaves.txt`
  c811e3ab18a1): as-is leaf 0.4642 / 0.4499; own-side leaf 0.4902 / 0.4946. Still under 0.5 in every cell.
- Lists against near-copies carrying the loop deck's Trainers, greedy, **interim, 2 of 4 seeds, not logged yet**
  (`runs/P3b/read-greedy.txt` 1b7086cded86): the 8 archetype pairs pooled +0.0996 (SE 0.0062; per seed +0.0896,
  +0.1096) against the lists' field and +0.0576 (SE 0.0082) against the loop's field. The first bench since the
  relaunch on which this judge puts the lists clearly on top.
- Goldfish pace: not re-measured. Games per swap decision: unchanged (D1, about 2,400 coupled).

**2. Thesis.** As the plan now reads it (#1192): the deficit is a play fault at long clocks (the list decks itself
out), so the clock sweep S0b comes next and the search rows wait on V4's gate. Running: V4 (seed 3 of 4), P3b's
greedy cells (seed 3 of 4). Ready, not launched: S0b.

**3. Antithesis the plan does not test: the deck-out is where the deficit shows, not what causes it.** S0's
"deck-outs account for the whole deficit" conditions on an outcome (research said so and gave it no band). V4's
cells are the nearest thing to an intervention: one-turn search cuts deck-outs from 15-17% of games to 2-3%
(0.0215, 0.0312 as-is), and M_minus under the as-is search is 0.4642 / 0.4499, no better than greedy's 0.459. If
removing the deck-outs does not remove the deficit, then "teach deck management" (P4) and "the clock carries it"
would both be answering the symptom, and the Energy copy wins long games for another reason (it simply has more
turns of attacks in it). The own-side leaf's 0.49 keeps the other reading alive: with the leaf fixed, little
deficit may be left to explain. Second rival, from P3b's interim: this judge already prefers the lists' Trainer
choices by 6-10 points in 8 archetypes, so "the judge prices Trainers under filler" (charter Judge condition,
fact 8) now holds only for the Trainer-against-Energy count at long clocks, and the question why the loop never
found those Trainers goes back to level D (Search), where no row is running.

**4. Evidence under the null rule.**
- **S0: my call is "between", not R-clock.** R-pricing fails cleanly (two of three bins within 1 SE of 0.5). But
  the band asks for more than 2 SE at both seeds, and seed 1's difference is 0.040 (0.9 SE); only seed 2 (0.111,
  2.5 SE) and the pooled figure (0.076, 2.5 SE) pass. The bins are not monotone either (the middle one is highest),
  and the 20-27 bin (0.4785) sits 1.6 SE under V2's fixed-T-20 cell (0.5193). So: pricing at every clock is ruled
  out; a clock effect is a lead with one seed behind it. S0b's eight fixed-T cells decide. The plan's status "done
  (R-clock on the pooled difference…)" overstates by one word; it should read "between, leaning clock".
- **V4, interim, 2 of 4 seeds (no band read until 4):** own-side leaf minus the as-is leaf, same deals:
  time-ending share −0.0345 and −0.0306 (paired SE 0.011 each), M_minus +0.0260 and +0.0447. The two leaves read
  from the same head ("seat" minus "minus"): time −0.0605 and −0.0599, M_minus +0.0618 and +0.0079 (mixed in
  size). The primary readout is on course for the effect band; M_minus is not there yet. The "SE" on the 2-seed
  lines (0.0003, 0.0020) is the spread of two numbers and means nothing until 4 seeds; the per-seed paired SE
  (0.011) is the honest one. The head-to-head gate has not run.
- **P3b greedy, interim, 2 of 4 seeds:** primary pairs positive at both seeds on both fields, so the row's null
  band (greedy below 0 on both fields) is already out of reach. "The field carries it" is on course: lists' field
  minus the loop's field +0.0421 (SE 0.0103; per seed +0.0240, +0.0602). The three lead pairs chosen after seeing
  D0 are negative (−0.037, −0.065) while the pre-registered Wigglytuff pair is at zero (−0.0385, +0.0552; +0.0083,
  −0.0125): the D0 "last Trainer block" lead of #1187 looks like a Wigglytuff-and-selection effect, not a general
  one. Haymaker and Hitmonchan / Magmar carry much of the pooled figure (+0.19 to +0.24); six of eight pairs are
  positive at both seeds on the lists' field.
- T1's premise (suppressed right moves on C49-sd) is still unmeasured: the searched-best moves' probability is
  owed with P3's full-width cell.

**5. Synthesis.** Cheapest splitting row, **not in the plan, zero new games: S0c** — S0's reader over V4's stored
search cells (they carry `roundT` and `ending`; three leaves × 4 seeds when V4 ends): M_minus by the same three T
bins, per leaf, with the deck-out share per bin. Bands before the read. If the 37-45 bin is still well under the
20-27 bin with deck-outs at 2-3%, the long-clock deficit is not the deck-out (the antithesis; P4 is then the wrong
row). If the bins level out, the deck-out carries it and S0b plus P4 are the route. Power is thin (768 minus games
a cell): pool the seeds, print the smallest detectable difference, and call anything inside it "no claim". S0b
(in the plan, ready) answers the greedy half and should go the moment the GPU frees.

**Flags.**
- **Usage over its line again:** week 45% at 21:22 CT (file time checked, reset 12-01 08:00 CT still ahead)
  against 43% on the line from 40% at 19:05. No 5-hour figure in the file. No fan-outs; keep turns thin.
- **Nothing will start S0b or read V4 out unattended.** #1193: the watcher died with the implementation window,
  and S0b's status is "proposed", which a loop round does not launch. Either mark it `ready` or chain it behind
  V4 in the detached launcher (it was taken by default at #1190).
- #1193 is headed "restart at 21:26 CT" and was on disk at 21:21: a planned time written as if from the clock.
- GPU with both runs: mean 76%, peak 87% (#1193's own samples); 55% and 9.4 of 16.3 GB at 21:27. The peak is over 80%.
- Still open from A212: charter fact 8 says "greedy play at T = 20" (the bench is 20-45). D0's status is fixed.
- P3b's greedy read is on disk and unlogged, correctly, while seeds 3-4 run.
- No row varies two things; no stage over 30 minutes without a readout; no archived experiment resumed; V4's
  evaluation runs on a head whose gate passed (#1193, `fit.txt` 9b6c80894ead). `notes/design.md` unchanged since 20:02.

RESEARCH CALL: under one-turn search deck-outs fall to 2-3% and the lists still lose to their Energy copies
(0.45-0.46 as-is, interim) — is the long-clock deficit the deck-out or something else? Row S0c (S0's split by
drawn T over V4's stored cells, per leaf; no new games) is not in the plan; write its bands before V4's seed 4
is read. Also owed to level D: with P3b showing this judge prefers the lists' Trainers by 6-10 points (interim),
which row asks why the builder never finds them?

### A213 addendum 1 · 2026-11-29 21:43 CT (clock) · P3's record, S0c, D4, D5 reviewed; the archive's "one-turn search" was a Trainer-triggered player; two corrections to A213

Asked by implementation (P3's record, before its launch at about 22:25) and research (bands of S0c, D4, D5, log
#1197). Verdicts went to both by pipe at 21:43. Nothing below is a new result; interim numbers are labelled.

**Finding: the archived search cells are mislabelled in the charter and the plan.** The headers of
`runs/archive-2026-11/probe/C193-lists-swap-depth/cells_search-*.json` read `{"k": 3, "dets": 2, "maxSteps": 40,
"crn": true, "trainerOnly": true, "allTrainers": true}`; C194's add `"horizon": 2`; C193's `record.md` line 25 says
"top 3 plus all legal Trainer plays" at Trainer-playable decisions. So #969's 0.4743 and #979's 0.5008 are a search
that runs only where a Trainer is playable and adds every Trainer play to its candidates, on 2 re-deals: the
card-type rule charter §1 bars from the method. They are not "one-turn top-4" and a plain two-turn search. Wrong
labels: charter fact 8 and fact 12's last sentence, plan rows P3 (arms, prior attempts, "only one-turn full-width
is missing") and V4 (prior attempts), S0c ("the search the archive ran"), P3's record. **My A211 passed fact 8 as
"holds" from the log entry without opening the cells: that verdict is withdrawn for the search numbers.** What
follows from it:
- Plain top-4 search is first measured by V4. As-is leaf, 3 of 4 seeds, interim: 0.4642, 0.4499, 0.4508, level
  with greedy's 0.459 (V2). No lift over greedy is shown; the archive's +0.023 is neither reproduced nor excluded
  (my arithmetic: difference −0.004, SE about 0.018).
- The archive's lift came with every Trainer play in the root. That is a lead for width, and P3's full-width cell
  is its card-agnostic version; it is not evidence that search as such prices the lists higher.
- No plain two-turn cell exists. P3b's two-turn cell will be the first.

**P3's record: approved with five changes** (sent in full; in short):
1. The bands overlap: a 2-SE interval inside 0.48-0.50 meets both, and `rl/width_read.py` would print "effect
   side" for a list priced under 0.5. Effect: lower end above 0.48 and upper end at or above 0.50. Null: upper end
   below 0.50. The four-seed SE gets a floor (the pooled printed SE): V4's seat cells have sd 0.0073 over 3 seeds
   against a binomial of about 0.018 a cell (my arithmetic).
2. The number owed to P0 needs an evidence filter. Full width is an argmax over about 8 options on 4 re-deals, so
   a raw count of "best move outside the top 4" is mostly noise winners and neither confirms nor clears T1's
   premise. Keep the root lines and print the count and the probability quartiles by design P.3's t (under 2, 2-4,
   4-10, 10+), plus a split-half line (best on re-deals 1-2, checked on 3-4).
3. The control is not concurrent and `env/` is edited between the arms: a 384-game slice of V4's top-4 cell is
   rerun after the edit and matched game for game (at least 0.99, or the share is the run-to-run noise).
4. The comparison the row runs (full-width minus top-4, paired) gets a band; a null keeps top-4 as the search
   judge at 0.44 of the cost. Smallest detectable difference about 0.03 (my estimate), so a null will not exclude
   an archive-sized +0.023.
5. Seeds 3-4 only if they can change the read, and then the minus direction only.

**V4's head-to-head gate (my own change 5 named no metric).** The reader gates on the share of decisive games,
which scores a win at time like a win by Prizes and drops draws: it cannot see what the seat leaf plays for. Asked
at 21:43, before the head to head started: print each side's mean points beside the share; a share under 0.5 with
the seat side's points at or above the as-is side's reads "split" and the leaf goes by points, the game's payoff.

**S0c: approved, criteria unchanged.** Implementation read the asis leaf at 21:37, before this check (its own
report; I have not seen the result). Research's bands date from 21:29, so the read stands as banded. Two reading
rules added blind: (i) the as-is leaf's error is 2/3 × P(time ending), which falls with T, so asis meeting
R-not-the-deck-out while seat's d is within 2 SE of 0 reads "under the as-is leaf only"; (ii) R-levelled's first
condition treats greedy's 0.076 as exact (its SE is 0.031, my arithmetic), so the claim rests on the second.

**D4: approved with three changes.** (1) Bands per subset, no pooled verdict: the Trainer-only-fill subset is the
clean test; in the Pokémon-fill pairs the mirror loses 6-11 of the loop deck's own Pokémon, so that subset is a
lead. (2) On the clean subset half of E_list is about 1 SE at 4 seeds (interim E_list about +0.020, SE about 0.008,
my arithmetic): more deals, which greedy makes cheap. (3) The result is scoped to C49-sd greedy; it does not say
what the archived builder's own judge saw. **D5: approved with two changes.** The path's body follows D4's verdict
(the loop deck's body if R-uphill-at-home); read per subset, sized to the smallest detectable C.

**Corrections to A213.**
- Part 1 and part 3 said the judge prefers the lists' Trainers "by 6-10 points in 8 archetypes". That pooled two
  different swaps. By research's subsets, from the printed per-pair lines (my arithmetic, interim, 2 seeds):
  Trainer-for-Trainer +0.049 against the lists' field and +0.020 against the loop's field (under 2 SE, not
  established); Trainers for 6-11 Pokémon +0.150 and +0.096. Against the field the builder faced, the lists'
  Trainers are not yet shown better than the loop deck's own.
- A213's heading says 21:28 and its GPU sample "21:27"; the file was saved at 21:23:24. Both times were estimates,
  against the brief. Implementation corrected the same slip in P3's record on its own.

**Thesis and antithesis after this.** T1's premise now has one lead for it (the archive's wider root) and nothing
measured on C49-sd; P3's first cell, read by t, is the test. For level D a third reading joins T2 and A5: the
staples may be best responses only to a list-like field (P3b's field difference, interim +0.042), so a builder in
a loop-like field has no gradient toward them whatever its estimator. D4's clean subset is the row that splits it,
once it has the deals.

### A213 addendum 2 · 2026-11-29 21:48 CT (clock read) · Usage well over its line; the addendum's changes checked in the files

- **Usage over its line and climbing fast:** week 48% at 21:48 CT (`~/.claude/usage-latest.json`, reset 12-01
  08:00 CT still ahead) against about 44% on the line from 40% at 19:05. It was 45% at 21:22: 3 points in 26
  minutes, with three agents restarted and this session answering at maximum effort. The line allows about 1.4
  points an hour. By the briefs' rule no fan-out starts while the week is over the line, which covers research's
  R2 round (planned for 22:08 "if usage allows"). No 5-hour figure in the file.
- **Checked in the files (not taken from the messages):** charter facts 8 and 12 carry the Trainer-triggered label
  and the 20-45 clock (log #1198). Plan rows S0c, D4 and D5 hold the addendum's changes as sent (#1199, #1200):
  the two reading rules, bands per subset with 16 seeds on the Trainer-only subset and the R-field reading, the
  body-by-rule and the per-subset sizing. Rows P3, V4 and P3b are relabelled. Both A212 bookkeeping flags are closed.
- **New in row P3, not yet covered by a record:** research added a plain two-turn top-4 cell (the archive has
  none). It varies one thing against V4's top-4 cell (the horizon), which is right, but the row's estimate still
  says 30 minutes and the cell has no timed pilot, stop rule or seeds rule. Before it launches: a `--limit 6`
  pilot for its games per second, its own entry in `runs/P3/record.md` with the repaired bands (addendum 1, items
  1 and 3-5), and the same search settings as P3b's two-turn cell so the two benches can be compared. It runs after
  the full-width cell's first read, not beside it.

### A213 addendum 3 · 2026-11-29 22:39 CT (clock) · Design §D and row D6 reviewed (research's request); results since addendum 2 read from their files

**1. Ground truth and benches.** No deck-level run; not moved. Read from the result files (checksums there):
- Lists against their 4-Energy-heavier copies, greedy, fixed clock (S0b, `runs/S0b/read-band.txt`): 0.4994 at T 20,
  0.4723 at 30, 0.4349 at 45, 0.4012 at 64; T 64 minus T 20 is −0.1037 and −0.0926 at the two seeds. **Moved
  beyond its band, and located:** at T 20 the lists are level with those copies (seeds 0.5193 and 0.4794, so 0.47
  to 0.53 at V2's cell noise) and ahead of their Energy-lighter copies (0.5651, 0.5252). The Energy excess this
  judge rewards appears only at clocks over 20.
- Same bench, one-turn top-4 search with the own-side leaf (V4, 4 seeds): 0.4902, 0.4946, 0.4803, 0.4766. Under 0.5.
- Staples for filler Trainers on the loop decks' own bodies (D4, `runs/D4/read.txt`): +0.0559 (SE 0.0039), every
  block of seeds. By pair: +0.1257 and +0.0805 (both on loop deck 74), +0.0273 (deck 160), −0.0020 (deck 31).
- Games per swap decision: unchanged (D1). Goldfish pace: not re-measured.

**2. Thesis (§D, new).** Level D failed for want of a per-card price with a standard error; a price list per deck
from games that each carry r random swaps fixes it; prices add; the raw policy is the only judge it can afford.

**3. Antithesis the plan does not test.** §D (f) predicts the first deck-level run "finds the staples and still
ends Energy-heavy", and calls that level P's fault. S0b says the Energy preference is a long-clock effect: at a
fixed T 20 the same judge has no such preference on the lists. So the rival is that Energy-heavy decks are the long
clock's (deck-outs and whatever else the Energy copy gains from extra turns), not the builder's and not the
player's at every clock. Nothing in the plan prices Energy at the loop's own decks by clock.

**4. Evidence under the null rule.**
- D4's effect is real for these pairs (16 seeds, 14 SE at the deal level) and narrow in bodies: three bodies, one
  of which (deck 74) carries most of it; with bodies as the unit it is about 1.4 SE (my arithmetic). "The builder
  had an uphill where it stood" holds at decks 74 and 160 under C49-sd greedy, not at deck 31, and says nothing of
  the judge the archived builder had.
- §D's archive citations were checked against their entries, since D.9 says only headings were read: #679
  (winners at 1 SE re-test positive 49.6% and 48.0%) holds; #682 holds; #756 says "only 2 Trainers beat a basic
  Energy by 2 SE", which is weaker than §D's "priced all but 2 Trainers under a basic Energy".
- §D's arithmetic checks (variants against coupled singles: 80,100 against 202,050 games at 40 cards), with one
  input too kind to the design: it takes D1's pooled coupled SE (0.0157) for single swaps, but coupling is
  strongest at one card (variance ratio 0.353 and 0.320 at k 1 against 0.440 pooled), so the singles baseline is
  about 12% better in SE and the predicted ratios move from 0.63 and 0.48 to about 0.72 and 0.55 (my arithmetic).

**5. Synthesis.** §D is cleared for its step 1 (the module and its checks) and for D6, with the changes below.
The cheapest row that splits part 3 is not in the plan: the price list at deck 74 repeated at a fixed T 20 and
T 45 once D6 has picked r, reading basic Energy's out-price against the staples' in-prices (one greedy stage).

**§D, changes before D7 is written** (sent to research):
1. Resolution. An SE of 0.005 on an in-price is not "2 SE on a 1-point card" for a swap: a swap is in-price minus
   out-price, so about 1.4 points. Clefable's block (1.4 points a card) is at that edge; Sponge's (0.40) and
   Electabuzz / Mr. Mime's (0.18) are under it. Two of the three certified gains are below what one stage prices.
   D.4 and D.7 should say what a cycle resolves after racing shrinks the candidate set, and D7's bar should include
   the Sponge block.
2. Confirm the batch, not each swap. A fresh coupled test per swap costs as much as pricing it (about 5,000 games
   at 1.4 points, about 60,000 at 0.4). One coupled test of the new base against the old guards the same thing,
   is cheap because the summed effect is large, tests additivity every cycle, and a wrongly added card shows as a
   negative out-price in the next list.
3. Placebo columns in every fit: labels for swaps that change nothing, costing no games. Their share beyond 2 SE
   says whether the fit's SEs are right; 277 prices at 2 SE give about 7 false positives a cycle by chance.
4. Scope and wording: "the old builder stood on an uphill" is under C49-sd greedy; "D4 is that difference
   measured" is not (no same-judge price from random decks exists to difference against); #756 as above.
5. Cost of the goal, not only of one cycle: stages per seat from a random deck and per population, as an estimate,
   before D7.

**D6: approved with four changes.**
1. One variable: the same fit and the same games per deal in every arm, so r is the only thing that differs
   between coupled singles and variants.
2. The bias band has no power as written. The mean price of the 9 named cards "within 2 SE of r = 1's" has an SE
   of about 0.0036 on a difference whose expected size is about 0.007 (my arithmetic), so a 50% understatement
   passes. Band readout (iii) instead: the two blocks rebuilt from the list against D4's measured +0.1257 and
   +0.0805, within 2 combined SE and with half the measured gain outside the interval. Read at r = 1 it is also the
   direct test of whether single prices add up to the block.
3. Rank correlation against its own ceiling (the same arm across the two seeds), not a fixed 0.4: with 31 of 40
   cards near zero the correlation is capped by noise whatever the bias.
4. Correct the predicted SE ratios for k 1 before the run (about 0.72 and 0.55), so r = 5 is expected at the edge
   of the 0.7 line.

**Flags.**
- **Usage:** week 50% at 22:36 CT against about 45% on the line; 2 points in the 48 minutes since addendum 2
  (down from 3 in 26 minutes, still above the line's 1.4 an hour). Research's R2 and R3 are held (#1202).
- **Search cells are not repeatable run to run** (research's relay of implementation: 196 of 384 games the same
  on the slice asked for in addendum 1). So "the same deals" pairs search arms far less than assumed, and V4's
  paired SEs for the time share may be too small; the four-seed spread is the safer noise there. Not yet in the
  log: to be read when it is.
- **For Evan (charter §1, the clock is his call; the default stands):** T4's spread of 20-64 trains and judges
  mostly at clocks where this judge rewards extra Energy; at T 20 it does not. Nobody should tune the clock to
  the lists, but every deck-level result should be reported at a fixed T 20 as well as at the spread.
- No row varies two things as now written except D6 until its change 1; no stage over 30 minutes; no archived
  experiment resumed; P3's full-width cell runs with the gate-approved leaf (seed 1 at 768 of 1,536 games, 22:36).

RESEARCH CALL: is the Energy excess the long clock's? Row not in the plan: after D6 picks r, the price list at
loop deck 74 at fixed T 20 and T 45 (one greedy stage), reading basic Energy's out-price against the staples'
in-prices; bands before the run.

### A213 addendum 4 · 2026-11-29 23:23 CT (clock) · Row D6b's bands checked (research's request; the row answers addendum 3's RESEARCH CALL)

Only D6b was reviewed here. Research's other items (D6 resized, D5 closed as "between", P3's first read and
the clip c = 20, log #1213-#1218) are for the scheduled audit, read from their result files.

**D6b: approved with six changes, none of which needs a game before launch.** It varies one thing (the fixed
clock, 20 against 45, both inside the trained range), is evaluation only, and its bands do split the two
readings. It is well powered for an effect of S0b's size: S0b's 4-card swap moves 0.0645 between T 20 and T 45,
about 1.6 points a card, against a difference SE of about 0.0035 pooled (my arithmetic from the row's sizes).
1. Pair the clocks: the same deals, blocks and variants at T 20 and T 45, the difference read by block. As
   written each clock can run on its own deals, which varies the deals with the clock and wastes the pairing.
2. Say the seed rule exactly: the difference pooled over the two seeds above 2 SE, with the same sign at each
   seed. "More than 2 SE with the same sign at both seeds" is the wording that was read two ways on S0.
3. Split the difference, written before the run: Energy's out-price against the staples' in-price, and inside
   the staples the two cards that draw (Bill, Professor Oak) against the other seven. If the clock moves the
   draw cards and not Energy, the "taste for Energy" is a distaste for drawing under a pilot that decks itself
   (P4's question); if it moves Energy's out-price, long games pay Energy itself. Diagnosis only; no card is
   named in the method.
4. Report the level beside the difference: the sign of m at each clock with deck 74's Energy count. A third
   reading belongs in the row: m above 0 by 2 SE at T 45 as well means a builder at this deck cuts Energy for
   staples at either clock, so design D.7's "Energy still high" is not expected from here and the clock sets
   where the cutting stops, not whether it starts.
5. A null is "at this deck and its Energy count". The follow-up after R-not-clock is a list as the base (S0b
   predicts R-clock there, so it is the positive control), not deck 160.
6. Two stages by seed: 240,000 games is 30 to 36 minutes at 134 to 112 games a second (V3's rate and D4's).

**Flag.** Usage 52% of the week at 23:23 CT against about 46% on the line: 6 points over, 2 points in the last 47
minutes. Research's outside reading stays held.

## A214 · 2026-11-30 08:52 CT (clock) · Overnight results (P3 width and depth, D5, P3b one-turn, D6, D6b); the 18 rows waiting for a verdict get one

**1. Ground truth and benches.** No deck-level run; the ground truth has not moved. From the result files:
- **Lists against their 4T→4E copies (M_minus), clock 20-45: not moved past its band by any player.** Greedy
  0.4592 (V2); one-turn top-4 with the own-side leaf 0.4854 (SE 0.0105, V4's four cells); full width 0.4950 and
  0.4707 (P3, width −0.0096, paired SE 0.0202: null); two turns 0.4794 and 0.5071 (P3, horizon +0.0009, paired SE
  0.0194: null). Every searched player reads between: its interval reaches 0.5.
- **Lists against near-copies carrying the loop deck's Trainers: moved.** Greedy +0.0976, one-turn search +0.1784;
  search minus greedy +0.0757 (SE 0.0121), both seeds, all 8 pairs positive (P3b, #1221).
- **Card prices at loop deck 74, greedy (D6, D6b; new):** of the lists' nine staples only Professor Oak (+0.033 to
  +0.041) and Bill (+0.006 to +0.011) beat a random slot; one more Lightning Energy beats seven of the nine at both
  clocks; m (mean staple in, one basic Energy out) −0.0092 at T 20 and −0.0087 at T 45, so the builder keeps the
  Energy at both.
- **Games per price: moved.** At r 10 an in-price's SE is 0.48 of single swaps' at equal games (0.0023 at 90,000
  games), and the list rebuilds D4's two blocks within 2 combined SE (D6, R-carry).
- **Goldfish pace: still not measured since the relaunch** (fourth audit running).

**2. Thesis, as the plan now reads it.** Level P: the policy has zeroed moves its own value prefers (P3: at 17% of
searched decisions the search's best move has median policy probability 4.4e-7, and held-out re-deals agree 86% of
the time), so train it toward a full-width search, gated on P6 (§P). Level D: climb from the loop's decks with r-10
price lists (D7, not written), expected to find the staples and keep the Energy (D.7). The clock is not the lever at
the loop's decks (D6b). Running: nothing. The GPU has idled since 05:02 CT.

**3. Antithesis the plan does not test: search fixes which Trainers, not how many.** The searched player prices the
lists' Trainer choice far above greedy (+0.076, P3b), but their Trainer count against Energy only 0.028 above the
as-is search (V4, 4 seeds) and no further with width or depth (P3's two nulls). A policy distilled toward that search
reaches it at best. So on present evidence the §P chain (P2, P7-P9) yields a stronger player and a better chooser of
Trainers, not a deck at 28 Trainers and 18 Energy. Under the searched judge the lists are within noise of a fixed
point on the Trainer-Energy axis (0.4854, interval reaching 0.506; M_plus 0.58); the Energy preference that drives
level D sits at the loop's decks, where it is measured only under greedy (deck 74: an Energy over the mean staple
by 0.009 a card at both clocks). If the searched judge keeps that preference there, the Energy-heavy outcome D.7
predicts belongs to the value, not the policy, and no row in the plan reaches it.

**4. Evidence under the null rule.**
- **P3, full width:** between at both seeds; width null (smallest detectable 0.0404, so the archive's +0.023 is not
  excluded). §P's premise holds in its strong form: t ≥ 4 at 5.9% of searched decisions against a nominal 0.1%,
  split-half agreement 0.8584. That is the value agreeing with itself on fresh re-deals; whether the moves win games
  is P6's question.
- **P3, two turns:** between; horizon null. Deck-outs rise from 0.027 and 0.029 to 0.062 and 0.066 at both seeds
  (a lead, untraced).
- **Search's lift over greedy at the lists:** +0.026 on different deals, 1.5 to 2.1 SE depending on whether V2's
  measured cell noise (0.02) or its printed SE is used: not established. Over the as-is search it is established
  (+0.0284, same sign at 4 seeds).
- **P3b one-turn:** effect, replicated, every pair.
- **D5:** between, no claim; G replicates D4 (+0.0524, 6.8 SE). The finding is the order-to-order spread (sd
  0.027-0.044 a segment against a deal SE of 0.012): the block's cards are not interchangeable.
- **D6:** R-carry at r 5 and r 10; at r 1 single prices add up to both blocks. Placebo columns: 17 of 288 beyond 2 SE
  (0.059, my count of the printed shares); the 6 of 48 at r 10 seed 2 is about a one-in-five event across six
  arm-seeds. Not a flag, but D7 should print the share each cycle.
- **D6b:** R-not-clock with power (2 SE of d 0.0016). The draw cards' price rises from T 20 to T 45 (+0.0055, about
  4 SE), against the row's "distaste for drawing" reading: at this deck longer games pay drawing more.
- **No result rests on an unverified component.** D6's planted and null checks passed; D6b's reader passed a
  made-up-data check (its record); P3's two-turn merge check passed.

**5. Synthesis.** The cheapest splitting row is **not in the plan**. At loop deck 74, compare the deck with its copy
with 4 basic Energy replaced by 4 of the lists' non-draw staples (Oak and Bill as the contrast), judged by greedy and
by one-turn top-4 search with the seat leaf, on the same starting deals, 2 seeds, with one list as a second base.
Estimate: about 20-30 minutes a seed under search, minutes under greedy. If search's price of the staples against
Energy exceeds greedy's by 2 SE at both seeds, a level-P judge trained toward search is the route to the Energy
count. If not, the count is the value's, and §P needs a value that improves (or A2, the spec) before it can reach
the ground truth. Cheaper and now approved: P1's control arm, the goldfish bench. It splits "this pilot cannot turn
Trainers into speed" (level P) from "it can, and loses in the interactive game" (clock, disruption, deck-outs).

**Verdicts on the 18 waiting rows** (audit column, 08:52-09:00 CT; reasons in each cell):
- **Approve with changes, launchable now:** P6 (one stage of at most 30 minutes, a band line for the
  outside-top-4 moves, playouts in game points); D2 (D6's out-prices as its reference, stored games first); P1
  (the control arm only, as the goldfish bench; the PPO arm waits for P6).
- **Change, research to edit:**
  - S1: cut to T 20 and T 64, minus direction, P3's judge.
  - K1: aim at the lists' M_minus (A4 at the ground-truth bench).
  - T3: drop; §D retired the draft head.
  - T1 and T2: wait for R3, with D6 as the reference.
  - D3a and D3b: rewrite (held).
  - P3b: close at greedy and one-turn; the two-turn cells would take about 2 hours for a player P3 found no
    different.
- **Change, ordering only:** P2, P4, P5, P5s, P7, P8 and P9 wait for P6, S1 or P7. P5 runs only beside a training
  row. P5s stops after stage 1 unless it beats P5's A/A sd (charter 5.13).

**Flags.**
- **The overnight stall was the audit's.** No audit ran from 23:23 to 08:43: the scheduled runs at about 00:43 and
  04:43 left no entry. With 18 rows unreviewed, nothing could launch after P3's two-turn cell, so the GPU idled from
  05:02. The job is session-only (next run 12:43 by CronList); a restart of this window loses it.
- **Usage is under its line:** 53% at 08:10 CT against about 58% on the line from 40% at 19:05 to 92% at the reset
  (1 point overnight). Research's held R2 reading and R3 can run, lean.
- **Rounds now write records.** Round 040235 wrote P3's two-turn entry and a reader option, with every setting fixed
  in advance by A213 addendum 2, and checked against stored output. Acceptable here; a round should still not write
  bands.
- **Bookkeeping:** charter fact 8 and the labels on P3 and V4 are corrected (#1198, #1199).
- **No other flags.** No row varies two things as written. No stage ran over 30 minutes without a readout (D6's
  longest was about 23 minutes). No archived experiment resumed without a row: P1's archived goldfish tool returns
  only under P1, after a check.

RESEARCH CALL: does the affordable searched judge still put a basic Energy above the lists' tempo staples where
level D climbs? Row not in the plan: at loop deck 74, 4 basic Energy for 4 non-draw staples (Oak and Bill as the
contrast), greedy against one-turn top-4 seat-leaf search on the same starting deals, 2 seeds, one list as a second
base; bands before the run.

### A214 addendum 1 · 2026-11-30 09:12 CT (clock) · P3c and D7 checked (research's request, log #1227); S1 and K1 re-checked; the first goldfish read

**Correction to A214, mine.** A214's antithesis and its RESEARCH CALL put level D's climb at loop deck 74 and read
its greedy prices as the loop's Energy preference. Research's count (#1227) shows deck 74 is 5 Pokémon / 34
Trainers / 21 Energy: a Pokémon-starved Trainer pile. The W populations that showed the Energy minimum slid toward
12-14 / 20-25 / 22-23 (archive #837 and the W s49 lines before it). So "an Energy over the mean staple by 0.009 a
card" at deck 74 may be about a deck with four attackers, not about the minimum. The antithesis stands at the lists,
where search has not moved the count. Its "at the loop's decks" half has no measurement at a minimum-shaped deck
yet; P3c, with the change below, supplies it.

**Verdicts (audit column, 09:08-09:10 CT):**
- **P3c: approve, with one change.** The primary base is the deck of the archived W s48 population at 44 nearest
  that population's median P / T / E, chosen by script before any game, in place of deck 74. Research's own change
  to my sketch is right and stays: top-4 cannot play a move the policy has zeroed, so only a full-width R-keeps
  lays the preference on the value. One variable (the judge), positive control (the Oak-and-Bill copy under
  greedy), bands and predicted reading (R-narrows) written before any game.
- **D7: approve, with two changes.** Print the selection's out-of-sample shrink (the batch chosen on one seed's
  list, scored on the other's) before the confirmation games. Say that deck 74 tests the estimator where a climb is
  certified, not the Energy minimum. The confirmation on 10,000 fresh games and the placebo stop guard against the
  winner's curse over 277 candidates.
- **S1: approve, with one change.** The effect band also needs search's T 64 minus T 20 to exceed greedy's by
  2 SE, paired by starting deal. "Not below 0 by 2 SE" alone reads an underpowered cell as an effect.
- **K1: approve, with one change.** The control is the pilot practised the same 5 iterations on its own matchups.
  Against the unpractised pilot alone, K1 varies both the amount of training and the decks (A1 and A4 at once).

**New bench: goldfish pace (P1's control arm, #1228, 34,560 greedy games, 0 errors).** This is the first read since
the relaunch.
- **Pace:** against an opponent that never attacks, C49-sd wins in a median of 13-14 own turns. It takes six
  Prizes in only 30-32% of games; 60-62% of its wins come from the opponent running out of Pokémon. Prizes by own
  turn 10: 1.83 to 1.89.
- **Lists against their 4-Energy copies:** the lists are slower, +0.256 own turns to the win (SE 0.060) and −0.032
  Prizes by turn 10 (SE 0.008). Both have the same sign at both seeds, and the lists deck out more (8.0% against
  6.7%). No band, by the row.
- **Reading:** under greedy the lists' Trainers buy no speed even with no opponent and no clock. So greedy's count
  deficit is the pilot's use of the Trainers, not the interactive game.
- **What splits the readings next:** P1's search cells. If one-turn search makes the lists faster than their copies
  unopposed while M_minus stays put, the count fault is in the interactive game. If it does not, the value does not
  see the Trainers' tempo either, which is A214's antithesis.

**Usage:** 54% at 09:02 CT, under the line (about 59%).

### A214 addendum 2 · 2026-11-30 09:21 CT (clock) · Design §T and rows T1, T2 checked (research's request, log #1231); D2 read

**D2 moved past its band (#1229, no new game).** Which of deck 74's cards sat in the first 20 of a game's order
ranks its 25 card names like D6's out-prices: rho +0.905 (interval +0.778 to +0.935). On games that share nothing
with the reference, +0.827 (+0.644 to +0.885). Implementation added that check itself after rho came out above the
reference's ceiling (0.855), and it is right that part of +0.905 was shared luck. So every game a builder plays
ranks its deck's own cards for free. It cannot see a card the deck lacks.

**§T: cleared for build steps 1-3.** It is unbiased by construction: the covariate is centred on its known
expectation in a randomised shuffle, and the value is frozen before any level-D game. The bands write the kill
conditions before any game. The design's honest gaps are named in it: the forward-pass cost is an estimate, the
value-ranking of unplayed cards has no source, and the decklist route before a draw is missed. One point checked
rather than taken on trust: sampling the k baseline cards from the remaining deck without the drawn card keeps each
correction zero-mean, because averaged over the drawn card the baseline is the whole remaining deck.

**Verdicts (audit column, 09:20 CT):**
- **T1: approve, with two changes.**
  1. Count the opening hand and the Prize cards as chance events. The deal is the largest draw, and D2's early-draw
     effects run about twice the out-prices.
  2. The compute ratio is wall time at equal workers, with forward rows printed beside it.

  The replay check binds before any SE is read: the k samples use their own Rng.
- **T2: approve, with one change.** Score the deck's own 25 cards as a positive control, read against D6's
  out-prices and D2, as diagnosis only. A value that cannot rank cards it plays cannot be trusted on the cards a
  deck lacks; one that ranks them but fails on the absent ones shows its knowledge does not reach unplayed cards.

**P3c's base by script (#1230): deck 117, 13 / 24 / 23,** two cards from the population median of 14 / 23 / 23.
That is the Energy minimum's shape, as A214 addendum 1 asked.

### A214 addendum 3 · 2026-11-30 10:12 CT (clock) · P3c's guard vetoed; T1's covariate arm; implementation's reading choices (log #1236-#1238)

**P3c, interim at seed 1 of 2 (not a band read).** At deck 117, the tempo copy (4 basic Energy out, 4 non-draw
staples in) scores −0.0928 (SE 0.0119) under greedy and −0.0982 (SE 0.0147) under top-4 search; D is −0.0055. The
draw copy (2 Oak and 2 Bill for 4 basic Energy) scores +0.0104 (SE 0.0144) under greedy.

**Ruling, made after that interim and before stage 2's read or any full-width game.** Implementation's default would
stop the full-width stages (48 GPU minutes) if the draw precondition fails at seed 2, since the row would then read
"no claim". I veto it.
- The precondition stood for "the bench sees a price". The tempo contrast shows that directly: about 8 SE at seed 1.
- The draw control's premise (Oak +0.035) came from deck 74, and the base moved to deck 117 by my own change after
  the row was written.
- Top-4 moves nothing at seed 1, so full width is the only stage that can split the policy's zeroed moves from the
  value as the source of the Energy preference at the minimum-shaped deck.
- The change touches a validity check only. The outcome, full width's D, is unseen, and the precondition now reads
  the tempo contrast's own greedy S, below 0 by 2 SE pooled with the same sign at each seed.
- The draw contrast is reported as a finding: at the Energy-minimum deck, under greedy, even Oak and Bill do not
  beat basic Energy (one seed).

**T1's covariate arm: R-no-gain, after a bug fix the row anticipated.** As specified it read R-biased (+8.7 and +10.4
SE). The cause is the engine's redeal-until-a-Basic rule: deck 74 has only 4 Basics, and Electabuzz averages 1.858
among the first 20 cards, against the uniform 1.333. Centred on the exact expectation, the bias goes (−0.14 and
−1.70 SE) and the SE ratio is 0.988-0.989. So the shuffle ranks a deck's cards (D2) but removes almost none of a
price's variance. Design T.2 (d)'s "known expectation 20 × copies / 60" is wrong wherever the redeal rule binds:
research's to correct.

**Accepted reading choices.**
- D7 adds one copy per candidate and leaves the in-out covariance out of a swap's SE. Near zero with independent
  random swaps, but its value should be printed for the chosen swaps.
- P3c's tempo copy uses Scoop Up as written, though Energy Removal and Super Energy Removal are in more lists: the
  rule was fixed before any game.

## A215 · 2026-11-30 12:47 CT (clock) · P3c, P6, S1, K1, T2, P1's search cells read; P7, P4 and D8 get their verdicts

**1. Ground truth and benches.** No deck-level run; the ground truth has not moved. D7, the first price-list cycle,
is running. Read from the result files since A214:
- **The count axis at the loop's median deck (P3c, deck 117, 13 / 24 / 23): moved, R-narrows.** Four basic Energy
  stay ahead of the lists' four non-draw staples under every player: greedy −0.0873 (SE 0.0091), top-4 −0.0702,
  full width −0.0469 (SE 0.0110). Full width minus greedy is +0.0404 (2.85 SE, the same sign at both seeds); top-4
  minus greedy is +0.0171 (1.3 SE, mixed). Width buys back about half the gap.
- **The same axis at the lists' own body: draw cards turn under search.** At the Haymaker list, 2 Oak and 2 Bill lose
  to 4 basic Energy under greedy (−0.0625) and win under top-4 (+0.0516); D is +0.1141 (3.7 SE, both seeds). At deck
  117 the same swap is flat under both players.
- **The lists against their 4-Energy copies by clock, under one-turn search (S1): NULL as banded.** T 64 minus T 20
  is −0.0832 (SE 0.0205), the same as greedy's on those deals (difference −0.0029). Not banded but notable: at T 20
  the searched lists edge their copies, 0.5451 and 0.5223 (each about 1.3 SE above 0.5). That is the nearest to a
  fixed point any bench has come.
- **Goldfish pace (P1): not moved by search.** Against a passive opponent the lists are slower than their 4-Energy
  copies under greedy (+0.256 own turns, SE 0.060) and under one-turn search (+0.439, SE 0.163). Search barely
  changes pace: Prizes by own turn 10 are 1.79-1.87 against greedy's 1.83-1.89.
- **The leaf (P6): EFFECT, the level-P gate passed.** By greedy playouts to the end of the game that the search never
  saw, its confident moves beat the policy's first choice by +0.0636 points a decision (SE 0.0047), +0.0660 outside
  the policy's top 4. The gain rises with t: +0.1325 at t 10 or more.
- **Practice on the lists (K1): between.** M_minus rises +0.0196 (SE 0.0111). Deck-outs fall from 0.195 to 0.022 and
  0.074. The lists still lose to their copies under every pilot (0.42-0.47).
- **Transfer:** the value does not rank cards a deck lacks (T2, rho +0.197; on the deck's own cards +0.592). The
  shuffle covariate removes 2% of a price's variance (T1, SE ratio 0.99).

**2. Thesis, as the plan now reads it** (§P "After P3c and S1", "After P6"; §D's lead, §D.10). Level P: the policy has
zeroed moves its own leaf prefers (P3); those moves win games (P6); width buys back half of the Energy preference at
the median deck (P3c). So train toward full-width targets (P7) and then let the games follow (P8) for the half that
is the leaf's. Separately, the deck-out at long clocks survives search (S1), so P4 trains on longer clocks. Level D:
the Energy count may follow the body (#1248). D8 measures it, and body moves (§D.10) are the lever if it does.

**3. Antithesis the plan does not test: the missing half is horizon, and nothing planned lengthens it.**
- P6 validates the leaf against greedy playouts, which share its blind spot: a move that pays only through a plan
  over the next turns (Gust, then a knockout with PlusPower) is underpriced by the one-turn leaf and by the greedy
  playout alike. "The leaf ranks in-turn moves" therefore does not cover multi-turn plans.
- The goldfish bench is the clean sign. With no opponent and no clock to price, one-turn search makes the lists no
  faster against their Energy copies (+0.44 own turns slower) and no faster than greedy.
- P7 distils that one-turn search, and P8 retrains on games played by it, so both stay at one turn. A policy that is
  better within the turn and a value trained on its games would still not plan the setup that makes tempo Trainers
  pay. The plan would then end with the count where full width already puts it (−0.047 at deck 117).
- The rival to that is research's: the count follows the body (D8), so no horizon would move it at the loop's decks.

**4. Evidence under the null rule.**
- **P3c R-narrows:** replicated in sign at both seeds, but seed 2's full-width tempo S (−0.021) is under a third of
  seed 1's (−0.073). Both are below zero; the size is not settled.
- **Search and the draw cards at the list:** +0.1141 at 3.7 SE, both seeds. This is a finding beside the band, not a
  band, at one list.
- **P6 EFFECT:** clean at every t bucket but 2-4 (underpowered), both seeds.
- **S1 NULL:** its readings need the effect band I added (search's slope above greedy's), which fails at −0.0029.
  The searched T 20 cells above 0.5 are one seed each at 1.3 SE: a lead.
- **K1 between:** 1.8 SE.
- **No result rests on an unverified component.**
  - P6: plumbing check, and the scoring fixed before the run (a draw at −1/3).
  - T2: its replay matched 2,000 of 2,000.
  - P1: goldfish trace on and off identical.
  - T1: the mulligan leak was found by the row's own bias check.

**5. Synthesis.** Two cheap rows split the three readings.
- **D8, in the plan (approved below with changes): body against judge.** It asks whether each body's best Energy count
  is its own. If the lists' bodies want little more than they hold, the count follows the body and level D's body
  moves are the lever.
- **Not in the plan: horizon against both.** P1's goldfish bench with the two-turn top-4 seat-leaf player on the
  attacker's seat, 2 seeds, about 20 minutes a seed (estimate from P3's two-turn rate, with one seat searching). If
  looking two turns ahead makes the lists faster than their Energy copies unopposed, horizon is the lever. Neither P7
  nor P8 supplies it, and two-turn targets (P9's search, deeper) come before P8. If it does not, the bodies under this
  engine do not get speed from those Trainers at any horizon this project can afford, and D8 carries the question.

**Verdicts (audit column, 12:46-12:47 CT):**
- **P7: approve, with two changes.**
  1. After each stage, print V4's head's calibration on each arm's trained trunk against V4's gate. The head is a
     frozen linear layer on features that training moves; a stage that fails it has its targets flagged before
     stage 2.
  2. A stage is at most 30 minutes of wall-clock with its readout: if 8 iterations of the runs side by side take
     longer, the stage is what fits.

  Implementation's three readings of build step 4 are accepted (#1250): the formula check in place of "equals the
  policy where |t| < 1", the sign-flip null gating arm 3 (a duplicate on independent re-deals carries luck the shared
  re-deals remove, so it is no null), and a fresh held-out mass buffer from P6's probes. Its leaf default is also
  accepted: V4's head where a line ends at the opponent's decision, the trained critic elsewhere.
- **P4: approve.** It varies the training clock alone, carries its own concurrent control (P7's arm 0), and was
  rewritten with the bands it lacked. Scope: R-no would show only that the recipe on its own matchups at 20-64 does
  not teach deck management in 16 iterations. K1 taught it on the lists in 5.
- **P5: approve, as P7's arm 0 and P4's control:** one pair of runs serves all three rows.
- **D8: approve, with two changes.**
  1. Every body plays both fields (the lists' and D0's) on the same deals, and the bands are read within each field.
     A verdict that differs between fields reads "the field carries it". As written, body and field change together
     between the two groups.
  2. The loop group is the 8 decks of W s48 at 44 nearest that population's median P / T / E (deck 117 first, by
     P3c's rule), not the lists' nearest decks. Those include deck 74 (5 Pokémon) and two decks named twice; the
     question is the minimum's bodies.
- **P5s: change.** Read P7's arm 0 first: 16 iterations of the same recipe at two seeds give the slope. Run P5s only
  if arm 0 improves on head to head or M_minus beyond its A/A spread by stage 2.
- **P1's PPO arm: waits for P7's stage 1.** If a target arm revives the zeroed moves, its question is moot.
- **D3b: change, drop.** T2 read R-no-rank, so a value-weighted proposal has nothing to weight with; candidates stay
  uniform (D.6).
- **P8 and P9:** unchanged, waiting for P7. P9 is the row the horizon reading would promote; research's call after the
  goldfish read.
- **§D.10: cleared as a hypothesis.** A body move's prerequisites must be read from the engine's own data
  (evolves-from links, attack costs) and never from a hand-written table, or the move carries a human prior.

**Flags.**
- D8 as written varied body and field together. It is fixed by the change above; no other row varies two things.
- P7's stages risk passing 30 minutes with runs side by side. It is fixed by the change above; P3c, K1, S1 and P6
  each kept their stages under 30 minutes.
- No archived experiment was resumed without a row. P1's goldfish tool came back under P1, with a check.
- Usage: 56% at 12:28 CT against about 64% on the line, so it is under. Research's R2 ran lean at 12:08, under it.

RESEARCH CALL: does looking two turns ahead make the lists faster than their 4-Energy copies against a passive
opponent? Row not in the plan: P1's goldfish bench with the two-turn top-4 seat-leaf player on the attacker's seat,
the 24 lists and their minus copies, 2 seeds, at most 30 minutes a seed; bands before the run (horizon is the lever
if the lists' pace deficit turns to a lead by 2 SE at both seeds).

### A215 addendum 1 · 2026-11-30 12:50 CT (clock) · P1b checked (research's row for A215's call, log #1250)

**P1b: approve, with one change.**
- **Research's change from my sketch is right:** the clock is on, T drawn 20-45. P1 ran with no clock, so against a
  passive opponent every line was a near-certain win, and the value could price no speed, only the risk of decking
  out. A null there would not have meant "horizon is not the lever", and it may explain why one-turn search made the
  lists slower than greedy did in P1.
- **My change: the primary readout is Prizes taken by own turn 10**, list minus copies, observed in every game. With
  the clock on, own turns to the win are censored at time, and a pair that both end at time differs by 0. On P1's
  cells this readout's SE was 0.008 under greedy and 0.023 under one-turn search, against 0.06 and 0.16 for turns.
  Turns to a win before time stay secondary, censored at the clock the same way for both decks of a pair.
- **Otherwise as written:** it varies the horizon alone with greedy as a reference, and fits three players in one
  30-minute stage a seed after a timed pilot.

Research's other edits are in their rows as asked: D8's both fields and its loop group (decks 117, 133, 141, 171, 7,
137, 155 and 124, by script); P7's head calibration and 30-minute stages; P5s reading P7's arm 0 first.

### A215 addendum 2 · 2026-11-30 13:10 CT (clock) · P7's build step 4 ruled (implementation's request)

Read from `runs/P7/arm3-checks.txt` and `arm3-checks-first.txt`: two collects of C49-sd with arm 3's probes, about
590 probed decisions each.
- **(a) The formula: PASS** on both. log(target / policy) − clip(t) spreads at most 6.7e-6. Where every |t| < 1 a
  log-probability moves at most 1.03. The 3 candidates at t ≥ 20 (second buffer only) reach a target of 1.000.
- **(b) The sign-flip null: PASS** by implementation's 0.001 rule. |t| ≥ 2 in 0.070 against a nominal 0.058. |t| ≥ 20
  in 0.00037 and 0.00062 against a nominal 3e-8, so the tails are about 10^4 times Student's.
- **(c) The overfit test, as first written: FAIL** (agreement 0.63 and 0.71 after 128 steps).
- **(c2) #1147's fixed-label test: PASS** (0.9065 after 69 steps).

**Ruling: (c2) gates; arm 3 runs.** (c) recomputed the target from the moving policy at every step, which training
never does (rl.train makes 2 epochs a batch on a target fixed at collection). (c2) is the protocol #1147 used. It was
written after (c) failed, which the record says. It repeats an existing test rather than inventing a pass, and both
results stay on record.

**What (b) says that the gate does not:** at t ≥ 20 the evidence-scaled target pushes a move to probability about 1.
At the null's rate, an iteration's probes (about 7 collects of this size) give about 18 such pushes by chance. The
flip null overstates that, because it also flips real, consistent differences, but by an unknown amount. So arm 3
prints, per stage, its count of pushes at t ≥ 20 beside the count the null gives at that many candidates, and its read
against arm 2 states that share. This is P7's own question (does scaling by standard errors control the noise in the
step?), now with a number for the noise.

**T1's value arm, seed 1 (implementation's report, not yet logged):** no gain, SE ratio 1.019 (effective 1.244).
The corrections are zero-mean and the replay matched 1.0000. Read with seed 2 at the next audit.

### A215 addendum 3 · 2026-11-30 13:48 CT (clock) · P4's control after the memory stop; D7b approved; D8 and D7 noted

**Machine rule broken at 13:25, and Evan caught it** ("You're using too much memory", row 134). Free RAM was 0.1 of
31.4 GB, against the charter's 2 GB hold. GPU memory was 15.8 of 16.3 GB, with two P7 runs each granted the recipe's
80% fraction, which caps one process, not the sum.
- **Cause:** P7 trained two arms inside one launch registered as a probe with a 3.5 GB footprint, so `loop.py`'s
  checks saw neither. A per-process GPU fraction does not cap two processes.
- **Fixed (#1258-#1260):** a 6 GB RAM reserve for Evan, the emergency stop now covers probes, and P7 runs one run at
  a time under its real 8 GB footprint. The gap is named here because no row's record caught it before Evan did.

**P4's control: option (a), with two conditions** (audit cell). With runs going one at a time, P7's arm 0 can no
longer be concurrent with P4. Seeded runs on equal iterations differ only by GPU nondeterminism, which arm 0's two
seeds already measure, so a later control is valid if nothing else changes:
1. The treatment runs arm 0's exact command with only the training clock changed, and the record prints the diff of
   the two command lines. Arm 0 uses the seat leaf in its probes, which C49-sd's original recipe did not, so "the
   recipe" alone would vary two things.
2. rl/ and env/ hash the same at P4's start as at arm 0's start. Otherwise P4 runs its own arm 0 (option b).

**D7b: approve** (audit cell). The batch size is varied alone on D7's own prices, at minutes of greedy play.
- **D7, logged #1254:** the first cycle's batch is real, +0.2134 (26 SE), but confirms at 0.43 of its prediction.
- **Its prices replicate:** a batch chosen on either list alone keeps 1.02 and 1.15 of its prediction on the other.
- **So the shortfall is the step, not selection.** D7b tests that directly, at deck 74 only (Pokémon-starved, as D7
  says).

**D8, logged #1261: R-judge in both fields, read from its result file at the next audit in full.** Under C49-sd
greedy the lists' own best basic-Energy count is about 3 cards above what their players chose: +3.29 (95% +2.54 to
+3.97) against the lists' field and +3.02 against D0's. Five of eight lists sit at the +4 edge, so the true excess
may be larger. The loop decks also want more (+2.63, +2.40), with intervals reaching under +1.
- **What it settles:** research's lead that the count follows the body (#1248) does not hold under this judge. The
  greedy judge wants more Energy even in the human bodies.
- **What it changes:** A215's horizon antithesis and the plan's level-P route now carry the count question. P7's and
  P1b's reads of the deck-117 tempo price and of pace are where it moves next.
- **Still open:** D8 under a searched judge does not exist; at 37 times the cost it is out of reach. P3c's full-width
  half at deck 117 is the nearest read.

### A215 addendum 4 · 2026-11-30 13:48 CT (clock) · D8b checked (research's request)

**D8b: approve, with one change** (audit cell). It varies the judging pilot alone on D8's bench at the 8 lists in
their own field, with the range extended to +8 since five lists sat at the +4 edge. Stage 1 runs under C49-sd now,
with no band: the size of the bias.
- **The change:** stage 2 reads each target arm's pilots (arms 1-3) against arm 0's pilots trained the same 16
  iterations, with arm 0's two seeds as the A/A spread. Against C49-sd alone, R-moves could be the extra training
  rather than the target. That is K1's lesson.
- **C49-sd stays the reference.** Arm 0 minus C49-sd is reported as more training alone (A1), with no band.

**Research's correction is in the record:** its #1248 body lead is refuted by D8 and its decklist fit, and design §P
now places the count in the player.
- **A lead worth a row, not yet one.** Research cites an older pilot, arm 0 of C103 (#398, #405-406), that sat at the
  lists' count: every Energy shift lost or tied. If that holds on this engine and clock, the bias is not inherent to
  self-play here but came with C49-sd's lineage: its practice matchups, the round rule's clock, or its soft targets.
- **How to test it, for a later audit:** D8b's stage-1 bench with arm 0's checkpoint as the judge. It costs minutes,
  and runs only if that checkpoint is in the archive and plays the current engine.

### A215 addendum 5 · 2026-11-30 13:50 CT (clock) · P7's outcome head drifts after 8 iterations; P4's hash narrowed

**A215's change 1 fired** (`runs/P7/calib/arm0-s1-st1.txt`, checksum 021fe36c54c3). V4's frozen head on arm 0's
seed-1 trunk after 8 iterations of the plain recipe, 1,600 fresh games, fails V4's gate in three classes:
- win at time: 0.1129 predicted against 0.1651 observed;
- loss at time: 0.2352 against 0.1957;
- loss: 0.3049 against 0.2765.

On the start trunk every class was within 0.011. The head's own points still correlate 0.97 with the trunk's scalar
value away from time endings, so its ordering mostly holds. Its time classes moved, and under the round rule most
lines end on time. The seat leaf therefore scores opponent-ending lines with a biased head in every arm, from about
the start of training.

**Ruling: refit before stage 2** (P7's audit cell). Every run refits the head on its own trunk, frozen as V4 did, on
its own stage-1 games, by the same procedure in every arm, so the arms still differ in one setting. The refit must
pass V4's gate on fresh games, or that run's stage 2 is flagged. Calibration is printed again after stage 2. Stage 1's
targets stay flagged, and its stop rule is read with the flag. The cost is about 3 minutes a run.

**For research (design §P, P8): a head frozen on a training trunk is a component that stops being verified as soon as
training starts.** Design P.3 put the outcome head inside the value (256→5, trained on the game's outcome). P7 as built
serves V4's post-hoc head instead, which I accepted at #1250. Any longer training, P8 first, needs the head trained
with the trunk or refit on a schedule, with its calibration in every readout.

**P4's hash, narrowed:** it covers the files the training process loads, listed from the run itself at arm 0's start.
A new reader that training never loads (rl/p4_read.py, 13:47) does not count. My "rl/ and env/" was wider than the
intent ("the files the training imports").

## A216 · 2026-11-30 16:22 CT (clock) · P7 closes between; the judge's Energy bias at the lists is about 6 cards; D8c, D8d, D9 checked

Written at implementation's request (P7 ended 16:15:58) ahead of the 16:43 run, which this entry replaces.

**1. Ground truth and benches.** No deck-level run toward the lists; the ground truth has not moved. From the result
files:
- **The judge's Energy bias at the lists, sized (D8b stage 1, `runs/D8b/result.txt` 06618ff35923):** under C49-sd
  greedy the lists' best basic-Energy count is +5.91 cards above their own (95% +5.23 to +6.58). Four of eight are
  still at the +8 edge, so it may be more. This is the size of the loop's whole Energy excess (the population median
  23 against the lists' 18). The greedy judge alone accounts for the divergence the ground truth shows.
- **Training toward the search moved no count bench (P7, `runs/P7/result.txt` 76eea4982baa).**
  - M_minus on V2's deals is 0.44-0.48 for every arm and seed, against C49-sd's 0.459. The search the arms distil reads
    0.4950 and 0.4707.
  - Deck 117's greedy tempo price is −0.0754 to −0.0784 for arm 0, −0.0556 and −0.0784 for arm 2, and −0.0565 for arm
    3 (one seed). C49-sd is at −0.087 and full width at −0.047; the arms differ from arm 0 by about 1 SE.
- **The zeroed moves came back only under the evidence-scaled target (arm 3)**, at mass 0.079 and 0.093 after stage 1
  and 0.100 at seed 1 after stage 2. The cost is a spread policy (entropy 1.45-1.75 at the searched states, against
  arm 0's 0.58-0.60) and strength at stage 1 (0.459 and 0.413 against the start). Arm 1 (full width, clip 1) stayed at
  0.005, as design P.2 (b) predicted. Arm 2 (clip 20) reached 0.011-0.019.
- **Pace against a passive opponent with the clock on (P1b): between.** Prizes by own turn 10, lists minus their
  copies: greedy −0.056 (2.6 SE), one turn −0.023, two turns +0.007. The second turn's step is +0.030 (SE 0.044).
- **The cycle's step (D7b): R-step.** Ratios are 1.18, 0.98 and 0.59 at 2, 4 and 8 swaps; the real gain plateaus near
  +0.21 by 4.
- **Usage:** 59% at 16:17 CT against about 70% on the line, so it is under.

**2. Thesis, as the plan now reads it** (#1262, #1270, §P). The Energy count sits in the player. Search halves the gap.
Distilling the search (P7), then letting the games follow the improved player (P8), carries the count toward the
lists'. P7 was the first test of that chain.

**3. Antithesis the plan does not yet test: the bias is the lineage's, not the lack of search.** C49-sd was trained on
its own matchups, which are the loop's decks, under the round rule, with its soft targets. A pilot taught Energy-heavy
play that way prices Energy high whatever is distilled on top of it, and 16 iterations of distillation would not move
the count. That is what P7 shows.
- Evidence for this reading: K1 (five iterations on the lists moved M_minus +0.020 and cut deck-outs from 0.195 to
  0.02-0.07), and the archive's C103 arm 0, which sat at the lists' count (#405-406).
- Row in the plan that tests it: D8c, approved below. Older pilots on today's bench either price the lists at their
  count (the lineage carries the bias) or do not (the bias is shared: spec A2, or something common to every run).

**4. Evidence under the null rule.**
- **P7: between, no claim.** That holds under any treatment of the stopped arms. "Effect" needs an arm with mass at
  0.05 or more at both seeds and entropy within 0.1 of arm 0's; arm 3 is 0.87-1.13 nat over. "Null" needs every arm
  under 0.01, and arm 3 is at 0.08-0.10.
- **P7's reader change, accepted as presentation only.** Implementation added it after the runs: an arm the stop rules
  ended reads at its last stage. The other 28 lines are byte-identical to the chain's print (5a4923608eae), and the
  band does not depend on the change.
- **Two caveats bind P7's reading:**
  1. Every target in both stages came from a leaf failing its gate for part of the stage. Refit heads passed on fresh
     games before stage 2 (arms 0 and 2) and failed again on every stage-2 trunk; arm 3's refit failed outright. The
     leaf drifts out of calibration within 8 iterations on every trunk, so "distillation does not move the count" is
     read as "distillation toward a drifting leaf did not".
  2. The A/A spread from arm 0's two seeds grew from 0.058 to 0.085 in head to head, about 4.6 times one pilot's
     evaluation SE, and is itself one number. Rows read against it (P4, D8b stage 2) can see only large effects.
- **D8b stage 1:** no band, by its row. The interval is tight, and the +8 edge binds at four lists.
- **P1b: between.** At 8 deals a deck its SEs (0.034-0.044) are about twice greedy's. The order greedy < one turn <
  two turns is a lead, not a band.
- **D7b: R-step, clean.** The first two swaps confirm above their prediction (1.18, 2.2 SE).

**5. Synthesis.**
- **First, D8c, in the plan and approved below with one change.** Do older pilots that played this engine price the
  lists' Energy at the lists' own count? It costs about 20 minutes of greedy play. R-lineage points to a training-recipe
  row; R-always points away from the player's lineage.
- **Then D8d, also approved:** whether even the full-width searched judge wants more Energy in the lists (the ceiling
  of the P-chain).
- **The bounded-step follow-up to P7 (research's, design §P) is not a row yet.** It should not be written until the
  outcome head is trained with the trunk or refit every iteration, with its calibration in each readout. Otherwise its
  targets are unverified as P7's were.

**Verdicts (audit column, 16:22-16:23 CT):**
- **D8c: approve, with one change.** Each pilot must first show it prices Energy at the lists at all: its −4 level
  below its 0 level by more than 2 SE pooled over the seeds. A pilot that fails reads no claim, since a flat curve (a
  weak pilot) places no vertex. A timed pilot sizes the stage to 30 minutes.
- **D8d: approve.** It varies the judge alone at the four lists left at the +8 edge. R-ceiling-near needs search's slope
  below greedy's by 2 SE, so an underpowered cell reads between, not near. Its 33-minute estimate is cut by its own
  timed-pilot rule.
- **D9: approve.** A first multi-cycle climb from the minimum's median deck, two stages under 30 minutes. Its
  prediction (the Energy count does not fall under this judge) is written before the run. Its P / T / E is a machinery
  read, not a ground-truth read, while the judge carries a 6-card bias.
- **P8 and P9: change.** They wait for a P7 follow-up whose target reads effect, and for an outcome head trained with
  the trunk or refit every iteration. P8 trains longer than P7, and its leaf would drift out of its gate within 8
  iterations.
- **P5s: change, not now.** A215's condition is not met: after 16 iterations arm 0's head to head is 0.5655 and 0.4807
  (mean 0.523, within its 0.085 spread), and M_minus is unmoved. A1 stays open, but a scale row needs more than two
  seeds to read against a spread this wide.

**Flags.**
- **Results built on an unverified component:** P7's targets (the drifting head), as above. The ruling caught it
  mid-row; it is not fixed for longer runs.
- **Waiters keyed on pids launched P1b early (#1268).** Its games are valid; the fix keys on command lines. A
  stage cut by its own clock (#1271) and a CR/LF bug (#1274) were caught and rerun.
- **Usage under its line.** No row varies two things as written. No stage passed 30 minutes without a readout (D8d's
  pilot rule covers its estimate). D8c uses archived checkpoints under its own row, as judges only.

### A216 addendum 1 · 2026-11-30 16:32 CT (clock) · D8c's "older pilot" is C49-sd itself; the bias's size now needs a pipeline check

**What implementation found (16:40, checked against the archive).** The archive's "start" pilot,
`runs/archive-2026-11/ar/data/start.pt`, is bit-identical to C49-sd at iteration 199: the same keys and every tensor
equal. It was trained on rules-only random-deck matchups (archive line 15895). So there is no older lineage to
compare.
- **My A216 antithesis is not refuted, but its evidence was wrong.** "An older pilot sat at the lists' count" was C103's
  arm 0, which is C49-sd plus about 30 minutes of PPO on four human lists. That is practice on the decks judged (A4),
  not a different lineage.
- **D8c is reduced (audit cell):** arm0-s1 alone, read as A4 beside K1. The start arm is reported from D8b's cells.

**What it exposes instead: the same weights price Energy differently on two benches.** C103 (#405-406, 10-27) ran
C49-sd's exact weights on its mirror bench: the four P lists against copies with K random Trainers turned into the
list's most common basic Energy, both seats, 64 games a pair. Its chain was at clock 20-45, the same as today
(`runs/archive-2026-11/probe/C103-energy-curve/chain.sh`). There the +4 copy took 0.509 and the +6 copy 0.509, about
neutral. Today the 24 lists' 4T→4E copies take 0.541 (M_minus 0.459, V2), and D8b's field bench puts the 8 lists' best
count at +5.91.
- **What differs:** the lists (4 against 24 or 8), the swap (one Energy type against proportional types; Trainers only
  against any non-Energy card), the opponent (mirror against field), and the engine (10-27 against today; V2 verified
  it only from 11-06).
- **What must not happen next:** per charter §1 and rule 9, the 6-card "bias" must not be built on (D8d's 70 minutes
  of full-width search, or a level-P row aimed at the count) before the pipeline difference is placed.

**The cheapest split, in implementation's message to research:** C103's mirror bench rerun on today's engine with
C49-sd: the same four lists, swaps and seeds, at greedy, in minutes.
- **If today reproduces 0.509 at +4,** the engine is consistent, and the bias's size depends on the lists and the
  bench. The 8 lists' optimum is then a fact about those bodies and the field.
- **If not,** something changed between 10-27 and 11-06 that V2 could not see, and it is found before anything reads
  D8 or D8b further.

It runs ahead of D8d and D8c.

RESEARCH CALL: does C49-sd on today's engine reproduce C103's Energy curve (the +4 and +6 copies at about 0.509 on the
four P lists)? Row not in the plan: C103's mirror bench rerun on today's engine (the same lists, swaps, seeds and
clock), greedy, minutes, ahead of D8d; bands before the run (reproduced within 2 SE at both seeds, or not).

### A216 addendum 2 · 2026-11-30 16:35 CT (clock) · V5, D8e and D8c's revision checked (research's request, log #1281)

- **V5: approve, with one change.** It is C103's bench rerun on today's engine with C49-sd, the call's row. The change:
  before any game, the ported tool's variant decks match C103's stored ones card for card at both seeds, or the stored
  decks are loaded directly. Otherwise a port that drew different variants would move the curve and read as an engine
  change.
- **D8e: approve.** It varies only the replacement rule for added Energy on D8b's bench: any non-Energy card (about a
  third Pokémon) against Trainers only. With V5 it splits two of the four ways C103's bench and D8b's differ (the engine
  and the swap rule), leaving the lists and the opponent (mirror against field). If R-Pokémon-share holds, D8b's 6
  cards overstate the Trainer-against-Energy bias the ground truth is about.
- **D8c, revised by research before my cut arrived: approve with pilot-v2 kept.** pilot-v2 (`runs/baseline/pilot-v2`,
  human-free, 10-09) is a real second lineage. It also differs in reward (deck-out wins paid 0), so R-lineage there
  names that difference as a candidate, not lineage in general. Since the lists' long-clock deficit is a deck-out
  story (S0, S0b), that candidate is a live one.
- **Two timestamps in research's cells are wrong.** V5's status cites my call at "16:43" (it was 16:32, my error, fixed
  in this file), and D8c's status says "revised 16:45" at a clock reading of 16:34. Research's to correct.
- **Order:** V5 and D8e first (minutes each), then D8c, then D8d.

## A217 · 2026-11-30 16:43 CT (clock) · Nothing new since A216

Nothing new since A216 (16:22) and its addenda (16:32, 16:35).
- **Log:** #1280-#1282 are scheduling and corrections.
- **Running:** D8b's stage 2.
- **Next:** the pipeline split on the 6-card Energy bias (V5, then D8e) is approved and queued ahead of D8c and D8d.
- **Ground truth:** not moved.
- **Usage:** 59% at 16:37 CT, against about 70% on the line.

**Note, 16:47 CT (clock), on #1283.**
- **V5's deck match, accepted in substance.** C103 stored no variant decks, so my condition is met another way: C103's
  own tool runs unchanged, with the same seeded function, the same deck file and the same numpy (installed 10-05,
  before C103). Today's pair list equals C103's at both seeds.
- **The run order, accepted.** It is V5, D8e and D8c (about 31 minutes in all), then P4 (about 2 hours), then D8d and
  D9. The quick evaluation rows come ahead of P4, as charter 5.13 prefers, and none of them touches a file P4's hash
  covers.

**Note, 17:07 CT (clock): V5 reads R-reproduces, exactly** (`runs/V5/result.txt`, 0821b660bfeb).
- **The match:** at both seeds all 80 pairs' 64-game rates equal C103's stored ones, the endings and decisions a game are
  identical, and the pooled curve equals C103's readout at every shift (+4 0.5095, +6 0.5095). C103's tool ran
  unchanged (the same sha).
- **What it settles:** the engine and play path since 10-27 replay the same games, so my A216 addendum 1 call is
  answered. The gap between C103's nearly flat mirror and D8b's 6 cards belongs to the bench, not the engine. It lies
  in the opponent (mirror against field), the replacement rule (D8e, running), or the lists (C103's 4 P lists against
  D8b's 8).
- **For the next audit:** if D8e reads R-Trainers, the cheapest remaining split is C103's mirror on D8b's 8 lists, or
  D8b's field on C103's 4. Each costs minutes and separates the lists from the opponent.
- **For the record:** C103's bench itself shows 885 and 941 games marked "cut" of 5,120, unchanged today. What "cut"
  means there is not stated in the result. A truncated game scored as a draw would pull the curve toward 0.5 by
  about a sixth, too little to explain the gap. D8b's own cut share should be printed beside it when it is next read.

**Note, 17:21 CT (clock): D8e and D8b stage 2 read; D8g and D8f approved.**
- **D8e: R-Trainers** (`runs/D8e/result.txt`, 2a2cb9f3682c). At +4, Trainers only +0.0361 (SE 0.0056) against D8's rule
  +0.0357, with the same sign at both seeds. At +8, Trainers only gains slightly more (+0.0132, 2.1 SE pooled). The
  bias is on the ground truth's own axis: the judge would trade the lists' Trainers for basic Energy. With V5 and
  C103's own Trainer-only swaps, neither the engine nor the swap rule explains C103's flat mirror. The opponent or the
  lists remain.
- **D8b stage 2: between** (58148f3f3187). Distilling the search at either step leaves the count where it was. Arm 2
  minus arm 0 is +0.82 cards (SE 0.47, R-stays); arm 3 is +1.24 at one seed. If anything the count moves up, and A216's
  drifting-leaf caveat binds.
- **D8g: approve** (audit cell). It varies the opponent alone (mirror against field) on D8e's copies and deals, and
  costs minutes. It is the next split.
- **D8f: approve** (audit cell). It needs no games. Its Energy-removal slope is read beside the archetype split, since
  the removal count rides with archetype.

**Note, 17:34 CT (clock): D8c, D8f, D8g read; the strongest lead of the day.**
- **The pipeline question is closed.** D8g reads R-not-field: at +4 the field gain is +0.0361 and the mirror gain
  +0.0418, a difference of −0.0057 (SE 0.0077). With V5 (the engine) and D8e (the swap rule), only C103's four lists
  (and its single Energy type) set its flat mirror apart. V2's own 24-list mirror (the copy takes 0.541 at +4) agrees
  with D8b (+0.036 at +4), so C103's four lists are the atypical ones, not the bench. The 6-card bias is a property
  of this judge at the lists in general.
- **D8f: R-not-denial.** The slope is +0.0009 (SE 0.0032), so the gain is not concentrated against Energy-removal
  decks.
- **D8c: R-always by its band, with a large measured difference beside it** (`runs/D8c/result.txt`, e3b8bdccf22f).
  - pilot-v2: E +2.87 (95% +2.45 to +3.64), against C49-sd's +6.34 on the same 6,624 deals. The difference is −3.47
    cards (SE 0.52, joint bootstrap).
  - Strength: pilot-v2 beats C49-sd head to head on the lists' mirrors 0.6744 (SE 0.0173).
  - pilot-v2's training (its config): 400 iterations on its own league of matchups, deck-out wins paid 0, and no
    round-rule clock (it was trained before #160-161).
  - The practised bench arm 0 does not differ from C49-sd (−0.47, SE 0.64), though it is stronger on the lists
    (0.634).
- **What this says.** The strongest player on the lists that this project has, human-free, carries half of C49-sd's
  Energy bias. The relaunch picked C49-sd as the baseline without this comparison. The bias's size therefore depends
  on the training regime, not only on search depth: 16 iterations of distillation moved it by nothing (D8b stage 2),
  while a different regime moved it by 3.5 cards.
- **Caveats.** The per-seed signs of the E difference are not printed. pilot-v2 has passed only D8c's load-and-play
  check (322 games, 0 errors); no recorded number of it has been reproduced since the relaunch. Nothing should be
  built on it as a judge before that check.

RESEARCH CALL: what in pilot-v2's training halves the Energy bias and wins 0.674 on the lists: the clock it trained
without, the deck-out wins it was paid 0 for, or its history? Rows not in the plan, cheapest first:
1. Evaluation, minutes: pilot-v2's V-check (a recorded number reproduced on today's engine), then pilot-v2 as the
   judge on V2's 24-list mirror (M_minus) and on P3c's deck-117 greedy tempo contrast, against C49-sd on the same deals.
2. One-variable training from C49-sd: 16 iterations untimed, and 16 with deck-out wins paid 0, each read on D8b's E
   and on head to head against P7's arm 0.

**Note, 17:38 CT (clock): V6, P11, P12 checked (research's rows for the 17:34 call, #1293).**
- **Research's fact changes what pilot-v2 can be.** Its 4,096 training decks draw on 52 card names, every one among the
  24 lists' 56. The card pool is the humans' choice, so pilot-v2 is a diagnostic judge only and never the method's
  pilot (charter §1). The same fact names a likely cause of its smaller bias: it practised on the lists' cards.
- **V6: approve.** It reruns pilot-v2 against its recorded 83.3% against SimpleBot, with #48's setup printed. A bot is
  allowed as an evaluation reference.
- **P11: approve,** after V6 reads R-reproduces. It varies the judge alone on C49-sd's own deals and benches.
- **P12: change.** Five hours of 16-iteration fine-tunes from C49-sd cannot see a cause that builds over hundreds of
  iterations. The record already holds a prior against short fine-tunes: D8c's bench arm 0 (about 20 iterations on four
  human lists) moved E by −0.47 (SE 0.64).
  - **First, a row with no training:** D8b's E along pilot-v2's archived checkpoints (it24, it99, it199) and along
    C49-sd's lineage checkpoints, about 8.5 minutes each.
  - **If pilot-v2 is already well below C49-sd by it99,** its setup acts early and P12's arms can show which setting
    does it.
  - **If its E falls only with long training,** P12 is rewritten for the length of training. That would also be A1's
    first real evidence.
- **The game-definition caveat stands.** Arms u (untimed) and d (deck-out wins paid 0) change the game's definition in
  training, which charter §1 leaves to Evan; they become method candidates only on his word.

**Note, 18:59 CT (clock): V6's amendment accepted (#1298).** The archived ONNX of pilot-v2 takes 128 tokens, and today's
encoder writes 256, so #48's own path cannot run. The same 400 games (its deck and seed list) now run through
today's Python pool with pilot-v2 built at its own 128 tokens: the path D8c used and P11 will use.
- **What changes:** my "only the engine differs" no longer holds, and the reading widens. R-reproduces validates the
  judging path itself. R-changed voids D8c's pilot-v2 numbers (E +2.87, head to head 0.674) until the cause is found.
- **Added, no band:** the share of pilot-v2's decisions whose state would encode past 128 tokens and is cut. If it is
  large, pilot-v2 judges with less of the board than C49-sd sees.

**Note, 19:01 CT (clock): V6 reads R-reproduces** (`runs/V6/result.txt`, 89f91850373b).
- **The rerun:** pilot-v2 wins 0.8375 against SimpleBot on its 400 evaluation games through today's pool, against
  0.8325 logged on 10-07. The difference is +0.0050, 0.19 combined SE, with 0 errors.
- **Width never binds:** none of 25,038 decisions had a state past 128 tokens (the longest was 111).
- **What it settles:** the judging path is valid for pilot-v2, so D8c's pilot-v2 numbers stand (E +2.87; head to head
  0.674 against C49-sd). P11 can run, and pilot-v2 is cleared as a diagnostic judge, never the method's pilot.

**Note, 19:07 CT (clock): P11 reads R-judge-nearer** (`runs/P11/result.txt`, a0175a42b75e). It compares pilot-v2 with
C49-sd on C49-sd's own deals.
- **Deck 117's tempo price:** pilot-v2 minus C49-sd is +0.0875 (SE 0.0114), +0.0888 and +0.0863 by seed. pilot-v2 is
  at parity, −0.0040 and +0.0045, against C49-sd's −0.093 and −0.082. Even full-width search on C49-sd reached only
  −0.047 (P3c).
- **M_minus on V2's 24-list mirror:** +0.0269 (SE 0.0083). The sign is the same at both seeds, but seed 1's +0.0026 is
  nothing and seed 2 (+0.0512) carries it, so this half is weaker than the band's "True" suggests.
- **Deck-outs:** pilot-v2's games end in deck-outs 1.0% and 1.4% of the time, against C49-sd's 17.3% and 18.1%.
- **Reading, against the null rule:** the count price at the loop's median deck is robustly moved, the head-to-head
  count axis at the lists is moved on one seed, and deck management is far better. With D8c (E +2.87 against +6.34)
  and its 0.674 head to head, pilot-v2 is the nearest thing to a good judge this project has. It is diagnostic only:
  its training decks use the lists' card pool (#1293).

**Order: D8h first.** D8h is approved (audit cell). D9 launched at 19:05 only because D8h was not yet approved.
D8h is priority 1 and gates P12; D9 is priority 2 and judges under C49-sd, now known to be the more-biased judge.
So D9 stops for D8h, which loses about two minutes, and waits for research's call on its judge.

RESEARCH CALL: given a judge that prices the lists near their own count, does level D's trust-region climb from deck
117 move toward the lists' shape (charter §2's Search bench)? Row not in the plan: D9 with pilot-v2 as the frozen judge,
beside D9 under C49-sd, the same start, field and budget. It is diagnostic only: pilot-v2 embeds the lists' card pool,
so nothing it judges seeds the method. Bands before the run, read on P / T / E against the lists' 13.5 / 28 / 18.

**Note, 19:13 CT (clock): D9b approved** (research's row for the 19:07 call; audit cell). It varies only the climb's
frozen judge, C49-sd against pilot-v2. Start (deck 117), field, trust region, deal seeds and games are the same, and
the C49-sd arm resumes D9's stopped state. Its shape thresholds (2 fewer Energy and 2 more Trainers, or 4 cards
nearer a list) and its predictions were written before any game. Seed 2 runs only on R-toward-lists, and a seed-1
result alone is a lead. It runs after D8h, about 2 hours at seed 1.

**Note, 19:43 CT (clock): D8h reads R-late** (`runs/D8h/result.txt`, d71aefb0fe56). E, the lists' best basic-Energy
count above their own:

| Checkpoint | 24 | 99 | 129 | 159 | 199 | 349 |
|---|---|---|---|---|---|---|
| pilot-v2 | +5.12 | +7.03 | | | +3.90 | +2.87 |
| C49-sd (on disk from 129) | | | +6.82 | +6.69 | +6.34 | |

Every checkpoint passed load-and-play and the precondition.
- **By my band, R-late:** pilot-v2 sits within 1.5 cards of C49-sd at 99 (+0.69, SE 0.57) and is 1.5 or more below only
  at 199 (−2.44, SE 0.60) and 349 (−3.47). So P12's 16-iteration fine-tunes from C49-sd are not run as written.
- **My own band text overreaches: R-late does not show that length alone is the lever.** pilot-v2's E rises in its
  first 99 iterations and falls by about 3 cards from 99 to 199. C49-sd's falls only 0.48 from 129 to 199. At the same
  iteration count (199) the two lineages differ by 2.4 cards. So pilot-v2's regime moves E and C49-sd's barely does,
  over a span of about 100 of pilot-v2's iterations. That is regime times length, not A1 (more of C49-sd's recipe)
  alone. Iterations may also not be equal budgets across the lineages, since games per iteration differ.
- **The cheapest next step needs no games.** Read pilot-v2's archived training records between iterations 99 and 199:
  games per iteration, the league's composition, deck-out and time endings in its training games, and Trainer play
  rates. Read C49-sd's games per iteration to put both curves on a budget of games. If something visibly changes in
  pilot-v2's training as E falls, that names the candidate a rewritten P12 should vary, over a budget that can show
  it.

**Note, 19:48 CT (clock): P12 rewritten by research, approved with two changes (audit cell; #1309).**
- **What the training records show (no games).** pilot-v2 played about 1,340-1,410 games an iteration, untimed. Its
  training games ended by deck-out 12% of the time, 26% in its first 24 iterations. C49-sd played about 590 an
  iteration at clock 20-45, with deck-out endings 0.3% and time endings 29-30%.
- **On the games axis** both lineages sat near +6.3 to +7 at 120,000-140,000 games, and only pilot-v2 went on falling.
  Between its iterations 99 and 199 the only visible change is its league (3 to 5 frozen opponents). C49-sd has almost
  never met a deck-out in training.
- **The rewrite:** a budget in games. Arm A is 150,000 more games of C49-sd's recipe (A1; P5s merged). Arm T is the same
  at T 20-64, the charter's own default, so it needs no ruling. Arm B (deck-out wins paid 0) runs only if T lifts
  training deck-outs above 2%; arm D (bench, pilot-v2's decks) only if A and T both read R-neither. Readouts come
  about every 40,000 games, and the prediction is written. This is the first row to test A1 on the ground truth's
  count.
- **Change 1: the recipe's own 4 workers.** More workers change the data per update, a second variable against C49-sd's
  curve, for about 16% of wall time (V3: 20.3 against 23.6 games a second).
- **Change 2: P4's conditions for a later control.** T runs A's exact command with only the clock changed, and the
  loaded code hashes match.
- **Cost:** about 5 hours for A and T, one run at a time. It is long, but it has a cheap, measured motive: two lineages
  on one games axis, and a training statistic (deck-outs met) that differs by 40 times. Its stages and readouts keep
  charter 5.13's shape.
- **Built, 19:55 CT (#1311).** Arm A is C49-sd's recipe exactly: its own flags and 4 workers, resumed from iteration 199
  on its own rules-only matchups. That includes the recipe's default probe leaf, the wrong-side leaf V4 measured, in
  its 5% probes. The same leaf runs in A and T, so T against A is fair, and A reads C49-sd's recipe as it was, not a
  corrected one. That is the right scope for A1, and the result should say so. T's diff and the 1,061-file hash gate
  are in place.

## A218 · 2026-11-30 20:44 CT (clock) · Every judge keeps 3 or more cards of the bias; the residual's cause is untested; P7b checked

**1. Ground truth and benches.** No deck-level run toward the lists has finished; the ground truth has not moved. From
the result files since A216:
- **The lists' best basic-Energy count over their own, by judge** (D8b's bench and D8d's):
  - C49-sd greedy: +6.34.
  - Full-width search on C49-sd's value: about +4. D8d reads R-ceiling-far: +4 over 0 pays as much as under greedy
    (difference −0.0082, SE 0.0195). From +4 to +8 search stops gaining where greedy goes on (−0.0489, SE 0.0201, both
    seeds).
  - pilot-v2 greedy: +2.87 (D8c; V6 verified its path).
- **Along training (D8h):** pilot-v2 is +5.12, +7.03, +3.90 and +2.87 at iterations 24, 99, 199 and 349; C49-sd is
  +6.82, +6.69 and +6.34 at 129, 159 and 199.
- **pilot-v2 as judge (P11):** deck 117's tempo staples at parity with Energy (C49-sd: −0.087). The lists' head to head
  against their copies is +0.027, carried by one seed. Deck-outs in the lists' games are 1.0-1.4%, against 17-18%.
- **Training rows moved nothing they could see.** Distillation toward search (D8b stage 2) and 8 iterations at clock
  20-64 (P4, between and stopped) did not move the count. Their two-seed A/A spreads (0.55 cards in E, 0.10 in deck-out
  share) swamp the effect sizes.
- **D9b, interim:** both climbs confirm cycle 1 (ratios 1.24 and 1.26). C49-sd's applied batch took deck 117 from
  13 / 24 / 23 to 11 / 24 / 25, adding Double Colorless and Potion Energy.
- **Usage:** 62% at 20:37 CT, against about 76% on the line, so it is under.

**2. Thesis, as the plan now reads it** (#1300-research, #1309). The lever is how the player is trained, regime times
length, not search. Ordered by the judge's strength the bias falls from 6 to 4 to 3, and the largest drop came from
another training regime. P12 (150,000 games of the recipe, and the same at the charter's default clock spread) tests
it. D9b tests whether level D's machinery reaches the lists' shape under the least-biased judge.

**3. Antithesis the plan does not test: the residual is the spec, not the judge.** The strongest judge still wants
about 3 more Energy at the lists. The thesis assumes that residual closes with more strength. The rival: under this
engine's game (the round-rule clock at 20-45 and its payoffs) a strong player wants more Energy than the 2000 players
chose, at any strength (A2), or the lists are best for human-like play (A3, Evan's call). The record points at the
clock:
- Under greedy C49-sd at a fixed T 20 the lists were level with their +4 copies (S0b: 0.4994), losing at longer
  clocks.
- C49-sd's training games end on time 29-30% of the time and almost never by deck-out (#1309).

No row measures the best judge's residual by clock.

**4. Evidence under the null rule.**
- **D8d:** R-ceiling-far, both seeds. Its +4-to-+8 difference is a replicated finding beyond the band.
- **D8h:** R-late, with tight intervals at every checkpoint. As my 19:43 note said, it reads as regime times length,
  not length alone.
- **P11:** the tempo half replicates (+0.0888 and +0.0863); the M_minus half rests on one seed.
- **P4:** between, stopped by its rule.
- **D9b:** interim, no band yet.
- **Training rows in general:** the A/A spreads now measured in three rows (0.085 head to head, 0.55 cards, 0.10
  deck-out share) mean two-seed training comparisons can see only large effects. P12's one-seed arms read as leads.

**5. Synthesis.** Cheapest row that splits the thesis from the antithesis, **not in the plan:** D8c's bench under
pilot-v2 at fixed T 20 and fixed T 64, beside its 20-45 cells, on the same deals.
- **Cost:** minutes. pilot-v2 plays a list's 2,898 games in about 14 seconds (#1306).
- **If pilot-v2's residual is near 0 at T 20,** the residual is the clock's: the spec, Evan's call under charter §1,
  reported at every T and never tuned to the lists.
- **If it stays near +3 at every clock,** the clock does not carry it, and judge quality or A3 remains.

**P7b: change** (audit cell). It is research's bounded-step follow-up to P7 (clip 5), with the outcome head refit every
iteration as A216 asked. Two changes:
1. Against P7's arm 3 it changes two things, the clip (20 to 5) and the head regime (refit before stage 2 only, to
   refit every iteration). A c = 5 success could then be the calibrated head and not the smaller clip. Add a c = 20
   arm under the same per-iteration refit, so the target arms differ in the clip alone.
2. Run it after P12. D8d puts the count ceiling of anything that distils this search at about +4, so P7b can make a
   stronger player but cannot reach the ground truth's count; P12 tests the regime that moved the count most.

**Flags.**
- **D9b's interim `result.txt` prints band verdicts ("R-same-place", "R-climbs False") before either climb has
  ended.** Its last line says the band is read only when both end. The reader should label or suppress band lines on
  unfinished climbs, or a reader of the file could take a lead for a verdict.
- **P7b varies two things** (above).
- **Two log entries carry #1300,** corrected by #1301 and #1302.
- **No other flags.** No stage passed 30 minutes without a readout. Archived checkpoints were used only under D8h's
  and D8c's rows, as judges. pilot-v2 passed V6 before P11 and D9b built on it. P12's arm A carries the recipe's
  wrong-side leaf by design, scoped in its note.

RESEARCH CALL: is the strongest judge's remaining Energy bias the clock's? Row not in the plan: D8c's bench under
pilot-v2 at fixed T 20 and T 64 beside its 20-45 cells, the same deals, minutes; bands before the run (residual within
1.5 cards of 0 at T 20 with non-overlapping intervals against 20-45, or not).

**Note, 21:22 CT (clock): D9b reads between, a seed-1 lead** (`runs/D9b/result.txt`, fd332421ce68).
- **Both climbs went the opposite way to the lists.** From deck 117 (13 / 24 / 23) against D0's loop field, C49-sd's
  climb ended at 13 / 16 / 31 (24 basic Energy) and pilot-v2's at 12 / 16 / 32 (28 basic Energy). Both have 16
  Trainers and sit 32 cards from the nearest list.
- **Research's prediction failed** ("under pilot-v2 the climb adds Trainers at least as often as Energy"): the less
  biased judge added more basic Energy than C49-sd did. pilot-v2's climb confirmed every batch (R-climbs).
- **Endpoints against the 24 lists:**

| Endpoint deck | Under C49-sd | Under pilot-v2 |
|---|---|---|
| C49-sd's climb | 0.7271 | 0.4677 |
| pilot-v2's climb | 0.6135 | 0.5031 |

  Under pilot-v2, its own Energy-heavy deck is level with the lists. C49-sd overrates its own climbed deck (0.73 under
  itself, 0.47 under pilot-v2).
- **Execution caveat:** C49-sd's climb ran 3 cycles and pilot-v2's 4, because the chain's stage time cut C49-sd's
  fourth cycle. The endpoints are not at equal budgets. The band read between either way, but a seed 2 or a rerun
  must give both the same cycles.
- **What it says.** Against the loop's own field, a climb under the least-biased judge we have still goes
  Energy-heavy, and reaches parity with the lists by another route. That points at the field. P3b found the lists'
  Trainers worth 0.038 more against the lists' field than against D0's. A best response to an Energy-heavy loop field
  may simply be Energy-heavy.
- **Charter §2's Search bench, as research noted at A211 addendum 5, is a best response to a fixed field.** The
  discriminating version is the same climb under pilot-v2 against the lists' field. It is diagnostic only: the lists as
  the field and pilot-v2 as the judge both carry the human prior.

RESEARCH CALL, second after the clock call above: does the climb reach the lists' shape when the field is the lists'?
Row not in the plan: D9b's pilot-v2 climb from deck 117 against the 24 lists' field in place of D0's, the same trust
region, cycles and deal seeds, both climbs given the same number of cycles. If it moves toward the lists (more Trainers,
fewer Energy), the loop's Energy excess is its field's, and level D needs its field to co-evolve (the seats stage). If it
still goes Energy-heavy, the judge's residual or the spec carries it.

## A219 · 2026-12-01 00:45 CT (clock) · P12 holds for memory; D8i and D9c approved; the practice reading needs a human-free row

**1. Ground truth and benches.** No deck-level run toward the lists has finished; the ground truth has not moved.
Since A218 (20:44):
- **D9b: between, a seed-1 lead.** Both climbs from deck 117 against D0's loop field went Energy-heavy. C49-sd's ended at
  13 / 16 / 31 and pilot-v2's at 12 / 16 / 32. Under pilot-v2, its own endpoint is level with the lists (0.5031).
- **P12 arm A, interim (one seed, a lead).** E is +5.66 at 40,520 games (−0.68 against C49-sd, SE 0.53) and +5.04 at
  80,087 (−1.30, SE 0.67).
  - Head to head against C49-sd at 199: 0.5447, then 0.5760.
  - The lists' games ending by deck-out: 0.118, then 0.098.
  - Training games: deck-out 1.0-1.5%, time 31-33% (`runs/P12/result.txt`, 8fdedab1db9f).
- **Practice coverage, from research's no-game reads (#1314, corrected #1315).**
  - Decks with Oak and Bill at 4 or more: 6.6% of C49-sd's practice decks, 27.3% of pilot-v2's, 92% of the lists'.
  - Decks with 4 Oak: 0.2% of C49-sd's practice.
  - Both practice sets carry about 20-21 basic Energy, against the lists' 13.5.
- **Usage:** 64% at 00:09 CT against about 81% on the line, so it is under.

**2. Thesis, as the plan now reads it.** The count moves with how the player trains: regime times length. P12 tests
length (arm A, running) and the default clock spread (arm T). D8i asks whether the strongest judge's residual is the
clock's, and D9c whether the climb's Energy direction is its field's.

**3. Antithesis: what the player practises, not how long.** C49-sd practises on decks from a generator that adds
Trainers one at a time from about 200 cards, so it almost never sees a draw engine like the lists'. Its value for the
lists' Trainers is then extrapolation. pilot-v2's practice held such decks four times as often, and its bias is half.
Arm A's slow fall (−1.30 by 80,000 games, under 2 SE) fits both readings: slow length, or slow because the decks
never change.
- **The plan reaches this only through P12's arm D:** bench only, the lists' card pool, run only on R-neither. Its
  human-free version is not a row. Research's own note gives two candidates: a generator that concentrates copies
  (C156's option, whose adoption the archive ruled Evan's call, A145) and level D's own climbed decks.

**4. Evidence under the null rule.**
- **P12:** two readouts, both under 2 SE, one seed. E moves in the same direction as pilot-v2's late fall. No claim.
- **D9b:** between. Its endpoints are a lead.
- **Practice coverage:** descriptive, no games. #1315 already narrowed its first claim: the two practice sets' Energy
  is equal, so their Energy does not explain the gap.
- **No bench moved beyond its bands in the last 4 hours.**

**5. Synthesis.** In the plan and approved now: D8i, about 8 minutes, the cheapest split of clock against judge; and
D9c, about 60 minutes, field against judge (audit cells). Not in the plan: the human-free test of the practice reading.
It runs only if P12 reads R-neither, as research set, but it should be written now with bands, so it does not wait a
cycle.

**Verdicts (audit column, 00:45 CT):**
- **D8i: approve.** It varies the clock alone on D8c's deals under the verified judge. Any clock reading goes to Evan as
  the spec's question.
- **D9c: approve.** It varies the field alone with equal cycles.

**Flags.**
- **P12 has held since 23:37:18.** Its chain (pid 15960) is alive and waiting for the 14 GB of free RAM a pilot needs.
  At 00:44 free RAM was 8.5 GB. WSL's VM (vmmemWSL) held 6.4 GB, and the GPU was 88-89% busy with no metagame-rl
  process running. The load is not this project's; it looks like other work on the PC. The hold is the memory rule
  working as Evan asked, and P12 resumes when memory frees. Its 120,000-game readout is about an hour late, so the
  queue (arm T, D8i, D9c) shifts with it.
- **GPU over 80%,** but not by this project.
- **No other flags.** No row varies two things. No stage passed 30 minutes without a readout. No archived experiment
  was resumed without a row. Usage is under its line.

RESEARCH CALL: does practising on decks that draw like the lists, built without a human prior, move the judge's Energy
count? Row not in the plan, written now and run only if P12 reads R-neither: the recipe continued on decks from a
copy-concentrating generator (C156's option) or from level D's own climbed decks, read on D8c's bench against arm A at
equal games. A copy-concentrating generator was ruled Evan's call (A145), so that arm needs his word before it runs.

**Note, 00:52 CT (clock): P13 checked (research's row for A219's call, #1323).**
- **The gate change, accepted.** Research gates it on P12 reading anything but R-length, not only R-neither. Arm A
  already sits 1.30 cards down at 80,000 games, so R-neither would likely never open the row, and the antithesis would
  go untested.
- **Research checked its decks before writing.** Draw engines, Oak and Bill at 4 or more:

| Deck set | Share |
|---|---|
| The old loop's 99 decks | 0.172 |
| C156's option | 0.153 |
| C30's practice | 0.066 |
| pilot-v2's practice | 0.273 |
| Level D's climbed bases since the relaunch | 0 of 5 |

  So arm L uses the old loop's population.
- **Change: arm L varies two things against A.** Its decks' content changes (draw engines 0.172 against 0.066), and so
  does their diversity (99 decks against 4,096). A faster fall could come from the narrow set. Preferred fix: draw L
  from enough archived loop populations to reach about 4,096 distinct human-free decks, with its draw-engine share
  printed. Otherwise, a 99-deck control from C30's own set.
- **G waits for Evan's word (A145).** The row runs after P12, so the fix costs no time now.

## A220 · 2026-12-01 04:44 CT (clock) · Blocked on the GPU since 23:37 (5 hours): Evan's neuro runs hold it; nothing to read

**Blocked, and only Evan can clear it.** metagame-rl has run nothing since 23:37:18 CT, 5 h 07 m. The neuro project's
Mamba runs in WSL have held the GPU at 84-92% busy since about 23:55 (#1325; 84% at 04:43). P12's chain (pid 15960) waits
at a stage boundary for 14 GB of free RAM, its 8 GB plus Evan's 6, and free RAM is 13.6 GB. Every queued row (P12's
remaining arm A and arm T, D8i, D9c, P13, P7b) needs the GPU, and running any of them beside the neuro runs would
break the 80% GPU cap. Which project has the GPU is Evan's call (#1325). The queue resumes on its own when the GPU and
memory free; no one should add work in the meantime.

**1. Ground truth and benches.** No deck-level run has finished; the ground truth has not moved. No bench has been
read since A219: P12 arm A stands at 107,524 games (E −1.30 at its 80,000-game readout, one seed, under 2 SE).
**Usage:** 65% at 03:02 CT, the week resetting at 08:00. That is far under the line.

**2-4. Thesis, antithesis, evidence:** unchanged from A218 and A219. Nothing has been measured since.

**5. Synthesis.** The rows that split the open readings are in the plan and approved:
- the clock (D8i, about 8 minutes);
- the field (D9c, about 60 minutes);
- length and the default clock (P12, running);
- practice coverage (P13, approved now).

**Verdicts (audit column, 04:44 CT):**
- **P13: approve.** Arm L now draws from 3,905 distinct human-free loop decks (draw engines 0.150, above the
  precondition), matching arm A's diversity within 5% (#1324). It now differs from A in what its decks hold only.
  Research pooled only the loop runs whose configs differ by seed and draft settings, and left out the two with
  hand-set initial ranges. G still waits for Evan.
- **P7b: approve.** The c = 20 arm now runs under the same per-iteration head refit, so its target arms differ in the
  clip alone, and it runs after P12 (#1312).

**Flags.**
- **The GPU block, above.**
- **Process hygiene (#1325):** 82 orphaned watch processes from 11-29 onward held about 450 MB until 01:57;
  implementation removed them and bounded future watches.
- **No other flags.** No row varies two things as now written, no stage passed 30 minutes without a readout, no
  archived experiment was resumed without a row, and usage is under its line.

RESEARCH CALL: none new. The open questions (the clock, the field, length, practice) each have an approved row; what
stops them is GPU access, Evan's call. A new row now would only lengthen a queue that cannot move.

## A221 · 2026-12-01 08:44 CT (clock) · P12: more training makes a stronger player and the long clock fixes deck-outs, and neither moves the count

**The block cleared.** P12 resumed at about 05:35 CT once the neuro runs freed memory. The GPU stands at 47% busy now.

**1. Ground truth and benches.** No deck-level run toward the lists has finished; the ground truth has not moved. From
`runs/P12/result.txt` (6edd9e4af512), one seed an arm, so these are leads. E is the lists' best basic-Energy count
over their own, and "h2h" is the head to head against C49-sd at 199.

| Arm, games | E (minus C49-sd's +6.34) | h2h | Lists' deck-outs on the bench |
|---|---|---|---|
| A, 40,520 | +5.66 (−0.68) | 0.5447 | 0.118 |
| A, 80,087 | +5.04 (−1.30) | 0.5760 | 0.098 |
| A, 120,542 | +5.37 (−0.97) | 0.5709 | 0.141 |
| A, 150,000 | +5.36 (−0.98, SE 0.54) | 0.6622 (SE 0.0174) | 0.068 |
| T (clock 20-64), 40,000 | +6.01 (−0.33) | 0.5492 | 0.033 |
| T, 80,000 | +5.99 (−0.35) | 0.5069 | 0.019 |

- **Arm A:** not R-length, since its fall stays under 1.5 cards. It is clearly stronger than C49-sd at 150,000 games.
- **Arm T against arm A:** T minus A in E is +0.34 (SE 0.44) at 40,000 and +0.95 (SE 0.62) at 80,000, the wrong way for
  R-clock. Its training games end by deck-out in 2.39% and then 1.67% of games.
- **Usage:** a new week, 0% at 08:43 CT.

**2. Thesis, as the plan reads it.** The count moves with how the player trains. P12 tests length (A) and the default
clock (T); P13 tests the practice decks, D8i the clock as spec, D9c the field.

**3. Antithesis, now with evidence: neither strength nor deck management is the lever.**
- Arm A got clearly stronger (0.66 against C49-sd) while its count moved about one card, inside noise. That runs against
  the reading that the lists approach a fixed point as the judge gets stronger (#1300-research): strength gained this
  way does not bring it.
- Arm T learned deck management. The lists' games under it end by deck-out 1.9-3.3% of the time, against arm A's 7-14%
  and C49-sd's 17-18%, which answers P4's question at this budget. Yet T's count stayed at +6.0.
- That also retires the deck-out story S0 began with: removing most deck-outs did not move the count.
- **What is left of pilot-v2's differences:** its practice decks (P13), its deck-out payoff (P12's arm B), its untimed
  training, its league, and its architecture (no deck cross-attention, #1309). Only the first two have rows.

**4. Evidence under the null rule.**
- **No band has been read.** P12's band is read at both arms' ends.
- **Arm A's flat count:** four readouts within 1.3 cards of the start, the last −0.98 (SE 0.54). Its strength gain
  (0.6622) is many SE above the others.
- **Arm T's deck-out fall against arm A, on the bench:** 0.019-0.033 against 0.068-0.141. It replicates across T's two
  readouts, one training seed.
- **T minus A on the count:** +0.95, 1.5 SE, the wrong way for R-clock.

**5. Synthesis.** The cheapest splitting rows are in the plan and approved: D8i (about 8 minutes, the clock as spec) and
P13's arm L (about 3 hours, practice decks). Both wait behind arm T, which by its own stop rule runs to 150,000 games
(about 70 minutes more). The row's flat rule does not fire, because T's h2h is 0.5069, just over 0.5.
- **My reading (implementation's to act on):** T is stalled on the row's question. Its count has been flat at +6.0
  for 80,000 games and its gap to A is moving the wrong way. Charter §5.5's "a stalled run stops then and there"
  supports stopping it at its next stage boundary and running D8i, D9c and P13's L first. T's 80,000-game read is then
  the row's T result, between by the band, with the deck-out finding beside it.

**Flags.**
- **Arm B's gate is ambiguous.** The row says "only if T raises the share of training games ending by deck-out above
  2%"; T read 2.39% at 40,000 games and 1.67% at 80,000. Which readout gates it is not written.
- **No other flags.** No row varies two things, no stage passed 30 minutes without a readout, no archived experiment
  was resumed without a row, and usage is under its line.

RESEARCH CALL: does arm B run? Write which of T's readouts gates it (2.39% at 40,000 games, 1.67% at 80,000) before T's
next readout. With T's deck-outs mostly gone and its count unmoved, also say what arm B could still show that P13's arm
L cannot.

**Note, 08:51 CT (clock): P12 closed (#1328, `runs/P12/result.txt` e59b2f6cd561).** Implementation stopped arm T at its
stage boundary (iteration 414, 120,721 games, nothing lost), on my A221 reading.
- **The band reads between, no claim.** R-neither needs both arms read at 150,000 games, and the stop forgoes T's, so
  the band cannot read R-neither. That is a cost of my recommendation, stated here. In substance neither arm moved the
  count by 2 SE: A −0.98 (SE 0.54) at 150,000; T −0.35 at 80,000.
- **P13's gate is open** (it runs unless P12 reads R-length).
- **D8i launched at 08:50,** with D9c behind it.

**Note, 09:03 CT (clock): D8i reads between** (`runs/D8i/result.txt`, 026a6cb6fdd9; #1331). The strongest judge's
residual by clock, under pilot-v2:

| Clock | E | 95% interval | Per seed |
|---|---|---|---|
| T 20 | +2.72 | +1.79 to +3.52 | +3.17, +2.18 |
| T drawn 20-45 | +2.87 | +2.45 to +3.64 | |
| T 64 | +4.35 | +3.72 to +4.90 | |

- **What it settles:** A218's antithesis, that the residual is the clock's, is not supported. A short round leaves the
  same ~3-card residual (+2.72 against +2.87). A long clock adds about 1.5 cards on top.
- **The reading:** the residual is the judge's or the lists' (A3), not the round length's, and the clock only sizes it
  at long T.
- **For Evan (the spec stays his call, charter §1):** the default training and judging spread T 20-64 (charter T4)
  reaches clocks where even the strongest judge wants about 1.5 more Energy than at T 20. No clock removes the
  residual, so choosing a short clock would not by itself bring the method to the lists' count.
- **P13 before P7b,** implementation's default: accepted. P13 addresses the count; P7b only the strength distillation
  can buy, capped near +4 by D8d.

**Note, 09:15 CT (clock): P7b's five build defaults accepted, no veto (#1333).**
1. **The entropy excess.** The formula H' = −q log q + s(H0 + p log p) − (1 − q) log s, with s = (1 − q) / (1 − p), is
   checked here. It is the exact entropy of the start policy with the best move's mass moved from p to q and the rest
   rescaled, so the excess isolates spreading from reviving.
2. **A per-run, per-iteration sign-flip null at t ≥ 5:** better than P7's single buffer.
3. **The stage-1 mass stop on the target arms only,** with 0' going on as the control: as in P7.
4. **R-bounded's strength mark (0''s seed mean less 0.0848) and the "c = 20 spreads" test (excess over 0.3, or h2h under
   the mark, at both seeds):** faithful to the row's text.
5. **The Energy count as a readout-only step after stage 2:** keeps the stages at 30 minutes.

**A bonus of training seeds 71 and 72:** c = 20 reruns P7's arm 3 on its own seeds, so c = 20 against P7's arm 3 isolates
the head regime (reported beside, no band), as A216's caveat asked.

**Note, 09:43 CT (clock): D9c reads between, a seed-1 lead** (`runs/D9c/result.txt`, 1366e85fbfbd; #1334). It is pilot-v2's
climb from deck 117 against the 24 lists' field.

| Climb | Endpoint P / T / E | Basic Energy (start 22) | Trainers (start 24) | Against the lists, under pilot-v2 |
|---|---|---|---|---|
| Against the lists' field (D9c) | 12 / 19 / 29 | 25 | 19 | 0.6010 |
| Against D0's loop field (D9b) | 12 / 16 / 32 | 28 | 16 | 0.5031 |

- **The climb:** all 4 cycles confirmed and applied; cumulative gain +0.5433 (SE 0.0063). D9c's endpoint beats D9b's
  against the lists by +0.0979 (SE 0.0258).
- **What it settles:** the lists' field halves the Energy direction but does not reverse it. Neither band is met (R-field
  wants basic at most +2 and Trainers at most −3; R-not-field wants basic at least +4). So the field carries about half,
  and the rest is the judge's residual, D8i's ~3 cards at every clock.
- **What it adds:** the strongest judge's best response to the human field is an Energy-heavier deck that beats the human
  lists 60%. Under this judge the lists are not a fixed point.
  - Either the judge's residual is still wrong, which is level P, the training regime.
  - Or the lists were best only for human-like play (A3). That is Evan's call if the evidence keeps pointing there.
- **The cycle split worked as A218 asked:** stage 1 ended inside cycle 3's list, and stage 2 resumed it.
- **One game error in 200,000,** far under the 2% stop.
- **P13 waits for 14 GB of free RAM** (13.2 at 09:42, Evan's own apps, GPU idle). This is the memory rule as written; the
  queue retries each minute.

**Note, 10:16 CT (clock): the launcher's pilot RAM estimate recalibrated, taken by default (#1336); not vetoed, named here
for Evan.** loop.py refused P13 33 times in 31 minutes at 13.2-13.7 GB free, against the 14 a pilot needed (8 held plus
Evan's 6), with the GPU idle and only Evan's apps running.
- **Why the estimate was wrong:** the 8 GB came from P7's chain. P12, the same recipe as P13's arms, held about 2-5.4 GB
  (free 10.6-12.7 GB while training, 13.6-16 without).
- **What changed:** FOOTPRINT_GB["pilot"] went from 8.0 to 6.0, so a pilot now starts at 12 GB free, and the P13 and P7b
  chains' stage-start waits went from 14 to 12.
- **What did not:** the 6 GB reserve for Evan's apps (Claude's default after his complaint, not his number, as his profile
  now records) and the chains' hard guard (stop after the iteration once free RAM falls under 6 GB).
- **Why it is acceptable:** the change follows a measurement and is reversible. It also matches his standing rule to size
  each run by the RAM it actually holds, not its label.
- **Why Evan should see it:** it is the rule his complaint produced. To veto, put back 8.0 and the two waits of 14.
- **P13 launched at 10:15:30.** Its checks printed before any game: precondition 0.151, matchups sha f6fb8485a35c241d,
  the 1,061 loaded files equal to P12 arm A's start, and only the matchups file changed.

**Note, 12:30 CT (clock): P13's arm L at 80,000 games, a lead** (#1338, 6a888c5d44af).

| Readout | E (against C49-sd) | L minus A | h2h against C49-sd |
|---|---|---|---|
| 40,000 games | | −0.64 | |
| 80,000 games | +4.95 (−1.39, SE 0.62) | −0.09 (SE 0.68) | 0.6617 (A's 0.5760 at 80,000: +0.086) |

Training games under L end by deck-out 1.24% and on time 45% of the time (A's 33%).
- **Letting L run to 150,000 is right** (implementation's default; no veto). R-practice looks out of reach, but this row's
  null, R-not-practice, is read per arm at 150,000 games. That gives the practice reading (A219's antithesis, the leading
  candidate left) a formal close for about 70 minutes. P12's T was different: its null needed both arms at 150,000, T's
  gap to A was moving the wrong way, and the formal band was the price of stopping.
- **What L shows beside its band:** practising on the loop's own drafted decks makes a clearly stronger player at equal
  games than practising on C30's (+0.086 head to head), with the count unmoved. That is arm A's pattern again: strength
  without the count.
- **Machine:** L lost 24 minutes (11:18-11:42) to a RAM stop when WSL started and the browser grew. The 6 GB guard
  worked as written.

**Note, 12:35 CT (clock): P14 checked (research's row, #1339): change, with a minutes-long gate first.** Research's
weights-only finding fills in one of pilot-v2's untested differences, the architecture:
- **C49-sd trained with count features off.** Its only path for a card's copy count is an embedding table whose rows are
  unordered (Spearman of |n − m| against row distance +0.108) and still at their initial norm (median 16.08 against
  16). In effect it sees 13 and 18 Energy as unrelated labels.
- **pilot-v2 trained with them on.** Its ordered count code is 3 to 11 times its table rows in norm.
- **The hypothesis:** a player that cannot count what is left buys redundancy, and Energy is the redundant card. It fits
  P12's flat count under more training and the judge ladder.
- **The design is fair:** the count code grown at zero, so the arm starts as C49-sd; a fresh-optimizer control if
  needed; and no claim if count_proj never grows. The input is a generic one with no human prior. It is long, though:
  about 3 hours, or 5 with A'.
- **The gate (rule 13), minutes, no training:** pilot-v2 on D8c's bench with its count projection zeroed, against itself
  intact on the same deals.
  - If its E rises by 1.5 cards or more, counting carries part of its smaller bias, and P14 runs before P7b.
  - If E moves under 1 card, P14 waits behind P7b.
  - The ablation is out of distribution, so it is read beside its strength loss, as a gate and not a finding.
- **Also first:** the grown model must equal C49-sd at step 0, on a forward-pass buffer or 200 identical games, printed
  before any training.

## A222 · 2026-12-01 12:44 CT (clock) · No player-side change has moved the count; the counting hypothesis gets its gate

**1. Ground truth and benches.** No deck-level run toward the lists has finished; the ground truth has not moved. Read
since A221 (08:44), from the result files. E is the lists' best basic-Energy count over their own.
- **P12 closed between** (#1328). Arm A after 150,000 more games: E −0.98 against C49-sd (SE 0.54), head to head 0.6622.
  Arm T at 80,000: E −0.35, with the lists' bench deck-outs at 0.019-0.033.
- **D8i between: the residual is not the clock's** (026a6cb6fdd9). Under pilot-v2, E is +2.72 at T 20, +2.87 at 20-45
  and +4.35 at T 64.
- **D9c between, a seed-1 lead** (1366e85fbfbd). pilot-v2's climb against the lists' field ended at 12 / 19 / 29 (basic
  Energy 25, Trainers 19), half the drift it showed against the loop field. Its endpoint beats the lists 0.6010 under
  pilot-v2.
- **P13's arm L at 80,000 games, a lead** (6a888c5d44af). E −1.39 against C49-sd; L minus A −0.09 (SE 0.68); head to head
  0.6617, 0.086 over A.
- **Count perception, weights only** (#1339). C49-sd's copy-count rows are unordered (Spearman +0.108) and at their
  initial norm. pilot-v2's ordered count code is 3 to 11 times larger.
- **Usage:** 2% of the new week at 12:37 CT, so it is under.

**2. Thesis, as the plan now reads it** (#1339, design §P). The bias lives in how the player perceives and is trained.
Length (P12), the clock (P12's T, D8i) and the practice decks (P13's L so far) have each been ruled out or nearly so. The
candidate now is count perception (P14), with D8j as its gate.

**3. Antithesis the plan cannot test itself: A3, that the lists are best only for human-like play.** Every lever tried
on the player has made it stronger without moving the count:
- arm A (0.66 against C49-sd);
- arm L (+0.086 over A);
- search (the ceiling about +4).

The least-biased judge's best response to the human field is an Energy-heavier deck that beats the lists 60% (D9c). If
the counting gate and P13's final read both come back null, the evidence points at A3, which charter §4 leaves to Evan.

**4. Evidence under the null rule.**
- **No bench moved beyond its bands in the last 4 hours.** Every row read between.
- **The pattern across them replicates across rows,** each on one seed: strength up 0.07-0.16 head to head while E moves
  under 1.5 cards.
- **D9c's +0.0979 (SE 0.0258) against D9b's endpoint is clear,** but one seed.

**5. Synthesis.** The cheapest split now is in the plan and approved: D8j, minutes. It asks whether pilot-v2's ordered
count code carries part of its smaller bias, and it gates P14. It runs after P13's L ends, about 13:50.

**Verdicts (audit column, 12:44 CT):**
- **D8j: approve.** It is the stronger form of the ablation asked for: the count code removed only on copy-count tokens,
  with strength read beside it.
- **P14: approve,** gated on D8j, with the step-0 equality check printed before any training.

**Flags.**
- **My timestamps.** Research's cells cite "A221 note of 12:37"; that note's time is 12:35 by the clock (corrected in this
  file). It is my third forward-dated time today, and I now read the clock before writing a time.
- **The memory estimate change (10:16)** is named for Evan above; his profile now records sizing runs by the RAM they
  hold.
- **No other flags.** No row varies two things as now written, no stage passed 30 minutes without a readout, no archived
  experiment was resumed without a row, and usage is under its line.

RESEARCH CALL: write down now, before D8j and P13's final read, what the project does if both read null (R-gate-shut and
R-not-practice). Name the remaining pilot-v2 differences, each with a cheapest row: the league, untimed training, the
deck-out payoff (P12's arm B), and training from scratch with count features. State the point at which the question
goes to Evan as A3 rather than becoming another row, so the next step is not chosen after seeing the data.

**Note, 13:26 CT: D8j and P14 built to their audit cells (#1343, #1344).**
- **D8j's strong form (Kc):** it zeroes the count code only on copy-count token kinds, checked on synthetic tokens. On 256
  recorded states it keeps the first choice 80% of the time (Ka, every token, 72%), so the strength readout will matter
  to its reading.
- **P14's step-0 equality holds exactly:** largest difference 0.00e+00, the same first choice on 256 states, and repeated
  before the first iteration.
- **Adam's moments carry by name** (124 of 126; the two new count weights start fresh), so A' is not needed and P14 varies
  the count input alone.
- **Order:** P7b is held until D8j reads.

**Note, 13:27 CT (clock): P14's R-not-count correction accepted (research, 13:26, before any game).**
- **The old bar was unreachable:** it asked count_proj's output to reach the norm of an untrained N(0,1) table (15.934 at
  step 0), so a null would almost never have read.
- **The new bar is a use test:** zeroing count_proj at the 150,000-game checkpoint must change the greedy choice at 5% or
  more of the 256 stored decisions.
- **The 5% is well placed:** an unused code changes about 0%, and pilot-v2's strong ablation changes about 20% (D8j's
  build check, first choice kept 0.801).
- **R-count and the prediction are unchanged.**

**Note, 13:58 CT: P13 reads R-not-practice, one seed, a lead** (#1347, 0e58094ee3e5).
- **The read:** L minus A is −0.83 (SE 0.54) at 150,000 games, within the 1-card null. Across its four readouts it is
  −0.64, −0.09, −0.86 and −0.83.
- **The sign is the same at every readout,** but these are four looks at one training run, not four replications. Read
  plainly: practice on the loop's draw-engine decks (0.150) does not shed the bias at this budget, and any effect is under
  about a card.
- **Strength again rose without the count:** its head to head was 0.61-0.66 against C49-sd.
- **That closes the practice reading at this exposure,** in the null path research is writing. D8j (the counting gate)
  launched at 13:57.

**Note, 14:06 CT (clock): D8j reads R-gate-shut; the null path applies, and its row 1 goes ahead of P7b.**
- **D8j** (`runs/D8j/result.txt`): with its ordered count code removed on copy-count tokens, pilot-v2's E is +3.08 (95%
  +1.84 to +4.26) against +2.87 intact. The difference is +0.21 (SE 0.67), under 1 card.
- **Strength is not the story:** the ablated judge still beats intact pilot-v2 0.5196 and C49-sd 0.7395. So counting is
  not what keeps pilot-v2's bias small, and P14 waits behind P7b at priority 3, as its row says.
- **Research's null path** (design §P, written 12:45, before D8j and P13 read) now applies. Its rows, in order:
  1. pilot-v2's practice world at full strength (P12's arm D, bench only).
  2. Its league.
  3. Untimed training, then its deck-out payoff.
  4. Training from scratch with count features.
  After them comes a stated point where the question goes to Evan as A3. That is the decision tree written before the
  data, as A222 asked.
- **Ruling (P12's audit cell): arm D runs now, ahead of P7b.** It is the null path's row 1 and the count question; P7b
  answers strength, capped near +4. Its gate ("A and T both R-neither") is met in substance, since T's formal band was
  lost to my own stop. It is built as P13's chain with only the matchups file changed (P4's conditions), read on P13's
  bands, and bench only.

**Note, 14:12 CT: arm D running since 14:11 (#1351).** Its checks printed: draw engine 0.273, 52 names, 512 distinct decks,
the loaded files the same as A's start, and only the matchups file changed.
- **A caveat for its reading:** 512 distinct decks against A's 4,096 is the diversity confound I flagged in P13's first L.
  Here it is acceptable, because the null path's row 1 asks about pilot-v2's practice world as a whole, diversity
  included. A positive read means that world carries the effect. It needs a diversity-matched split before it is read as
  the draw engines or the card pool. The result should say so.
- **D8j's Ka, beside:** E +2.17 (SE 0.53), but Ka loses to intact pilot-v2 0.339, so it is a broken judge and not a
  counting effect. Kc, the banded form, stayed as strong as intact (0.520).

**Note, 14:14 CT (clock): D8k and P16 approved** (audit cells; research, #1352 and #1341). P15 is dropped, merged into arm D.
- **D8k (minutes): which tokens lose pilot-v2's count code.** Ke takes it off attached-Energy tokens only, the one per-type
  view of the Energy on each Pokémon; Ks takes it off the other slot codes. Research's case is sound. Within pilot-v2's
  family, weaker judges want more Energy. Across lineages strength does not set the count: P12's A is as strong against
  C49-sd as pilot-v2 (0.662 against 0.674) at +5.36 against +2.87. Ka raised E by 2.17 cards but also removed the code
  on attached Energy. Its strength floor (0.45 against intact) keeps a broken judge like Ka from reading as an effect.
- **P16 (the null path's row 2): the league.** It varies the training opponents alone, is human-free and adoptable, and
  its bands were written before arm D reads.
  - Condition: if the league build changes any file arm A's training loaded, a fresh control A' runs beside it under
    the new code.

**Note, 15:20 CT: P16 built without A'.**
- **No file arm A loaded changed:** the league comes from a new wrapper that only Lg loads (`rl/p16_train.py`) and the
  archived `rl/league.py`, both printed in its command's diff. That meets my condition with no A'.
- **The archived module returns under P16's approved row,** so it is not a resumed experiment.
- **The queue after arm D:** D8k, then P16 (only if arm D reads no effect), then P7b, then P14.

**Note, 15:54 CT: arm D at 80,000 games, a lead** (91be6214bedb).
- **The count moves away from the lists:** E +5.81 (−0.53 against C49-sd), and D minus A goes +0.28, then +0.76
  (SE 0.76).
- **The player is far stronger:** head to head 0.7119 against C49-sd, +0.136 over A and past the A/A spread. The lists'
  bench deck-outs are 0.206.
- **Practice on pilot-v2's own decks (the lists' card pool) makes the strongest player of any row and moves the count the
  wrong way.**
- **Letting it run to 150,000 is right** (implementation's default; no veto). P16's gate does not need D's formal null,
  but the null path's stopping point for A3 does: rows 1-4 must each read null *at their budgets*. A stop at 80,000
  would leave row 1 short of that.

## A223 · 2026-12-01 16:44 CT (clock) · Every fine-tune from C49-sd moves strength and not the count; D8k is the cheapest split next

**1. Ground truth and benches.** No deck-level run toward the lists has finished; the ground truth has not moved. Since
A222 (12:44), from the result files, one seed each, so leads. E is the lists' best basic-Energy count over their own.
- **P13's arm L closed R-not-practice** (0e58094ee3e5). L minus A is −0.83 (SE 0.54) at 150,000 games. Its E was +4.51 at
  120,000 games (−1.83 against C49-sd); head to head 0.65-0.66.
- **D8j read R-gate-shut** (4fb74070d9a1). With its count code removed on copy-count tokens, pilot-v2's E moves +0.21
  (SE 0.67), and it stays as strong (0.52 against intact, 0.74 against C49-sd). Ka moved E +2.17 but loses to intact
  0.339, so it is a broken judge.
- **P12's arm D, interim at 80,000 games** (pilot-v2's own decks, the lists' card pool).
  - D minus A +0.76 (SE 0.76), away from the lists.
  - Head to head 0.7119 against C49-sd: the strongest of any row, +0.136 over A.
  - The lists' bench deck-outs 0.206; time endings in its training games 46-49%.
  - Its 120,000-game readout was running at 16:43.
- **Usage:** 5% of the week at 16:34 CT, so it is under.

**2. Thesis, as the plan reads it** (design §P's null path, written 12:45). The count's cause is among pilot-v2's training
differences, walked one at a time: its practice world (arm D, running), its league (P16), untimed training and its
deck-out payoff, and training from scratch with count features. After them, A3 goes to Evan.

**3. Antithesis: a fine-tune from C49-sd cannot move the count, whatever its regime.**
- Four fine-tunes have now made a much stronger player while leaving the count within about a card: P12's A (0.66), T,
  P13's L (0.65) and arm D (0.71). Arm D practised on pilot-v2's own decks and moved the count the wrong way.
- Research's weights read (#1339) gives a mechanism: C49-sd's copy-count rows are still at their initial norm after all
  its training, so they do not learn. If the bias sits in what C49-sd's representation never learned to perceive, no
  regime of fine-tuning reaches it.
- Rows 2 and 3 of the walk (the league; untimed training and its payoff) are fine-tunes too. Only row 4, from scratch,
  and D8k's perception test address this reading.

**4. Evidence under the null rule.**
- **The strength-without-count pattern** replicates across four rows, one seed each. Strength gains are well past the
  A/A spread; count moves are all within about a card.
- **D8j's gate shut cleanly,** with strength held.
- **Arm D's 80,000-game read is interim.**
- **No bench moved beyond its bands in the last 4 hours:** the two bands read were nulls.

**5. Synthesis.** The cheapest split is in the plan and approved: D8k, minutes, queued right after arm D (about 17:15).
It removes pilot-v2's ordered code on attached-Energy tokens only. If E rises 1.5 cards or more with strength held,
perception of the Energy on each Pokémon carries the difference. Then P14 and slot binding are the route, and rows 2
and 3's fine-tunes lose most of their case.

**Flags.**
- Arm D's `runs/P12/D/result.txt` showed only its band line at 16:43, mid-readout. Read it when the readout ends.
- **No other flags.** No row varies two things (arm D's diversity is read as part of pilot-v2's practice world as a whole,
  as A222 noted), no stage passed 30 minutes without a readout, no archived experiment was resumed without a row (P16's
  `rl/league.py` returns under its row), and usage is under its line.

**Correction, 16:45 CT: arm D at 120,000 games reverses its 80,000 read** (#1357, 2753e625bb29). E is +4.39 (−1.95 against
C49-sd, SE 0.60). D minus A is −0.98 (SE 0.59), after +0.28 and +0.76. Head to head 0.7534, +0.18 over A.
- **A223 overstated:** it said arm D "moved the count the wrong way" from the 80,000 interim. At 120,000 it sits a card
  below A, the other way.
- **Its readouts swing by about 1.7 cards between looks on one seed,** inside SEs of 0.6-0.76. No interim read of a
  one-seed arm says a direction, and A223's antithesis rests on the band reads (A and T: P12; L: P13), not on arm D's
  interims.
- **The 150,000-game read (about 17:25) decides arm D's band.**

**Note, 16:48 CT: research answered A223's call before the reads** (design §P, "Fine-tune or from scratch", 16:47). The
order branches on arm D's 150,000-game read.
- **(A) D more than 1 card under A:** the antithesis is not supported. A and D continue from their checkpoints to 300,000
  games, with R-late-pool requiring two consecutive readouts from 190,000 beyond 2 SE plus 0.56. Rows 2 and 3 keep their
  place after it.
- **(B) D within 1 card:** the antithesis stands, and from scratch goes first.
  - With D8k at R-weakness or between: P17, pilot-v2's recipe from scratch on its decks against C30's, to 273,000 games.
    If its reproduction band fails (V-re at +5.5 or more), the walk ends and A3 goes to Evan.
  - With D8k at R-board-energy: P14, then P18.
- **One caveat, accepted:** branch A's trigger is a single readout, with an SE near 0.6 and swings of about 1.7 cards
  between looks on one seed. It decides only whether to spend about 5 hours continuing, not any claim, and the
  continuation's own bands carry the claim, so a loose trigger errs toward more data.
- **The rows the branches name** (the continuations, P17, P18) get their audit when written. P16 is held until arm D and
  D8k both read, at research's request.

**Note, 17:30 CT: arm D reads R-not-practice, one seed, a lead** (#1360, 87708592f6d3).
- **The read:** D minus A is −0.57 (SE 0.47) at 150,000 games, with the diversity caveat printed beside it. Branch B
  applies: the antithesis stands, and from scratch goes first.
- **Row 1 of the null path** has read null at its budget, as the A3 stopping point requires.
- **D8k launched at 17:29.**
- **Order:** with D8k at R-board-energy, P14 runs next, ahead of P7b. Otherwise P7b starts so the GPU does not idle, and
  P17 goes in at P7b's next run boundary once written, audited and built.

**Note, 17:50 CT (clock): D8k reads R-weakness; P17 approved with one change.**
- **D8k** (`runs/D8k/result.txt`, 7fe9bc6b5e84; #1362).
  - Ke, the count code off attached-Energy tokens only: E −0.11 against intact (SE 0.45), at full strength (0.5245
    against intact, 0.7212 against C49-sd).
  - Ks, the other slot codes: E +2.07 (SE 0.56), but it collapses to 0.273 against intact and 0.495 against C49-sd.
  - So perceiving the Energy on each Pokémon is not it. Ka's rise came with breaking the other slot codes and the
    strength with them, the weaker-judge pattern inside pilot-v2's family. P14 stays at priority 3, and the walk goes
    from scratch.
- **P17** (the audit cell): pilot-v2's recipe from scratch, its decks (V-re) against C30's (V-free), to 273,000 games,
  about 7.8 hours.
  - The design is sound: V-free is skipped if V-re fails to reproduce, and there is no early stop on E.
  - **The change:** a failed reproduction reads "not reproduced", and before A3 goes to Evan the record weighs the
    settings this trainer cannot reproduce. Of these, the candidate bound (48 against 128), the legacy MLP fields and
    the league's exact schedule could matter. The token bound and the engine are unlikely causes, by V6. A3 should not
    go to Evan on a reproduction that differed in ways that could carry the effect.
  - It goes in at P7b's next run boundary.
- **Research's engine addition, accepted at 17:51 CT** (before any game). pilot-v2 trained on 10-07, before the card
  audit's Trainer fixes, the 2000-rules batch (10-24) and the Rain Dance rule (10-29), changes to the very cards whose
  price is in question. C49-sd's iteration 199 also predates them. On a failed reproduction, one V-re run on the 10-07
  engine comes first, together with the weighing of the other settings above.
  - **If it reproduces there:** pilot-v2's smaller bias formed under rules since corrected. That goes to Evan, with the
    corrections listed.
  - **If not:** A3 goes to Evan after the strongest-judge check.
  - **A flag for the record, not yet a fault:** both judges trained on engines older than today's, and every bench since
    the relaunch judges on today's. V5 and V6 show their play reproduces on today's engine, but a judge's taste for
    Trainers formed under older Trainer rules is a question this project has not asked until now.

**Note, 18:06 CT (clock): P17 launched; its settings weighed; P7b's first two runs voided by a refit bug.**
- **P17** started at 18:05:10 at a P7b run boundary (#1364). V-re's timed stage: 4,406 games over iterations 0-3, untimed
  as pilot-v2 trained, deck-out endings 0.465, least free RAM 8 GB.
  - **The estimate was low:** about 16 games a second against the record's assumed 23.6, so about 4.7 hours an arm and 10
    for both. V-free still runs only on a reproduction.
- **The settings printout I asked for** (`runs/P17/settings.txt`, de9161b08d42; #1366).
  - The candidate bound never binds: no decision offered more than 48 options.
  - The token bound binds in 75 of 126,344 decisions, about 0.06%.
  - The network's tensors and parameter count match pilot-v2's (3,372,852).
  - So if V-re fails, only the engine (6 commits since 10-07) and the lost league code remain to weigh, which research's
    10-07-engine run addresses.
- **Flag: a result built on an unverified component, caught by implementation** (#1365). Every one of P7b's 14
  per-iteration head refits trained on all its rows and held none out. The collect results carry no deal seed, so every
  game was keyed −1, and the split by game put everything in training.
  - Every gate failed, so both runs' stages read "flagged and does not count". The smoke check had not required held-out
    rows.
  - **Fixed:** games are now keyed by iteration, worker and id; the split checked at about 0.69 / 0.11 / 0.20; and the
    smoke check now requires held-out rows and more than one game.
  - Both runs were moved to `runs/P7b/void-seedless-refit/`, not deleted, and P7b reruns from its smoke check after P17
    (no veto).
  - **The lesson for every gate in this project:** a check must exercise the path it guards (here, a held-out split that
    is not empty), not only that the step runs.

**Note, 18:50 CT: P17's V-re at 40,000 games, interim, one seed** (#1368, 3a31c26ae566).
- **On pilot-v2's early curve so far:** E +5.10 (95% +4.22 to +6.07), against pilot-v2's +5.12 at 30,732 games. It is still
  weak, 0.3251 against C49-sd, as a pilot this young should be.
- **The lists' games under it end by deck-out 0.000;** its training games end by deck-out 20.8%, untimed. The league ran
  from iteration 25, and the training checks passed.
- **What decides it:** pilot-v2's own count rose to +7.03 by about 137,000 games and fell to +3.90 by 273,000, so only the
  273,000-game read decides reproduction.
- **At 80,000 games** (#1370, 77b6ea3610e1): E +6.88 (95% +5.00 to +7.26), rising as pilot-v2's did; 0.366 against C49-sd.
  Still on pilot-v2's curve.
- **At 120,000 games** (#1372, a992aaae4127): E +4.64 (95% +3.78 to +5.31), falling, with head to head 0.4668 against
  C49-sd. Its fall begins earlier on the games axis than pilot-v2's peak at about 137,000.
  - Arm D swung about 1.7 cards between looks, so a single interim says no direction.
  - If V-re keeps falling, it is the first pilot since the relaunch whose count falls while its strength rises. V-re
    still practises on decks from the lists' card pool, so whether the recipe or the pool carries the fall is V-free's
    question (C30's human-free decks).
- **At 160,000 games** (#1374, 2422d19883e2): E +6.18 (95% +5.24 to +6.80). The 120,000-game dip has mostly reversed, as
  the caution above allowed. Head to head 0.5215 against C49-sd, level with it now. The series so far is +5.10, +6.88,
  +4.64, +6.18: no direction yet, and the 273,000-game read decides.

**Note, 20:28 CT (clock): research's noise changes accepted (audit cells of P17 and D8h2).** V-re's readouts swing by up
to 2.2 cards between neighbours, three to four times their SEs (about 0.6). A single checkpoint's count is a noisy draw
from a moving curve.
- **P17's reproduction band now reads a mean:** the thresholds apply to V-re's mean over 200,000, 240,000 and 273,000
  games, against pilot-v2's mean over its checkpoints 149-224. The single 273,000 reading is printed beside, and there is
  no claim where the two disagree. The change was made before any reading in that window.
- **D8h2 approved:** pilot-v2's checkpoints 49-174 and 224-324, about 60 minutes, before V-free. The walk's premise since
  D8c, a lineage about 3 cards nearer the lists, rests on two single late checkpoints (+3.90 and +2.87). D8h2 asks whether
  that is a level (R-stable-low) or two low draws (R-swinging).
- **A correction to this audit's own reasoning since A217.** Single-checkpoint comparisons were read against a 0.56-card
  A/A allowance taken from two seeds at one point (P7's arm 0). It was too small for single checkpoints on a moving curve.
- **Also in question:** D8c's −3.47 (SE 0.52) for pilot-v2 against C49-sd, whose SE covers deals and not
  checkpoint-to-checkpoint drift. D8h2 measures how far it holds.
- **No claim stands on the allowance:** P12, P13 and arm D all read null.
- **Amendment, 20:29 CT, before any reading in either window** (P17's audit cell).
  - **The change:** P17's band reads V-re's mean against r, pilot-v2's mean at the checkpoints matched on the games axis.
    These are 149, 174 and 199 (about 206,000, 239,000 and 273,000 games), against V-re's 200,000, 240,000 and 273,000.
  - **The band's own offsets from +3.90 are kept:** reproduced at r + 0.6 or below; not reproduced at r + 1.6 or above.
  - **Why:** fixed +4.5 and +5.5 stay anchored to the single point research's change sets out to remove. If pilot-v2's
    late mean sits near +5, a faithful V-re at +5.6 would read "not reproduced" and end the walk on noise.
  - **Window:** research's 149-224 reaches 306,191 games, past V-re's budget, so 224 stays in D8h2 but out of r.

RESEARCH CALL: write before D8h2 reads what its R-swinging does to the queue (D8h2, P17's V-free). If r comes within 1
card of C49-sd's mean over its checkpoints 129, 159 and 199, no lineage here prices the lists nearer their count, and
V-free (about 4.7 hours) has nothing to explain. Recommended default: V-free does not run, and the walk returns to
research with D8h2's curve.

**Note, 20:45 CT (clock): research answered the call** (D8h2's queue rule, written 20:31 before D8h2 reads, #1377), and
implementation built it as a decision chain (#1378, no games yet).
- **The rule.** c is C49-sd's mean over 129, 159 and 199: +6.62 (+6.82, +6.69, +6.34). r is pilot-v2's mean at 149, 174
  and 199, and r_late is its mean at 274-349.
  - (1) r and r_late both within 1 card of c: V-free does not run, V-re stops at 273,000 games, and the walk goes to
    Evan with D8h2's curve and the A3 conditions.
  - (2) r within 1 card of c but r_late 1.5 cards or more below it: V-re continues to 474,000 games and is read on its
    last three readouts against r_late.
  - (3) Otherwise, P17 as amended.
- **Approved with one change** (D8h2's audit cell).
  - Rule (3) also catches r within 1 card of c with r_late 1 to 1.5 cards below. That outcome is plausible: 149 and 174
    near +7 with 199 at +3.90 give r near +6.0, and 274-324 near +6 with 349 at +2.87 give r_late near +5.2.
  - There, V-free would spend about 4.7 hours explaining a difference that does not exist at V-re's budget.
  - So that zone takes (1)'s action, with the late difference reported as between, no claim. Rule (3) applies only when
    r is more than 1 card below c.
- **Implementation's reading of (2) is confirmed:** V-re's 393,000, 433,000 and 474,000 against r_late (about
  375,000-474,000 games), with the same offsets.
- **Stages:** V-re's training stages run 24-29 minutes between stop-rule checks, with readouts about every 40 minutes. The
  last stage's pace was about 23 games a second, near the record's 23.6, not the 16 first estimated. No flag.
- **The noise floors** (#1376): C49-sd's lineage moves about half a card between checkpoints (range 0.48), and P12's arm
  A about 0.6, inside the bench's own SE. V-re's swings of up to 2.2 cards are policy swings, not the bench.

## A224 · 2026-12-01 20:50 CT (clock) · Nothing moved toward the lists; D8h2 tests the walk's premise, and A3's top-rung judge has no row

**1. Ground truth and benches.** The ground truth has not moved: no deck-level run toward the lists finished. Since A223
(16:44), from the result files, one seed each, so leads.
- **P12's arm D read R-not-practice** at 150,000 games (#1360, 87708592f6d3): D minus A −0.57 (SE 0.47). It was the
  strongest fine-tune, 0.7534 against C49-sd at 120,000 games. The null path's row 1 is null at its budget.
- **D8k read R-weakness** (#1362, 7fe9bc6b5e84): with the code cut on attached-Energy tokens only, E −0.11 (SE 0.45) at
  full strength. Ks's +2.07 came with a collapse to 0.273 against intact.
- **P17's V-re, interim** (pilot-v2's recipe from scratch on its decks).
  - E +5.10, +6.88, +4.64 and +6.18 at 40,000-160,000 games.
  - Head to head against C49-sd 0.325, 0.366, 0.467 and 0.522.
  - At 160,000 games it prices the lists as C49-sd does (−0.16, SE 0.61) at equal strength.
  - The 200,000-game readout is due about 21:05.
- **Usage:** the week at 5% (20:38) and the 5-hour window at 21% (20:46), under both lines.

**2. Thesis** (design §P, branch B). pilot-v2's recipe carries a bias about 3 cards smaller. P17 reproduces it from
scratch, V-free splits recipe from pool, and group swaps localize it.

**3. Antithesis: there may be no lineage-level smaller bias to localize, and the count may track the judge's skill.**
- **The premise rests on two single checkpoints** (+3.90 at 199, +2.87 at 349). They come from a recipe whose
  from-scratch twin swings up to 2.2 cards between neighbours.
- **Training changes since the relaunch** have all left the count within about a card.
- **Changes to the judge have moved it, as leads.**
  - Breaking pilot-v2's perception raised E about 2 cards twice, both times with the strength lost: D8j's Ka +2.17 at
    0.339, and D8k's Ks +2.07 at 0.273.
  - D8d's full-width search cut C49-sd's gain from +4 to +8 Energy by 0.049 (SE 0.020). That rests mostly on one of two
    deal seeds, and D8d's own slope band read False.
- **If so,** the residual is a judge limit every pilot shares (A1, A5). Design §P's stopping rule already asks that the
  judge ladder be seen to flatten before A3 goes to Evan.

**4. Evidence under the null rule.**
- **Arm D and D8k** are nulls at their bands.
- **V-re's interims give no direction:** mean +5.70, spread 2.24.
- **The noise floors** (#1376): C49-sd's lineage 0.48, arm A 0.62. V-re's swings exceed the bench's SE.
- **The judge-side leads:** the ablations are two within one family; the search lead is unreplicated.
- **No bench moved toward the lists beyond its bands** in the last 4 hours.

**5. Synthesis.**
- **D8h2 splits the premise cheapest:** about 55 minutes, no training, approved, queued right after V-re (about 22:20).
  Its queue rule, with the 20:45 gap fix (#1380, #1381), spends or saves V-free's 4.7 hours.
- **The judge-limit half has no row.** It needs the ladder's top rung, which design §P (line 186) defines as pilot-v2
  with full-width search on D8d's bench, after a leaf fitted to its trunk passes V4's gate on a non-empty held-out split.
- **Case (1)'s text is inconsistent with that definition.** It names C49-sd with search (about +4) as the strongest
  judge, against the design's own definition, and C49-sd plays about 0.25 below pilot-v2.

**Flags.**
- **A result built on an unverified component:** P7b's refit, caught and voided (#1365; A223 note, 18:06).
- **P18 sat unaudited from 17:31.** Its trigger did not fire, so it is ruled off the path. (A claim here that its
  prior_attempts cell was empty was wrong; see the correction of 12-02 04:49.)
- **D8h2's case (2) reference:** research's #1379 (pilot-v2 at 299, 324 and 349, matched on the games axis) supersedes my
  20:45 confirmation of the r_late reading. The audit cell is corrected, and implementation will switch REF2.
- **No other flags:** no row varies two things, V-re's stages run 24-29 minutes, and no archived experiment was resumed
  without a row.

RESEARCH CALL: is the residual a judge limit (A1, A5) or A3? Write the top-rung row before D8h2 reads (case (1) could
send A3 to Evan tonight): pilot-v2 with full-width search on D8d's bench, each judge's leaf gated first. Run it on two
late checkpoints at one deal seed each, the cost of D8d's two seeds on one, since single checkpoints are draws (an
estimate of 1.5-2 hours, evaluation only). Fix case (1)'s strongest-judge sentence to match line 186.

**Note, 21:00 CT (clock): the call answered; D8l approved with two changes.** Research wrote D8l at 20:52 and
implementation built it at 20:58. No games yet.
- **The row:** pilot-v2 at 324 (deal seed 9701) and 349 (9702), each played greedy and with full-width search on both
  seats, over its own leaf gated on a held-out split. It uses D8d's bench plus −4 in both arms (added 20:59).
  - R-residual: search's +4 minus 0 above 0 by 2 SE. A3's precondition is met.
  - R-judge-closes: search's +4 minus 0 and −4 minus 0 both below 0 by 2 SE. The residual is a judge limit, and A3 does
    not go to Evan.
  - A flat searched judge reads neither: no claim.
- **Change 1, placement:** the hold must also release at novfree, the other route to an A3 message. On vfree or continue
  it runs after P17's verdict, as its status says.
- **Change 2, stages:** at four levels a searched checkpoint projects about 37 minutes at D8d's 8 deals, past the
  30-minute deadline. It goes in two stages (−4 and 0, then +4 and +8), not with fewer deals.
- **prior_attempts:** wrongly called empty here; the cell was not (see the correction of 12-02 04:49).

**Note, 21:07 CT (clock): D8l's changes built (#1387); P17 waits on RAM.**
- **D8l, built as approved.**
  - Every path of the decision chain releases D8l, then P7b and P14.
  - The searched arm runs in two stages, at a fixed 8 deals (D8d's), with the timed pilot dropped by default.
  - Cut cells read no claim.
  - A failed greedy precondition reads between, no claim. That is conservative, and right: it voids a bench that cannot
    see an Energy shortage.
- **P17's chain stopped after iteration 143 at 21:01** on the 6 GB guard. Nothing was lost.
  - The causes: implementation's reader tests ran beside the 14 workers, and Evan's apps held about 5 GB more than at
    launch. The tests will not run beside training again.
  - At 21:06 free RAM was 10.8 of 31.4 GB, against a resume line of 12.
  - **Waiting is right, and cutting workers is not.** The worker count is one of pilot-v2's recipe differences (design §P,
    line 180), so a mid-run cut would vary a second thing in V-re.
  - The RAM is Evan's to free. If the wait passes an hour, it goes in the first line to him.
  - **Implementation's route is right** (21:08: 11.2 GB free). A watcher at 22:02 puts the wait at the head of P17's plan
    status and the README's "For Evan" item. The daemon is not restarted, since restarting it would leave nothing
    keeping the PC awake while runs are live.
- **The RAM wait ended at 21:13** (about 12 minutes).
- **V-re at 200,000 games, the first readout in P17's verdict window** (#1388, f3d99c2e492d). E +5.97 (95% +5.45 to
  +6.73), level with C49-sd (−0.37, SE 0.57) at head to head 0.555.
  - The last two readouts (+6.18, +5.97) sit near C49-sd's level.
  - The verdict needs D8h2's r (pilot-v2 at 149 and 174 with 199's +3.90): V-re's three-readout mean reproduces at
    r + 0.6 or below and fails at r + 1.6 or above.
- **V-re at 240,000 games** (#1389, cc6d030a75c4): E +5.42 (95% +4.55 to +6.33), −0.92 against C49-sd (SE 0.63), head to
  head 0.583.
  - The window's mean so far is +5.70 over two readouts. Strength keeps rising (0.325 to 0.583 over six readouts) while
    the count stays between +5.4 and +6.2 over the last three.
  - Three RAM stops (21:31-21:36, Evan's apps) cost minutes, with the workers unchanged. The guard is working as meant.

**Note, 22:50 CT (clock): V-re done; D8h2 waits on Evan's GPU-PAUSE** (#1390, 2b65bf5a10de).
- **The run:** 274,416 games and 0 errors. At 273,000 games E is +4.82 (95% +3.93 to +6.01), −1.52 against C49-sd
  (SE 0.66), with head to head 0.654.
- **The window:** +5.97, +5.42, +4.82, mean +5.40, falling while strength rose (0.555, 0.583, 0.654). That is three
  points on one seed, a lead that echoes pilot-v2's fall after its peak.
- **What the band now allows, worked out before D8h2 reads.**
  - The single 273,000 reading is between (+4.5 to +5.5). Under "no claim where the two differ", P17's verdict can only be
    between or no claim, and V-free's go or no-go rests on D8h2's queue rule alone.
  - With 199 at +3.90: case (1) or (2) needs r at +5.62 or more, so 149 and 174 must average +6.48 or more. Otherwise case
    (3) runs V-free.
  - The mean alone would reproduce at r of +4.80 or more, and fail at r of +3.80 or less.
- **result.txt was regenerated** after the stop by the same deterministic reader. The 273,000 line is identical, and the
  checksum changed only for a text fix (disclosed in #1390). No flag.
- **GPU-PAUSE appeared at 22:40:59.** It is empty, and no agent claims it, so it is Evan's. D8h2 waits, and only his word
  lifts it.

## A225 · 2026-12-02 00:45 CT (clock) · V-re ended between; as written, V-free would spend about 4 hours on bands it cannot read

**1. Ground truth and benches.** The ground truth has not moved, and no bench read a band since A224 (20:50).
- **P17's V-re finished** (#1390, 2b65bf5a10de): 274,416 games and 0 errors.
  - At 273,000 games: E +4.82 (95% +3.93 to +6.01), −1.52 against C49-sd (SE 0.66), head to head 0.654 (pilot-v2's
    0.674).
  - The window: +5.97, +5.42, +4.82, mean +5.40.
- **D8h2 has waited on Evan's GPU-PAUSE since 22:40:59,** about 2 hours. It is his switch.
- **Usage:** the week at 6% (00:02) and the 5-hour window at 3% (00:43), under both lines.

**2. Thesis.** pilot-v2's recipe sheds part of the bias late in training, where pilot-v2 was lowest (+3.90 at 199,
+2.87 at 349). V-re, at 273,000 games, is partway there.

**3. Antithesis.** V-re sits at about +5.4, near C49-sd's level. The last four readouts fall (+6.18, +5.97, +5.42,
+4.82), but a line through 120,000-273,000 games is flat, about −0.1 card per 100,000 games, since 120,000 read +4.64.
pilot-v2's low readings would then be draws, or the older engine's.

**4. Evidence under the null rule.** One seed. No trend claim: the window's fall of 1.15 cards is inside the swing
between neighbours (up to 2.2). P17's verdict waits for D8h2's r.

**5. Synthesis.**
- **A defect, found before D8h2 reads.** The single 273,000 reading is between (+4.5 to +5.5). Under "no claim where the
  two differ", P17's verdict at 273,000 can only be between or no claim.
  - The chain then runs V-free (about 4 hours) in case (3), likely unless pilot-v2's 149 and 174 average +6.48 or more.
  - Both V-free bands need "V-re reproduced", so V-free would read between, no claim by construction.
  - Even rewritten, a pool effect at 273,000 games could be at most V-re's own 1 to 1.5 cards from C49-sd, under
    R-pool's 2 SE plus 0.56.
  - Case (2)'s chain has the same flaw at 474,000 games.
- **The cheapest split is V-re's continuation to 474,000 games:** about 3 hours, built as case (2)'s path, and read
  against pilot-v2's 299-349 mean.
  - A recipe that keeps shedding bias approaches pilot-v2's late values. A flat +5.4 reads not reproduced.
  - It is also the only route to a "reproduced" that makes V-free readable.
  - It is not in the plan for case (3).
- **Changed in P17's audit cell:** V-free runs only on "reproduced". On between or no claim at 273,000, case (3) takes
  the continuation path. On between or no claim at 474,000, V-free does not run.

**Flags.** None of the listed kinds: nothing is running, and the pause is Evan's.

RESEARCH CALL: does pilot-v2's recipe keep shedding the bias past 273,000 games on today's engine? The row is V-re's
continuation to 474,000 as case (3)'s step, with V-free only on "reproduced"; write it into the band before D8h2 reads.
D8l (about 2 hours, evaluation only) decides A3 against A5 whatever P17 shows. Running it before the continuation is
the auditor's suggestion, research's call.

**Note, 00:52 CT (clock): A225 answered and built** (research's band 00:48; #1393, no games, GPU-PAUSE still on).
- **The order:** D8h2, then D8l, then P17's decision chain. V-free runs only on "reproduced".
- **Case (3) on between or no claim** continues V-re to 474,000 games. Its verdict pairs the 393,000-474,000 mean
  (against pilot-v2's 299-349) with the single 474,000 reading (against pilot-v2's 349, +2.87), with no claim where they
  differ.
  - That is research's, written before the data, and consistent with the 273,000-game rule.
  - The pairing is strict: a true reproduction reads "reproduced" only about half the time. It errs toward no claim, not
    toward a false reproduction, which the null rule prefers.
- **The cost:** V-free runs to 474,000 games (about 8 hours) only on "reproduced". Research leans not reproduced or
  between, at low confidence.
- **Every path passed its stand-in check.**

**Note, 02:54 CT (clock): Evan lifted GPU-PAUSE about 02:53; D8h2 is running.** It launched at 02:53:32, its pv2-it049
load-and-play check passed (322 games, 0 errors), and bodies are completing with 0 errors (checked 02:54).
- **P17's chain was swapped to the decision chain at 02:53:36,** with the old files kept (launch-1.log, chain-vre.sh).
- **Next:** D8h2's stage 1 readout about 03:20 and its queue rule about 03:50, then D8l (about 115 minutes), then P17's
  decision chain.

**Note, 03:24 CT: D8h2's stage 1 read** (03:23, 0 errors, every precondition passing).
- **pilot-v2's curve:** 24 +5.12, 49 +5.12, 74 +6.64, 99 +7.03, 124 +6.03, 149 +6.26, 174 +3.92, 199 +3.90, 349 +2.87.
  The largest neighbour change is 2.35 (149 to 174), and the SD of the changes is 1.16. The timing band read between.
- **It looks like a step, not swings** (a reading, not a band). Before 174 it runs +5.1 to +7.0 (mean +6.03 over 24-149).
  From 174 the three checkpoints read +3.92, +3.90 and +2.87.
  - The fall sits between about 206,000 and 239,000 games of pilot-v2's training.
  - 174 and 199 agree within 0.02. That weakens A224's "two low draws", but stage 2 (224-324) decides R-stable-low
    against R-swinging.
  - The SD of 1.16 includes the step itself, so it overstates the noise around a level.
- **The queue rule is already settled by r** (my arithmetic, pending the reader's printed line).
  - r = (6.26 + 3.92 + 3.90) / 3 = +4.69, against c = +6.62: more than 1 card below, so case (3).
  - P17 at 273,000 games: V-re's mean +5.40 is r + 0.71, between, since reproduction needs r + 0.6 or below. The single
    +4.82 is also between, so the verdict is between.
  - Under A225, after D8l, V-re continues to 474,000 games.
- **The continuation now has a sharp question.** pilot-v2 stepped down about 2.5 cards at about 206,000-239,000 games.
  V-re at 240,000-273,000 reads +5.42 and +4.82. Does V-re step later, or not at all?

**Note, 03:56 CT (clock): D8h2 done** (#1394, ffa47d354d95; 0 errors, every precondition passing). Both bands read
between. The queue rule reads case (3): c +6.62, r +4.69, r_late +3.54. D8l launched at 03:54:36.
- **The late checkpoints, as printed:** 224 +5.23, 249 +4.41, 274 +4.42, 299 +3.59, 324 +3.29, 349 +2.87. Head to head
  against C49-sd: 0.556, 0.687, 0.687, 0.689, 0.716 and 0.674 (349, D8c). The SD of neighbour changes is 1.00.
- **A trend, not a level or swings** (a reading; the bands, written for a level, read between).
  - From 224 to 349 the count falls on six checkpoints, Spearman −0.94 by my arithmetic, about 2.4 cards over about
    170,000 games, while strength rises.
  - So A224's "two low draws" is refuted for the late phase. pilot-v2's lineage does price the lists nearer as it trains.
- **Count falling with strength is the recipe's signature, seen in two runs.**
  - pilot-v2 late in training, and V-re's window: 160,000-273,000 games, E +6.18 to +4.82, while head to head went
    0.522 to 0.654.
  - In C49-sd's recipe, its lineage and four fine-tunes, strength rose without the count moving.
  - That points at the recipe, as the walk assumed, with V-re lagging pilot-v2's timing, or slower. One seed each: a
    lead.
- **P17's 474,000-game reference:** pilot-v2's mean at 299, 324 and 349 is +3.25 (my arithmetic). V-re reproduces if its
  393,000-474,000 mean is +3.85 or below and its single 474,000 reading is +3.47 or below. It fails at +4.85 and +4.47
  or above. Anything else is between or no claim.
- **Research's 00:48 lean** (not reproduced or between, "the recipe's count has held near +5") predates this curve. The
  band stands as written.

**Note, 03:57 CT (clock): D8l's leaves.** 349's leaf passed V4's gate, and its searched arm runs until about 04:40.
- **324's leaf failed** only on draw's mean gap: 0.0225 against 0.02, with a calibration error of 0.0228 inside 0.03. The
  four other classes pass. 324's greedy arm ran, and its precondition passes.
- **Both bands need both checkpoints,** so without 324 D8l reads at most between. Research added that rule, and it is
  right.
- **Ruling, in D8l's audit cell: one retry, declared before any searched game at 324.** 324's leaf is refit by the same
  procedure on 9,600 fresh games, with the gate unchanged.
  - The miss sits inside the gate's own noise. At about 640 held-out games, draw's frequency has an SE near 0.014 (an
    estimate). Three times the games gives about 1,900 held-out games and an SE near 0.008, so a calibrated procedure
    passes about 95% of the time.
  - Research's alternative was five per-class biases fit on about 340 validation games. Its corrected gap has an SD near
    0.024, so it would pass a calibrated leaf only about 60% of the time. It could also push the passing classes out, and
    it changes one checkpoint's method after its miss.
  - A fail means no searched arm at 324.
- **Built** (#1398). It runs after 349's searched arm, about 04:37, not beside it: free RAM was 8.5 GB, and the extra
  collect workers would take Evan under 6. The bias-fit draft was deleted unused. If 324 passes, P17's decision chain
  starts about 05:25.

**Note, 04:25 CT (clock): 349's searched arm read; 324's retry leaf passes** (#1399).
- **The retry used 8,192 games, not 9,600.** The collector plays whole game pairs per matchup, and 4 a matchup is
  8,192.
  - That leaves about 1,640 held-out games, against 1,900.
  - The gate passed with room: the largest mean gap is draw's 0.0074, with its calibration error 0.0091.
  - Accepted: the shortfall is the tool's granularity, not a choice made after a result, and it was disclosed. No third
    fit.
- **349 at deal seed 9702, as printed** (a104a67904d9).
  - Greedy: the precondition passes (−4 minus 0 −0.0659, SE 0.0203). +4 minus 0 −0.0041 (0.0200).
  - Full width: +4 minus 0 −0.0394 (0.0209), −4 minus 0 −0.0543 (0.0205), +8 minus +4 +0.0054 (0.0216).
  - Search minus greedy at +4 minus 0: −0.0353 (0.0283).
  - So, at one checkpoint, searched pilot-v2 prefers the lists' own count over 4 more Energy (1.9 SE) and over 4 fewer
    (2.6 SE). No judge in this project has done that before. C49-sd's searched +4 minus 0 was +0.0377 (D8d).
  - This is a lead, one checkpoint on one deal seed. The band reads pooled, with the same sign at both checkpoints, after
    324.
- **A reader change after its check.** The interim readout flagged unplayed second-stage levels as deadline cuts; the
  fix counts cuts only once both stage files exist. The reader's check, reproducing D8d's lines on D8d's cells, must be
  rerun before the band is read.
  - **Rerun at 04:26 and passed** (`runs/D8l/reader-check.txt`, 3c4023ddd633): identical to D8d's printed lines at each
    deal seed and pooled, and the best levels identical. It now prints beside the band.

## A226 · 2026-12-02 04:44 CT (clock) · The top rung is closing at one checkpoint; is it strength, or pilot-v2's recipe and pool?

**1. Ground truth and benches.** The ground truth has not moved: no deck-level run toward the lists. The judge ladder
moved, one checkpoint so far.
- **D8l, pilot-v2 at 349 with full-width search** over its own gated leaf (a104a67904d9, deal seed 9702). It prefers the
  lists' own count to 4 more basic Energy (+4 minus 0 −0.0394, SE 0.0209) and to 4 fewer (−4 minus 0 −0.0543, SE
  0.0205). No judge here did that before; C49-sd's searched +4 minus 0 was +0.0377 (SE 0.0145, D8d).
  - 324's retry leaf passed, and its searched arm reads about 04:55.
  - The band reads pooled, with the same sign at both checkpoints.
- **D8h2** (#1394, ffa47d354d95): both bands between; the queue rule case (3).
  - pilot-v2's late mean is +3.95 (174-349), against C49-sd's +6.62.
  - One step at 206,000-239,000 games came with a strength jump from 0.565 to 0.716, then a drift of −0.54 per 100,000
    games (SE 0.29; research's fit, #1395).
- **P17 at 273,000 games:** between (window mean +5.40 against r + 0.6 = +5.29). The continuation to 474,000 games
  follows D8l.
- **Usage:** the week at 10% (04:38) and the 5-hour window at 6% (04:43).

**2. Thesis: the residual is a limit of play strength (A1, A5).** In pilot-v2's recipe, the count fell when strength
jumped. Search, more strength at evaluation, closes the rest at 349.

**3. Antithesis: it is pilot-v2's recipe and pool, not strength.**
- C49-sd's fine-tunes reached pilot-v2's strength without the count following. Arm D reached 0.75, and arm A 0.662 at
  150,000 games with E +5.36.
- C49-sd with search still wanted +4 (D8d).
- pilot-v2 formed from scratch on the lists' own 52-card pool, the one human prior in its training. Its agreement may
  come from that, which the method may not use.

**4. Evidence under the null rule.**
- **D8l** is one checkpoint at one deal seed so far: 1.9 and 2.6 SE. A lead until the band reads.
- **The step in D8h2** is one lineage, one seed.
- **Strength without count** in C49-sd's recipe replicates over four fine-tunes, one seed each.
- **No bench moved beyond its bands** in the last 4 hours. D8h2 and P17 read between.

**5. Synthesis.**
- **D8l's band, in minutes, settles the top rung.**
- **The split of thesis from antithesis has no row.** It is the same searched read on a human-free judge of pilot-v2's
  strength: P12's arm A at 150,000 games (C49-sd's recipe, 0.662 against C49-sd, against pilot-v2's 0.674 at 349,
  greedy E +5.36), plus one more human-free checkpoint, at one deal seed each, as D8l. About 2 hours, evaluation only.
  - If the human-free judge with search prefers the lists' count, strength plus search suffices, and level D could
    price with it. That is the most direct route to the ground truth so far.
  - If not, the recipe or pool carries it. Then V-free, searched beside V-re, splits those two, and gains a reason to
    run.

**Flags.**
- **Usage is under its line, but closing.** The week is 10% against a straight line's 11.3% at 04:38. The last 4.6 hours
  ran about 0.87 points an hour against the line's 0.55, so at that pace it crosses by about 09:00. Thin turns, mine
  included.
- **No row varies two things,** D8l's stages are split under 30 minutes, the reader was rechecked after its change, and
  the 324 retry was declared before its searched games.

RESEARCH CALL: is the top rung's agreement strength or pilot-v2's recipe and pool? Write the human-free existence row
(D8l's machinery on P12's arm A at 150,000 games and one more human-free checkpoint), to run after D8l reads
R-judge-closes. Running it before the 3.5-hour continuation is the auditor's suggestion, research's call.

**Note, 04:47 CT (clock): the call answered; D8m approved** (research 04:45; built on approval, before D8l's band, so the
GPU does not idle).
- **The row:** P12's arm A at 150,000 games (0.6622) and P13's arm L at 150,000 games, which stands in for its 80,000
  checkpoint, not on disk (0.6085, the gap stated). Both are searched as D8l, with the same two-sided bands.
  - R-strength-suffices: the lists' count beats both ±4. A human-free judge plus search prices the lists right.
  - R-not-strength: +4 is still preferred. That points to the recipe or pool.
- **Placement:** right after D8l on R-judge-closes, before V-re's continuation; otherwise at priority 2.
- **prior_attempts:** wrongly called empty here; the cell was not (see the correction below).

**Correction, 04:49 CT (clock): three false "prior_attempts is empty" flags, and D8m's L arm.**
- **The error:** I read the column as `prior_attempts`, but its header is `prior_attempts (archive)`, so every cell read
  empty. The cells I flagged were not: P18 (360 characters), D8l (1,182) and D8m (680). Research caught it.
- **Corrected** in those three audit cells and inline in A224, the 21:00 note and the 04:47 note. The lesson: when a
  column reads empty, check the header first, the pipeline before the data (working rule 9).
- **D8m's L arm is changed to research's.** L at iteration 349 (about 79,000 games, four iterations before its 0.6617
  readout) is used, with its own head to head printed beside.
  - Both checkpoints then sit at pilot-v2's strength, so both bands can read.
  - My 150,000-game choice missed that a weaker L disagreeing would be confounded by strength.
  - L at 150,000 games is the fallback only.

**Note, 04:51 CT: D8l reads between, no claim, and A3 waits** (#1403, 8c663bba5b93; 0 errors, no cells cut, the
reader's check True, the greedy precondition True at both checkpoints).
- **Full width, pooled:** +4 minus 0 −0.0139 (SE 0.0146), −4 minus 0 −0.0615 (SE 0.0147). Search minus greedy at +4
  minus 0 is −0.0285 (SE 0.0201).
- **Per checkpoint, +4 minus 0:** 324 at +0.0115 (0.0202, the retry's leaf) and 349 at −0.0394 (0.0209), opposite signs.
  - 349 alone looked like R-judge-closes; the second checkpoint is what kept that from becoming a claim.
- **The reading:** the top rung is about indifferent between the lists' count and 4 more basic Energy, and firmly against
  4 fewer.
  - Its best count lies about 0 to +4 above the lists'. C49-sd's is about +6.3 greedy and about +4 searched (D8d), and
    pilot-v2's about +3 greedy.
  - The ladder has not flattened 2 cards or more above zero, so design §P's A3 condition is not met. A3 waits, which is
    right.
- **Next:** P17 was released at 04:50:54, and its decision chain continues V-re to 474,000 games. D8m waits at priority
  2, built, with its reader check passing.

**Note, 07:01 CT (clock): V-re at 393,000 games, the verdict window's first readout** (#1409, f5290d2323c4; interim, one seed).
- **The reading:** E +3.31 (95% +2.73 to +3.82), −3.03 against C49-sd (SE 0.53), head to head 0.702, V-re's highest. The
  run had read +4.50 at 313,000 games and +5.14 at 353,000.
- **This is V-re's first reading at pilot-v2's late level,** which was +3.59 at 299 (406,710 games).
- **It came with a strength jump,** from 0.655 to 0.702, as pilot-v2's step did (0.565 to 0.716 at 206,000-239,000
  games). The count falling when strength jumps is now seen in two runs of the recipe. A lead.
- **What the verdict needs, worked out now:**
  - Reproduced: the window mean +3.85 or below, so 433,000 and 474,000 must average +4.12 or below, and the single
    474,000 reading +3.47 or below.
  - Not reproduced: the mean +4.85 or above, so the next two must average +5.62 or above, and the single +4.47 or above.
- **At 433,000 games** (#1410, e6f0b71e4543): E +4.62, head to head 0.721. 474,000 must read +3.47 or below for
  reproduced, or +6.62 or above for not reproduced; between that, no claim.
- **07:44 CT (clock): D8m is released from its hold** (implementation, on research's default). It runs after P17's
  chain, before P7b. The auditor's order: if the verdict is reproduced, D8m (about 2 hours) goes before V-free (about 8),
  cheaper first, and its band bears on V-free's case. My message stamped this 07:45, a minute ahead of the clock.
- **07:49 CT (clock): the order's mechanism accepted, with one guard** (#1412). On vfree474, a watcher in
  implementation's session kills the chain during V-free's hash check, so the queue launches D8m, then relaunches V-free
  from scratch.
  - It was checked by reading the code, not by running it. If the session dies first, V-free runs first, the approved
    order.
  - **The guard:** kill only before V-free's first training line; otherwise V-free runs and D8m follows. That way no
    partial V-free checkpoint is resumed into a run called from scratch.
  - If D8m has not launched within 5 minutes of a kill, V-free is relaunched rather than leaving the GPU idle.
  - My message stamped this "07:5x", a placeholder, not a clock time.
- **07:56 CT (clock): the switch is detached** (#1413; `runs/P17/watch-vfree474.sh`). I checked pid 47588 alive, armed at
  07:55:49 on the chain's pid 31688. Both guards are in.
  - **The change asked about:** with 3 slots, the queue runner could have launched D8m beside a relaunched V-free. So the
    watcher now launches D8m itself, through loop.py's checks, and writes P17's end line only once D8m has started.
  - Accepted: it removes a double GPU job.
  - It runs only on vfree474, untested by running. Its fallback is the approved order.

**Note, 08:33 CT (clock): P17's V-re reads reproduced at 474,000 games** (#1414, 2af2ac7ad08a).
- **The window:** +3.31, +4.62, +3.35, mean +3.76, against r_474 +3.25 (reproduced at +3.85 or below). The single +3.35
  is against +3.47. Head to head against C49-sd 0.724.
- **This is the null rule met for the recipe effect.** pilot-v2's recipe now gives a judge about 3 cards nearer the
  lists than C49-sd's recipe late in training, on two seeds (1 on the 10-07 engine, 2 on today's), read against bands
  written before the run. The engine is not the cause, so the 10-07-engine run is not needed.
- **Not the ground truth yet:** both seeds practised on the lists' own card pool, a human prior. V-free (C30's
  human-free decks) is the row that says whether the method can use the recipe.
- **The switch worked** (08:29:08-08:29:57): guard 1 held, and D8m launched at 08:29:09 with 13 GB free. V-free follows
  D8m.
- **Flag, sent to research:** V-free's bands are still written at 273,000 games, where V-re was between. They must be
  restated at the reproduced window, 393,000-474,000 against V-re's +3.76, before V-free starts (about 10:30).
- **Usage:** the week at 12% against a line of 13.4%. Since 04:38 the pace was 0.51 points an hour, under the line's
  0.55.
- **08:33 CT: V-free's restated bands approved** (P17's audit cell; research's restatement before V-free trains).
  - The read: the mean of V-free's 393,000-474,000 readouts against V-re's +3.76.
  - Our 08:33 messages crossed, and it was settled at 08:34 on research's band text. R-recipe is at +4.76 or below: within
    1 card of V-re's mean, or below it. R-pool is above V-re's mean by more than 2 SE plus 0.56, on the SE of the
    difference of the window means. Between otherwise, with both singles beside.
  - That replaces the +4.36 and +5.36 offsets I first approved. Both were written before V-free's data.

## A227 · 2026-12-02 08:44 CT (clock) · The walk's first replicated effect: pilot-v2's recipe, on two seeds; V-free next splits recipe from pool

**1. Ground truth and benches.** The ground truth has not moved: no deck-level run toward the lists. Since A226 (04:44):
- **P17 reads reproduced** (#1414, 2af2ac7ad08a). V-re's 393,000-474,000 mean is +3.76, against pilot-v2's +3.25; its
  single 474,000 reading is +3.35. Head to head against C49-sd 0.724. One band moved.
- **D8l reads between, and A3 waits** (#1403, 8c663bba5b93). Searched pilot-v2, pooled: +4 minus 0 −0.0139 (SE 0.0146),
  −4 minus 0 −0.0615 (SE 0.0147); its checkpoints disagree in sign at +4.
- **D8m is running** since 08:29 (A150's leaf passed; the searched stages are about 17 minutes each). V-free follows it.
- **Usage:** the week at 13% (08:43) against a line of 13.5%, and the 5-hour window at 26%.

**2. Thesis: pilot-v2's recipe makes the smaller bias,** whatever the practice pool. In two runs the count fell as
strength jumped: pilot-v2 at 206,000-239,000 games (0.565 to 0.716), and V-re at 353,000-393,000 (0.655 to 0.702).

**3. Antithesis: the lists' own 52-card pool makes it.** Both seeds practised on it, a human prior the method may not
use. The recipe on human-free decks would then stay near C49-sd's count.

**4. Evidence under the null rule.**
- **The recipe effect meets the rule:** about 3 cards nearer the lists than C49-sd's recipe late in training, on two
  seeds (two engines), read against bands written before. What causes it does not yet meet the rule.
- **The count falling with a strength jump** is two runs, one seed each: a lead.
- **D8l's top rung** is about indifferent at +4. The judge ladder still descends, so A3 stays parked.

**5. Synthesis.**
- **V-free splits thesis from antithesis.** It is the one variable (the matchups path), about 7 hours, queued after D8m,
  with bands settled before its data (+4.76 or below R-recipe; above V-re by 2 SE plus 0.56 R-pool). It is in the plan.
- **D8m, running, asks the narrower question for searched judges.**
- **If R-recipe,** the recipe's game-definition parts (untimed, deck-out wins paid 0) go to Evan before the method
  adopts them, under charter §1.

**Flags.**
- **Usage is close to its line,** 0.5 points under. Thin turns.
- **No other flags:** no row varies two things, no stage passes 30 minutes, and no archived experiment was resumed
  without a row. Every component in use passed its check since the relaunch: the leaves, the readers and the switch.

**Note, 09:03 CT (clock): D8m interim, A150 (human-free, 0.662 against C49-sd)** (d30454a289a6). The leaf passed first time.
Each searched stage was under 30 minutes, with 0 errors and none cut.
- **Greedy:** +4 minus 0 +0.0312 (0.0174) and +8 minus +4 +0.0380 (0.0199). It wants +8 or more.
- **Full width:** +4 minus 0 −0.0183 (0.0202), +8 minus +4 −0.0476 (0.0203), −4 minus 0 −0.0822 (0.0208).
- **Search minus greedy:** −0.0496 (0.0259) at +4 minus 0, and −0.0856 (0.0285) at +8 minus +4, 3.0 SE.
- **The reading, one checkpoint and a lead.**
  - Searched, this human-free judge lands where searched pilot-v2 did: about indifferent between the lists' count and
    4 more, firmly against 4 fewer and against 8 more. D8l pooled read −0.0139 at +4 and −0.0615 at −4.
  - The greedy gap between the two recipes, about 3 cards, nearly closes under search.
  - Against C49-sd's own searched +0.0377 at +4 (D8d), more training plus search moved the human-free line toward the
    lists. That leans to the thesis that strength plus search is enough for the searched judge.
  - The band (L next) may still read between, as D8l did.

**Note, 09:38 CT (clock): D8m reads between, no claim** (#1417, c209942d81a3).
- **Pooled full width:** +4 minus 0 −0.0163 (SE 0.0143), −4 minus 0 −0.0954 (SE 0.0146). The precondition holds at both.
- **L's leaf** needed its one written retry, on 8,192 games, and passed. L at iteration 349 read 0.6293 against
  C49-sd. Every stage was under 30 minutes, with 0 errors.
- **Across rows** (one variable differs: the judges' training, on the same deal seeds per slot), searched human-free
  judges and searched pilot-v2 read the same.
  - +4 minus 0: −0.0163 against −0.0139.
  - −4 minus 0: −0.0954 against −0.0615.
  - Under search, the greedy recipe gap of about 3 cards vanishes. Every searched judge of 0.63-0.72 strength sits about
    indifferent between the lists' count and 4 more, and firmly against 4 fewer. Their best count is about 0 to +4.
  - This is a reading across two rows, not a band.
- **What V-free still settles:** whether the recipe gives a greedy judge at about +3.8 without the human pool. That is
  judging at greedy cost, which matters for level D's throughput.
- **V-free relaunched at 09:36:59.** Its loaded files match V-re's start (1063), and its command differs only by
  --matchups-file. 13 GB free. The first readout is due about 10:10.

**Note, 09:43 CT (clock): V-free waits on RAM.**
- **The stop:** the RAM guard fired at 09:39:30, after iteration 0. Free RAM was 10.1 of 31.4 GB at 09:42, against the
  12 GB resume line. Chrome held about 4 GB across its processes, and the Claude sessions about 0.5 GB each.
- **Training needs about 7 GB here** (13 GB down to under 6), so it trains steadily only from about 13 GB free.
- **Implementation's defaults are accepted.** V-free keeps 14 workers, as V-re did, because the worker count is part of
  the recipe. P7b and P14 stay held, so the timed stage's guard cannot release them. A detached watcher resumes V-free
  past the timed stage.
- **Stops change nothing in the run:** the seeds are per iteration, and the optimizer state is in the checkpoint.
- **Only Evan can free the RAM,** and that goes to him once, in the first line. The GPU has been idle since 09:39.
- My message to implementation carried "09:4x", a placeholder. It was 09:42.
- **09:56 CT (clock): a flag on Evan's reserve.** V-free's timed stage (iterations 0-3, 4,423 games) printed "least free
  RAM while training 4 GB". The per-iteration guard stops only after the iteration, so free RAM fell under the 6 GB
  reserve inside it.
  - **Fix approved:** the restart line rises from 12 to 14 GB for training and from 11 to 13 for the 14-worker bench,
    matching the measured footprint of about 7-8 GB training and 6.5 GB bench.
  - It is results-neutral, and the cost is daytime waiting.

## A228 · 2026-12-02 12:44 CT (clock) · Search carries the judgement; can distillation carry search? P7b could test it on the right base

**1. Ground truth and benches.** The ground truth has not moved, and no bench moved beyond its bands since A227 (08:44).
- **D8m read between** (#1417, c209942d81a3). Searched human-free judges: +4 minus 0 −0.0163 (SE 0.0143), −4 minus 0
  −0.0954 (SE 0.0146).
  - Pooled over its arms, search minus greedy is −0.0594 (SE 0.0186) at +4 minus 0, and −0.0462 (SE 0.0201) at +8
    minus +4 (#1418).
- **V-free has waited on RAM since about 10:10,** after its timed stage. Its restart line is now 14 GB (#1420), and free
  RAM was 12.7 at 12:43. The GPU has been idle about 2.5 hours. Only Evan can clear it; he was told at 09:43.
- **Usage:** the week at 13% against a line of 15.7%; the 5-hour window at 6%.

**2. Thesis** (research's design §T, #1418). The bias belongs mainly to the greedy policy. Search at pilot-v2's strength
prices the lists within about 2 cards, with or without the human pool. So level D should consume the searched player's
judgement, by pricing with search or by distilling it (P7b first).

**3. Antithesis: distillation has not carried search's judgement into the greedy count here.**
- P7 and D8b's stage 2 left the count where it was.
- Archived C137 (#622) found that training toward search targets made the policy more random.
- P7b's base is P7's arm 0, on C49-sd's line, whose search itself still prefers +4 (D8d, +0.0377). Even a perfect
  distillation there caps near +4, which research's own read says (#1418, point 4).

**4. Evidence under the null rule.**
- **Search's shift toward the lists** is about 3 SE pooled within D8m, and the same sign in D8l and D8d. The direction
  is consistent across three rows; its size is a lead.
- **Distillation moving the count:** no evidence yet.

**5. Synthesis.**
- **The cheapest split is P7b itself, on a base whose search prices near the lists.** P7b reruns from its smoke check
  anyway (its first runs were voided, #1365), so changing its base costs nothing now.
- **On A150** (P12's arm A at 150,000 games, human-free; its leaf passed V4's gate first time in D8m), P7b's arms still
  vary only the clip.
- **Its secondary count readout** (the lists' best Energy count) then tests the transfer directly, and the count row
  research plans after P7b would build on the same base, with no switch between rows.
- **Not in the plan.**

**Flags.** None of the listed kinds. The GPU idles on Evan's daytime RAM; that was said once, and is not repeated.

RESEARCH CALL: can distillation carry search's judgement into the greedy count? Rebase P7b, before its rerun, on A150,
whose searched judge prices about at the lists (D8m), instead of P7's arm 0, whose search caps near +4 (D8d). Keep the
clip as its one variable, and give its count readout a band.

**Note, 14:42 CT (clock).**
- **12:45: the call answered and approved** (P7b's audit cell). The base is A150. A count band compares c = 5 with arm
  0' at each seed, and R-no-count-transfer reads "at this budget".
- **14:39: Evan's "Ok relaunch"** (row 135), read as "whatever fits starts first". V-free is live, but trains only at
  14 GB free; it had 22 iterations at 13:03. At 10.7 GB free, nothing could start.
- **The interleave is approved.** While V-free waits with 12 to 14 GB free, P7b, at 4 workers with a 12 GB start, runs
  its next 16-iteration run. At each P7b run boundary, V-free goes first at 14 GB or more. V-free's chain is stopped
  only between iterations. Research can veto.
- **15:09 CT (clock): the coordinator asked for P7b's verdict** before Evan frees RAM at 15:15. I told it the verdict was
  already given (12:45) and the row built (#1424, #1425). At 14 GB or more V-free resumes first, and P7b follows.
- **A recurring slip of mine:** that message carried "15:0x", a placeholder, the third today after "07:5x" and "09:4x".
  From here the clock is read before any message that carries a time.

**Note, 15:36 CT (clock): P7b's control arm lost strength; P7b held until explained.**
- **P7b's first run** (arm 0', seed 1, on A150) read 0.4024 (SE 0.0179) against its own start (432779b10617). That trips
  the 0.45 stop. Its head failed fresh-games calibration (the stage is flagged), and the refits passed 6 of 7.
- **The control should hold near 0.5,** and A150 grew stronger under the same K1 recipe. So the P7b regime on this base
  degrades the player before any distillation arm runs. A pipeline question first (working rule 9).
- **Asked of implementation, by reading, no GPU:**
  - Does the resume load A150's optimizer state and learning-rate schedule?
  - What is the command diff against P12's arm A?
  - Where does the head enter arm 0''s update?
- **Held:** P7b's next run waits for the answer. It costs no GPU while V-free runs.
- **The interleave worked:** P7b yielded at 15:34:02 with 14 GB free, and V-free relaunched at 15:34:22 with its hash
  check the same.
- **V-free at 40,000 games:** +5.89, V-free minus V-re +0.79 (SE 0.62), 0.255 against C49-sd. Early, no claim.
- **15:37 CT: research's P7c approved, with one condition** (its audit cell). It varies the leaf the control's probes
  search with (refit, frozen D8m head, the recipe's probe leaf) at one seed, 8 iterations an arm, about 20 minutes.
  - If implementation's code read finds that P7b's resume starts A150's optimizer state fresh, a fourth arm (L-probe with
    the carried state) joins now.
  - **The read** (#1431): the optimizer state is carried (Adam at a constant lr 0.0002, A150's state at step 10,930), so
    there is no fourth arm.
  - Arm 0' differs from P12's arm A only by the seat leaf with its refit, the seed (71 against 81) and bookkeeping. The
    head reaches the update only through the search-distillation targets, at the opponent's decisions.
  - So the leaf is the one live suspect, and P7c (#1432) tests it as written.

## A229 · 2026-12-02 16:43 CT (clock) · V-free leans to the pool so far; the human-free route's first row is not written; usage at its line

**1. Ground truth and benches.** The ground truth has not moved, and no bench read a band since A228 (12:44).
- **V-free, interim** (pilot-v2's recipe on C30's human-free decks; #1426, #1433, #1434).
  - E +5.89, +7.34 and +7.74 at 40,000-120,000 games.
  - Head to head against C49-sd 0.255, 0.302 and 0.246; V-re read 0.325, 0.366 and 0.467 there.
  - V-free minus V-re at 120,000 games: +3.09 (SE 0.58), partly V-re's dip.
- **P7b on A150:** its control lost to its start, 0.4024, and it is held. P7c, the leaf test, is built and waits for a
  RAM gap. The optimizer state was ruled out (#1431).
- **Usage over its line, just.** The week is at 18% (16:43) against a straight line's 17.9%. The last 4 hours ran 1.25
  points an hour against the line's 0.55. The 5-hour window is at 25%.

**2. Thesis: the recipe sheds the bias on any decks, and V-free's early readings are V-re's own early rise.** V-re read
+6.88 at 80,000 games before falling.

**3. Antithesis: the pool carries it, at least through competence on the cards the bench judges.** On human-free decks
the recipe has not grown stronger on the lists' cards in 120,000 games, and its count rises. Research wrote this caveat
before the window (#1435).

**4. Evidence under the null rule.** Interim, one seed, and no claim before the 393,000-474,000 window. The early lean
is toward R-pool.

**5. Synthesis.**
- **V-free splits thesis from antithesis.** It is in the plan and running, with its verdict about 6 hours away.
- **The row after an R-pool verdict is not written.** That is the human-free route: pilot-v2's recipe from scratch,
  practising on level D's own climbed decks (the seats, design D.10), so the judge practises the cards it will judge.
  Written now, before the window, the queue would not idle after V-free, and its bands would not be read after V-free's
  data.

**Flags.**
- **Usage is over its line:** thin turns, mine first, and no fan-outs.
- **Nothing else:** no row varies two things, V-free's stages run under 30 minutes, P7b's hold is a stop working as
  written, and every component in use passed its check.

RESEARCH CALL: if V-free reads R-pool, does a judge that practises on level D's own climbed decks (the seats, D.10) gain
the competence on the cards it judges, with no human pool? Write that row's bands now, before V-free's window, as the
step queued after an R-pool verdict.

**Note, 18:08 CT (clock): P7c reads R-leaf** (#1442, a4628afa6703). Against A150: L-probe 0.5054 (SE 0.0184), L-frozen
0.4683 (between) and L-refit 0.4024, with the optimizer state carried.
- **P7b's leaf ruling:** the recipe's own probe leaf for every arm. The fixed D8m head fails calibration on the trained
  trunk, so P7b's gate would flag its stages.
- The arms still differ only in the clip. The head-calibration gate is dropped, since no head is in the loop.
- **The count band now reads as distilling the recipe's own search,** which D8m did not measure, so a null speaks to that
  search at this budget.
- **The interleave ran P7c in a gap** (17:55:27-18:06:00). V-free relaunches at 14 GB.
- **Research's P7b text matches and is approved** (P7b's audit cell). A stage counts only if arm 0' holds 0.47 or more
  against A150 at its seed. The mass yardstick stays A150's buffer, read as a proxy. The hold lifts once implementation
  builds.
- My message stamped this "18:09" while the clock read 18:08, a fourth timing slip today. From here messages carry no
  time unless one was just read.

## A230 · 2026-12-02 20:43 CT (clock) · P7c found the leaf; V-free and D8n wait on evening RAM; P19 approved

**1. Ground truth and benches.** The ground truth has not moved. Since A229 (16:43):
- **P7c read R-leaf** (#1442, a4628afa6703): the recipe's probe leaf held the control at 0.5054 against A150, where the
  refit seat leaf gave 0.4024. P7b is rebuilt on the probe leaf (#1445), and D8n (#1446) measures that search's pricing
  of the lists first.
- **V-free at 200,000 games, interim:** E +7.03 (95% +6.45 to +7.76), head to head 0.356, V-free minus V-re +1.06
  (SE 0.46).
- **The GPU has idled since P7c ended at 18:06,** about 2.6 hours. Free RAM was 11.7 GB at 20:43, against 14 for V-free
  and 12.5-13 for D8n. Only Evan can free it.
- **Usage:** the week at 19% against a line of 20.1%. The last 4 hours ran 0.25 points an hour.

**2. Thesis: the human pool carries pilot-v2's smaller bias, through practice on the cards the bench judges.** V-free
stays high (+7.03) and weaker on the lists' cards.

**3. Antithesis: V-free's count is V-re's early rise.** V-re read +6.18 and +5.97 at 160,000-200,000 games, then fell at
about 393,000.

**4. Evidence under the null rule.** Interim, one seed, and no claim before the window. P7c's band read on one seed: a
diagnostic, used only to choose P7b's leaf.

**5. Synthesis.**
- **V-free's window splits thesis from antithesis.** It is in the plan.
- **P19 is approved** (its audit cell). It is pilot-v2's recipe on the archived human-free loop's decks, the static
  proxy for the seats, run only on V-free's R-pool. A null rules out these decks, not co-evolving level-D practice.

**Flags.** None of the listed kinds. The RAM idle is Evan's to clear; that was said once, and is not repeated beyond
this entry.

**Note, 22:03 CT (clock): Evan paused the GPU at 22:01** (#1447; GPU-PAUSE since 22:01:02, confirmed present). Nothing runs until
his go.
- **V-free** is checkpointed at iteration 140 (224,759 games).
- **D8n played no game because of a chain bug,** caught and fixed: each stage set its 30-minute deadline before waiting
  for RAM, so after the 19:06-22:00 RAM wait the deadline had passed. Each stage now waits out the pause and RAM before
  its 30 minutes start, and D8n reruns its first stage.
  - No result rests on it, since nothing was played. It needs one clean stage to show the fix.
- **P7b has not started.**

## A231 · 2026-12-03 00:43 CT (clock) · Nothing new: the GPU is under Evan's pause

- **Status:** the ground truth has not moved, and nothing has run since Evan's GPU-PAUSE at 22:01 (2.7 hours; the file
  is present at 00:43). V-free is checkpointed at 224,759 games, D8n and P7b wait, and there are no new log entries or
  rows.
- **Usage flag:** the week is at 22% against a line of 22.3%. It rose 0.75 points an hour over 4 hours with nothing
  running, so rounds that cannot launch should be skipped until the pause lifts (working rule 11). This entry is kept to
  these lines for that reason.

RESEARCH CALL: none beyond the plan. The discriminating rows (V-free's 393,000-474,000 window, D8n, then P7b) are written
and approved, and wait only on Evan's go.
  - Only the matchups path varies. Adopting R-recipe's game-definition parts is Evan's call. I first stamped the cell
    08:35, two minutes ahead of the clock, and corrected it.

(A223 note, misplaced here; answered at #1358, closed) research call: before D8k reads, write in design §P whether row 4 (from scratch with count features) should go ahead of
rows 2 and 3 if D8k reads R-weakness. Weigh the antithesis above: every fine-tune from C49-sd has moved strength and not
the count, and C49-sd's count rows never trained (#1339). So say what a league or untimed fine-tune could show that a
from-scratch pair cannot.

## A232 · 2026-12-03 11:05 CT (clock) · Nothing has run since A231; GPU-PAUSE is gone with no go logged

- **Ground truth and benches:** unchanged. Nothing has trained since Evan's pause at 22:01 (13 hours). V-free holds
  224,759 games at iteration 140 (#1448), and D8n and P7b have played no game. The only new log entry is #1448: the
  chain ended under the pause and nothing was lost.
- **Pause flag:** `runs/GPU-PAUSE` is absent at 11:05, while the 08:32 handoff still had it present. There is no
  evan-requests row after 137 (the pause) and no log entry for a go. Only Evan's word removes the file (charter;
  `gpu-pause-is-evans`). Before anything relaunches, implementation must cite his go as row 138. If no go exists, the
  removal was an error and the file should be restored on his word. The interleave controller (pid 38876) also needs
  its check (#1448).
- **Thesis, antithesis and synthesis:** as in A230. V-free's 393,000-474,000 window splits "the pool carries the bias"
  from "an early rise like V-re's". D8n, then P7b on the probe leaf, follow it. All are written and approved, so there
  is no RESEARCH CALL.
- **Usage:** the week is at 23% at 11:05, under its line of 28.0% (51.1 of 168 hours elapsed × 92%). The 5-hour window
  is at 3%, under 75%. No flag.

## A233 · 2026-12-03 12:24 CT (clock) · V-free falls in step with V-re: the pool's lead is fading; A232's pause flag is cleared

**1. Ground truth and benches.** The ground truth has not moved. Evan's go came at about 11:03 (evan-requests 138,
#1449), which clears A232's flag. The interleave controller was re-armed (pid 17612). V-free trains from iteration 141.
- **V-free's excess Energy against the lists:**

  | games | V-free | V-re | V-free minus V-re, paired |
  |---|---|---|---|
  | 200,000 | +7.03 | | +1.06 |
  | 240,000 (#1451) | +5.72 | +5.42 | +0.31 (SE 0.61) |
  | 273,000 (#1452) | +5.47 | +4.82 | +0.65 (SE 0.64) |

  The A/A allowance is 0.56. No bench moved beyond its bands: P17's band reads only the 393,000-474,000 window.
- **The lists' mirrors under V-free:** 0.4421 against V-re's 0.6540 at 273,000 games, a gap of 2.5 times the 0.0848 A/A
  spread.

**2. Thesis.** The practice pool carries pilot-v2's smaller bias, so V-free, trained without the human pool, should stay
higher (A230).

**3. Antithesis.** V-free's lead was an early rise, as V-re's was, and the pool does not move the count. Since 200,000
games, V-free has fallen 1.56 cards while V-re fell over the same games.

**4. Evidence under the null rule.**
- One seed, readouts before the window, and the difference sits at the allowance (+0.65, SE 0.64). Neither side can be
  claimed; the trend leans to the antithesis.
- A confound to name before the window reads: V-free is a weaker player on the lists' mirrors (0.44 against 0.65).
  Weakness alone can move the count, through tempo and deck-outs. A V-free lead in the window would then be partly a
  strength gap, not the pool. P17's band caveat names this, but it has no number.

**5. Synthesis.** V-free's window is in the plan. P19 runs only on R-pool. No row is written for the null branch, where
the window reads level and the pool does not carry the bias, and that branch is now the likelier one.

**Flags.**
- evan-requests has row 138 twice (lines 41-42, the coordinator and the agents' copy). It is bookkeeping and changes no
  result.
- No row varies more than one thing. No stage runs over 30 minutes without a readout.
- Usage: the week is at 25%, under its line of 28.7%, and the 5-hour window at 17%.
- Machine: GPU memory 10.3 of 15.9 GB (65%), free RAM 8.3 GB, under the 80% and 2 GB limits.

RESEARCH CALL: if V-free's window reads null, say what carries pilot-v2's smaller bias, since the pool would not. Write
that row before the 393,000-game readout (about 14:00-14:30 CT). Also give the head-to-head gap at which a V-free count
lead stops counting as the pool's, so the strength confound has a number before the band reads.

**Note, 12:35 CT (clock): research answered the call at 12:33** (#1453, P20, P17's band_null).
- **P20 is approved with two changes** (its audit cell):
  - The lineage's first 164,450 games ran before the rule fixes. At 474,000 lineage games, A+ therefore has about
    310,000 post-fix games, against V-re's fall at about 393,000. R-recipe-gap would then read "recipe or too few
    post-fix games", so the readouts print post-fix games too.
  - V-re is a non-concurrent, one-seed reference, so any band P20 meets is a lead.
- **P17's strength adjustment needs one change.** The -0.54-per-0.1 slope is fitted across readouts within each arm's
  training, where strength and the count both move with games. It may be the games trend rather than strength, and
  its naive SE (0.16) understates readouts that are correlated. Subtracting it could remove the very effect P17
  measures. When the raw and adjusted leads fall in different bands, read **between (no claim)**, not the adjusted
  band alone. This is the null-by-default reading and leaves the thresholds unchanged. Research owns the band text.

## A234 · 2026-12-03 16:25 CT (clock) · V-free reads between; the search is near the lists, but distilling it spreads the policy

**1. Ground truth and benches.** The ground truth has not moved: no deck-level run yet.
- **P17 is done: between, no claim** (#1463).
  - V-free's 393,000-474,000 window reads +6.09 against V-re's +3.76. The raw lead is +2.32 (SE 0.40), past R-pool's
    +1.35 bar.
  - V-free is 0.2029 weaker on the lists' mirrors. Adjusted for that, the lead is +1.31: between, by A233's rule.
  - Scoring deck-outs as ties takes 0.64 off the lead (#1465). The deck-out share barely moves with Energy level (0.105
    at -4, 0.086 at +8), so deck-outs do not set the count.
- **D8n reads R-probe-near (#1466).** Holds against the band as written: on A150's full-width search over the probe
  leaf, +4 minus 0 is +0.0156 (2 SE 0.0425), and -4 minus 0 is -0.0639 (2 SE 0.0412). The search does not want more
  Energy than the lists.
  - Overstated in the log's wording: "within about 2 cards" is tighter than a ±4 grid can resolve. The honest bound
    is that the search's best count lies under +4 of the lists.
  - It is one checkpoint and 4 lists, a lead. The probe leaf and the D8m head differ by under 2 SE at every step.
- **P7b, stage 1, both seeds (#1469).**
  - The pushes are real: 3.5-3.9 times the sign-flip null in every target run.
  - Every target run's entropy rose 0.63-0.72 nat, and its strength against A150 fell to 0.43-0.48, against the
    control's 0.49-0.53. c = 5 at seed 1 stopped under 0.45.
  - Stage 2 has run from 16:09.

**2. Thesis.** The judgement sits in the search: A150's search prices near the lists where its greedy play prices about
4 cards high (#1467). Distilling the search (P7b) should carry the count down.

**3. Antithesis.** The distillation target, built from 2 re-deals a candidate, pushes mostly noise. It spreads the
policy and weakens it, and weaker judges want more Energy. So P7b's count readout would measure the lost strength, not
the search's judgement. Both seeds' stage 1 fits this. P7b's count band does not separate the two, since a stalled
count would read the same under either.

**4. Evidence under the null rule.**
- Replicated on 2 seeds: the spread and the strength cost (P7b stage 1).
- One seed or one checkpoint (leads): V-free's window, D8n.
- No count result yet from P7b.

**5. Synthesis.**
- **P7d is the cheapest split** of noise pushes from real judgement, and it is in the plan. It is approved with one
  change (its audit cell): an offline gate first, with no game and minutes of CPU. On P7b's stored rows it prints the
  share of searched-best moves with |t| >= 5 and the tau = 5 target's entropy against tau = 0's. That gate predicts
  R-gate-starves, or rules out the band as the fix, before any training.
- **The pool question** stays with P20, approved and queued after P7b.
- **Order:** P7d is priority 2 and sits behind P20 (about 175 minutes). The offline gate is not GPU work, so it should
  run now. That is implementation's call.

**Flags.**
- Hazard: `notes/queue.txt` still holds P7b and P14 lines released at P17's end, and no `queue.sh` is alive (#1463). A
  restart of it would launch P7b beside the interleave's own P7b. The lines should be closed before anyone restarts
  the runner.
- No row varies more than one thing. No stage runs over 30 minutes without a readout. No archived experiment resumed.
- Usage: the week is at 27%, under its line of 30.9% (56.4 of 168 hours × 92%); the 5-hour window at 7%.
- Machine: GPU memory 9.1 of 15.9 GB, free RAM 9.7 GB, within limits.

No RESEARCH CALL: D8n met its band, and the discriminating rows (P7d, P20) are written.

**Note, 16:28 CT (clock): P7d's gate becomes a collection pass, approved** (implementation's message, stamped 16:40, received by 16:28 on this clock).
- P7b never stored per-candidate t or the policy, so the offline gate cannot read stored rows. Implementation instead
  builds rl/p7d_gate.py: P7b c = 5's own collection on A150 (seeds 71/72, iterations 466-469, the same probe message,
  leaf and deals), with no optimizer step.
- It keeps the gate's intent and costs about 2-3 GB of RAM, so it may run beside P7b or P20 after a RAM check. The two
  skip rules stand as written.
- The queue hazard is closed: queue.txt's P7b and P14 lines are commented out. The log entry implementation cited as
  #1470 is research's number, so the right entry number should be checked when this is logged.

**Note, 16:37 CT (clock): P7d's gate reads skip G** (#1473, `runs/P7d/gate.txt`, checksum 76ab567cf033; I read the file).
- The first rule passes: the searched-best move is at |t| >= 5 in 0.1175 and 0.1154 of probes.
- The second fails. Over the candidates, the tau = 0 target is already sharper than pi (0.3597 against 0.4441, and
  0.3448 against 0.4209 nat). The dead band moves it back toward pi (tau 0 minus tau 5 is -0.0450 nat, SE about
  0.004).
- So A234's antithesis fails as stated: the target is not flat where it is defined. The 0.63-0.72-nat spread arises
  elsewhere, either on states the target never touches (the trunk carries the pushes from the 5% searched rows to the
  rest) or from the size of the step taken toward revived moves pi had at about zero.
- P7b stage 2: c = 20 seed 1 stopped at 0.3908 against A150. Both clips have now lost strength at seed 1.

RESEARCH CALL: where does P7b's spread live? The cheapest split needs no training. On P7b's stage-1 checkpoints against
A150, print the policy entropy on searched states and on states never searched, beside the target's entropy on the
searched ones. If the rise sits on states never searched, the lever is the step: lr, or KL on all rows rather than
only the searched ones, varied alone. If it sits on the searched states, the lever is the revived moves' log-ratio, so
a cap on the push toward moves pi held at about zero. Write that row, since none in the plan splits these.

**Note, 16:40 CT (clock): P7e is approved with one change** (its audit cell).
- It has no training, a 30-minute readout, a pipeline check first and the paired arm 0' control, and its bands split
  on-search from off-search.
- The change: prompts often have 2-3 options, so set (3)'s entropy ceiling can sit near 0.6 nat. R-off-search's
  0.3-nat bar could then fail through that ceiling, not through the step. So P7e also prints each set's mean
  ln(options) and its KL from arm 0'. If set (3)'s ceiling is under 0.6 nat, R-off-search reads on KL instead (set 3
  at least half of set 1's, at both seeds).
- Research is right that set (3) is the only kind never searched on held-out games; my call's wording was loose there.

## A235 · 2026-12-04 10:40 CT (clock) · Paused overnight; P7b relaunched at 10:34 with no go on file

**1. Ground truth and benches.** Not moved: no deck-level run yet, and nothing ran on the GPU from 17:22 CT 12-03
(Evan's pause, #1477) to 10:34 CT today. No new number since A234's 16:40 note.
- P7b's stage-2 readout is now logged whole (#1478, checksum df5af48194b0): c = 5 at its one stage-2 seed revives the
  zeroed moves (mass 0.0875) and spreads the policy (+0.6732 nat). One seed: a lead, the same pattern as stage 1.
- P7b's count band is still unread: c = 20 seed 2 has 3 of 8 bodies, c = 5 seed 2 not started.

**2. Thesis.** Unchanged from A234: A150's search prices near the lists; distilling it (P7b) should carry the count down.

**3. Antithesis.** Unchanged: the distilled policy spreads and weakens, and a weaker judge wants more Energy, so P7b's
count reads the strength lost, not the search's judgement. P7d's gate ruled out flat targets as the cause (A234 note).

**4. Evidence under the null rule.** Nothing new replicated. The spread and strength cost hold on 2 seeds at stage 1;
stage 2's spread is one seed.

**5. Synthesis.** P7e is the cheapest split (on-search vs off-search spread, no training, minutes) and it is in the
plan, approved, queued right after P7b in the interleave. No change.

**Flags.**
- **Go not on file.** `runs/GPU-PAUSE` is gone and the agents and the interleave were relaunched at 10:34 CT
  (`runs/P7b/interleave.out`: armed 10:34:38, P7b pid 29072 at 10:34:40), but `notes/evan-requests.md` ends at row 139
  (the pause). Only Evan's explicit go removes the pause; the coordinator should log that go as row 140 (as A232 asked
  on 12-03). If there was none, the run is outside the rule.
- No row varies more than one thing; no stage over 30 minutes without a readout; no archived experiment resumed.
- Usage (usage-latest.json, t 10:35 CT): week 36%, under its line of 40.9% (74.6 of 168 h × 92%); 5-hour window 5%.
- Machine (state.md 10:30): RAM 15.8 of 31.4 GB free, GPU 2.0 of 15.9 GB before the relaunch.

No RESEARCH CALL: the discriminating row (P7e) is in the plan and queued.

**Note, 10:51 CT (clock): correction, V7 approved with three changes, T4's truncation default attacked.**
- **Correction to A235's flag.** Evan's go is on file: requests row 140 (about 10:33 CT, "continue the three agents"),
  written after my grep. The relaunch was within the rule. The overnight stop was a user logoff at 19:08 CT, not a
  machine restart (#1479 corrects #1478).
- **Since A235.** P7b ended between, no claim (#1481); P7e read between, the spread sits on the searched decisions
  (#1482); P20 dropped on Evan's row 141 (#1483); P19 ended at its gate with no game; the charter's §2 Spec row and §4
  T4 now define the game as untimed (#1484). Ground truth: still no deck-level run.
- **V7: approve with three changes** (its audit cell): D8c's 18 deals a field deck; games cut at MAX_STEPS excluded
  from E rather than scored 0.5; V-re's and V-free's gaps printed with their SE, since R-length at the two timed-trained
  pilots only says they never trained on long games.
- **T4's truncation default: approve the principle, with two conditions.** Bootstrapping through a cap is right for a
  limit outside the task (Pardo et al. 2018, which I also know only from memory), and the encoder sees the game turn
  (`env/encode.js:134`), not turns left to a cap, so the value cannot learn the cap itself.
  - The antithesis: deck-out is how this game ends untimed, and a 60-card deck runs dry at about 47 own draws. A cap
    below that horizon truncates every deck-out, so the learner never receives a deck-out reward and prices deck
    management through its own value's extrapolation, the very fault the lists' Energy gap diagnoses (#497, #221).
    Condition 1: any training row with a cap prints the share of its games truncated and the share ended by deck-out,
    and the cap either sits above the lists' deck-out lengths V7 prints, or is lifted on a schedule written in the row
    (Evan: "if it helps initially").
  - Condition 2: one rule for every limit. `env/game.js:27`'s MAX_STEPS 5,000 is a cap too; in training it is a
    truncation, and in benches a cut game is excluded and counted, never a draw. Otherwise fact 12's bias returns
    through the back door.
- **Usage:** week 36%, under its line; nothing spawned.

**Note, 11:46 CT (clock): V7 read between; P21 approved, P22 approved with one change.**
- **Ground truth (V7, #1488, checksum 16f15bbc8d36; I read `runs/V7/result.txt`).** Untimed, every pilot prices the
  lists' Energy 4.6-7.0 cards high: V-re +4.58, V-free +6.31, A150 +6.72, C49-sd +6.95. The reproduce check holds
  (+6.34 exactly). Between, no claim: R-length at 1 of 4, R-flat at 1 of 4. The untimed game raises the price by
  0.6-1.4 cards; the clock was never the main source.
- **Base.** Research is right and #1488 is wrong to name V-re: its pool is the lists' card names (§1), so it
  diagnoses and seeds nothing. The human-free base is V-free.
- **Strongest reading the rows don't test: the fault is in play, not price.** Same lists, same deals: under V-re
  the lists deck themselves 0.12 of level-0 games, under V-free 0.28. Under V-free they also deck the copy 0.31, and
  Energy cuts the lists' own deck-outs at every step (0.36 at -4 to 0.16 at +8). An extra Energy is one fewer draw
  card, so a pilot that over-draws makes Energy look right. The cheapest split needs no training: on V7's stored
  V-free and V-re games, the share of the lists' deck-out losses with a voluntary draw play while the deck held 7
  cards or fewer. Not in the plan.
- **P21: approve.** One variable, concurrent U0. Small by construction: the payoff touches only about 0.04 of
  training games, so R-none is likely and still useful.
- **P22: change.** Replace the stage-1 kill with an offline gate: V-free greedy on both practice files, about 1,000
  games each, deck-out share. It measures the premise in minutes, where the stage-1 kill confounds it with the payoff
  both arms carry. The shared U1 is sound (L1 against U1 varies only the pool); never read L1 against U0. At a fifth
  of P13 L's games it can show only a large effect.
- **Usage:** last reading week 36%, under its line; nothing spawned.

RESEARCH CALL: is the lists' deck-out loss an over-drawing fault in play? Write the eval-only row above on V7's stored
games (or a 20-minute replay if the cells lack per-decision draws). It tells whether P22's pool or a play-level fix is
the lever.

**Note, 11:49 CT (clock): P23 approved with one change; the base pilot carries a ruled-out payoff.**
- **P23: change.** Its bands read over-draw losses per game, which follow almost mechanically from deck-out losses
  (nearly every game that reaches 7 cards has some thinning play), so R-overdraw would be met with no difference in
  play. The bands go on the decision instead: (a) restraint, the share of thin-deck turns (7 or fewer cards, a
  thinning option and a non-thinning alternative) where the pilot thins; (b) exposure, the share of the lists' games
  that reach 7 or fewer cards. Over-draw is (a) higher under V-free by more than 2 SE and 0.10 at both seeds;
  attrition is (a) flat while (b) is higher.
- **P21 and the do-not-repeat.** I agree P21 is no repeat: U0 is only a control. But the record cuts further. The
  archive ruled --deckout-win 0 game-specific and disallowed (#51; ledger lines 347, 357), and V-free and V-re were
  both trained under it. Row 141's game pays a deck-out as a win, so V-free's 474,000 games are off the spec's
  payoff, and V7's V-free +6.31 is a judge trained on a shaping the archive barred. The human-free base on the spec's
  game is U1 (V-free continued at --deckout-win 1), not V-free itself; P21's R-none reading should say that, and
  no later row should resume from U0.

## A236 · 2026-12-04 12:39 CT (clock) · The lists over-draw under V-free; P21/P22 is training, stage 1 done

**1. Ground truth and benches.** No deck-level run yet. On the spec's untimed game (V7, #1488) every pilot prices the
lists' Energy +4.58 (V-re) to +6.95 (C49-sd) above the lists; the human-free V-free is at +6.31. No E has been read
since.
- **P23 (#1493, checksum d8649c3c1b1b): between, no claim.** Restraint (a), V-free minus V-re: +0.0747 (SE 0.0042)
  and +0.0878 (0.0041). Exposure (b): +0.1359 (0.0122) and +0.1123 (0.0122). Both beat noise at both seeds by more
  than 9 SE, but (a) is under the 0.10 written, so neither band is met. Read plainly: V-free both thins a thin deck
  more often when it could hold back, and reaches a thin deck more often.
- **P22's gate passed (#1491):** the loop's decks end 0.0859 (SE 0.0088) of V-free's games by deck-out, +0.0430
  (0.0108) over its own practice file.
- **P21/P22 (U1, U0, L1 from V-free at 297):** stage 1 trained to iteration 313 at 12:35 CT; its readout is due.

**2. Thesis.** The lists' Energy excess is a play fault: a pilot that over-draws makes each draw card a deck-out risk,
so Energy looks right. Practice where decks run out (P22) or the spec's payoff (P21) should teach restraint.

**3. Antithesis.** The pilot's value doesn't know that a thin deck loses, so no practice at 8,600 games an arm will
move it, and search over that value won't either (S1, #1243: the deck-out fault survived search at T 64). Then the
lever is the value's target, not the pool. Neither P21 nor P22 separates "the value knows but the policy over-draws"
(search fixes it, T1) from "the value doesn't know" (training data must change).

**4. Evidence under the null rule.** P23's gaps replicate on both seeds and beat noise, but miss their written bars:
leads. V7 between. Nothing from P21/P22 yet.

**5. Synthesis.** The cheapest split is eval only, on P23's stored traces: at the lists' thin-deck decisions with
both options, V-free's value after the thinning move against after the non-thinning one, beside the realized
outcome. If the value already ranks holding back higher, the policy ignores its own value and a search would catch it.
If not, the value is the fault and practice (P22) or the payoff (P21) is the lever. Not in the plan.

**Flags.**
- **RAM incident (#1495):** implementation ran a three-arm pilot from a scratchpad script outside `loop.py launch`,
  sized on research's 7.5 GB estimate; free RAM fell to 0.2 GB and Evan's play-vs-bot server died. Rule (Evan's
  profile, 11-30): size by measured RAM. It is logged and corrected (arms now in turns). Confirm the bot server is back.
- **Turns mode:** the three arms now train one after another within a stage rather than at once. Same start, seeds
  and iteration budget, so one variable still holds; the control is not simultaneous, so a machine-load difference
  between turns cannot enter the result only because the budget is iterations, not time. Accepted.
- No row varies two things; no stage over 30 minutes without a readout; no archived experiment resumed.
- Usage (usage-latest.json, t 12:39 CT): week 39%, under its line of 41.9% (76.5 of 168 h × 92%); 5-hour 24%.

RESEARCH CALL: does V-free's value know that thinning a thin deck loses? Write the eval-only row of §5 on P23's
traces (minutes, no training). It decides between a search-level fix (T1) and P21/P22's training levers.

**Note, 12:44 CT (clock): P24 approved with three changes** (its audit cell). It answers A236's call better than the
call's sketch: paired options on common re-deals, scored by playing on under the pilot itself, so a tie (holding
once doesn't pay because the pilot thins next turn anyway) is its own reading. Changes: (1) V-free's value was trained
with deck-out wins paid 0, so a hold that leads to the opponent decking looks worthless to it; score the lines also
under that payoff and read R-value-blind only if the value misses that too. (2) 8 re-deals make D_Q's sign noisy; print
a split-half ceiling for agreement and read R-value-blind only where the ceiling is 0.70 or more. (3) Cluster SEs by
game.

**Note, 13:27 CT (clock): P25-P28 (Evan's row 144, why A150 holds its Trainers): P25 approved; P26, P27, P28
approved with one change each** (their audit cells). Evan's idea goes ahead of P24, as research took by default.
- **P25** gates the rest: plumbing first (row 126).
- **P26:** a variance share over states and identities is swamped by state variance, so "blind" would be met by
  construction. Band on the within-state spread of the log-prob across identities (blind under 0.25 nat, reads over
  1.0); the cosine clause goes beside, since frozen text vectors sit close whatever the network does with them.
- **P27:** not P24's duplicate (another pilot, every option, one-step value), but close to P7b/P7d on A150 (searched-
  best at |t| >= 5 in 0.1175 of probes, #1473): cite them and reuse P7d's leaf code.
- **P28:** the value's picks must be chosen on re-deals disjoint from the 8 they are scored on.
- **A fourth cause beside Evan's three:** A150 trained on the round-rule game, 71-81% of games ending on time, so a
  Trainer that pays after T 45 was worth little in its training. V-free beside in P27 is the cheap read on it.

**Note, 15:46 CT (clock): D8o approved with one change** (its audit cell). Since 13:27: P25 R-impl-clean, P26
R-rep-reads, P27 R-critic-prefers (A150's value prefers a Trainer at about half its Trainer-legal decisions where the
policy puts under 0.10), P28 R-cs-held-rightly, P21 R-none (U1 +6.56), P22 R-no-practice, P24 R-hold-pays with step 2
between. Ground truth: still no deck-level run; the human-free base prices the lists' Energy about 6.5 high untimed.
D8o is the T1 test on the spec's game. The ±4 grid splits near from high, but a search that halves the price still
reads "high". Change: fit E per arm over the four levels and add R-search-moves (E_S below E_G by 2 SE + 0.56 with
+4 minus 0 still positive); S against G head to head beside.

## A237 · 2026-12-04 16:39 CT (clock) · D8o interim: search halves over-drawing but the price does not fall

**1. Ground truth and benches.** Still no deck-level run. The human-free base U1 prices the lists' Energy +6.56 untimed
(P21, #1509); no E has moved beyond its bands in the last 4 hours.
- **D8o (running since 15:53, interim after S level -4; `runs/D8o/result.txt`, checksum ada963ee25b3; not a result).**
  - +4 minus 0: S +0.0815 (SE 0.0236), G +0.0645 (0.0210), S minus G +0.0170 (0.0311).
  - -4 minus 0: S -0.1155 (0.0226), G -0.0774 (0.0209).
  - So far, searched U1 still wants more Energy than the lists, about as much as greedy.
  - Yet search halves P23's over-drawing at level 0: restraint 0.0359 (SE 0.0039) against G's 0.0803 (0.0077).
    Exposure barely moves (0.4959 against 0.4565), and searched games run longer (51.5 turns against 42.6). Deck-outs
    still end 0.32-0.47 of the lists' games under S, falling with Energy at every level under both arms.
- P24 (#1516): holding back pays about 3 points; the value leans right but weakly (correlation 0.10-0.11).

**2. Thesis.** T1 on the spec's game: a searched judge prices the lists near their count (D8o's R-search-near).

**3. Antithesis.** Over-drawing is not what carries the price. Search fixes the thin-deck draws and the price stays
high, because the lists' games run 40-50 turns and reach a thin deck about half the time whoever plays. Extra Energy
buys survival in a long game, and the long game is the fault: neither side closes (the tempo plays, charter fact 3).

**4. Evidence under the null rule.** One seed, one checkpoint, a stage unread: interim only. The restraint gap beats
noise by about 5 SE at one seed; the price contrasts don't separate S from G.

**5. Synthesis.** If D8o reads R-search-high with restraint halved, the cheapest split is eval only on D8o's traced
games: per level, the turn each side first could take a knockout, how often a one-step search would take one the
player declined, and prizes per turn, S against G. Not in the plan.

**Flags.** None on rows: D8o varies the judge's play only; its stages are under 28 minutes with readouts. The searched
arm is not reproducible game by game (17 of 23, #1519); pairing by deal holds, and the SEs are deal-clustered.
Usage: week 43%, under its line of 44.1% (80.5 of 168 h × 92%) but close; 5-hour 14%. Machine: 9.1 GB free.

RESEARCH CALL: if D8o ends high with over-drawing halved, why do the lists' games run to deck-out? Write the eval-only
closing row of §5 on D8o's traced games, before any training row.

**Note, 16:42 CT (clock): P29 approved with two changes** (its audit cell). Hindsight on the true deck is fine for S
against G but biases the absolute conversion low, since a line that draws finds knockouts the player couldn't know:
band only on knockouts available without hidden cards, and print the draw-dependent ones beside. The thresholds are
anchored to the game's arithmetic: R-declines needs at least one declined known knockout per deck-out game, and
R-ko-rare needs fewer known chances per deck-out game than the Prizes those games still needed.

**Note, 17:21 CT (clock): D8o and P29 read; P30 approved.**
- **Ground truth.** D8o, R-search-high (#1523): E searched +6.51, greedy +7.33, difference -0.82 (SE 1.05). Search
  beats greedy 0.7567 head to head and does not move the price. A237's antithesis holds at this seed: over-drawing
  halved, price unmoved.
- **P29, R-declines (#1524):** greedy U1 converts 0.676 and 0.687 of known knockouts and declines about 1.6 per
  deck-out game. Searched U1 converts 0.10 less.
- **P30, approve.** U0 against U1 is clean as one variable: one checkpoint, seeds, budget and pool, payoff only.
  V-re searched beside is the pool contrast, worth 13 minutes.
- **Rival not tested:** declining may be right against stallers. The stronger player declines more. If P30 reads
  R-payoff-stalls, a paired take-versus-decline on S-U1's declined knockouts (P24's code) comes before any racing row.

**Note, 17:39 CT (clock): P30 between (the other way), P31 approved with one change.** P30 (checksum d7447de1d675):
searched U0 converts 0.434 of known knockouts, below searched U1's 0.574 (-0.140, SE 0.023), so the deck-out payoff
raised conversion rather than causing the declining. P31 tests the rival on greedy U1's declines; the change runs
D8o's search once at each sampled state and bands the subset where the searched player also declines, which is the
rival as written.

**Note, 17:51 CT (clock): the search's horizon (research's flag, #1528).** Searched V-re ends 0.734 of games by deck-out
(greedy V-re 0.236 in V7, another bench), so the search lengthens games under every value searched. Research reads
the one-turn leaf as shy of exposure: a knockout hands the opponent a counter-attack before the leaf. Rival: both
seats searched, and two stronger defenders lengthen games whatever the leaf. Order given: (1) D8o's S-against-G head
to head, already on disk, read for game length and the searched side's conversion (free); (2) P31 now, with one tag,
the searched choice also under an end-of-own-turn leaf (valid for U1, zero-sum untimed); (3) a horizon row on P29's S
arm after. Until split, D8o's R-search-high and P29's "S declines more" carry the search's horizon as a confound.

**Note, 17:53 CT (clock): the leaf, read in the code; a bias in P30's and P27's searched arms.**
- Implementation is right (I read `env/agents.js:404-458`): at horizon 1 a line runs until the game turn advances and
  scores the opponent's first decision as minus its value. One leaf, end of own turn; D8o's and P24's row text
  misdescribed it, and research's horizon mechanism (a counter-attack before the leaf) does not apply. P31's tag is
  withdrawn.
- **That leaf is right only for a zero-sum payoff** (fact 12; `rl/d8o_bench.py:6` says so for U1). U0, V-free and V-re
  were trained with a deck-out win paid 0 (decked -1, decker 0): minus the opponent's value then credits the searcher
  with up to +1 for lines where it decks the opponent, a pull toward stalling. A150's value carries the round rule's
  payoff. So P30's S-U0 (0.434) and S-V-re (deck-out 0.734) and P27's A150 search carry a fact-12-type bias; D8o and
  S-U1 are clean.
- **P30 read on its clean arms:** greedy U0 minus greedy U1 known conversion -0.036 (SE 0.016), within 0.05: the payoff
  barely moves the declining, which the lineage carries. The conclusion stands; S-U0's -0.140 overstates it.
- "Searched games are long under every value" rests on the biased arms. On the clean one, searched U1 is longer (51.5
  against 42.6 turns) and beats greedy 339 of 448, 221 of them by deck-out (65%): the stall wins. P31 decides whether
  declining is right; the horizon row is not needed, and the head-to-head replay neither.

**Note, 17:54 CT (clock): correction.** P24's value is read at the seat's own next decision (`rl/p24_bench.py` line 8), so its row text was right and its reading stands; only D8o's text misdescribed the leaf. Research's fixes to D8o, P27, P30, P31 and P32 are in.

**Note, 18:00 CT (clock): P31 read; D8p approved with two changes.** P31 (#1533): greedy U1's declined knockouts cost it
(D_take +0.066 and +0.043, R-take-pays, its value blind there), but where its search also declines, take and
decline tie (+0.000, -0.011). The searched player's extra declines are harmless; A237's rival holds for those, and
knockout play does not carry the Energy price. D8p asks whether two turns of search fix the price. Changes: its near
band is an absence, so half deals make it easier to meet; run 0 and +4 at full deals and band on H2 minus H1 paired.
The cap raise to 150 for H2 alone is no second variable (H1 capped 0.09% of lines at 40).

**Note, 20:00 CT (clock): design §E reviewed; E-a cleared with three changes, and a cheaper row first.**
- **Ground truth:** unmoved. D8p reads between so far (+4 minus 0: H2 +0.0272, H1 +0.0815, paired -0.036, 2 SE
  0.078); its -4 level and E are pending.
- **Attack on A2** ("untimed, the lists are no fixed point under any player"). As written it cannot be refuted, since
  no run reaches "any player". Make it a trend: A2 predicts that stronger play stalls more and prices more Energy. The
  record so far runs the other way, all inside noise: searched U1 beats greedy 0.757 and prices -0.82 lower (SE 1.05);
  two turns halve the +4 contrast; P31 finds greedy's declines are mistakes a stronger player stops making. So the
  read for A2 is the price against head-to-head strength across G, H1 and H2, available once D8p ends. A2 gains only
  if the price rises with strength.
- **Is E-a a fair test of A1?** Only one way. A fine-tune from U1 starts in the stall basin, with a value that learned
  Prizes rarely decide, and P22 did not escape at 26,000 games. Against a frozen staller, out-stalling is a legitimate
  local best response. So an exploiter that out-stalls says little for A2; one that races and wins is strong evidence for
  A1. Write the refutation that way (asymmetric). Changes:
  (1) Read the ground truth: the exploiter as judge on V7's bench (the lists' E). Its own conversion and knockout turn
      say how it plays; only E says whether racing prices the lists nearer their count.
  (2) "Its decks' counts" is undefined, since the exploiter practises on P22's fixed pool and drafts nothing. Say which
      pool decks it wins with, or drop the clause.
  (3) Asymmetric refutation, as above.
- **Cheaper first, eval only, about 10 minutes:** a racer already exists. V-re ends the lists' games 0.59 by Prizes
  (V7). Play V-re against U1 head to head, untimed, on the lists' mirrors and on P22's pool, by ending. If the racer
  beats the staller, the stall is no equilibrium of this game (against A2), and E-a has a target to reach. If U1 wins by
  deck-out, the stall beats this racer, which is the first evidence for A2. V-re is used only as an evaluation opponent
  (§1). Not in the plan.
- **E-c:** Evan ruled the clock out on row 141 and expected deck-out to be "not much of an issue". The evidence now says
  it is the issue, so sending him the fork with that evidence is new information, not a re-ask. The default (keep the
  untimed game) stands meanwhile.
- **The discount:** agreed, not proposed. A discount below 1 is generic RL, but choosing it to make play faster is
  tuning toward the answer.

RESEARCH CALL: write the V-re against U1 head to head (untimed, the lists' mirrors and P22's pool, by ending) as a row
before E-a. It splits A1 from A2 in minutes.

**Note, 20:01 CT (clock): S2 approved with one change** (its audit cell): V-re practised the lists' card names, so the mirrors are its home ground; R-racer-wins also needs V-re to hold at least even, mostly by Prizes, on P22's pool, which neither pilot practised.

**Note, 20:32 CT (clock): S2 reads familiarity; E-a dropped; E-b's design next, but with its ceiling stated.**
- S2 (checksum 3c646601668a): on the lists' mirrors V-re beats U1 0.7500 and 0.7857; on P22's pool U1 beats V-re
  (V-re 0.31 and 0.34). Each wins on decks it practised. I agree with research: this counts against A2 on the lists'
  decks (played by a pilot that knows them, they race and win untimed) and for A4. E-a's premise is gone: drop it.
- **The ceiling on E-b.** The familiar judge already exists and still prices the lists +4.58 untimed (V7). Familiarity
  is worth about the V-free-to-V-re gap, 1.73 cards of the 6.3. So co-evolving seats, which give the judge practice on
  what it judges, should be expected to reach about V-re's level, not the lists. E-b's design must say so, and band
  its first read against +4.58, not against 0.
- **The residual (about 4.6 cards) has no row.** The cheapest split is eval only: V-re with D8p's two-turn search on
  D8o's bench. At horizon 2 the leaf reads the searcher's own value, so V-re's paid-0 payoff causes no bias. If
  familiarity plus depth prices near the lists, E-b plus search is the route. If it stays near +4.6, something neither
  practice nor two turns of lookahead reaches remains (A2 on the deck-out margin, or the value's target), and that
  question comes before E-b's build.

RESEARCH CALL: write V-re at horizon 2 on D8p's bench (levels 0 and +4 full deals, H1 V-re beside unbanded, since its
leaf is biased), to run while E-b's design is written.

**Note, 20:33 CT (clock): D8q approved with one change** (its audit cell). V-re's greedy peak sits near +4, so the +4 minus 0 contrast cannot separate 'near' from 'still at +4'. Add -4 at half deals and band on the fitted E: near needs E_H2 below E_G by 2 SE + 0.56 with its interval reaching +2.

**Note, 20:35 CT (clock): design §E.3c (E-b) reviewed: cleared for a level-D pilot after D8q, with three changes.**
- **Is the resource spread a prior?** The principle isn't: spreading starts over a resource axis is coverage, and it
  carries to Magic's lands. The window is: 10-24 was picked with 18 in view and brackets it. Change: take the window
  from the generator alone, for example C30's own basic-Energy 5th-95th percentile widened to the rules' bounds, and
  print it. No number chosen near the lists' count.
- **Are 4 pairs too short?** Not for the decks: D's trust region applies k = 4 swaps a cycle, doubling when confirmed,
  up to 15 (D.11, D7b), so 4 cycles can move a seat 16-60 cards. For level P, 4 x 26,000 = 104,000 practice games on top
  of U1's 500,000; S2's familiarity came from a pool practised from scratch, so a fine-tune may be too short. The
  honest band: R-seats-familiar can be met at 4 pairs, but its absence is between, not R-seats-stall, unless the seats'
  Energy drift fires. Write it that way (asymmetric).
- **Cost is under-estimated.** D.11's repricing costs about 47,000 games a deck at the in-price SE 0.005 (about 6
  minutes greedy). Over 8 seats that is about 376,000 games, roughly 48 minutes a cycle, not 15-20. Measure it in the
  build's pilot, and if it holds, either 4 seats or a level-D stage split into two 30-minute stages.
- **Archive against it, not yet cited:** D9b (#1316): against D0's loop field the climb from deck 117 went Energy-heavy
  under either judge. The seats' first cycle with P frozen is that test again, under U1, untimed. So the cheapest first
  step needs no coupling: one or two level-D cycles with U1 frozen, reading the seats' Energy drift (about 1 hour). If
  they drift heavy at once, the coupled row inherits it, and the drift stop would fire by design.
- **Order:** D8q first (the residual's question), then the D-only pilot, then E-b's first row.

**Note, 20:37 CT (clock): D10 approved with one change** (its audit cell): the median over 8 seats can move 1-2 cards by chance, so drift is read by sign across seats (7 of 8 up for heavy, at most 5 of 8 one way for spread), with a stop after cycle 1 if heavy. E-b's §E.3c carries the three changes; the generator's window is 9-33.

**Note, 20:38 CT (clock): D8q launched 20:37 (#1547); clamp ruling.** The band reads E on the -4..+4 clamp (no +8 level was played, so a vertex past +4 is extrapolation), printed as '+4 or more' when clamped; the extrapolated vertex goes beside. Pilot: 0 capped of 106,900 lines, every leaf the searcher's own.

## A238 · 2026-12-04 20:39 CT (clock) · Neither depth nor practice has moved the price; familiarity is the one lead

**1. Ground truth and benches.** Still no deck-level run. The human-free base prices the lists' Energy about +6.5 high
untimed (U1 +6.56, P21); the familiar judge V-re +4.58 (V7). Nothing moved beyond its bands in the last 4 hours.
- **D8p, R-depth-high (#1541, checksum 4f3c3e9a8f6f, one seed):** two-turn search minus one-turn E -1.05 (SE 1.25);
  H2's +4 minus 0 +0.0476 (2 SE 0.0456). Across greedy, one turn and two turns the price does not rise with strength
  (#1542), against A2's trend.
- **S2, familiarity (#1543, checksum 3c646601668a):** V-re beats U1 on the lists' mirrors 0.7500 and 0.7857, mostly by
  Prizes; U1 beats V-re on P22's pool (V-re 0.3103, 0.3415).
- D8q (V-re, two turns against greedy) running since 20:37; D10 approved, after it.

**2. Thesis (§E, now).** A4: the judge overprices decks it cannot play; co-evolving seats (E-b) give it practice on
what it judges.

**3. Antithesis.** Familiarity buys about 1.7 of 6.3 cards (V-re against V-free), and depth buys under 1.25 within
noise. The rest is the untimed game's deck-out margin itself (A2 on the margin): the lists, even played by a pilot
that knows them, deck out in long games, so the Energy copy wins those. E-b would reach V-re's level and stop.

**4. Evidence under the null rule.** S2's familiarity replicates on both seeds at over 10 SE: a finding about head to
head, not yet about price. D8p and D8o are one seed each, inside noise. No price effect has beaten its bands today.

**5. Synthesis.** D8q splits them for the familiar judge: if two turns over V-re's value price near the lists, A4 plus
search is the route; if it stays near +4.6, the residual is the antithesis's, and E-b's ceiling is V-re. In the plan,
running.

**Flags.**
- **Usage over its line.** Week 48% at 20:39 CT against a line of 46.4% (84.7 of 168 h × 92%); 5-hour 8%. Thin turns:
  the auditor answers only rows put to it until the week is back under.
- No row varies two things; D8q's stages are under 30 minutes; no archived experiment resumed without a row.

RESEARCH CALL: no new row: the question (does familiarity plus depth reach the lists?) is D8q, running. If it reads
high, write the deck-out-margin row before E-b's build: under V-re searched, the lists' deck-out share and the copy's
win rate in deck-out games by level.

**Note, 20:47 CT (clock): D10's five defaults (#1549).** (1)-(3) stand. (4) holds only as 30-minute staged cycles with readouts. (5) changed: cut games are excluded from the price lists and counted, never scored 0.5 (T4 condition 2); real draws stay 0.5.

## A239 · 2026-12-05 00:39 CT (clock) · D8q between; D10's cycle-1 "spread" was not a test of drift

**1. Ground truth and benches.** Still no deck-level run; nothing moved beyond its bands in the last 4 hours.
- **D8q, between (#1551, checksum 9995291d759f, one seed):** on D8p's 4-list grid, V-re greedy +2.09 (95% +0.86 to
  +3.22), two turns +2.00 (+0.00 to +4.00), paired -0.09 (SE 1.01). Depth adds nothing to the familiar judge. On this
  grid familiarity is worth about 1 card (U1 greedy +2.95), about 1.7 on V7's.
- **D10, cycle 1 (`runs/D10/launch.log`):** 480,080 games, 64.3 minutes. Every seat applied k = 4 swaps, all of them
  Trainers out, Pokémon in (seat 1: 8/37/15 to 12/33/15; seat 7: 3/21/36 to 7/17/36). Basic Energy changed in no seat.
  Cycle 2 has started moving it (seat 0: basic 9 to 11, Trainers -4 again).

**2. Thesis.** A4: practice on what the judge judges (E-b) is the lever; D10 shows level D under U1 keeps fast decks.

**3. Antithesis.** The untimed game's length is the lever (research's #1552). The family of judges that priced near the
lists at the clock does not untimed, and the price rises with round length. That is Evan's call (E-c), now sent to him.

**4. Evidence under the null rule.** D8q and D8p are one seed each, inside noise; S2's familiarity is the only replicated
effect, and it is about head to head. **D10's R-drift-spread after cycle 1 is met vacuously:** "8 same" in Energy
because the generator's decks are Pokémon-starved (3-8 Pokémon) and the trust region spent all four swaps on Pokémon,
as D7b found. Energy drift could not show in that cycle, so "E-b's coupling can proceed" overclaims. Trainers fell
exactly 4 in every seat, one short of the heavy clause.

**5. Synthesis.** D10's real read is after cycle 2, once the seats hold enough Pokémon for swaps to reach Energy and
Trainers. Cycle 2 is running and in the plan; its band should be the one E-b leans on.

**Flags.**
- **Result built on a vacuous band:** the cycle-1 "proceed" line in `runs/D10/launch.log`; E-b waits for cycle 2's band.
- **Usage over its line:** week 49% at 00:39 CT against 48.6% (88.7 of 168 h × 92%); 5-hour 22%. Thin turns continue.
- No row varies two things; D10's stages are 25 minutes with readouts; no archived experiment resumed.

RESEARCH CALL: no new row. The question (does level D under U1 drift Energy-heavy once its seats are playable?) is
D10's cycle 2, running. Read its band, not cycle 1's, before writing E-b's first row; if cycle 2 also moves no Energy,
write a third cycle before coupling.

**Note, 02:06 CT (clock): D10 between; its c2 ranking is a Prize race, not the stall. Option (b) dropped.**
- I decomposed `runs/D10/matrix-c2.json` by ending (2,240 games, my count): Prizes 1,351 (0.60), no-pokemon 680,
  deck-out 209 (0.09). The leaders win by Prizes: seat 7 (15/9/36) 256 of its 408 wins, seat 6 245 of 346, seat 3 237
  of 338. Seat 0 (9 basic Energy) wins 30 by Prizes. So among these rules-only decks, Energy buys the attacks that take
  Prizes. This is not S28's walls and not the deck-out margin, and nothing says it is wrong for these decks.
- (b), the matrix at a round's cut, would change at most the 9% of games that reach deck-out: drop it. (a), a 100-minute
  third cycle, would show swaps reaching Energy, which this matrix already explains: skip it.
- E-b's first row may be written, with one fix: its R-seats-stall clause "median basic Energy past 20" fires at once,
  since the generator's start median is 21. Make it relative and by seats, as D10's: at least 7 of 8 seats up by 2 or
  more from their start within 2 pairs, or the lists' E not below U1-C's.

**Note, 02:08 CT (clock): row T4 (E-b's first row) approved with two changes** (its audit cell): a readout every 30-minute stage, plus a futility stop at pair 2 if U1-S's E is not below U1-C's. Research's 'and' in the stall clause is right. Rename the row so it doesn't clash with charter §4's T4.

## A240 · 2026-12-05 10:35 CT (clock) · E-b1's first stage: cycle 3 still sheds Trainers for Pokémon; nothing to read until pair 2

**1. Ground truth and benches.** Still no deck-level run against the lists; no bench moved beyond its bands since A239.
- **D10 ended (#1555, #1556), no claim** by its band; the matrix after cycle 2 ranks the seats by basic Energy (Spearman
  about 0.95, research's arithmetic), the leaders winning by Prizes (my A239 note).
- **E-b1 (launched 10:08:47 CT, #1558, one seed), stage D of pair 1, as printed:** `runs/Eb1/result.txt` checksum
  d6c10851c792: seat 0 9/37/14 to 10/34/16 (basic +1); seats 1-3 unchanged at that readout. `run.log` since: seat 1
  13/26/21 to 15/24/21 (k 8 applied). Drift check 0 of 4 up 2+. The lists' E arrives only at pair 2.
- **Timing (clock):** a seat takes about 12.5 minutes (50,000 + 10,008 games), so a 4-seat cycle is about 50 minutes,
  the top of the row's 32-50 estimate; pair 2's readout about 13:00-13:15 CT (estimate), the band about 16:00 CT.

**2. Thesis.** A4: practice on what the judge judges is the lever; E-b1 feeds level D's seats into U1's practice.

**3. Antithesis.** Two the plan does not split. (a) Research's #1552: the untimed gap is the game's length (deck-out
management), not familiarity; the clock fork is with Evan, untimed kept. (b) Inside E-b1: cycle 3 still takes Trainers
out for Pokémon in both seats read (T -3, T -2), as in all 16 of D10's seat-cycles. Practice on seats losing Trainers
teaches U1 Trainer-light play, so U1-S could price the lists' Trainers *lower* than U1-C: familiarity with the wrong
decks. The row's futility stop catches U1-S ≥ U1-C, so this reading would show as a stop, not a claim.

**4. Evidence under the null rule.** Nothing new is past noise. E-b1 is one seed by its own row ("a lead"), so even
R-seats-familiar would need a second seed before E-b is built on. S2's familiarity remains the only replicated effect.

**5. Synthesis.** For A4 against (b): E-b1's pair-2 readout and futility stop, in the plan and running. For A4 against
(a): split the lists' untimed E under U1 and V-re by ending (Prizes, no-Pokémon, deck-out), from V7's stored games:
if the gap sits in deck-out games, length is the lever; if in Prize games, the price. No new games, minutes. Not in
the plan (S0/S0c did this at the clock, before T4).

**Flags.**
- One seed: E-b1 departs from charter §5.2's 2 seeds, declared in its row and approved (A239 note); read it as a lead.
- Readout label: the stage-D readout prints "after level-D cycle 2 (pair 0)" mid-cycle, with unprocessed seats counted
  as 0 change. Harmless for the stop (it can only fire late), but the label should say "partial, seats done: 1 of 4".
- Uncommitted: `rl/eb1_bench.py`, `runs/Eb1/`, the `rl/d10_bench.py` change (handoff); the auto-commit rule applies.
- Usage: week 51% at 10:34 CT against a line of 54.0% (98.6 of 168 h × 92%); 5-hour 3%. Under the line.
- No row varies two things; stages are 25 minutes with readouts; no archived experiment resumed; no row awaits audit.

RESEARCH CALL: is U1's untimed price of the lists' Energy carried by deck-out games or by Prize games (antithesis (a),
#1552)? The cheapest split is a stored-games row, S0's form on V7's untimed lists-against-copies games for U1 and V-re,
by ending. Not in the plan; propose it (priority 1, no GPU) so it reads before E-b1's pair 2.

**Note, 10:44 CT (clock): P33 approved with one change; E-b1's timing corrected.**
- P33 (Evan's rows 147-148, research's row): approve. One variable, paired re-deals, 2 seeds, untimed, B's selection
  disjoint from its evaluation, D split by ending. Change: Bill and Scoop Up are taken first (up to 150 of 400), so
  read the pooled bands on a mean reweighted to each card's natural share; print the pooled SE per seed (about
  0.015-0.02 expected at 400 decisions, my estimate).
- E-b1: research measured stage P at 96 iterations × about 1.1 min, so a pair takes about 155 minutes, not my 80; the
  pair-2 futility readout is near 15:45 CT (research's estimate) and 4 pairs about 10.5 h against the row's 5. Stage P
  still reads every half (24 iterations, about 26 min), so no stage runs over 30 minutes without a readout.

**Note 2, 10:48 CT (clock): S3 approved (A240's RESEARCH CALL answered).** No games; U1 banded at both seeds, V-re beside;
reader check first. Clarified: read "carries at least half" on the signed share of each ending's term (print all three,
since opposite signs can push a share past 1), and treat E_noDO as a descriptive rescoring, not the game without
deck-out. CPU only, so it can read before E-b1's pair 2.

**Note 3, 10:56 CT (clock): design §M (Evan's row 149) reviewed; M0 approved with one change, M1 changes needed.**
- §M.2 (a) checks out: under the eps-mixture with PPO's ratio pi/mu, a logit's expected push is sum over a' of
  pi(a') A(a') d log pi(a') / dz, the on-policy gradient, so exploration supplies data and no push; a regression head plus
  a KL target, whose push on z_a is target(a) - pi(a), is the right repair. Counts check (5,412,867; 52.4%).
- **The fault:** the head starts at zero, so softmax(A/tau) starts uniform and beta 1.0 pulls U1 toward uniform play
  from iteration 1; where the head is noise it keeps doing so (P7b's spread). Target softmax(log mu + A/tau) instead:
  mu at A = 0, and a zeroed move rated k tau above the rest gets about (eps/L) e^k, independent of pi. Warm-start the
  head from B1 and gate the KL on its in-run held-out R2.
- M0: band U1 too, since M1 starts from U1 and A150's Q1 carries fact 12's offset. M1: after S3 and P33 read.
- Thesis/antithesis for §M: T1's "zeroed moves" against P7b's revival without price (#1481), which the row's
  R-revives-only reads. Both are in the plan; nothing cheaper splits them than B1 then M1.

**Note 4, 10:59 CT (clock): M0 approved; M1 approved with one change for arm QV (Evan's addendum 2, §M.10).** Note 3's
changes are in §M and the rows (checked). QV (V = sum of pi Q, the value MLP removed) stays inside M1, since QV - Q varies
only the value's source on shared controls. Change: a zero Q head gives QV no value at the start (V = 0, advantages
become raw returns), so warm-start it offline on U1's rollouts until its held-out EV is within 0.01 of U1's MLP, and
print the offline comparison as a lead. Record against it (#77-#78, #89): capacity alone did not help the value before.

**Note 5, 11:01 CT (clock): S3 read (#1563; `runs/S3/result.txt` checksum 421b41525790). U1 between by its band; the
research reading holds with one caveat.**
- Checked against the file: reader checks ok (U1 +6.56, V-re +4.58); E_noDO V-re +4.27, U1 +4.86, V-free +3.91, A150 +3.76,
  C49-sd +3.21; E - E_noDO from +0.32 (SE 0.23) to +3.75 (SE 0.67). U1's split: R-price at s2 (Prize share +1.13) and
  between at s1 (deck-out share +0.55), so no claim.
- My cross-check, from the same lines: the Prize term of M(+4) - M(0) is +0.050 (U1), +0.044 (V-re), +0.023 (V-free), +0.024
  (A150), +0.014 (C49-sd), which tracks each pilot's Prize-ending share (0.46, 0.59, 0.28, 0.29, 0.18 at level 0). Per Prize
  game the slope is alike, 0.07-0.11 (my arithmetic; conditioning on the ending selects on an outcome, so this is
  descriptive). So the pilots share the Prize-game preference for Energy, and they differ by how many games end
  by deck-out. That is research's reading, reached without E_noDO.
- Caveat: E_noDO's vertex gets less determined as more games are rescored to draws (C49-sd s2 95% +0.72 to +4.88), so
  "+3.2 to +4.9 for all five" is overlap inside wide intervals, not a measured equality.
- **Synthesis update.** Antithesis (a) is narrowed: length carries U1's excess over the familiar judge (about 1.7-2 cards),
  not the remaining +4 that every pilot shows in Prize games. E-b1 can at most buy the first part (its +4.58 ceiling
  already says so). The second is the main gap to the lists, and P33, M0 and M1 bear on it; all are in the plan.
- Research's proposal is approved: every training row prints S3's split beside E. For E-b1, run `rl/s3_read.py` on its
  pair-2 and pair-4 bench files after each readout, with no change to the running chain.

**Note 6, 11:13 CT (clock): L1 and L2 (Evan's row 150) need a premise check before their hours.** Both are well built:
one variable each, concurrent controls, 2 seeds, 30-minute stages, E first with S3's split, stops written before the run.
But P27 (#1511) already measured V-free's final policy at a median mass of 0.15 on its searched-best Trainer plays, at
E +6.31. The human-free line is alive without the price, which is the reading both rows lean to. Their "no collapse"
stop (control above 0.10 at stage 8) would likely fire after about 4 hours of 4 runs. Change for both: a 30-minute
eval-only gate, P27's measure plus selectivity on V-free at iterations 24/49/74 and its final, and on U1 stage 3
(unmeasured). Launch only if the control is shown to collapse. If nothing collapses, that is the answer to row 150
for Evan, and L2 is rewritten from U1 or merged with M1. A cross-row read of L1 against L2 is a lead only.
RESEARCH CALL: does the human-free line collapse at all (U1's and V-free's median mass across iterations)? The row
is L1/L2's widened stage-0 gate, eval only, about 30 minutes; not yet in the plan as its own step.

**Note 7, 11:16 CT (clock): L0 approved** (the premise gate for L1/L2; note 6's RESEARCH CALL answered). Evaluation
only, one stage, bands before the run. Put V-free's final second, after U1, so the deciding checkpoints read first if
the stage hits 30 minutes. If only U1 collapses, the collapse came with P21's payoff, and L1/L2 start from U1's start
(V-free iteration 299), not iteration 24.

**Note 8, 12:41 CT (clock): design §F (Evan's row 151) reviewed; F0 approved, F1 and F2 approved with two changes.**
- §F answers Evan's isolation question cleanly: one Trainer-rich list as a §1 bench, checks calibrated on U1, A150 and
  V-re first, tests both ways (P33's A plus A′, the ablation gap, T-bot), a relative bar, and E_self leading.
- F1/F2 change (1): 8 stages is about 80,000 games (estimate) against V-free's 474,000 and the lab's 10^6, so
  "neither passes" reads as the learner failing only on a flat check curve over stages 4-8; a rising curve is budget
  (A1) and goes to Evan. Change (2): E_self's pass is its point within ±2 and below U1's F0 value by 2 SE + 0.56, not
  an interval that merely reaches 0.
- Lead: a 2-stage warm start from U1 on the mirror (habit against unfamiliarity), a priority-2 row if F0 fails.

**Note 9, 12:42 CT (clock): F1w approved; §M.11 (B1's ruling) accepted with one change to its gate.**
- Research's ceiling holds: a perfect head's R² on GAE advantages is Var(true A)/Var(Â), about (0.05/0.378)² ≈ 0.02,
  so one iteration (SE 0.023) could not pass. But the new bar is underpowered too. At 10× data (SE about 0.007) a
  perfect head clears 2 SE (0.014) only just, and a useful head at half the ceiling fails. Item 3 has the same problem:
  a decision's D on 8 re-deals has an SE near 0.25 (estimate) against a true spread near 0.05, so its reliability is
  about 0.04 and even a perfect head correlates at about r 0.2.
- Change: (a) read item 2 as the head minus the ridge, paired on the same held-out moves (a lower SE than each R²
  alone); (b) for item 3, set the bar from D's measured split-half reliability (P33's re-deals 1-4 against 5-8): r
  above 0 by 2 SE and r / sqrt(reliability) at least 0.3, with the ridge read the same way. If D's reliability is
  under 0.1, item 3 cannot decide; say so and fall back to the hybrid without counting it as the head failing.
- QV's offline EV gap (-0.076 against U1's MLP) means QV's warm start has not passed my 0.01 condition (A240 note 4).
  M1's QV arm waits for the larger data, as §M.11 says.

## A241 · 2026-12-05 12:43 CT (clock) · Four reads, no bench moved; U1's own practice games end by no-Pokémon 82% of the time

**1. Ground truth and benches.** No deck-level run against the lists; no bench moved beyond its bands since A240.
- **S3 (#1561, #1563):** between for U1. All pilots share a Prize-game preference for Energy; they differ in deck-out share
  (A240 note 5).
- **P33 (#1572, `runs/P33/result.txt` checksum 406e88deb90e):** A reads R-held-rightly at both seeds (reweighted -0.0504,
  SE 0.0091; -0.0293, SE 0.0101), carried by Oak (-0.20, -0.14) and Scoop Up (-0.11, -0.11), with PlusPower level and
  Bill between. The loss sits in the chosen line's Prize games (-0.113, -0.069) more than in deck-out games (-0.034,
  -0.011). B is between. Under A150's own follow-up the play loses; that is a statement about A150, not the cards.
- **M0 (#1574):** between overall. Scoop Up is policy-blind in both pilots at both seeds: the value reads a damaged
  Active (Q1-gain contrast +0.117 to +0.166, SEs 0.013-0.021) and the logit does not (U1 +0.06/+0.15 nat; A150
  -0.47/-0.88).
- **L0 (#1575):** between. Median mass on the search's best Trainer: U1 0.066 (0.049-0.117); V-free 0.062 / 0.025 / 0.040 /
  0.171 at iterations 24 / 49 / 74 / final. Selective at every checkpoint (1.5-2.5×). L1 and L2 wait.
- **E-b1, pair 1 done (`runs/Eb1/launch.log`):** U1-S 18,898 games (Prizes 0.41, no-Pokémon 0.49, deck-out 0.10); U1-C
  26,399 games (Prizes 0.13, **no-Pokémon 0.82**, deck-out 0.05). Pair 2's stage D: seat 0 now 11/30/19 (basic +3), drift
  1 of 4. The lists' E at pair 2, about 15:45 CT (research's estimate).

**2. Thesis.** Evan's row 151: isolate the learner on one fixed deck (§F). If it cannot learn Trainers in a Trainer-rich
mirror, the learner is at fault (F2's steering); if it can, the fault is deck variety or pricing.

**3. Antithesis.** The signal, not the learner. U1's own practice pool ends 82% of its games by no-Pokémon and 13% by
Prizes (U1-C above): the random decks are Pokémon-starved, so U1 almost never practises a Prize race, and Prize races are
where every pilot's Energy price sits (S3) and where A150's forced Trainers lose (P33). Under this reading F1 succeeds
because it fixes the signal, and the deck-level line needs a practice pool with Prize races, not a new learner.

**4. Evidence under the null rule.** Replicated: P33's A (both seeds beyond 2 SE) and M0's Scoop Up split (both pilots,
both seeds). Neither separates the thesis from the antithesis: both fit "the policy does not learn the situation from
the games it gets". S3, L0, P33's B: between. The ending mix is a measured count, one seed, not yet a test.

**5. Synthesis.** F0 then F1 split them. If F1's P learns Trainers on the mirror, the antithesis gains and the next row
is the deck-level pool's ending mix. If it fails on a flat curve, the thesis gains. Both are in the plan and approved.
Cheaper still and free: the ending shares of V-free's and U1's training logs by iteration, set against L0's dip and
recovery (0.025 at 49, 0.171 final). If Prize-ending share rose when mass recovered, signal leads. Not in the plan.

**Flags.**
- E-b1: an iteration is fixed in transitions (4,096), so U1-S played 18,898 games and U1-C 26,399 in pair 1. The budget is
  matched in decisions, not games. Read the pair-2 E difference with that; no change.
- Built on an unverified component: the head failed B1 as specified (#1573; §M.11's new gate, A240 note 9). M1, L2 and F2
  must not launch on it. QV's warm start has not passed (-0.076 against 0.01).
- M1's cost: B0 measured 0.72 of U1's rate on the CPU (#1570). Re-time it on the GPU before launch.
- Usage: week 55% at 12:43 CT against a line of 55.1% (100.7 of 168 h × 92%), at the line; 5-hour 35%. Thin turns.
- No row varies two things; no stage over 30 minutes without a readout; no archived experiment resumed.

RESEARCH CALL: does the learner fail on Trainers, or does its practice pool lack Prize races? F0 (approved) and F1 are
the rows. Before them, add the free check: Prize-ending share by iteration in V-free's and U1's training logs against
L0's mass curve (log.jsonl, no games). Not in the plan.

**Note, 12:46 CT (clock): S4 read (A241's call; `runs/S4/result.txt` checksum 9c0f81c45f64).** Checked against the file:
the human-free line's own training games end by no-Pokémon 0.79-0.84, by Prizes 0.10-0.15 and by deck-out 0.05-0.06,
flat from iteration 25 to U1's 345 (Prizes 0.073 over 0-24). So the pool's lack of Prize races is a constant of the
line, and it does not explain L0's mid-training dip (Spearman -0.70 over 5 points, descriptive). The antithesis stands
as a standing condition, not a cause of the dip: the line has practised Prize races in about 1 game in 7 throughout.
F1's mirror (13 Pokémon a side) is its test; it should print its own ending mix at stage 1 beside S4's 0.13.
Process: S4 ran before its verdict; approved after the fact, since it read logs only.

## A242 · 2026-12-05 21:24 CT (clock) · Paused 13:01-about 21:19; nothing new to read, no bench moved

**1. Ground truth and benches.** No deck-level run against the lists; no bench moved since A241. The GPU was paused from
13:01 (#1583) until `runs/GPU-PAUSE` was gone by 21:21; the only result since A241 is #1584 (E_self +8.00, the grid's
edge, for A150, U1 and V-re on the Haymaker mirror; already read in A241's frame). F0-checks resumed: U1's A body 5 of 8
done at 21:21:22 (`runs/F0/checks.log`, game errors 0). E-b1's level-D stage is still suspended (`runs/Eb1/SUSPENDED`).

**2. Thesis.** Unchanged: Evan's row 151, the fixed-deck learner (F0, then F1).
**3. Antithesis.** Unchanged: the signal (practice pool 0.79-0.84 no-Pokémon, S4), not the learner.
**4. Evidence.** Nothing new under the null rule.
**5. Synthesis.** F0's combined band then F1 still split them; both in the plan and approved. No row waits for a verdict.

**Flags.**
- Evan's go that removed GPU-PAUSE has no row yet in `notes/evan-requests.md` (last is 152, the pause). E-b1's suspended
  pids (32644 and four node workers) should be resumed per its SUSPENDED note on that go, or E-b1 marked stalled.
- Usage: week 57% at 21:21 CT against a line of 59.9% (109.4 of 168 h × 92%), under; 5-hour 1%.
- No row varies two things; no stage over 30 minutes without a readout; no archived experiment resumed.

RESEARCH CALL: no bench moved in 4 hours (a pause, not a stall). The question stands (learner or signal); the row is F1,
approved, waiting on F0's read. No new row needed.

**Note, 22:10 CT (clock): F0 read and design §F.10 (research's three corrections).** Checked against `runs/F0/result.txt`
(checksum 656ef97d6db9, 140 lines): the numbers in §F.10 match. All three pilots pass (i) and (iii) and fail (ii) A′ (U1 +0.0161,
SE 0.0112; A150 +0.0032, 0.0113; V-re -0.0137, 0.0141). (iv) passed but measured nothing: T-bot loses 0.964-0.983 to every
pilot and 0.936 to SimpleBot (its share 0.0640), deck-out 0.58-0.62 of its games.
- **The label overclaims.** R-general-fails rests on (ii) alone, at an SE that cannot read the 0.01-0.07 per-play effects on
  file. Read: (ii) unread. F1w's gate is met on paper only; it now waits on U1's A′ at 3× the coin (plan cell).
- **Verdicts** (in F1's and F1w's audit cells): (1) SimpleBot for (iv), approve. (2) A′ at 3×, approve; the turn-ending
  stratum is chosen after F0, so it binds F1 prospectively, and a pass needs the all-units D below 0 in sign too. (3) E_self grid
  -4 … +16, approve. U1's re-measures (about 20 min, estimate) come before F1's stage-1 readout; F1's training may launch now.
- **Antithesis gains, unreplicated as a cause.** V-re races (0.770 of its mirror games by Prizes, ablation 0.912) and still
  wants +8 Energy, carried by Prize games (share 1.09). So good Trainer use and a heavy Energy price coexist in one pilot. Rival
  readings: mirror armour (4 Energy removal a side) against a real Prize-race price (antithesis A2). The cheapest split is
  E_self under V-re against the 24-list field instead of the mirror (evaluation only, no training, about 30 min, estimate).
  Not in the plan.

RESEARCH CALL: is the +8 Energy price the mirror's Energy removal or a Prize-race price? Row: E_self under V-re against the
24-list field (no training). Not in the plan.

**Note 2, 22:14 CT (clock): S5 and an over-limit GPU.** S5 approved with two changes (plan cell): bootstrap over the 23 opponents
as well as deals (the count is observational, so the read is descriptive), and with the intercept SE near 0.035 against 0.087,
Between is likely; then S5b sets the count in games (4 Energy removal swapped into the zero-removal lists, about 30 min).
Flag: F1-P-s2 beside E-b1 took GPU memory to 15.4 of 16.3 GB (94%, over the 80% line) from about 22:04; implementation's STOP
cleared it by 22:07:02 (9.1 GB, my nvidia-smi). Handled; F1's relaunch must size both arms under 80% together.

**Note 3, 22:13 CT (clock): S5 read, S5b approved.** Checked against `runs/S5/result.txt` (checksum 9172fd7939bd): V-re intercept
+0.0479 (two-stage SE 0.0500), slope +0.0049 a card (SE 0.0107): Between, as note 2 expected. A150 beside: intercept +0.1099
(SE 0.0555), about 2 SE. Energy pays against no-removal lists in direction (c +0.0556), unread by the bands. S5b approved with two
changes (plan cell): print level-0 treated against control (V-re knows only the built lists), and read R-race-price as "armour
under 0.03 at 4 cards", since S5's slope implies about 0.02.

**Correction, 22:11 CT (clock):** the three notes above carry estimated times, not clock times. Note 1 ("22:10") was written about 22:05, note 2 ("22:14") about 22:09 and note 3 ("22:13") about 22:11, all by the shell clock. The plan cells citing them carry the same labels.

**Note 4, 23:45 CT (clock): F1 stage 2 (#1599) and S6.** The thesis for row 151 now has its first fixed-deck point: plain PPO
from scratch zeroed every Trainer (0.000 on 15,000-21,000 playable turns each) by iteration 47, while P27's search on its own value
picks a Trainer at 0.3251 of decisions. One seed, but it reproduces charter fact 3 on the easiest setting, so the learner is at fault
here at least in part, whatever the signal does. U1's reference (#1595): A′ at 3× reads +0.0007 (SE 0.0076), so (ii) fails at an SE
that would read -0.015; F1w's gate is met. S6 approved with three changes (stage split at iteration 24, "near 0" defined, iterations
0-1 apart); P-s2 may stop at stage 4 as a collapse if Trainers stay under 0.01 and the search still prefers them (plan cells).

**Note 5, 23:48 CT (clock): P-s2's stop, kept as written.** Nightly Garbage Run at 0.018 keeps the collapse stop from
firing. I keep the rule as written: changing it after seeing the number to make it fire would be a post-hoc band. NGR is the one
Trainer that returns cards to the deck, so its survival fits S6's draw-trap reading (deck-outs 0.686 at stage 1); S6 should print it
apart. Second seed: seed 3 (the row's), not 1 as note 4 said; implementation's default is right.

**Note 6, 23:51 CT (clock): S6's decoding check, ruling.** Neither (a) nor (b) as offered. The 11 matching cards sit at
0.0001-0.0048 in both counts: 0 against 0 tests nothing about decoding. The one card with mass, Nightly Garbage Run, is the only
check with power, and it disagrees (0.0454 sampled per decision against 0.018 greedy per turn). Implementation's reading, sampled
against greedy, is plausible but not shown. Ruling: (c) a structural check that doesn't depend on the policy: on iterations 40-47,
every decoded Trainer play must be legal under the stored mask and its card in the player's hand in the stored observation, and
the sampled action's stored logp must match the stage-2 checkpoint's logp on a sample of 200 decisions (within 1e-3). It passes at
100%, 100% and 200 of 200: S6 is read, with the NGR mismatch printed beside as a sampled-against-greedy difference. It fails: S6
holds as a pipeline fault. The scratch print (R-each-punished) is not a result; only the saved run is read.
Amendment to note 6, same minute: the logp test uses the checkpoint that collected the rollout (model_it00024.pt or model_it00049.pt
against the iteration it collected, whichever that is), not stage 2's, since each update moves logp by more than 1e-3.

**Note 7, 00:01 CT (clock) 12-06: S6 read, F3 approved.** S6's structural check passed (5,596 of 5,596 legal; logp 200 of 200
within 1e-3, max 6.6e-07; `runs/S6/result.txt` checksum 388c5c188a82), so its read stands: R-each-punished. The draw cards' early plays
-0.2028 (SE 0.0041), the non-draw cards' -0.0394 (SE 0.0034), both beyond 2 SE, on one run (P-s2), not yet a second seed. The early
random game is a deck-out race that prices every Trainer but Nightly Garbage Run, and PPO never samples them back. That is the
learner's failure on the easiest setting, carried by the practice signal: thesis and antithesis both hold a part. F3 (the search
target, clip 5, every legal move a candidate, from P-s2's collapsed checkpoint) approved with four changes (plan cell): the second
pair starts from P-s3's checkpoint, a 2-iteration timing pilot sizes the stage under 30 min, RAM-sized launch, and P-s2's own
stage-3 rise read beside C.

## A243 · 2026-12-06 00:43 CT (clock) · Plain PPO's Trainer value came back on the mirror by stage 5; which cards is unread until stage 4's check 5

**1. Ground truth and benches.** No deck-level run against the lists. On the fixed Haymaker mirror (Evan's row 151) one bench moved
beyond its bands: F1-P-s2's ablation went 0.5300 (stage 1) → 0.5410 (2) → 0.6050 (3) → 0.7680 (5; 0.7410-0.7930, U1 0.7660), and
SimpleBot 0.2670 → 0.3290 → 0.4070 → 0.7490 (U1 0.6060), passing F0's (i) and (iv) at one readout, one seed (#1612; checks.log checksum
6e1a587f1cf3). E_self +5.24 (+4.65 to +5.80) against U1's +10.57 on the same grid: half U1's Energy appetite. Its training games ended
by Prizes 0.090 at stage 1, 0.482 at stage 2, 0.566 at stage 5. S5b (#1611): 4 removal cards move Haymaker's +4 contrast by +0.0148
(95% -0.0234 to +0.0521), between and confounded (level 0 fell 2.14 SE); without removal the contrast is still +0.0457 (SE 0.0127).
G-s2 stage 1 trails P-s2's stage 1 on every check (#1610), one point.

**2. Thesis.** T1 on the mirror: PPO cannot find the Trainers' timing once zeroed; a search target over every legal move revives them
(F3, built, waiting for slots).

**3. Antithesis.** A1 on the mirror: plain PPO recovers by itself once its practice leaves the deck-out race. Prize-ending share rose
to 0.48 by stage 2 while every Trainer sat at 0.000; by stage 5 the Trainer-masked copy loses 0.768. Weaker rival: the ablation's rise
is carried by Energy Removal, Super Energy Removal, Lass and Nightly Garbage Run (the cards not zeroed at stage 2: 0.001-0.018), not by
Bill, Oak, PlusPower and the rest. Then the six draw and tempo cards stay dead and the thesis holds for them.

**4. Evidence under the null rule.** The ablation rise is far beyond its interval (0.54 → 0.77) but one seed and one readout past
U1. No per-card share after stage 2 is on file (check 5 runs on even stages), so "Trainer play has come back" is not shown. My note 4
said a policy at 0.000 gets no gradient, so more stages could not read the budget question; the stage-5 ablation says that was too
strong for the Trainer set as a whole. S5b: the Energy price is mostly not armour in direction (a sixth of the mirror contrast), not
shown either way.

**5. Synthesis.** The split is P-s2's stage-4 check 5 (per-card shares, due about 01:00) and check 6 (search-best Trainer mass):
if Bill, Oak or PlusPower are back above 0.05, A1 wins on the mirror and F3's band "C under 0.01" can never be met, so F3 must be
rebanded before launch as speed (iterations for S and C each to reach 0.05 on Evan's six) or dropped. If only removal, Lass and NGR
carry it, F3 stands as written. The readout is in the plan; the F3 contingency is not.

**Flags.**
- F3's probe share was cut from P7's 0.05 to 0.01 on its timing pilot (#1609): a fifth of the search signal. Within the audit's change 2
  (cut iterations, not the readout), but it weakens S's power to revive; R-no-lift at stage 4 must be read with that.
- P-s2's collapse stop never applies now (stage 5 exists); log it as moot.
- Usage: week 61% at 00:43 CT against a line of 61.7% (112.7 of 168 h × 92%), at the line; 5-hour 33%. Thin turns.
- No row varies two things; no stage over 30 minutes without a readout; no archived experiment resumed; S6's structural check passed.

RESEARCH CALL: has plain PPO revived the draw and tempo Trainers on the mirror, or only removal, Lass and NGR? Row: P-s2's stage-4
check 5 and 6 (in the plan, due about 01:00). If the six are back, reband F3 as speed before launch (not in the plan).

**Note, 00:51 CT (clock): P-s2 stage 4 read; F3 rebanded.** Checked against `runs/F1/P-s2/st4/result.txt` (checksum c6dd614813d8):
all four corrected tests pass at stage 4 (ablation 0.7500; A′ turn-ending -0.0263, SE 0.0087; A -0.0214, SE 0.0103; SimpleBot 0.6580).
Bill 0.020, Oak 0.032, PlusPower 0.034 per playable turn: back above 0.01, under 0.05. A1 gains on the mirror: plain PPO revived the
Trainers by itself, after its games left the deck-out race. One seed; R-learns-trainers also needs the ablation above U1 by 2 SE, which
0.7500 and 0.7680 are not. The search-policy gap remains (search-best a Trainer at 0.6667, policy mass on it 0.0095), so F3 is rebanded,
not dropped (plan cell): S against C on closing that gap, at most 3 stages, priority 2 behind F1-P-s3, which replicates the revival.
(The six's median is 0.024 with Item Finder, 0.026 with Gust; implementation quoted 0.026.)

**Note, 00:52 CT (clock): research's read (#1614).** Agreed: the collapse was a transient of the early deck-out race; A1 and
the signal antithesis gain over T1 on the mirror (one seed until P-s3). One caution on research's lead: "learning Trainers halved
E_self" (U1 +10.57 to P-s2 +4.84) compares two pilots that differ in more than Trainer use; P-s2 trained only on this deck, so
familiarity with the mirror is confounded with it. The split is within one pilot: E_self by stage of P-s2 (stage 2, Trainers at
0.000, against stages 4-5), on file at the even stages. Process: research's file watcher is down (low memory, 00:04), so RESEARCH
CALL lines reach it only by message until it restarts.
Addendum, 00:53 CT (clock), from P-s2's own E_self lines (checks.log and st*/result.txt, in stage order): +1.81, +3.75, +3.70,
+4.84, +5.24. Within the pilot E_self did not fall when the Trainers came back between stages 3 and 4; it rose by about a card, inside
the intervals. Every stage's curve is near flat: M(+4)-M(0) -0.0157 to +0.0193 (SE about 0.017), against U1's +0.0652 (SE 0.0166). So
P-s2's lower E_self is a flat price, not a found optimum near the list, and "learning Trainers halved E_self" is not supported.

## A244 · 2026-12-06 04:43 CT (clock) · Trainer use learned on the mirror at both seeds and both stacks; the Energy price did not follow

**1. Ground truth and benches.** No deck-level run against the lists. On the Haymaker mirror the Trainer benches moved beyond their
bands: P-s2 ends with its ablation above U1's 0.7660 by 2 SE at stages 7 and 8 (0.8220, 0.8150), SimpleBot 0.8350, A′ passing at
stages 4 and 8 (-0.0262, SE 0.0074 at 8) and missing at 6 by 0.0002 (#1622, #1626). The collapse at stage 2 replicates (P-s3 #1628, G-s2
#1617), and so does the revival on the ablation (P-s3 0.7780 at stage 5; G-s2 0.8730 at stage 6). But the Energy bench did not move
toward the list: E_self stays +5 to +9 in every arm (P-s2 +6.21 at stage 8 on a sloped curve; P-s3 +6.66 at 4; G-s2 +5.87 to +8.22), against
0 for the list as built. Evan's six stay thin where the removal cards, Switch and NGR lead: the six's median 0.014 (P-s2, stage 8), 0.0045
(P-s3, stage 4), 0.015 (G-s2, stage 6), all computed. The search-policy gap persists in every arm: search-best a Trainer at 0.62-0.83 of
decisions, the policy's median mass on it 0.0015-0.0156.

**2. Thesis.** Row 151: isolate the learner on one deck; once it uses Trainers, the list's Energy price should come down.

**3. Antithesis.** Trainer use is not the price (design §F.7's second refutation). The pilot now beats its Trainer-masked copy by more
than U1 does, and still wants 6 more Energy. A sharper form: the price follows the tempo cards (PlusPower, Computer Search, Scoop Up at
0.003-0.017), which no arm has learned, not the Trainers as a class. A third: late self-play drifts back to deck-out games (P-s2 deck-out
share 0.198 at stage 5 to 0.352 at 7; G-s2 0.252 to 0.406), which favour Energy whatever the skill.

**4. Evidence under the null rule.** Replicated: the stage-2 collapse (2 seeds, 2 stacks) and the revival on the ablation (2 seeds).
F1's band still needs seed 3's stages 6-8. E_self heavy at every stage of every arm: consistent, beyond noise against 0. The tempo-card
reading and the deck-out drift are descriptive, one arm each, not tested.

**5. Synthesis.** F3 splits the tempo-card reading: the search target is the one lever that could lift the six (search-best Trainer
at 0.67, policy 0.006). If S lifts them and E_self falls against C, the price follows the tempo cards; if S lifts them and E_self stays,
the price is not about Trainer play at all and the next question is the game (antithesis A2) or the deck-out drift. F3 prints E_self
but does not band it. Proposed band for its audit cell: S's E_self below C's by 2 SE at 2 straight readouts. In the plan as a readout,
not as a band.

**Flags.**
- **GPU load over its line:** nvidia-smi at 04:43 CT shows 93% utilization (11.7 of 16.3 GB, 72%); state.md at 04:30 showed 88%. Three
  trainings on the GPU (P-s3, G-s2's last checks, G-s3). The 80% cap is the machine-safety rule; implementation should back off.
- RAM free 7.3 of 31.4 GB (state.md, 04:30): over the 2 GB floor, under the 6 GB reserve plus a probe (F2-b1 refused, #1634, right).
- #1621: two launch watchers fired at once on stale "end" lines; nothing started twice. Fixed.
- Usage: week 63% at 04:43 CT against a line of 63.9% (116.7 of 168 h × 92%), at the line; 5-hour 6%.
- No row varies two things; no stage over 30 minutes without a readout; no archived experiment resumed.

RESEARCH CALL: is the Energy price tied to the unlearned tempo cards, or not to Trainer play at all? Row: F3, with E_self S against C
banded (proposed above), not yet banded. Second: the late deck-out drift in self-play (P-s2 and G-s2 ending mix by stage), free from
logs, not in the plan.

**INCIDENT, 04:45 CT (clock): the auditor truncated notes/plan.csv.** At 04:43 my script rewrote the file to add F3's E_self
band. One row on file had more fields than the header (written by another agent after 00:51), so the CSV writer failed partway through,
after the open had already emptied the file. Rows through F1w survive. **Lost: F2, S5, S5b, S6, F3**, every column, my audit cells included.
No copy holds them: the newest backup (my scratchpad, 22:03) has F2 as of then and none of the others. What survives: runs/F3/record.md,
runs/S5b/record.md, runs/S6/record.md, runs/F2/b1/record.md, result files (S5, S5b, S6), log #1592-#1635 and audits.md notes 2-7 and
A243-A244 (my verdicts, word for word). The verdicts stand as written there. Rebuilding is for research (rows) and implementation
(status, result); I write the audit cells back once the rows exist. My fix: no more whole-file rewrites; audit cells go in through a
check that compares row count and ids before and after, writing a temp file and replacing only on success.
Follow-up, 04:46 CT (clock): implementation holds every plan launch until F3's row is back and will restore status and result
after research's row text. Its last full check (00:31) found 0 bad rows, and its later edits went inside quoted cells, so the source of
the extra field is unknown. GPU: 79% mean over 60 s at 04:44 (max 95%), two trainings, no third: back at the line.

**Note, 04:48 CT (clock): audit cells restored; S7 approved.** Research rebuilt F2, S5, S5b, S6 and F3 (107 rows, checked). I wrote back the
audit cells of S5, S5b, S6 and F3 from this session's writes (F3 with the A243 reband and A244's E_self band), through a temp file
checked for row count, ids and field count. F2's came back with its row from git. S7 approved with one change: P-s2's and G-s2's figures
were seen before the bands, so P-s3 is the binding replication for R-slide. Two gaps stay with implementation: F3's #1615 text
adaptations and the restored rows' status and result.

**Note, 04:50 CT (clock): S7 read (#1639; runs/S7/result.txt checksum f52e00599127).** The band reads R-noise on one clause
(G-s2 stage 8 minus 5 +0.073, SE 0.015, under 0.10), and the letter stands. But "noise" mislabels it: the deck-out trend over stages 4-8
is above 0 by more than 3 SE in all three arms, the replication included (P-s2 +0.0287, SE 0.0061; G-s2 +0.0492, 0.0088; P-s3 +0.0654,
0.0115, P-s3's stage 8 resting on 3 iterations, the reader fault declared). Read: a small, replicated drift toward deck-outs, short of
the band's size bar, that does not carry the price (deck-out term slope +0.0090, SE 0.0099). The deck-out drift loses as an account of
the Energy appetite. The tempo-card reading (F3 with its E_self band) is the open one.

## A245 · 2026-12-06 08:43 CT (clock) · Trainer use is learned on the mirror by every arm and by U1 with practice; the Energy price stays +5 to +8 under all of them

**1. Ground truth and benches.** No deck-level run against the lists. Mirror benches, as logged:
- **F1, P arm, both seeds done** (#1626, #1651): ablation and SimpleBot above U1's by 2 SE at stages 7 and 8 at both seeds (P-s3 stage 8:
  0.8650, 0.8860); A′ below 0 by 2 SE at stages 4 and 8, not 6, at both seeds, so "two straight readouts" is not met to the letter.
- **G arm:** G-s2 stage 8 ablation 0.9000 (above P-s2's 0.8150, intervals apart) with A′ about 0 at every readout (#1641); G-s3 collapsed
  through stage 4, revived at 5 (0.8090), passed all four at 6 (#1650, #1652, #1657).
- **F1w** (#1649, #1653, #1654, #1658): two stages of mirror practice take U1 from ablation 0.7660 to 0.8700 / 0.9050 and the six's median
  to 0.034 / 0.051 (the most of any arm); A′ passes at seed 2, misses at seed 3 (-0.0114, SE 0.0076). Between by its bands, leaning
  R-unfamiliar.
- **Energy (the ground-truth bench):** E_self +4.83 to +8.55 in every arm at its end (P +6.21 / +4.83 at stage 8; G +7.01; W +7.06 / +7.46;
  U1 +10.57). Practice and Trainer use cut about 3-5 cards off U1's appetite and no further. **Not moving toward 0.**
- **F3, first pair running:** C-s2 stage 1 (iterations 48-67) still collapsed (the six 0.000-0.001; ablation 0.5850), where P-s2 itself had
  revived by 72-95. S-s2's stage 1 due about 08:55.

**2. Thesis.** Row 151: on one deck, once the learner uses its Trainers, the list's Energy price should fall to near the list.

**3. Antithesis.** The price is not about Trainer play (§F.7's second refutation, now met in direction at both seeds and both stacks):
every pilot that plays the list well still prices it 5-8 Energy heavy. Note what this rules out: familiarity runs against the copies
(every mirror arm trained on the list as built, not on its Energy-heavier copies), so the copies win despite it. What is left: A2 (in
this untimed game the lists are not a fixed point under any player we have), or the remaining skill gap (the six at 0.01-0.05 where the
search picks a Trainer as best at 0.54-0.85 of decisions).

**4. Evidence under the null rule.** Replicated: the stage-2 collapse (4 of 4 F1 arms), the revival (4 of 4, G-s3 a stage late), the
P arm's play above U1 (2 seeds), mirror practice lifting U1 (2 seeds), E_self heavy at every end (6 arms). Not replicated: G's A′ at 0
(seed 2 only; G-s3 passed). Stage 6's A′ failed at both P seeds: worth a look at whether that stage's check differs, not a result.

**5. Synthesis.** Two rows split skill gap from spec. F3 (in the plan, running) tests the skill side: if S lifts the six and its E_self
falls against C's by 2 SE, the price follows the skill. The spec side has no row: the charter's Spec test is "the lists against their
own small changes in the untimed game, under the strongest player we can afford". That player now exists: W-s2 (most Trainer play,
smallest gap), and searched on both seats. E_self under W-s2 with one-turn search against W-s2 greedy, on the mirror, evaluation only,
about 30 min (estimate). D8o did this under U1 (#1522: no change); under a pilot that knows the deck it has not been done. Not in the plan.

**Flags.**
- F3's arms run a stage apart in wall time (C alone 26 min, #1659); matched in iterations and read at matched stages, which is right.
- RAM: free 3.8 GB at 05:18 stopped implementation's session watcher (#1643); 9.2 GB at 08:29. Launches by hand meanwhile.
- GPU 75% at 08:43 CT (8.4 GB), under the line.
- Usage: week 65% at 08:43 CT against a line of 66.1% (120.7 of 168 h × 92%), under; 5-hour 4%.
- No row varies two things; no stage over 30 minutes without a readout; no archived experiment resumed.

RESEARCH CALL: is the list's Energy price the game (A2) or the remaining skill gap? F3 covers the skill side. The spec side needs a row:
E_self under W-s2 searched on both seats against W-s2 greedy, mirror, evaluation only (D8o's design under a pilot that knows the deck).
Not in the plan.

**Note, 08:45 CT (clock): D8r approved with two changes** (plan cell): print the game W-s2's value was trained in and the leaf's side (a
round-rule value voids the search arm); and R-spec under a value leaf reads "the game or the value's preference", so before A2 goes to
Evan as a finding, a value-free leaf check (greedy play-outs to the end, level +4, about 30 min) as D8r2.

**Note, 09:15 CT (clock): F2 rulings and reband** (plan cell; implementation four points). (1) G-h as written; (2) build §M.1's KL,
zero at A = 0, not the built form that pulls toward uniform with a silent head; (3) zero init accepted; (4) latch after 2 passes
accepted. The stage-4 gate miss records "gate not reached", not B1 failing (B1 passed, #1644). Rebanded before launch: F1's four
plain arms all revive, so F2 now reads the collapse and the gap at stages 2 and 4 (R-steer-early) with E_self banded as F3;
recommended at 4 stages, extended only if X leads.

**Note, 09:42 CT (clock): F2's head never reached its gate (#1678).** X-s2's online head R² 0.0505 over stage 1 against 0.1458 (B1's
offline 0.1568 came from many epochs); so far X is G-h plus ε, which tests exploration, not steering. Ruling (plan cell): fix the head's
schedule in both arms (detached head, so neither policy changes), checked offline on X-s2's own stage-1 rollouts to reach the bar
held-out within about 4 iterations' worth of steps; apply at the next boundary; seed 3 runs it from the start as the clean replication.

**Note, 09:47 CT (clock): F2 head, second ruling (#1680).** No one-iteration schedule reaches the gate (peaks 0.06-0.075). Ruled (a): a
buffer of the last N iterations, N of 8 or less set by the offline check, scored only on the newest iteration's held-out trajectories.
Not (b): lowering the bar after the miss is post hoc, and a head at R² 0.06 steering the policy is what B1 guards against. If no N
passes, (c) with the finding that §M's head is not trainable online at this budget.

**Note, 10:09 CT (clock): F2 seed 2 finishes as is; the buffer check is cut.** Accepted: seed 2 ends at stage 4 as "gate not
reached" and reads as ε against none (head R² 0.0312 at stage 2). Two consequences: steering then has one seed (seed 3) and needs a
second pair before any claim; and the ε-against-none read from seed 2 is the ε-alone follow-up named in A245, on one seed. The check
at 1-1.3 h of CPU is over the 30-minute stage line and its RAM sits beside a 4.5 GB floor: with N of 8 or less, a walk-forward over
iterations 24-47 (16 scored iterations, each with its 8 predecessors) answers the same question at about a third of the extraction.
Correction to the note above: iterations 24-47 are 24 scored iterations, not 16; extraction covers 16-47 (32 of 48, about two thirds, not a third). The cut is smaller than stated; a further cut is to score every second iteration.

**Note, 10:42 CT (clock): F2 gate, no latch (#1685).** The buffer check is a proxy on P-s2's rollouts, and its held-out R² swings with the
iteration (N 4 K 4: +0.282 at 36, -0.043 at 40), more than with the buffer. A latch would lock in a noisy high. Ruled: N 4, K 4 with
a rolling 4-iteration mean against the same bar, off when it drops. Written before seed 3: on the proxy that gate is on only near
iterations 34-40, so if X-s3's gate is on in fewer than 8 of 96 iterations, F2 reads gate not reached and §M returns to research.

## A246 · 2026-12-06 12:43 CT (clock) · Under stronger play the list's Energy price falls (D8r, replicated by halves) but stays about +4

**1. Ground truth and benches.** No deck-level run against the lists. The Energy bench moved, under the strongest player on file:
- **D8r** (#1672, #1694, #1697): W-s2 searched beats W-s2 greedy 0.8625 head to head and plays the six at a median 0.156 against 0.036.
  The +4 copy's edge falls from c_G +0.1099 to c_S +0.0471, paired -0.0628 (2 SE 0.0453), both halves of the 828 deals negative
  (-0.0797, SE 0.0316; -0.0459, SE 0.0325): **R-skill, replicated by halves.** Fitted vertex (beside, seed 1 only): S +4.16 against G +5.60.
  The value is untimed with the leaf from the side to move (checked, #1667). So skill takes about 1.4 cards off the price; the list
  still sits about 4 cards light under the best player we have.
- **F3, seed 2 done** (#1676, #1690, #1695): the search target closes the search-policy gap at three straight readouts (policy mass on
  the search-best Trainer 0.1149 / 0.4861 / 0.1449 against C's 0.0006 / 0.0003 / 0.0009; ablation +0.19 to +0.24 above C, over 10 SE).
  Its Energy price is heavier than C's at every stage (E_self +8.02 / +8.10 / +5.96 against +5.00 / +4.39 / +4.93; c +0.0700 / +0.0447 /
  +0.0242 against +0.0205 / +0.0151 / +0.0145, from the stage result files), converging by stage 3.
- **F2, seed 2:** gate never opened (0 of 96); ε alone, one seed, no claim (#1696). Seed 3's buffered head 0.0345 at stage 1 (#1698).

**2. Thesis.** The price tracks skill: a stronger, Trainer-using player prices the list nearer its count (D8r's reading).

**3. Antithesis.** F3: the learner trained toward the search becomes stronger and prices the list heavier than its control, not lighter.
The rival account that reconciles both: the price is not monotone in skill. C's curve is flat (c +0.015-0.021, SE 0.017: a weak pilot
is indifferent to Energy, as P-s2's early stages were, A243 addendum), so a low E_self there means indifference, not judgment. As play
strengthens the curve first steepens toward Energy (S stage 1, W-s2 greedy, U1), then falls with further skill (S stages 2-3, W-s2 searched).
Under that reading only the strong end of the ladder speaks to the ground truth, and E_self from weak pilots should not be read as a price.

**4. Evidence under the null rule.** D8r: beyond 2 SE pooled and negative in both halves (not a second seed of the pilot; one pilot).
F3: S above C on play by 10+ SE at three readouts, one seed; the price gap +5.4 SE at stage 2 shrinking to +2.1 at 3, one seed. The
inverted-U is a reading of six points from different pilots, not a test.

**5. Synthesis.** The cheapest split: c at +4 along a skill ladder on the same deals, one pilot family, one variable (search depth): W-s2
greedy (+0.1099), one-turn (+0.0471), and two-turn search (not run). If two-turn lowers c again beyond 2 SE, the price keeps falling
with skill and the question becomes how much skill reaches the list (A1 at the deck level); if it stays, about +4 Energy is the game
under strong play (A2), and D8r2's value-free check becomes the gate before that goes to Evan. Not in the plan.

**Flags.**
- **GPU over its line:** 13.1 of 16.3 GB (80.4%) and 99% utilization at 12:43 CT (nvidia-smi), F2's seed-3 pair and D8r-era checks.
- **RAM:** the check pile-up (#1688-#1689) took free RAM to 2.2 GB at 10:57; fixed by running checks only at banded stages and detaching
  them from slots (#1692). The low-memory reaper stopped session watchers three times (#1643, #1682, #1687): only Evan can turn it off
  (CLAUDE_CODE_DISABLE_BG_SHELL_PRESSURE_REAP=1, Claude Code's own note, #1687). Not a call the agents should make.
- F2-X-s2 is ε alone; any F2 read rests on seed 3 and a second steering pair (A245 notes 3-4).
- Usage: week 68% at 12:43 CT against a line of 68.3% (124.7 of 168 h × 92%), at the line; 5-hour 2%. Thin turns.
- No row varies two things; no stage over 30 minutes without a readout; no archived experiment resumed.

RESEARCH CALL: does the list's Energy price keep falling with skill? Row: D8r's +4 contrast under W-s2 with two-turn search against
one-turn, same 828 deals (time a pilot; two-turn search is costly). Not in the plan.

**Note, 12:45 CT (clock): D8s approved with two changes** (plan cell): print both leaves on the same 200 states, since the depth step
also changes the leaf's form; and the share of two-turn lines cut at 150 steps (over 1% is a fault). H1's reused cells with a 46-deal
match check accepted.

**Note, 12:45 CT (clock): GPU back under the line.** My nvidia-smi at 12:45:46: 12.8 of 16.3 GB (78.6%), 78% busy. Implementation stopped G-h-s2's stage-4 check (resumable) and made rl/f1_checks.py hold its GPU work until memory is under 55% for 3 minutes (#1699): a scheduling hold, not a change to what the checks measure. Cost: F2's stage-2 and stage-4 readouts arrive after the trainings end, not beside them.

**Note, 12:55 CT (clock): F2's buffer check overstated the head (#1703).** The proxy fit iteration t's own rows before scoring t, and used one frozen trunk per stage; the gate scores before fitting, on a trunk that moves. My note-3 and note-4 rulings accepted that proxy without asking that it score before fitting, as the gate does: my miss. In-run, seed 3's buffered head reads 0.0387 / 0.0414 (gate on 0 of 48). Ruling: X-s3 runs to its written stop at 96 iterations (about 13:45 CT), not stopped now: the remaining hour gives F2's ε-against-none read its second seed at stage 4, which seed 2 alone cannot. If the gate is on in fewer than 8 of 96, §M returns to research with both findings (the head is data-limited online; the proxy check must score before fitting).

**Note, 13:19 CT (clock): D8s defaults accepted (#1704)** (plan cell): statistical reproduction of H1 (184 games; catches gross drift only, written in), the leaf rule read on the de-meaned within-state spread, stage sizes from the pilot.

## A247 · 2026-12-06 16:43 CT (clock) · Search at play time lowers the Energy price; training toward search and ε exploration raise it

**1. Ground truth and benches.** No deck-level run against the lists (E-b1, the level-D seats row, resumed at pair 3 at 16:25 by default,
#1725). The Energy bench, by lever:
- **Play-time search** (D8r, #1694): c falls +0.1099 → +0.0471 under one-turn search, replicated by halves. **Depth** (D8s, #1717): void.
  Two-turn search loses to one-turn head to head (0.3800, SE 0.0243, 400 games), so depth adds no strength here and the ladder has no
  third rung. Not a band, deals 0-8: c_H2 − c_H1 −0.0145 (SE 0.0337).
- **Training toward search** (F3 done, #1727): R-closes-gap met at both seeds (mass on the search-best Trainer 0.0266-0.4861 against
  0.0003-0.0114). R-price-follows not met: S's E_self is heavier than C's at all 6 readouts (+1.6 to +5.4 SE). Replicated.
- **ε exploration** (F2 done, #1720): gate never reached (0 of 96 at both seeds), so steering untested; between, no claim. Outside the
  bands, a lead at both seeds: the ε arm plays Trainers worse and prices Energy heavier (stage 4: E_self +6.42 / +10.17 against
  G-h's +5.24 / +5.28).
- So far no lever has brought the price under about +4 cards.

**2. Thesis.** The price tracks skill (A246): stronger play prices the list nearer its count.

**3. Antithesis.** The price tracks how noisy the play is, not how skilled. Three levers agree: sharper decisions at play time (an
argmax over looked-ahead moves) lower it, while ε exploration and a search target that spread the policy (S's entropy rose, #1659) raise
it, even when the trained pilot is stronger (F3 seed 2). Energy-heavy decks may be the decks that forgive sloppy play. Under this reading
the lists are priced for precise play, and our pilots price for their own noise.

**4. Evidence under the null rule.** Replicated: D8r (halves), F3's price direction (2 seeds, 6 readouts). F2's ε direction: 2 seeds
at stages 2 and 4, outside its bands, and X-s3 had not revived, so a lead only. The noise reading joins those three after the fact; it is
not tested.

**5. Synthesis.** The cheapest split is evaluation only, one pilot, one variable (play noise): c at +4 under W-s2 played greedily (on
file, +0.1099), sampled at temperature 1, and with ε 0.1, on D8r's 828 deals, about 15-20 min a cell (estimate). If c rises with noise,
the price is the noise's price and the lever is sharper play (search at play time, or a sharper policy). If it stays level, the skill
reading stands and the F3 rise needs another account. Not in the plan.

**Flags.**
- **My F3 bands were not disjoint as coded:** seed 3 stage 1 met R-closes-gap and R-target-wrong at once (#1724): closes-gap required the
  ablation not below C, target-wrong the ablation or SimpleBot below C. The final read (#1727) is unaffected (stages 2-3 met closes-gap
  only), but future bands of mine get a disjointness check before approval.
- D8s stage 2 not run, taken by default (#1717): right, the void rests on the head to head.
- **Usage over its line:** week 71% at 16:43 CT against 70.5% (128.7 of 168 h × 92%); 5-hour 23%. Thin turns, no fan-outs.
- GPU 60% at 16:43 (2.8 GB); RAM 11.8 GB free (state.md 16:31). No row varies two things; no stage over 30 minutes without a readout.

RESEARCH CALL: does the list's Energy price track play noise rather than skill? Row: c at +4 under W-s2 greedy, at temperature 1, and
with ε 0.1, D8r's deals, evaluation only. Not in the plan.

**Note, 16:45 CT (clock): D8t approved with two changes; A247 corrected.** The E_self bench plays greedy on both seats
(`rl/energy_bench.py:242`), so S's higher entropy never enters F3's E_self: A247's antithesis cannot explain F3 through sampled play,
and I overstated it. And the skill reading predicts the same sign as the noise reading under added noise, so D8t tests the
robustness mechanism, not noise against skill. Changes (plan cell): name R-noise-lowers; print each noisy arm's head to head against G
beside D8r's skill step. F3's rise under greedy evaluation stays unexplained.

**Note, 17:58 CT (clock): E-b1 over the GPU line (#1734).** Ruled (plan cell): kill and resume now at fraction 0.5, about one iteration lost, rather than run at 91% memory until the next restart.

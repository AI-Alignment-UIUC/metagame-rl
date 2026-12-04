# Metagame RL

A reinforcement-learning project on trading-card-game metagames. The first and main focus is the Pokémon
Trading Card Game (PTCG); other TCGs come later. The roadmap:

1. **July 2000 Super Trainer Showdown** (Pokémon, Base–Rocket): the proving ground (Phase A, now)
2. **Worlds 2005, San Diego** (Pokémon, EX era): a full World Championships metagame (Phase B)
3. **Magic: The Gathering**: a second game, once the approach holds on Pokémon (not started)

The Pokémon environment is
[evcoats/ryuu-play](https://github.com/evcoats/ryuu-play) (branch `sts-2000-pool`), a fork of
[keeshii/ryuu-play](https://github.com/keeshii/ryuu-play), the open-source Pokémon TCG simulator
in TypeScript. The fork is included here as the `ryuu-play/` submodule.

**The goal:** give an agent only a card pool and the rules. It learns to play any deck, learns
to build the decks worth playing, and then is checked against a real historical tournament
metagame that it never saw.

For Pokémon, the end target is a full **World Championships metagame**. The first target is
deliberately much smaller: the **July 2000 Super Trainer Showdown (California)**. It has a 56-card field
that is now fully implemented in the engine and verified. Every part of the system gets built
and proven there first.

## In short

**The approach, in three parts:**

1. **A pilot** (one transformer policy) learns by self-play to play any deck.
2. **A builder** edits decks, judging each one through the pilot's own value and representations.
3. **PSRO** keeps the decks worth playing as an equilibrium mixture, since card metagames are
   rock–paper–scissors rather than one best deck.

The input is only the rules and the card pool: no human decklists, card-specific rules or fitted
priors. The test is whether the result matches a real tournament field it never saw. (Phase A
still has two priors to remove: the builder uses only the 56 cards the field played, and random
starting decks are shaped like human decks, with 16–22 Energy.)

**What is new:**

- **The test is self-discovery.** Does an agent that starts from random decks rediscover what humans
  actually played? Archived lists are used only as the answer key (staples, archetypes, counters),
  never as input.
- **Play and deck building are learned together, by one model.** The builder sees decks the way
  the pilot plays them, so deck quality is defined by play.
- **No prior work combines these for the Pokémon TCG.** We found no published RL work on its deck
  building and play. The closest are surrogate-assisted deck search in Hearthstone and a single
  draft-and-battle policy in Legends of Code and Magic (see the
  [2026-10-06 analysis](notes/archive/analysis-2026-10-06.md)).

**The main lesson so far:** every deck judgment passes through the pilot. A biased or weak pilot
gives a biased or blind builder, so pilot strength is the bottleneck.

## Status

<!-- status:start -->
*Updated 2026-12-04.*

**Where things stand.** The engine and environment for the 2000 field are built and verified, but in 1,170 log entries before the relaunch no learned drafting loop reached the human lists: every one ended with more Energy and fewer Trainers. Since Evan's relaunch on 2026-11-29 [`notes/charter.md`](notes/charter.md) splits the task into four conditions tested alone, and [`notes/plan.csv`](notes/plan.csv) holds single-variable rows in stages of at most 30 minutes, handed between the agents through the plan. The bias sits in the judge, not the engine or the bench: under the starting pilot the human lists themselves want about 6 more basic Energy than their players chose (D8b), even full-width search on its value wants about 4 more (D8d), and the old loop did roughly what its judge asked. The clearest lead is pilot-v2, a diagnostic judge trained from scratch on decks drawn from the lists' own 52 card names, untimed and with deck-out wins paid 0, which halves the bias, prices every count bench nearer the lists and shed its bias late in its training (D8h), yet none of its differences tested so far carries that: fine-tunes of C49-sd with more length, a long clock, human-free loop decks or pilot-v2's own practice decks all made stronger players with the count within about a card (P12, P13, one seed each), and its ordered count code moves the count only where removing it breaks the judge (D8j, D8k). So P17 re-ran pilot-v2's own recipe from scratch, and on one seed it reproduced pilot-v2's late count (+3.76 over 393,000-474,000 games against pilot-v2's matched +3.25), while with full-width search over a calibrated leaf pilot-v2 and two human-free judges of its strength all price the lists within about 2 cards of their count (D8l, D8m, between), search removing most of the greedy players' Energy bias, so what should transfer to the deck builder is the searched player's judgement; V-free, the same recipe on random human-free decks, ended 2.32 cards above V-re over the window (+6.09, SE 0.40) but weaker on the lists' mirrors, so after the strength adjustment its verdict is between, no claim: the human card pool may carry part of pilot-v2's smaller bias, or V-free's weaker play may; Evan has since made the game untimed (12-04), so P20, a timed-game row, was dropped and V7 first prices the lists untimed under four pilots on file; P7b, distilling A150's search over the recipe's own probe leaf, which D8n found prices the lists within about 2 cards, revived the zeroed moves but spread the policy at every read and ended between, its count within about a card of A150's, and long rounds add about 1.5 cards (D8i), which Evan's 12-04 answer (games untimed, a cap only an exploration aid) leaves for the learner to explain.

- **Log #1–1170 (A0–A5 before the relaunch; rolled up from six rolled-up summaries, kept in `notes/archive/readme-status-2026-11-19.md`).** The engine and environment cover the 2000 field and passed an oracle, outside card texts and the 2000 rulings, Phase B's engine plays two 2005 lists, and the meta level became one learned loop (99 decks, one pilot, one draft head, selection on real results). Every drafting lever tried on it (tournaments, leagues, gates, the round rule, entropy, margins, curricula, card tables, search in the loop) left the decks Energy-heavy, and the cause traced to the pilot, which prices nearly every Trainer below a basic Energy, decks itself out in long games and gives its tempo plays about zero probability, while the loop's own judge still ranks the human lists far above the decks its search reaches. The last plan's pilot rows (search targets, longer clocks, capacity, more training) were built on 11-11 but never launched because of a stale hold, and the project sat paused from 11-14.

- **Log #1171–#1235 (the relaunch and its first two days; rolled up from eight block summaries, kept in `notes/archive/readme-status-2026-11-30.md`).** Evan's relaunch cleared the queue and archived the old work; the charter splits the task into spec, judge, search and transfer, every suite passes and the baseline reproduces, and the agents hand off through the plan's `audit` and `priority` columns with a readout file per run. On the play level the search read its leaf from the wrong side (fixed, V4), the policy has zeroed the moves its own search prefers at 17% of searched decisions, and neither one-turn search, a wider root nor a second turn makes the lists a fixed point against their 4-Energy copies, whose deficit grows with the clock through the lists' own deck-outs under greedy play. On the deck level a price list from games carrying 10 random swaps prices single cards at half the SE with prices that add up to certified blocks, the old builder stood on an uphill of the lists' staples it never climbed, and the shuffle prices a deck's own cards for free, but the judge still values a basic Energy above most staples at any trained clock and the frozen value does not rank the cards a deck lacks.

- **Log #1236–#1299 (the Energy bias located in the judge's training; rolled up from eight block summaries).** Under the greedy starting pilot the human lists themselves want about 6 more basic Energy than their players chose, the size of the loop's whole excess (D8, D8b), and the pipeline checks pin the bias to the player rather than the bench: the engine replays C103's games exactly (V5), the bias is a preference for Energy over the lists' Trainers (D8e), it holds against the field and the mirror alike (D8g) and does not track Energy denial (D8f). The play-level chain does not remove it: the search's confident moves do win (P6), but training the policy toward them moves nothing or spreads it (P7: between) and leaves the count in place (D8b stage 2), full-width search itself still wants about 4 more (D8d), and longer clocks (P4) and practice on the lists (K1, BENCH arm 0) leave it too, with training runs' seed-to-seed spreads several evaluation SEs wide. The clearest lead is a judge: pilot-v2, a human-free lineage trained with deck-out wins paid 0 on decks of the lists' card names (a diagnostic judge only), carries half the bias, beats C49-sd and still plays as recorded (D8c, V6); on the deck level price-list cycles confirm only in steps of about four swaps (D7, D7b) and the luck reducers cut no noise (T1); and the runs now go through a queue, one at a time with Evan's 6 GB kept free, gated on the auditor's approval.

- **Log #1300–#1362 (what pilot-v2 has that C49-sd lacks: practice, length, clock and counting each ruled out at one seed; rolled up from eight block summaries, kept in `notes/archive/readme-status-2026-12-01.md`).** pilot-v2, the human-free judge trained with deck-out wins paid 0, prices every count bench nearer the lists and almost never decks out (P11), and its bias fell late in its own training (D8h: +7.03 cards at iteration 99, +2.87 at 349), while a price-list climb from a loop deck still heads for the Energy-heavy shape under it (D9b), about half of that drift coming from the loop field (D9c) and a further 1.5 cards from long rounds, a question of the spec for Evan (D8i). Fine-tunes of C49-sd's recipe for 150,000 more games each made clearly stronger players (0.66 to 0.75 against C49-sd) but left the lists' Energy count within about a card: more length (P12 arm A, -0.98, SE 0.54), a long clock that taught deck management (arm T), human-free loop decks with 2.3 times the draw engines (P13, -0.83 against A) and pilot-v2's own practice decks (arm D, -0.57), and removing pilot-v2's ordered count code at inference moved its count only where it broke the judge (D8j, D8k), so counting is not the lever either and P14 waits at priority 3. Research's branch, written before the reads, therefore puts from scratch first: P17 re-runs pilot-v2's own recipe from scratch, asking first whether its smaller bias reproduces at all (if not, A3 goes to Evan), and is built and waiting for the auditor, while runs go through a one-at-a-time queue with Evan's 6 GB kept free, which cost about 6 hours overnight while the neuro project held the memory and GPU.

- **Log #1363–#1426 (P17 reproduces pilot-v2's smaller bias from scratch; searched judges price the lists near their count; V-free and P7b under way; rolled up from eight block summaries, kept in `notes/archive/readme-status-2026-12-02.md`).** P17 re-ran pilot-v2's recipe from scratch on a new seed and today's engine: V-re rose and fell like pilot-v2, its single readouts swinging up to about 2 cards so that readings moved to means, read between at 273,000 games and, continued, read reproduced at 474,000 (window mean +3.76 against pilot-v2's matched +3.25, stronger than pilot-v2 at 0.724 against C49-sd), its count falling late in one step as D8h2 showed pilot-v2's had. At the judge ladder's top rung, full-width search over a calibrated leaf priced the lists within about 2 cards of their count for pilot-v2 (D8l) and for two human-free judges of its strength (D8m), both between, with 4 more level with the lists' count and 4 fewer clearly below, while searched C49-sd still wants 4 more, so research reads the bias as mainly the greedy policy's and the transfer to the deck builder as needing the searched player's verdicts. V-free, the same recipe on human-free matchups, now asks whether it needs the human card pool (+5.89 at 40,000 games, read on its 393,000-474,000 mean against V-re's +3.76), and P7b, rebased on A150 after its first runs on C49-sd were void through a refit bug, asks whether distilling a searched judge carries its judgement into the greedy count, both running only as Evan's 6 GB allows and V-free keeping priority.

- **Log #1427–#1434 (P7b's control loses strength on A150, so P7b holds for P7c's leaf check; V-free's early curve).** P7b's first launch on A150, in a RAM gap V-free could not use, built A150's held-out buffer (its search's choice outside its policy's top 4 at 25.6% of searched decisions, C49-sd 17%, at a median probability of 3.6e-6) and passed its smoke check, but its control arm fell to 0.402 against A150 in 8 iterations with its stage's head failing calibration on fresh games, so P7b is held (#1427, #1428). A code read found A150's optimizer state and LR carried as in P12 and the control's command P12's but for the seed, the outcome head entering the update only as the search's leaf through the distillation targets, so P7c, approved and built to run ahead of P7b in the next RAM gap or after V-free, reruns the control with that leaf held fixed and with the recipe's own leaf (#1429-#1432). V-free meanwhile trains without stops since Evan left, its count rising to +7.34 and +7.74 at 80,000 and 120,000 games while its strength against C49-sd fell back to 0.246 where V-re's had climbed to 0.467, interim readings before the late window its verdict reads (#1433, #1434).

- **Log #1435–#1442 (V-free's verdict line gains a strength reading; P19 written; P7c finds P7b's seat leaf at fault).** With V-free's count rising and its strength flat on the lists' cards before its window, research wrote into P17's band that the verdict prints V-free's strength beside its count, an R-pool with V-free weaker than V-re by more than the head-to-head A/A spread (0.0848) reading the pool's effect as running at least partly through competence on the lists' own cards, which implementation built and checked, and on the auditor's A229 research wrote P19, pilot-v2's recipe from scratch on the human-free loop's 3,905 decks, to run only on an R-pool verdict (#1435, #1436, #1438-#1440). V-free swung level with V-re at 160,000 games (+6.36, 0.407 against C49-sd) and sat 1.06 above it at 200,000 (+7.03, SE 0.46), where both earlier runs of the recipe held before their late falls (#1437, #1441). P7c, run in a RAM gap V-free could not use, read R-leaf: with the recipe's own probe leaf the control kept A150's strength (0.505) where P7b's seat leaf, refit each iteration, pulled it to 0.402 and the same head held fixed to 0.468, between, so which part is no claim, and P7b's rerun leaf goes to research and the auditor (#1442).

- **Log #1443–#1450 (P7b moves to the recipe's own probe leaf behind D8n; Evan's overnight pause and his go; P19 built).** P7c read R-leaf, so every P7b arm now searches with the leaf A150 was trained with and counts a stage only while its control holds 0.47 against A150, and D8n, to price that probe-leaf search on the lists first, sits ahead of P7b in the interleave's P slot (#1443-#1446). Evan paused the GPU at 22:01 CT 12-02 with every run at a checkpoint (V-free at 224,759 games; D8n's first stage lost to a deadline bug, fixed), the machine slept overnight and took the controller and V-free's waiting chain with it, and on his go at about 11:03 CT 12-03 the coordinator re-armed the interleave and V-free trained again from iteration 141, its train phase running the GPU at 67-96% in bursts, an approved command whose only clean cap is a power limit, Evan's call (#1447-#1449). P19, V-free's command on the human-free loop's 3,905 decks, is built and checked with no game and waits for V-free's R-pool verdict, and a relaunch of P17's chain now re-reads once instead of once per passed threshold, about 12 minutes saved at 200,000 games (#1450).

- **Log #1451–#1458 (V-free toward its window: swinging, level with V-re to +2.6 above it, and growing stronger; a strength adjustment and row P20 written for the verdict).** Since the restart V-free read +5.72, +5.47, +7.11 and +6.41 at 240,000-353,000 games, +0.31 to +2.61 above V-re at equal games, its single readouts swinging by up to 1.6 cards as V-re's and pilot-v2's did, while its strength against C49-sd rose at every readout (0.41 to 0.50, V-re 0.58-0.66) and the lists' bench games under it twice ended by deck-out at 5-6% (#1451-#1452, #1457-#1458). On the auditor's A233 call research gave the strength confound a number, about 0.5 card per 0.1 of head to head, which V-free's verdict now prints beside the raw lead, reading between, no claim where the two disagree, and found that C49-sd's recipe was never trained to where V-re fell, having priced the lists like pilot-v2's at every matched budget (#1453-#1455). Row P20 continues C49-sd's recipe from A150 to 474,000 lineage games on the charter's own timed game, approved with post-fix games printed, built and queued after D8n and P7b by default (#1454, #1456).

- **Log #1459–#1463 (P17 done: V-free reads between, no claim; P19 queued behind P20).** V-free's window read +7.28, +5.41 and +5.57 at 393,000-474,000 games, a mean of +6.09 against V-re's +3.76, a raw lead of +2.32 (SE 0.40) past R-pool's +1.35, but V-free stayed weaker on the lists' mirrors (0.5125 against 0.7155 against C49-sd), and the strength-adjusted lead, +1.31, falls between the bands, so by the rule written before the window P17's verdict is between, no claim (#1459, #1462-#1463). Research set P20 before P19 on any verdict, with no go for P19 on between until P20 reads, and implementation queued P19 after P20 in the interleave, which launched D8n the moment V-free ended (#1460-#1461, #1463). The lists' bench deck-outs swing in both arms, so #1458's V-free-only lead was withdrawn, though V-free's ran higher at all three window readouts (0.071-0.145).

- **Log #1464–#1471 (V-free's lead read by game ending; D8n bounds the search; P7b's distillation spreads the policy).** Most of V-free's 2.32-card lead sits in games that end by knockout or Prizes, since deck-outs carry about a quarter of it, and D8n found A150's full-width search over the recipe's own probe leaf bounded within about 2 cards of the lists, much nearer than its greedy play (#1464-#1467, #1471). In P7b's first stage on that leaf both clips moved real search pushes into the policy at both seeds, but its entropy rose 0.63-0.72 nat and its strength fell, c = 5 at seed 1 stopping under 0.45 (#1468-#1469). The spread replicated at seed 2, so research proposed P7d's dead band and the auditor approved it behind an offline gate (#1470-#1471).

- **Log #1472–#1479 (P7d's gate skips G and P7e is queued; P7b's stage 2 spreads at every read; Evan's pause and go).** P7d's offline gate, a collection pass on P7b's own decisions with no training, found the evidence-scaled target already sharper than the policy where it acts, so the dead band cannot fix P7b's spread and G was skipped, while P7e, a no-training readout of which decisions the spread lives on, was approved, built and queued between P7b and P20, with the queue file's P7b and P14 lines closed so only the interleave launches (#1472-#1476). P7b's stage 2 read for all five runs: c = 20 spread at both seeds (+0.66 and +0.69 nat) and stopped at seed 1 (0.3908 against A150), and c = 5 on its one stage-2 seed again revived the zeroed moves (mass 0.0875) but spread the policy (+0.6732 nat), the R-spreads-anyway pattern in an unattended round's reading, its count band two benches short (#1478). Evan paused the GPU at 17:22 CT 12-03 with P7b's count bench saved at a body boundary, a user logoff at 19:08 (not a restart, as #1478 first read it) took P7b's waiting chain and the interleave controller with it as the 12-02 pause's sleep did, losing nothing, and on his go at about 10:33 CT 12-04 the coordinator re-armed the interleave, which resumed P7b's count benches from their cells (#1477-#1479).

**Recent (log #1480–#1485).** Evan ruled the game untimed, ending by deck-out, with any move or turn cap only an exploration aid, gave the neuro project the GPU when both want it, capped the GPU at 250 W (191 W drawn under P7b's bench) and made commits automatic, pushes still waiting for his go (#1480), and the coordinator built him a local page to play any of the 24 lists against A150 in the browser, its checks passed (`f1bb965`, #1485). Research rewrote charter T4 and the Spec row to match (a training cap is a truncation the learner bootstraps through, a default taken), dropped P20 because it trains and judges on the round-rule game, and proposed V7, an untimed count bench of the four pilots on file, since none of them trained on the new game; P19 stays gated and ended at its gate with no game (#1483, #1484). On the old clock 20-45, P7b ended between, no claim: 16 iterations of distilling the probe-leaf search spread the policy at every read while every arm's count stayed within about a card of A150's +5.36 (c = 5 at its one stage-2 seed -0.53 cards, SE 0.56, beside its control; #1481), and P7e put that spread on the searched decisions, 0.56-0.89 nat against at most 0.15 on prompts, those whose best move was already in the policy's top 4 nearly as much as the rest (#1482).

**Next:**

1. V7 (proposed, priority 1): D8c's count bench untimed on C49-sd, A150, V-re and V-free, with a 20-45 reproduce check first; built and launched once the auditor approves (or 60 minutes after research's ask with no word), its untimed pipeline check counting games cut by the engine's 5,000-step limit (#1483). Nothing runs meanwhile: P20 is dropped, P19 gated (#1483).
2. P19: research rewrites or drops it after V7, since its recipe pays deck-out wins 0 and row 141's game doesn't; P14 and P16 need rewriting on the spec's game before any launch (#1483).
3. What spreads the policy under distillation, for research and the auditor: P7b spread it at every read (#1481), and P7e puts the spread on every searched decision, not only those with a zeroed move (#1482), so a cap on the push toward zeroed moves is not research's next row; the line waits for V7's base pilot on the untimed game (#1484).
4. Evan's answers of 12-04 (requests row 141, #1480): charter §4 T4 now defines the game as untimed, a move or turn cap only an exploration aid, and the open rows were re-checked against it (#1483, #1484); neuro has the GPU first; the power limit is 250 W until the next reboot. Still his: pushes (commits are automatic; `a6b34ee` is not pushed), and P13's arm G, practice on C156's copy-concentrating generator, which runs only on his word (A145; explained in chat 12-04). `notes/design.md` §P, §D and §T are there to read; `ar/` is archived (say "restore ar").
<!-- status:end -->

---

## The problem: three decisions stacked

| Level | Decision | Horizon | Learned by | Signal |
|---|---|---|---|---|
| **Move** | Which card, which target, which search pick | One prompt | Policy network over the legal candidates | Policy gradient and value from the game level |
| **Game** | How to pilot a fixed 60-card deck under hidden information | ~135 actions per game in this format | Self-play against a population of opponents | Win or loss |
| **Metagame** | Which deck to bring, given what everyone else brings | One tournament field | A deck-edit policy inside a PSRO loop | The matchup table produced by the game level |

Card metagames are non-transitive (rock–paper–scissors on top of raw power), so the target at
the top level is an **equilibrium mixture of decks, not one best deck**. The three levels are
coupled: play skill decides which decks look good, and the decks in the field decide which
play skills matter.

**Ground truth.** Archived tournament results are the answer key. The agent drafts its own meta
from random decks on the full card pool and never sees the archived lists; its meta is what it
knows about decks. An agent that lands on what humans actually played has shown something that
win rates against its own checkpoints cannot. Human metagames are not equilibria, so matching
meta *shares* is not the goal. The comparison has three tiers (`rl/answer_key.py`):

1. **Staples:** cards nearly every top deck plays, at near-fixed counts. In the 2000 field,
   Professor Oak is in 24 of 24 lists, and Double Colorless Energy, Gust of Wind and Computer
   Search in 23. These hardly depend on the opponent, so the agent's decks should agree even
   where the archetype mix differs. Scored by inclusion, and by count within one copy. Staples
   such as Gust of Wind and Energy Removal only earn their slot under a pilot that uses them
   well, so this tier also tests play.
2. **Archetypes:** does each archived archetype appear in the agent's equilibrium support, by
   card overlap with the archived lists?
3. **The meta:** the counter table (each deck's best counter, with its win rate and how
   exploitable the deck is) and matchup directions, checked against era write-ups.

---

## Why start in 2000

| | July 2000 STS (Base–Rocket) | Worlds 2005, San Diego (EX Ruby & Sapphire–EX Emerald) |
|---|---|---|
| Card pool in ryuu-play | **Complete**: every card in the field is implemented and verified | Partial: 3 of the 9 EX sets are in the engine (not yet verified); about 100 of the 139 card names in the season's archetype lists still need an implementation (see B1) |
| Distinct cards in the field | **56** (21 Pokémon, 26 Trainer, 9 Energy) | 139 card names across 19 archetype lists; nine EX sets plus POP Series 1 and promos in the format |
| Evolution | Three stacks in the whole field, max depth 2 | Deep lines, Rare Candy, many evolution engines |
| One player's full observation | **482 bits ≈ 60 bytes**; ~760–870 floats one-hot | Needs the scalable token representation |
| Recorded field | 24 top-8 lists across three age divisions | One archived list per archetype so far (ptcgarchive) and the four official 2005 World Championship decks; full top-cut lists not yet sourced |
| Mechanics | No abilities-era complexity, no EX/GX prize rules, no ACE SPEC | Poké-Powers and Poké-Bodies, Pokémon-ex (two Prizes), Dark Pokémon; all already in the engine. No ACE SPEC, no Lost Zone, no LEGENDs |

The 2000 format is small enough to iterate on in hours on one machine and real enough to have
an answer key. Its weakness is also clear: there is **one** recorded field, and it is
concentrated (Wigglytuff 10/24, Haymaker 7/24, 8 archetypes). It can answer "does the agent find
Wigglytuff and Haymaker?" well. It cannot validate a predicted distribution. That is why it is
the proving ground and not the end result.

**The rule for Phase A:** anything that must scale to Worlds (the token representation, the
deck-general policy, the PSRO loop, the evaluation protocol) gets proven on 2000 first, against
a simpler baseline it must match or beat.

---

## Plan

### Phase A — Proving ground: July 2000 STS California

#### A0. Engine covers the field — ✅ done

On the engine fork, branch `sts-2000-pool`:

- Fossil Ditto re-enabled, and its two open TODOs closed (copying passive Pokémon Powers, and
  offering copied in-play Powers). Mr. Mime's Invisible Wall and Muk's Toxic Gas now work
  through Ditto.
- A new Wizards Black Star Promos set with the two promos the field played: Mewtwo #3 and Mew #8.
- **Verification:**
  - All 24 archived decklists build and start a game.
  - 541 engine specs pass (25 new).
  - 68/68 targeted card-interaction tests pass.
  - 1,926 card-data field checks against pokemon-tcg-data, with 1 cosmetic mismatch.
  - 22/23 dated 2000-era rulings pass. The failure (T18, Mysterious Fossil as a starting Basic)
    doesn't affect this field.
- **Measured:**
  - The engine runs ~9 real games/s per core and scales near-linearly to 8 workers.
  - No first-player bias is detectable (seat A won 54.5% ± 5.8 over 288 mirror games).
  - SimpleBot, the bundled bot, costs ~30× the engine per move (0.6 games/s/core), so it is an
    evaluation floor, not a self-play opponent.

#### A1. Make the engine an RL environment — ✅ done

The engine was built for a websocket server, not for millions of headless games. It has no
legal-move enumerator: an illegal action throws, and the store restores a deep-cloned backup.

1. **Throughput fixes — ✅ done** (fork `888b385`).
   - Stop deep-cloning `state.logs` on every dispatch. It grew all game long, which made a game
     O(n²) in its length.
   - Cache the card order in `propagateEffect`, rebuilding it when a new card appears.
   - Measured **554 → 160 µs/action (3.5×), 18.7 → 64.6 engine-only games/s/core**, with the
     state identical to the old engine after every action over 300 seeded games
     (`notes/scripts/ryuu_engine_equivalence.js`).
2. **Legal-action enumerator — ✅ done** (`env/legal.js`). At every decision, list the candidate
   actions: play card, attach, evolve, retreat, use Power, attack, pass, and the options of
   every open prompt. Verify it against the engine: every enumerated action must be accepted,
   and a sampled non-enumerated action must be rejected. Verified against an exhaustive oracle
   (`env/oracle.js`) on every decision of 10,000 games: 0 mismatches.
3. **Observation encoder — ✅ done** (`env/encode.js`): 1,110 byte-exact features (12 slots ×
   54 plus hand, discards, unseen cards, counts) and 1,915 action ids. Hidden information stays
   hidden: the opponent's hand shows as a size, and prizes are unknown to both players.
4. **Environment API — ✅ done** (`env/env.js`): `reset(deckA, deckB, seed) → obs, legal` and
   `step(action)`. Seeded, so games replay exactly. Each worker process runs many games
   (`env/runner.js`).
5. **Training bridge — ✅ done.** *Decision:* rollouts in Node with ONNX inference
   (`env/rollout_worker.js`), training in PyTorch (`rl/train.py`), syncing weights each
   iteration.
6. **Housekeeping — ✅ done.**
   - Fix T18 (fork `fc4c8ec`, `Rules.fossilsAsStarters`).
   - Run the spec, interaction, rulings and decklist checks as CI (`.github/workflows/ci.yml`),
     plus the engine equivalence, env and enumerator checks.

**Exit:** a seeded, enumerated, encoded environment at ≥ 50 random-policy games/s/core, with
the enumerator verified on every action across ≥ 10k games. *Met: 0 mismatches over 10,000
games; 53.9 random-policy games/s/core (`env/tools/bench_env.js`).*

#### A2. Baselines and the evaluation ladder

- **Opponents:** random, a cheap heuristic bot, SimpleBot (floor), and a fixed-budget search
  bot as a relative scale.
- **Protocol:** every comparison is seat-swapped, with fixed decklists and confidence intervals.
  At 200 games the standard error is ~3.5 points.
- **Puzzles:** positions in this format with provable answers, such as lethal this turn,
  avoiding deck-out, and the right Energy Removal target.
- **Skill-ceiling baseline:** the full 24 × 24 matchup matrix and its Nash equilibrium **under
  SimpleBot**. This is the reference for how the discovered meta shifts as play improves.

#### A3. Game level, one matchup — ✅ done

PPO with a small self-play league, on the field's top two archetypes (Wigglytuff vs Haymaker),
using the identity-indexed encoding from A1.

**Exit:** beats SimpleBot by a clear, seat-swapped margin in both directions of the matchup, and
the result holds against held-out league checkpoints, not only its training opponents.

#### A4. Game level, every deck

1. **One deck-general policy**, conditioned on its own decklist and the opponent's, trained
   across all 24 archived lists.
2. **The scalable representation**, built here and required to match A4.1 before Phase B: card
   tokens, a verb head plus a pointer head over the legal candidates, and card embeddings built
   from card features and rules text.

**Exit:** beats SimpleBot with every deck; the trained-policy matchup matrix is stable across
reruns; and its matchup directions agree with era write-ups wherever those exist.

#### A5. Metagame level

![The A5 PSRO loop: population and real-game matrix, Nash, matchup model, swap search, confirmation with real games, piloting; each step marked built, partly built or planned](notes/schematics/metagame-builder.svg)

*The loop as of log #28 ([full page](notes/schematics/metagame-builder.html)). Since log #34, step 4 in the code is the restart search of `rl/search.py` (`rl/psro.py --builder games|model|value`); the PPO edit policy remains as `--builder edit`. Since log #65 the code is one loop instead (`rl/metagame.py`: per-agent draft heads trained on game results, `rl/draft.py`); the PSRO builder is at the `pre-simplify` tag.*

1. **Fixed population.** Nash over the trained-policy matrix of the 24 archived lists. Do
   Wigglytuff and Haymaker sit in the support? Compare against the SimpleBot equilibrium from A2.
2. **Deck builder: PSRO with a matchup model.** A deck population, its real-game matchup
   matrix and its Nash mixture. Each iteration:
   1. Solve Nash over the population's real-game matrix.
   2. Search card swaps (under the construction rules), ranked by the matchup model's predicted
      win rate against the Nash mixture, from several starting decks.
   3. Play real games for the top few candidates, add them to the population, refit the model.

   - **The matchup model** predicts P(A beats B) from both decks (mean of the token model's card
     embeddings, so unseen cards are covered) plus the pilot's value at the start of the game,
     v(A, B), averaged over ~16 opening hands (forward passes, no games). The value feature
     starts the model at the pilot's own judgment; it learns where the pilot is wrong, mostly on
     decks the pilot has not trained on. It is fitted on every real game played so far, and only
     ranks: every number that enters the matrix is from real games.
   - **Exploration**, by two mechanisms:
     - **Random restarts with varied edit budgets.** Each search starts from a fresh random
       legal deck or from a support deck, with a budget, drawn per search, on how many cards it
       may change: from 8 (refining a support deck) to 60 (a full rewrite). This decides where
       the search looks: many separate basins rather than one deck refined forever.
     - **Optimism under uncertainty.** The matchup model is a small ensemble (about 5, trained
       on resampled games), and candidates are ranked by mean + β × spread. Where the copies
       disagree is where the model has seen few games, so unusual decks get tried, and the bonus
       shrinks once their games are in. This decides which candidates get real games.
     - A new deck joins the population only if it differs from every existing deck by at least
       ~10 cards, so the population does not fill with near-copies.
   - **Is exploration working?** Cold starts from different seeds reach overlapping supports (by
     card overlap); new decks keep entering the support, and the share of the pool tried keeps
     growing; and the model's error on newly tested decks stays small. Disagreeing seeds with a
     stalled support mean explore more.
   - New decks get piloting time before their matchup row is trusted.
   - Left out unless plain search stops finding new support decks: an RL-trained edit policy,
     MAP-Elites, a rectified-Nash solver, exploiter episodes.
3. **Two pool sizes.** Develop on the 56 cards the field played, which leaks human card choice
   but is cheap. Make the actual claim on the **full legal Base–Rocket pool** (all legal promos
   are now in: Wizards Black Star Promos #1–#16, fork `64330a4`). Most of those ~233 cards are
   unexercised by tests, so a cold-start builder will find engine bugs and treat them as
   strategies; expand verification first.
4. **Counters.** For every deck in the agent's population, its best counter and that counter's
   win rate (the deck's exploitability), from the matchup matrix. Then a counter-deck search:
   the builder aimed at one opponent deck instead of the meta mixture, over the whole pool, with
   the matchup model proposing and real games confirming. It answers "what beats X best?",
   possibly with a deck no one played. The archived decks are also scored as held-out entries
   against the agent's equilibrium: how would each human list have fared in the agent's meta?

**Exit:** from a cold start on the full pool, scored with the three-tier answer key: the agent's
mixture plays the field's staples at near-field counts, archived archetypes appear in the
equilibrium support (by card overlap), and the counters and matchup directions agree with era
write-ups where those exist. The result replicates across seeds. The three age divisions serve as
rough replicates of the human field.

#### A6. Play knowledge feeds deck building

- Measure what the play network's start-of-game value adds to the matchup model (A5.2): the
  model with and without it, scored by prediction error on newly tested decks, and the value
  alone as the ranking.
- Reuse the play encoder's card-interaction weights to score candidate cards.

**Phase A exit gate**, all required before starting Worlds work in earnest:

- The token-pointer policy matches the identity-indexed one.
- Cold-start rediscovery succeeds on the full pool.
- The evaluation protocol and environment run unattended.

---

### Phase B — Full Worlds metagame

Phase B reuses everything from Phase A. What is new is the card pool, the scale, and the data.

#### B1. Target: Worlds 2005, San Diego

The 2005 World Championships (San Diego, August 19–21, 2005) were played in the Modified format:
EX Ruby & Sapphire, Sandstorm, Dragon, Team Magma vs Team Aqua, Hidden Legends, FireRed &
LeafGreen, Team Rocket Returns, Deoxys and Emerald, plus POP Series 1, the EX Trainer Kits and
Nintendo Black Star Promos 1–27. Wizards' four 2005 World Championship decks reproduce top
players' lists: Queendom (Jeremy Maron), Dark Tyranitar (Takashi Yoneda, a finalist), King of the
West (Michael Gonzalez) and Bright Aura (Curran Hill).

Chosen by measurement over Worlds 2011 (San Diego) and 2013–14. The card gap is about the same as
2011's, and 2005 needs no new engine mechanics.

- **Coverage, measured** (`notes/scripts/ryuu_coverage_season.py`, results in
  `notes/data/eval/coverage_2005.json` and `coverage_2011.json`; every card resolved to its
  printing through pokemon-tcg-data):

  | | 2005 | 2011 |
  |---|---|---|
  | Archetype lists (ptcgarchive) | 19 lists, 139 names | 13 lists, 111 names |
  | Names still to implement | ~100 (72%) | ~79 (71%) |
  | Copies buildable today | 362 of 1,140, +65 near-reprints to check | 334 of 780 |
  | Closest list | Zapdos/Moltres "Birds" 40/60 | Reshiram/Typhlosion 42/60 |
  | Full legal pool | 3 of 9 EX sets present, ~600 cards to go | ~35 cards of 6 sets present, ~600 to go |
  | New engine mechanics | none | Lost Zone, LEGEND cards |

  No list in either season is fully buildable yet. The most-played missing 2005 cards are
  Supporters and Trainers from the missing sets (TV Reporter, Steven's Advice, Rocket's Admin.,
  Swoop! Teleporter), Jirachi (Deoxys) and the Team Rocket Returns Dark Pokémon. "Different"
  (same name, different card) slightly over-counts, since a few are wording-only changes.
- **The engine's EX sets:** Ruby & Sapphire, Sandstorm and FireRed & LeafGreen are
  near-complete (about 109, 98 and 112 cards) but not yet checked against card data and
  rulings as the 2000 pool was.
- **2013–14, for comparison:** two archived Worlds Blastoise/Keldeo lists build 57 of 60 cards,
  but all of Team Plasma and Black Kyurem-EX are missing (`notes/tcg-rl-research-notes.md`).
- **Data:** the season's archetype lists (ptcgarchive, saved in
  `notes/data/2005-season-ptcgarchive/`) and the World Championship decks. Full Worlds 2005
  top-cut lists and placements are still to be sourced.
- **Legality:** build the 2005 legal pool from set codes. The current pool mixes sets that never
  coexisted, and an agent would invent decks no one could have played.

#### B2. Close the card gap with the Phase A verification pipeline

For every new card: card-data checks against pokemon-tcg-data, dated rulings tests, targeted
interaction tests, and every archived Worlds list as a regression deck.

#### B3. Scale

- The token representation carries over unchanged.
- Re-profile the engine on the larger pool and rerun the throughput budget before sizing PSRO.
  At 200 games per pair, one new row in a 40-deck population costs ~8,000 games.

#### B4. Game level, then metagame level on the Worlds pool

Same exit criteria as A4 and A5, measured against the archived Worlds top cut.

#### B5. Human evaluation

- Run the agent on a ryuu-play server against players who know the era (TCG ONE's Legacy format
  covers this pool).
- Use fixed archived lists, seat-swapped, ~200 games per opponent pool.
- The defensible claim is "beats experienced players on fixed lists within this pool."

---

## Risks

- **Play skill and the meta are coupled.** A weak pilot undervalues setup decks. Which
  archetypes appear as play improves is tracked as a result in its own right.
- **Engine bugs become meta bugs.** Archived lists double as regression decks, and the builder
  is only let loose on cards with test coverage.
- **One field in 2000.** The STS gives a single 24-deck field (STS New Jersey is a Gym-era format
  needing two unimplemented sets, 0/24 buildable). Phase A success means yes/no rediscovery,
  not distribution matching.
- **Human metas are not equilibria.** Rediscovery is the comparison; share percentages are not.
- **Worlds coverage.** "From scratch" claims in Phase B hold only for the buildable pool until
  B2 closes the gaps.

---

## Repository

| Path | Contents |
|---|---|
| `ryuu-play/` | Submodule: the engine fork, pinned to a commit on `sts-2000-pool`. Engine changes are committed there and the pin is bumped here. |
| `notes/charter.md`, `notes/plan.csv` | The governing charter (2026-11-29 relaunch) and the experiment rows, one varied setting each |
| `notes/progress-log.md` | Append-only log of finished todos, from which the Status section is summarized (volume 2; #1-1170 in `notes/archive/`) |
| `notes/archive/analysis-2026-10-06.md` | Analysis of logs #30-42 with a literature survey and the ranked next steps |
| `results/` | Headline results, one folder each with a README, data and the scripts to reproduce them ([index](results/README.md)); [2000s result #1](results/2000s-result-1/) is the A5.2 builder comparison |
| `notes/schematics/` | Diagrams of the system, as standalone HTML pages: `metagame-builder.html` (and the `.svg` shown under A5) is the A5 PSRO loop, marked built vs planned |
| `env/` | The RL environment: seeded game loop, legal-action enumerator and its oracle, encoder, env API, rollout runner and workers; `env/tools/` has the verification, test, benchmark and evaluation scripts |
| `rl/` | The learner: PyTorch models, ONNX export, rollout reader, PPO training (`python -m rl.train`) |
| `notes/archive/tcg-rl-research-notes.md` | The research log and RL design, including the comparison with [Pokemon_TCG_RL](https://github.com/SuryaSGit/Pokemon_TCG_RL) (v4) |
| `notes/three-level-rl-pitch.md` | The three-level (move / game / metagame) pitch |
| `notes/sts-2000-engine-check.md` | The 2000 verification report: coverage, throughput, profiling, state vector |
| `notes/data/` | The archived STS decklists (scraped from ptcgarchive.com), aggregated to CSV and JSON |
| `notes/scripts/` | The agents' launcher, the loop supervisor and the engine verification scripts (Node for the engine, Python for scraping and card-data checks); one-off experiment scripts are in `notes/scripts-archive/` |
| `notes/archive/`, `runs/archive-2026-11/` | Everything before the relaunch: the old method, ledger, plans, log, audits and runs (see `notes/archive/README.md`) |

`notes/data/cache/` (raw scraped pages and the pokemon-tcg-data download) is not committed;
`meta_aggregate.py` and `ryuu_card_data_check.py` rebuild it on first run. The three
`*_v4.py` / `dims_v5.py` probes (now in `notes/scripts-archive/`) expect a local Pokemon_TCG_RL checkout at a hard-coded path.

### Setup

Requires Node.js 18.19+ (developed on Node 24).

```
git clone --recurse-submodules https://github.com/AI-Alignment-UIUC/metagame-rl
cd metagame-rl/ryuu-play
npm install --workspace=packages/common --workspace=packages/sets --workspace=packages/simple-bot
npm run compile -w packages/common && npm run compile -w packages/sets
(cd packages/sets && npx jasmine-ts "tests/**/*.spec.ts")      # 541 engine specs
cd ..
node notes/scripts/ryuu_sts_decks_check.js        # 24/24 archived decks build and start
node notes/scripts/ryuu_rulings_tests.js          # 22/23 (T18 open)
```

The scripts find the engine at `ryuu-play/` by default; pass a path or set `RYUU_PLAY` to
point them elsewhere.

The environment and training (from the repository root):

```
npm install                                        # onnxruntime-node for the rollout workers
node env/tools/test_env.js                         # env API and encoder
node env/tools/verify_enumerator.js --games 200    # enumerator vs. the oracle
node env/tools/bench_env.js                        # random-policy games/s on one core
node env/tools/evaluate.js --x simplebot --y random --games 200
py -3 -m venv .venv && .venv/Scripts/pip install torch numpy onnx   # (CUDA build of torch from download.pytorch.org)
.venv/Scripts/python -m rl.train --run runs/try --matchup "Wigglytuff|Haymaker" --both-directions
```

## Credits

The engine and the ~900 card implementations are by keeshii and the ryuu-play contributors
(MIT). Card data was checked against
[PokemonTCG/pokemon-tcg-data](https://github.com/PokemonTCG/pokemon-tcg-data). Tournament data
is from [ptcgarchive.com](https://ptcgarchive.com/).

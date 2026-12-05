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
*Updated 2026-12-05.*

**Where things stand.** The engine and environment for the 2000 field are built and verified, but in 1,170 log entries before the relaunch no learned drafting loop reached the human lists: every one ended with more Energy and fewer Trainers. Since Evan's relaunch on 2026-11-29 [`notes/charter.md`](notes/charter.md) splits the task into four conditions tested alone, and [`notes/plan.csv`](notes/plan.csv) holds single-variable rows in stages of at most 30 minutes, handed between the agents through the plan. The bias sits in the judge, not the engine or the bench: under the starting pilot the human lists themselves want about 6 more basic Energy than their players chose (D8b), even full-width search on its value wants about 4 more (D8d), and the old loop did roughly what its judge asked. The clearest lead is pilot-v2, a diagnostic judge trained from scratch on decks drawn from the lists' own 52 card names, untimed and with deck-out wins paid 0, which halves the bias, prices every count bench nearer the lists and shed its bias late in its training (D8h), yet none of its differences tested so far carries that: fine-tunes of C49-sd with more length, a long clock, human-free loop decks or pilot-v2's own practice decks all made stronger players with the count within about a card (P12, P13, one seed each), and its ordered count code moves the count only where removing it breaks the judge (D8j, D8k). So P17 re-ran pilot-v2's own recipe from scratch, and on one seed it reproduced pilot-v2's late count (+3.76 over 393,000-474,000 games against pilot-v2's matched +3.25), while with full-width search over a calibrated leaf pilot-v2 and two human-free judges of its strength all price the lists within about 2 cards of their count (D8l, D8m, between), search removing most of the greedy players' Energy bias, so what should transfer to the deck builder is the searched player's judgement; V-free, the same recipe on random human-free decks, ended 2.32 cards above V-re over the window (+6.09, SE 0.40) but weaker on the lists' mirrors, so after the strength adjustment its verdict is between, no claim: the human card pool may carry part of pilot-v2's smaller bias, or V-free's weaker play may; Evan has since made the game untimed (12-04), so P20, a timed-game row, was dropped, and V7 found every pilot on file pricing the lists higher untimed, a game mostly ended by deck-out except under V-re, the diagnostic judge nearest the lists at +4.58, while the human-free V-free over-draws a thin deck about 4.5 times as often (P23), so P21 and P22 now test, from V-free, the spec's deck-out payoff and practice on level D's own drafted decks; P7b, distilling A150's search over the recipe's own probe leaf, which D8n found prices the lists within about 2 cards, revived the zeroed moves but spread the policy at every read and ended between, its count within about a card of A150's, and long rounds add about 1.5 cards (D8i), which Evan's 12-04 answer (games untimed, a cap only an exploration aid) leaves for the learner to explain.

- **Log #1–1170 (A0–A5 before the relaunch; rolled up from six rolled-up summaries, kept in `notes/archive/readme-status-2026-11-19.md`).** The engine and environment cover the 2000 field and passed an oracle, outside card texts and the 2000 rulings, Phase B's engine plays two 2005 lists, and the meta level became one learned loop (99 decks, one pilot, one draft head, selection on real results). Every drafting lever tried on it (tournaments, leagues, gates, the round rule, entropy, margins, curricula, card tables, search in the loop) left the decks Energy-heavy, and the cause traced to the pilot, which prices nearly every Trainer below a basic Energy, decks itself out in long games and gives its tempo plays about zero probability, while the loop's own judge still ranks the human lists far above the decks its search reaches. The last plan's pilot rows (search targets, longer clocks, capacity, more training) were built on 11-11 but never launched because of a stale hold, and the project sat paused from 11-14.

- **Log #1171–#1235 (the relaunch and its first two days; rolled up from eight block summaries, kept in `notes/archive/readme-status-2026-11-30.md`).** Evan's relaunch cleared the queue and archived the old work; the charter splits the task into spec, judge, search and transfer, every suite passes and the baseline reproduces, and the agents hand off through the plan's `audit` and `priority` columns with a readout file per run. On the play level the search read its leaf from the wrong side (fixed, V4), the policy has zeroed the moves its own search prefers at 17% of searched decisions, and neither one-turn search, a wider root nor a second turn makes the lists a fixed point against their 4-Energy copies, whose deficit grows with the clock through the lists' own deck-outs under greedy play. On the deck level a price list from games carrying 10 random swaps prices single cards at half the SE with prices that add up to certified blocks, the old builder stood on an uphill of the lists' staples it never climbed, and the shuffle prices a deck's own cards for free, but the judge still values a basic Energy above most staples at any trained clock and the frozen value does not rank the cards a deck lacks.

- **Log #1236–#1299 (the Energy bias located in the judge's training; rolled up from eight block summaries).** Under the greedy starting pilot the human lists themselves want about 6 more basic Energy than their players chose, the size of the loop's whole excess (D8, D8b), and the pipeline checks pin the bias to the player rather than the bench: the engine replays C103's games exactly (V5), the bias is a preference for Energy over the lists' Trainers (D8e), it holds against the field and the mirror alike (D8g) and does not track Energy denial (D8f). The play-level chain does not remove it: the search's confident moves do win (P6), but training the policy toward them moves nothing or spreads it (P7: between) and leaves the count in place (D8b stage 2), full-width search itself still wants about 4 more (D8d), and longer clocks (P4) and practice on the lists (K1, BENCH arm 0) leave it too, with training runs' seed-to-seed spreads several evaluation SEs wide. The clearest lead is a judge: pilot-v2, a human-free lineage trained with deck-out wins paid 0 on decks of the lists' card names (a diagnostic judge only), carries half the bias, beats C49-sd and still plays as recorded (D8c, V6); on the deck level price-list cycles confirm only in steps of about four swaps (D7, D7b) and the luck reducers cut no noise (T1); and the runs now go through a queue, one at a time with Evan's 6 GB kept free, gated on the auditor's approval.

- **Log #1300–#1362 (what pilot-v2 has that C49-sd lacks: practice, length, clock and counting each ruled out at one seed; rolled up from eight block summaries, kept in `notes/archive/readme-status-2026-12-01.md`).** pilot-v2, the human-free judge trained with deck-out wins paid 0, prices every count bench nearer the lists and almost never decks out (P11), and its bias fell late in its own training (D8h: +7.03 cards at iteration 99, +2.87 at 349), while a price-list climb from a loop deck still heads for the Energy-heavy shape under it (D9b), about half of that drift coming from the loop field (D9c) and a further 1.5 cards from long rounds, a question of the spec for Evan (D8i). Fine-tunes of C49-sd's recipe for 150,000 more games each made clearly stronger players (0.66 to 0.75 against C49-sd) but left the lists' Energy count within about a card: more length (P12 arm A, -0.98, SE 0.54), a long clock that taught deck management (arm T), human-free loop decks with 2.3 times the draw engines (P13, -0.83 against A) and pilot-v2's own practice decks (arm D, -0.57), and removing pilot-v2's ordered count code at inference moved its count only where it broke the judge (D8j, D8k), so counting is not the lever either and P14 waits at priority 3. Research's branch, written before the reads, therefore puts from scratch first: P17 re-runs pilot-v2's own recipe from scratch, asking first whether its smaller bias reproduces at all (if not, A3 goes to Evan), and is built and waiting for the auditor, while runs go through a one-at-a-time queue with Evan's 6 GB kept free, which cost about 6 hours overnight while the neuro project held the memory and GPU.

- **Log #1363–#1426 (P17 reproduces pilot-v2's smaller bias from scratch; searched judges price the lists near their count; V-free and P7b under way; rolled up from eight block summaries, kept in `notes/archive/readme-status-2026-12-02.md`).** P17 re-ran pilot-v2's recipe from scratch on a new seed and today's engine: V-re rose and fell like pilot-v2, its single readouts swinging up to about 2 cards so that readings moved to means, read between at 273,000 games and, continued, read reproduced at 474,000 (window mean +3.76 against pilot-v2's matched +3.25, stronger than pilot-v2 at 0.724 against C49-sd), its count falling late in one step as D8h2 showed pilot-v2's had. At the judge ladder's top rung, full-width search over a calibrated leaf priced the lists within about 2 cards of their count for pilot-v2 (D8l) and for two human-free judges of its strength (D8m), both between, with 4 more level with the lists' count and 4 fewer clearly below, while searched C49-sd still wants 4 more, so research reads the bias as mainly the greedy policy's and the transfer to the deck builder as needing the searched player's verdicts. V-free, the same recipe on human-free matchups, now asks whether it needs the human card pool (+5.89 at 40,000 games, read on its 393,000-474,000 mean against V-re's +3.76), and P7b, rebased on A150 after its first runs on C49-sd were void through a refit bug, asks whether distilling a searched judge carries its judgement into the greedy count, both running only as Evan's 6 GB allows and V-free keeping priority.

- **Log #1427–#1487 (V-free reads between; distilling the search spreads the policy; Evan makes the game untimed; rolled up from eight block summaries, kept in `notes/archive/readme-status-2026-12-04.md`).** V-free, pilot-v2's recipe from scratch on human-free decks, rose and swung like V-re and ended its window 2.32 cards above it but weaker on the lists' mirrors, so after the strength adjustment written before the window its verdict is between, no claim, most of the lead sitting in games ended by knockout or Prizes, and P19 and P20 were written to follow it. On the play level P7c traced P7b's lost strength to its refit seat leaf, D8n found A150's full-width search over the recipe's own probe leaf pricing the lists within about 2 cards, and P7b, distilling that search, revived the zeroed moves but spread the policy at every read (on the searched decisions, P7e found, not the whole network) and left every arm's count within about a card of A150's, ending between. Evan paused the GPU twice, each time the waiting chains dying with the session and the interleave relaunching them on his go with nothing lost, and on 12-04 he made the game untimed, so research dropped P20, a timed-game row, rewrote charter T4, and V7 now prices the lists untimed under the four pilots on file.

- **Log #1488–#1495 (the untimed game read: deck-out games, V-free's over-drawing, and the first run on the spec's game).** V7 priced the lists untimed under four pilots and read between, no claim, yet every pilot priced about a card more Energy than at 20-45; the human-free pilots' games ended mostly by deck-out (59-75%) while V-re's ended by Prizes, untimed games cost about 1.3 times the decisions with none cut, and since V-re practised on the lists' card names and V-free trained off the spec's payoff, the human-free base on the spec's game is P21's U1 (#1488, #1489, #1492). The auditor approved P21 (deck-out wins paid 1 against 0) and P22 (the loop's drafted decks against random ones at the spec's payoff), P22's gate passed at 0.0859 against 0.0430, and P23 read between: V-free thins a deck of 7 or fewer cards about 4.5 times as often as V-re when it could hold and reaches one more often, 74-79% of its extra deck-out losses carrying such a play, so research reads its side as over-drawing, with A150 keeping attrition open (#1490, #1491, #1493, #1494). A three-arm timing pilot, sized by research's linear RAM estimate and run outside loop.py, took free RAM to 0.2 GB and killed Evan's play-vs-bot server, so P21 and P22 now train their arms in turns, launched 12:05 CT (#1495).

- **Log #1496–#1503 (deck-out play on the spec's game: P24 built, P21/P22's first stage, Evan's Trainer root-cause rows).** Research's linear RAM estimate was corrected to a measured 4.6-5.0 GB an arm, so P21/P22 trains its arms in turns, and P24, approved with three changes and built, asks at V-free's thin-deck draws whether holding back pays under its own play and whether its value knows it, each line scored under the spec's payoff and V-free's own (#1496-#1499). P21/P22's first stage, about 9,000 games an arm, moved neither count beyond 2 SE (U1 minus U0 -0.33, L1 minus U1 -0.59 cards) but cut the lists' bench deck-out share under both treatments, 0.099 under the spec's payoff against SE 0.006 (#1500). Evan beat A150 on the play page and saw it hold Computer Search, so his three causes became four approved evaluation-only rows ahead of P24, which waits until they and the training run end: P25 the plumbing to the loss, P26 an identity swap banded on the within-state spread, P27 the value's one-step preference by card with the untimed V-free beside for a fourth cause (A150's clocked training), and P28 Computer Search with good picks against the bot's, chosen on disjoint re-deals (#1501-#1503).

- **Log #1504–#1511 (Evan's Trainer question narrowed to valuation; the spec's payoff and the loop's decks read null on the price).** Of Evan's three causes for A150 holding its Trainers, implementation and representation are ruled out: the plumbing is clean to the loss, with choices inside a Trainer trained at their game rate, and the network's score for the move shifts a median 4 nat across Trainer identities, yet it ranks Computer Search 21st of 42; P27 then found A150's own one-step value preferring a Trainer play at about half its Trainer-legal decisions while the policy gives it a median 0.002, the gap on PlusPower, Item Finder, Lass and Gust rather than Computer Search, which its value mostly agrees to hold, and V-free, trained untimed, zeroing far less (#1504, #1506, #1507, #1511). P21 and P22 read R-none and R-no-practice at about 26,000 games: the spec's payoff cut the lists' bench deck-outs at every stage and made a player that beat U0 0.6306, winning 71% of deck-out races, and the loop's decks taught closing by Prizes, but neither moved the price, so U1 is the human-free base on the spec's game and strength there does not carry the count (#1505, #1508, #1509, #1510). P19, 8 hours from scratch, stays gated until P24 and P28 say whether the lever is the play or the training data (#1508).

- **Log #1512–#1519 (Evan's Trainer question answered for A150; thin-deck restraint pays; the searched judge on the spec's game launched).** A150's own value prefers the tempo and recovery cards its policy zeroes (PlusPower, Item Finder, Lass, Gust), a preference that survives a held-out check, while Computer Search, the card Evan saw held, is held rightly under its own follow-up, costing about 3 points of win rate when played whether the bot or its value picks what it fetches, so the lever is the play after the card, not the card (#1512-#1514). At V-free's thin-deck draws holding back pays about 3 points and its value leans that way only weakly, and with A150's case the day's strands met in charter T1 on the spec's game (#1515-#1517). D8o, U1 searching one step over its own value against U1 greedy on the untimed game, was approved with E fitted per arm and launched at 15:53; its searched arm does not replay game by game, so it pairs by deal (#1518, #1519).

- **Log #1520–#1527 (the searched judge fails on the spec's game; the human-free value passes up knockouts).** D8o read R-search-high at its first seed: searching one step over U1's own value prices the lists' Energy at +6.51 against greedy's +7.33 (-0.82, SE 1.05), though the searched player beats greedy 0.7567 and over-draws half as often, so on the spec's game the value itself misprices (#1520-#1523). P29 found why the lists' games run long: U1 passes up about a third of the one-turn knockouts it could know about, 1.6 per deck-out game with 3 Prizes still needed, and searching over its value passes up more (conversion 0.574 against 0.676, first knockout at turn 19.5 against 16.0), a stall that does not come from the deck-out payoff, since searched U0, paid 0, converts even less, 0.434 (#1524-#1526). P31, approved with S's choice recorded at each state, asks the auditor's rival: whether passing up the knockout is a fault or right play in this population, by playing take against decline to the game's end (#1527).

- **Log #1528–#1535 (declined knockouts traced to the population's long game; the search's leaf corrected; a two-turn judge proposed).** P30 found the deck-out payoff does not make U1 pass up knockouts (greedy U0 minus U1 -0.036, SE 0.016), and its searched arms for U0 and V-re turned out biased toward stalling, since the search scores minus the opponent's value at the end of the own turn, right only for U1's zero-sum payoff; research corrected its rows and a flag of its own that had rested on those arms (#1528-#1532). In D8o's head to head the searched side steers into deck-out races and wins 0.877 of them, and P31 found greedy U1's passed-up knockouts cost it 4-7 points while those its search also passes up tie, so the searched player closes well enough and prices Energy high because its long games are races it wins (#1530, #1533). D8p, approved with full deals on the deciding contrast and its band on the paired difference, asks whether two turns of lookahead price the lists near their count, splitting planning across turns from the population's stall equilibrium (#1534, #1535).

- **Log #1536–#1543 (search to two turns, the stall regime named, and a racer against the staller).** D8p's two-turn search read R-depth-high: the lists still want more Energy (+0.0476 on the +4 contrast) and closing does not speed up, and across greedy, one-turn and two-turn play the fitted price does not rise with strength (+2.95, +3.25, +2.21 on D8p's clamped grid), a band research first logged too early from a partial stage and corrected (#1536-#1538, #1540-#1542). Research wrote design §E, the archive's stall regime (S24, H03) met again on the untimed game, and put the clock to Evan as a fork with his untimed ruling kept by default; the auditor cleared a racing exploiter with A2 recast as a trend and asked for S2 first (#1538, #1539). S2 read familiarity: V-re, which practised on the lists' card names, beats U1 on the lists' mirrors 0.75-0.79, mostly by Prizes, while U1 beats V-re on human-free drafted decks in short bench-out games, so each pilot wins on the decks it knows (#1543).

- **Log #1544–#1551 (familiarity named as the judge's limit; the co-evolving design and its pilot; the familiar judge searched).** S2's familiarity read was taken as coupling (A4): the judge prices Energy-heavy the decks it never practised, so research replaced the exploiter with co-evolving seats (design §E.3c), its ceiling the familiar judge's own untimed price, about 1.7 of U1's 6.3 cards, its seats starting over the random generator's own Energy range, and its first step a deck-builder-only pilot, D10, with the drift read as sign counts across seats (#1544-#1550). D8q then found the familiar judge pricing the lists the same greedy or searched two turns ahead (about +2 on D8p's clamped grid, paired -0.09, SE 1.01), so neither familiarity nor depth closes the untimed gap (#1547, #1551).

**Recent (log #1552–#1558).** Research reads the remaining gap as the game's length: the judge family that priced near the lists at the clock does not clearly do so untimed, and its price rises with round length (D8i), so it sent Evan that evidence on his clock fork, keeping the untimed default (#1552). D10, level D's pilot under frozen U1 on the untimed game, climbed 8 rules-only seats for two cycles: every seat traded Trainers for Pokémon (Trainers down 7 to 12), basic Energy rose only in the two lowest seats (+2 each), and the seat that started at 33 basic Energy ended on top of the payoff matrix (0.729) where the low-Energy seats had led at the start (#1553, #1555). Its bands read no claim from the start decks (heavy by Trainers, spread by Energy) and spread from the cycle-1 decks, cycle 1's own spread being vacuous because every swap went to Pokémon (the auditor's A239, #1554, #1555). Research reads the matrix as the signal the band missed: after cycle 2 the seats rank almost exactly by basic Energy (Spearman about 0.95), so U1's Energy preference is intact and a coupled E-b would practise a population topped by a 15/9/36 deck; it offered the auditor a third cycle or a cheaper replay of the matrix at the round's cut as evidence for Evan's clock fork (#1556). The auditor's decomposition of that matrix showed the leaders winning by Prizes, Energy buying the attacks among these rules-only decks rather than a stall, so it dropped both and asked for E-b's first row: E-b1 (first written as T4), co-evolving seats from D10's playable decks against U1 continued on its own pool, banded against the familiar judge's +4.58, with a stall stop relative to each seat's start (#1557). The auditor approved it with two changes, implementation built it, and with the agents stopped since 02:12 CT an unattended round checked the build, wrote its record from the row and launched it at 10:08 CT (#1558).

**Next:**

1. E-b1, running from 10:08 CT 12-05 (#1557, #1558): co-evolving seats from D10's playable decks against U1 continued on its own pool, 4 seats, a cheap readout every stage (the first about 10:34 CT), drift checks after pairs 1 and 2, then the futility stop and the lists' E at pair 2 (about 12:40 CT, estimate) and the band at pair 4 against the familiar judge's +4.58; about 5 hours. The clock fork is with Evan (default untimed).
2. Evan's request row 144 is read (P25-P28, #1504, #1506, #1512, #1513): what to do with a value that prefers zeroed Trainer plays (P27) and a Computer Search that does not pay under the pilot's own follow-up (P28) is for research and the auditor. P21 and P22 are done, R-none and R-no-practice on seed set 1 (#1509).
3. P19 (the from-scratch test of the loop's pool, about 8 hours) stays gated until P24, P27 and P28 read, taken by default (#1508); P14 and P16 need rewriting on the spec's game before any launch (#1483).
4. What spreads the policy under distillation, for research and the auditor: P7b spread it at every read (#1481), and P7e puts the spread on every searched decision, not only those with a zeroed move (#1482), so a cap on the push toward zeroed moves is not research's next row; the line waits for V7's base pilot on the untimed game (#1484).
5. Evan's answers of 12-04 (requests row 141, #1480): charter §4 T4 now defines the game as untimed, a move or turn cap only an exploration aid, and the open rows were re-checked against it (#1483, #1484); neuro has the GPU first; the power limit is 250 W until the next reboot. Still his: pushes (commits are automatic; `a6b34ee` is not pushed), and P13's arm G, practice on C156's copy-concentrating generator, which runs only on his word (A145; explained in chat 12-04). `notes/design.md` §P, §D and §T are there to read; `ar/` is archived (say "restore ar").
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

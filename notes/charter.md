# Charter: the two-level task from first principles (relaunch, 2026-11-29)

**Status.** Written by the coordinating session at Evan's relaunch (`notes/evan-requests.md` rows 125-127, log #1171).
It governs until Evan revises it and replaces `notes/archive/method-2026-10.md`. §2's Spec row and §4 T4 were revised on
12-04 on Evan's ruling (requests row 141): the game is untimed. The old queue is cleared. Everything
before the relaunch is in the archive (§8): it is evidence to cite, never a list of things to resume. An old idea
comes back only as a new row of `notes/plan.csv` that one of this charter's questions calls for.

Read this file in full at every session start. §4 is a thesis, not a finding: the auditor's first job is to attack it.

## 1. Goal, ground truth, rules (Evan)

- **Goal.** A two-level RL agent, a player and a deck builder, that is given only the rules and a card pool and
  rediscovers the human metagame decks through self-play. Proving ground: the July 2000 Super Trainer Showdown (24
  lists, median 13.5 / 28 / 18 Pokémon / Trainers / Energy, 8 archetypes). Then Worlds 2005 and Magic, method unchanged.
- **Ground truth.** The human lists are assumed optimal. A consistent divergence (more Energy, fewer Trainers, one deck
  type) is a diagnosis of what the learning gets wrong. It is never something to code in.
- **Self-discovery.** Nothing human in anything that feeds the method: no human lists, no hand-written bots as
  opponents, no card-specific or card-type-specific moves (a search that adds "every Trainer play" to its candidates is
  one), no value tuned on the lists. Lists and bots are for evaluation and diagnosis. A bench may use a few human lists
  to test a component (row 96); nothing trained there seeds the method.
- **Game-agnostic.** Whatever is built must still make sense for Magic.
- **The game's definition** (clock, payoff at time) is Evan's call; see §4 T4 for the default taken.
- **Don't assume it works** (row 126). A result is built on a component only after that component's check has passed
  since the relaunch (the V rows of the plan). When a result strays from the reference, check the pipeline first.

## 2. The task

A deck is 60 cards from the pool under the construction rules. Two decks and two players give a game; write
u(a, b | player) for deck a's expected result against deck b when that player pilots both sides.

- **Level P (play):** learn to play any deck against any deck: a policy, a value, and whatever search uses them.
- **Level D (decks):** find the decks (a mixture, since card games are rock-paper-scissors) that are best responses
  to each other under u(·, · | the level-P player).

The human metagame is roughly what level D finds when u is the payoff of strong play in the game the humans played.
So four things must hold, and each is testable on its own:

| | Condition | Fails when | Test without the other level |
|---|---|---|---|
| **Spec** | The simulated game is the game as Evan defined it: the rules, untimed, ending by Prizes, knockout or deck-out (row 141, T4) | the lists are not best even under perfect play | the lists against their own small changes in the untimed game, under the strongest player we can afford |
| **Judge** | Under the play that scores decks, the ground-truth decks are near a fixed point | weak play prices skill cards below filler | lists against copies with k cards swapped (paired deals), by player strength |
| **Search** | Given such a judge, level D reaches decks that strong from random starts within its game budget | the signal per game is too noisy, or good decks sit across a valley | best response to a fixed field with a frozen judge, regret against the lists' score (evaluation only) |
| **Transfer** | What level P knows makes level D cheaper | each deck decision costs thousands of games | games needed to detect a planted card effect, with and without the play-level signal |

The coupled loop (both levels learning together) is run only after each level passes its own bench.

## 3. What 1,170 log entries established that constrains the design

Numbers are from the archived log (entry in brackets) unless marked. "Fact sheet" means read from the code on 11-29.
Facts 2-5, 8 and 9 were corrected at 19:10 on 11-29 after the auditor's A211, which found several overstated or
measured on other pilots than C49-sd. Until row P0 re-measures them on C49-sd they are leads, not ground to build on.

1. **The plumbing works.** On 11-29 all suites pass: 24/24 lists build, 23/23 rulings, 68/68 card checks, enumerator 0
   mismatches over 200 games, `rl.tests`, search and round-rule tests (log #1171).
2. **The game being played.** The round rule ends a game after T game turns, both players' turns counted; fewer Prizes
   left wins, a tie is a draw; rewards +1 win, +1/3 win at time, -1/3 draw, -1 loss, so a draw costs both sides (fact
   sheet, `env/game.js`). C49-sd trained at T drawn from 20-45 per deal, and the recorded bench numbers were judged
   at the same spread, 10 to 22 turns each, not at a fixed 20 as the old plan's baseline row said (implementation,
   11-29, from the archived `c193_run.py`; V2 puts both on file). There, 74.7% of the lists' games end on time and
   3.7% by Prizes under greedy play, 76.8% and 4.7% under one-turn search [#1134, deal seed 1; seed 2's time share is
   71.0%, #1142; each seed has 336 distinct deals, so the share's SE is about 0.017, not a binomial 0.006].
   The real event: one game, 20-25 minutes, 3/2/1/0 points; turns per round are not documented (`reports/2000 game
   pace sources.md`).
3. **A policy here zeroed the tempo plays (measured on other pilots, not C49-sd).** On a scripted fast line's moves,
   PlusPower is outside arm 0's top 3 on 528 of 528 (probability 0.000), Item Finder 99.5%, Computer Search 74%,
   evolving 46% [#606]. Oak or Bill is held and not played on 79-96% of the turns it is held [#511]. Pace is a weaker
   lead than first written: on the same deals the pilot wins in a median 14 own turns against the script's 11 (9 when
   its pieces arrive) [#606], and contested, the scripted line was slower than the pilot [#1144].
4. **The value knew what the policy didn't (two pilots, neither C49-sd).** One-turn search over the pilot's own value
   lifts Trainer-first lethal puzzles from 58-61% to 85-88% and PlusPower lethals from 31% to 81% on the lab-line
   pilot [ledger S10], and PlusPower at lethal states from 0.004 to 0.827 on arm 0 [#613]. The targets are the
   pilot's own value: reliable, not shown valid [#1148].
5. **Search-to-policy training lost on strength three times and was read once.** #103, #105 and #106 lost 37-79 Elo
   and stay failed [#1151]. C137, the one run on full-width targets (hard, margin-filtered, only where a Trainer was
   playable, a card-type trigger §1 rules out), stopped on an entropy signature later shown to be no kill, so it is
   unread [#618-623, #1147-1148]. C49's soft targets gained 55 Elo at one look and gave it back at the next [#172,
   #174]. #1147 shows only that the fit's plumbing works (train = test). The search itself looks at main-phase
   decisions only, takes the policy's own top k moves (4) as candidates, continues greedily to the end of the turn
   and reads the value there (fact sheet, `env/agents.js`): a move the policy has zeroed is never a candidate.
6. **Scale of play training.** C49-sd has 4,286,466 parameters; its last iteration held 567 games and 36,128
   decisions (fact sheet). Its lineage has seen on the order of 10^5 games (estimate: about 200 iterations at that
   size). The earlier lab line played about 10^6 games, about a quarter of them recorded for PPO (estimate from the
   defaults: 500 of 2,000 an iteration, about 480 iterations), with Trainer competence flat from iteration 160
   [ledger S10, S11]. So no pilot here has trained on more than a few 10^5 games, which keeps antithesis A1 open.
7. **Level D's signal is mostly noise.** Defaults: 99 decks, 2,000 games an iteration, each deck and its 4 candidates
   sharing about 40 games, so about 8 games per candidate (fact sheet, `rl/metagame.py`). A 3-card change is worth on
   the order of 1-2 points of win rate (estimate), which needs thousands of games to see. Selection noise and the
   winner's curse are established [ledger H24].
8. **Both a judge fault and a search fault are present.** Judge: the lists lose slightly to their own Energy-heavier
   copies, M_minus 0.4517 (SE 0.0063) under greedy play at a clock drawn from 20-45 (fact 2), and 0.4743 (0.0072)
   and 0.5008 (0.0069) under the archived one- and two-turn searches [#969, #979]. Those two are not plain search
   numbers: that search ran only where a Trainer was playable and added every legal Trainer play to the policy's
   top 3, on 2 re-deals (the cells' headers and C193's record; auditor, A213 addendum 1), a card-type rule §1 bars
   from the method. Plain top-4 search is first measured by V4. Their Energy-lighter copies lose more (M_plus 0.5877 / 0.5801): this
   pilot prefers Energy on both sides of the lists' count. Search: the lists sit far above the loop's decks under
   the loop's own judge (z 0.66-0.68 against 0.38 on 2,952 games, 19-22 of 24 in the top quarter [#1093]; head to
   head 0.74-0.86 [#1092]), yet the loop never reaches list-like decks. Seeded with the lists it keeps them only with
   turnover off; with turnover on they drift +2.6 Energy in 30 iterations [#1120].
9. **Longer games hurt the lists under the pilots measured (not C49-sd)** because they deck themselves: M 0.389-0.398
   at T 64-65 and 0.375-0.384 untimed against 0.49-0.50 at the cap, the copy winning 73% of deck-outs (arm 0, a
   6-Trainer swap on 4 lists) [#497]. Deck-outs were 1.6-1.9% of the W pilots' training games [#1130]; their draw
   rate is not flat by deck size (W s49: 0.285 at 10 cards or fewer, 0.212 above 30) [#1128].
10. **The existing transfer was never isolated.** The draft head reads decks through the pilot's frozen encoder; the
    ledger lists that as untested against not doing so (H35, as of 10-21: check the log before relying on this). The
    pilot's start-of-game value as the deck objective failed (H67, refuted).
11. **Inputs.** Both players see both full decklists. Attached Energy enters as one combined id, slot × 8 + copies,
    through an embedding (C49-sd has `slot_bind` off) (fact sheet).
12. **The search reads its leaf from the wrong side under the round rule (code reading 11-29, not yet measured).**
    `env/agents.js:442` scores a line by minus the opponent's value when the first decision past the horizon is the
    opponent's, which at horizon 1 is nearly always. That is right only in a zero-sum game. Under the round rule a
    game that ends on time pays +1/3 and -1, or -1/3 and -1/3: the two rewards sum to -2/3. So the searcher's score
    is its own value plus 2/3 × P(the game ends on time): it counts a win at time as a full win, a draw as +1/3 and
    a loss at time as -1/3, and loses the reason to finish games that the 3 / 2 / 1 / 0 points give. With 71-81% of
    games ending on time the offset is about half the value range. Every search-judged number and every search
    target since the round rule (#161) carries it; the two-turn search reads its own value at the leaf, so the step
    from one-turn 0.4743 to two-turn 0.5008 mixes depth with this (and both numbers come from the Trainer-triggered
    search of fact 8, so they say little about plain search either way). Row V4 measures the effect on plain search.

## 4. First-principles reading (thesis; to be attacked)

**T1. Level P should be policy + value + search inside the turn, trained toward the search.** A policy gradient
learns from what it samples; once a rarely-right play is at probability zero it gets no samples and no gradient, and
more games don't bring it back (fact 3, fact 6's flat line). Sequencing inside a turn (does +10 make this a knockout?)
is exact arithmetic the simulator does for free. So the player is the searched player, the policy is trained toward
search results whose root covers every legal move (or samples them with a floor), and the judge of decks is that
searched player. The record is against it so far (fact 5: three Elo losses, one unread run), and the rival reading
is that targets from a greedy continuation and a biased value hurt play whatever the root's width; fact 12 names
one such bias. So T1 is tested only after V4, on a search whose leaf is read from the right side.

**T2. Level D is a variance problem before it is a search problem.** A card's effect is about a point of win rate and
a game's outcome has a standard deviation of 50 points. The designs to compare are estimators, scored by games needed
to detect a planted effect: (a) coupled deals, where a swapped card sits at the same shuffle position, so games that
never draw it are identical; (b) the shuffle as a natural experiment: every game randomizes which cards are seen
early, so a card's early-draw effect is an unbiased per-card read from games already being played; (c) the value as a
control variate (luck adjustment, as AIVAT does in poker); (d) a matchup critic that pools all games across decks.

**T3. Transfer means "level-P knowledge cuts level D's games per decision"**, in three tiers of trust: the pilot's
play only (a, b); its value as an unbiased variance reducer (c); its value or encoder as a biased proposal ("what if I
had drawn X here"), which must be checked against paired swap results before the builder leans on it.

**T4. The game is untimed; a cap is only an exploration aid** (Evan, row 141, 12-04: "don't worry about the clock,
worry about the number of moves in the game. If it helps initially to limit it for exploration RL purposes, then do
so … the game does automatically terminate via deck out mechanic"; revised by research the same day, replacing the
clock-spread default of 11-29). The game ends by Prizes, knockout or deck-out; a player who cannot draw loses; there
is no payoff at time. Every judge and every ground-truth readout is untimed. A turn or move cap may be used in
training if it helps learning. Default taken (row 115; to veto, say so in the plan's audit column): a capped game is
a truncation, not an end. The learner takes no reward at the cap and bootstraps from its own value there, so the
cap changes how far credit travels, not which game is won (the usual treatment of time limits in RL, Pardo et al.
2018; cited from memory, not read). The encoder sees the game turn, not turns left to a cap (`env/encode.js:134`), so
the value cannot learn the cap itself. Two conditions (the auditor, A235 note 10:51 CT 12-04):
(1) deck-out is how this game ends, and a 60-card deck runs dry at about 47 own draws, so a cap below that horizon
truncates every deck-out and the learner never receives the deck-out result the Energy gap is about. Any training row
with a cap prints the share of its games truncated and the share ended by deck-out, and its cap either sits above the
lists' deck-out lengths V7 prints or is lifted on a schedule written in the row. (2) One rule for every limit,
`env/game.js`'s MAX_STEPS 5,000 included: in training a truncation; in a bench a cut game is excluded and counted,
never scored as a draw. The round rule's payoff (+1/3 a win at time, -1/3 a draw) is out of the spec,
and with it fact 12's bias: untimed, the two sides' rewards sum to zero. The Energy rise with game length (D8i: +2.72
at T 20, +2.87 at 20-45, +4.35 at T 64 under pilot-v2; S0b: M_minus 0.4994 at T 20 to 0.4012 at T 64; C49-sd untimed
57% deck-outs [archive #221]) is for the learner to explain, not a spec question. Closing games and managing the deck
are skills the player must learn, so long games belong in the training games. The cost to watch is moves per game:
it sets games per hour and how far credit must travel.

**Antitheses to keep open.** (A1) The pilot is simply undertrained or too small: the same PPO with the whole machine
would get there. (A2) It is the spec, not the player: under any player the lists are no fixed point in this game.
(A3) The lists are optimal only for human-like play, not strong play. If the evidence goes there it is Evan's call.
(A4) A shared pilot can't judge decks it never practiced, so level D fails for coupling reasons whatever its estimator.
(A5, the auditor's, A211) Reach, not variance: the lists are a distant peak whose neighbourhood slopes the wrong way
under this judge (fact 8), cleanly separated from the loop's decks, so sharper local estimators only reach the
Energy-heavy deck sooner and level D needs moves over card content first. Row D0 splits A5 from T2.

## 5. How we work

1. **Verify, then build** (V rows first; §1).
2. **One variable per experiment.** Same start, deals, judge, machine share and budget in every arm, a concurrent
   control, 2 seeds. A row that varies two things is split.
3. **Quick first.** A stage is 30 minutes at most, with a readout and a stop rule. Cheapest layer first: stored games,
   then evaluation only, then a small training task, then the loop. Longer work is a chain of 30-minute stages.
4. **Orthogonal.** Each row answers a different question (Spec, Judge, Search, Transfer; level P, D). No two rows
   vary the same thing.
5. **Null by default.** An effect beats measured noise, replicates on the second seed and is read against bands
   written in the row before launch. A stalled run stops then and there.
6. **The plan is a CSV.** `notes/plan.csv`: rows are listed before anything runs and filled in as they finish, with
   result lines as a script printed them.
7. **Prior attempts.** Before adding a row, grep `notes/archive/` (the ledger's family index, the log) and
   `reports/`, and cite the nearest test in the row. The archive informs; it never queues.
8. **New architectures are designed first**: purpose of each part, shapes, parameter counts, cost per run, in
   `notes/design.md`; the auditor reviews before implementation and Evan reads it on return. Work that doesn't depend
   on the design keeps running.
9. **Nothing waits for Evan** (rows 105, 115): take the recommended default, log it as taken by default, say how to
   veto. Commits, pushes and changes to §1 wait for him.
10. **Machine.** GPU at most 80% (memory and load), at most 16 threads, hold while free RAM is under 2 GB. While
    `runs/GPU-PAUSE` exists nothing new starts on the GPU; only Evan's word creates or removes it.
11. **Hand-offs go through files, not messages** (Evan's go, 11-30). `notes/plan.csv` is the contract:
    research appends rows with status `proposed` and a `priority` (1: splits a thesis of §4 from an
    antithesis; 2: narrows one; 3: worth knowing); the auditor alone writes the `audit` column (`approve`, or
    `change: <what>`); implementation launches rows whose audit starts with `approve` and whose needs are met,
    by priority then file order, and alone writes `status` and `result`. At most 10 rows may wait for the
    auditor (proposed, no verdict): past that, research drops or merges rows before adding one. Each agent
    reads `runs/loop/state.md` first (the supervisor rebuilds it every 10 minutes: plan, live runs, latest
    audit, research calls, usage) and opens the long files only when it needs them. A message goes to one
    agent, at its address in `runs/loop/agents.json`, only when something cannot wait for that agent's next
    look at the files; never to every pipe.
12. **Results don't need a live session.** Each run's chain ends by running its readout script into
    `runs/<row>/result.txt`, exactly as printed; `loop.py launch` refuses a record that names no readout.
    Whoever is awake next logs it from that file.
13. **Think longer, run shorter** (Evan, 11-30 00:30: "try to get unstuck and make progress on quick
    informative experiments even if you have to think for longer than run a long similar experiment"). Before
    a row that resembles one already run, say what new it can show; prefer a 10-30 minute row that splits
    two readings over a long one that repeats a configuration.

## 6. Phases

- **Phase 0, now:** the V rows (baseline reproduces, throughput profile) and the instruments every later row reads.
- **Phase 1, alongside:** research rounds R1-R3 (§7) and `notes/design.md`, reviewed by the auditor.
- **Phase 2:** the single-variable rows of `notes/plan.csv`, in parallel up to the machine's limits.
- **Phase 3:** the uncertainties those rows leave open, then the coupled loop from random decks, read on the ground
  truth: deck shape against 13.5 / 28 / 18, staples, archetypes, and the best decks against the lists.

## 7. Research questions (deep-research skill; prior reports in `reports/` come first)

- **R1, level P.** For a two-player hidden-information card game with a perfect simulator, a network of about 4M
  parameters and 10^5-10^6 games: which mix of search and learning gives the strongest play per game (expert
  iteration, Gumbel AlphaZero roots, determinized or information-set search), what breaks under determinization, how
  card-game agents handle action sequences inside a turn, and what cures a policy that has zeroed rarely-right moves.
- **R2, level D.** Deck building as noisy, expensive combinatorial optimization: racing and common random numbers,
  surrogate-assisted and quality-diversity search, population methods when strategies are designs, sequential deck
  policies.
- **R3, transfer.** Variance reduction with value functions (AIVAT), card-level win-rate decompositions and their
  biases (drawn against not drawn), co-design work on judging designs with one shared controller.
- **R4, spec,** only if new sources turn up: turns in a 20-25 minute round in 2000.

Each round ends in a section of `notes/design.md` and plan rows checked against the archive.

## 8. Map

| Path | What |
|---|---|
| `notes/charter.md`, `notes/plan.csv`, `notes/design.md` | This file, the experiment rows, the designs under review |
| `notes/progress-log.md`, `notes/audits.md`, `notes/evan-requests.md` | Current volumes, from #1171, the relaunch audit and row 125 |
| `env/`, `rl/` | The verified environment and the learner. `rl/metagame.py` (85 flags) and `rl/train.py` (48) are legacy: add no flags; new benches are small new modules |
| `runs/baseline/` | C49-sd (checkpoint, config, practice matchups) and pilot-v2, copied from the archive |
| `runs/archive-2026-11/` | Every run before the relaunch, same relative paths; `ar/`, the old loop registry and holds |
| `notes/archive/` | The old method, ledger (`hypotheses.md`), plans, log #1-1170, audits, requests rows 1-124 |
| `notes/scripts-archive/` | 198 one-off experiment scripts; `audit/goldfish_*` and `audit/pace_*` hold the pace tools |
| `reports/`, `research_notes/` | Outside research already done; read before researching again |

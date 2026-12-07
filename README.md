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
*Updated 2026-12-06.*

**Where things stand.** The engine and environment for the 2000 field are built and verified, but in 1,170 log entries before the relaunch no learned drafting loop reached the human lists, and since Evan's relaunch on 2026-11-29 the bias has been placed in the judge: under the starting pilot the lists want about 6 more basic Energy than their players chose, the human-free pilot-v2 recipe halves that and reproduces from scratch, and at the clock full-width search over a calibrated leaf priced the lists within about 2 cards, while Evan's untimed game reopened a gap of about a card that practice, search depth and familiarity did not close. Evan's fixed-deck player showed plain PPO from scratch zeroing its Trainers at stage 2 and reviving them by stages 4-5 in every arm (F1 reads between on A′, the list's Energy price staying heavy at +4.83 to +7.01 against U1's +10.57), and F3's search target closed the search-policy gap on Trainers at both seeds (R-closes-gap met) while pricing Energy heavier than its control at all 6 readouts, so the price did not follow. D8r's R-skill (c_S +0.0471 against c_G +0.1099, both halves negative) says the +4 Energy price on the mirror falls with search at play time, in tension with F3's heavier price under a policy trained toward search, which stays unexplained because the E_self bench plays greedy; D8s's two-turn search was void (it lost head to head, 0.3800), and D8t found that play noise costs strength without raising the price (R-noise-flat), so F2's and F3's raised prices are not play noise. F2's steering head was never trained online at the bar (gate on in 0 of the first 96 iterations at both seeds, the buffer not lifting it), so F2 reads between with no claim, plus a lead only that ε without steering played Trainers worse and priced Energy heavier, and §M is back with research. Memory is the recurring limit (the low-memory reaper stopped background jobs three times, stacked check processes took free RAM to 2.2 GB, checks now also hold for RAM, and E-b1's practice arm, at 91% of the card, was brought to 69% before an interpreter crash it resumed past), E-b1 runs on to pair 3's readout, and the clock fork (default untimed) is with Evan.

- **Log #1–1170 (A0–A5 before the relaunch; rolled up from six rolled-up summaries, kept in `notes/archive/readme-status-2026-11-19.md`).** The engine and environment cover the 2000 field and passed an oracle, outside card texts and the 2000 rulings, Phase B's engine plays two 2005 lists, and the meta level became one learned loop (99 decks, one pilot, one draft head, selection on real results). Every drafting lever tried on it (tournaments, leagues, gates, the round rule, entropy, margins, curricula, card tables, search in the loop) left the decks Energy-heavy, and the cause traced to the pilot, which prices nearly every Trainer below a basic Energy, decks itself out in long games and gives its tempo plays about zero probability, while the loop's own judge still ranks the human lists far above the decks its search reaches. The last plan's pilot rows (search targets, longer clocks, capacity, more training) were built on 11-11 but never launched because of a stale hold, and the project sat paused from 11-14.

- **Log #1171–#1679 (the relaunch to the fixed-deck rows; rolled up from eight rolled-up summaries, kept in `notes/archive/readme-status-2026-12-06.md`).** After Evan's relaunch the charter and single-variable rows placed the Energy bias in the judge rather than the engine or bench (the lists want about 6 more basic Energy under the starting pilot, pilot-v2's human-free recipe halves it and reproduces from scratch, and full-width search over a calibrated leaf priced the lists within about 2 cards at the clock), after which Evan's untimed game reopened a gap of about a card for every pilot that practice, search depth and familiarity did not close (S3: mostly the Prize race). Evan's fixed-deck player then showed plain PPO from scratch zeroing its Trainers at stage 2 and reviving them by stages 4-5 in every arm with the list's price still heavy and F1 and F1w reading between, and the first training-side and play-side tests of search diverged (F3's search target raising E_self at seed 2, D8r's half-size read lowering the copy's edge) while F2's online head could not steer. Recurring through the span: runs sharing one GPU and 6 GB of RAM (queues, pauses, check pile-ups, the low-memory reaper), single readouts reading between, and results that held at one seed before the second.

- **Log #1680–#1687 (the head is data-limited; a buffer and a rolling gate; the low-memory reaper again).** On X-s2's own rollouts no head schedule reached the bar (held-out R² plateaued near 0.06-0.075 and more steps overfit), so the auditor accepted seed 2 finishing as is (X read as ε against none) and ruled a buffer of the last N ≤ 8 iterations, whose proxy check passed at N 4 K 4, N 8 K 1 and N 8 K 4 although the held-out R² swung with the iteration far more than with the buffer (#1680, #1681, #1684, #1685). The auditor then replaced the latch with a rolling gate (on while the last 4 iterations' mean is at least 0.1458), written before launch so that X-s3's gate on in fewer than 8 of its first 96 iterations reads gate not reached and returns §M to research, with seed 3 running the buffer from iteration 0 (#1686). Claude Code's low-memory reaper stopped background jobs three times (D8r's stage-1b watcher, the head-buffer check, the buffer smoke test), as it had stopped one before (#1682, #1683, #1687).

- **Log #1688–#1695 (the check pile-up; F3 seed 2 ends; D8r's R-skill).** Eight stage-check processes at once took free RAM to 2.2 GB, so F2 seed 2's unbanded stage-1 and stage-3 checks were stopped and seed 3's chain checks only stages 2 and 4 (#1688, #1689, #1692). F3 seed 2 ended with R-closes-gap met at three straight readouts but S's lead narrowing at stage 3 (E_self +5.96 against +4.93, from +8.10 against +4.39), F2-X-s2 recorded gate not reached, and X-s2 and G-h-s2 both showed F1's stage-2 collapse (ablation 0.5000 and 0.5770), no claim either way (#1690, #1691, #1693, #1695). D8r's stage 1b held R-skill at the full 828 deals (c_S +0.0471 against c_G +0.1099, both halves negative), which stands in tension with F3's E_self rise until F3's second seed and D8r's curve read it (#1694).

- **Log #1696–#1703 (the buffer does not lift the head; D8s proposed).** X-s2 stopped after stage 4 with its gate on in 0 of 96 iterations while reviving as F1's arms did (ablation 0.6540, E_self +6.42), and D8r's curve agreed with its band (fitted E +4.16 under search against +5.60 greedy, beside, not a band) (#1696, #1697). F2's seed-3 pair, with the buffer (N 4, K 4) and rolling gate, showed a held-out R² of 0.0387 and 0.0414 at stage 2 with the gate on in 0 of 48, because the passed proxy check had measured an easier quantity than the gate reads (#1698, #1703). D8s was proposed and approved with two changes, and the GPU over 80% made every stage check hold for the GPU (#1699, #1700, #1701, #1702).

- **Log #1704–#1711 (F2's gate not reached; D8s built).** F2's gate was not reached at either seed (X-s3 on in 0 of 96, head R² 0.0137 at stage 4), so §M returned to research with two findings: the head is data-limited online and a proxy must score before fitting (#1706, #1707). At seed 2's stage 4 G-h and X split with one seed and no direction (ablation 0.7030 against 0.6540, SimpleBot 0.4120 against 0.4910), #1710 correcting #1709's check time (#1709, #1710). D8s's exact-match reproduction could not hold because searched games are not replayable (9 of 23 games matched), so a statistical one replaced it, and its pilot split stage 1 in two, stage 1a launching (#1704, #1705, #1708, #1711).

- **Log #1712–#1720 (F2 done).** Seed 3 repeated seed 2: X-s3 stayed collapsed at stages 2 and 4 (ablation 0.5120 and 0.5230, E_self +8.27 and +10.17) while G-h-s3 revived by stage 4 (ablation 0.7740, E_self +5.28) (#1712, #1713, #1714, #1720). F2 reads between with no claim by its bands (the gate was never reached, so steering was untested), plus a reverse lead only, outside the bands, that ε without steering played Trainers worse and priced Energy heavier, confounded by revival timing varying by seed, and §M returns to research (#1720). D8s is void (two-turn search lost head to head, 0.3800 over 400 games, after stage 1a's paired c difference of −0.0145 with SE 0.0337), F3's second pair launched (C-s3 at 14:24, S-s3 at 14:41 CT) and the check hold now also waits for RAM and staggers (#1715-#1719).

- **Log #1721–#1727 (F3 done; E-b1 resumed).** F3's second pair trained from F1-P-s3's stage 2 and its search target met R-closes-gap at both seeds (at seed 3 the mass on the search-best Trainer 0.0266 to 0.2408 against the control's 0.0021 to 0.0114, the six's median 0.0035 to 0.0940 against 0.0005 to 0.0105, one stage-1 readout also meeting R-target-wrong's conditions), while S priced Energy heavier than C at all 6 readouts across both seeds, so R-price-follows is not met (#1721, #1723, #1724, #1726, #1727). E-b1 resumed at pair 3 at 16:25 CT once F3's checks left RAM for it, taken by default after the fixed-deck rows (#1722, #1725).

- **Log #1728–#1735 (play noise does not price Energy; E-b1's pair 3 brought under the 80% line).** D8t asked whether play noise prices Energy and read R-noise-flat: W-s2 sampled at temperature 1 or with ε 0.1 on both seats lost clearly to greedy play (0.3850 and 0.2375 head to head) yet left the +4 copy's edge level or a little lower (c differences −0.0302 and −0.0169, SE about 0.023), greedy replaying D8r's 828 games exactly, so F2's and F3's raised prices are not play noise, and since the E_self bench plays greedy on both seats F3's rise stays unexplained (#1729-#1732). E-b1's pair 3 passed level-D cycle 5 with 2 of 4 seats up 2 or more basic Energy (+6, +0, +3, +0; the drift stop needs all 4), and its practice arm, which with the desktop apps held 91% of the card under a 0.8 cap, was brought to 69% by two kill-and-resume cycles at iteration boundaries to F1's 0.35 cap, losing about one iteration (#1733-#1735). Implementation had compared the week's use with its elapsed share rather than the brief's line (that share times 92%), so two of the day's subagent spawns were over it, and builds now run in the session while the week is over the line (#1728).

**Recent (log #1736-#1738).** E-b1's C arm crashed starting iteration 475 with an interpreter fault (`Fatal Python error: _PyEval_EvalFrameDefault: Executing a cache.`, no Python traceback), the class of fault F3-C-s2's checks hit under load, and was relaunched with `--resume` from iteration 474's checkpoint, nothing past it lost (#1736). It passed iteration 475 under the 0.35 cap at 18:47 CT with the card at 7.2 of 16.3 GB, so the crash did not repeat there and pair 3 runs on to its readout (#1737). On Evan's request the work uncommitted since 12-05 (log #1590-#1737) was committed with this README's new recursive file map (all 719 files covered, checked by script), pushed, and opened as PR #2 into `main` (#1738).

**Next:**

1. Research: the next fixed-deck rows, from F3 (R-closes-gap met at both seeds, the price not following, #1727), D8r's R-skill (#1694, #1697), D8s void (#1717) and D8t R-noise-flat (#1732); F3's heavier price under greedy evaluation is unexplained (#1730), and §M is back with F2's findings (#1706, #1720).
2. E-b1 pair 3: the C arm's practice past iteration 475 (#1737), then the pair-3 readout and futility stop; if the interpreter crash recurs at the same point the cap goes back to 0.5 (#1736). It pauses at a stage boundary if a fixed-deck row is queued (row 115).
3. Held: P19 on research's word; L1, L2 and M1 by row 151; P14 and P16 at priority 3.
4. Evan's: review [PR #2](https://github.com/AI-Alignment-UIUC/metagame-rl/pull/2) into `main`, the clock fork (default untimed), and P13's arm G on his word (A145).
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

*A recursive summary of the files, built like the Status section: each group line below summarizes at most 8
files from their own headers, each area row at most 8 group lines, and this paragraph the area rows. 719 files
committed on 2026-12-06.*

A Node environment (`env/`) plays seeded games of the 2000 field on the `ryuu-play` engine, enumerates legal moves
(checked against a slow oracle) and runs batched rollouts whose policies sit on the GPU. The Python learner (`rl/`)
holds the networks, PPO and central inference in 16 modules; most of its other modules are one bench, trainer or
reader per row of `notes/plan.csv` since the relaunch, and 8 are the legacy metagame loop. `notes/` governs the work
(charter, plan, designs, the log this README summarizes, audits, Evan's requests), holds the agents', loop and engine
scripts and the scraped decklists, and keeps everything before the relaunch in archives (268 of its 397 files).
`research_notes/` and `reports/` pair the research agent's sources with one report per question, and `results/`
keeps two headline Phase A results with their data. Run folders (`runs/`), `node_modules/`, `.venv/` and
`notes/data/cache/` are not committed.

| Area | Files | What it adds up to |
|---|---|---|
| `ryuu-play/` | submodule | The engine fork (keeshii's ryuu-play with the 2000 field's missing cards added), pinned to a commit on `sts-2000-pool`; engine changes are committed there and the pin is bumped here. |
| `env/` | 72 | The game as an RL environment: the seeded game, legal moves verified against an oracle, two encoders, batched rollouts with GPU inference and opt-in evaluation hooks; tools to verify it, evaluate players and log per-row measurements; and staged changes kept with their tests. |
| `rl/` | 129 | The learner (networks, PPO, GPU inference, load caps), the legacy metagame loop, a browser game against the bot, and 102 modules that are each one plan row's bench, trainer or reader: the play level (P), the deck level (D, E-b1), and the checks, splits and fixed-deck rows (V, S, T, F, M, L). |
| `notes/` | 397 | What governs the work and its record, the agents' and loop's scripts and the engine's verification, the human decklists and card data (evaluation only), and the pre-relaunch archive. |
| `research_notes/`, `reports/` | 60 + 23 | Research rounds, one question each: sources in `research_notes/<question>/`, the report of the same name in `reports/`, its title the bottom line. |
| `results/` | 29 | Two Phase A results with data and scripts to reproduce them: the pilot's own value builds the best PSRO metagame, and drafting tournaments recover none of the human meta. |
| root | 9 | This page, Claude's standing rules, the Node package, git and CI configuration, and Claude Code hooks. |

<details><summary><code>env/</code>: 72 files</summary>

| Files | Summary |
|---|---|
| **`env/` (18)** | **The environment itself, from loading the engine to batched GPU rollouts, plus four opt-in evaluation hooks.** |
| `engine.js`, `game.js`, `rng.js`, `fingerprint.js`, `decks.js` | Loads the engine once per process with the Base-era format; one seeded headless game; a copyable sfc32 PRNG so games replay exactly; a canonical text of a game state for exact comparison; the 24 archived July 2000 STS lists. |
| `legal.js`, `oracle.js`, `encode.js`, `tokens.js` | The legal-action enumerator with canonical keys, a slow reference oracle that verifies it, the identity-indexed observation encoder, and the token encoder (cards as tokens, options scored by a pointer head). |
| `env.js`, `agents.js`, `runner.js`, `remote_worker.js`, `framing.js` | The env API; policies behind one `act(batch)` interface (ONNX, search, scripted bots); a runner that batches each agent's decisions across many games; and a worker whose policies run in the learner on the GPU over framed binary messages. |
| `p33_branch.js`, `state_dump.js`, `trainer_check.js`, `trainer_search.js` | Evaluation-only hooks for rows P33, P26, P25 and P27, switched on per job in `remote_worker.js` and off by default; the game's moves are untouched. |
| **`env/tools/` (36)** | **Checks that the environment is right, tools to evaluate players, and log-only workers for single plan rows.** |
| `verify_enumerator.js`, `trace_hash.js`, `check_reencode.js`, `v7_rules.js` | The enumerator against the oracle on every decision; state hashes before and after an engine change; a re-encoded policy chooses exactly as before; untimed games end only by Prizes, knockout or deck-out (V7). |
| `test_env.js`, `test_round.js`, `test_search.js`, `test_c195_trainers.js`, `test_c198_costs.js` | Tests of the env API and encoder, the 2000 round rule, the search agent, the lists' 10 most common Trainers and typed attack and retreat costs. |
| `evaluate.js`, `matrix.js`, `bench_env.js`, `start_values.js`, `puzzles.js`, `prompt_census.js`, `trainer_trace.js`, `play_worker.js` | Head-to-head evaluation with decks swapped, the matchup matrix, random-policy throughput, the policy's own start-of-game matchup values, provable "win this turn" puzzles, the prompts the field raises, how a pilot uses its Trainers, and the worker behind a human game against the bot. |
| `card_features.js`, `distill_data.js`, `redeal.js` | The card table for the token model, a supervised dataset from a teacher's games, and stored games' setups replayed from their seeds. |
| `chance_worker.js`, `goldfish_worker.js`, `mass_worker.js`, `p6_worker.js`, `p7e_worker.js`, `playrate_worker.js`, `value_probe_worker.js` | Log-only hooks over the unchanged `remote_worker.js` for rows T1, P1, P7, P6, P7e, P3c and T2. |
| `d8r_worker.js`, `d8s_worker.js` | The same for the mirror rows: Trainer plays per turn (D8r) and both leaves of a two-turn search line (D8s). |
| `probe_worker.js`, `probe_oracle_worker.js`, `probe_target_worker.js`, `probe_draw_worker.js`, `probe_conversion_worker.js`, `probe_fastopp_worker.js`, `probe_filler_worker.js` | Copies of the worker for the archived pre-relaunch probes X1-X5, A1 and C116-C118. |
| **`env/staged/` (18)** | **Engine and encoder changes staged for review with their tests; the Confusion rule and the four patches' features are now in the live files.** |
| `engine.js`, `engine_confusion_test.js` | The engine loader with the 2000 Confusion rule (identical to `env/engine.js`) and its test. |
| `tokens.js`, `tokens_facedown_test.js` | A token encoder that hides a face-down Pokémon from its opponent (differs from `env/tokens.js`) and its test. |
| `patches/` (14) | Four patches, each with a note and tests: `card_latent` (options read the latent of the card they name), `card_state` (a token per card per zone), `followups` (Q-max over a Trainer's follow-up answers in search) and `slot_enc` (per-model token encoding in one game). |

</details>

<details><summary><code>rl/</code>: 129 files</summary>

| Files | Summary |
|---|---|
| **Learner core and legacy (27)** | **The networks, training and inference the benches build on, the legacy metagame loop, and a browser game against the bot.** |
| `model.py`, `token_model.py`, `outcome_head.py`, `warmstart.py`, `card_text.py`, `train.py`, `distill.py`, `head_refit.py` | Policy-value networks (identity-indexed, and token + pointer), a value over outcome classes used as the search leaf, warm starts for a changed architecture, rules-text card embeddings, PPO self-play training (legacy: no new flags), a supervised check of the token architecture, and a refit of the outcome head on a run's own trunk. |
| `__init__.py`, `remote.py`, `rollouts.py`, `limits.py`, `gpu_matrix.py`, `decks.py`, `nash.py`, `tests.py` | Central GPU inference for the rollout workers, the rollout file reader, the machine's load caps, a matchup matrix with GPU inference, decks as card-count vectors under the format's rules, the Nash equilibrium of a symmetric meta game, and the learner's checks (`python -m rl.tests`). |
| `metagame.py`, `draft.py`, `curriculum.py`, `lab.py`, `answer_key.py`, `evaluate_agents.py`, `crossplay.py`, `compare.py` | The pre-relaunch metagame loop (a population of decks, one pilot, one draft head; legacy) with its learned drafting, practice curriculum and lab, and the evaluators that score a metagame against the archived field. |
| `play_vs_bot.py`, `play_vs_bot.html`, `play_vs_bot_check.py` | A full game against a trained bot in the browser (127.0.0.1 only), with its acceptance checks. |
| **Play level: P0-P33 and K1 (42)** | **Whether the pilot's play, or training it toward its own search, fixes how it prices Trainers against Energy.** |
| `policy_mass.py`, `goldfish_bench.py`, `width_read.py`, `block_bench.py`, `probe_bench.py`, `p4_read.py`, `target_check.py`, `practice_bench.py` | P0-P6 and K1: whether the policy zeroed its tempo plays, a goldfish control, full-width against top-4 search, Trainer blocks, the searched judge's prices, longer training games, whether search's confident choices win, and practice on the lists. |
| `p7_train.py`, `p7_read.py`, `p7_checks.py`, `mass_bench.py` | P7: training toward one-turn search scored by the seat leaf, its checks and readout, and the probability the pilot puts on search's choice. |
| `p7b_train.py`, `p7b_read.py`, `p7c_read.py`, `p7d_gate.py`, `p7e_bench.py` | P7b-P7e: the same with a calibrated outcome head, the leaf varied alone, a dead-band gate, and where P7b's entropy rise sits. |
| `p11_read.py`, `p12_read.py`, `p12d_bench.py`, `p13_bench.py`, `p14_bench.py`, `p14_train.py`, `p16_bench.py`, `p16_train.py` | P11-P16: pilot-v2 as the judge, and fine-tunes of C49-sd's recipe varying length, clock, practice decks, count features and the league. |
| `p17_bench.py`, `p17_train.py`, `p19_bench.py`, `p20_bench.py`, `p21_bench.py`, `p22_gate.py` | P17-P22: pilot-v2's recipe from scratch (V-re, V-free), on loop decks and resumed, and the untimed arms U0 and U1 with P22's gate. |
| `p23_bench.py`, `p24_bench.py`, `p29_bench.py`, `p30_bench.py`, `p31_bench.py` | P23, P24 and P29-P31: how pilots thin their decks untimed, whether holding back wins, and why games run to deck-out (passed-up knockouts, the deck-out payoff). |
| `p25_bench.py`, `p26_bench.py`, `p27_bench.py`, `p27_cv.py`, `p28_bench.py`, `p33_bench.py` | P25-P28 and P33, Evan's Trainer questions: the Trainer plumbing, whether the network tells Computer Search apart, whether its value prefers Trainer plays its policy skips (cross-validated), whether Computer Search pays, and whether a held Trainer pays under A150's own follow-up. |
| **Deck level: D0-D10 and E-b1 (25)** | **How the judge prices cards and Energy counts, and whether deck search climbs toward the lists.** |
| `path_bench.py`, `pair_bench.py`, `early_draw.py`, `body_bench.py`, `price_bench.py`, `price_clock.py`, `cycle_bench.py`, `climb_bench.py` | D0-D7 and D9: the path from a loop deck to its nearest list, games per swap decision, the shuffle as a natural experiment, why the builder missed the staples, price lists from random variants (also at two clocks), one price-list cycle, and a trust-region climb. |
| `d9b_bench.py`, `d9c_bench.py`, `d10_bench.py`, `eb1_bench.py` | D9b, D9c, D10 and E-b1: the climb under pilot-v2 and with the lists as the field, level D's seats under frozen U1, and co-evolving seats whose decks the judge practises on. |
| `energy_bench.py`, `d8h2_bench.py`, `d8j_bench.py`, `d8l_bench.py`, `d8m_bench.py`, `d8n_bench.py`, `d8o_bench.py`, `d8p_bench.py` | D8-D8p: each deck's best basic-Energy count, along pilot-v2's training, without its count code, and under full-width or two-turn search by several judges, timed and untimed. |
| `d8q_bench.py`, `d8r_bench.py`, `d8r_halves.py`, `d8s_bench.py`, `d8t_bench.py` | D8q-D8t: the familiar judge searched, and on the Haymaker mirror whether the Energy price follows skill (one-turn and two-turn search) or play noise. |
| **Checks, splits and the fixed-deck rows (35)** | **Verification of the pipeline, the Energy price split by clock and ending, and the fixed-deck player.** |
| `v5_read.py`, `v6_bench.py`, `v6_read.py`, `v7_bench.py`, `throughput.py`, `gate_read.py`, `swap_bench.py` | V2-V7: old results reproduced on today's engine, the lists' best Energy count untimed, what 30 minutes buys, the seat leaf's head-to-head gate, and the lists against their swapped copies (shared with P3 and S1). |
| `clock_fixed.py`, `clock_split.py`, `clock_search.py`, `s2_bench.py`, `s3_read.py` | S0b-S3: the lists against copies at fixed clocks, split by the drawn clock and under the searched judge, a racer against a staller, and U1's untimed price split by how games end. |
| `s5_read.py`, `s5b_bench.py`, `s6_read.py`, `s7_read.py` | S5-S7: whether Haymaker's Energy appetite is armour against removal, how plain PPO zeroed every Trainer on the mirror, and whether self-play slides back toward deck-outs. |
| `luck_bench.py`, `luck_value.py`, `value_probe.py` | T1 and T2: whether removing the luck of the draw cuts a price's SE, and whether the value ranks missing cards like their real prices. |
| `f0_bench.py`, `f0_common.py`, `f0_eself.py`, `f0_read.py` | F0: the fixed-deck bench on the Haymaker mirror (T-bot, the Trainer mask, E_self) and its combined readout. |
| `f1_train.py`, `f1_checks.py`, `f2_train.py`, `f2_b1.py`, `f2_checks_b23.py`, `f2_headcheck.py`, `f3_train.py`, `f3_read.py` | F1-F3: P21's trainer from scratch on the mirror with per-stage checks, §M's advantage head and steering with its gates, and training toward the player's own search target. |
| `m0_bench.py`, `m1_b1.py`, `m1_build.py`, `l0_bench.py` | M0, M1 and L0: whether logits and values move with the situations that should matter, M1's offline head and grown-stack checks, and whether the human-free line collapses on Trainer plays. |

</details>

<details><summary><code>notes/</code>: 397 files</summary>

| Files | Summary |
|---|---|
| **`notes/` top level and `schematics/` (12)** | **What governs the work, the record of it, and two early reports.** |
| `charter.md`, `plan.csv`, `design.md`, `round.md`, `queue.txt` | The charter (2026-11-29 relaunch) governs; experiments are rows of the plan; designs wait in `design.md` for the auditor; `round.md` is an unattended round's instructions and `queue.txt` the one-at-a-time queue. |
| `progress-log.md`, `audits.md`, `evan-requests.md` | Volume 2 of the append-only log this README summarizes, the auditor's audits, and Evan's messages with what was tried. |
| `sts-2000-engine-check.md`, `three-level-rl-pitch.md`, `schematics/` (2) | The 2000 engine verification report, the three-level (move, game, metagame) pitch, and the A5 PSRO loop as an HTML page and SVG. |
| **`notes/scripts/` (33)** | **The agents and the loop, and the engine's verification for 2000 and 2005.** |
| `agents.py`, `loop.py`, `queue.sh`, `gt_board.py`, `mem_tree.ps1`, `cpuprofile_top.mjs` | The three agents' launcher, the unattended loop's supervisor, the queue runner, the ground-truth scoreboard, a run's memory footprint, and a CPU-profile summary. |
| `decidueye-perch/` (6) | The agents' owl panes, a Claude Code plugin. |
| `ryuu_harness.js`, `ryuu_rulings_tests.js`, `ryuu_sts_cards_tests.js`, `ryuu_sts_decks.js`, `ryuu_sts_decks_check.js`, `ryuu_promo_fuzz.js`, `ryuu_engine_equivalence.js`, `ryuu_selfplay.js` | The 2000 engine checks: a shared harness, rulings tests, the three added cards, building every archived deck, promo fuzzing, a differential test of Store changes, and headless bot games. |
| `ryuu_hotspots.js`, `ryuu_throughput.js`, `ryuu_state_vector.js`, `trainer_value.py` | Where engine time goes, per-dispatch cost, the minimum state vector, and the archived Trainer-value tool V5 reran. |
| `ryuu_2005_cards_tests.js`, `ryuu_2005_env_preload.js`, `ryuu_2005_fuzz.js`, `ryuu_legal_pool_2005.py` | Phase B's 2005 pool: the added cards, an environment preload for the "Birds" list, fuzzing, and the legal pool's coverage. |
| `meta_aggregate.py`, `build_printed_reference.py`, `ryuu_card_data_check.py`, `ryuu_coverage_season.py`, `ryuu_pool_coverage.js` | Scraping and aggregating archived metagames, an outside printed-card table, field-by-field card checks, and pool coverage. |
| **`notes/data/` (84)** | **The human decklists and card data, references for evaluation only.** |
| `2000-super-trainer-showdown-california/` (5), `2000-super-trainer-showdown-new-jersey/` (5) | The scraped STS decklists, archetypes and card frequencies. |
| `2005-season-ptcgarchive/` (2), `2011-season-ptcgarchive/` (2) | Later seasons' lists. |
| `cards/` (4) | The card pool, an outside printed reference, and rules-text embeddings. |
| `cycle1/` (4), `puzzles/` (3), `eval/` (59) | Pre-relaunch candidates and method drafts, the lethal puzzles, and stored evaluation outputs. |
| **Archives (268)** | **Everything before the 2026-11-29 relaunch: evidence to cite, never work to resume (`notes/archive/README.md`).** |
| `archive/` (21) | Log volume 1 (#1-1170), the hypothesis ledger, the old method and plans, audits A1-A210, requests 1-124, early analyses, and the README status snapshots that the rolled-up Status bullets point to. |
| `scripts-archive/` (247) | One-off experiment scripts (`c1xx_*`, `queue_*`, `probe_*`, the lab's tools, `audit/`, `meta_lens/`). |

</details>

<details><summary><code>research_notes/</code> and <code>reports/</code>: 83 files</summary>

| Files | Summary |
|---|---|
| `R1 level P search and learning`, `R2 body moves and noisy populations`, `R3 transfer value to deck builder`; sources only: `R2 level D deck search`; `research_notes/handover.md` | The relaunch's three rounds: shallow Gumbel search plus learned atomic turns for play, no noisy-game evidence yet for block moves or populations at the deck level, and freeze the value before testing transfer to the builder; plus the research agent's handover. |
| `Dense training signals for Trainer play`, `Holding value credit assignment`, `Rare decision training signal`, `Audit A1 Trainer plateau fixes`, `Exploration for card game self play`; sources only: `Learning sparse target choices`, `Value heads over prompt answers` | Trainer play needs a denser signal than the result: fix the signal before the prompts, teach holding (PlusPower), branch rare decisions instead of reweighting them, reset the noisy keep bar, and route exploration through a per-move value head. |
| `Card value under player skill`, `Tempo card value in 2000 meta`, `Self-play tempo learning methods`, `2000 game pace sources`; sources only: `Learning tempo in self-play` | Pilot skill moves tempo-card prices, tempo cards beat Energy only at breakpoints, the evidence for learning tempo in self-play is thin, and the 2000 "six KOs in seven turns" pace is a ceiling, not a median. |
| `RL literature on metagame collapse`, `RL methodology for self-discovered metagames` (report only), `Drafter search for coadapted decks`, `Shared policy across many decks` | A biased judge drives the collapse, diversity methods keep only what the judge's payoff matrix holds, block moves should be tested before learning linkage, and shared pilots lose skill (cheap fixes first). |
| `State representation and exploration`, `Unified card token references`, `STS 2000 rules and card references`; sources only: `Card identity and full-deck targeting` | Fix the update rule before the draft statistics, point options at card latents behind zero gates, and the July 2000 rules as a testable audit baseline. |
| `Bench summary 2026-10-28.md`, `2026-10-31 Night write-up.md`, `C02-round-length/` (2) | Pre-relaunch write-ups of runs (reports only). |

</details>

<details><summary><code>results/</code> and root: 38 files</summary>

| Files | Summary |
|---|---|
| `results/README.md` | The index of headline results. |
| `results/2000s-result-1/` (14) | Of three ways to score candidate decks in PSRO, the pilot's own start-of-game value builds the best metagame from random decks (log #33-35): data, panel, pilot checkpoint and scripts. |
| `results/2000s-result-2/` (14) | Tournaments of 3, 6 and 9 drafting agents: no deck converges, 0 of 8 human archetypes return, decks drift into Pokémon piles (log #59-63): logs, configs and scripts. |
| `README.md`, `CLAUDE.md` | This page, and Claude's standing rules for the project (the log and this README's status, commits, load limits, the loop, the agents). |
| `package.json`, `package-lock.json`, `.gitignore`, `.gitmodules`, `.github/workflows/ci.yml`, `.claude/settings.json` | The Node dependencies (onnxruntime-node for the workers), ignored paths (runs, caches, the venv), the submodule, CI for the engine and environment checks, and Claude Code hooks that tell the loop an interactive session is active. |
| `ryuu-play` | The engine submodule (above). |

</details>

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

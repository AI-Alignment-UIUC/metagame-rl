# Level D from first principles: the thesis written before round R2 (2026-11-29, 21:35-21:50 CT)

**Round R2 has not run yet.** This is research's own derivation, written while waiting for the 3-hour gap, so a
window restart does not lose it. Nothing here is from outside sources. Every number is an estimate from D1 (#1185),
V3 (#1182) and P3b's interim read (A213) unless marked. R2's report checks it; the design goes to `notes/design.md`
§D only after the round.

## 1. What a deck decision costs

- One game is one noisy outcome, sd about 0.46 (wins, draws, losses).
- What the old builder missed (P3b's 8 pairs, `runs/P3b/pairs.json`): a block of 9-25 cards, mean 18.75, the same
  seven Trainers at 2-4 copies in every archetype.
- **Corrected 21:47 CT (A213 addendum 1, log #1199).** The pooled +0.058 against the loop's field mixed two swaps.
  Trainers for Trainers (4 pairs) the block is worth about +0.020 against the loop's field, not established, and
  +0.049 against the lists' field; where the fill also takes 6-11 Pokémon it is +0.096 and +0.150 (the auditor's
  arithmetic, interim, 2 of 4 seeds). So a staple may be worth about 0.001-0.003 a card, or nothing against decks
  like the loop's own. The arithmetic below keeps 0.003 as the working size; halve the effect and the games
  quadruple.
- One card at a time, with D1's best estimator (SE 0.0157 at 1,000 coupled games): about 100,000 games for 2 SE on
  a 0.003 card. The old loop gave a candidate about 8 games (charter fact 7). 60 candidates one at a time: about
  6 million games, 12 hours of greedy play at V3's 134 games/s.
- If D4 reads R-field (the staples are no better than the filler against the loop's own field), pricing is not
  what failed: there was nothing to find against that field, and the staples become worth finding only as the
  field climbs. Then the mixture's dynamics (section 6) come before the estimator (section 2).

So the old builder could not have found these cards by testing moves, whatever its proposals. The question for
level D is how to price many weak cards at once.

## 2. Price all candidates in the same games (a factorial, not a tournament of decks)

Take a base deck and K candidate swaps. Each game uses a random variant: every candidate swap is in with
probability pi, independently. Regress the result on the K indicators. Every game then informs every candidate:

- SE of one swap's effect is about sd / sqrt(N x pi x (1 - pi)): at pi 0.5, 0.92 / sqrt(N), whatever K is.
- With all variants of a block on the same deal seed (D1: same-seed pairing keeps 0.64 of the variance): about
  0.74 / sqrt(N).
- 2 SE on a 0.003 card for all K at once: about 240,000-380,000 games, one or two 30-minute greedy stages. For K 60
  that is about 15 times cheaper than one at a time. A 0.01 effect (a wrong-type Energy) needs about 30,000.
- The cost of looking at many candidates with small variants: with r swaps in a variant out of K, SE grows as
  sqrt(K / r).

It rests on additivity: the swaps' effects add. Where a deck's value sits in sets, heavy perturbation measures each
card in a scrambled context and understates it. **Row D5 measures exactly this** on the certified path (the last
quarter of the block against the first). If D5 reads R-sets, the model needs pair terms or the builder needs block
moves; if R-additive, main effects are enough.

After the fit: shrink the K estimates toward zero together (most candidates are worth nothing, and picking the
best of K noisy estimates is the winner's curse, H24), apply the swaps whose interval clears zero, drop the ones
whose interval is below zero, carry the rest into the next block of games (a race).

## 3. What the shuffle gives and what it does not (a correction to charter T2 (b))

Inside one deck the shuffle only moves a card between positions; the card is always in the deck. So the games of
one deck identify how a card's worth depends on *when* it is drawn, not what the deck would lose without it. A card
that helps equally at any position cannot be priced this way at all.

The level needs an anchor where the card is absent:

- **Prizes.** A copy set aside as a Prize is out of the game until taken: about 10% of copies, by chance. "Prized
  against not prized" is a randomised with-or-without comparison inside the deck's own games. It is weak: SE of a
  card's value about 2.6 x sd / sqrt(N x copies), worse per card than a coupled swap test, but it prices every card
  in both decks from games that are played anyway.
- **Other decks.** Counts that differ across the population (section 2).
- **The player's value** (section 4), biased.

So D2 as written (early-draw effect against swap prices) tests timing, which is only part of a card's price. It
should be re-cut after R3: the opening hand and the Prizes are the clean buckets (later positions are re-shuffled
by search cards), and "drawn" must never be the regressor (a card is seen more in long games: the known bias of
drawn win rates).

## 4. The transfer: a deck is the policy of the chance player

The deck sets the probabilities at the game's draw events. Treat it as a policy over what is drawn. Then the
gradient of a deck's win rate in its card counts is, to first order, the sum over draw events of the *advantage of
drawing that card*: (value after drawing c) minus (value before the draw). That is the policy-gradient theorem
applied to the chance nodes the deck controls, and it says what level D needs from level P: **the player's value
at draw events.** Three estimators of the same quantity, in order of trust:

1. Outcomes only: real games with the card in and out (sections 2-3). Unbiased, dear.
2. Outcomes with the value as a control variate: subtract the luck the value can see at the *other* chance events
   (opponent's draws, flips). Unbiased for any value; row T1.
3. The value's own counterfactual, "had I drawn X here", over stored states for every card in the pool. No games,
   biased by whatever the player misprices; row T2.

What this misses: both seats read both decklists, so a swap also changes play before the card is drawn (D1: 13-15%
of never-drawn pairs differ). Only real games price that part.

**Design consequence: the value proposes, real games dispose.** With 277 names and 60 slots there are far more
candidate swaps than a factorial can hold, and a uniform proposal offers a staple about once in 40 incoming cards.
Estimator 3 ranks all candidates for a deck at the cost of forward passes; the factorial of section 2 then tests
the top K with games and is unbiased whatever the value got wrong. A wrong value costs proposals, not decisions.

## 5. What level D needs from level P

A pricing cycle needs 10^5 to 10^6 games. At V3's rates that is one to four stages of greedy play and 40 to 150
stages of top-4 search play. So the judge level D can afford is the raw policy, and level P's product has to be a
policy that is strong without search (design §P trains the policy toward the search for this reason). If P3 finds
that only a searching player keeps the lists at a fixed point, level D waits for that distillation.

## 6. The mixture

Card games are rock-paper-scissors, so level D's answer is a mixture. Sketch only (R2's third angle): a small set
of deck seats, each a base deck improved by pricing cycles against the current mixture of the others; the games of
those cycles are the payoff matrix; the mixture moves by a no-regret rule. `reports/RL methodology for
self-discovered metagames.md` already covers the solution concepts and why a judge with a Condorcet winner
collapses any of them.

## 7. What R2 should check in the literature (three reader angles, no more)

A. Screening many weak factors in a noisy simulation: factorial and supersaturated designs, sequential bifurcation,
   combinatorial bandits with full-bandit feedback, racing (F-Race, sequential halving with common random numbers),
   overlapping experiments. What sample sizes, and how interactions break main-effect screening.
B. Distribution-based search under noise (compact GA, PBIL, UMDA and their significance-gated forms) against
   test-and-accept hill climbing; and what card-game deck optimisers actually spent and used (games per
   evaluation, surrogates, MAP-Elites with a surrogate), with numbers.
C. Learned two-level systems (a builder and a player) and metagame solvers with noisy payoffs: Legends of Code and
   Magic end-to-end agents, the Pokemon VGC meta-discovery work, PSRO and empirical game analysis under sampling
   noise, one builder conditioned on the opponent mixture.

R3 (transfer) then takes section 4: AIVAT-style control variates with weak value functions, all-action policy
gradients at chance nodes, drawn-against-not-drawn card statistics and their biases, co-design work that ranks
designs with a shared controller's value.

## 8. What would refute this thesis

- D4 reads R-body-first: the staples do not pay on the loop deck's own body. Then first-order pricing at the
  builder's deck points away from them and level D needs moves over bodies first (the auditor's A5).
- D5 reads R-sets: main effects understate the block; section 2 needs pair terms or block moves.
- A factorial pricing run on a certified path (a row to write after R2) does not recover the block's cards at the
  games section 2 predicts.
- T2: the value's counterfactual does not rank cards like real swaps (rank correlation's interval under 0.3).

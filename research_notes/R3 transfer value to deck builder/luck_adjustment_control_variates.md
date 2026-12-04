# Luck adjustment and control variates from a learned value (and from cheap correlated simulation)

Status: partial. About 24 tool calls, over the 15-call guideline, because PDF fetches for DIVAT, MIVAT, Zinkevich and the MFMC survey returned binary and had to be replaced by HTML mirrors or search snippets. Source tags: **read (HTML)** = fetched arXiv HTML, summarised by the fetch tool, equations not checked by hand; **read (abstract)** = abstract page only; **snippet** = search-result text only, not opened; **not read** = failed to open. Arithmetic labelled "(my arithmetic)" is mine.

## 1. AIVAT: construction, and what it needs from the value

### Takeaway
AIVAT is an unbiased estimator for any heuristic value function, so a poor value only costs variance, never bias. Its corrections run at chance events and at the decisions of players whose strategy is known, including the agent itself. The measured gain depends strongly on value quality and on how many players' strategies are known.

### Cited Findings
- Setup: players split into P_a (strategies known, always includes chance) and P_o (unknown, never corrected). Partition H of P_a decision states; within each part the unknown players' reach probabilities are equal, no state precedes another, and action sets are merged. Partition W of terminal states matches H. Base value = reach-weighted average payoff over the terminal states in the observed terminal's W part (an imaginary-observation estimate). Correction k_H(z) = (value before the observed P_a choice, averaged over actions with P_a reach) minus (value after the observed action). AIVAT(z) = base + sum over H of k_H(z). [read (HTML) — arXiv 1612.06915](https://ar5iv.arxiv.org/html/1612.06915)
- Each k_H has expectation zero (Lemma 1); summing gives an unbiased estimator (Theorem 1). Unbiasedness needs the three partition conditions above, and holds for any u_h(a). With perfect values and full strategy knowledge, the sum equals the true expected value on every game. [read (HTML) — 1612.06915](https://ar5iv.arxiv.org/html/1612.06915)
- The paper's own value came from self-play values computed with MCCFR; for zero-sum games u_h(a) = -w_H(a). [read (HTML) — 1612.06915](https://ar5iv.arxiv.org/html/1612.06915)
- Measured per-game SD, chips vs AIVAT (same paper, read (HTML)):
  - Leduc, self-play, 100k games, true value 0: chips 3.513, MIVAT 2.327 (about 34% cut), MIVAT+IO 1.928, AIVAT with P_a={chance, x} 0.00643, with P_a={chance, x, y} 0.00377. Best case: both strategies and values match exactly. [1612.06915](https://ar5iv.arxiv.org/html/1612.06915)
  - Leduc, dissimilar strategies (opponent y plays random call/raise, values from x's self-play): chips 5.761; MIVAT 4.412 (about 23%); MIVAT+IO 4.295 (about 25%); AIVAT P_a={c,x} 1.437 (about 75%); P_a={c,y} 2.983 (about 48%). [1612.06915](https://ar5iv.arxiv.org/html/1612.06915)
  - Heads-up no-limit hold'em, self-play, 1M games: chips 25.962, MIVAT 21.293 (about 18%), MIVAT+IO 16.073, AIVAT 8.095 (about 69%). [1612.06915](https://ar5iv.arxiv.org/html/1612.06915)
  - HUNL, dissimilar strategies, value from a very small abstraction: chips 26.308, MIVAT 21.546, MIVAT+IO 16.051, AIVAT 8.301 (about 68%). The paper calls this a conservative value. [1612.06915](https://ar5iv.arxiv.org/html/1612.06915)
- The abstract's "more than a factor 10 in hands" matches the HUNL SD ratio: (26.3/8.3)^2 is about 10.1 (my arithmetic). [1612.06915](https://ar5iv.arxiv.org/html/1612.06915)
- The published AAAI-18 version (Burch, Schmid, Morrill, Moravcik, Bowling; doi 10.1609/aaai.v32i1.11481) reports an 85% SD cut in a man-machine poker match. Snippet only, not opened. [AAAI page](https://ojs.aaai.org/index.php/AAAI/article/view/11481)
- Lineage, snippet only: DIVAT (Zinkevich, Bowling, Bard, Kan, Billings, AAAI 2006) needs a strategy for all players to produce values; MIVAT (White and Bowling, IJCAI 2009) allows an arbitrary learned value after chance events but does not correct player actions. [snippet, AAAI06-092](https://cdn.aaai.org/AAAI/2006/AAAI06-092.pdf); [snippet, IJCAI 2009](https://ijcai.org/proceedings/2009/326)
- A 2026 preprint, AV-AIVAT (arXiv 2608.06362, Aug 2026, not peer reviewed as far as the text shows), keeps the same conditional mean-zero correction but lets the value be refit online from past hands only, so the value at hand t never uses hand t. Median raw-to-AIVAT variance ratio 54.4x over 15 HUNL runs (range 24.2x to 86.0x); Leduc 8.08x (SD 3.96 raw vs 1.39). Predictable online values recovered 77 to 79% of the frozen-to-oracle variance gap in two Leduc mismatch profiles. [read (HTML) — 2608.06362](https://arxiv.org/html/2608.06362)
- A 2026 preprint by Kim and Sandholm (arXiv 2605.14261), tested only on 10,000 six-player Pluribus hands, shows a heuristic value fit to the evaluation data can be tuned to fake any result (win rates about 2000 mbb/h for all 14 players under variance minimisation; both significant wins and losses under t-stat optimisation). Their recommendation: fix the value before seeing evaluation data. Uncertainty-weighted (inverse-variance) combination of estimates buys about 24.5% lower SE in one configuration, but adds bias (Prop. 3: about Cov(w, v)/E[w]), estimated at 3 mbb/h in one setting and about 80 mbb/h in another. [read (HTML) — 2605.14261](https://arxiv.org/html/2605.14261v1)

### Inferences
- Unbiasedness does not depend on the value, so a learned value trained on the same games being scored is a bias channel only if it leaks the outcome. The Kim and Sandholm result says the defence is to freeze the value on a separate set of games first (my reading of their recommendation, consistent with AV-AIVAT's predictability condition).
- Variance removed depends on how well the value tracks the expected outcome after each decision; known strategies at the player's own decisions are where most of the gain came from in Leduc (75% with P_a including x vs 23% MIVAT).

### Gaps
- Exact published numbers for DIVAT (Zinkevich 2006; Billings and Kan ICGA 2006) were not retrieved; PDFs failed.
- MIVAT (White and Bowling 2009) numbers were not retrieved beyond the abstract-level snippet.
- No measured curve of SD reduction vs value quality for a *weaker* value beyond the HUNL abstraction comparison and the Leduc P_a variants was found.

## 2. Multi-fidelity and control variates from a cheaper correlated simulation

### Takeaway
For a single control variate with known mean, the variance at the optimal coefficient is Var(f)(1 - rho^2), so correlation is what pays. Multifidelity Monte Carlo (MFMC) generalises this to several cheap models, with nested sample sizes, and is unbiased when the cheap models' expectations are estimated on the same nested samples.

### Cited Findings
- Control variate estimator: mu_CV = mean of f(z_i) + alpha (mu_W - mean of w_i). Optimal alpha = Cov(f, W)/Var(W); the variance at that alpha is (1/n)(Var f - Cov^2/Var W). [read (HTML) — arXiv 2403.08627](https://arxiv.org/html/2403.08627v1)
- MFMC mean: a high-fidelity mean plus alpha_k times the difference between low-fidelity means evaluated on the nested samples m_k and m_{k-1}. Optimal alpha_k = rho_{1,k} sigma_1 / sigma_k. Unbiased, because each correction term has the same expectation at both sample sizes. [read (HTML) — 2403.08627](https://arxiv.org/html/2403.08627v1)
- Optimal sample allocation depends on costs w_k and rho_{1,k}. MFMC beats single-fidelity MC of the same cost only when the model-cost and correlation conditions hold; the paper defers the exact conditions to its Corollary 3.5 and did not state them in the text I read. [read (HTML) — 2403.08627](https://arxiv.org/html/2403.08627v1)
- The survey by Peherstorfer, Willcox and Gunzburger (arXiv 1806.10761, SIAM Review 60(3), 2018) gives the same optimal weight (correlation times the SD ratio) and says MFMC is cheaper when models are sufficiently correlated and low-fidelity costs are low. [snippet — 1806.10761](https://arxiv.org/pdf/1806.10761); PDF fetch failed, so not read.
- Veness, Lanctot and Bowling (NeurIPS 2011, "Variance Reduction in Monte-Carlo Tree Search") tested common random numbers, antithetic variates and control variates on Pig, Can't Stop and Dominion, stochastic single-agent games. The abstract gives no numbers. [read (abstract) — NeurIPS 2011 abstract](https://proceedings.neurips.cc/paper/2011/hash/d736bb10d83a904aefc1d6ce93dc54b8-Abstract.html); full paper PDF failed.
- Arithmetic (my arithmetic, for the reader's planning): with optimal alpha the SD factor is sqrt(1 - rho^2) and the variance factor is 1 - rho^2. rho 0.5 gives variance factor 0.75; rho 0.7 gives 0.51; rho 0.9 gives 0.19.

### Inferences
- A cheap greedy player's games on the same seeds as the searching player's games are a natural single control variate. I found no source that uses that exact pairing for card-game decks.

### Gaps
- Nelson and Law/Glasserman textbook treatments were not read (no time budget).
- No source found that uses a cheap-player control on shared seeds for an expensive-player comparison in a card game.

## 3. Luck adjustment or value-based control variates in card games, or to compare decks or designs

### Takeaway
I found no formal source that uses a learned value to compare two decks or two designs with one fixed player. Card-game uses I found are for agent evaluation (poker) or MCTS variance (Dominion, as a stochastic single-agent test). Hearthstone card-evaluation practice uses a draw-based win-rate with a community-made adjustment, not a published control variate.

### Cited Findings
- "Evolving the Hearthstone Meta" (arXiv 1907.01623) ranks cards by deck win rate when drawn or played and tests the effect of nerfs. Snippet only. [snippet — 1907.01623](https://ar5iv.arxiv.org/html/1907.01623)
- A community tracker comment says played-card win rates are biased upward (cards are played when already winning) and uses a draw-win-rate with an adjustment for cards drawn. Community comment, not a method paper. Snippet only. [snippet — pcgamer Hearthstone evaluation article](https://pcgamer.com/how-to-stop-evaluating-hearthstone-cards-wrong)
- Poker-sized luck in Hearthstone: an HSReplay analysis of mulligan luck found a 5 to 13% win-rate effect from going first with a playable 1-drop. Snippet only, not opened. [snippet — HSReplay](https://articles.hsreplay.net/2017/02/08/mulligan-luck-in-the-arena/)
- The poker DIVAT/AIVAT line is for agent evaluation, not design comparison. [1612.06915](https://ar5iv.arxiv.org/html/1612.06915)

### Gaps
- No measured use of luck adjustment for deck or design comparison found in Magic, Hearthstone, Dominion or another card game, beyond the community draw-win-rate comment above.

## 4. Testable implications

(i) Unbiased variance reducer for two decks with one fixed player
- Build the AIVAT-style estimator with P_a = {chance, the fixed player}; the fixed player's known strategy makes its own decisions correctable, and chance (deck order, hand, prizes) is corrected as in MIVAT. Test: on a fixed seed set, compare the score difference between two decks with and without the correction; the mean difference must match the raw mean within noise (bias check with zero-expectation property).
- Freeze the value on a separate set of games before the evaluation games (Kim and Sandholm; AV-AIVAT predictability). Test: fit on games set A, score set B, and compare SD with a value fit on the scored games.
- Expected gain: depends on value quality; the Leduc P_a result suggests large SD cuts are possible when the fixed player's decisions are a big share of the variance. Test the SD ratio on a pilot before committing.

(ii) Cheap but biased signal that real games then check
- A cheap greedy player on the same seeds as the searching player is a control variate (MFMC form). It is unbiased only if its expectation is estimated on the same nested samples. Test: rho between the two players' scores per deck pair on a pilot; then predicted variance factor 1 - rho^2.
- A value fitted from cheap games and used on real games is biased only through leakage; check it by holding out games.

(iii) Result that would show the idea is not worth building
- Correlation rho below about 0.3 between the value (or cheap-player score) and the real game score gives variance factor above 0.9, i.e. under 10% cut, which won't offset the cost of the value or the cheap player.
- If the value-corrected SD is not at least about 0.8 of the raw SD on a held-out pilot, stop.
- If the corrected mean differs from the raw mean by more than the raw standard error on repeated seed sets, the correction is biased and must be dropped.
- Scale check (my arithmetic): with raw SD 0.47 and win-rate effects 0.01 to 0.014 (1.0 to 1.4 points), independent-arm detection at 80% power, alpha 0.05, needs about 35k games per arm at 1 point; the 0.2 point effect needs about 25 times more (about 0.9M per arm). Halving the variance halves these counts. If the variance reducer cannot cut SD by roughly 30% or more, it does not change which effects are detectable at feasible budgets.

# Gradient estimation over deck composition and card-level win-rate statistics

Source tags: **[read]** = fetched and checked against the page text; **[partly read]** = only part of the document was reached; **[abstract]** = abstract only; **[snippet]** = search-result text only, not opened. "My arithmetic" and "my reasoning" mark claims I derived; they have no source.

Coverage note: about 14 sources were used, and some search results were pulled from a fetch tool's summary rather than verbatim text. The Mohamed et al. measure-valued section was not reached. The COG24 Magic drafting paper could not be opened (the URL returned 404 and the redirect failed), so nothing from it is used here.

## KQ1. Estimating d(expected win rate)/d(deck counts) with score-function, IPA and weak derivatives

### Takeaway
The standard estimators are built for a parameter that enters a continuous density. A card count is an integer, and a whole-card change is a step, not an infinitesimal. The usable route is a finite difference (or a weak derivative for the discrete draw distribution) with common random numbers, and the score-function estimator needs a variance reducer. Its variance was not measured on this problem; the claims below come from the survey and the original paper.

### Cited Findings
- Mohamed et al. survey three gradient-estimator families (pathwise, score-function, measure-valued) for the gradient of an expectation with respect to the parameters of the distribution being integrated. — [Mohamed et al. 2020, arXiv 1906.10652](https://arxiv.org/abs/1906.10652) [abstract]
- On the score-function estimator, the survey says "it will be important to use some form of variance reduction to obtain competitive performance," and that the estimator "is commonly used with a control variate." It also describes a baseline that "replaces the cost function with a shifted version of it," and says this keeps the estimator unbiased. — [Mohamed et al. 2020](https://arxiv.org/html/1906.10652v2) [partly read: sections 3-4.3 via fetch summary; a score-function baseline is unbiased because the score has zero mean]
- Glynn (1990) presents the likelihood-ratio method, which it also calls the efficient score method, for Monte Carlo gradients. The paper says IPA "is typically more difficult to apply to a given application than the likelihood ratio technique… it often turns out to be statistically more accurate." — [Glynn 1990](https://web.stanford.edu/~glynn/papers/1990/G90a.html) [partly read: intro only; no variance formula seen]
- The weak (measure-valued) derivative was introduced by Pflug (1989), with worked derivations for many common distributions in Heidergott et al. (2003). The discrete case is worked out for the Poisson in the ADEV paper, which attributes it to Heidergott and Vázquez-Abad (2000) and Pflug (1996). — [Mohamed et al. 2020](https://arxiv.org/pdf/1906.10652) [attribution via survey; secondhand]; [ADEV, arXiv 2212.06386](https://arxiv.org/pdf/2212.06386) [snippet]
- A 2021 empirical study describes the measure-valued derivative as unbiased, low-variance, and usable with differentiable and non-differentiable function approximators. — [Carvalho et al. 2021, arXiv 2107.09359](https://arxiv.org/pdf/2107.09359v1.pdf) [snippet]
- A 2025 paper reports that weak derivatives for counterfactual stochastic optimization give O(1) variance in the horizon T, against O(T) for score-function methods. — [arXiv 2510.00297](https://arxiv.org/pdf/2510.00297) [snippet; not verified against full text]

### Inferences (my reasoning, unsourced)
- A count parameter has no derivative. The options are (a) a central or forward finite difference on the count, E[f | k+1] - E[f | k], with the same shuffles and seeds reused in both arms; (b) a weak derivative of the hypergeometric draw distribution, which is a discrete analogue of the same difference; or (c) a score-function estimator on a continuous relaxation of the deck, which is not a deck. Option (a) is what the proposed experiment already does.
- Whole-card changes are large steps. The score estimator is local, so it can only approximate the effect of a one-copy change to first order. Its value for a whole-card change should be checked against a finite-difference run.
- Variance with common random numbers: when the two decks share shuffles and the change alters only the draws after a card is reached, most games produce identical trajectories and the paired difference has low variance. The gain disappears as soon as the changed deck changes the player's decisions from turn 1 (see KQ2).

### Gaps
- Mohamed et al.'s measure-valued section, and its treatment of discrete parameters, were not reached (fetch truncated at about one third of the document).
- No source found that gives a variance number for the score-function estimator on a deck-composition problem.

## KQ2. When the policy that generates the samples also depends on the parameter

### Takeaway
If the player reads the decklist, the expected win rate has two routes from deck to outcome: the chance route (which cards are drawn) and the decision route (what the player does with the deck). A score-function estimator that differentiates only the shuffle covers only the chance part. The decision part needs the score of the player's policy as well, or a separate counterfactual run with the changed deck. The named result is in the decision-dependent (performative) distributions literature; I read only its abstract.

### Cited Findings
- Perdomo et al. (2020) develop risk minimization when predictions influence the outcome they predict, and call the resulting shift performative. Their abstract says that "when ignored, performativity surfaces as undesirable distribution shift, routinely addressed with retraining." — [Perdomo et al. 2020, arXiv 2002.06673](https://arxiv.org/abs/2002.06673) [abstract]
- The decision-dependent gradient literature (Ray, Ratliff, Drusvyatskiy, Fazel, AAAI 2022; Cutler, Díaz, Drusvyatskiy, JMLR 2024) treats gradient estimation of performative risk as a separate problem, and notes that a repeated-gradient method that ignores the distribution shift can converge to the wrong point. — [Cutler et al., arXiv 2110.00800](https://arxiv.org/pdf/2110.00800) [snippet]; [decision-dependent gradient estimation, arXiv 2207.04173](https://arxiv.org/pdf/2207.04173v2) [snippet]

### Inferences (my reasoning)
- Write the objective as E_{chance, policy}[f]. The full derivative is E[f ∇ log p_chance] + E[f ∇ log π_deck], plus a path-dependent term when the policy's effect is not a density. A chance-only estimator is biased whenever the player's choices change with the decklist.
- A decklist read is a deterministic function of the deck (a policy that is a function of θ), so the policy score is zero only if the player's decisions are independent of θ. In a game with full decklist visibility this does not hold, so the chance-only estimate covers only the chance part.
- Practical test: change the player's visible deck information without changing the shuffle. Any win-rate change then measures the policy route.

### Gaps
- I did not verify the exact decomposition in the Perdomo et al. text (the full paper was not reached).
- No source found for a named result specific to a player who reads the deck in a card game.

## KQ3. Importance sampling and off-policy evaluation of a changed chance distribution

### Takeaway
Re-weighting logged games from the current deck to a changed deck is possible only if the full trajectory probability (chance and policy) is known. For a one-card change the chance weights are close to 1, so the effective sample size should be high. The policy weights are the problem. The self-normalized estimator is the standard bias-for-variance trade in off-policy learning.

### Cited Findings
- Swaminathan and Joachims (NeurIPS 2015) argue that the conventional importance-sampling estimator suffers from overfitting to propensities, and propose a self-normalized estimator (the ratio of weighted losses to the sum of weights). They describe it as "biased but asymptotically consistent" and typically lower-variance. — [Swaminathan and Joachims 2015](https://papers.nips.cc/paper/2015/hash/39027dfad5138c9ca0c474d71db915c3-Abstract.html) [snippet]
- No source in the search results gave a numerical effective-sample-size result for this setting. — [search results, 2015 paper pages](https://www.cs.cornell.edu/%7Eadith/docs/CRM_NIPS.pdf) [snippet]

### Inferences (my arithmetic and reasoning)
- Kish effective sample size for weights w_i is (Σw)²/Σw² (standard formula, from memory). For a weight close to 1 on most games, ESS is close to n. Weights diverge as the changed deck pushes the trajectory away from the logged one.
- The chance-only weight for a count change k→k+1 is the ratio of hypergeometric draw probabilities. It is near 1 when the card is rarely drawn by the point of interest, and varies more for early draws.
- The policy weight has no closed form, because the player's policy is a fixed AI (opaque). This is why the IS route cannot replace a re-run with the changed deck.

### Gaps
- No source found on ESS for deck-change IS; the number above is from the formula, not from data.

## KQ4. Card-level statistics from game logs (GIH, OH, GND, IWD) and their biases

### Takeaway
The 17Lands metrics are conditional win rates, each with a different selection rule. GIH (in hand at any point) favours cards in long-game decks, because long games show more cards. OH (opening hand) favours cheap cards and aggressive decks. IWD = GIH - GND is a difference between two conditional rates, and the article that defines it calls it "pretty volatile". No published correction was found in the sources read.

### Cited Findings
- 17Lands metrics, as quoted by the article: GIH WR is "the win rate for the card for all the games it's in your hand"; OH WR is "the win rate for a card if it appears in your opening hand"; GND WR is "a card's win rate if it's in your deck, but you don't draw it during the game" and is "effectively the inverse of GIH WR"; IWD is "how much your win rate increases when a card is drawn, which is the difference between GIH WR and GND WR." — [17Lands: In Defense of the Data](https://mtgazone.com/17lands-in-defense-of-the-data/) [read via fetch summary; quoted]
- The same article states the GIH bias: it "still biases towards cards which are in more controlling decks, as longer games get to see more cards." It says OH WR is biased toward cheap cards and aggressive decks. — [17Lands: In Defense of the Data](https://mtgazone.com/17lands-in-defense-of-the-data/) [read via fetch summary]
- The article names draft-difficulty, pilot skill and deck-construction as confounders for colour-pair win rates. It describes no statistical correction; its advice is to compare within colours and against a proper baseline (about 56% on 17Lands). — [17Lands: In Defense of the Data](https://mtgazone.com/17lands-in-defense-of-the-data/) [read via fetch summary]
- The article calls IWD "pretty volatile" and says it uses it only when extreme. — [17Lands: In Defense of the Data](https://mtgazone.com/17lands-in-defense-of-the-data/) [read via fetch summary]
- Naming: the article uses "GND", not "GD". Some search snippets say GIH "tracks drawing the card rather than the card entering hand"; a second snippet says the stat "counts even if the card is never cast." — [Starcity, 17Lands guide](https://articles.starcitygames.com/2021/03/25/using-17lands-com-as-a-resource-to-improve-at-limited/) [snippet]

### Inferences (my reasoning)
- A drawn-vs-not-drawn contrast within one deck is confounded by game length: a card is drawn more often in games that run longer, and game length also drives the outcome. The shuffle is random, so the draw itself is exogenous, but conditioning on game length (a mediator) is not.
- Mulligans change the hand before the game starts, so OH and GIH are both affected. The article does not discuss mulligans.
- A regression of result on "drawn by turn T" (fixed effects for the deck) controls for the deck, but not for time-to-draw. Matching on turn-of-first-draw, or using turn-limited windows, would reduce the length bias. This is untested and should be checked against swap tests.

### Gaps
- No 17Lands methodology page was read directly.
- No published correction for length or survivorship bias in GIH was found.
- "GNS" (games not seen) was not found in any source; the closest term is GND.

## KQ5. Game-AI papers that estimate card values from simulated games

### Takeaway
I found no paper that estimates card values from drawn/not-drawn contrasts in simulated games and checks them against swap tests or real outcomes. The closest work is a regression of simulated results on unit costs (STEP, ToG 2024, snippet) and a regression of face cost on attributes (Hearthstone analysis, read). Neither validates against win rates.

### Cited Findings
- The STEP paper (IEEE Transactions on Games, 2024) estimates unit point costs by linear regression on results of MCTS-agent games in a turn-based wargame, not a card game. — [STEP ToG24](https://repository.essex.ac.uk/39193/1/STEP-ToG24.pdf) [snippet]
- Bursztein's Hearthstone analysis fits card cost as a linear function of attributes by ordinary least squares, and ranks cards by the gap between "true" and face cost. It reports no validation against win rates; the only evidence is that a nerf "as predicted by our algorithm" happened and that zoo decks use many undervalued cards. — [Bursztein, Hearthstone card values](https://elie.net/blog/hearthstone/how-to-find-automatically-hearthstone-undervalued-cards) [read]
- A 2020 AIIDE paper argues card strength cannot be judged in isolation and should be tested in simulated matches within the current meta. — [AIIDE-20 "Chaos Cards"] [snippet; no URL retained]

### Gaps
- No numbers on agreement between simulated-game card values and swap tests or real outcomes were found in the sources read.

## Testable implications

Items are for the proposed deck-builder transfer study. Each is a hypothesis, not a result.

(i) An unbiased estimator or variance reducer for card prices:
- Common random numbers: paired runs over the same shuffle seeds, for old and new deck, should give a per-card difference with variance well below the unpaired variance. Test: measured variance ratio on a fixed set of 2 to 4 card changes.
- Chance-only versus chance-plus-policy: changing only the decklist visible to the player (shuffle fixed) must give a nonzero effect if the policy route matters. Test: if the effect is zero for a card that the shuffle-only estimator predicts is strong, the chance-only estimator is biased for that card.
- Unpaired sample-size check (my arithmetic, sd 0.47 per game, two-sided 5%, 80% power): about 0.9 million games per arm to detect 0.2 points, and about 20,000 per arm to detect 1.4 points. Paired designs with a low discordance rate need far fewer; the discordance rate is the quantity to measure.

(ii) A cheap but biased signal that real games then check:
- GIH-style statistic (cards in hand at any turn) versus a turn-limited statistic (cards drawn by turn T, for several T). If the turn-limited value tracks the paired-run value better than GIH does, length bias is the dominant term. Test: rank agreement with paired-run values over at least 10 cards.
- Regression of result on drawn-by-turn-T with deck fixed effects, compared with the paired-run effect. Test: sign agreement and rank correlation on a held-out set of cards.
- Self-normalized importance weights for a changed chance distribution, checked against a fresh run with the changed deck. Test: bias against the fresh run, and ESS reported with each estimate.

(iii) What result would show the idea is not worth building:
- Paired-run effects for a set of about 10 cards do not beat measured noise (the paired standard error), or do not replicate on a second seed.
- The chance-only estimator and the paired-run estimator agree within noise for all tested cards, and the stat from game logs (turn-limited or regression) does not rank cards better than the simple GIH-style count. In that case the logs add nothing the cheap pilot does not.
- Policy-route effects are as large as the chance-route effects for most cards: then the chance-only estimator is not a useful signal and only full re-runs are worth the cost.

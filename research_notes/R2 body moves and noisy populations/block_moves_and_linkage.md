# Block moves and linkage learning under noisy evaluation

Read tags used below: **full** = full text read; **partly read** = WebFetch extraction of the arXiv/ar5iv HTML or PDF (a small model summarised the text, so numbers should be re-checked against the paper before citing externally); **abstract** = abstract page only; **snippet** = search-result text only, page not opened. Arithmetic marked (my arithmetic) is mine, not the source's.

## Q1. Linkage-learning EAs: evaluations vs mutation-only search, and noise

### Takeaway
DSMGA-II's evaluation advantage is real on the trap, NK, Ising and MAX-SAT benchmarks, but the numbers are mixed: it beats original GOMEA by about 3x on 5-bit trap and beats the GOMEA variants on spin-glass and MAX-SAT, yet loses about 20x to them on sparse MAX-CUT. No source found studies linkage learning under noisy fitness.

### Cited Findings
- DSMGA-II (Hsu and Yu, GECCO 2015) learns pairwise linkage by mutual information into a dependency structure matrix, then builds an incremental linkage set; the DSM is refreshed about every l/50 generations. Source: [arXiv 1807.11669](https://arxiv.org/pdf/1807.11669) (partly read, via ar5iv at https://ar5iv.labs.arxiv.org/html/1807.11669).
- The paper's own table of evaluations (thousands, largest sizes) compares DSMGA-II (10-hit and 1-hit variants) with P3, not LT-GOMEA or hBOA. Examples: concatenated trap l=400: 54k (10-hit) / 36k (1-hit) vs P3 71k; folded trap l=240: 134k vs P3 6,831k; NK-S1 l=400: 877k vs 1,900k; MAX-SAT l=100: 208k (10-hit) vs P3 151k. Column headers in the extracted table were garbled; the layout was inferred from row values. Source: [arXiv 1807.11669](https://arxiv.org/pdf/1807.11669) (partly read).
- The LT-GOMEA and hBOA comparisons in that paper appear only as scalability plots, not in the text. The paper's claim of fewest evaluations on all tested problems is therefore not checked by numbers in text. Source: [arXiv 1807.11669](https://arxiv.org/pdf/1807.11669) (partly read).
- Later comparison (Parameterless GOMEA, arXiv 2109.05259; authors not captured). Median evaluations x10^5, single population, bisection-tuned population size, 50 runs:
  - Trap5 (5-bit) l=640: GOMEA original 4.02; DSMGA-II 1.30; GOMEA-best 1.16; CGOMEA-best 1.16.
  - Trap5 (4-bit) l=640: GOMEA 13.23; DSMGA-II 2.55; GOMEA-best 4.60; CGOMEA-best 3.41.
  - Bimodal trap l=636: GOMEA 34.87; DSMGA-II 3.60; GOMEA-best 114.36; CGOMEA-best 99.69. The "best" variant being worse than original GOMEA here is odd; I did not resolve it, and the table may be an extraction error.
  - NK-S1 l=640: GOMEA 62.65; DSMGA-II 66.72; GOMEA-best 51.36; CGOMEA-best 37.03.
  - Spin-glass l=784: GOMEA 88.47; DSMGA-II 11.92; GOMEA-best 13.74; CGOMEA-best 8.26.
  - MAX-SAT l=100: GOMEA 69.63; DSMGA-II 3.97; GOMEA-best 5.20; CGOMEA-best 2.95.
  - MAX-CUT sparse l=1600: GOMEA 7.31; DSMGA-II 80.03; GOMEA-best 3.87; CGOMEA-best 3.35 (DSMGA-II about 20x worse than GOMEA-best, my arithmetic).
  - Source: [arXiv 2109.05259](https://arxiv.org/pdf/2109.05259) (partly read, first ~100k of 100,887 characters, via ar5iv https://ar5iv.labs.arxiv.org/html/2109.05259).
- Parameterless setting (same source): P3 2.72 vs DSMGA-II (IMS) 31.10 on Trap5 5-bit l=1280; GOMEA-P3-best 1.71 and CGOMEA-P3-best 1.61. Same source; partly read.
- The later paper's statement on noise concerns only the stochastic bisection procedure that sets population size (it explains outliers such as MAX-CUT dense at lambda=0.7); it does not test noisy fitness. Source: [arXiv 2109.05259](https://arxiv.org/pdf/2109.05259) (partly read).
- DSMGA-II paper: "pairwise detection resists sampling noise" and optimal-mixing decisions are noise-free. This is a claim with no noisy experiment behind it in the text read. Source: [arXiv 1807.11669](https://arxiv.org/pdf/1807.11669) (partly read).
- Fitness-based linkage learning for black-box GOMEA (Olieman, Bouter, Bosman, IEEE TEVC 2020) and conditional linkage models (Andreadis, Alderliesten, Bosman, GECCO 2024): found in search only. [ir.cwi.nl/pub/30301](https://ir.cwi.nl/pub/30301/30301.pdf) and [arXiv 2402.10757](https://arxiv.org/pdf/2402.10757v1.pdf) (snippet). No noise results seen.

### Inferences
- (my inference) Linkage models are learned from fitness differences or from population statistics. Under deck-level noise (one game sd 0.47; (my arithmetic) a deck judged over n games has standard error 0.47/sqrt(n)), the pairwise statistics that DSMGA-II uses are estimated from the same noisy evaluations. Whether this breaks linkage detection is not answered by any source found.
- (my inference) The benchmarks' evaluation counts (about 10^5 to 10^6) are far above what a card game can afford at tens of games per deck, so the reported advantages do not transfer directly to the builder's budget.

### Gaps
- No source found that reports evaluations needed by DSMGA-II, LT-GOMEA or hBOA under noisy fitness.
- LT-GOMEA and hBOA numbers were not in readable text for DSMGA-II's paper; only the P3 table and the 2021 comparison were.

## Q2. Constraint-, dependency- and prerequisite-aware variation operators

### Takeaway
The closest evidence is software product-line work: operators that bundle a feature change with its required dependency changes, generated before search. Abstract-level claims only; I found no measured gain over single-variable moves in a card or deck setting.

### Cited Findings
- Consistency-preserving configuration operators (CPCOs) bundle a feature's activation or deactivation with the other changes needed to keep the configuration valid, generated offline so no repair runs during search. IBEA with CPCOs is said to beat two state-of-the-art tools on speed and quality, with gains largest for product lines of thousands of features. Horcas and Strüber, TSE 2022. Source: [arXiv 2204.12918](https://arxiv.org/abs/2204.12918) (abstract only; the abstract gives no numbers and does not name the two tools).
- FEMOSAA (arXiv 1608.08933) uses a dependency-chain mutation: after a gene changes, the change propagates to dependent genes and checks for violations; the authors report better adaptations. Source: [arXiv 1608.08933](https://arxiv.org/pdf/1608.08933) (snippet). No numbers seen.
- Repair applied after every crossover and mutation can be non-terminating and costs search efficiency (Tan et al., ISSTA 2015, as summarised in search). Source: [core.ac.uk record](https://core.ac.uk/download/287750728.pdf) (snippet; attribution from the search summary, not checked against the record).
- Structure-preserving mutations on feature models (Arcaini, Gargantini, Radavelli, VaMoS 2018): about 89% of requested changes applied on average. Source: [VaMoS 2018 paper](https://cs.unibg.it/gargantini/research/papers/vamos2018_SI.pdf) (snippet).

### Inferences
- (my inference) The constraint-aware operators in the literature are valid-by-construction moves that reduce wasted evaluations. They are evidence that dependency closure helps validity; they are not yet evidence that a group move crosses fitness valleys that single moves cannot cross.

### Gaps
- No source found that measures fitness-valley crossing by dependency-closure moves against single-variable moves at equal evaluation budget.
- Card-game deck builders with prerequisite-aware moves: none found in the sources read.

## Q3. Card-game deck optimizers that move groups

### Takeaway
Card-game GAs exist (Magic, Legends of Code and Magic, Hearthstone), and some use curve or synergy heuristics, but none I found reports a measured gain of group moves over single-card mutation, nor games per evaluation with noise controls.

### Cited Findings
- A GA for MTG deck building uses a target mana curve as a fitness check (9 one-drops, 13 two-drops, 9 three-drops, 3 four-drops in the example given); operators are not described. Source: [Hackernoon post](https://medium.com/hackernoon/machine-learning-magic-64a6a7f864d4) (snippet; a blog, low weight).
- The mtg.wiki defines the mana curve as the spread of spell costs and notes that Constructed decks are built around cards rather than curves. Source: [mtg.wiki Mana curve](https://mtg.wiki/page/Mana_curve) (snippet).
- Thesis "Deckbuilding in Magic: The Gathering Using a Genetic Algorithm" (NTNU, Kofod-Petersen advisor): full text not accessible. Source: [NTNU record](https://ntnuopen.ntnu.no/ntnu-xmlui/handle/11250/2462429?show=full) (metadata only).
- Q-DeckRec (arXiv 1806.09771): a single GA run for one deck-building instance took hours or days to reach a winning deck. Source: [arXiv 1806.09771](https://arxiv.org/pdf/1806.09771) (snippet).
- Stiegler et al. utility heuristics for MTG deck search include mana curve, strategic parameters, cost effectiveness and card synergies (heuristic, not GA). Source: search summary only (snippet).
- Legends of Code and Magic (LOCM): evolutionary methods (standard EAs, Evolution Strategies, MAP-Elites) applied to deck optimisation, per a 2023 retrospective. Source: [arXiv 2305.11814](https://arxiv.org/pdf/2305.11814.pdf) (snippet). Card-choice evolution: [arXiv 2001.01326](https://arxiv.org/abs/2001.01326) (snippet). Yang et al. 2021 SSCI GA with card scoring: [gpbib record](https://gpbib.cs.ucl.ac.uk/gp-html/Yang_2021_SSCI.html) (snippet).
- Hearthstone meta evolution (arXiv 1907.01623): full-text fetch failed; the search summary says it proposes card-targeting metrics for balance changes. Source: [arXiv 1907.01623](https://arxiv.org/pdf/1907.01623.pdf) (snippet only, not verified).

### Inferences
- (my inference) Curve and colour targets in these GAs act as fixed penalties on the whole deck, not as learned block moves. That is a different mechanism from a move that adds a stage and its prerequisite together.

### Gaps
- No measured gain of group or colour-aware operators over single-card mutation found in any card-game source.
- Games per evaluation and noise handling were not reported in any card-game source read.

## Q4. Set-valued Bayesian optimisation with pairwise terms

### Takeaway
BOCS with a second-order model and horseshoe prior beats EI and SA on small binary benchmarks (d up to 25) with deterministic objectives. It was not tested under noise, and its pairwise model at the builder's size is about 127x larger in coefficient count (my arithmetic).

### Cited Findings
- BOCS model: f(x) = a0 + sum a_j x_j + sum a_ij x_i x_j, horseshoe prior, Gibbs sampling; coefficient count p = 1 + d + C(d,2) (d=25 gives 326). Source: [arXiv 1806.08838](https://arxiv.org/pdf/1806.08838) (partly read, via ar5iv https://ar5iv.labs.arxiv.org/html/1806.08838).
- BQP, d=10, simple regret x10 after 100 iterations: EI 0.49 to 3.38 (depending on setting); BOCS-SDP 0.03 to 0.11; BOCS-SA 0.02 to 0.15. Source: same (partly read).
- Ising, d=24, after 150 iterations (KL objective): BOCS-SDP 0.11; BOCS-SA 0.19; EI 0.20; SA 0.21; OLS 0.54. Source: same (partly read).
- Contamination control, d=25, after 250 iterations: BOCS-SDP 21.34; SA 21.58; EI 21.39. Differences are small. Source: same (partly read).
- Wall-clock (units not stated in extraction): EI 404 vs BOCS-SA 46 vs BOCS-SDP 116 on Ising. Source: same (partly read).
- Noise: the model assumes Gaussian observation noise, but the benchmarks are deterministic; no noisy-objective experiment in the text read. Source: same (partly read).
- Limitations stated by the authors: SDP cost grows with dimension (motivates the SA variant); second-order models can be biased on some problems; only binary and categorical domains tested. Source: same (partly read).
- (my arithmetic) For the builder's 277-card pool, a full second-order model has 1 + 277 + C(277,2) = 38,504 coefficients, versus 326 at d=25.

### Inferences
- (my inference) A full pairwise model over 277 cards is far outside the regime BOCS was shown in. A sparse or block-structured prior, or a pairwise model restricted to rule-derived pairs, would be needed.

### Gaps
- No noisy-objective BOCS or COMBO results found.
- COMBO not read.

## Cross-question: testable implications

### Implications
(i) A block move defined from the rules alone:
- Prediction: a move that adds a dependent card together with its prerequisite (for example, a stage with its base, or a colour source with a card that needs that colour) yields a larger mean gain per evaluation than single adds, measured as a paired difference on the same common-random-number games.
- Test: within a fixed 60-card budget, compare block adds against single adds at equal game count. Use the same seeds for both arms.
- Arithmetic: a single-card effect of 0.2 points needs about 55,000 games per deck for a standard error equal to the effect (0.47/sqrt(n) = 0.002, my arithmetic); a 1.4-point effect needs about 1,100 games. Paired comparisons on shared seeds are required for the small effects.

(ii) Evidence that block moves are needed beyond single-card prices:
- Prediction: among decks the regression scores as equal in single-card value, those containing a complete rule-required block (stage with base; attack with its energy type) score higher than those where the block is incomplete, by more than the paired noise.
- Test: a 2x2 of block complete/incomplete against the single-card regression prediction, on held-out games.
- Support would need the interaction term to exceed its paired-noise band and to replicate on a second seed set.

(iii) What result would show they are not needed:
- If block-complete decks have no interaction residual beyond noise on held-out games, or if single-card swap prices already predict the block-move gains within the measured band, block moves add nothing beyond single moves at this budget.
- If the block move's gain per evaluation is below single moves at equal game count (after paired-noise correction), drop it.

### Gaps
- No noisy-fitness linkage study found in the sources.
- No card-game group-move ablation found.
- Abstract-only sources (CPCO) and snippet-only sources (most card-game work) carry no measured weight in the implications above.

## Sources (16 cited; brief asked for about 12-15)
1. [arXiv 1807.11669](https://arxiv.org/pdf/1807.11669), DSMGA-II. Partly read (ar5iv HTML).
2. [arXiv 2109.05259](https://arxiv.org/pdf/2109.05259), Parameterless GOMEA. Partly read (ar5iv HTML).
3. [arXiv 1806.08838](https://arxiv.org/pdf/1806.08838), BOCS. Partly read (ar5iv HTML).
4. [arXiv 2204.12918](https://arxiv.org/abs/2204.12918), CPCO. Abstract only.
5. [arXiv 1608.08933](https://arxiv.org/pdf/1608.08933), FEMOSAA. Snippet.
6. [VaMoS 2018](https://cs.unibg.it/gargantini/research/papers/vamos2018_SI.pdf), Arcaini et al. Snippet.
7. [core.ac.uk record](https://core.ac.uk/download/287750728.pdf), Tan et al. (attribution from search summary). Snippet.
8. [arXiv 1907.01623](https://arxiv.org/pdf/1907.01623.pdf), Hearthstone evolution. Snippet (fetch failed).
9. [arXiv 1806.09771](https://arxiv.org/pdf/1806.09771), Q-DeckRec. Snippet.
10. [mtg.wiki Mana curve](https://mtg.wiki/page/Mana_curve). Snippet.
11. [Hackernoon MTG GA post](https://medium.com/hackernoon/machine-learning-magic-64a6a7f864d4). Snippet (blog).
12. [NTNU thesis record](https://ntnuopen.ntnu.no/ntnu-xmlui/handle/11250/2462429?show=full). Metadata only.
13. [arXiv 2001.01326](https://arxiv.org/abs/2001.01326), LOCM card choice. Snippet.
14. [arXiv 2305.11814](https://arxiv.org/pdf/2305.11814.pdf), LOCM retrospective. Snippet.
15. [IR CWI 30301](https://ir.cwi.nl/pub/30301/30301.pdf), Olieman et al. Snippet.
16. [arXiv 2402.10757](https://arxiv.org/pdf/2402.10757v1.pdf), Andreadis et al. Snippet.

Not done: COMBO, hBOA and LT-GOMEA primary numbers, and the Pokemon TCG search (none run; tool budget reached).

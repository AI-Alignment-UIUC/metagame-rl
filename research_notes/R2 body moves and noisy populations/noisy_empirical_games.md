# Noisy empirical games: sample needs, allocation, and solution concepts under noise

Scope: 8-12 seat population; each matchup win rate estimated from simulated games (per-game sd about 0.47). Known and excluded: Balduzzi 2018, Lanctot 2023, Ficici/Melnik/Pollack 2005, Bucci/Pollack 2003.

Source tags: [full-ish] = read via WebFetch over most of the HTML text (summarizer output, not verbatim); [abstract] = arXiv/publisher abstract only; [snippet] = search-result summary only; [unread] = fetch failed or returned binary PDF data.

Source-reading caveat: 7 of 12 sources came back as abstract, snippet, or binary dump. Only Rowland et al. gave section-level detail. Every number below from other papers is unverified.

## Q1. Rowland et al. 2019: samples per matchup for ResponseGraphUCB and alpha-Rank

### Takeaway
Rowland et al. give a Hoeffding-type bound of O(Δ^-2 log(1/(δΔ))) samples for ResponseGraphUCB, where Δ is the smallest payoff gap between profiles differing in one player's strategy. The static alpha-Rank bound (infinite-alpha) is N > 8 Δ^-2 M_max^2 log(2|S|K/δ) per profile. Their experiments needed about 1e3 samples per profile, with a 1e5 interaction budget on soccer. Constants and payoff scale must be checked against the paper before use.

### Cited Findings
- ResponseGraphUCB needs at most O(Δ^-2 log(1/(δΔ))) samples, correct with probability at least 1-2δ, with Hoeffding bounds (Section 4.1, Theorem 4.2); the response graph is correct with probability at least 1-δ (Theorem 4.1) — [Rowland et al., arXiv 1909.09849](https://arxiv.org/pdf/1909.09849) [full-ish via https://arxiv.org/html/1909.09849v4]
- Infinite-alpha: N_s > 8 Δ^-2 M_max^2 log(2|S|K/δ) samples per strategy profile suffice for exact recovery of the transition matrix with probability at least 1-δ (Theorem 3.2); M_max bounds the payoffs, |S| is the number of profiles, K the number of players — [Rowland et al.](https://arxiv.org/html/1909.09849v4) [full-ish]
- Finite alpha: the requirement also depends on alpha, epsilon and a function g(alpha, eta, m, M_max), and grows with alpha (Theorem 3.1) — [Rowland et al.](https://arxiv.org/html/1909.09849v4) [full-ish]
- Experiments: soccer and poker need roughly 1e3 samples per strategy profile for reasonably accurate rankings with finite alpha; soccer uses a 1e5 interaction budget with 10 strategies per player (900 two-arm bandit problems) (Section 6, Fig. 6.1, 6.2c) — [Rowland et al.](https://arxiv.org/html/1909.09849v4) [full-ish]
- Bernoulli games: the relaxed R-CP-UCB variant needs roughly an order of magnitude fewer samples than other schemes at similar response-graph error (Fig. 6.2b; no exact numbers in the text) — [Rowland et al.](https://arxiv.org/html/1909.09849v4) [full-ish]
- Poker ranking error has higher variance, attributed to payoff gaps near 0 (Fig. 6.4) — [Rowland et al.](https://arxiv.org/html/1909.09849v4) [full-ish]
- Abstract: the paper "derive[s] sample complexity guarantees required to confidently rank agents" and connects match-outcome uncertainty to ranking uncertainty — [Rowland et al., arXiv abstract](https://arxiv.org/abs/1909.09849) [abstract]

### Inferences
- My arithmetic (not from the paper): the paper's bound scales as 1/Δ^2, and Δ is in payoff units. For win-rate payoffs in [0,1] (M_max = 1) and a gap of 0.03, 8/Δ^2 = 8,889 times log(2|S|K/δ). The log term adds about 10-20 for realistic |S| and δ. This is a loose worst-case order, not a practical target.
- My arithmetic: if payoffs are scaled to [-1,1] (range 2), M_max = 1 corresponds to a range 4 times larger, so sample counts grow about 4x. Confirm the scale in the paper before using any count.
- Experimental budgets of about 1e3 per profile imply that a 10-seat population has roughly 45 unordered pairs (or 90 ordered) per unilateral deviation set, so 1e3 per pair is about 4.5e4 to 9e4 games. That is consistent with the 1e5 soccer budget.

### Gaps
- No exact per-matchup numbers for alpha-IG, and I did not find alpha-IG in the text I read. The sections I read were 0-100k of 135k characters. The final 35k (rest of Section 6 and appendices) was not read.
- Figure-level recovery rates were not extractable.
- The sample-size numbers above are for response graphs over strategy profiles of a symmetric or two-player game. Mapping them to an 8-12 seat population with mixed meta-game profiles is not done.

## Q2. EGA / EGTA with sampling noise: error in estimated Nash equilibrium and regret vs samples per entry

### Takeaway
The main known result is that an equilibrium of the empirical game is an approximate equilibrium of the true game, with slack set by sampling error. Tuyls et al. give about 2-epsilon (from search snippet only), Areyan Viqueira et al. (2019) give two-directional PAC guarantees (abstract only), and Wiedenbeck et al. use bootstrap for regret confidence. Exact sample counts per entry for regret scaling were not verified.

### Cited Findings
- A Nash equilibrium of the estimated game is a 2-epsilon-Nash of the real game, given enough samples per entry (Tuyls et al., 2018 preprint "A Generalised Method for Empirical Game Theoretic Analysis") — [Tuyls et al., arXiv 1803.06376](https://arxiv.org/pdf/1803.06376) [unread: PDF returned binary; claim from search snippet]
- Tuyls et al. (AAMAS 2020, "Bounds and dynamics for empirical game theoretic analysis") use Hoeffding-type bounds for mean estimation; a 2022 follow-up proposes variance-sensitive tighter bounds — [Learning Properties of Simulation-Based Games, arXiv 2208.06400](https://ar5iv.arxiv.org/html/2208.06400) [snippet]
- Learning equilibria of simulation-based games: with high probability, equilibria of the simulation-based game are approximate equilibria of the empirical game ("perfect recall"), and approximate equilibria of the empirical game are approximate equilibria of the true game ("approximately perfect precision"); experiments report frugal data use and tighter-than-theory estimates; the paper uses Rademacher complexity when Hoeffding becomes intractable — [Areyan Viqueira, Cousins, Upfal, Greenwald, arXiv 1905.13379](https://arxiv.org/abs/1905.13379) [abstract]
- Bootstrap regret: resample payoffs per profile, compute regret in each bootstrap game, and use the 95th percentile as a 95% bound on true-game regret; a later survey reports it is often well-calibrated — [Wiedenbeck, Cassell, Wellman, AAMAS 2014, "Bootstrap Statistics for Empirical Games"](https://ifaamas.csc.liv.ac.uk/Proceedings/aamas2014/aamas/p597.pdf) [snippet; PDF returned binary]
- Regret estimation in empirical games framed as a combinatorial bandit (Super-Arm UCB); sample complexity counts arm pulls, not super-arm pulls — [Jecmen, Sinha, Li, Tran-Thanh, "Bounding Regret in Empirical Games," AAAI 2020](https://ojs.aaai.org/index.php/AAAI/article/view/5851) [abstract/snippet; arXiv 2006.05145 returned binary]
- Survey of EGTA with uncertainty measurement and sampling control — [Wellman, Tuyls, Greenwald, "Empirical Game-Theoretic Analysis: A Survey," arXiv 2403.04018](https://arxiv.org/abs/2403.04018) [abstract only]

### Inferences
- My inference: at fixed confidence, the equilibrium-regret slack should scale as about 1/sqrt(n) per entry, following Hoeffding-type arguments and the Jecmen/Wiedenbeck framing. The 2-epsilon result then means the population's equilibrium regret inherits an error of about 2 times the per-entry error. This is a derivation, not a verified theorem. Confirm it against the Tuyls full text.
- Imported from Q1: a per-entry error of 3 points at 95% confidence needs about 900 games per matchup (arithmetic below). If the target is equilibrium regret under 1 point, the same argument puts the per-entry error budget near 0.5 points, which is about 30,000 games per matchup. That is too expensive for 8-12 seats unless adaptive sampling is used.

### Gaps
- Exact constants in Tuyls et al. 2018/2020 and the exact regret-versus-samples curve were not verified; the PDF fetch failed (HTTP 520 for the 2020 UCL copy).
- No source found that gives the regret-versus-samples-per-entry curve for a population of 8-12 seats.

## Q3. PSRO with noisy or approximate best responses and noisy meta-games

### Takeaway
I found no paper that analyzes PSRO with noisy best responses and a noisy meta-game together. The closest result is that alpha-Rank as a PSRO meta-solver has convergence guarantees in several general-sum classes (Muller et al., arXiv 1909.12823, snippet only). Nash-based PSRO is well understood only for two-player zero-sum games. Noise robustness is an open gap.

### Cited Findings
- PSRO variants with alpha-Rank as meta-solver have convergence guarantees in several general-sum, many-player game classes, with a new best-response notion (arXiv 1909.12823) — [Muller et al., arXiv 1909.12823](https://arxiv.org/pdf/1909.12823v2) [snippet]
- Nash-based PSRO converges in two-player zero-sum games; alpha-Rank is unique, so it avoids equilibrium selection issues — [Muller et al., arXiv 1909.12823](https://ar5iv.arxiv.org/html/1909.12823) [snippet]
- Policy Space Diversity for Non-Transitive Games and Self-Play PSRO discuss population optimality, but the snippets did not show noise analysis — [arXiv 2306.16884](https://arxiv.org/html/2306.16884v1); [arXiv 2207.06541](https://ar5iv.labs.arxiv.org/html/2207.06541) [snippet]

### Inferences
- Unverified inference: if meta-game entries are noisy, PSRO's meta-solver output is a random function of the sample, so convergence claims made for exact matrices need the Q1/Q2 error bound added. An alpha-Rank meta-solver is probably less sensitive to a small perturbation than an exact Nash solve, because alpha-Rank is a smooth, unique distribution. I have not verified this.

### Gaps
- No source on noisy best responses in PSRO, or on samples per entry spent by PSRO. Searching "approximate best response PSRO convergence" or "noisy empirical payoff PSRO" may find it.

## Q4. Replicator, fictitious play, no-regret on noisy payoff matrices; failure modes; card-game results

### Takeaway
I found no source with numbers for replicator or fictitious play on a noisy estimated card-game matrix. Known background: replicator dynamics do not converge in zero-sum games, while their time average does (snippet). A 2026 trading-card-game paper treats replicator output as directional signals (snippet). No Hearthstone or Magic study with noisy-payoff numbers was found.

### Cited Findings
- Replicator dynamics do not converge to equilibrium in zero-sum games, but their time-average does; fictitious play does converge in some classes (preference-graph paper) — [arXiv 2502.03546](https://arxiv.org/pdf/2502.03546) [snippet]
- Hearthstone AI with deep RL plus fictitious play, no look-ahead search (ByteDance) — [arXiv 2303.05197](https://ar5iv.labs.arxiv.org/html/2303.05197) [snippet]
- Lean 4 case study of a trading card game: replicator outputs read as directional pressure on decks; the single-population model assumes a near-homogeneous player base — [arXiv 2607.08692](https://arxiv.org/pdf/2607.08692) [snippet]

### Inferences
- Unverified background: spurious cycles under noise are a known risk for best-response and replicator-style updates, because sampling error can flip the sign of a near-zero edge in the response graph. Confirm with a source before citing.

### Gaps
- No quantitative failure-mode result for noisy matrices (cycles, collapse to a Condorcet winner) in card games was found. The Lanctot 2023 result on resolved Condorcet winners is excluded per the brief.

## Synthesis: testable implications

### Testable implications
(i) Games per matchup and allocation in an 8-12 seat population
- For a single win-rate estimate with sd 0.47 (my arithmetic; 95% two-sided): 340 games give +/-5 points; 945 give +/-3 points; 2,120 give +/-2 points. A test that separates two matchups at 80% power needs about 1,390 per arm for a 5-point gap, about 3,850 for 3 points, and about 8,660 for 2 points.
- Test: check that the sd is 0.47 in your sims (0/1 outcomes at p=0.5 give sd 0.5; 0.47 implies ties or unbalanced win rates). Then measure the realized per-entry error at 340, 945 and 2,120 games with a bootstrap, and compare with the predicted 1/sqrt(n) curve.
- Allocate adaptively (Rowland-style): spend games on matchups where the response graph or ranking is unresolved, not uniformly. Test: uniform allocation versus adaptive at equal total budget, measured by response-graph error, on 8 and 12 seats.

(ii) Solution concept on a noisy matrix
- Test: compute the Nash mixture, alpha-Rank and best responses on bootstrap-resampled matrices. Measure how often the support and ranking flip. If alpha-Rank (finite alpha) is stable and Nash supports flip, prefer alpha-Rank as the meta-solver. Report regret of each solution under the held-out true matrix.
- Test: check whether the population's equilibrium regret, measured on a held-out set of games, is within 2 times the per-entry error, as the Tuyls-type bound predicts.

(iii) What result would show the population stage is not worth building yet
- If, at a budget where a single pairwise win rate is pinned to +/-3 points (about 950 games), the bootstrap 95% regret bound for the equilibrium of a 8-seat population is above about 3 points, the population will not resolve the meta-game at that budget. Stop and fix the game or the per-game variance first.
- If the alpha-Rank ranking of the top 3 seats changes between bootstrap resamples at 2,000 games per matchup, the ranking is not identified at that budget. The population stage is not worth building yet.
- If uniform 2-seat sims already reproduce the human-list ground truth ordering at the per-matchup budget you can afford, the population adds little.

## Sources read (tagged)
1. Rowland et al., arXiv 1909.09849 — [full-ish via HTML, 74% of text]
2. Tuyls et al., arXiv 1803.06376 — [unread: binary PDF]
3. Tuyls et al., AAMAS 2020 (UCL copy) — [unread: HTTP 520]
4. Areyan Viqueira et al., arXiv 1905.13379 — [abstract]
5. Wellman, Tuyls, Greenwald survey, arXiv 2403.04018 — [abstract]
6. Jecmen et al., AAAI 2020 — [abstract/snippet; arXiv copy unread]
7. Wiedenbeck et al., AAMAS 2014 — [snippet; PDF unread]
8. Muller et al., arXiv 1909.12823 — [snippet]
9. Learning Properties of Simulation-Based Games, arXiv 2208.06400 — [snippet]
10. Preference graphs, arXiv 2502.03546 — [snippet]
11. Hearthstone RL + FP, arXiv 2303.05197 — [snippet]
12. Trading-card-game Lean 4 case, arXiv 2607.08692 — [snippet]

Own arithmetic: all sample counts in this note marked "my arithmetic" use the 1.96 and 0.84 z-values with sd 0.47; they are not from any source.

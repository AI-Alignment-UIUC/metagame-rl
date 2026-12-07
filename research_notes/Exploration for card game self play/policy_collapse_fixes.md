# Research methods that prevent or reverse policy and entropy collapse in on-policy policy-gradient RL

Scope note: I read abstracts and fetched HTML for DAPO, discrete SAC, magnetic mirror descent and MPO; for Mei et al. 2020 and several escape-time papers I relied on search snippets or secondary summaries, and the escort-parametrization PDF could not be read. Items marked "snippet" were not checked in full text. Background already covered in the two project reports (rare-decision signal, trainer plateau) is not repeated.

## Why the rare-action push vanishes (diagnosis for the reader's agent)

### Takeaway
With a softmax over logits, the exact policy-gradient step on the logit of action a is proportional to pi(a)·(Q(a) − V), so an action at 0.002 receives about 1/500 of the push of an action at 1.0 with the same advantage. An entropy bonus has the same pi(a) factor, which is consistent with the reader's observation that the bonus did not revive those moves.

### Cited Findings
- Mei et al. (2020) show softmax policy gradient with exact gradients converges at O(1/t), with constants that depend on the initial probability of optimal actions, and that entropy regularization gives linear convergence ([Mei et al. 2020, arXiv](https://arxiv.org/abs/2005.06392), abstract; the abstract states the minimum optimal-action probability "can be bounded in terms of its initial value").
- Mei et al. (2020, NeurIPS) name the "softmax gravity well": trajectories started near bad corners stay there, with escape time tied to the probability of the optimal action ([Mei et al. 2020, NeurIPS](https://proceedings.nips.cc/paper_files/paper/2020/file/f1cf2a082126bf02de0b307778ce73a7-Paper.pdf); snippet via [NeurIPS review](https://proceedings.neurips.cc/paper/2020/file/f1cf2a082126bf02de0b307778ce73a7-Review.html)).
- Li et al. (Mathematical Programming) show softmax PG can take exponential or worse time to converge even from benign starts ([Li et al., arXiv 2102.11270](https://arxiv.org/pdf/2102.11270v2); snippet only).
- Garg et al. (2021) show that with high mass on suboptimal actions the standard likelihood-ratio estimator gives near-zero gradient there, and propose an alternate estimator that keeps variance in those regions ([arXiv 2112.11622](https://arxiv.org/pdf/2112.11622); snippet only).
- Ahmed et al. (ICML 2019) argue entropy acts mainly as a regularizer that smooths the objective, and that policy optimization is hard even with exact gradients because of objective geometry ([Ahmed et al. 2019, arXiv 1811.11214](https://arxiv.org/abs/1811.11214); abstract and search summary).
- Cui et al. (2025) show on LLM reasoning that the entropy change under softmax PG is approximately −η·Cov(log π(a|s), π(a|s)·A(s,a)), so high-probability actions with high advantage reduce entropy and rare actions with high advantage raise it ([Cui et al. 2025, arXiv 2505.22617](https://arxiv.org/html/2505.22617v1), Section 3.2, Theorem 1). Under natural PG the covariance has no π factor: Cov(log π, A) ([same, Theorem 2](https://arxiv.org/html/2505.22617v1)).

### Inferences
- Derivation (mine, from the standard softmax gradient): the logit gradient for action a is π(a)(Q(a)−V), and the entropy-bonus gradient is −π(a)(log π(a)+H). Both scale with π(a). A bonus therefore cannot revive a move at 0.002 unless its coefficient is very large, which then distorts the rest of the policy.
- The natural-gradient form in Cui et al. has no π(a) factor. This is the mechanism the reader needs: a step that is linear in logits (or in log-probabilities) pushes a rare action at a rate set by its advantage, not by its probability.

### Gaps
- I did not verify the exact escape-time constants of Mei et al. 2020 or Li et al.; the statements above are the abstract-level claims.

## Which theory fixes the rate: mirror descent, natural PG, escort parametrizations

### Takeaway
Mirror-descent-type updates (natural PG, KL-proximal steps, magnetic mirror descent) update log-policies additively, so the rare-action step does not carry the π factor; escort parametrizations are a different remedy that I could not check in full text.

### Cited Findings
- Magnetic mirror descent (Sokota et al. 2022) updates each policy as a KL-regularized step toward a "magnet" policy ρ with temperature α and step size η. The closed form is π_{t+1} ∝ (π_t · ρ^{αη} · exp(η q_t))^{1/(1+αη)}, so the update is additive in log-space and does not multiply the step by π_t(a) ([Sokota et al. 2022, arXiv 2206.05825](https://arxiv.org/html/2206.05825v4); equations read from the fetched HTML). With a uniform magnet, fixed points are α-AQRE; non-uniform magnets are allowed ([same](https://arxiv.org/abs/2206.05825)). Its self-play results are reported on 3x3 Dark Hex and Phantom Tic-Tac-Toe, and the abstract says it is "empirically competitive with CFR in tabular settings" ([abstract](https://arxiv.org/abs/2206.05825)). Published 2022 (NeurIPS DeepRL workshop) and ICLR 2023 poster.
- Escort parametrization (Mei et al., NeurIPS 2020) replaces exp with |θ|^p normalization, and the paper reports that a special escort choice removes softmax damping ([Mei et al. 2020, NeurIPS](https://proceedings.nips.cc/paper_files/paper/2020/file/f1cf2a082126bf02de0b307778ce73a7-Paper.pdf), via search snippet; the PDF could not be read here). The Hadamard parametrization is a p = 2 special case ([Hadamard parametrization, arXiv 2305.19575](https://arxiv.org/pdf/2305.19575); snippet only).
- Entropy-regularized (SAC-style) methods use a temperature that is tuned automatically to a target entropy ([Haarnoja et al. 2018, arXiv 1812.05905](https://arxiv.org/pdf/1812.05905); the revised version describes a constrained formulation with automatic temperature adjustment, per search summary).

### Inferences
- The strongest transferable point is the closed form of MMD: choosing the magnet to be an earlier policy or a prior gives a floor that depends on ρ and q, not on the current π. This is a KL-to-earlier-policy regularizer with an explicit fixed point.
- Escort parametrizations change the gradient geometry, not the target. They would require reparametrizing the actor, which is a larger change than a loss term.

### Gaps
- I did not find a measured comparison of escort vs softmax on games or on Atari.
- Natural PG for tabular softmax (Agarwal et al. 2021) is known to me from memory and was not re-checked in this session.

## Practical fixes: adaptive entropy, KL, clip changes, resets

### Takeaway
Entropy collapse in LLM-RL is now handled mainly by changing the clip asymmetry and by covariance-based token suppression; these transfer only partly. Discrete SAC is the closest tested analogue with a target-entropy controller.

### Cited Findings
- DAPO (2025) decouples the clip bounds to ε_low = 0.2 and ε_high = 0.28 ("Clip-Higher"), to leave room for low-probability tokens to rise, and reports naive GRPO 30 → +Overlong Filtering 36 → +Clip-Higher 38 on AIME24 (avg@32); Table 1 is cumulative, so the Clip-Higher gain is about +2 points ([DAPO, arXiv 2503.14476](https://arxiv.org/html/2503.14476v2), Sections 3.1, 4.1, 4.2). The paper does not state the number of training steps for that ablation.
- Clip-Cov and KL-Cov (Cui et al. 2025) detach or penalize the high-covariance tokens; on Qwen2.5-7B the averages are GRPO 38.6, Clip-Cov 40.4, KL-Cov 40.6; on Qwen2.5-32B, GRPO 45.8, Clip-Cov 50.3, KL-Cov 52.2 ([Cui et al. 2025](https://arxiv.org/html/2505.22617v1), Section 4.3, Table 2). Hyperparameters: Clip-Cov fraction 2e-4 with covariance bounds [1, 5]; KL-Cov top-k 2e-3 (7B) and 2e-4 (32B), β = 1 (Section 4.2).
- Clip-Low / Clip-High analysis argues clip-high reduces entropy and clip-low increases it, and that under standard settings the clip-high effect dominates ([Clip-Low paper, arXiv 2509.26114](https://arxiv.org/html/2509.26114v1); search summary only). CE-GPPO reintroduces gradients for clipped tokens via stop-gradient ([arXiv 2509.20712](https://arxiv.org/html/2509.20712v2); summary only). One report finds clip-higher can cause an early entropy spike on Qwen3-8B-Base, so avoiding collapse is not sufficient ([summary, search only](https://arxiv.org/html/2602.09782v1)).
- Discrete SAC (Christodoulou 2019) outputs one Q value per action, computes exact expectations over the categorical policy, learns the temperature with target entropy 0.98·(−log(1/|A|)), and was run on 20 Atari games for 100k steps with 5 seeds and no tuning. It beat Rainbow on 10 of 20 games, median −1%, with large spread (max +4330%, min −99%) ([Christodoulou 2019, arXiv 1910.07207](https://arxiv.org/html/1910.07207v2), Table 2 and results). Revisiting Discrete SAC (2022) reports underestimation and instability in that baseline and proposes a fix ([arXiv 2209.10081](https://arxiv.org/html/2209.10081v4); summary only).
- MPO (Abdolmaleki et al. 2018) keeps the policy's entropy by using a hard forward KL constraint in the M-step; on five Atari games it was "not state of the art" (Breakout 360.5 vs C51 748; Q*bert 10,317 vs 23,784) ([MPO, arXiv 1806.06920](https://ar5iv.labs.arxiv.org/html/1806.06920), E-step/M-step and appendix).
- Primacy bias (Nikishin et al. 2022) shows that periodic partial resets of the network improve Atari 100k and DMControl agents at no extra compute ([Nikishin et al. 2022, arXiv 2205.07802](https://arxiv.org/pdf/2205.07802v1.pdf); abstract). A 2024 high-update-ratio paper reports that after priming, agents can lose learning ability entirely ([arXiv 2403.05996](https://arxiv.org/pdf/2403.05996); summary).
- PPG (Cobbe et al. 2020) separates policy and value training into phases and reports better sample efficiency than PPO on Procgen ([arXiv 2009.04416](https://arxiv.org/abs/2009.04416); abstract only).

### Inferences
- Clip-Higher and Clip-Cov both address the same mechanism as the covariance formula: rare tokens with positive advantage need room to rise. The reader's problem is a 0.002 move with positive advantage, which is exactly the case Clip-Higher targets, but Clip-Higher only widens the ratio clip and does not add push when π is tiny, because the gradient still carries π.
- Discrete SAC's target-entropy controller is the most direct analogue to the reader's "entropy bonus did not work" finding: the bonus coefficient is adapted, so a fixed bonus cannot be the whole story. Its design still has the π factor in the entropy term, so it is not a fix for the rare-action push by itself.
- Primacy-style resets address capacity loss in the network, which is a different failure from the logit-scale problem above. They are cheap to try but would not by themselves restore a move at 0.002.

### Gaps
- No measured comparison of Clip-Higher, Clip-Cov or resets on a card game or on a game with variable legal moves.
- Clip-Low / CE-GPPO / ERC numbers were not read in full.

## Policy-improvement operators that push low-probability actions at a rate independent of their probability

### Takeaway
Methods that fit the policy to a target distribution (MPO's E-step, AlphaZero/ExIt-style visit targets, magnetic mirror descent) give rare actions a push proportional to their target mass rather than their current probability, which is the property the reader needs.

### Cited Findings
- MPO's E-step builds a non-parametric target q ∝ π_old · exp(Q/η), with η set by the KL bound ε, and the M-step fits the policy to q by weighted maximum likelihood ([MPO, arXiv 1806.06920](https://ar5iv.labs.arxiv.org/html/1806.06920)). V-MPO is the on-policy variant with the same target idea ([V-MPO, arXiv 1909.12238](https://arxiv.org/pdf/1909.12238); not read in full).
- Soft/visit-weighted expert iteration targets are described as "cost-sensitive" when options are nearly tied ([ExIt, arXiv 1705.08439](https://arxiv.org/abs/1705.08439); cited in the project report, not re-read here).
- Magnetic mirror descent's log-space update (above) is the same idea in a KL-proximal form ([Sokota et al. 2022](https://arxiv.org/html/2206.05825v4)).

### Inferences
- Derivation (mine): with a cross-entropy fit to a target q, the gradient on the logit of action a is (q_a − π_a), which does not carry π_a multiplied by the advantage. A rare action with target mass 0.1 therefore gets a push near 0.1 whatever its current probability. This is why target-fitting operators escape the gravity well where PG does not.
- Weakness: if q is itself built from Q-values with a low temperature, the target is near one-hot and the push is concentrated on the search's top move. The temperature then matters more than the method.

### Gaps
- I did not find a published measurement of target-fitting vs PG escape speed for a rare action.

## Measured comparisons on discrete-action benchmarks

### Takeaway
The measured evidence is thin and mostly from Atari and LLM reasoning; I found no measured comparison of these methods on a card game or on a game with variable legal moves.

### Cited Findings
- Discrete SAC vs Rainbow on 20 Atari games, 100k steps, 5 seeds (see above) ([Christodoulou 2019](https://arxiv.org/html/1910.07207v2)).
- DAPO ablation on AIME24, and Clip-Cov / KL-Cov on Qwen2.5 (see above) ([DAPO](https://arxiv.org/html/2503.14476v2); [Cui et al. 2025](https://arxiv.org/html/2505.22617v1)).
- MPO on Atari (five games, not state of the art) and on DMControl (stable across 18 tasks, roughly 10^6 samples) ([MPO](https://ar5iv.labs.arxiv.org/html/1806.06920)).
- PPG improves on PPO on Procgen per the abstract ([PPG](https://arxiv.org/abs/2009.04416)); no per-game numbers read.

### Gaps
- No measured comparison of MMD, escort, V-MPO or Clip-Cov on MinAtar, Procgen or a card game was found in the sources I could read.
- Several numbers above (Clip-Low, CE-GPPO, ERC, Revisiting Discrete SAC) are from abstracts or summaries and need a full read before use.

## Recommended reading order for the reader's agent (ranked by fit, my judgment)

1. Magnetic mirror descent (log-space update with a non-uniform magnet): the closest match to "push independent of probability" with a fixed point; test with a magnet equal to a lagged policy.
2. Target-fitting from search values (MPO-style or ExIt-style visit targets): cheap if the reader already has one-step search values.
3. Discrete SAC with a target-entropy controller: a tested recipe, but it keeps the π factor, so treat it as a baseline.
4. Clip-Higher (asymmetric clip) and Clip-Cov: cheap; they address covariance-driven collapse, not the scale of the push.
5. Resets (primacy): cheap, a capacity fix, expected to help less here.

Each of these should be tested against an unchanged PPO control on matched wall-clock, with the rare-move probability logged; none has been measured on this kind of game.

## Overall gaps
- Many claims rest on abstracts, search snippets or secondary summaries (Mei 2020 escape, Li et al., Garg et al., escort, Clip-Low, CE-GPPO, Revisiting Discrete SAC, V-MPO, PPG, primacy follow-up). Each is marked above.
- The escort-parametrization PDF (sites.ualberta.ca/~daes/papers/neurips20a.pdf) returned binary content, so its claims are unverified.
- No card-game or variable-action-set precedent was found.

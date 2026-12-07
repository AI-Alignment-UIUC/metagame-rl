# Exploration and off-policy value for rare, situational actions

Scope: methods that make a self-play agent try, and correctly value, actions that are right in a few states (e.g. Scoop Up, right in about 10% of positions). Sources were found by standard web search. Only search abstracts and snippets were read; no full text was fetched, so details below are at abstract level unless marked "memory". Background already covered (state representation, dense signals, the softmax-geometry argument) is not repeated; see the two reports in `reports/`.

## Key question 1: epsilon-mixed behaviour in an on-policy learner, and off-policy corrections

### Takeaway
Mixing epsilon exploration into a PPO-style learner makes the behaviour policy differ from the learned policy. The standard fix is a per-step importance-weight correction with truncation (V-trace, Retrace, ACER). These corrections are well evidenced in single-agent Atari and robotics, not in self-play with hidden information. I found no source that quantifies how much epsilon biases value targets in self-play.

### Cited Findings
- IMPALA (2018) introduced V-trace: truncated importance weights rho-bar (for the value fixed point) and c-bar (for variance); with rho-bar large the target is the target policy's value, and as rho-bar goes to 0 it is the behaviour value. When pi = mu it reduces to the on-policy n-step update. [IMPALA, arXiv 1802.01561](https://arxiv.org/abs/1802.01561).
- Schmitt, Hessel and Simonyan (ICML 2020) analyse bias and variance in V-trace and argue that V-trace becomes unstable when replayed data is far from on-policy; they propose mixing replay with on-policy data and a trust-region scheme. [arXiv 1909.11583](https://arxiv.org/pdf/1909.11583); [ICML 2020 PMLR 119](https://proceedings.mlr.press/v119/schmitt20a.html).
- Retrace(lambda) (NeurIPS 2016, Munos et al.) uses trace coefficient lambda * min(1, pi/mu), converges to Q* without GLIE, and proves convergence of Watkins' Q(lambda). Tested on Atari. [arXiv 1606.02647](https://arxiv.org/abs/1606.02647); [NeurIPS 2016](https://proceedings.neurips.cc/paper/2016/hash/c3992e9a68c5ae12bd18488bc579b30d-Abstract.html).
- ACER (ICLR 2017, Wang et al.) combines truncated importance sampling with bias correction and a trust region. [arXiv 1611.01224](https://arxiv.org/pdf/1611.01224).

### Inferences
- Under epsilon-uniform mixing over n legal actions, mu(a|s) is at least epsilon/n. With n about 9 and epsilon 0.1, mu is about 0.011 for any action. The ratio pi/mu for a rare, high-value action is then bounded by the truncation, so the correction is safe but biased toward the behaviour value. This is my derivation, not a cited result.
- Retrace and V-trace need only the logged mu(a_t|s_t) per step, so the cost is O(1) per step on top of the learner. The implementation requirement is storing behaviour probabilities, which the PPO rollout already has.
- Truncation caps the weight that a rare action can receive, so a rare action's value is pulled toward the behaviour policy's value, which is near the value of the dominant plays. For a rare situational action this is the bias that matters. Retrace's convergence result is for tabular or linear settings; I did not confirm its use in self-play.

### Gaps
- No source found quantifying how epsilon affects value targets in competitive self-play with hidden information.
- Not checked whether a multi-step trace (Retrace/V-trace) helps a rare action whose payoff arrives many decisions later, as with a Trainer that enables a later Pokemon's survival.

## Key question 2: action-value (Q) heads over variable action sets, trained off-policy

### Takeaway
Scoring each legal action with a shared action encoding lets Q generalise to rarely chosen actions. DouZero (2021) is the closest precedent: a Monte Carlo Q on card-action encodings, with no bootstrapping and no importance weights. DRRN (2016) is the text-game precedent for scoring variable action sets. Neither was tested on a tutor-like card in a hidden-information game.

### Cited Findings
- DouZero (2021, Zha et al.) learns an action-encoded Q with deep Monte Carlo (MC) returns for DouDizhu, encoding each action as a card matrix. The authors argue the encoding generalises to rarely seen actions, and say plain DQN overestimates in large action spaces. Trained from scratch on 4 GPUs in days; ranked first on Botzone among 344 agents. [arXiv 2106.06135](https://arxiv.org/abs/2106.06135). DouZero+ (2022) adds opponent-hand prediction. [arXiv 2204.02558](https://arxiv.org/pdf/2204.02558).
- DRRN (2016, He et al.) embeds state text and action text with separate networks and scores their pairing with an interaction function, trained by Q-learning. It converges faster than alternatives without separate embeddings, and generalises to paraphrased, unseen actions. [arXiv 1511.04636](https://arxiv.org/abs/1511.04636).
- Discrete SAC (Christodoulou 2019) outputs one Q per action (Q: S to R^|A|) and uses a categorical policy; it is competitive on Atari sample efficiency. [arXiv 1910.07207](https://arxiv.org/abs/1910.07207). A later study reports failure modes of direct discretisation. [arXiv 2209.10081](https://arxiv.org/pdf/2209.10081).
- Bootstrapped DQN (NeurIPS 2016, Osband et al.) uses K heads on a shared trunk and samples one head per episode; it reports faster learning than epsilon-dithering on Atari, and about 20% slower per run than DQN on one machine (one version of the paper; not re-checked). [arXiv 1602.04621](https://arxiv.org/abs/1602.04621).

### Inferences
- Can a Q head learn a rare action's value from exploration alone? Only if the rare action is sampled in enough relevant states. With epsilon/n sampling, a rare action in its 10% states is seen at about 0.01 per decision, which is roughly 1 in 100 relevant decisions. DouZero's encoding can share statistics across cards that look alike, so the number of effective samples per card is higher than the raw count. This generalisation is claimed, not measured for this task.
- MC targets (DouZero) avoid importance weights entirely, because the return is that of the behaviour policy, which is the policy that ran. The cost is variance: in a game with long, hidden-information episodes the MC target for a rare action carries all later noise. This trade-off is my reading, not a cited result.
- Cost per decision: one Q forward per legal action, about 9 per decision here, batched into one pass. That matches the pointer network's existing scoring, so the marginal cost is small. Training cost is the same as one value regression per sample.
- Discrete SAC's policy is a softmax over Q/alpha, so an action with high Q gets its probability from its value, not from its current probability. That removes the pi(i) factor that slows rare actions under a softmax policy gradient (see the existing report). This is my reading of the SAC update form (memory); check the paper's policy-update equation before relying on it.

### Gaps
- No card-game source tests an action-encoded Q on a rare, situational card. DouZero's rare-action claim is in DouDizhu, a game with a small action set.
- No source found comparing discrete SAC with PPO on a self-play hidden-information game.

## Key question 3: intrinsic motivation and novelty

### Takeaway
Count and prediction-error bonuses were built for sparse-reward, single-agent exploration. The evidence is in Atari and Montezuma's Revenge. I found no evidence that they help in competitive self-play; in hidden-information games they may reward the wrong novelty.

### Cited Findings
- Pseudo-counts (NeurIPS 2016, Bellemare et al.) derive a count from a density model over states, giving count-based bonuses in non-tabular settings; tested on Atari, including Montezuma's Revenge. [arXiv 1606.01868](https://arxiv.org/abs/1606.01868).
- RND (ICLR 2019, Burda et al.) uses the error of a trained predictor of a fixed random network as the bonus, with two value heads for the two reward streams. It reports the first better-than-average human score on Montezuma's Revenge without demonstrations or game state. [arXiv 1810.12894](https://arxiv.org/abs/1810.12894); [OpenAI post](https://openai.com/index/reinforcement-learning-with-prediction-based-rewards).
- Agent57 (2020, Badia et al.) runs a family of policies with different exploration rates and discounts, and an adaptive meta-controller (a bandit) picks one per episode. It is the first agent reported above the human benchmark on all 57 Atari games, using about 5 billion frames for 51 games. [arXiv 2003.13350](https://arxiv.org/abs/2003.13350).
- NGU (Badia et al. 2020) combines episodic novelty with lifelong RND-style novelty. [arXiv 2002.06038](https://arxiv.org/pdf/2002.06038) (cited from the existing report; not re-opened).
- Go-Explore (arXiv 2019; Nature 2021, Ecoffet et al.) keeps an archive of states, returns to a promising one and explores from there. It needs a way to restore a saved state. [arXiv 2004.12919](https://arxiv.org/abs/2004.12919); [Nature DOI 10.1038/s41586-020-03157-9](https://www.nature.com/articles/s41586-020-03157-9).

### Inferences
- Cost per step: pseudo-counts need a density model forward (PixelCNN-class in the paper, which is expensive); RND needs one fixed and one trained network forward, which is small; Agent57 multiplies actors by the number of policies, which is a multiplier on the whole compute budget; Go-Explore needs a state-save and restore per return, which is cheap in a deterministic simulator but not free.
- Under hidden information, a novelty bonus on observations is driven by the shuffle: each shuffled deck makes many observations new. The bonus then rewards seeing new shuffles, not new plays. This is my reasoning and it matches the existing report's warning about RND.
- Go-Explore's return step assumes that restoring a simulator state restores the whole game, including the opponent's policy and hidden information. In a self-play setting with a learning opponent, a return does not reproduce the same distribution. This is my inference; I did not find a card-game application.
- Count bonuses on the action rather than the state (e.g. per card and situation) are not in these papers. They would reward trying a card, which is closer to Evan's rare-action need, but they would also reward useless plays unless the bonus decays with use.

### Gaps
- No source found applying pseudo-counts, RND, NGU or Agent57 to a self-play card game or any game with hidden information.
- I did not confirm whether any paper uses novelty on actions rather than states.

## Key question 4: situational or contextual exploration

### Takeaway
Thompson-style and noisy-network exploration adapt to uncertainty in a state-dependent way. Bootstrapped DQN is the closest to "explore where the critic disagrees." The evidence is single-agent Atari, with small effects on rare actions reported only indirectly.

### Cited Findings
- NoisyNets (ICLR 2018, Fortunato et al.) adds learned parametric noise to network weights; the noise scales are learned by gradient descent, with little overhead. [arXiv 1706.10295](https://arxiv.org/abs/1706.10295).
- Bootstrapped DQN (see Key question 2) samples a head per episode, a Thompson-sampling heuristic. [arXiv 1602.04621](https://arxiv.org/abs/1602.04621).
- Agent57's meta-controller (see Key question 3) chooses exploration per episode from the actor's past returns. [arXiv 2003.13350](https://arxiv.org/abs/2003.13350).
- NFSP (Heinrich and Silver, 2016) learns an average policy by supervised learning on best-response data, with a reservoir buffer; it approached Nash equilibrium in Leduc poker where common RL methods diverged. [arXiv 1603.01121](https://arxiv.org/abs/1603.01121). This is the most direct hidden-information self-play method I found.
- A deep RL Hearthstone agent trained with fictitious play and no look-ahead search. [arXiv 2303.05197](https://arxiv.org/abs/2303.05197). It addresses partial observability by fictitious play, not by a rare-action explorer.

### Inferences
- Costs: NoisyNets roughly double the parameters of each noisy layer; bootstrapped DQN costs about K heads of compute on a shared trunk; NFSP runs two networks and a reservoir buffer. All are cheap relative to an extra learner.
- NoisyNets' noise is per weight, so its effect on a rare action is indirect and not chosen per situation. It does not target an action the critic is unsure about. Bootstrapped DQN's head disagreement does.
- Directed exploration from ensemble disagreement is the cheapest way to target an action whose value is uncertain. A rare action with few samples has a high-disagreement value, so its head ensemble can point the agent at it. This is an inference; none of the cited papers tests it on a rare card.

### Gaps
- No source found showing that noisy or ensemble exploration raises the frequency of a rare, situational action in self-play.
- Thompson sampling and prior functions (Osband et al. 2018, arXiv 1806.03335) were not re-opened here; the existing report cites them from snippets.

## Key question 5: population and league exploration

### Takeaway
Exploiter agents and a league can force an agent to meet states where a rare play matters. AlphaStar is the strongest precedent, but it used very large compute, and no card-game work of this kind was found.

### Cited Findings
- AlphaStar (Nature 2019, Vinyals et al.) trains main agents against a league of past selves and exploiters: main exploiters target the main agents, and league exploiters target all past players. It reached Grandmaster level in all three races, above 99.8% of ranked humans. [Nature DOI 10.1038/s41586-019-1724-z](https://www.nature.com/articles/s41586-019-1724-z); [DeepMind blog](https://deepmind.google/research/breakthroughs/alphastar/). Full text was partly paywalled; exploiter details come from the excerpt and DeepMind's post.
- NFSP and fictitious self-play (see Key question 4) provide an average-policy alternative to a league. [arXiv 1603.01121](https://arxiv.org/abs/1603.01121).

### Inferences
- Cost per step: a league multiplies the number of learners. The existing report already says the pilot meets the needed states, so an exploiter's gain is in covering states where the card matters, not in finding new credit. A cheaper version is a rare-state replay: keep states where a rare action had a large value difference and replay them with the rare action forced, as an exploiter-like source. This is not in the cited sources.
- Exploiters can also make the agent over-fit to the exploiter; AlphaStar's league is designed to prevent that, but the paper's ablations were not checked here.

### Gaps
- No source on league or exploiter training for a card game.
- Did not verify AlphaStar's exploiter ablation numbers.

## Cross-cutting summary (short)

| Family | Mechanism | Cost per step | Hidden-info self-play fit |
|---|---|---|---|
| V-trace / Retrace / ACER | Truncated IS correction for epsilon behaviour | O(1), needs logged mu | Fits; untested in self-play |
| DouZero-style MC action-Q | Encoded action Q, MC targets, no IS | One batched Q per legal action | Fits; DouDizhu evidence only |
| Discrete SAC | Softmax over Q, entropy target | One Q pass plus targets | Plausible; no card-game result |
| Bootstrapped DQN | Head disagreement, sampled per episode | K heads on shared trunk | Plausible; uncertainty targets rare actions |
| NoisyNets | Learned weight noise | About 2x noisy-layer params | Weak targeting of rare actions |
| Pseudo-counts / RND | State novelty bonus | Density model (pseudo-count) or 2 nets (RND) | Poor fit: shuffles drive novelty |
| Agent57 / NGU | Bandit over exploration settings, novelty | Multiplies actors by policies | Untested in self-play |
| Go-Explore | Archive and restore | Restore per return | Weak: restore must cover hidden state and opponent |
| NFSP / league | Average policy, exploiters | Two nets or many learners | NFSP has hidden-info evidence on Leduc |

## Bottom line (inference)
The cheapest candidates for a rare, situational action are (1) a DouZero-style action-encoded Q trained on MC or truncated returns, which needs no new environment, and (2) bootstrapped-head disagreement as a per-action uncertainty signal. Count and novelty bonuses are the least suited to a shuffled hidden-information game. None of this was tested on a card, so each is a hypothesis to check with a pilot and a stop rule.

## Gaps across the whole note
- No Pokemon TCG or other trading-card-game source on rare-action exploration was found.
- The epsilon-bias question for self-play value targets is unanswered in the sources reached.
- Most claims are abstract-level; the full texts of the cited papers were not opened.

# Exploration in self-play agents for card and board games with large action spaces and hidden information

Scope: how each system keeps exploring during self-play training. Sources are primary where I could read them. Where WebFetch returned only an abstract or an unreadable PDF, I say so. Compute figures are as the authors state them. Items I could not confirm are listed under Gaps. The project's existing reports (`reports/RL literature on metagame collapse.md`, `reports/State representation and exploration.md`) were skimmed, not repeated.

## 1. DouZero (2021): Monte Carlo value learning with epsilon-greedy actors

### Takeaway
DouZero explores with epsilon-greedy over a Monte Carlo Q-network and reports a fixed epsilon of 0.01. It gives no ablation for exploration. Its main argument for Monte Carlo is that the value targets do not depend on episode length.

### Cited Findings
- Monte Carlo estimates "directly approximate the true values without bootstrapping". The authors say bootstrapped Q-learning is slow on DouDizhu's long horizon and sparse reward, and that DMC's convergence "is not impacted by the episode length". They also say DQN was unstable and too slow in wall-clock time in their experiments. [Zha et al. 2021, Sec. 3.3](https://arxiv.org/abs/2106.06135)
- Epsilon-greedy appears in Sec. 3.1 and Algorithm 1. Sec. 5.1 gives "ϵ=0.01" with B=50 buffer entries of size S=100 and batch size M=32. The text as fetched does not say whether epsilon is annealed. [Zha et al. 2021](https://arxiv.org/abs/2106.06135)
- PPO is not benchmarked. Sec. 3.2 names PPO, REINFORCE, A3C and IMPALA only as policy-gradient methods. The baselines are DeltaDou, CQN, supervised learning, RHCP, RHCP-v2, the RLCard rule model and random play. [Zha et al. 2021, Sec. 5.1](https://arxiv.org/abs/2106.06135)
- Action encoding: each card combination is a one-hot count matrix over 13 ranks plus jokers, with suits ignored. [Zha et al. 2021, Sec. 4.1](https://arxiv.org/abs/2106.06135)
- Compute: "a single server with only 48 cores and four 1080Ti GPUs". Sec. 5.1: 45 actors on three GPUs, the learner on the fourth, 30 days. [Zha et al. 2021, Sec. 1 and 5.1](https://arxiv.org/abs/2106.06135)
- The paper makes no claim about what happens without exploration and has no epsilon-zero ablation. [Zha et al. 2021](https://arxiv.org/abs/2106.06135)

### Inferences
- A fixed epsilon of 0.01 is small. It suggests DouZero relied on the stochastic policy and the large volume of games for diversity, not on the actor's epsilon.

### Gaps
- Whether epsilon is annealed, and the exact comparison to PPO, could not be confirmed from the readable text. The fetch returned only the first 100,000 characters of the full text.

## 2. Suphx (2020): entropy control, oracle guiding and global reward prediction

### Takeaway
Suphx keeps an entropy term in its policy objective and adjusts its coefficient toward a target entropy, not on a fixed schedule. The oracle teacher, which sees hidden tiles, is trained first and its perfect inputs are dropped out over time. Human logs are used for supervised pretraining.

### Cited Findings
- The policy objective adds an entropy bonus α∇θH(πθ). α is adjusted by α ← α + β(H_target − H̄(πθ)), using a recent window. The authors give no numeric values for α, β or H_target. [Li et al. 2020, Sec. 3.1](https://arxiv.org/abs/2003.13590)
- On entropy: "if entropy is too small, self-play does not significantly improve the policy." [Li et al. 2020, Sec. 3.1](https://arxiv.org/abs/2003.13590)
- Oracle guiding: an oracle agent sees the other players' hidden tiles and the wall. Perfect features are dropped with a Bernoulli matrix whose probability γt decays from 1 to 0, so the oracle becomes a normal agent. After γt reaches 0, the learning rate drops to one-tenth and high-importance-weight samples are rejected. Distillation from the oracle "does not work well". [Li et al. 2020, Sec. 3.3](https://arxiv.org/abs/2003.13590)
- Without the oracle, "the learning could be very slow". Without continual-training measures, training "is not stable and does not lead to further improvements". [Li et al. 2020, Sec. 3.3](https://arxiv.org/abs/2003.13590)
- Human logs: the five models are first trained by supervised learning on top-player (state, action) pairs from Tenhou, and the global reward predictor is trained on Tenhou logs. [Li et al. 2020, Sec. 3 and 3.2](https://arxiv.org/abs/2003.13590)
- Compute: each RL agent cost "44 GPUs ... and two days" with 1.5 million games. [Li et al. 2020, Sec. 4.2](https://arxiv.org/abs/2003.13590)

### Inferences
- Suphx treats exploration and hidden information as two problems. The entropy controller protects exploration. The oracle, which uses perfect information in training only, speeds up learning. The paper does not show these as separate ablations for the card-drawing choices.

### Gaps
- The numeric entropy target and the coefficient could not be confirmed from the fetched text. The Suphx full-text HTML was read only in part.

## 3. NFSP (2016): epsilon-greedy best response with an anticipatory mixture

### Takeaway
NFSP uses epsilon-greedy best-response learning with a decaying epsilon and an average-policy network trained from a reservoir of past play. Its anticipatory parameter is 0.1 and epsilon goes to zero.

### Cited Findings
- Anticipatory parameter η = 0.1 for Leduc and for Limit Hold'em. [Heinrich & Silver 2016, Sec. 4.1 and 4.3](https://arxiv.org/abs/1603.01121)
- Leduc: epsilon starts at 0.06 and decays to 0, "proportionally to the inverse square root of the number of iterations". Limit Hold'em: epsilon starts at 0.08, decays to 0 more slowly, with no formula given. [Heinrich & Silver 2016, Sec. 4.1 and 4.3](https://arxiv.org/abs/1603.01121)
- Reservoir buffer: 2 million entries for Leduc and 30 million for Limit Hold'em, as read from the text. The fetch showed doubled digits, which I read as a rendering artifact. [Heinrich & Silver 2016, Sec. 4.1 and 4.3](https://arxiv.org/abs/1603.01121)
- Appendix A: "Our NFSP agents add random exploration to their policies and use noisy stochastic gradient updates". [Heinrich & Silver 2016, App. A](https://arxiv.org/abs/1603.01121)
- Abstract: on Leduc, NFSP "approached a Nash equilibrium, whereas common reinforcement learning methods diverged". [Heinrich & Silver 2016, Abstract](https://arxiv.org/abs/1603.01121)

### Inferences
- NFSP's exploration is annealed to zero, and the average policy inherits the stable behaviour. This is the reverse of the entropy-floor approach. It fits a setting where a final policy is wanted and not a population.

### Gaps
- No ablation with epsilon held constant was read.

## 4. OpenAI Five (2019): entropy bonus, team spirit and past-self mixing

### Takeaway
OpenAI Five keeps an entropy bonus and mixes self-play with past selves, 80% current and 20% older. The rerun schedule lowered the entropy coefficient gradually. The paper does not say what happens without entropy.

### Cited Findings
- Sec. 3.2: "They play the latest policy against itself for 80% of games, and play against older policies for 20% of games." [OpenAI et al. 2019, Sec. 3.2](https://arxiv.org/abs/1912.06680)
- Appendix C lists "Entropy penalty coefficient" among the rerun hyperparameters. Figure 7 shows it moving from 0.01 to 0.001. Each change "was applied gradually over the course of 1-2 days". [OpenAI et al. 2019, App. C](https://arxiv.org/abs/1912.06680)
- Team spirit is a rerun hyperparameter, with values 0.3 and 0.8 in Figure 7. Its definition is in Appendix G, which I could not read. [OpenAI et al. 2019, App. C](https://arxiv.org/abs/1912.06680)
- The text read contained no statement on what happens without entropy or diversity. Appendices N and O were not readable. [OpenAI et al. 2019](https://arxiv.org/abs/1912.06680)

### Inferences
- The entropy coefficient is annealed by hand over days, not by a controller. The 80/20 mix is a diversity measure applied to opponents, not to actions.

### Gaps
- The meaning of team spirit and the appendix on exploration were not confirmed.

## 5. PerfectDou (2022): PPO with a training-only hidden-information critic

### Takeaway
PerfectDou uses PPO with GAE and an entropy weight of 0.1. Its critic sees hidden cards during training only. The ablation shows that the critic plus the node reward is what drives its gain. It does not discuss exploration beyond the entropy weight.

### Cited Findings
- "we take PPO [19] with GAE [18] as the learning algorithm." Table 7 lists "Entropy weight of PPO" 0.1, with learning rate 3e-4, discount 1.0, GAE λ = 0.95, batch size 1024. [Yang et al. 2022, Sec. 4.3 and App. D.1](https://arxiv.org/abs/2203.16406)
- The critic may use perfect information "as long as the actor does not take such information for decision making". [Yang et al. 2022, Sec. 3.1](https://arxiv.org/abs/2203.16406)
- Table 4, WP/ADP against DouZero (~1e9): PerfectDou 0.732/1.270; RewardlessDou 0.738/0.490; vanilla PPO 0.509/−0.307. Against DouZero (~1e10): PerfectDou 0.524/0.014. [Yang et al. 2022, Sec. 6, Table 4](https://arxiv.org/abs/2203.16406)
- "the number of samples required is an order of magnitude lower than the previous SoTA method." [Yang et al. 2022, Sec. 1](https://arxiv.org/abs/2203.16406)

### Inferences
- The vanilla PPO row shows that PPO without the hidden-information critic and the dense reward does far worse than DouZero. This matches the view that the value estimate, not exploration, is the bottleneck.
- The table layout was read with some ambiguity. Treat the exact cell mapping as approximate.

### Gaps
- No exploration ablation. I could not confirm whether the 0.1 entropy weight is annealed.

## 6. AlphaZero (2017): Dirichlet root noise

### Takeaway
AlphaZero adds Dirichlet noise at the root and scales its concentration by the number of legal moves. The noise is the only exploration mechanism the paper names. The fetched text gives no mixing fraction and no schedule.

### Cited Findings
- α = 0.3, 0.15 and 0.03 for chess, shogi and Go. The concentration is "scaled in inverse proportion to the approximate number of legal moves in a typical position". [Silver et al. 2017, Methods](https://arxiv.org/abs/1712.01815)
- The noise is "the sole exception" to the AlphaGo Zero search, added "to ensure exploration". [Silver et al. 2017, main text](https://arxiv.org/abs/1712.01815)
- The fetched text does not give the mixing fraction, does not say whether noise is annealed, and does not say what happens without it.

### Inferences
- The inverse-legal-move scaling is directly relevant to a pointer network over about 9 legal moves (up to 40). A concentration of about 0.3 to 0.5 for that size is a plausible starting point, but this is my inference, not the authors' claim.

### Gaps
- The mixing fraction (widely reported as 0.25, from memory) and the lack of an annealing schedule could not be confirmed from the readable text.

## 7. Gumbel AlphaZero / MuZero (2022): exploration in the search, not in the policy

From the project's existing report, which cites Danihelka et al. (ICLR 2022, [openreview](https://openreview.net/forum?id=bERaNdoegnO)). I did not re-fetch this paper.

- AlphaZero-style training "can fail to improve its policy network, if not visiting all actions at the root". MuZero "fails to learn from 16 or less simulations" on 9x9 Go. Gumbel MuZero "learns reliably even with 2".
- Gumbel-Top-k sampling over legal moves at the root replaces Dirichlet noise as the exploration mechanism. Its guarantee holds only "when action-values are correctly evaluated".

### Inferences
- With a pointer net over at most 40 moves, Gumbel-Top-k with 4 to 8 sampled options is an alternative to root noise. Its value depends on a good leaf value.

### Gaps
- The Gumbel noise scale and its schedule were not re-checked in this session.

## 8. Trading card and similar card-game agents

### Hearthstone (ByteDance, 2023)
- The hero policy "collapsed to one hero". The fix was to remove the choice (heroes sampled uniformly) and to force random early deck picks during training. Random-CB replaced 0, 2, 4 or 8 deck cards with random legal cards in training games. Discount γ = 1 was worth about 7% of win rate. Compute: 24 V100s and 5,856 cores for 23 days. [Xiao et al. 2023](https://arxiv.org/pdf/2303.05197), as relayed in the project's existing report. I did not re-fetch this paper.

### Metamon (Pokemon Showdown, 2025)
- Human logs and offline RL, then offline fine-tuning on self-play data. Exploration comes from data, not from a learning-time bonus: the synthetic data was built "prioritizing diversity over realism", using an 11k-team "Variety Team Set" per tier. The self-play stage played against checkpoints of itself until the dataset reached 55M trajectories. [Grigsby et al. 2025, Sec. 5.3](https://arxiv.org/html/2504.04395v2)
- Invalid-action masking "was added ... long after the experiments ... and predictably made little difference when enforced only at test time". Sec. 4 mentions a test-time exploration-exploitation trade-off with no specified mechanism. [Grigsby et al. 2025, Sec. 4 and App. D.1](https://arxiv.org/html/2504.04395v2)
- Models: 15M, 50M and 200M parameters. Sec. 5.1 gives RNN trajectory models at 500k to 4M parameters. Compute not confirmed from the readable text. [Grigsby et al. 2025, Sec. 5](https://arxiv.org/html/2504.04395v2)
- No statement on agents ignoring trainers, items or status moves; the only remark is about the heuristic baseline's "lack of move diversity".

### ygo-agent (Yu-Gi-Oh, community project)
- The README does not name the RL algorithm (PPO is not mentioned), gives no entropy or exploration setting, and does not discuss trainer or spell cards. It lists "league training", "Nash equilibrium training", a "centralized critic" and MCTS as roadmap items, not as done. The stated compute is "typically 8x4090 GPUs and a 128-core CPU for a few days", marked TODO. [sbl1996, ygo-agent README](https://github.com/sbl1996/ygo-agent/blob/main/README.md)

### PokeChamp, LOCM, MTG RL, Tjong (Mahjong), poker-specific RL beyond NFSP, DeepNash
- Gaps. I did not reach primary sources for these in this pass.
- DeepNash (2022): R-NaD uses a log-ratio penalty η·log(π/π_reg) with η fixed at 0.2 and never annealed. The regularization policy is replaced each iteration (a fixed-point iteration, not an entropy bonus). The paper names cycling as the failure without regularization and says model-free self-play "has been empirically challenging to stabilize". It also says the softmax "assigns a non-zero probability to every action", so rare mistakes persist, which motivates thresholding (ε_tres = 0.03). It does not report compute in the readable text. [Perolat et al. 2022, Methods and Table 3](https://arxiv.org/html/2206.15378v1)

## Cross-system summary

| System | Exploration mechanism | Hyperparameters found | Annealed? | Stated failure without it |
|---|---|---|---|---|
| DouZero (2021) | Epsilon-greedy actors | ε = 0.01 | Not stated | No ablation |
| Suphx (2020) | Entropy bonus with adaptive coefficient | Target entropy, β; values not given | Adaptive, not scheduled | "does not significantly improve" if entropy too small |
| NFSP (2016) | Epsilon-greedy best response | η = 0.1; ε 0.06→0 (Leduc), 0.08→0 (Hold'em) | Yes, to 0 | Not stated |
| OpenAI Five (2019) | Entropy penalty, 80/20 past-self mixing | Entropy 0.01→0.001 over 1-2 days in rerun | Hand-scheduled | Not stated |
| PerfectDou (2022) | PPO entropy weight | 0.1 | Not stated | No exploration discussion |
| AlphaZero (2017) | Dirichlet root noise | α = 0.3 / 0.15 / 0.03 by game | Not stated | "to ensure exploration" only |
| DeepNash (2022) | R-NaD regularization, no entropy | η = 0.2 fixed; ε_tres = 0.03 | No | Cycling |
| Metamon (2025) | Data diversity, no learning-time bonus | Variety Team Set of 11k teams per tier | n/a | Not stated |
| ygo-agent (community) | Not stated | Not stated | n/a | Not stated |

## Key findings

- No system here that I read reports an agent ignoring trainer or spell cards. The clearest collapse report is in Hearthstone's hero choice (ByteDance, via the existing report), and the fix was to remove the learned choice.
- The entropy controller in Suphx is the only one that adapts its coefficient to a target. Everything else is fixed or annealed by hand.
- Fixed root noise (AlphaZero) and fixed epsilon (DouZero, 0.01) are the two common mechanisms in search-based and Monte Carlo agents. Neither paper ablates them.
- The authors that report what happens without exploration say: "entropy too small" (Suphx), "cycling" (DeepNash), "collapse" of the hero choice (Hearthstone). None of them reports "trainer cards ignored" directly.

## Gaps

- PokeChamp, LOCM, Magic: The Gathering RL and Tjong (Mahjong) were not checked against primary sources.
- The PDF-only papers (DouZero, NFSP, OpenAI Five, PerfectDou, Silver 2017) were read through abstract-level or HTML fetches. Several details are from partial text.
- Exact compute for Metamon and ygo-agent beyond the README claim was not confirmed.
- The AlphaZero Dirichlet mixing fraction (0.25) is from memory and unconfirmed here.

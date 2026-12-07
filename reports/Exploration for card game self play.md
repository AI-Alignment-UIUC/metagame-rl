# Route exploration through a per-move value head

No exploration method fits this learner on its own. Under PPO a move's logit is pushed by its own probability times its advantage, π(a)·A, and both an entropy bonus and ε-greedy sampling with a correct importance ratio keep that factor, which fits the archive's finding that an entropy bonus revived no collapsed move. Exploration helps only as the behaviour policy for a learner whose update ignores π: a per-move value head Q(s,a) fitted to the outcomes of explored moves, with the policy pulled toward softmax(log μ + Q/τ). That is §M's steps 3–5, so the recommended exploration is §M's own ε = 0.1 mixture. For the long run I rank (1) ε-exploration feeding that head and target, (2) a per-decision entropy floor under plain PPO, started before collapse, as the opposing arm, and (3) exploration directed by disagreement among several Q heads, only after (1) shows the head learns. The project's data predict that (2) keeps Trainers alive without moving the Energy price: distillation (about 0.1) and the higher-entropy sibling (median 0.15) both still price the lists Energy-heavy. So each 30-minute stage leads with that price, and a selectivity readout separates moves kept alive from moves learned. Start from iteration 24, beside a plain-PPO control. The literature is from Atari, language models, poker and DouDizhu, mostly read at abstract or partial-text level; none is from a trading card game.

Evidence tags: **[full]** full text read, **[part]** partial text or HTML, **[abstract]**, **[derivation]** (the notes' or mine), **[project]** this repo's records.

## PPO pushes a zeroed move in proportion to its own probability

For a softmax policy, the expected push on move a's logit is π(a)(Q(a) − V), so a move at 0.002 gets 1/500 of the push a certain move with the same advantage would get. The entropy bonus pushes by −π(a)(log π(a) + H), with the same factor [derivation]. Mei et al. show that softmax policy gradient's convergence constants depend on the optimal action's initial probability ([Mei et al. 2020](https://arxiv.org/abs/2005.06392) [abstract]). Cui et al. derive that entropy changes by about −η·Cov(log π, π·A), and show that the π factor drops out under natural policy gradient ([Cui et al. 2025](https://arxiv.org/html/2505.22617v1), Theorems 1–2 [part]).

ε-exploration does not escape this. Sample moves from μ = (1 − ε)π + ε/L, where L is the number of legal moves, and weight each in PPO by π/μ. The expected push is then μ·(π/μ)·A = π·A, unchanged ([design §M.2a](../notes/design.md) [derivation]). ε buys samples of zeroed moves, not gradient. Dropping the ratio gives a push of μ·A, a floor near ε/L, but a biased one, which is what the archive's forced exploration did.

| Method | Push on a move at π ≈ 0.002 | Basis |
|---|---|---|
| Fixed entropy bonus (tried) | ∝ π(−log π − H): near zero | [derivation] |
| Adaptive entropy target (Suphx, discrete SAC) | Same form; a larger coefficient mostly lifts moves at middling probability | [derivation] |
| ε-mixture, ratio against μ | π·A, unchanged | [derivation] |
| Clip-Higher, KL-Cov | More room to rise, or less competition; still π·A | [part], LLM evidence |
| Q head + KL toward softmax(log μ + Q/τ) | target(a) − π(a), whatever π is | [derivation]; MPO and MMD forms [part] |

The last row is the escape: fitting the policy to a target distribution moves each logit by target minus π. MPO builds its target as q ∝ π_old·exp(Q/η) and fits the policy to it by weighted maximum likelihood ([MPO](https://ar5iv.labs.arxiv.org/html/1806.06920) [part]). Magnetic mirror descent's closed form, π_{t+1} ∝ (π_t·ρ^{αη}·exp(η q_t))^{1/(1+αη)}, is additive in log space ([Sokota et al. 2022](https://arxiv.org/html/2206.05825v4) [part]). §M's target is the same step anchored at μ. With ε/L ≈ 0.011 (L = 9), a zeroed move the head rates 2τ above the rest gets target mass of about 0.08, and one rated 3τ above gets about 0.18 (my arithmetic from §M.3's formula).

## Two runs already kept Trainers alive without moving the Energy price

The ground truth is priced by play. The pilot plays the lists against copies with their Energy count shifted, on paired deals, and recent rows read the price with a standard error of 0.47–0.67 cards ([log #1347, #1351, #1360](../notes/progress-log.md) [project]). The price falls when play improves: one-step search on C49-sd's value cut the lists' bias from about 6 cards to about 4 ([log #1300](../notes/progress-log.md) [project]). Exploration can therefore lower it only by making Trainer plays correct in the right positions, not just more frequent.

Two existing results already show frequency without price. Distillation lifted the ignored moves to about 0.1 and left the Energy bias unchanged. The higher-entropy sibling (median 0.15) still prices the lists at +6.3 Energy. Neither isolates exploration (in the audits "V-free" names a deck set [project]), but both predict that an arm which only keeps Trainers alive leaves E flat. More entropy also costs strength: OpenAI Five found an entropy coefficient of 0.01 best and higher values "much worse" ([Berner et al. 2019](https://arxiv.org/abs/1912.06680) [full, earlier notes]), and the archive's draft-level entropy floor cost 27–33 Elo ([design §M.9](../notes/design.md) [project]).

**Selectivity** separates prevention from progress. It is the policy's mean mass on Trainer moves in positions where its own one-step search prefers them, divided by its mass on Trainer moves where the search does not. Both an entropy floor and the KL target raise Trainer mass mechanically. Only selectivity shows whether the extra mass lands in the right positions.

| Trainer mass | Selectivity | E against control | Reading |
|---|---|---|---|
| Up | Near 1 | Flat | Alive, not learned (the sibling's pattern) |
| Up | Above 1 | Flat | Learned, but collapse is not what prices Energy (distillation's pattern) |
| Up | Above 1 | Down beyond band | Exploration moves the ground truth |
| Flat | Any | Down | Something else moved E; check strength and value |

A strength gain with flat E does not count: P21/P22's extra 26,000 games moved nothing, and the lineage settled at E +6.3 to +6.6 over about 500,000 games ([design §M.6](../notes/design.md) [project]).

## Three methods ranked by whether their push escapes the π factor

| Rank | Method | Hyperparameters (source) | Interaction with π(a) | Place in §M |
|---|---|---|---|---|
| 1 | ε-mixture feeding a per-move Q head; policy fitted to softmax(log μ + Q/τ) | ε 0.1, uniform over legal moves at the learner's seat, log μ stored (§M; sources range from DouZero's fixed 0.01 to ReBeL's 0.25 on one agent). Head of 66,561 parameters fitted to the GAE advantage (γ 1, λ 0.95), or Q to the λ-return in QV. KL weight β 1.0. τ is the standard deviation of A₁ − A₂ between heads fitted on two halves of the data. The KL switches on only after the head's held-out R² passes B1's bar | Regression on a sampled move ignores π; the KL pushes by target − π | Steps 3–5, M.10 (QV) |
| 2 | Per-decision entropy floor under plain PPO | h_min 0.5 nat (§M's variant value, about an 80/20 split of two moves) at decisions with 2 or more legal moves. The coefficient follows Suphx's rule α ← α + β(H_target − H̄); Suphx gives no numbers, so β is set so that α at most doubles per stage (my choice) | Scales with π, with a log factor. At H ≈ 0.5, a move at 0.05 gets about 11 times the push of one at 0.002 (my arithmetic), so it works before collapse, not after | None: a PPO-only opposing arm |
| 3 | ε share directed by disagreement among K Q heads (Thompson-style) | One head sampled per game; explored moves drawn from softmax(Q_k/τ). K = 4 (my choice; the notes give none), adding 4 × 66,561 parameters | As arm 1, with the ratio against the stored μ | Later variant of step 4 |

**Arm 1** is the only arm whose update escapes the π factor. DouZero learns an action-encoded Q from Monte Carlo returns with ε = 0.01, and argues that the encoding generalises to rarely seen actions ([Zha et al. 2021](https://arxiv.org/abs/2106.06135), Sec. 3–5 [part]). ReBeL explored with ε = 0.25 on one agent only, because positions reached only when both players go off-policy do not matter ([Brown et al. 2020](https://arxiv.org/abs/2007.13544) [full, earlier notes]). NFSP annealed ε from 0.06 or 0.08 to zero ([Heinrich & Silver 2016](https://arxiv.org/abs/1603.01121) [part]). Keep ε fixed in this test; annealing it is a later row.

Arm 1's weakness is sample volume for situational cards. At ε/L ≈ 0.011, Scoop Up is explored about once per 90 legal decisions, and in a right position (10%) once per 900. At §M's estimate of about 1,100 comparable samples to resolve a 0.03 effect, Scoop Up alone needs about a million Scoop-Up-legal decisions (my arithmetic). The head must pool across situations; M0's probe and B1's held-out R² test whether it can. The mixture also pulls λ-return targets toward μ's value. QV's V = Σ π Q weights the state value by π, so only Q's continuation carries μ (my inference). If held-out value EV falls below the control's, add V-trace-style truncated importance weights ([IMPALA](https://arxiv.org/abs/1802.01561) [abstract]).

Within §M, the ε mixture is step 4, the head (or QV) turns explored samples into gradient, and the gated KL is step 5. The four cross-attention blocks and the move-to-move block let Q tell situations apart; exploration only supplies examples, and M0 shows which is missing. M1 tests revival from U1 at iteration 345; this run tests prevention from iteration 24. If M1 reads revival without price at both seeds, arm 1's long run drops below §M's other levers, game length (S3) and the population (E-b1).

**Arm 2** tests prevention alone. Its push scales with π, but at iteration 24 Trainer moves are not yet at 0.002, so it gets a fair chance. Fixed coefficients in the sources run from OpenAI Five's 0.01 to PerfectDou's 0.1, the latter under PPO with GAE λ 0.95 as here ([Yang et al. 2022](https://arxiv.org/abs/2203.16406), table layout read with some ambiguity [part]). Discrete SAC's target entropy, 0.98·log|A| ([Christodoulou 2019](https://arxiv.org/html/1910.07207v2) [part]), would be about 2.15 nats at L = 9, near-uniform play, so the floor sits far below it. Suphx gives no values but warns that "if entropy is too small, self-play does not significantly improve the policy" ([Li et al. 2020](https://arxiv.org/abs/2003.13590), Sec. 3.1 [part]). If arm 2 lowers E as much as arm 1, the head is unnecessary; if neither does, exploration is not the lever.

**Arm 3** targets the volume problem by exploring where the heads disagree about a move, which should be where it is sometimes right. Bootstrapped DQN learned faster than ε-dithering on Atari ([Osband et al. 2016](https://arxiv.org/abs/1602.04621) [abstract]), but nothing tests it on a rare card. It gets one 30-minute stage, kept only if it raises explored Trainer plays in search-preferred positions above arm 1's rate.

Rejected for this run:

| Method | Reason |
|---|---|
| Novelty bonuses ([RND](https://arxiv.org/abs/1810.12894) [abstract]) | Shuffled hidden decks would make them reward new shuffles (my reasoning) |
| Go-Explore ([Ecoffet et al.](https://arxiv.org/abs/2004.12919) [abstract]) | Its restore must cover hidden cards and a learning opponent |
| Leagues | They duplicate the population row E-b1 |
| Clip-Higher (ε_high 0.28, about +2 AIME points; [DAPO](https://arxiv.org/html/2503.14476v2) [part]) and KL-Cov (top-k 2e-3, β 1; [Cui et al.](https://arxiv.org/html/2505.22617v1) [part]) | Both keep the π factor |
| Search distillation | Already tried |

MMD's magnet fits inside arm 1's target as a later variant. The only sourced magnet strength in the notes is DeepNash's fixed η = 0.2, its penalty toward a regularisation policy. DeepNash's test-time threshold, ε_tres 0.03, would zero Trainer moves, so it must stay out of training ([Perolat et al. 2022](https://arxiv.org/html/2206.15378v1) [part]).

## Start at iteration 24, beside a plain-PPO control, and lead every readout with E

Start from iteration 24 (about 38,000 games). From scratch takes about 30 hours to the sibling's 474,000 games, about 15,800 an hour, so iteration 24 saves only 2.4 hours. Its value is that it sits before collapse: the control should collapse in the first stages, and the arms show whether they prevent it. At stage 0, check that its median mass on search-preferred Trainer plays is at least 0.05 (my threshold); below that it has already collapsed, and only a from-scratch start asks the prevention question.

The control is the same recipe without exploration: same checkpoint, network, decks, opponent pool and per-iteration seeds, plain PPO, no ε, no floor, no KL. For arm 1 the control also carries the Q head, trained but not steering, which matches parameter counts and shows whether Q rates zeroed Trainers highly without exploration (if so, the KL alone may suffice). Arm 2 and its control need only a small loss term, no §M build, and can start first; arm 1 starts with its own concurrent control once §M's B1–B3 pass.

Compare at matched game counts, 2 seeds per arm, as many runs at once as free RAM allows (§M measured 4.6–5.0 GB per arm). At 15,000–30,000 games an hour, 16 stages (8 hours) reach about 160,000–280,000 games a run, short of the sibling's horizon, so the test reads divergence from the control, not endpoints. Stage 1's readout is the case for the longer run.

| Order | Readout, every stage | How | Use |
|---|---|---|---|
| 1 | E, the lists' Energy price | 24 lists against Energy-shifted copies on paired deals; arm minus control, with SE | Counts only beyond 2 SE + 0.56 ([§M.7](../notes/design.md)) at both seeds |
| 2 | Trainer play at Trainer-legal decisions | Play rate, greedy and sampled; mean entropy and share under 0.1 nat; median mass on search-preferred Trainer plays (A150 0.002, sibling 0.15); selectivity; Scoop Up plays per 1,000 games | Alive or learned |
| 3 | Strength | Head to head against the control, paired deals, both seats | Against the A/A margin |
| 4 | Held-out value EV | Next iteration's fresh games before training on them, plus the in-sample gap; for arm 1, the head's R² on explored and on-policy moves | Value health |

| Stop rule | Trigger | Action |
|---|---|---|
| Not pre-collapse | Stage 0 median mass on search-preferred Trainers below 0.05 | Do not start; a from-scratch run needs Evan's approval |
| Head gate | Arm 1's head R² still below B1's bar at stage 4 | Stop arm 1; record it as B1 failing |
| No prevention | Arm's Trainer-legal entropy within noise of the control's for 2 stages after the control's median mass falls below 0.01 (my threshold) | Stop that arm |
| Alive without price | Median mass on search-preferred Trainers 0.10 or more, with E inside the band, for 4 straight readouts | Stop; record with selectivity |
| Cost | Loses head to head by more than the A/A margin at both seeds for 2 stages | Stop |
| Value damage | Held-out EV below the control's by more than 0.02 (the margin §M.10 uses) for 2 stages | Arm 1: add V-trace once, then stop; arm 2: stop |
| No collapse | Control's median mass still above 0.10 at stage 8 | Stop all; this start cannot ask the question |
| Success | E below the control beyond the band at 2 straight readouts, both seeds | Continue to stage 16, then ask Evan about a longer horizon |
| Cap | 16 stages without success | Stop; log the null result |

## Conclusion

Exploration is a data source; whether a zeroed Trainer returns depends on the update that consumes the data, and under PPO the importance ratio cancels every behavioural trick. Uniform ε yields about one right-position Scoop Up sample per 900 legal decisions, so it cannot teach a single situational card; only pooling or directed exploration can. And because two runs already kept Trainers alive without moving E, the decisive readout is selectivity against E, not revival. If arm 1 raises selectivity while E stays flat, the Energy bias does not come from Trainer collapse, which closes the exploration branch and points the budget at game length, the population and judge strength.

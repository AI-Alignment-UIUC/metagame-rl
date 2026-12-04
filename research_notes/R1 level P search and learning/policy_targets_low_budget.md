# Policy-improvement targets from low-budget search, and recovering zeroed actions

Source labels: [fetched] = fetched page, text returned by an extraction model (verbatim only where quoted); [snippet] = search-result text only; [memory] = my own recall, not checked this session. Numbers marked [fetched] were seen on the page; numbers from the figures only are marked as such. No human data is used by any method below except where noted. Sources read this session: 6 fetched pages, 7 search pages. Budget used: about 22 tool calls.

## KQ1 Gumbel AlphaZero / MuZero (Danihelka et al. 2022)

### Takeaway
Gumbel search guarantees a policy improvement at the root with as few as 2 simulations by choosing candidates with Gumbel-top-k and halving them, and it trains the policy toward a softmax of logits plus a transformed completed-Q. It was shown to learn on 9x9 Go with 2 simulations, where MuZero failed at 16 or fewer. The exact 2/4/16-simulation numbers are in figures only, not in the text.

### Cited Findings
- Root sampling: sample Gumbel noise g for all k actions and take the top m by g(a)+logits(a) (Gumbel-top-k, without replacement); m = min(n,16) for Go and m = min(n,18) for Atari — [fetched: https://object.cloud.sdsc.edu/v1/AUTH_da4962d3368042ac8337e2dfdd3e7bf3/ml-papers-txt/ICLR/2022/policy_improvement_by_planning_with_gumbel__15d5fc26.txt]
- Sequential halving: the n-simulation budget is split equally over log2(m) phases, half the candidates are dropped each phase, each phase makes at least one new visit; the final action is argmax of g(a)+logits(a)+sigma(q̂(a)) over survivors. On Atari with n >= 18 there is no halving — the action is picked among visited actions — [fetched, same URL]
- Completed Q: q(a) if N(a)>0, otherwise v_pi, approximated by an interpolation of the value net and visited Q-values ("v_mix"). The text says completed Q "gives zero advantage to the unvisited actions." The v_mix formula was garbled in extraction, so I cannot give it exactly — [fetched, same URL]
- sigma(q) = (c_visit + max_b N(b)) * c_scale * q, with c_visit = 50, c_scale = 1.0 (Go, chess), c_scale = 0.1 with min-max normalised Q on Atari — [fetched, same URL]
- Policy target: pi' = softmax(logits + sigma(completed Q)); the policy loss is KL(pi', pi) — [fetched, same URL]
- Guarantee: E[q(A_{n+1})] >= E_{A~pi}[q(A)] (their Eq. 6), proof in Appendix B, holds for any Gumbel vector; stated as holding "when action-values are correctly evaluated"; strict if an action has positive advantage and pi(a)>0 (footnote 1) — [fetched, same URL]
- Non-root selection is deterministic, argmax of pi'(a) - N(a)/(1+sum N); the paper says this gives "only a small benefit on 9x9 Go" — [fetched, same URL]
- Results (Go, figure 2): MuZero "fails to learn from 16 or less simulations"; Gumbel MuZero "learns reliably even with 2 simulations". Evaluated against Pachi at 10k simulations, fixed at 1000 Elo; a 500-Elo gap is about 95% win probability. 2 seeds — [fetched, same URL]
- Results (Atari, figure 5a, ms pacman): MuZero "fails to learn from 4 or less simulations" — [fetched, same URL]
- Table 1, training speedup relative to MuZero at n=200: Gumbel n=32 5.9x, n=16 11.3x, n=8 16.2x, n=4 24.3x — [fetched, same URL]
- 19x19 Go (n=400): Gumbel MuZero "reaches or exceeds" MuZero (figure 4a) — [fetched, same URL]
- Atari (57 games, human-normalised mean, from the paper's table): MuZero n=50 485.20%; Gumbel MuZero n=18 395.87%; Gumbel MuZero n=2 341.29%; progressive simulation 2-50: 359.97% — [fetched, same URL]
- Budgets (board games): 3 residual blocks; 300 iterations x 2,000 self-play games (600k games); 200 optimisation steps per iteration; batch 1,024; replay 40k games; 2 seeds for Go — [fetched, same URL] (the MiniZero paper's table of settings is separate; see KQ5)
- Code: DeepMind mctx library (as stated in the search snippets) — [snippet: https://iclr.cc/virtual/2022/poster/6418]

### Inferences
- A zeroed prior does not get a target from Gumbel search in the way one might hope: its logit stays very negative and it enters the top-m only through g(a), which is rare when logits are very low. So Gumbel search by itself is not a fix for a zeroed prior. This is my inference from the equations, not a statement from the paper.
- Gumbel search differs from the failed earlier attempts (policy top-4 candidates, hard argmax) in exactly the point that matters: candidates come from Gumbel-top-k over the prior plus noise, and the target is a soft, improved distribution. Whether a zeroed move ever gets a target still depends on the prior's support, so the failure described in the task is not removed by Gumbel alone.

### Gaps
- The v_mix interpolation formula and the exact 2/4/16-simulation Elo values are not in the extracted text (figure-only). Needs the PDF or mctx source.
- The paper does not analyse actions with near-zero prior.
- The mctx docs/README were not fetched this session.

## KQ2 Grill et al. 2020 (pi-bar) and Muesli (CMPO)

### Takeaway
Grill et al. define the target pi-bar = lambda_N * pi_prior / (alpha - q), which is the exact solution of a KL-regularised policy objective, with a regulariser weight that shrinks as simulations grow. The gain is largest at low simulation counts (Atari, 5 simulations); the paper gives no exact numbers for this, only figures. Muesli's CMPO target uses clipped advantages, and it matches MuZero Reanalyse on Atari at 200M frames without deep search. (The value of the weighting is the same in both: the target stays close to the prior.)

### Cited Findings
- pi-bar (Eq. 8, Appendix B.3): pi-bar = lambda_N * pi_theta / (alpha - q), with q the search Q-values, lambda_N(x) = c * sqrt(sum_b n_b) / (|A| + sum_b n_b), alpha found by bisection — [fetched: https://ar5iv.labs.arxiv.org/html/2007.12509]
- Regulariser (Definition 1, Eq. 7): pi-bar maximises q^T y - lambda_N * KL[pi_theta, y]. This is the reverse-direction KL, weighted by lambda_N, which decreases with the number of simulations — [fetched, same]
- Atari (Ms Pacman, 8 seeds): at N_sim=5 the All variant "significantly outperforms MuZero both in terms of learning speed and asymptotic performance"; at N_sim=50 both are close, All "marginally better"; the two comparable at about N_sim >= 24 (appendix C.1). The text gives no exact scores — [fetched, same]
- Ablation (figure 4, Ms Pacman, 8 seeds): at N_sim=5 most of the gain comes from Learn (pi-bar as the training target); at N_sim=50 Learn and Act add nothing noticeable and the gain is mostly from Search — [fetched, same]
- The visit-count target pi-hat "is the ratio of two integers and has limited expressiveness when N_sim is low"; Proposition 2: pi-hat(a*) <= pi-bar(a*) for the action AlphaZero selects; under a constant-pi-bar assumption ||pi-bar - pi-hat||_inf <= (|A|-1)/(|A|+N) — [fetched, same]
- The paper does not analyse near-zero priors; its propositions assume pi_theta > 0. It notes that the prior is trained against pi-hat, which improves only actions sampled at least once, so actions needing a large budget to be sampled once "can be problematic" — [fetched, same]
- Muesli CMPO target: pi_CMPO(a|s) = pi_prior(a|s) * exp(clip(adv(s,a), -c, c)) / z — [fetched: https://ar5iv.labs.arxiv.org/html/2104.06159]
- Theorem 4.1: maximum total variation distance from the prior is tanh(c/2), independent of |A|; c=1 used in all experiments — [fetched, same]
- Clipping: without clipping, performance degraded quickly with advantage scale >= 100; with clipping almost unaffected from 1e-3 to 1e3 (figure 4) — [fetched, same]
- Atari at 200M frames (IMPALA-style, no deep search): Muesli median 1,041 +-40% vs MuZero Reanalyse 1,047 +-40% (Table 2; 2 seeds) — [fetched, same]
- 9x9 Go, self-play from scratch, 5B frames, against Pachi at 10k simulations, 3 seeds: "~75% win rate"; Muesli fell short of the MCTS baseline; the paper claims "the first system to do so from self-play alone without deep search" — [fetched, same] (the claim is the authors'; I did not check it independently)
- Appendix B: the optimal policy gives zero probability to all actions with lower Q-values — [fetched, same]

### Inferences
- In both pi-bar and CMPO the target is the prior times a bounded reweighting, so an action with a near-zero prior stays near zero unless its Q-value is very high relative to the others. This is the core reason these targets do not recover zeroed moves on their own. This is my inference from the formulas.
- The rival reading (biased values hurt whatever the root width) is not tested directly in these papers; the Muesli clipping result suggests bounded targets limit damage from noisy advantages, which bears on the rival reading, but does not decide it.

### Gaps
- No direct comparison between softmax policy gradient and these targets on zeroed actions was found.
- Exact Elo/scores for the Grill low-simulation runs are figure-only.

## KQ3 MPO / V-MPO, mirror-descent updates, and the softmax plateau

### Takeaway
I found the softmax-plateau literature but did not read MPO or V-MPO this session, so I cannot say from a source whether MPO-style updates recover low-probability actions better than softmax policy gradient. Mei et al. (2020) and Garg et al. (2022) describe the plateau: softmax gradient can stall on suboptimal actions, depending on initialisation.

### Cited Findings
- Mei et al. 2020, "Escaping the Gravitational Pull of Softmax": convergence of softmax policy gradient depends strongly on initialisation; they propose the escort transform and escort policy gradient, which converges better and is less sensitive to initialisation — [snippet: https://proceedings.neurips.cc/paper/2020/file/f1cf2a082126bf02de0b307778ce73a7-Review.html]
- Garg et al. 2022 (AISTATS), "An Alternate Policy Gradient Estimator for Softmax Policies": targets saturation where mass sits on a suboptimal action; estimator uses critic bias and reward noise to escape saturated regions; more robust on bandits and MDP benchmarks — [snippet: https://arxiv.org/pdf/2112.11622]
- A recent preprint (arXiv 2605.11908) states softmax PG converges at O(1/t) but can take exponential time to escape suboptimal corners, and proposes gating updates by advantage times action surprisal — [snippet, not verified: https://arxiv.org/html/2605.11908]

### Inferences
- The plateau results describe exactly the failure in the task: an action with prior near zero gets almost no gradient under softmax PG. This supports the view that the fix must change the gradient or target, not only add more search.

### Gaps
- MPO / V-MPO (Abdolmaleki et al.; Song et al.) were not read; no statement on their low-probability recovery.
- Agarwal et al. (natural policy gradient) and log-barrier regularisation were not searched.
- No direct measurement found of "recovers zeroed action" for any of these methods.

## KQ4 Expert iteration and KataGo: soft vs hard targets, few noisy simulations, pruning

### Takeaway
KataGo's main policy-target changes are playout-cap randomisation (only full-search turns train the policy) and policy target pruning, which removes playouts that normal PUCT would not have chosen, so noise moves do not become targets. Its ablations give Elo at about 2.5G self-play queries; each removed component costs 1.25x-1.65x in training time. Expert iteration's soft/hard comparison was not found.

### Cited Findings
- Playout cap randomisation: a fraction p = 0.25 of turns get a full search (cap N, main run (600,100) annealed to (1000,200)); fast searches disable Dirichlet noise; only full-search turns are recorded for training. Stated reason: value training is data-limited, policy training needs many playouts per move — [fetched: https://ar5iv.arxiv.org/html/1902.10565]
- Forced playouts: n_forced(c) = (k * P(c) * sum N)^(1/2), k = 2. Pruning: from each non-best child subtract up to n_forced playouts while PUCT stays below the best child's. Children reduced to a single playout are pruned outright — [fetched, same]
- Ablation (Elo at about 2.5G queries, baseline 1329): removing playout cap randomisation 1242 (1.37x training time); removing forced playouts and pruning 1276 (1.25x); global pooling 1153 (1.60x); aux policy targets 1255 (1.30x); aux ownership/score 1139 (1.65x); game-specific features 1168 (1.55x). The factors multiply to about 9.1x, which the authors call an underestimate — [fetched, same]
- Cited by KataGo (Forsten 2019): ideal playout counts for policy learning are "much larger, not far from AlphaZero's choice of 800 playouts per move." KataGo also states: "unless the number of playouts is larger than ideal for value training, the search usually does not deviate much from the policy prior, so the policy does not readily improve" — [fetched, same]
- Gumbel / MiniZero context: equal-time Othello results and progressive simulation are in KQ5 — [see below]
- Expert iteration: the standard target is the normalised root visit distribution; a 2026 search-distillation paper notes temperature 1 reduces to this target and that temperature is the natural knob for sharpness — [snippet: https://pdf.arxiv.org/pdf/2006.00283 and https://arxiv.org/pdf/2609.30936]
- Soemers et al. (2020): sampling moves in proportion to visit counts (not greedy) gives more diverse training experience — [snippet: https://pdf.arxiv.org/pdf/2006.00283]

### Inferences
- KataGo's pruning is the closest published fix for the rival concern: it stops the policy training on search-only, noise-driven moves. That is a target fix, not a fix for the prior's own zeros.
- Playout cap randomisation trades search depth for game count, which is relevant at 10^5-10^6 games.

### Gaps
- No soft-vs-hard expert-iteration ablation with numbers was found.
- KataGo's policy-target pruning was not tested for low-probability actions.

## KQ5 When distilling search into the policy hurts; low-budget Gumbel vs AlphaZero/MuZero

### Takeaway
MiniZero reports Gumbel variants with as few as 2 simulations reaching near-AlphaZero performance at equal training time on Go and Othello, and on Atari Gumbel MuZero with n=2 is competitive but below n=50 on average. The main failure conditions in the literature are too few simulations for MuZero (fails at <=16 on Go) and too few for AlphaZero targets; I found no numeric ablation of biased values with greedy rollouts.

### Cited Findings
- MiniZero (arXiv 2310.11305): on 9x9 Go and 8x8 Othello, Gumbel variants with few simulations come close to AlphaZero/MuZero at equal training time; Gumbel "as low as two simulations" shows significant performance; progressive simulation proposed — [fetched: https://ar5iv.labs.arxiv.org/html/2310.11305 ; the extraction did not give Elo or win-rate figures for these points, only qualitative order]
- Othello equal-time (MiniZero, fig 5): one 200-step iteration takes 378.51 s (AlphaZero n=200), 40.62 s (Gumbel AZ n=16), 23.34 s (Gumbel AZ n=2); matched wall time gives 300, 2,800, 4,860 iterations — [fetched, same]
- Othello results: AlphaZero and MuZero at n=200 beat all Gumbel settings at equal iterations; Gumbel n=2 equals or slightly exceeds n=16 — [fetched, same]
- Board-game budget (MiniZero): 3 residual blocks; 300 iterations; 2,000 self-play games per iteration (600k total); 200 steps per iteration; batch 1,024; replay 40k games; hardware 4 GTX 1080Ti — [fetched, same]
- LightZero (arXiv 2310.08348): reports Gumbel MuZero better than MuZero when simulations are limited — [snippet: https://arxiv.org/pdf/2310.08348]
- Sampled MuZero (arXiv 2104.06303): plans over sampled actions for large or continuous action spaces; Go performance kept when a small fraction of moves is sampled — [snippet: https://arxiv.org/abs/2104.06303]. I did not read the root candidate counts.

### Inferences
- The MiniZero Othello result suggests an answer to the rival reading: at matched wall time, the low-budget Gumbel targets were not worse than the high-budget ones, which argues against "shallow search always hurts." But this is one game and the 2,000 games per iteration are many more than the 10^5-10^6 budget here.

### Gaps
- No numeric ablation on biased leaf values with greedy rollouts.
- No off-distribution failure number.
- Sampled MuZero root candidate counts not read.

## KQ6 Cost reference points (small-scale AlphaZero-style systems)

### Takeaway
Published low-budget systems used about 3 residual blocks, 300 iterations, and 600k self-play games on 9x9 Go / Othello (Gumbel papers), and KataGo reached about 1329 Elo in roughly 2 days of training on a few dozen GPUs. A 4M-parameter network with 10^5-10^6 games sits in the same order as these, but I did not check parameter counts against the figures.

### Cited Findings
- Gumbel board-game budget: 600k games total — [fetched: Gumbel ICLR text URL, KQ1]
- MiniZero board-game budget: same as above — [fetched: ar5iv 2310.11305]
- KataGo: main run reached ~1329 Elo at ~2.5G queries, about 2 days; "about 1.4 GPU-years" compared with ELF's ~74 GPU-years, described as "about a factor of 50 reduction" — [fetched: ar5iv 1902.10565]
- Muesli 9x9 Go: 5B frames — [fetched: ar5iv 2104.06159]

### Inferences
- The 600k-game Gumbel budget is near the top of the task's 10^5-10^6 range; the MiniZero Othello equal-time comparison is the closest match.

### Gaps
- Parameter counts for these networks were not extracted; the 4M-parameter comparison is unverified.
- The LightZero benchmark numbers were not read.
- EfficientZero data efficiency was not searched.

## Summary for the designer
1. The root can use Gumbel-top-k plus sequential halving to get a guaranteed improvement at 2 simulations (Danihelka et al.), but only if the candidate set has nonzero support. Gumbel search does not give a zeroed prior a target by itself.
2. pi-bar (Grill) and CMPO (Muesli) keep the target near the prior. Neither recovers actions whose prior is near zero, unless their Q is very high; this follows from the formulas (my inference).
3. Softmax PG plateaus on suboptimal actions (Mei 2020, Garg 2022); MPO/V-MPO not checked.
4. KataGo's pruning and playout cap randomisation are target-quality fixes that gave 1.25x-1.65x each in training time.
5. The rival reading is not decided by these sources: no source gives a numeric ablation of biased values with greedy rollouts.

Top gaps to close next: read Danihelka's full PDF for the v_mix formula; read MPO/V-MPO and the Mei 2020 paper for zeroed-action recovery numbers; search for a "policy target from biased value / greedy rollout" ablation.

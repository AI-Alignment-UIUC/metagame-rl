# How card-game agents handle multi-action turns (search + learning)

Scope: published and open card-game agents, with notes on how each treats a turn as a sequence of atomic actions. Budget was about 18 tool calls, so this is a sample of 8 sources, not a survey.

Source tags: [read via WebFetch, full text reported] = the fetch tool reported full-text coverage, but the text was returned as a small-model extraction, so check exact numbers against the PDF before quoting them. [partly read] = fetch covered only part of the paper. [snippet] = search result excerpt only. [unverified] = from my own memory or inference, not seen on a page.

Tool caveat: every number below came from a WebFetch extract, not from raw page text. Quote numbers only after checking them.

## 1. Learned end-to-end agents that act atomically inside a turn (no search)

### Takeaway
The strongest recent LOCM and Hearthstone-style agents avoid search. They choose one atomic action at a time with a policy that has an explicit end-turn action, and they learn the turn structure through self-play with a value function. This is the closest precedent to the current design, minus the one-turn search.

### Cited Findings
- Xi et al. 2023, ByteRL / "E2E" on Legends of Code and Magic (LOCM). arXiv 2303.04096 [read via WebFetch, full text reported]. Method: one shared network (per-card embedding, mean-pooled deck embedding, LSTM with 256 states, card-deck (CB) and battle (BT) policy heads plus a value head). BT uses one categorical distribution over all legal actions with an action mask. The text says a turn can contain multiple steps but does not describe an explicit end-turn action. Training: policy gradient with V-Trace plus UPGO, outer loop Optimistic Smooth Fictitious Play (OSFP). Self-play probability p = 0.6, threshold ξ = 0.7, sample count 8e+8 per learning period (Table 7). Compute: LoCM 1.5 trained with 24 units for about 72 h, about 500K fps; LoCM 1.2 trained with 1 unit for 3 days then 8 units for 6 days; 1 unit = one V100 per 600 CPU cores. Results: no search in the final submission. The paper says MCTS (IS-MCTS) was tried and dropped because "it produces less samples under the same resource budget" (Sec. 4.5). Win rates: LoCM 1.5 average 0.842 (Table 1); LoCM 1.2 average 0.943 (Table 2). The text gives 84.41% and 94.56% for the same averages, and the 1.2 figures do not match; the discrepancy is unexplained. Head-to-head: 2,500 matches per pairing with random side switching (Sec. 4.1). Ablation (Sec. 4.2): shared selected-card feature 53%, shared card embedding 55%. Against the Neural-AT baseline: 81% vs 68% on LoCM 1.2 (vs DrainPower); 65.5% vs 56.5% on LoCM 1.5 (vs Evo-AT) (Sec. 4.3, Table 3). Evaluation uses argmax (temperature 0). [read via WebFetch, full text reported]
- Appendix D of the same paper: "When the expansion meets player 2's turn, since there exist multiple steps in a turn, we repeat sampling" and "for a in available actions of hh do". These lines are about the MCTS experiment, not the final agent. One Turn Kill (OTK) post-processing did not change the win rate significantly; the authors attribute this to the model having "learned a precise calculation on the HP number" (Sec. 4.4). [read via WebFetch, full text reported]
- Xiao et al. (the fetched page names the first author as Xiao, not Xi), "Mastering Strategy Card Game (Hearthstone) with Improved Techniques," arXiv 2303.05197 [read via WebFetch, full text reported]. Setup: Hearthbreaker-based Hearthstone (Mage, Warrior, Hunter; 350+ cards; April 2015 rules approximation). Three stages: hero pick (excluded from the policy and sampled uniformly), deck build (CB), battle (BT). "End turn" is an explicit action card. Each BT play is two sequential decisions (type, then target) with an auto-regressive decomposition and a 0/1 mask. The paper says the agents "do not require look-ahead search in both training and inference-time." Training: self-play OSFP, V-Trace + UPGO, later PPO-style clipping (ε = 0.2). Hyperparameters: learning rate 7e-5, discount 1.0, batch 1e4 × 8 GPUs, OSFP self-play probability 0.6, threshold ξ = 0.55, 3.2e+8 samples per period. The paper says "there is no prior domain knowledge or expert data" for the learned deck and play. Includes a "cheat" variant that sees the opponent's first n chosen cards (Sec. IV-H); the cheat variant is not the clean one. Compute: best non-cheat model b4 used 24 V100 GPUs and 5,856 CPU cores (Sec. VII-5). Win rates (Table I): b4 vs b0 73.6%; c5 (cheat) vs b0 80.2%; c5 vs b4 55.5%; b4 vs b3 56.5%. Machine-vs-machine: 45,000 matches per pairing (2×3×3×2500). Human test (Table II): one streamer; the models won all four Bo5 tournaments (3:0, 3:0 for b4-23day; 3:1, 3:2 for c5-16day). Total training games not reported. [read via WebFetch, full text reported]

### Inferences
- The strongest learned card-game agents reach strong play without search, by putting end-turn and sub-actions into the policy and training with OSFP self-play. This supports keeping atomic actions, provided the value and policy see the in-turn state well. It does not show that search over turns is worse. The paper's own claim is that the search they tried was less sample-efficient under the same budget.
- A "precise calculation" effect (OTK not mattering) suggests the net learned lethal arithmetic itself; this is a result worth checking in the target project, not a general law.

### Gaps
- Layer counts and total parameter counts are not stated in the text (Xi et al. and Xiao et al.). The ~4M target cannot be compared directly.
- Authorship of ByteRL: the page showed only table headers; the "Xi et al." attribution comes from the research brief, not from the fetched page.

## 2. Hearthstone MCTS: atomic actions, the turn boundary, and chance nodes

### Takeaway
Hearthstone MCTS work splits each turn into atomic actions and searches over them in one tree. None of the papers I read gives a dedicated study of an end-turn node. Chance (draw) events are handled by bucketing, pre-sampling, or averaging across outcomes.

### Cited Findings
- Świechowski, Tajmajer, Janusz 2018, "Improving Hearthstone AI by Combining MCTS and Supervised Learning Algorithms," arXiv 1808.04794 [read via WebFetch, full text reported]. Turn handling: complex actions are split into atomic actions (play a card = choose the card, a placement target, a battle-cry target; attack = choose attacker, then target). The paper does not describe an explicit end-turn action. A "board solver" heuristic is exposed as a "use solver" action that can be chosen at any point in a turn, at most once per turn. The tree uses a transposition table keyed by information sets; UCT with constant √2. Chance is not modelled as chance nodes; the resulting state is recomputed on each visit and statistics are averaged. Supervised component: a value network (dense 256/128/64, tanh; 750-dim input; 2-way softmax) trained on 3.5M+ samples from MCTS "cheater" bots at 1 s/move over 400 decks; validation accuracy 0.76. Used for early cut-off of rollouts after the last move of a turn, no earlier than k=20 steps. It does not replace the tree policy in the reported setup. Simulator about 10K full games per second. Results: at 0.5 s/move, plain MCTS as P1 won 735/1000 (73.5%); the value-net bot (mctsV) won 410/500 (82.0%) as P1 against plain MCTS; the solver bot (mctsS) 395/500 (79.0%); the combined bot (mctsVS) 391/499 (78.4%). At 1.0 s/move: mctsV 380/500 (76.0%), mctsS 358/501 (71.6%), mctsVS 364/499 (72.9%). Against random, mctsVS won 500/500 in both settings. The text says heuristics raise P1 win rate by up to 9 points. [read via WebFetch, full text reported]. Note: the paper's own opponents are ZooWarlock and CubeWarlock (fixed seats), not a self-play population.
- arXiv 1708.00730, "Helping AI to Play Hearthstone: AAIA'17 Data Mining Challenge" [read via WebFetch, full text reported; authors not confirmed by the fetch, so the "Santos et al. 2017" attribution in the brief is unverified]. Each MCTS iteration: selection, expansion, simulation, backprop; the classic simulation picks uniformly at random. Four heuristics listed (Tree Policy Bias, Move Ordering, Simulation Policy Bias, Early Cutoff), but no results are given for the AlphaGo-like combination it says it will try. A "turn consists of many moves" and each move is split into atomic actions. Chance: not addressed. Policy-network data: MCTS with 1,000 iterations gave 7,000 games; with 10,000 iterations, 1,500 games. Greedy policy from seqMCTS10k: 98.6% vs random, 26.4% vs MCTS(1000); retrained on seqMCTS10k: 50.4% vs MCTS(1000). [read via WebFetch, full text reported]
- Zhang and Buro 2017, "Improving Hearthstone AI by learning high-level rollout policies and bucketing chance node events," IEEE CIG 2017 [snippet only; the authors' PDF at skatgame.net/mburo/ps/cig17-hsai.pdf was not read]. Abstract: "reducing chance node branching factors by bucketing events with similar outcomes, and using high-level policy networks for guiding Monte Carlo Tree Search rollouts." Background notes chance nodes with many outcomes hurt ExpectiMax and in-tree MCTS. Figure example: 12 successors grouped into 3 buckets, 2 samples used. Compared with Silverfish (MCTS with chance bucketing and pre-sampling). No numbers read. [snippet]
- Choe and Kim 2019, "Enhancing Monte Carlo Tree Search for Playing Hearthstone," IEEE CoG 2019, DOI 10.1109/CIG.2019.8848034 [snippet only; metadata and abstract]. The abstract names hidden information and multi-action turns as sources of a very large branching factor, and proposes MCTS enhancements to reduce search complexity. No numbers read. [snippet]
- Hearthstone AI Competition (2018 to 2020, IEEE CoG, 30 to 50 submissions per year, SabberStone simulator) [snippet]. Winning methods listed as MCTS, Rolling Horizon Evolution, Pruned BFS, and Dynamic Lookahead, usually with a state evaluation function [snippet, from the Kowalski and Miernik 2023 competition summary, arXiv 2305.11814]. A separate source reports the 2019 best agent was based on Information Set MCTS and sparse sampling [snippet, source not identified]. I could not find the Dockhorn and Mostaghim 2019 paper named in the brief. [unverified]
- Duelyst (close relative): one search snippet describes a tree in which rollouts stop at end-of-turn, with an EndTurn action type alongside PlayCard and AttackWithUnit; another describes alternating state/action nodes with the n best end-of-turn states used for evaluation. [snippet; papers not read, cog-23 PDF at cs.unh.edu/~ruml/papers/duelyst-cog-23.pdf]. This is the closest example I found of an explicit turn-end node.

### Inferences
- The atomic-action tree with an end-turn or "use solver" action is the common Hearthstone design. The turn boundary is handled in the rollout (cut off at end of turn), not as a separate turn-level search.
- Learned value at the end of the turn (Świechowski et al.) gave the largest gain among the measured changes in the snippets. Because the value network is trained on the MCTS's own outputs, this is a self-bootstrapping loop, and the gain is measured against plain MCTS, not against a stronger learned baseline.

### Gaps
- No Hearthstone paper I read reports whether the end-turn node is valued differently from other nodes, or compares atomic-action search with turn-level search.
- Simulation counts per move are not reported in the fetched Świechowski et al. text; only time per move (0.5 s, 1.0 s).

## 3. Turn-level sequence search: Online Evolutionary Planning and Rolling Horizon

### Takeaway
The best-documented comparison of whole-turn sequence search and atomic tree search is Justesen et al. on Hero Academy. Online evolution over full turns beats MCTS variants, and its advantage grows with the number of actions per turn. This is the closest thing I found to evidence for turn-level search, but it was not read in full and is not in card games.

### Cited Findings
- Justesen, Mahlmann, Togelius 2016, "Online Evolution for Multi-Action Adversarial Games," EvoApplications 2016, LNCS 9597 [snippet]. Evolves the combination of atomic actions that make up one turn; fitness from a state evaluation function. Hero Academy: up to five sequential actions, "millions of possible outcomes each turn". Compared with standard MCTS and two greedy algorithms; online evolution outperforms all by "a large margin". [snippet, via search summary of springer / core pages]
- Justesen, Mahlmann, Risi, Togelius 2018, "Playing Multi-Action Adversarial Games: Online Evolutionary Planning versus Tree Search," IEEE TG 10(3):281-291, DOI 10.1109/TCIAIG.2017.2738156 [snippet, from CORE summary]. Compares OEP with several MCTS variants that constrain exploration. Constrained MCTS beat vanilla MCTS by a large margin; OEP "is able to search the space of plans more efficiently than any of the tested tree search methods, and its advantage grows as the number of actions per turn increases." [snippet] Not read in full, so no numbers.
- Follow-ups listed in search snippets: Flexible-Horizon EMCTS (beats EMCTS, OEP, vanilla MCTS on Hero Academy); NTBOE, N-Tuple Bandit Online Evolution, 2022 [snippet, papers not read].
- Justesen's 2015 master's thesis: the online evolution agent beat human beginners but lost to intermediate and expert players [snippet].

### Inferences
- The evidence favors whole-turn sequence search over atomic tree search when a turn has many actions and the evaluation function is good. This is a Hero Academy result (a fixed evaluation function, a deterministic game), not a card-game learning result.

### Gaps
- No numbers (win rates, sims per turn) read for OEP vs MCTS. Full text of the 2016 and 2018 papers was not fetched.
- No direct comparison in Hearthstone or LOCM with learned values.

## 4. Other systems that bear on in-turn sequencing

### Takeaway
DouZero is the clearest published case of a learned value over whole legal action combinations, with no search at play time. ygo-agent exists but its search and results are not documented in what I read.

### Cited Findings
- Zha et al. 2021, DouZero, arXiv 2106.06135 [partly read: first 100,000 of 131,148 characters]. Deep Monte Carlo: a Q-network maps (state, legal action) to a value, trained with MSE on actual episode returns (no bootstrapping), γ = 1, ε = 0.01 exploration. Actions are legal card combinations encoded as a 4×15 matrix; only legal actions are evaluated. Network: LSTM over the last 15 moves, then six MLP layers of width 512 with ReLU. RMSprop, learning rate 1e-4, batch 32. Training: 48 CPU cores, four 1080 Ti GPUs, 45 actors, 30 days. The total number of games or frames is not in the read portion. Play: "DouZero does not do the searching"; one forward pass per step, argmax over legal Q-values (Sec. 5.7). Results, WP/ADP as the row player: vs DeltaDou 0.586/0.258; vs SL 0.659/0.700; vs RLCard 0.889/2.288; vs Random 0.989/3.036 (Table 1, 10,000 decks). Botzone: first among 344 bots, Elo 1625.11 (Fig. 4 caption). [partly read]
- ygo-agent (sbl1996, GitHub) [snippet from the GitHub README and a Gitee mirror]. An environment (ygoenv: envpool + ygopro-core, Gym interface) and agents (ygoai). Stated focus: RL; planned work: league training, Nash methods, MCTS-based planning. Released agents at v0.1. The README advises against training on a local machine. I did not find training scale, game counts, or any result number. [snippet]
- Pokemon TCG AI (direct precedent for the target game):
  - Marullo, "Reinforcement Learning in the Pokémon Trading Card Game," 2026 thesis, digitalcommons.ncf.edu/theses_etds/7022 [snippet]. Uses an action legality mask and a shaped reward. Not read; I did not check whether the reward is hand-shaped (which would be excluded by the project's no-shaping rule).
  - pkm-cabt-ppo, Hugging Face (TomatoCream), code at github.com/jibai-devs/pkm [snippet]. PPO self-play policy/value networks in the cabt engine from kaggle_environments. The model card was not read; no numbers.
  - Pokémon battle agents on arXiv (VGC-Bench 2506.10326; Grigsby et al. 2504.04395, offline transformer agents for competitive Pokémon battles) are video-game Pokémon battle, not the TCG. Listed for completeness [snippet].
- Not checked (budget): Suphx (Mahjong), MTG Forge and Magic Arena MCTS work, Slay the Spire and Dominion agents, Gumbel or sequential-halving over action sequences, afterstate learning (TD-Gammon). These are gaps.

### Inferences
- The DouZero design (learned Q over legal action combinations, no search) is a direct analogy for scoring a whole turn's action sequence at once: the Q-value of a (state, action) pair can serve as a turn-level value. The key difference is that DouZero's action set is small enough to enumerate per step.

### Gaps
- No ygo-agent numbers. No Pokemon TCG paper with measured results was found.
- The Pokemon TCG thesis reward design was not checked for hand-shaping.

## 5. Hidden information and chance (across the sources above)

- Świechowski et al.: information-set transposition table; chance averaged over outcomes, not modelled as chance nodes [read via WebFetch, full text reported].
- Zhang and Buro: bucketing and pre-sampling of chance nodes [snippet].
- ByteRL / Xiao et al.: no explicit search, so chance is sampled inside self-play [read via WebFetch, full text reported]. The Hearthstone paper trains "cheat" variants that see the opponent's first n chosen cards, which the project should not use.
- Hidden-information determinization is mentioned by a Hearthstone thesis (Zhang 2017, MSc) [snippet]; not read.

## 6. Self-play learning of situational tempo or combo cards

- Xi et al. / ByteRL and Xiao et al. report learned play with no hand-coded card rules and no human data, trained with OSFP over self-play populations [read via WebFetch, full text reported]. Their papers do not show which card-specific situations were learned. The OTK result (Section 1) is one hint: the net learned lethal arithmetic without a rule.
- Gap: I did not find an analysis of situational combo cards learned by self-play in any read source.

## Synthesis for the Pokemon TCG design (inference, not cited)

1. Keep atomic actions with an explicit end-turn action, as in ByteRL and Xiao et al. The published learned agents do this and reach 84% to 94% on LOCM. Their result is the strongest evidence in hand that a policy-only turn can work.
2. A one-turn search that enumerates end-of-turn sequences is what Justesen et al. (OEP) show to be more sample-efficient than tree search on multi-action turns. The OEP result is the best turn-level evidence, but it is Hero Academy with a hand-set evaluation function.
3. ByteRL dropped IS-MCTS because it produced fewer samples under the same budget. That is a direct warning that a turn search costs training samples, so a turn-level search at 10^5 to 10^6 games needs a budget check.
4. DouZero gives a learned Q over legal action combinations with no search at play time. That is a model for scoring whole-turn sequences if the legal combinations can be enumerated.
5. Read the numbers in this note as a sample of 8 sources. Before a design decision, read the Justesen 2018 and ByteRL full PDFs.

## Sources
- arXiv 2303.04096 (ByteRL / E2E on LOCM): https://arxiv.org/html/2303.04096
- arXiv 2303.05197 (Hearthstone, Xiao et al.): https://arxiv.org/html/2303.05197
- arXiv 1808.04794 (Świechowski et al. 2018): https://ar5iv.arxiv.org/html/1808.04794
- arXiv 1708.00730 (AAIA'17 Hearthstone challenge): https://ar5iv.arxiv.org/html/1708.00730
- arXiv 2106.06135 (DouZero): https://arxiv.org/html/2106.06135
- arXiv 2305.08234 (Tales of Tribute competition announcement; not a LOCM survey, despite earlier listing): https://arxiv.org/html/2305.08234v4
- Zhang and Buro 2017 abstract: https://researchr.org/publication/ZhangB17-8 ; PDF https://skatgame.net/mburo/ps/cig17-hsai.pdf (not read)
- Justesen et al. 2016 and 2018 (snippets): https://lup.lub.lu.se/record/c9df9472-81f7-4873-b5f4-eba203d44526 ; https://rd.springer.com/chapter/10.1007/978-3-319-31204-0_38
- Choe and Kim 2019 (metadata): https://bibtex.github.io/CoG-2019-ChoeK.html
- Marullo 2026 thesis (snippet): https://digitalcommons.ncf.edu/theses_etds/7022
- ygo-agent: https://github.com/sbl1996/ygo-agent (README snippet)
- Hearthstone and LOCM competition summary (Kowalski and Miernik 2023): https://arxiv.org/pdf/2305.11814

## Not done / unverified
- Dockhorn and Mostaghim 2019 (survey named in the brief): not found.
- LOCM turn-search papers by Miernik and Kowalski: only evaluation-function snippets (arXiv 2105.01115, ICAART 2022 scitepress paper); no turn-planning results read.
- Suphx, MTG Forge/Arena MCTS, Slay the Spire, Dominion, Gumbel/sequential halving, afterstates: not searched.

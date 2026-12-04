# Shared controller and value ranking of unseen designs (co-design and card-game decks)

Scope: how well one shared learned controller (or its value/critic) ranks designs it was not trained on, against each design's true performance; biases seen and corrections used; and card-game work where a play agent's value or simulated games score decks or picks, with any agreement against real results. Strgar and Kriegman's headline (co-trained collapse, frozen-pretrained clones, reset-and-fine-tune diversity) is not re-reported; only what their paper measures about ranking is added.

Source tags: **[full]** = full text read through a fetch of the HTML/ar5iv version (the fetch tool returns a model summary of the text; quotes are as the summary gave them, not checked line by line); **[snippet]** = search-result snippet only; **[abstract]** = abstract only. PDF fetches of arXiv PDFs returned raw binary and failed, so PDFs were not read; HTML/ar5iv versions were used instead. Arithmetic marked "(mine)" is mine.

Sources read (about 11): Strgar & Kriegman 2502.10862 [full, HTML v1]; Huang et al. 2007.04976 [full, HTML v1 via fetch]; Transform2Act 2110.03659 [full, ar5iv]; Ward et al. MTG drafting 2009.00655 [full, ar5iv]; "Evolving the Hearthstone Meta" 1907.01623 [full, ar5iv; authors not checked]; DSA-ME (Zhang, Fontaine, Hoover, Nikolaidis) 2112.03534 [full, ar5iv]. Snippet only: Fontaine et al. MESB 1904.10656; Q-DeckRec 1806.09771; Bhatt et al. FDG 2018 "Exploring the Hearthstone deck space" (DOI 10.1145/3235765.3235791); LoCM search results (2305.11814 and a RL drafting paper); ICLR 2026 poster for 2502.10862 (https://iclr.cc/virtual/2026/poster/10009047); Shape Your Body 2606.00702 (title only; its fetch failed on size). Not read at all: Neural Graph Evolution (Wang et al. 2019), MetaMorph, Evolution Gym baselines, Garcia-Sanchez et al., Kowalski/Miernik competition reports.

## Q1. Co-design: shared controller vs per-design specialists

### Takeaway
None of the four co-design papers read reports a rank correlation or ranking accuracy between a shared controller's score and the true performance of unseen designs. The only numbers are returns on held-out morphologies (Huang) or diversity counts (Strgar). Ranking agreement is an open gap in this literature as far as I could read.

### Cited Findings
- Huang et al. evaluate Shared Modular Policies (SMP) on five collections of Gym MuJoCo variants (walker++ 12, humanoid++ 8, cheetah++ 15, walker-hopper++ 12+3, walker-hopper-humanoid++ 12+3+8); "We keep 20% of the variants as the held-out set"; four seeds, mean and standard error — [Huang et al.](https://arxiv.org/html/2007.04976v1) [full]
- Huang et al. single-walker table (reward at 1M steps): SMP both-way with left-foot root 3709.87±580.87, torso root 3215.04±447.82, monolithic baseline 3592.70±111.13. Intervals overlap substantially; the torso-root variant is below the monolithic baseline — [Huang et al.](https://arxiv.org/html/2007.04976v1) [full]. The 117-point gap between the left-foot variant and the baseline is mine.
- Huang et al. claim SMP "can still match the performance of corresponding oracle" (specialist) but give no specialist numbers. Their own appendix says a modular policy is at a disadvantage on a single morphology against a monolithic one (qualitative) — [Huang et al.](https://arxiv.org/html/2007.04976v1) [full]
- Huang et al. report failure of decentralized message passing on three- and two-limb variants (Fig. 4 caption); cheetah was excluded from cross-category training because of a different integrator — [Huang et al.](https://arxiv.org/html/2007.04976v1) [full]
- Strgar & Kriegman: the baselines are the random-init controller and simultaneous co-design; no per-design specialist comparison and no rank correlation for unseen designs — [Strgar & Kriegman](https://arxiv.org/html/2502.10862v1) [full]
- Strgar & Kriegman: pretraining loss stabilized at about 0.3 from an initial 1.0 ("a 70% improvement"); they state they omitted validation-based model selection "since each training batch used novel morphologies" — [Strgar & Kriegman](https://arxiv.org/html/2502.10862v1) [full]
- Strgar & Kriegman, bias: zero-shot evolution "homogenizes" the population, and without fine-tuning "it is easier to purge diversity, replacing the worst designs with slightly modified clones of the best"; Fig. 7 compiles "slightly modified clones of the designs that are the most compatible with the pretrained model" — [Strgar & Kriegman](https://arxiv.org/html/2502.10862v1) [full]. Diversity is measured only as mean pairwise Hamming distance on genotypes.
- Strgar & Kriegman, correction: few-shot evolution fine-tunes one shared controller per generation (60 steps per generation, Fig. 7 caption; Sect. 2.6 gives 30 + 30), weights reset to pretrained values each generation. No per-design fine-tuning, no critic. Three independent trials, means and min/max only, no statistical test — [Strgar & Kriegman](https://arxiv.org/html/2502.10862v1) [full]
- Strgar & Kriegman ICLR 2026 poster abstract: fine-tuning the pretrained controller on the current population "helps keep diversity intact" — [ICLR 2026 poster](https://iclr.cc/virtual/2026/poster/10009047) [snippet]
- Transform2Act: a graph-based transform-and-control policy with policy gradients; claims faster convergence and better final performance than prior design methods. Its evaluation is on the designs its own search produces; there is no held-out-design evaluation and no specialist comparison with numbers — [Transform2Act](https://ar5iv.labs.arxiv.org/html/2110.03659) [full]. Its figures on fine-tuning expert designs (Hopper, Ant, Gym Swimmer) are figure-only with no numeric values in the text — same source [full].
- Transform2Act, bias: GNN weight sharing "encourages symmetric structures" (Sect. 4.1); the joint-specialized MLP is introduced to fix over-symmetric, uniform designs (Sect. 5.2 ablation; seed count not stated). Six seeds in the main comparison; no rank correlation across designs — [Transform2Act](https://ar5iv.labs.arxiv.org/html/2110.03659) [full]
- Huang et al. (Sect. 5.1, Fig. 3): the multi-task monolithic baseline "fails to perform well in any environment"; the numbers are only in the figure — [Huang et al.](https://arxiv.org/html/2007.04976v1) [full]

### Inferences
- Shared-controller bias toward "easy-to-steer" designs is documented as a collapse (Strgar & Kriegman; Transform2Act's symmetry bias), not measured as a ranking error. A shared policy's return on a new design is therefore not reported to track that design's specialist return.
- Huang et al.'s held-out results are returns on new variants, which is closer to the reader's question than the co-design papers, but the margin over a monolithic baseline is within noise on the one table given.
- Fine-tuning per generation is the only correction read that touches bias, and it is a diversity fix, not a validated fix for ranking.

### Gaps
- No co-design paper read reports Spearman/Kendall or top-k agreement between a shared controller (or its critic) and specialist returns on unseen designs. Neural Graph Evolution, MetaMorph and Evolution Gym baselines were not read.
- Strgar & Kriegman use analytical gradients through differentiable simulation, not a learned critic; their ranking data (if any) are not in the text read.

## Q2. Learned critic or value as a design surrogate

### Takeaway
The closest measured case is DSA-ME (Hearthstone): a learned surrogate predicts game outcomes for decks, and it gets the objective only roughly right. It also shows that a supervised surrogate can be exploited by the search, which online retraining was meant to fix. No co-design paper read uses a learned critic to rank designs with numbers.

### Cited Findings
- DSA-ME, held-out surrogate error (5 runs): MSE 0.44 for average turns (range [5,15]), 0.07 for hand size (range [1,7]), 14.70 for average health difference (range [-30,30]); the paper says the objective has "higher error" — [DSA-ME](https://ar5iv.labs.arxiv.org/html/2112.03534) [full]. RMSE of about 3.8 health points is mine (sqrt 14.70). No correlation or classification accuracy is reported.
- DSA-ME, re-evaluation check: only 3% of surrogate-archive elites land in the same cell when re-evaluated on the game engine; 44% are retained in the new archive — [DSA-ME](https://ar5iv.labs.arxiv.org/html/2112.03534) [full]. The authors read this as candidates staying in the same region; that reading is theirs.
- DSA-ME, cost: 200 simulated SabberStone games per deck evaluation, split across the opponent suite — [DSA-ME](https://ar5iv.labs.arxiv.org/html/2112.03534) [full].
- DSA-ME, fixed budget of 10,000 evaluations: MAP-Elites QD-score 136.89±1.95 (14.36% cells filled); DSA-ME 338.52±5.86 (31.86%) — [DSA-ME](https://ar5iv.labs.arxiv.org/html/2112.03534) [full]. The sample-efficiency claim is only indirectly supported by these end-of-budget numbers.
- DSA-ME, offline vs online: a surrogate trained offline on 10,000 random decks does worse than DSA-ME on max average health difference (18.69 vs 22.30); the introduction says a supervised surrogate is "vulnerable to the search discovering adversarial examples" (decks predicted high-quality that are not) and that online training corrects this — [DSA-ME](https://ar5iv.labs.arxiv.org/html/2112.03534) [full]. The paper does not directly test overconfidence on decks outside the training distribution.
- "Evolving the Hearthstone Meta": deck fitness is the normalized distance of pairwise win rates from 0.50, F = sqrt((4/3) Σ (w_ij − 0.5)²), with games simulated in SabberStone by a breadth-first-search agent the authors call "sub optimal" — [Evolving the Hearthstone Meta](https://ar5iv.labs.arxiv.org/html/1907.01623) [full].
- "Evolving the Hearthstone Meta": the game count is inconsistent: 300 total (100 per pairing) in Sec. IV-A, "300 games per match-ups" in Sec. IV-B, 10,000 per matchup in Table I; a re-evaluation gap (best individual 0.0062 originally vs 0.063 on rerun) is blamed on "noise in the evaluation" with no quantification; no confidence intervals — same source [full].
- "Evolving the Hearthstone Meta": no human or real-world validation of simulator outputs; the only real data (HSReplay aggregates) is used as a heuristic; no agreement metric; no statistical significance claims; generality is limited (three of twelve decks, one list each) — same source [full].
- Ward et al. (MTG draft): the paper does not score decks by simulated games and "do[es] not evaluate the quality of decks drafted by agents"; it has no value network and no win rates. NNetBot is a cross-entropy pick classifier. Top-one pick accuracy on 21,590 held-out drafts: RandomBot 22.15, RaredraftBot 30.53, DraftsimBot 44.54, BayesBot 43.35, NNetBot 48.67 (%, Table II). The text gives about 64.7% for NNetBot (Sect. VI.E), which does not match Table II; the paper does not explain it — [Ward et al.](https://ar5iv.labs.arxiv.org/html/2009.00655) [full]. Human picks came from users drafting against bots (Sect. IV.A) — same source [full].
- Q-DeckRec (1806.09771; CIG 2018): deck search learned with Q-learning, claimed to build winning-effective decks in 9.63 s of CPU time — [Q-DeckRec](https://arxiv.org/pdf/1806.09771) [snippet]. I did not read its agreement analysis.
- Fontaine et al. (MESB, 1904.10656, GECCO 2019): MAP-Elites with sliding boundaries over Hearthstone decks, quality measured by game-engine play — [Fontaine et al.](https://arxiv.org/abs/1904.10656) [snippet]. No numbers read.
- LoCM: a search snippet (source not confirmed) says RL draft agents are rewarded by the win rate of the built deck in battles against a fixed battle agent, and that a draft agent raised a competitor from tenth to fourth — [LoCM search results](https://arxiv.org/pdf/2305.11814.pdf) [snippet]. The 2024 ByteRL exploitability claim is also from a snippet only.

### Inferences
- Within these card-game papers, the deck fitness is a simulated win rate under a fixed weak agent. None of the read papers asks whether the agent's own value predicts the win rate of a deck it has not played. The only evidence about a learned surrogate's accuracy is DSA-ME's error table, which is a regression on the same distribution (a sibling run) and not on unseen deck families.
- The fitness in "Evolving the Hearthstone Meta" is noisy by the authors' own account (0.0062 vs 0.063) and uses a 300-game budget that the paper describes inconsistently. A deck objective built on it carries that noise into every selection.
- The MTG draft paper shows that imitation accuracy against human picks (about 49%) is a different target from win rate; it does not test whether a pick is better.

### Gaps
- No read source reports a start-of-game value or critic pricing decks it has not played, nor evidence of overconfidence or familiar-deck bias in such a value. The DSA-ME adversarial-example point is a motivation, not a measurement.
- No source found reports a rank correlation between a play agent's value and simulated or real win rates across decks. LoCM and Hearthstone agreement numbers were not in the text read.
- No real-game (human) validation of a deck-builder's simulated fitness was found in the read sources.

## Q3. Known failure: a value used as a deck objective

### Takeaway
I found no measured case, in the read sources, where a play agent's or critic's value was used to score a deck and then checked against real games. The only evidence is the DSA-ME adversarial-example warning and its 3% same-cell result. That is a gap, not evidence of a failure rate.

### Cited Findings
- DSA-ME: supervised surrogates are "vulnerable to the search discovering adversarial examples"; online training is their remedy — [DSA-ME](https://ar5iv.labs.arxiv.org/html/2112.03534) [full] (motivation, not a measured rate).
- DSA-ME: 3% same-cell agreement between surrogate-archive elites and engine re-evaluation — [DSA-ME](https://ar5iv.labs.arxiv.org/html/2112.03534) [full].

### Gaps
- No source found on a start-of-game value or critic overrating unplayed decks. I searched by topic in the time available; the search was not exhaustive.

## Q4. Budgets, games per evaluation

- DSA-ME: 200 simulated games per deck evaluation (SabberStone) [full].
- "Evolving the Hearthstone Meta": 300 games per evaluation (text inconsistent; 10,000 in tables) [full].
- Ward et al. (MTG): no games per deck; no deck evaluation [full].
- LoCM, Q-DeckRec, MESB: game counts not read.

## Testable implications

(i) Unbiased use of the player for deck comparisons:
- Hold out deck archetypes the value was not trained on, and report rank correlation (Spearman, top-k) between the value's estimate and simulated win rate with the player playing the decks. Use the same seeds across decks, so the design is paired.
- Report the value's error by deck family, not only overall, since DSA-ME's error is largest on the objective.

(ii) A cheap but biased proposal signal that real games then check:
- Use the value or encoder for a proposal step (cheap), then accept only decks whose simulated win rate, with enough games to beat the noise band from a re-run, holds up. The reference point is the "Evolving the Hearthstone Meta" re-evaluation gap (0.0062 vs 0.063) as a noise scale; measure the noise before trusting a selection.
- Track the fraction of proposals that stay in the same cell on re-evaluation (DSA-ME's 3% vs 44% pattern) as a direct test of the surrogate's stability.

(iii) What result would show the transfer is not worth building:
- If the value's rank correlation with the player's own simulated win rate on held-out decks is not clearly above what a cheap baseline gives (e.g. a count-based or random-proposal baseline at the same budget), the transfer adds nothing.
- If proposals chosen by the value do not beat random proposals (at equal game budget) on the simulated win rate of the player, the signal is biased or uninformative.
- If the simulated win rate of value-chosen decks does not agree with the win rate of the same decks in a set of real games (with confidence bounds), the play-agent objective is not the right target.
- If the per-generation or per-deck fine-tuning needed to make the value rank well costs about as much as just simulating the decks, the shortcut is not worth it.

## Counts
- Sources read in full (via HTML/ar5iv fetch, summarized by a model): 6 (Strgar & Kriegman; Huang et al.; Transform2Act; Ward et al.; Evolving the Hearthstone Meta; DSA-ME). Snippet only: 6. Total sources cited: 12.
- My arithmetic: RMSE from MSE (sqrt 14.70); the 117-point gap in Huang's table; the paper-to-paper count is mine.

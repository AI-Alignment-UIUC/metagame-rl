# Turn-level search and determinization budgets in multi-action card and board games

Tags: [read in full] / [partly read] = text extracted from the PDF (pdftotext) and checked; [snippet] = search-result abstract only; [memory / inference] = not checked this session. Sources marked "not readable" were blocked (HTTP 403) or returned no text.

## Q1. Whole-turn sequence search vs one atomic action at a time

### Takeaway
The direct evidence is thin in what I could read. The one multi-action paper (Justesen et al.) reports that searching over whole-turn action combinations beats MCTS with constrained expansion, and that the gap grows with actions per turn, but I could not read its numbers. The strongest hand-written LOCM agents searched shallow minimax or best-first over the battle phase, and the page does not say whether a "ply" is one atomic action or a whole turn.

### Cited Findings
- Justesen, Mahlmann, Risi, Togelius 2018 (IEEE TG 10(3):281-291), Online Evolutionary Planning (OEP) searches action combinations within one turn, scored by a state evaluation, on Hero Academy (many actions per turn). Abstract: constrained MCTS variants "outperform the vanilla MCTS implementation by a large margin"; OEP "is able to search the space of plans more efficiently than any of the tested tree search methods," with the advantage growing as actions per turn rise [snippet, via LUP record https://lup.lub.lu.se/record/c9df9472-81f7-4873-b5f4-eba203d44526 and search summaries]. The LUP record has no win-rate tables, no actions-per-turn values and no time budgets. Full text not readable: core.ac.uk PDF returned HTTP 403.
- Justesen, Mahlmann, Togelius 2016 (EvoStar), the first OEP paper: compared with standard MCTS and two greedy algorithms on Hero Academy, OEP "outperforms these methods by a large margin" [snippet, search summary; no numbers seen].
- Kowalski and Miernik, "Summarizing Strategy Card Game AI Competition" (arXiv 2305.11814): [partly read] Coac (CEC 2019 winner) battle phase = "minimax-like search of depth three with alpha-beta and heuristic pruning," plus a fixed card-ordering draft; per the text it was "33% higher win rate than the runner-up." The draft phase was "dominated by handcrafted or experimentally adjusted heuristics," and "handcrafted rule-based agents dominated the battle phase," with the best players using minimax (few plies) and depth-limited MCTS with a heuristic cut-off; biggest gains came from move ordering, pruning and lethal detection. Source: https://arxiv.org/pdf/2305.11814
- Same source, [partly read], CEC/COG round-robin win rates as printed: CEC 2019 Coac 94.22%, UJIAgent2 58.93%; COG 2019 Coac 89.88%, ProphetCoac 87.84%; CEC 2020 Coac 86.07%, Chad 79.10%, ReinforcedGreediness 60.20% (3rd). ReinforcedGreediness: draft networks trained by self-play RL; battle phase = best-first search with a heuristic on "Bayesian-optimized handcrafted features." ProphetCoac (predicting the opponent's hand to cut branching) "reduced the overall win rate, most likely due to less time available for search."
- Same source: COG 2022 was "dominated by neural network-based agents," four of six submissions had one; the 2022 table was not extracted, so I have no learned-vs-Coac win rate. The paper says the best agents of 2019 were based on Information Set MCTS in one case (text line about "the best agent of 2019 was based on Information Set MCTS" is in the related-work part of the same paper; partly read, low confidence on which game/competition).
- Kowalski/Miernik, "Evolving Evaluation Functions for Collectible Card Game AI" (arXiv 2105.01115): [snippet] studies genome representation and opponent choice for evolved feature-based evaluation functions for LOCM. No win-rate numbers seen. Full text not read.

### Inferences
- The LOCM evidence says that the strongest hand-written agents used shallow search with a hand-tuned evaluation, and that search quality (time, pruning, lethal detection) mattered more than fancier methods. It does not show that whole-turn enumeration beats per-action search; the Coac description does not say which unit the search depth counts.
- The Justesen result is the only direct comparison of turn-level search with per-action (MCTS) search, and it is in the author's favour; treat it as one-sided until the tables are read.

### Gaps
- Justesen 2018 win rates, actions per turn and time budgets: not obtained (core.ac.uk 403; LUP has no tables). Retry through the authors' pages or Semantic Scholar if the numbers matter.
- Whether Coac's depth-3 search is over atomic actions or whole turns: not stated in the text read.
- Learned-vs-Coac numbers for COG 2022: not extracted.
- Afterstate evaluation of end-of-turn states (Sutton and Barto section 6.8; TD-Gammon evaluating positions after a whole dice move; Hearthstone/Slay the Spire/Dominion/Tales of Tribute agents): not searched, [memory / inference] only. Budget ran out.

## Q2. Determinization and iteration budgets

### Takeaway
At a fixed total of about 10,000 simulations, the reported best split was around 20-100 determinizations with 100-500 simulations each, and the authors chose 40 x 250 for Magic. On Dou Di Zhu the authors say the trade-off matters little once both numbers are "sufficiently large." Fewer determinizations with more iterations each is not the bottleneck; few determinizations (below about 20) are the risk.

### Cited Findings
- Cowling, Ward, Powley 2012, "Ensemble Determinization in MCTS for Magic: The Gathering" (IEEE TCIAIG 4(4):241-257). [partly read; https://eprints.whiterose.ac.uk/75048/1/EnsDetMagic.pdf is the file read as the 2012 ensemble paper] Varying the number of determinizations at a total of 10,000 simulations: "the best number of determinizations occurs between 20 and 100, and the best number of simulations per determinization between 500 and 100." They chose "40 determinizations with 250 simulations per determinization tree"; "around 40 determinizations, each with 250 simulations, provides good play" (Table II/Fig. 6 values are garbled in the extracted text, so I do not quote them). Round robin: 100 games per pair, 50 per seat, fixed 50 deck orderings. Naive all-possible-deals UCT is clearly weakest. Ensemble determinization variants beat the baseline (95% level), except negative reward for loss. Binary decision trees were "consistently strong."
- Same paper: CPU cost, interesting-determinization (IR) vs all-leaves (IL) variant: 1.00 s per decision (IR) vs 9.81 s (IL) [partly read].
- Cowling, Powley, Whitehouse 2012, "Information Set MCTS" (IEEE TCIAIG 4(2):120-143, DOI 10.1109/TCIAIG.2012.2200894). [partly read; https://eprints.whiterose.ac.uk/75048/1/CowlingPowleyWhitehouse2012.pdf]
  - Balancing determinizations vs iterations, LOTR:C (Lord of the Rings card game), section V-B: "as long as the number of determinizations and the number of iterations per determinization are sufficiently large, this tradeoff has little effect" (citing their Dou Di Zhu study). In LOTR:C the trend was the reverse: a 1 x 10,000 player beat a 40 x 250 player by 22.9% (Light). The authors attribute this to the iterations per determinization, not the determinization count. A 40 x 10,000 player beat 40 x 250 with 73.2% (Light) and 83.0% (Dark) as printed; the wording is ambiguous about which side is which, so treat as read-with-caveat. The 40 x 10,000 player took about 40x longer per decision.
  - Dou Di Zhu, 1000 determinizations: about 1500 unique leading plays seen across determinizations vs about 88 per single determinization (Table II, 5000 deals). Each determinization is a small, fixed sample of the info set, so the single-determinization tree misses most of the moves.
  - Dou Di Zhu, overall win rates (as printed): determinized UCT 43.6%, ISMCTS 42.3%, cheating UCT (sees hidden cards) 56.5%. Determinized UCT and ISMCTS are about equal in this game; the authors say this is because revealing hidden information has little effect there.
  - Determinized UCT in the main Dou Di Zhu and Phantom experiments: 40 determinizations x 250 iterations each, at 10,000 total simulations.
  - LOTR:C and Phantom (4,4,4): ISMCTS beat determinized UCT on strategy fusion, with MO-ISMCTS best; SO-ISMCTS suffered more strategy fusion than determinized UCT in Phantom (text, partly read). Playing-strength numbers for those tables were not extracted.
- Whitehouse, Powley, Cowling 2011, "Determinization and ISMCTS for Dou Di Zhu" (CIG 2011, pp. 87-94): [snippet] the 2012 paper says this is where the Dou Di Zhu determinization-count experiment appears. Full text not read.

### Inferences
- The project uses 8 re-deals with one policy-rollout continuation per deal. That is well below the 20-100 determinization range the Magic study found best at 10,000 simulations. The Magic study does not test a turn-level search, so the transfer is an inference. The LOTR:C result is a warning that more determinizations at a fixed budget can cost strength when each one is searched shallowly.
- With a small per-deal budget, a determinization that is searched with one greedy continuation is closer to a sample of the info set than a tree, so the bias from few deals is likely to be strategy fusion (the mechanism the ISMCTS papers name), not noise. Inference only; not measured.

### Gaps
- Exact numeric tables from the 2012 Magic paper (Table II, Table III round robin) were garbled in pdftotext output; the text quotes are the only numbers I can attest.
- Dou Di Zhu 2011 determinization-count numbers: not read.
- No measured ISMCTS vs determinized UCT numbers for Magic in the 2012 ensemble paper were extracted; Table III was not readable.
- Nothing on the budget that turn-level (multi-action) search needs, because none of these studies search over turns.

## Sources read
- https://eprints.whiterose.ac.uk/75048/1/CowlingPowleyWhitehouse2012.pdf [partly read, text extracted]
- https://eprints.whiterose.ac.uk/75050/1/EnsDetMagic.pdf [partly read, text extracted; the title line in the extract is "Ensemble Determinization"]
- https://arxiv.org/pdf/2305.11814 [partly read, text extracted]
- https://lup.lub.lu.se/record/c9df9472-81f7-4873-b5f4-eba203d44526 [read via fetch summary; abstract only]
- https://core.ac.uk/download/147570058.pdf and https://core.ac.uk/download/84859342.pdf: HTTP 403, not read.
- https://arxiv.org/pdf/2105.01115 and Whitehouse 2011: [snippet] only.

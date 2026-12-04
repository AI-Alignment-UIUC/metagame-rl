# Search under hidden information for two-player card games: determinization, ISMCTS, public belief states

Scope note: about 21 tool calls. Most PDFs failed to load as text (Cowling 2012, Long 2010 full text, the AlphaZe** PMC page were blocked or binary), so many numbers below are from abstracts, search snippets, or WebFetch extracts (a summarizer model read the page; not verbatim). Each claim is tagged:
- [full text] not reached for any source in this run
- [HTML extract] WebFetch summary of an HTML page (ar5iv, Frontiers); quoted phrases are as the summarizer returned them
- [abstract] abstract page only
- [snippet] search result text only
- [memory] my own recall, not checked in this run
- [inference] my reasoning from the sources

Gaps are listed per section. Nothing here is a number I did not see on a page unless tagged [memory].

---

## 1. What breaks under determinization (PIMC)

### Takeaway
PIMC samples hidden states, solves each as perfect information, and averages. It has two named structural errors: strategy fusion (one information set gets different actions in different samples) and non-locality (values depend on parts of the tree outside the current subtree). Both are established in the literature; the exact Frank and Basin examples were not retrieved.

### Cited findings
- PIMC is "a practical technique for playing imperfect information games that are too large to be optimally solved"; it produced expert-level play in Bridge (Ginsberg 2001) and Skat (Buro et al. 2009). Long, Sturtevant, Buro, Furtak, AAAI 2010, pp. 134-140 — [abstract] https://ojs.aaai.org/index.php/AAAI/article/view/7562 (abstract text via search snippet)
- Strategy fusion: PIMC "believes it can use a different strategy in each world", whereas one information set contains multiple perfect-information scenarios — Long et al. 2010 — [snippet] (same link)
- Non-locality: in a perfect-information game a node's value depends only on its subtree; in an imperfect-information game it may depend on regions outside it — Long et al. 2010 — [snippet] (same link)
- Frank, Basin and Matsubara, AAAI 1998 ("Finding Optimal Strategies for Imperfect Information Games", pp. 500-507): on a Bridge problem set, Monte Carlo sampling solved 66% of problems; payoff-reduction minimaxing solved over 95% — [snippet] https://dblp.uni-trier.de/rec/conf/aaai/FrankBM98.html (the dblp record; the 66%/95% numbers came from a search summary, so treat as [snippet] only)
- Frank and Basin, Artificial Intelligence 100(1-2), 1998 ("Search in Games with Incomplete Information: A Case Study Using Bridge Card Play"): argues that sampling a subset of card distributions performs suboptimally — [snippet] https://dblp.uni-trier.de/rec/journals/ai/FrankB98.html
- Frank and Basin, TCS 2001: finding optimal pure strategies is NP-complete (as cited by a 2024 IJCAI paper) — [snippet] https://dblp.uni-trier.de/rec/journals/tcs/FrankB01.html
- Survey: PIMC "faces three main challenges": strategy fusion, non-locality, and sharing the computational budget across trees. Strategy fusion: "a (deterministic) search process may make different decisions in that state depending on particular determinization." Non-locality: "optimal payoffs are not recursively defined over subgames." — Świechowski et al. 2022, arXiv 2103.04931, section 4.1 — [HTML extract] https://ar5iv.labs.arxiv.org/html/2103.04931
- Multi-tree PIMC for Magic: The Gathering "considerably increases the branching factor", which the authors countered with move pruning and a binary tree representation — same survey, section 4.1 — [HTML extract]; original: Cowling, Ward, Powley, IEEE TCIAIG 4(4), 2012, DOI 10.1109/TCIAIG.2012.2204883 — [abstract] https://eprints.whiterose.ac.uk/75050/1/EnsDetMagic.pdf (the pruning uses domain knowledge; see Section 2 caveat)

### Long et al. 2010: properties that predict when PIMC works
- The paper defines three game-tree properties: leaf correlation, bias, and disambiguation factor — [snippet] (search result, Long et al. 2010 listing)
- Disambiguation factor: PIMC's absolute strength is better at low disambiguation, but its gain over a random player is minimal there; as disambiguation approaches 1 the game becomes effectively perfect-information and PIMC plays well — [abstract / snippet] (per a search summary of the abstract)
- Leaf correlation at high disambiguation (0.7-0.9): low correlation benefits PIMC, because the game becomes perfect-information quickly and wins remain available when PIMC starts optimal play — [snippet] (repeated in a Sturtevant lecture slide deck, https://www.cs.du.edu/~sturtevant/w13-games/Lecture10.pdf, which I did not open)
- Bias: described in lecture notes as tending to follow from the cards each player holds — [snippet] (summary of lecture notes, not a definition from the paper)
- Where Skat, Bridge and Dou Dizhu sit: NOT FOUND in this run. [inference] Bridge and Skat are the classic cases where PIMC works in practice and where strategy fusion is known to bite; trick-taking games are high-disambiguation late in the hand (cards revealed each trick), so the late-game is close to perfect-information. Dou Dizhu placement: gap.
- Where a TCG with known decklists and frequent reveals sits: [inference] Decklists known means the hidden state is only order, hand, and prizes. Reveals (search, draw, discard) raise disambiguation over the course of a turn, which per Long et al. is the regime where PIMC is decent. Early-turn decisions with many unseen cards are the low-disambiguation regime where PIMC's gain is small. Not measured for any TCG.

### Gaps
- Exact Frank and Basin 1998 AIJ examples of strategy fusion and non-locality: not retrieved (the full paper was not reached).
- Numerical values for bias and leaf correlation thresholds beyond the 0.7-0.9 note: not retrieved.
- Full Long et al. 2010 experiments: not retrieved (cdn.aaai.org PDF gave binary; ojs page blocked in summarizer).

---

## 2. Information Set MCTS (SO-ISMCTS, MO-ISMCTS)

### Takeaway
ISMCTS searches a tree of information sets instead of one tree per determinization, so one shared statistic per information set fixes strategy fusion and budget splitting across determinizations. The original paper's game-specific numbers (Dou Dizhu, Lord of the Rings: The Confrontation, Magic) were not retrieved in this run, so no measured gains are cited here.

### Cited findings
- Cowling, Powley, Whitehouse, "Information Set Monte Carlo Tree Search", IEEE TCIAIG 4(2), 2012, pp. 120-143: three ISMCTS variants; trees are over information sets — [abstract/snippet] https://eprints.whiterose.ac.uk/75048/ (copy of the paper; not read in full)
- ISMCTS addresses "strategy fusion and suboptimal computational budget allocation"; information sets let search "exploit moves that are beneficial in many states of the same information set"; all move statistics sit in one tree — Świechowski et al. 2022, section 4.2 — [HTML extract] https://ar5iv.labs.arxiv.org/html/2103.04931
- SO-ISMCTS = single-observer (one tree, acting player's view); MO-ISMCTS = multiple-observer (a tree per player, for opponent modelling); SO-ISMCTS+POM extends to partially observable moves — the SO/MO labels and definitions come from search summaries of later papers, [snippet] https://arxiv.org/pdf/2103.04931 and https://eprints.whiterose.ac.uk/75048/
- Whitehouse PhD thesis (York, 2013 etheses): reports ISMCTS outperforms PIMC and addresses strategy fusion and non-locality; the algorithm was in the commercial game Spades (AI Factory, over 2.5 million downloads) — [snippet] https://etheses.whiterose.ac.uk/id/eprint/8117/ (author's claims, not checked)
- Pokemon comparison (Ihara et al. 2018, cited by the survey): "a significant advantage of information sets" over PIMC — [HTML extract] https://ar5iv.labs.arxiv.org/html/2103.04931 (qualitative; no numbers in extract)
- Non-locality: Lisy et al.'s Online Outcome Sampling was the only method reported to consistently converge near Nash equilibrium in the survey's comparison, versus ISMCTS — [HTML extract] same survey section 4.2. The survey gives no figures.
- Ensemble determinization for MTG (Cowling, Ward, Powley 2012): sum of action values across an ensemble of determinized binary MCTS trees "consistently beat the expert-rule-based player"; "significant improvements in playing strength" over basic MCTS with fixed decks — [abstract/snippet] https://eprints.whiterose.ac.uk/75050/ (author-reported; the pruning used domain knowledge, which conflicts with the no-card-specific-rules constraint for this project; the pruning is not a card-agnostic method)

### Determinization count and diminishing returns
- Not found. No source with a count-vs-strength curve was retrieved. The AlphaZe** paper's node budgets (800 vs 25,000 nodes) are the closest data point; see Section 4. Gap.

### Gaps
- Measured gains in Dou Dizhu, LOTR:TC and MTG (win rates, iteration counts): not retrieved. The Cowling 2012 full PDF and Ward/Powley MTG paper were not readable in this run.
- Diminishing returns in determinization count: no source found.

---

## 3. Stronger variants and learning combined with determinization

### Cited findings
- Policy Based Inference (Rebstock, Solinas, Buro, Sturtevant, 2019; arXiv 1905.10911): infers hidden cards from each player's previous actions using a policy, for Skat — [snippet] https://ar5iv.labs.arxiv.org/html/1905.10911. The policies are trained on supervised human data. This conflicts with the project's no-human-data rule. Use as a method idea only: [inference] the same likelihood-of-actions update could be learned from the project's own self-play, with no human data. The paper reports the method "vastly improves the inference" over prior work and beats the prior search-based card-play method; no numbers retrieved (thesis summary, [snippet]).
- AlphaZe** (Blüml, Czech, Kersting, Frontiers in AI, 2023; DOI 10.3389/frai.2023.1014561): replaces MCTS in AlphaZero with "Policy Combining PIMC" (PC-PIMC): sample worlds from the information set, search each, average the resulting policies. Value and policy networks keep AlphaZero's loss, trained on self-play outcomes and search policies — [HTML extract] https://frontiersin.org/articles/10.3389/frai.2023.1014561/full
- AlphaZe** uses TrueSight Learning (TSL) early in training: it searches on the true world state, for data generation only. The paper says TSL "is not applicable" when the world state cannot be accessed. [HTML extract] This is oracle information during training. The project's rule "never train on oracle answers" applies. This must be flagged before adopting; the project has a perfect simulator, so TSL is technically available, but the rule is Evan's. Do not adopt without his decision.
- AlphaZe** results, as extracted: Barrage Stratego (8 pieces) and DarkHex 11x11. Against heuristic bots (Asmodeus, Celsius, Celsius 1.1, Vixen) it averaged 36% win rate at 800 nodes per tree, and 59.6% at 25,000 nodes (over 70% excluding P2SRO). Against P2SRO it won 4-16% depending on node budget ("looses over 80% of its games") — [HTML extract] same Frontiers page. The "surprisingly strong" title claim is the authors'; the extract supports it against heuristic bots but not against P2SRO. DeepNash was not directly compared (not open source); the authors cite DeepNash's reported over-98% win rates against Asmodeus and Celsius — [HTML extract].
- AlphaZe** compute: 3 Tesla V100 GPUs. Barrage Stratego about 16 days (40 epochs, over 32 million samples, 25+15 TSL/PC-PIMC epochs). DarkHex about 26 hours (10 epochs). Stratego run once only — [HTML extract]
- AlphaZe** stated limitations: no convergence guarantee ("we cannot guarantee an optimal strategy for the entire information set"); strategy fusion (one policy must serve all sampled worlds); strategy hopping between moves; PIMC non-locality and exploitability still apply; uniform sampling, not opponent-aware; TSL gives inconsistent benefit and can degrade results if never trained without it — [HTML extract]
- Distillation pathology: [inference, supported by the AlphaZe** limitation list] A policy trained on averaged determinized search can learn to act as though it knows the hidden cards, because the search targets are determinization-averaged and the policy head has one output per state, not per information set. AlphaZe** names this as "strategy fusion" in its policy, not as a separate failure. No source in this run measured it.
- Root value aggregation (average vs vote across determinizations): no source retrieved. AlphaZe** averages policies (PC-PIMC). Gap.

### Gaps
- IS-MuZero and other AlphaZero-on-determinizations papers: not searched (budget).
- DeepNash and R-NaD numbers: not fetched; only AlphaZe**'s citation of DeepNash's win rates (via [HTML extract]).

---

## 4. Public-belief-state methods

### Cited findings
- ReBeL (Brown, Bakhtin, Lerer, Gong, arXiv 2007.13544): a general framework that "provably converges to a Nash equilibrium in any two-player zero-sum game"; reduces to an AlphaZero-like method in perfect-information games; tested on heads-up no-limit hold'em and two imperfect-information games — [abstract] https://arxiv.org/abs/2007.13544
- ReBeL compute, from the HTML version (ar5iv) — [HTML extract] https://ar5iv.labs.arxiv.org/html/2007.13544:
  - HUNL: "We used 90 DGX-1 machines, each with 8 × 32GB Nvidia V100 GPUs for data generation"; results after 1,750 epochs (1 epoch = 2,560,000 examples, batch 1024).
  - Liar's Dice: "a single GPU for training and 60 CPU threads for data generation", 1,000 epochs, 1,024 search iterations.
  - Wall-clock hours: not stated.
- ReBeL game sizes: Texas Hold'em (TEH) about 2 x 10^11 infostates (even without randomized stack and bet sizes). HUNL and Liar's Dice totals not stated; the Liar's Dice infostate count is n_faces^n_dice per player by the input formula [HTML extract].
- ReBeL stated limitations, verbatim per extract:
  - "the input to its value and policy functions currently grows linearly with the number of infostates in a public state"
  - "This is intractable in games such as Recon Chess"
  - "ReBeL's theoretical guarantees are also limited only to two-player zero-sum games."
  - "We assume for simplicity that the depth of the subgame is pre-determined and fixed."
  - "Whether or not this modified form of CFR-AVG is theoretically sound remains an open question."
  [HTML extract]
- Public belief state (PBS): a common-knowledge distribution over every player's possible infostates [HTML extract]. Why it matters here: [inference] a PBS needs one probability entry per hidden-state combination for each player. With a 60-card deck, an unseen hand plus deck order plus prizes is a huge joint space, so the input grows exactly the way ReBeL flags as intractable. The project's "perfect simulator, 4M network, 10^5-10^6 games" budget is far below ReBeL's compute (90 DGX-1 machines for HUNL).
- Student of Games (Schmid et al., arXiv 2112.03178): "sound, converging to perfect play as available computation and approximation capacity increases"; tested on chess, Go, HUNL, Scotland Yard — [abstract] https://arxiv.org/abs/2112.03178. No compute figures or limitations retrieved.
- DeepStack, DeepNash (R-NaD, model-free, no search): not fetched in this run. [memory] DeepNash is model-free and uses no search; DeepStack uses continual re-solving over public belief states. Mark as memory until checked.

### Gaps
- SoG compute and game-size numbers: not retrieved (full paper not reached).
- Public-state counts for HUNL: not stated by ReBeL.

---

## 5. Exploitability vs tactical strength; evidence; what to run

### Cited findings
- Determinized search is exploitable in principle because it assumes no information gap between information-set members (strategy fusion) — Frank and Basin / Long et al. / survey, as above.
- Evidence that determinized search is adequate in practice: Bridge and Skat (PIMC, [snippet] Long et al. 2010 abstract), Spades commercial deployment of ISMCTS (Whitehouse thesis, [snippet]), MTG ensemble determinization beating a rule-based player ([abstract/snippet]). None measured exploitability.
- Evidence that determinized search is clearly inadequate for bluffing-heavy games: AlphaZe** on Stratego and DarkHex, where P2SRO beat it 80%+ of the time at some budgets — [HTML extract]. Stratego is a bluffing-heavy game; this is the strongest data point in this note.
- Hearthstone / Hanabi / Magic results on determinization adequacy: not searched.

### Inference for this project
- The project's hidden information is order, hand, and prizes, with decklists known. Low bluffing, high chance. [inference] Under those conditions, raw tactical strength (the value net evaluated at the turn end, after greedy policy continuation) is likely to matter more than exploitability; the big risk is strategy fusion in the policy distilled from search, not Nash gap. This is a judgment; no source measured it.
- Affordable upgrades, ranked by cost (all [inference], cost estimates are mine, not measured):
  1. Share action statistics across determinizations at the decision node (ISMCTS-style information-set statistics, one tree per information set rather than per determinization). Cost: about the same as the current search; directly targets strategy fusion, which the current 8-determinization scheme has. Strongest affordable change.
  2. Policy averaging across determinizations (AlphaZe** PC-PIMC style) for the training target, instead of a single determinization's choice. Cost: 8 searches per decision, as now; removes the fused policy target.
  3. Opponent-hand belief from the opponent's observed actions (likelihood weighting of determinizations). Cost: small; no human data needed if the likelihood comes from the project's own self-play policy. Rebstock 2019's method needs human data, which the project forbids; the idea does not.
  4. Keep the greedy-to-turn-end continuation but value the leaf with the net at the same point for all candidates; check non-locality by comparing with a deeper continuation on a small sample. Cost: a test, not a rewrite.
  5. Full public-belief-state search (ReBeL, SoG): not affordable at this scale per ReBeL's own compute and limitations. [inference]
- Do not adopt TrueSight-style training on the true state without Evan's decision (rule: never train on oracle answers).

### Gaps
- No source found on how many determinizations are enough.
- No source on root-value averaging versus voting.
- No measured exploitability numbers for determinized search in any card game.
- Frank and Basin 1998's concrete examples: not verified.

---

## Source list (what was actually reached)
- Long, Sturtevant, Buro, Furtak, AAAI 2010 — [abstract/snippet] https://ojs.aaai.org/index.php/AAAI/article/view/7562 (full text not reached; https://arxiv.org/pdf/1203.4011.pdf is a different paper, a UCT study, and was not used)
- Cowling, Powley, Whitehouse 2012 ISMCTS — [snippet] https://eprints.whiterose.ac.uk/75048/ (full PDF binary, not read)
- Cowling, Ward, Powley 2012 MTG ensemble — [abstract/snippet] https://eprints.whiterose.ac.uk/75050/
- Świechowski et al. 2022 survey — [HTML extract] https://ar5iv.labs.arxiv.org/html/2103.04931 (also https://arxiv.org/pdf/2103.04931 in search)
- AlphaZe** (Blüml et al. 2023) — [HTML extract] https://frontiersin.org/articles/10.3389/frai.2023.1014561/full
- ReBeL (Brown et al. 2020) — [abstract] https://arxiv.org/abs/2007.13544; [HTML extract] https://ar5iv.labs.arxiv.org/html/2007.13544
- Student of Games (Schmid et al. 2023) — [abstract] https://arxiv.org/abs/2112.03178
- Rebstock et al. 2019 PI for Skat — [snippet] https://ar5iv.labs.arxiv.org/html/1905.10911
- Frank, Basin, Matsubara 1998; Frank and Basin 1998 AIJ, 2001 TCS — [snippet/dblp] https://dblp.uni-trier.de/rec/conf/aaai/FrankBM98.html ; https://dblp.uni-trier.de/rec/journals/ai/FrankB98.html ; https://dblp1.uni-trier.de/rec/journals/tcs/FrankB01.html
- Not reached: DeepStack, DeepNash, R-NaD, IS-MuZero, Hearthstone/Hanabi determinization results, Skat/Bridge determinization count studies, Dou Dizhu and LOTR:TC ISMCTS numbers.

## Rule notes
- The no-human-data constraint excludes Rebstock 2019 (supervised human data) and the ensemble-MTG pruning (domain knowledge) as methods; both are cited as ideas only.
- AlphaZe** TSL is oracle training information and conflicts with "never train on oracle answers" (Evan, 2026-10-24).

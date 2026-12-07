# Resource counts as a function of costs (lands in MTG, Energy in Pokemon TCG)

Scope: literature and guides on how many mana/Energy cards a deck needs as a function of costs, draw/search, win-rate sensitivity, and whether automated deck builders over- or under-shoot resource counts. Diagnosis only; nothing here should seed the AI's training.

Source tags: **[read]** = full text; **[fetched-summary]** = fetched, but only a model-written summary was returned (not full text); **[abstract]** = abstract only; **[snippet]** = search-result snippet only (includes search-engine summaries). Arithmetic marked "(mine)" is mine, not sourced.

Headline: I found a usable first-principles formula for lands (MTG, from Karsten), but only as a secondary-reported snippet. I found no equivalent for Pokemon Energy, no measured win-rate curve for resource counts, and no study showing an automated deck optimizer systematically over- or under-shooting resource counts.

## 1. First-principles / regression for resource counts by cost

### Takeaway
The best-known MTG model is a linear regression of land count on average mana value, with a negative adjustment for cheap card draw and ramp. It is reported in a Karsten ChannelFireball update, but I could not open the article (HTTP 404) and rely on search-summary text corroborated by one secondary site. For Pokemon Energy I found no equivalent model.

### Cited Findings
- Karsten's updated 60-card formula: about 19.59 + 1.90 × average mana value; subtract about 0.28 per cheap card-draw or mana-ramp spell; add about 0.27 with a companion. Average mana value is over nonland cards. 99-card version: about 31.42 + 3.13 × average mana value, minus 0.28 per cheap draw/ramp. Attributed to the ChannelFireball updated analysis — [snippet; ChannelFireball page returned 404 on fetch](https://strategy.channelfireball.com/home/how-many-lands-do-you-need-in-your-deck-an-updated-analysis). The 60-card coefficients also appear on a third-party tool site — [snippet](https://scrollvault.net/guides/how-many-lands.html); the site's 99-card figure differs from the ChannelFireball snippet, so the sources do not fully agree.
- Karsten's 2017 land-drop article (linked as a PDF on a Danish site) is the likely primary for hypergeometric land-count thresholds. The PDF returned only compressed binary, so I could not read it — [not read](https://www.orkerhulen.dk/onewebmedia/How%20Many%20Lands%20Do%20You%20Need%20to%20Consistently%20Hit%20Your%20Land%20Drops.pdf).
- A Draftsim article gives hypergeometric land-count examples for 60-card decks (26 lands for four lands by turn 4 among 11 cards, about 80%; 20 lands for a 2-drop curve, above 80%). It attributes "12 to 13 sources per color" to Karsten as secondhand advice, and its own numbers are the author's unsourced calculations — [fetched-summary](https://draftsim.com/mtg-how-many-lands/). A reader comment flags that the turn-4 draw count appears to assume being on the play; the article does not state this.
- SCG "The Seventeen Land Myth" (Neeman, 2012): land count is a trade-off between screw and flood. Fewer lands for cheap spells and cantrips; more for expensive spells, card draw and mana sinks. Gives a qualitative rule of thumb rather than a model; explicitly cites no study — [fetched-summary](https://articles.starcitygames.com/articles/the-seventeen-land-myth/).
- SCG "All About Land Counts": qualitative. Limited default 17; Constructed about 20–21 (aggro), 24–25 (midrange), 27 (control). Cheap cantrips lower the count, "draw two" effects raise it; expensive cards push toward more lands. Gives no regression or table — [fetched-summary](https://articles.starcitygames.com/articles/all-about-land-counts/).
- Pokemon TCG Energy: a generic guide says about 10 Energy for decks averaging 1.5–1.8 Energy per attack with moderate draw, and more than 13 usually means dead draws late — [snippet](https://delightfultcg.com/blogs/articles/how-many-energy-cards-should-be-in-a-pokemon-deck). Other guides give ratio splits (20/20/20; 15 Pokemon, 12 Energy, 33 Trainer) as opinion, with no derivation — [snippet](https://twinfinite.net/guides/how-many-cards-are-in-a-pokemon-deck-pokemon-tcg-deck-size/). The Delightful TCG guide says acceleration decks need separate math but gives none.

### Inferences
- (mine) The Karsten-style model depends on mana value of nonland cards only. A Pokemon analogue would use attack Energy cost (and retreat cost, which has no MTG analogue) plus Energy-acceleration effects. Retreat cost matters here and could push Energy counts up independently of attack costs.
- (mine) Hypergeometric arithmetic for a 60-card deck: expected Energy seen in the opening 7 cards is 7·N/60, so 2.1 at N=18 and 2.7 at N=23. Five extra Energy (18 to 23) raise the expected Energy in the opening 7 by about 0.6, i.e. about one extra Energy per 1.7 opening hands.

### Gaps
- No Pokemon TCG Energy regression, hypergeometric analysis or peer-reviewed study found.
- The Karsten formula is not read in full; its coefficients come from one search summary and one secondary site.
- The 2017 Karsten PDF was not readable in this run.

## 2. Draw and search cards in resource models

### Takeaway
Both sources I read agree on the direction: cheap draw and ramp reduce the resource count, expensive draw raises it. Only the Karsten snippet gives a size (−0.28 per cheap draw/ramp card).

### Cited Findings
- Cheap draw/ramp subtracts about 0.28 lands each in Karsten's update (see §1; snippet).
- Cantrips reduce land counts; expensive card draw (e.g., Amass the Components in the Neeman article) favors more lands — [fetched-summary](https://articles.starcitygames.com/articles/the-seventeen-land-myth/).
- "Draw two" effects push counts up — [fetched-summary](https://articles.starcitygames.com/articles/all-about-land-counts/).
- Pokemon: no source I found quantifies draw or search effects on Energy counts.

### Inferences
- (mine) In Pokemon, the draw effect on Energy is likely different: search cards that fetch Energy directly would substitute for Energy in the deck, so they would lower the count more than generic draw. This is a testable prediction, not a finding.

### Gaps
- No quantitative model for draw/search vs Energy or land counts in Pokemon.

## 3. Win-rate flatness near the optimum

### Takeaway
I found no measured win-rate curve for resource counts in simulation or play. The best available signal is noisy, observational 16-vs-17-land data from 17Lands analyses, and it is confounded by player selection.

### Cited Findings
- A 17Lands-data analysis of one archetype found 16-land decks about 1.2 points higher win rate than 17-land decks; the author notes strong players may be the ones choosing non-17 counts, which biases the comparison — [snippet](https://jackjosephwright.github.io/mtg_16_17_land_website) (search result only; the page was not read, and the snippet's exact source page is unconfirmed; Last Train analysis).
- An r/lrcast October 2024 post reports a weighted-sampling method on the full sample with "basically the exact same results"; 16 lands about 0.3 points better — [snippet](https://libreddit.winscloud.net/r/lrcast/comments/1fye8ow/16_is_the_new_17_mathematical_analysis_of_17lands).
- A later r/lrcast post charts win rate by land count and average mana value across millions of games — [snippet](https://axebps-redlib.hf.space/r/lrcast/comments/1j99mgt/a_nice_chart_for_the_16_land_crew).
- These are on the order of 0–1 point differences per land-count change, with selection effects. I did not open the posts.

### Inferences
- (mine) If 1–4 extra or missing resource cards move win rate by only about a point, the optimum is flat and a bias of a few cards is hard to detect without large samples. Measured effects of this size need many games to separate from noise.

### Gaps
- No simulation or controlled-play study of win rate vs resource count (±1–4 cards) found.
- The 17Lands analyses could not be checked against the raw data.

## 4. Do automated or AI deck optimizers over- or under-shoot resource counts?

### Takeaway
I found no study reporting that optimizers systematically over- or under-shoot resource counts, or under-use card draw, relative to human decks. The closest work covers evolutionary deck search in Hearthstone, and its abstracts don't discuss resource counts.

### Cited Findings
- Hearthstone evolutionary deck search (Polito, 2018): search over the deck space for playtesting; a heuristic mutation operator was added because the larger space slowed search — [abstract/snippet](https://iris.polito.it/bitstream/11583/2706329/1/2018-kbsys.pdf).
- "Evolving the Hearthstone Meta" (arXiv 1907.01623): evolves card attributes so deck win rates approach 50%. It is about balance, not resource counts — [snippet](https://arxiv.org/abs/1907.01623v1).
- Legends of Code and Magic arena drafting with active-gene evolution (arXiv 2001.01326): the fitness is noisy and estimated by simulation. The abstract does not describe the opponent model, the genotype, or any resource-card bias — [abstract](https://arxiv.org/abs/2001.01326).
- DeckFix (2026 student project, Pokemon TCG): constrained optimisation over decks using Limitless TCG tournament data. Nothing about Energy counts is reported in the snippet — [snippet](https://onshow.iadt.ie/sites/default/files/2026-05/Major%20Project%20-%20Report.pdf).
- deckgym-core (Pokemon TCG Pocket): open-source Rust simulator for large matchup runs. No bias analysis is reported — [snippet](https://github.com/bcollazo/deckgym-core).

### Inferences
- None of the above supports or refutes "optimizers overshoot Energy". The lack of evidence is itself a finding for the report.

### Gaps
- No paper found that compares optimizer resource counts with human decks.
- The explanation "weak simulated players undervalue complex cards" is not sourced here.

## 5. Does the optimum depend on skill or game length?

### Takeaway
Sources on this are sparse and mostly qualitative. Sources suggest longer games and expensive threats raise the resource need, but I found no measured skill dependence.

### Cited Findings
- Neeman (SCG 2012): decks with many expensive or mana-sink cards need more lands; cheap-curve decks need fewer — [fetched-summary](https://articles.starcitygames.com/articles/the-seventeen-land-myth/).
- The Karsten-style regression ties the count to curve cost, so it is a proxy for how much mana the deck spends per game (see §1; snippet).
- Skill: the 17Lands analyses suggest strong players select different counts, which biases win-rate comparisons (see §3; snippet).

### Inferences
- (mine) Game length enters through how many turns of resource demand a deck must meet, so the optimal count should rise with length. Skill could move the optimum by changing which cards are played, not the count directly.

### Gaps
- No measured dependence on skill or game length found.

## Testable implications for the diagnosis

These are predictions for the diagnosis, not training changes.

(i) Does "the count follows the body" have outside support?
- Predicts: across the human decklists, Energy count rises with average Energy cost of attackers, controlling for draw/search count. The MTG analogue has a slope of about 1.9 per unit of average mana value; the Pokemon slope is unknown and should be fitted from the human lists, not borrowed.
- Predicts: decks with more Energy-acceleration or Energy-search cards carry fewer basic Energy.
- Would not be supported: human Energy counts flat across attacker cost once draw/search is controlled for.

(ii) How to tell a body-driven Energy count from a judge's bias toward Energy?
- Body-driven: the excess over human counts grows with attacker cost within a deck. Bias: the excess is roughly constant across cost bins.
- Test: bin AI decks by average attack Energy cost. Compare Energy-minus-human-count by bin. A flat excess suggests a judge or intercept bias; a rising excess suggests a body effect.
- Test: hold the attacker set fixed and vary only Energy count. If the judge still prefers more Energy at fixed bodies, the bias is in the judge.

(iii) What result would refute the body reading?
- The AI's excess stays positive after controlling for attack cost and acceleration, or the excess is the same for low-cost and high-cost decks.
- Holding bodies fixed and varying Energy count moves the judge's score in the same direction at every body cost.
- Human decks with the same attack costs run about 18 Energy, which the body model would not predict given the same costs.

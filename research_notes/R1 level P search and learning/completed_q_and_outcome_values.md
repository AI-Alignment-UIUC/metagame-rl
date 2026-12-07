# Completed Q-values in Gumbel MuZero, outcome-class value heads, and non-zero-sum search

Labels: [read in full] = source text read directly; [partly read] = fetched summary or partial text; [snippet] = search snippet only; [my arithmetic / inference] = derived here.

## Key question 1: Gumbel MuZero completed Q and policy target (mctx source)

Source files: https://raw.githubusercontent.com/google-deepmind/mctx/main/mctx/_src/qtransforms.py, policies.py, seq_halving.py. All three were downloaded with curl and the relevant functions printed [read in full for qtransform_completed_by_mix_value, _rescale_qvalues, _complete_qvalues, _compute_mixed_value, gumbel_muzero_policy, seq_halving.py]. action_selection.py (which builds the root considered set and `gumbel_muzero_root_action_selection`) was NOT read.

### Takeaway
The target is softmax(prior_logits + completed_Q), where completed_Q is the rescaled, scaled Q with unvisited actions filled by a mixed value v_mix. An action with prior 1e-4 gets a non-trivial target only if it is actually visited at the root; an unvisited one keeps about its prior.

### Cited Findings
- Defaults of `qtransform_completed_by_mix_value`: `value_scale=0.1`, `maxvisit_init=50.0`, `rescale_values=True`, `use_mixed_value=True`, `epsilon=1e-8` [read in full, qtransforms.py lines 88-96].
- Scaling, from the docstring: "`(maxvisit_init + max(visit_counts)) * value_scale * qvalues`" [read in full, docstring].
- Code: `visit_scale = maxvisit_init + maxvisit`, return `visit_scale * value_scale * completed_qvalues` with `maxvisit = max(visit_counts)` [read in full].
- Rescaling: `(qvalues - min_value) / max(max_value - min_value, epsilon)`, applied over all actions (visited plus imputed), so the scaled values lie in [0,1] before the multiplier [read in full, `_rescale_qvalues`].
- Completion of unvisited actions: `jnp.where(visit_counts > 0, qvalues, value)`, so unvisited actions get `value` (the mixed value) [read in full, `_complete_qvalues`].
- Mixed value: `value = (raw_value + sum_N * weighted_q) / (sum_N + 1)`, where `sum_N = sum(visit_counts)`, and `weighted_q = sum over visited a of [p_a * q_a / sum_{b visited} p_b]`, with p = softmax(prior logits) [read in full, `_compute_mixed_value`]. The docstring cites "Appendix D of 'Policy improvement by planning with Gumbel'" [read in full, docstring; appendix itself NOT read].
- Root action choice: `to_argmax = score_considered(considered_visit, gumbel, root.prior_logits, completed_qvalues, visit_counts)`, with `considered_visit = max visit count`, and `score_considered` returning `max(-1e9, gumbel + logits + normalized_qvalues)` masked to actions whose visit count equals considered_visit [read in full, policies.py and seq_halving.py].
- Policy target: `completed_search_logits = mask(root.prior_logits + completed_qvalues)`; `action_weights = jax.nn.softmax(completed_search_logits)`. This is the target. [read in full, gumbel_muzero_policy, lines ~225-232]. The docstring says `max_num_considered_actions` default is 16, and "a smaller number of actions will be expanded if the number of valid actions is smaller" [read in full].
- Gumbel noise is used only for selection (action), not in action_weights; `gumbel_scale` default 1.0 [read in full].
- Sequential halving sequence (`get_sequence_of_considered_visits`): `log2max = ceil(log2(m))`; each halving round uses `num_extra_visits = max(1, int(S / (log2max * num_considered)))`, appends `visits[:num_considered]` that many times, then `num_considered = max(2, num_considered // 2)`; truncated to S entries [read in full, seq_halving.py].

### Inferences / my arithmetic

1. Sigma transform. The code has no separate sigma function: `completed_qvalues` already includes `(maxvisit_init + max N) * value_scale` times the rescaled Q. Target = softmax(logit_prior + that). [my inference from code]

2. Worked example (my arithmetic, not from any source). Assumptions:
   - 10 legal actions. A has prior 1e-4; the other 9 have prior 0.1111 each (sum ~1).
   - Visits: A = 2, B (a prior 0.1111 action, the most visited) = 2, other 8 unvisited. So max N = 2 and sum N = 4.
   - Raw Q: A = 0.7, B = 0.5. Raw value = 0.5.
   - Prior logit gap: log(0.1111) - log(1e-4) = 7.01 in favour of the others.
   
   Steps:
   - Mixed value: sum_probs = 1e-4 + 0.1111 = 0.1112; weighted_q = (1e-4*0.7 + 0.1111*0.5)/0.1112 = 0.5002; v_mix = (0.5 + 4*0.5002)/5 = 0.5002.
   - Completed Q: A = 0.7, B = 0.5, 8 unvisited = 0.5002. Min 0.5, max 0.7.
   - Rescaled: A = 1.0, B = 0.0, unvisited = 0.01.
   - value_scale = 0.1: factor = (50 + 2) * 0.1 = 5.2.
     - Logit A: -9.210 + 5.2*1.0 = -4.010, exp = 0.01813
     - Logit each unvisited: -2.197 + 5.2*0.01 = -2.145, exp = 0.11707, times 8 = 0.93656
     - Logit B: -2.197, exp = 0.11111
     - Sum = 1.0658
     - **Target P(A) = 0.01813 / 1.0658 = 0.0170 (about 1.7%)**, which is about 170 times its prior 1e-4.
   - value_scale = 1.0: factor = 52. Logit A = -9.210 + 52 = 42.79; others at most -1.68. **Target P(A) is about 1.0 (the target is essentially one-hot on A).**
   - Counter-case (A never visited, otherwise the same): A's completed value is v_mix, rescaled 0.01. P(A) = 1e-4 * exp(5.2*0.01) / 1.048 = about 1.0e-4. So an unvisited action keeps roughly its prior. Visiting it is what matters.

3. Does a 1e-4 action get a meaningful target when every legal action is considered? Only if sequential halving actually visits it. The first round of the sequence visits each of the m considered actions once (sequence starts with `visits[:m]`). So if m >= number of legal actions and the simulation budget S >= m, every legal action gets at least one visit, and then its completed value is its real Q (so it is not stuck at the prior). [my inference: the mapping from the considered list to action indices is in action_selection.py, which I did not read, so this is unverified.] Caveat: with S < m only the first S of the considered list are visited.

4. Sequential halving budget, computed from the code's formula (my arithmetic): for m = 10, S = 50: L = ceil(log2 10) = 4; rounds use n = 10, 5, 2, 2, ... with extras 1, 2, 6, 6, ... Entries: 10 + 10 + 12 + 12 = 44, then a further 12 truncated to 50. So every considered action gets at least one visit by S = m, and most of the budget goes to the last two survivors. The paper's own budget guidance was not read.

### Gaps
- Appendix D of the Gumbel paper (the source of v_mix) was not fetched. The docstring cites it, and I did not verify the paper text.
- The root-considered-set construction (top-m by gumbel + logits) is in action_selection.py, not read.
- The Gumbel paper's sample-complexity statement for S versus m was not read.
- mctx's handling of sign flips across player perspectives in a two-player tree was not read. (See question 3.)

## Key question 2: outcome-class value heads

### Takeaway
Leela Chess Zero predicts W/D/L probabilities (summing to 1000 permille) and derives its scalar from them. KataGo predicts win and no-result probabilities plus score, and maximises a utility that combines a win term and a score term. Both avoid a single scalar win probability. The reason given by lc0 is that a single probability cannot represent draws, and a draw-score assumption of 1/2 was built into the old scale.

### Cited Findings
- lc0 WDL head: "are capable of predicting win, draw, and loss probabilities separately." UCI output `wdl` as integer permille that "always add up to 1000." [partly read] — https://lczero.org/blog/2020/04/wdl-head/
- lc0 WDL motivation: the old assumption was that a draw has "1/2 of winning probability", which makes the evaluation an expected score; "nothing stops us from predicting all three possible outcomes separately," which is why the WDL head was added [partly read] — same URL.
- lc0 contempt (v0.30.0): an Elo-based WDL transformation of the value output, aimed at sharper play and avoiding draws; a single `--draw-score` parameter where 0 is standard and -1 is Armageddon scoring [snippet, search summary] — https://draft.lczero.org/blog/2023/07/the-lc0-v0.30.0-wdl-rescale/contempt-implementation (linked from search, not fetched).
- lc0 WDL draw-rate calibration: `WDLDrawRateReference` must match the network's natural draw rate; `WDLCalibrationElo` sets the draw rate [snippet] — same search results, not fetched.
- KataGo value head [partly read, ar5iv HTML, Appendix A.5]: the value head "predicts among the three possible game outcomes" (win, loss, no result); a separate fourth output is the final score difference (multiplied by 20); a fifth output estimates its uncertainty. Training target for the outcome: "a one-hot encoding of whether the game was won or lost by the current player" [partly read, Appendix B/4.1]. Source: https://ar5iv.labs.arxiv.org/html/1902.10565
- KataGo utility [partly read, same ar5iv page, Appendix F]: "KataGo puts nonzero utility on maximizing (a dynamic monotone function of) the score difference"; "The search proceeds with the aim to maximize the sum of u_win and u_score instead of only u_win." Formulas as read: u_win(x) = sign(x); u_score(x) = c_score * f((x - x0)/b) with f(x) = (2/pi) arctan(x); expected score utility estimated by integrating u_score against a Gaussian of the predicted score. [partly read; formulas reproduced from ar5iv notation, the arXiv PDF was unreadable as binary]
- KataGo's own methods doc (https://raw.githubusercontent.com/lightvector/KataGo/master/docs/KataGoMethods.md) was fetched but did not contain the outcome-head or utility formulas, only "auxiliary value targets" and an uncertainty estimate. So the formulas above come from the paper only.
- KataGo draw / no-result handling: no source read describes a contempt term in KataGo's utility. The search returned nothing confirming "noresult" handling in the utility [gap].

### Inferences
- A distribution over outcomes (lc0 W/D/L; KataGo win/loss/no-result) lets the value head represent draws without the 1/2 assumption, and lets a contempt rule re-weight draws by a chosen draw score rather than rewriting a scalar. [my inference from the lc0 blog's stated motivation]
- For the designer's game, a head giving P(win), P(draw), P(loss) at time limit is a natural fit only if the terminal payoffs are fixed per outcome (here: win +1, loss -1, time-ahead +1/3 vs -1, tie -1/3 each). The head then needs to predict a time-limit class too. [my inference]

### Gaps
- No source read states how lc0 derives its scalar Q from W/D/L (the blog does not; the search said "not defined in the article").
- KataGo's no-result utility and contempt details were not found.

## Key question 3: non-zero-sum two-player search and multiplayer MCTS

### Takeaway
The standard construction for multiplayer (and non-zero-sum) search is to store a value vector with one entry per player at each node, and have each player maximise its own entry (max^n). Petosa and Balch 2019 is the AlphaZero-style version of this. The zero-sum flip "value for the opponent = minus value" is valid only when the payoffs sum to zero; the designer's time-limit payoffs do not (see below).

### Cited Findings
- Sturtevant (2008), "An Analysis of UCT in Multi-Player Games," ICGA Journal 31(4): 195-208. The claim seen in search snippets is that UCT computes a (possibly mixed) equilibrium while maxn computes a pure-strategy equilibrium; maxn is the standard multiplayer baseline [snippet, search summary] — https://content.iospress.com/articles/icga-journal/icg31402 (not fetched; full text not read).
- Petosa and Balch, "Multiplayer AlphaZero," arXiv:1910.13012: abstract only read [partly read]. "we suggest novel modifications of the AlphaZero algorithm to support multiplayer environments"; reported to outperform a competing MCTS approach on two simple 3-player games. The per-node value-vector and per-player selection details were NOT confirmed from the abstract. https://arxiv.org/abs/1910.13012
- Luckhardt and Irani (1986) max^n: NOT searched in this session; citation is from the brief, not verified.

### Inferences / my knowledge (not read in this session)
- Standard max^n construction [my knowledge, not verified against source]: each node stores a vector (v_1, ..., v_n) of per-player values; the player to move at a node picks the child maximising its own component; backup propagates the full vector from the chosen child. With n = 2 and a zero-sum payoff, this reduces to negamax.
- Your payoffs break the zero-sum flip: at time, the ahead player gets +1/3 and the other -1, so the sum is 1/3 - 1 = -2/3; a tie at time gives -1/3 - 1/3 = -2/3 [my arithmetic]. So "v_opp = -v_me" is wrong at time-limit leaves, which matches your observation. Fix: store a value per player at each leaf and back up per-player values (max^n style, or a head predicting the payoff for both players), not a single signed value.
- Draw penalties for both sides (football-style 3/1/0): no source read in this session; I did not search for it. Chess-engine contempt (lc0 above) shifts the draw score for one side in the scalar, which is a related but different mechanism. [gap]

### Gaps
- Sturtevant 2008 full text, Petosa & Balch full text (the per-node value vector and backup rule), and Luckhardt & Irani 1986 were not read.
- No source checked for a draw-penalised general-sum two-player search.

## Recommendation for the designer (my inference, short)
1. Q1: The 1e-4 action gets a real target only after a visit. Use m >= legal count (or large enough) and S >= m, and check the visit counts in the root summary. Otherwise its target stays near its prior.
2. Q1: value_scale 0.1 gives a soft target (P(A) 1.7% in the example); value_scale 1.0 makes the target nearly one-hot, so pick the scale by reading the visit histogram of the policy target.
3. Q3: store a per-player value vector at each node and leaf (payoffs for both players), back up the vector, and let each player maximise its component. Do not use the sign flip at time-limit leaves.
4. Verify against the mctx source and the paper appendix before implementing; I did not read action_selection.py or Gumbel Appendix D.

## Not done (budget)
Read within 15 tool calls: 12 (ToolSearch and Write/Bash to create the directory excluded from the research count). Not fetched: Gumbel paper appendix, action_selection.py, Petosa full text, Sturtevant full text, Luckhardt & Irani, football-style draw penalties, the lc0 WDL-to-Q formula, the KataGo arXiv PDF body (unreadable), lc0 v0.30 contempt page.

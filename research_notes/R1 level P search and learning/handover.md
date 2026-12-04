# Handover: round R1, level P (2026-11-29, 19:08-19:20 CT)

**Question.** For a two-player hidden-information card game with a perfect simulator, a 4M-parameter network and
10^5-10^6 games: which mix of search and learning gives the strongest play per game?

**Where things are**

- Report: `reports/R1 level P search and learning.md` (5 reader notes in this folder; Haiku readers, Sonnet writer).
- Design: `notes/design.md` §P, sent to the auditor at the end of the round. Nothing is built.
- Plan rows added: P6 (target validity, evaluation only), P7 (target form), P8 (play the searched move). P2 stays as
  written; the design predicts its null band on zeroed moves.

**What the round found**

1. Published evidence favours a shallow root with soft targets at small budgets (Gumbel roots learn 9x9 Go with 2
   simulations), all on perfect-information board games. Nothing measures these choices in a card game.
2. A Gumbel root revives a zeroed move only if it visits it: visited, a move at prior 0.0001 gets about 1.7% at the
   default scale; unvisited it keeps its prior (mctx source, read; the example is the reader's arithmetic).
3. Learned card-game agents (Legends of Code and Magic, Hearthstone) use single actions with an end-turn action and no
   search, at compute far above ours. Whole-turn search has one abstract-only comparison.
4. Public-belief search is out of reach; determinization counts are unmeasured at small budgets.
5. Outcome-class value heads are standard where a draw is not half a win (Lc0, KataGo).
6. From the project's own code (not the literature): C49's soft target pushes a zeroed move's logit in proportion to
   its probability, like the policy gradient, so a full-width root alone should not revive it; and C49's probes are
   searched after the games, so the games always played the raw policy's move.

**Thin or missing** (do not cite as settled): no ablation of distilling a biased leaf value; no count-against-strength
curve for determinizations; Justesen's whole-turn numbers; MPO / V-MPO; the Gumbel paper's Appendix D; afterstates.
Most sources were read through a fetch tool's extract, not verbatim.

**Open for the next reader**

- The auditor's verdict on §P and on rows P6-P8.
- V4's result decides which leaf P6 uses; P0's result decides whether the "zeroed moves" diagnosis holds on C49-sd.
- R2 (level D) may start at 22:08 CT at the earliest (one round every 3 hours). Its topic takes the auditor's call
  in A211: is the deck level blocked by reach across card content, not by noise (block moves, content proposals,
  valleys), alongside the charter's R2 list. D0's bands are in the plan.
- R3 (transfer) after that; T1 and T2 wait for it.

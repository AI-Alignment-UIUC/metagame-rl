# Handover: round R2, level D (2026-11-30, 12:08-12:15 CT)

**Question.** Three level-D questions the rows raised: how to move a deck's body (cards worthless alone, valuable
together by the rules), how many games a population of 8-12 decks needs per matchup and which solution concept to
run on a noisy matrix, and how a deck's resource count follows its costs (the lead that the Energy count follows the
body, design §D).

**Where things are**

- Report: `reports/R2 body moves and noisy populations.md` (3 Haiku readers, a Sonnet writer; the notes are in this
  folder). Usage before the round: 56% of the week at 12:07 CT (line about 64%); no 5-hour figure.
- Design: `notes/design.md` §D, new subsection D.10. Nothing is built.
- Row added: D8 (priority 1): each body's best basic-Energy count against its own, the 8 primary lists and their 8
  nearest loop decks, greedy, levels -4 to +4, with the lists' Energy fitted against attack costs as a diagnosis.

**What the round found**

1. No source tests linkage learning, group moves or population equilibria under a per-game noise like ours.
2. Linkage learners save 3-8 times on compact-block benchmarks and lose about 20 times on non-compact ones (partly
   read); dependency-closure moves are shown to keep configurations valid, not to cross valleys.
3. A matchup needs about 945 games for ±3 points (arithmetic, checked); a 10-seat population about 42,500 greedy
   games, minutes under greedy. Adaptive allocation and alpha-Rank with bootstrap checks are the best-motivated
   choices (Rowland et al., read at section level; the rest abstracts and snippets).
4. Karsten's Magic land regression (snippet) is the only resource model; nothing for Pokémon Energy; no study of
   builders over- or under-shooting resources.

**Thin or missing:** most sources were snippets or abstracts; the Tuyls bound, PSRO under noise, and any Pokémon-TCG
search were not read.

**Open for the next reader**

- The auditor's verdict on D8 and on §D.10.
- After D7 and D8 read: a row for rule-derived block moves (one paired test: block price against the sum of its
  cards' single prices), if D8 reads R-body and D7 shows single cycles climb.
- The seats stage (a population of 8-12) waits for one seat to pass D7.

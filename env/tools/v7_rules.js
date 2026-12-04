// Plan row V7's rule check (Evan's requests row 141: the game is untimed and ends by Prizes, knockout or deck-out).
// In untimed games between two of the lists, with random legal moves, one player's deck is emptied once the first game
// turn has begun; the game must then end with that player losing, ending 'deck-out', and the two rewards (deck-out
// wins paid 1, no round rule) must sum to zero. Also plays untimed games with no change, printing how each ended.
// Evaluation only; changes nothing.
//
//   node env/tools/v7_rules.js runs/D8/spec.json
'use strict';
const fs = require('fs');
const { Game } = require('../game.js');
const { Rng } = require('../rng.js');

const spec = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
const A = spec.bodies[0].cards, B = spec.bodies[1].cards;
let fails = 0;

// Play to the end with random legal moves; drain (1 or 2) empties that player's deck at the first decision of game turn 1.
function play(seed, drain) {
  const g = new Game(A, B, 7700 + seed);          // untimed: maxTurns 0, roundTurns 0
  const rng = new Rng(seed);
  let emptied = false;
  while (!g.done) {
    if (drain && !emptied && g.state.turn >= 1) {
      g.state.players.find(p => p.id === drain).deck.cards.splice(0);
      g.cached = null;                              // the next decision() reads the changed state
      emptied = true;
    }
    const d = g.decision();
    g.step(rng.u32() % d.options.length);
  }
  return { g, emptied };
}

for (const drain of [1, 2]) {
  for (const seed of [1, 2, 3]) {
    const { g, emptied } = play(seed, drain);
    const other = drain === 1 ? 2 : 1;
    const sum = g.reward(1) + g.reward(2);
    const ok = emptied && g.winner === other && g.ending === 'deck-out' && g.reward(drain) === -1 && sum === 0 && g.error === null;
    if (!ok) fails++;
    console.log(`deck emptied for player ${drain}, seed ${seed}: winner ${g.winner}, ending ${g.ending}, rewards ${g.reward(1)} ${g.reward(2)} ` +
                `(sum ${sum}), turns ${g.state.turn}, steps ${g.steps}, error ${g.error ? g.error.message || g.error : 'none'}: ${ok ? 'ok' : 'FAILED'}`);
  }
}
for (const seed of [11, 12, 13]) {
  const { g } = play(seed, 0);
  const cut = g.winner === -1 && g.error === null;
  const sum = g.reward(1) + g.reward(2);
  if (g.error !== null || sum !== 0) fails++;
  console.log(`unchanged, seed ${seed}: winner ${g.winner}, ending ${g.ending}, rewards sum ${sum}, turns ${g.state.turn}, steps ${g.steps}` +
              `${cut ? ' (cut at the engine step limit)' : ''}, error ${g.error ? g.error.message || g.error : 'none'}`);
}
console.log(fails ? `V7 rule check: FAILED (${fails})` : 'V7 rule check: passed');
process.exit(fails ? 1 : 0);

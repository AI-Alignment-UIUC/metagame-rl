'use strict';
// Plan row D2 (A214): the setup of stored games, replayed from their seeds with no network. A game's setup draws only on
// its own Rng (env/game.js autoAnswer: the shuffles, then the coin flip), and an answer to a setup prompt draws none, so
// the replayed shuffles are the played game's. For each job the base seat's 60 cards in their final setup order: the hand
// (the top 7 of the last shuffle, plus any mulligan draws, which also come off the top) and then the deck top down, read
// at the last decision before the Prizes are dealt. The first `keep` names are written, one JSON array per job.
//   node env/tools/redeal.js jobs.json out.json [keep] [--check]
// jobs.json: { "decks": [[names...], ...], "jobs": [[deckA index, deckB index, seed, base seat], ...] }
// --check: plays on to the Prizes and confirms each seat's six Prizes are the next six cards of that order.
const fs = require('fs');
const path = require('path');
const { Game } = require(path.join(__dirname, '..', 'game.js'));

function choose(g, d) {                              // any legal answer: none of them draws on the Rng
  const keys = d.options.map(o => o.key);
  const picks = g.picks ? g.picks.length : 0;
  let i = keys.findIndex(k => k.startsWith('pick|'));
  if (i >= 0 && picks < 1) return i;
  i = keys.indexOf('done');
  if (i >= 0) return i;
  // the offer of extra cards after the other seat's mulligan is declined: accepting it every time let a deck whose rival
  // mulliganed for many rounds draw itself out before its Prizes were dealt (T1, 11-30); either answer leaves the
  // shuffles, and so the order read here, unchanged
  i = keys.indexOf('cancel');
  if (i >= 0) return i;
  return 0;
}

function replay(deckA, deckB, seed, seat, check) {
  const g = new Game(deckA, deckB, seed, {});
  const P = id => g.state.players.find(p => p.id === id);
  const snap = { 1: null, 2: null };
  for (let steps = 0; ; steps++) {
    for (const id of [1, 2]) {
      const p = P(id);
      if (!p.prizes.some(z => z.cards.length > 0)) snap[id] = { h: p.hand.cards.length, order: [...p.hand.cards, ...p.deck.cards].map(c => c.fullName) };
    }
    if ([1, 2].every(id => P(id).prizes.some(z => z.cards.length > 0))) break;
    if (g.error) throw g.error;
    const d = g.decision();
    if (!d) throw new Error('the game ended in setup');
    if (steps > 400) throw new Error('setup did not end');
    g.step(choose(g, d));
  }
  let ok = true;
  if (check) {
    for (const id of [1, 2]) {
      const s = snap[id], prizes = P(id).prizes.map(z => z.cards[0].fullName);
      if (s.order.length !== 60 || prizes.some((n, i) => n !== s.order[s.h + i])) ok = false;
    }
  }
  return { order: snap[seat].order, ok };
}

const [, , inPath, outPath, keepArg, flag] = process.argv;
const keep = Number(keepArg || 20);
const { decks, jobs } = JSON.parse(fs.readFileSync(inPath, 'utf8'));
const out = [];
let bad = 0;
for (const [a, b, seed, seat] of jobs) {
  const r = replay(decks[a], decks[b], seed, seat, flag === '--check');
  if (!r.ok) bad++;
  out.push(r.order.slice(0, keep));
}
fs.writeFileSync(outPath, JSON.stringify({ n: out.length, bad, check: flag === '--check', orders: out }));
console.log(`redeal: ${out.length} games, ${flag === '--check' ? bad + ' failed the Prize check' : 'no check'}`);

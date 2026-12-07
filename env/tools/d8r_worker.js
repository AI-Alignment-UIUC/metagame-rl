'use strict';
// Plan row D8r: the per-turn Trainer play counter of check 5 (env/p33_branch.js 'turns': per Trainer card base name, the seat's turns whose
// first asked main-phase decision has a play of the card legal, and of those the turns where it was played), for plain and searched games
// alike (the stock trainerPlay trace is plain-only). A log-only hook: it installs patches and then runs env/remote_worker.js unchanged
// (the pattern of env/tools/goldfish_worker.js). With $D8R_TRACE set, each real game (a search line's copy is marked at Game.prototype.clone
// and skipped) appends one JSON line to $D8R_TRACE-<pid>.jsonl when it ends: its seed and the counts of the seats whose deck name carries no
// Energy-level suffix (the base list: a variant deck is named "<list> +4 lists <opp> <deal>").
const fs = require('fs');
const path = require('path');
const ENV = path.join(__dirname, '..');
const { Runner } = require(path.join(ENV, 'runner.js'));
const { Game } = require(path.join(ENV, 'game.js'));
const { Env } = require(path.join(ENV, 'env.js'));

const OUT = process.env.D8R_TRACE ? `${process.env.D8R_TRACE}-${process.pid}.jsonl` : null;
const cardOf = key => (key.startsWith('trainer|') ? key.split('|')[1] : null);
const baseOf = name => name.replace(/ [A-Z0-9]{2,3}$/, '');
const isVariant = name => /[+-]\d+ (lists|d0) /.test(name || '');
const names = new WeakMap();                       // a deck's card list -> its name (Env.reset sees only the cards)

const origClone = Game.prototype.clone;
Game.prototype.clone = function (...a) { const g = origClone.apply(this, a); g._copy = true; g._d8 = undefined; return g; };

const origReset = Env.prototype.reset;
Env.prototype.reset = function (deckA, deckB, seed) {
  const t = origReset.apply(this, arguments);
  const base = { 1: !isVariant(names.get(deckA)), 2: !isVariant(names.get(deckB)) };
  this.game._d8 = { seed, base, open: {}, turns: {}, done: false };
  return t;
};

const close = (d, seat) => {
  const T = d.open[seat];
  if (!T) return;
  for (const n of T.start) { const x = d.turns[n] || (d.turns[n] = [0, 0]); x[0]++; if (T.played.has(n)) x[1]++; }
  delete d.open[seat];
};

const origStep = Env.prototype.step;
Env.prototype.step = function (actionId) {
  const g = this.game, d = g && !g._copy ? g._d8 : null;
  if (d && !d.done && this.current && d.base[this.current.playerId]) {
    const seat = this.current.playerId, opts = this.current.options, prompt = !!g.decision().prompt;
    let T = d.open[seat];
    if (T && T.turn !== g.state.turn) { close(d, seat); T = null; }
    if (!T && !prompt) {
      T = { turn: g.state.turn, start: new Set(this.current.legal.map(a => cardOf(opts[a].key)).filter(Boolean).map(baseOf)), played: new Set() };
      d.open[seat] = T;
    }
    const chosen = opts[actionId] ? cardOf(opts[actionId].key) : null;
    if (T && chosen) T.played.add(baseOf(chosen));
  }
  const t = origStep.apply(this, arguments);
  if (d && !d.done && t.done) {
    d.done = true;
    for (const seat of Object.keys(d.open)) close(d, seat);
    if (OUT) fs.appendFileSync(OUT, JSON.stringify({ seed: d.seed, turns: d.turns }) + '\n');
  }
  return t;
};

const origRun = Runner.prototype.run;
Runner.prototype.run = function (nextJob, agents, o) {
  const wrapped = (...a) => {
    const job = nextJob(...a);
    if (job && !job.fromGame) { names.set(job.deckA, job.deckName); names.set(job.deckB, job.deckBName); }
    return job;
  };
  return origRun.call(this, wrapped, agents, o);
};

require(path.join(ENV, 'remote_worker.js'));

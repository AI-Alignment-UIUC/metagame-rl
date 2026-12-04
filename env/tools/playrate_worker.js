'use strict';
// Plan row P3c (a diagnosis only): a log-only count of Trainer plays that sees greedy and searched games alike (the
// trainerPlay counter of env/remote_worker.js sees plain games only). It installs hooks and then runs
// env/remote_worker.js unchanged. For each real game (a search line's copy is marked at Game.prototype.clone and skipped),
// per seat and Trainer (full name): the own turns in which a play of it was legal at a main-phase decision, and those in
// which it was played. With $PLAYRATE_TRACE set, one JSON line per finished game goes to $PLAYRATE_TRACE-<pid>.jsonl:
// the seed, both deck names, the counts by seat. Nothing in any game changes.
const fs = require('fs');
const path = require('path');
const ENV = path.join(__dirname, '..');
const { Runner } = require(path.join(ENV, 'runner.js'));
const { Game } = require(path.join(ENV, 'game.js'));
const { Env } = require(path.join(ENV, 'env.js'));

const OUT = process.env.PLAYRATE_TRACE ? `${process.env.PLAYRATE_TRACE}-${process.pid}.jsonl` : null;
const names = new WeakMap();                       // a deck's card list -> its name (Env.reset sees only the cards)

const origClone = Game.prototype.clone;
Game.prototype.clone = function (...a) { const g = origClone.apply(this, a); g._copy = true; g._pr = undefined; return g; };

const origReset = Env.prototype.reset;
Env.prototype.reset = function (deckA, deckB, seed, o) {
  const t = origReset.apply(this, arguments);
  this.game._pr = { seed, names: [names.get(deckA) || null, names.get(deckB) || null], c: { 1: {}, 2: {} }, cur: { 1: null, 2: null } };
  return t;
};

const flush = (pr, seat) => {
  const T = pr.cur[seat];
  if (!T) return;
  for (const n of T.legal) { const x = pr.c[seat][n] = pr.c[seat][n] || [0, 0]; x[0]++; if (T.played.has(n)) x[1]++; }
  pr.cur[seat] = null;
};

const origStep = Env.prototype.step;
Env.prototype.step = function (a) {
  const g = this.game, pr = g && !g._copy ? g._pr : null;
  if (pr && !pr.done && this.current) {
    const d = g.decision();
    if (d && !d.prompt) {                            // a main-phase decision
      const seat = this.current.playerId, turn = g.state.turn, opts = this.current.options;
      let T = pr.cur[seat];
      if (!T || T.turn !== turn) { flush(pr, seat); T = pr.cur[seat] = { turn, legal: new Set(), played: new Set() }; }
      for (const i of this.current.legal) { const k = opts[i].key; if (k.startsWith('trainer|')) T.legal.add(k.split('|')[1]); }
      const o = opts[a];                             // a is an option index (the token encoder offers every option)
      if (o && o.key.startsWith('trainer|')) T.played.add(o.key.split('|')[1]);
    }
  }
  const t = origStep.apply(this, arguments);
  if (pr && !pr.done && t.done) {
    pr.done = true;
    flush(pr, 1);
    flush(pr, 2);
    if (OUT) fs.appendFileSync(OUT, JSON.stringify({ seed: pr.seed, names: pr.names, c: pr.c, ...(t.error ? { error: String(t.error.message || t.error) } : {}) }) + '\n');
  }
  return t;
};

const origRun = Runner.prototype.run;
Runner.prototype.run = function (nextJob, agents, o) {
  const wrapped = (...x) => {
    const job = nextJob(...x);
    if (job && !job.fromGame) { names.set(job.deckA, job.deckName); names.set(job.deckB, job.deckBName); }
    return job;
  };
  return origRun.call(this, wrapped, agents, o);
};

require(path.join(ENV, 'remote_worker.js'));

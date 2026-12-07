'use strict';
// Plan row P1, the control arm (A214): the goldfish bench's node worker. It installs log-only hooks and then runs
// env/remote_worker.js unchanged. A passive Goldfish (copied from notes/scripts-archive/audit/goldfish_agent.js, C115)
// plays the seat whose deck name starts with "goldfish:", in plain and in searched games (judgeSearch); the other seat is
// the pilot. With $GOLDFISH_TRACE set, each real game (a search line's copy is marked at Game.prototype.clone and skipped)
// appends one JSON line to $GOLDFISH_TRACE-<pid>.jsonl when it ends: its seed, both deck names, who played game turn 1,
// both seats' Prizes left after every game turn, the end, and the Goldfish's choices by kind. Nothing in any game
// changes (rl/goldfish_bench.py --check plays the same games with the trace on and off and compares them).
const fs = require('fs');
const path = require('path');
const ENV = path.join(__dirname, '..');
const { Runner } = require(path.join(ENV, 'runner.js'));
const { Game } = require(path.join(ENV, 'game.js'));
const { Env } = require(path.join(ENV, 'env.js'));

// C115's Goldfish: setup an Active and up to 5 benched Basics; each turn bench a Basic if offered, else pass. Never an
// Energy, Trainer, attack, retreat, evolution or ability. Prompts: the first pick while fewer than 6 are picked, then 'done',
// else the first option that is not 'cancel'. The counts go to the game's trace (an 'other' choice would be a fault).
class GoldfishAgent {
  constructor() { this.stats = {}; }               // the search runner sums its agents' stats (env/remote_worker.js)
  async act(batch) {
    return batch.map(b => {
      const game = b.env.game, options = b.env.current.options, d = game.decision();
      const keys = options.map(o => o.key);
      const acts = game._gf ? game._gf.acts : { basic: 0, pass: 0, prompt: 0, other: 0 };
      let idx;
      if (d && d.prompt) {
        acts.prompt++;
        const picks = game.picks ? game.picks.length : 0, done = keys.indexOf('done');
        const pick = keys.findIndex(k => k.startsWith('pick|'));
        if (pick >= 0 && picks < 6) idx = pick;
        else if (done >= 0) idx = done;
        else idx = keys.findIndex(k => k !== 'cancel');
        if (idx < 0) idx = 0;
      } else {
        idx = keys.findIndex(k => k.startsWith('basic|'));
        if (idx >= 0) acts.basic++;
        else { idx = keys.indexOf('pass'); if (idx >= 0) acts.pass++; else { idx = 0; acts.other++; } }
      }
      const j = b.legal.indexOf(idx) >= 0 ? idx : b.legal[0];   // b.legal holds option indices; keep the pick legal
      return { action: j, logp: 0, value: 0 };
    });
  }
}

const OUT = process.env.GOLDFISH_TRACE ? `${process.env.GOLDFISH_TRACE}-${process.pid}.jsonl` : null;
const names = new WeakMap();                       // a deck's card list -> its name (Env.reset sees only the cards)
const left = (g, id) => { const p = g.state.players.find(q => q.id === id); return p ? p.prizes.reduce((a, z) => a + z.cards.length, 0) : null; };
const turnOwner = g => (g.state.players[g.state.activePlayer] || {}).id || 0;

const origClone = Game.prototype.clone;
Game.prototype.clone = function (...a) { const g = origClone.apply(this, a); g._copy = true; g._gf = undefined; return g; };

const origReset = Env.prototype.reset;
Env.prototype.reset = function (deckA, deckB, seed, o) {
  const t = origReset.apply(this, arguments);
  this.game._gf = { seed, names: [names.get(deckA) || null, names.get(deckB) || null], first: 0, L: [], acts: { basic: 0, pass: 0, prompt: 0, other: 0 } };
  if (this.game.state.turn >= 1) this.game._gf.first = turnOwner(this.game);
  return t;
};

const origStep = Env.prototype.step;
Env.prototype.step = function (a) {
  const g = this.game, gf = g && !g._copy ? g._gf : null;
  const before = gf ? g.state.turn : 0;
  const t = origStep.apply(this, arguments);
  if (gf && !gf.done) {
    if (!gf.first && g.state.turn >= 1) gf.first = turnOwner(g);
    if (before >= 1 && g.state.turn > before) gf.L.push([before, left(g, 1), left(g, 2)]);
    if (t.done) {
      gf.done = true;
      if (OUT) fs.appendFileSync(OUT, JSON.stringify({ seed: gf.seed, names: gf.names, first: gf.first, L: gf.L, turn: g.state.turn,
        left: [left(g, 1), left(g, 2)], winner: g.winner, ending: g.ending, acts: gf.acts,
        ...(t.error ? { error: String(t.error.message || t.error) } : {}) }) + '\n');
    }
  }
  return t;
};

const origRun = Runner.prototype.run;
Runner.prototype.run = function (nextJob, agents, o) {
  if (!agents.goldfish) agents.goldfish = new GoldfishAgent();
  const wrapped = (...a) => {
    const job = nextJob(...a);
    if (job && !job.fromGame) {
      names.set(job.deckA, job.deckName);
      names.set(job.deckB, job.deckBName);
      for (const s of [1, 2]) if (String(s === 1 ? job.deckName : job.deckBName).startsWith('goldfish:')) job.seats = { ...job.seats, [s]: 'goldfish' };
    }
    return job;
  };
  return origRun.call(this, wrapped, agents, o);
};

require(path.join(ENV, 'remote_worker.js'));

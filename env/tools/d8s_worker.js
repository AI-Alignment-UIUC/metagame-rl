'use strict';
// Plan row D8s (the auditor's change 1): on horizon-2 search lines, both leaves of the same line. A log-only hook (the pattern of
// env/tools/d8r_worker.js, which it then loads, and through it env/remote_worker.js unchanged). With $D8S_LEAF set (a path stem) and
// $D8S_LEAF_N (root decisions to log, per worker process), every search line copied from one of the first N searched root decisions
// appends one JSON line to $D8S_LEAF-<pid>.jsonl once it has both values: { dec, d1, h1, h2 }, where
//   h1 = the value H1's leaf would take: the first pilot evaluation after the turn changed (turn - root turn >= 1), read for the
//        searcher as H1 does (own ? v : -v, v the value of the side to move): minus the opponent's value at the end of the searcher's turn;
//   h2 = H2's leaf: the first evaluation at turn - root turn >= 2, read the same way (the searcher's own value at its next decision);
//   d1 = turn - root turn at h1's evaluation (1 unless a lone-option decision was stepped without an evaluation).
// The lines' play, scores and the search's random stream are untouched: the clone patch only tags, the evaluate patch only reads.
const path = require('path');
const ENV = path.join(__dirname, '..');
const fs = require('fs');
const { Game } = require(path.join(ENV, 'game.js'));
const { PolicySearchAgent } = require(path.join(ENV, 'agents.js'));

const STEM = process.env.D8S_LEAF || null;
const LIMIT = Number(process.env.D8S_LEAF_N || 200);
const OUT = STEM ? `${STEM}-${process.pid}.jsonl` : null;
let nDec = 0;
const seq = new Map();                               // root decision id -> its order of first appearance (capped at LIMIT)

if (OUT) {
  const origClone = Game.prototype.clone;
  Game.prototype.clone = function (rng, viewer) {
    const g = origClone.apply(this, arguments);
    if (this._dec !== undefined && viewer !== undefined) {        // a search line's copy of a root decision (stamped in act below)
      if (!seq.has(this._dec) && seq.size < LIMIT) seq.set(this._dec, seq.size);
      if (seq.has(this._dec)) g._leaf = { dec: seq.get(this._dec), me: viewer, t0: this.state.turn, h1: null, d1: null, done: false };
    }
    return g;
  };

  const origAct = PolicySearchAgent.prototype.act;
  PolicySearchAgent.prototype.act = function (batch) {
    if (!this._d8sWrapped) {                          // wrap this agent's pilot.evaluate once
      this._d8sWrapped = true;
      const p = this.pilot, ev = p.evaluate;
      p.evaluate = function (items, k) {
        const r = ev.apply(this, arguments);
        return r.then(out => {
          items.forEach((it, i) => {
            const g = it.env && it.env.game, L = g && g._leaf;
            if (!L || L.done || !it.env.current) return;
            const d = g.state.turn - L.t0;
            if (d < 1) return;
            const v = (it.env.current.playerId === L.me ? 1 : -1) * out[i].value;
            if (L.h1 === null) { L.h1 = v; L.d1 = d; }
            if (d >= 2) {
              L.done = true;
              fs.appendFileSync(OUT, JSON.stringify({ dec: L.dec, d1: L.d1, h1: L.h1, h2: v }) + '\n');
            }
          });
          return out;
        });
      };
    }
    for (const b of batch) if (b.env && b.env.game && !b.env.game._copy) b.env.game._dec = ++nDec;   // one id per root decision
    return origAct.apply(this, arguments);
  };
}

require(path.join(__dirname, 'd8r_worker.js'));

// P26 (plan row P26, rl/p26_bench.py; opt-in through cmd.stateDump in env/remote_worker.js games(), off: nothing runs; evaluation
// only, it reads the encoded observation and changes nothing): dumps the pilot's encoded observation at main-phase decisions where
// a named Trainer's play is legal, so Python can swap that card's identity in the arrays and rerun the network.
// cmd.stateDump = { file, prob: { "<fullName>": p }, seed }: each such decision is written with probability p[name] (a hash of the
// game's seed, the decision's index among that game's eligible ones and `seed`, so a rerun picks the same ones) as one JSON line
// to `file` (one file a worker): { name, seed, seat, turn, action (the greedy pick), nTok, nCand, tokCard, tokKind, tokAux, glob,
// slots, cand as base64 of the encoder's typed arrays }.
'use strict';
const fs = require('fs');

const b64 = a => Buffer.from(a.buffer, a.byteOffset, a.byteLength).toString('base64');

// a number in [0, 1) from three integers
function unit(a, b, c) {
  let h = Math.imul(a ^ 0x9e3779b9, 0x85ebca6b) ^ Math.imul(b + 0x7f4a7c15, 0xc2b2ae35) ^ Math.imul(c + 0x165667b1, 0x27d4eb2f);
  h = Math.imul(h ^ (h >>> 15), 0x2c1b3c6d);
  h = Math.imul(h ^ (h >>> 12), 0x297a2d39);
  return ((h ^ (h >>> 15)) >>> 0) / 4294967296;
}

function stateDump(cmd) {
  const { file, prob, seed = 0 } = cmd.stateDump;
  const seen = new Map();                         // game seed -> eligible decisions so far
  const onDecision = (s, answer) => {
    const g = s.env.game;
    if (g.decision().prompt) return;
    const names = new Set(s.env.current.options.filter(o => o.key.startsWith('trainer|')).map(o => o.key.split('|')[1]));
    for (const name of names) {
      if (!(name in prob)) continue;
      const n = seen.get(s.job.seed + name) || 0;
      seen.set(s.job.seed + name, n + 1);
      if (unit(s.job.seed, n, seed + name.length * 7919 + name.charCodeAt(0)) >= prob[name]) continue;
      const o = s.t.obs;
      fs.appendFileSync(file, JSON.stringify({ name, seed: s.job.seed, seat: s.t.playerId, turn: g.state.turn, action: answer.action,
        nTok: o.nTok, nCand: o.nCand, tokCard: b64(o.tokCard), tokKind: b64(o.tokKind), tokAux: b64(o.tokAux), glob: b64(o.glob),
        slots: b64(o.slots), cand: b64(o.cand) }) + '\n');
    }
  };
  return { onDecision };
}

module.exports = { stateDump, unit };

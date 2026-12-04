'use strict';
// Plan row P7's readout (rl/mass_bench.py; evaluation only): a held-out buffer of decisions where one-turn full-width
// search with the seat leaf picks a move outside the policy's top 4: P3's root lines rebuilt with their states, since P3
// stored none. It registers the "massbuf" command (env/remote_worker.js's opt-in extension point) and then runs
// env/remote_worker.js unchanged. Phases 1 and 2 are env/tools/p6_worker.js's:
//  1. states: the jobs' games played greedily on both seats (the pilot's top 64 asked for, so the policy's order is
//     known); at a main-phase decision with two or more options, with probability probeP and at most maxProbes a game,
//     an exact copy;
//  2. search: one-turn full-width search with the seat leaf at each copy (env/agents.js PolicySearchAgent, k 64, dets
//     shared re-deals, keepLines);
//  3. kept: each copy whose searched-best move has rank 4 or more in the policy's order, with the arrays RemoteAgent
//     sends for its observation, its options, the best move, the policy's first choice, the best move's rank and design
//     P.3's t of the best move against the first choice (as p6_worker.js tOf).
const path = require('path');
const ENV = path.join(__dirname, '..');
const { Env } = require(path.join(ENV, 'env.js'));

function tOf(scores, a) {                          // env/tools/p6_worker.js tOf (design P.3's t of candidate a against candidate 0)
  const ref = scores[0];
  let ss = 0, df = 0, xa = null;
  for (let c = 1; c < scores.length; c++) {
    const x = [];
    for (let r = 0; r < ref.length; r++) if (scores[c][r] !== null && ref[r] !== null) x.push(scores[c][r] - ref[r]);
    if (!x.length) continue;
    const m = x.reduce((u, v) => u + v, 0) / x.length;
    ss += x.reduce((u, v) => u + (v - m) * (v - m), 0);
    df += x.length - 1;
    if (c === a) xa = x;
  }
  if (!xa || df < 4) return null;
  return (xa.reduce((u, v) => u + v, 0) / xa.length) / Math.max(Math.sqrt(ss / df) / Math.sqrt(xa.length), 0.01);
}

const arrays = o => ({ tokCard: Array.from(o.tokCard), tokKind: Array.from(o.tokKind), tokAux: Array.from(o.tokAux), glob: Array.from(o.glob),
                       slots: Array.from(o.slots), cand: Array.from(o.cand), nCand: o.nCand });

async function massbuf(cmd, X) {
  const { RemoteAgent, RemotePilot, Runner, tokens, PolicySearchAgent, Rng } = X;
  const t0 = Date.now();
  const rng = new Rng(cmd.seed >>> 0);
  const probeP = cmd.probeP ?? 0.05, maxProbes = cmd.maxProbes ?? 4;
  // 1. states
  const agents = { g: new RemoteAgent(0, 'tokens', true, 64) };
  let k = 0;
  const nextGame = () => {
    if (k >= cmd.jobs.length) return null;
    const job = cmd.jobs[k++];
    const [ia, ib] = job.iSeat === 1 ? [job.i, job.j] : [job.j, job.i];
    const [a, b] = [cmd.decks[ia], cmd.decks[ib]];
    return { deckA: a.cards, deckB: b.cards, deckName: a.name, deckBName: b.name, seed: job.seed, seats: { 1: 'g', 2: 'g' } };
  };
  const probes = [], perGame = new Map();
  const onDecision = (s, ans) => {
    if (s.t.legal.length < 2) return;
    const d = s.env.game.decision();
    if (d.prompt || (perGame.get(s.id) || 0) >= maxProbes || rng.float() >= probeP) return;
    let copy;
    try { copy = s.env.game.clone(new Rng(1)); } catch (e) { return; }
    perGame.set(s.id, (perGame.get(s.id) || 0) + 1);
    probes.push({ game: copy, decklists: s.env.decklists, show: s.env.showOpponentDecklist, player: s.t.playerId, turn: s.env.game.state.turn,
                  nOptions: d.options.length, first: ans.action, top: (ans.top || []).slice(0, 64), gameSeed: s.job.seed });
  };
  const runner = new Runner(tokens, { concurrency: cmd.concurrency || 64, roundTurns: cmd.roundTurns || 0 });
  const base = await runner.run(nextGame, agents, { onDecision });
  // 2. search, 3. kept
  const searcher = new PolicySearchAgent(new RemotePilot(0, 64), tokens, { k: 64, dets: cmd.dets || 4, maxSteps: cmd.maxSteps || 40,
    seed: (cmd.seed ^ 0x51ed270b) >>> 0, crn: true, keepLines: true, leaf: 'seat' });
  const kept = [];
  let searched = 0, moved = 0;
  for (let i = 0; i < probes.length; i += 32) {
    const part = probes.slice(i, i + 32);
    const items = part.map(p => {
      const env = new Env(tokens, { showOpponentDecklist: p.show, u8: true });
      env.game = p.game.clone(new Rng(1));
      env.decklists = p.decklists;
      const t = env.observe();
      return { obs: t.obs, legal: t.legal, env };
    });
    const res = await searcher.act(items);
    res.forEach((r, q) => {
      const p = part[q];
      if (!r.cands) return;
      searched++;
      const a = r.cands.indexOf(r.action);
      if (a <= 0) return;
      moved++;
      const rank = p.top.indexOf(r.action);
      if (rank >= 0 && rank < 4) return;
      kept.push({ gameSeed: p.gameSeed, player: p.player, turn: p.turn, nOptions: p.nOptions, best: r.action, first: p.first, rank,
                  t: (x => (x === null ? null : +x.toFixed(4)))(tOf(r.scores, a)), legal: items[q].legal, obs: arrays(items[q].obs) });
    });
  }
  return { ok: true, games: base.results.length, gameErrors: base.results.filter(r => r.error).length, probes: probes.length, searched, moved,
           kept: kept.length, seconds: (Date.now() - t0) / 1000, states: kept };
}

global.__workerCommands = Object.assign(global.__workerCommands || {}, { massbuf });
require(path.join(ENV, 'remote_worker.js'));

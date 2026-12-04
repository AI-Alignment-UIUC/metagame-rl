'use strict';
// Plan row P6 (design P.5 step 3; approved with changes, A214; evaluation only): do the search's confident choices win
// paired playouts to the end of the game? It registers the "p6" command (env/remote_worker.js's opt-in extension point)
// and then runs env/remote_worker.js unchanged. One command, three phases on the worker's share of the jobs:
//  1. states: the jobs' games played greedily on both seats (the pilot's top 64 asked for, so its top 4 is known); at a
//     main-phase decision with two or more options, with probability probeP and at most maxProbes a game, an exact copy;
//  2. search: one-turn full-width search with the seat leaf at each copy (env/agents.js PolicySearchAgent, k 64, dets
//     shared re-deals, keepLines); a copy is kept when the search's best move is not the policy's first choice and its t
//     against that choice (design P.3: the mean paired difference over one sd pooled across every candidate's
//     differences, at least 4 pooled degrees of freedom) is at least tMin. No card is named in the selection;
//  3. playouts: both moves (the search's best and the policy's first) played out to the end of the game by the greedy
//     pilot on `rollouts` re-deals shared by the two moves (what the deciding player cannot see re-dealt, as the search
//     does) and drawn on their own Rng, never the search's, so the same luck is not counted twice. A line's score is the
//     deciding player's game points under the round rule (+1 a win, +1/3 a win at time, -1/3 a draw, -1 a loss).
const path = require('path');
const ENV = path.join(__dirname, '..');
const { Env } = require(path.join(ENV, 'env.js'));

function tOf(scores, a) {                          // design P.3's t of candidate a against candidate 0 (rl/width_read.py t_of)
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

function points(r, player) {                       // the deciding player's game points: env/game.js reward(player) under the round rule
  const w = r.winner;
  if (w === -1) return 0;
  if (w === player) return r.ending === 'time' ? 1 / 3 : 1;
  if (w === 0) return -1 / 3;                      // every draw, at time or not (fixed before P6's run: a non-time draw scored 0)
  return -1;
}

async function p6(cmd, X) {
  const { RemoteAgent, RemotePilot, Runner, tokens, PolicySearchAgent, Rng } = X;
  const t0 = Date.now(), tm = {};
  const rng = new Rng(cmd.seed >>> 0), rngLines = new Rng((cmd.seed ^ 0x2b7e1516) >>> 0);
  const probeP = cmd.probeP ?? 0.05, maxProbes = cmd.maxProbes ?? 4, R = cmd.rollouts || 8, tMin = cmd.tMin ?? 2;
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
                  keys: d.options.map(o => o.key), first: ans.action, top: (ans.top || []).slice(0, 64), gameSeed: s.job.seed });
  };
  const runner = new Runner(tokens, { concurrency: cmd.concurrency || 64, roundTurns: cmd.roundTurns || 0 });
  const base = await runner.run(nextGame, agents, { onDecision });
  tm.states = (Date.now() - t0) / 1000;
  // 2. search
  const searcher = new PolicySearchAgent(new RemotePilot(0, 64), tokens, { k: 64, dets: cmd.dets || 4, maxSteps: cmd.maxSteps || 40,
    seed: (cmd.seed ^ 0x51ed270b) >>> 0, crn: true, keepLines: true, leaf: 'seat' });
  const kept = [];
  let searched = 0, moved = 0, noT = 0;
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
      if (a <= 0) return;                            // the search kept the policy's first choice (candidate 0)
      moved++;
      const t = tOf(r.scores, a);
      if (t === null) { noT++; return; }
      if (t < tMin) return;
      kept.push({ p, best: r.action, t, rank: p.top.indexOf(r.action), nCands: r.cands.length });
    });
  }
  tm.search = (Date.now() - t0) / 1000 - tm.states;
  // 3. playouts, both moves on the same R re-deals, drawn on their own Rng
  const lines = [];
  kept.forEach((s, si) => {
    const seeds = Array.from({ length: R }, () => rngLines.u32());
    for (const [m, act] of [[0, s.best], [1, s.p.first]]) for (let r = 0; r < R; r++) lines.push({ si, m, r, seed: seeds[r], key: s.p.keys[act] });
  });
  let n = 0;
  const nextLine = () => {
    if (n >= lines.length) return null;
    const l = lines[n++], s = kept[l.si];
    return { fromGame: () => s.p.game.clone(new Rng(l.seed), s.p.player), decklists: s.p.decklists, first: l.key,
             seats: { 1: 'o', 2: 'o' }, seed: n, tag: [l.si, l.m, l.r] };
  };
  const roll = await new Runner(tokens, { concurrency: cmd.concurrency || 64 }).run(nextLine, { o: new RemoteAgent(0, 'tokens', true) }, {});
  tm.playouts = (Date.now() - t0) / 1000 - tm.states - tm.search;
  const pts = kept.map(() => [new Array(R).fill(null), new Array(R).fill(null)]);
  const ends = kept.map(() => [new Array(R).fill(null), new Array(R).fill(null)]);
  let lineErrors = 0;
  for (const r of roll.results) {
    const [si, m, rr] = r.tag;
    if (r.error) { lineErrors++; continue; }
    pts[si][m][rr] = points(r, kept[si].p.player);
    ends[si][m][rr] = r.ending;
  }
  return { ok: true, games: base.results.length, gameErrors: base.results.filter(r => r.error).length, probes: probes.length, searched, moved, noT,
           kept: kept.length, lines: lines.length, lineErrors, seconds: (Date.now() - t0) / 1000, phases: tm,
           states: kept.map((s, si) => ({ gameSeed: s.p.gameSeed, player: s.p.player, turn: s.p.turn, nOptions: s.p.keys.length, nCands: s.nCands,
             first: s.p.keys[s.p.first], best: s.p.keys[s.best], t: +s.t.toFixed(4), rank: s.rank, pts: pts[si], ends: ends[si] })) };
}

global.__workerCommands = Object.assign(global.__workerCommands || {}, { p6 });
require(path.join(ENV, 'remote_worker.js'));

'use strict';
// Plan row P7e's set build (rl/p7e_bench.py; evaluation only, A234 note 16:40 CT 12-03): env/tools/mass_worker.js's buffer, with
// every searched decision kept and the decisions the search never targets added, each with its kind:
//   1. main-phase decisions searched whose searched-best move is outside the policy's top 4 (mass_worker.js's kept states,
//      drawn with the same random stream, so the same states);
//   2. the same with the searched-best move inside the top 4 (the policy's first choice included);
//   3. decisions outside the main phase (prompts) with two or more options, drawn with their own stream (probability promptP,
//      at most maxPrompts a game), so set 1's draws are untouched; the search never targets them.
// Sets 1 and 2 carry each candidate's t against candidate 0 (design P.3's t, as rl/p7_train.py t_of), for the target's entropy.
// It registers the "p7ebuf" command and then runs env/remote_worker.js unchanged.
const path = require('path');
const ENV = path.join(__dirname, '..');
const { Env } = require(path.join(ENV, 'env.js'));

function tAll(scores) {                            // every candidate's t against candidate 0 (rl/p7_train.py t_of); null if df < 4
  const ref = scores[0], xs = [null];
  let ss = 0, df = 0;
  for (let c = 1; c < scores.length; c++) {
    const x = [];
    for (let r = 0; r < ref.length; r++) if (scores[c][r] !== null && ref[r] !== null) x.push(scores[c][r] - ref[r]);
    xs.push(x.length ? x : null);
    if (!x.length) continue;
    const m = x.reduce((u, v) => u + v, 0) / x.length;
    ss += x.reduce((u, v) => u + (v - m) * (v - m), 0);
    df += x.length - 1;
  }
  if (df < 4) return null;
  const sd = Math.sqrt(ss / df);
  return xs.map((x, c) => (c === 0 ? 0 : x ? +((x.reduce((u, v) => u + v, 0) / x.length) / Math.max(sd / Math.sqrt(x.length), 0.01)).toFixed(4) : null));
}

const arrays = o => ({ tokCard: Array.from(o.tokCard), tokKind: Array.from(o.tokKind), tokAux: Array.from(o.tokAux), glob: Array.from(o.glob),
                       slots: Array.from(o.slots), cand: Array.from(o.cand), nCand: o.nCand });

async function p7ebuf(cmd, X) {
  const { RemoteAgent, RemotePilot, Runner, tokens, PolicySearchAgent, Rng } = X;
  const t0 = Date.now();
  const rng = new Rng(cmd.seed >>> 0);                       // mass_worker.js's stream: set 1's draws unchanged
  const rngP = new Rng((cmd.seed ^ 0x2545f491) >>> 0);        // the prompts' own stream
  const probeP = cmd.probeP ?? 0.05, maxProbes = cmd.maxProbes ?? 4, promptP = cmd.promptP ?? 0.05, maxPrompts = cmd.maxPrompts ?? 4;
  const agents = { g: new RemoteAgent(0, 'tokens', true, 64) };
  let k = 0;
  const nextGame = () => {
    if (k >= cmd.jobs.length) return null;
    const job = cmd.jobs[k++];
    const [ia, ib] = job.iSeat === 1 ? [job.i, job.j] : [job.j, job.i];
    const [a, b] = [cmd.decks[ia], cmd.decks[ib]];
    return { deckA: a.cards, deckB: b.cards, deckName: a.name, deckBName: b.name, seed: job.seed, seats: { 1: 'g', 2: 'g' } };
  };
  const probes = [], perGame = new Map(), prompts = [], perGameP = new Map();
  const onDecision = (s, ans) => {
    if (s.t.legal.length < 2) return;
    const d = s.env.game.decision();
    if (d.prompt) {                                           // 3. never searched: kept as observed
      if ((perGameP.get(s.id) || 0) >= maxPrompts || rngP.float() >= promptP) return;
      perGameP.set(s.id, (perGameP.get(s.id) || 0) + 1);
      prompts.push({ kind: 3, gameSeed: s.job.seed, player: s.t.playerId, turn: s.env.game.state.turn, nOptions: d.options.length,
                     first: ans.action, legal: Array.from(s.t.legal), obs: arrays(s.t.obs) });
      return;
    }
    if ((perGame.get(s.id) || 0) >= maxProbes || rng.float() >= probeP) return;   // as mass_worker.js
    let copy;
    try { copy = s.env.game.clone(new Rng(1)); } catch (e) { return; }
    perGame.set(s.id, (perGame.get(s.id) || 0) + 1);
    probes.push({ game: copy, decklists: s.env.decklists, show: s.env.showOpponentDecklist, player: s.t.playerId, turn: s.env.game.state.turn,
                  nOptions: d.options.length, first: ans.action, top: (ans.top || []).slice(0, 64), gameSeed: s.job.seed });
  };
  const runner = new Runner(tokens, { concurrency: cmd.concurrency || 64, roundTurns: cmd.roundTurns || 0 });
  const base = await runner.run(nextGame, agents, { onDecision });
  const searcher = new PolicySearchAgent(new RemotePilot(0, 64), tokens, { k: 64, dets: cmd.dets || 4, maxSteps: cmd.maxSteps || 40,
    seed: (cmd.seed ^ 0x51ed270b) >>> 0, crn: true, keepLines: true, leaf: 'seat' });   // as mass_worker.js
  const states = [];
  let searched = 0, moved = 0, kept = 0;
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
      if (a > 0) moved++;
      const rank = p.top.indexOf(r.action);
      const kind = a > 0 && !(rank >= 0 && rank < 4) ? 1 : 2;   // 1: mass_worker.js's kept condition
      kept += kind === 1;
      states.push({ kind, gameSeed: p.gameSeed, player: p.player, turn: p.turn, nOptions: p.nOptions, best: r.action, first: p.first, rank,
                    cands: r.cands, t: tAll(r.scores), legal: items[q].legal, obs: arrays(items[q].obs) });
    });
  }
  return { ok: true, games: base.results.length, gameErrors: base.results.filter(r => r.error).length, probes: probes.length, searched, moved,
           kept, prompts: prompts.length, seconds: (Date.now() - t0) / 1000, states: states.concat(prompts) };
}

global.__workerCommands = Object.assign(global.__workerCommands || {}, { p7ebuf });
require(path.join(ENV, 'remote_worker.js'));

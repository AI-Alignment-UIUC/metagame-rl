// P33 (plan row P33, rl/p33_bench.py; opt-in through cmd.p33Branch in env/remote_worker.js games(), off: nothing runs; evaluation
// only, the game's moves are untouched). Evan's rows 147-148: under the pilot's own follow-up, does playing a held Trainer pay?
// cmd.p33Branch = { mode: 'A' | 'B' | 'A2' (F0's A') | 'turns', pri, pPri, pOther, dets, selDets, seed, k, maxSteps, [max], [check] }:
//   pri: a card's base name taken first ('Bill' in A, 'Scoop Up' in B); pPri, pOther: the coins, the share kept of the eligible decisions
//   where a play of pri is legal and of the rest; dets: evaluation re-deals; selDets, k, maxSteps: B's search; max: most decisions a worker
//   keeps; check = n: the pipeline check on the first n kept decisions.
// Every mode counts, at the job seat (the lists' seat), per Trainer card base name: the seat's turns whose first asked main-phase decision
// has a play of the card legal, and of those the turns where it was played (an attack ends the turn, so a play in the turn is a play
// before the attack).
// A: eligible = the seat's main-phase decisions (no prompt, two or more options) where the policy attacks or passes (ends its turn) and a
//   Trainer play is legal; forced: one key per distinct legal Trainer card, the policy's best-ranked key of that card.
// A2 (plan row F0's A'): eligible = the seat's main-phase decisions where the policy played a Trainer; forced: its best-ranked non-Trainer move.
// B: eligible = the seat's main-phase decisions with two or more options and a Trainer play legal (P27's catch). play() searches each at
//   the true state as P27 did (PolicySearchAgent over the pilot, k 64 so every legal option is a candidate, selDets CRN re-deals, lines
//   greedy to the end of the turn, the default leaf). A B decision is one where the search picks a Trainer play the policy did not
//   choose; forced: that play (every pick of pri kept, any other by a second coin qPick). The search's re-deal seeds are mirrored (env/agents.js:379 draws selDets a decision, in batch order) and
//   compared with the evaluation seeds (sel.overlap must be 0).
// play() then plays, per decision, the chosen move (branch 0) and each forced move on `dets` evaluation re-deals shared by its branches
// (Game.clone with the seat as viewer, even seeds), the move first and then the pilot greedy on both seats to the game's end through the
// Runner: q (win 1, loss 0, draw 0.5; a deck-out win is a win), v (the pilot's value at the seat's next asked decision, (v + 1) / 2; q if
// the game ends first), end (the ending; 'cut' at MAX_STEPS, 'missing' where the forced move is not on offer in that re-deal, 'error' an
// engine error; q and v null for all three).
'use strict';
const { Runner } = require('./runner.js');
const { Rng } = require('./rng.js');
const { MAX_STEPS } = require('./game.js');

const cardOf = key => (key.startsWith('trainer|') ? key.split('|')[1] : null);   // 'trainer|Bill BS|-' -> 'Bill BS'
const baseOf = name => name.replace(/ [A-Z0-9]{2,3}$/, '');                       // 'Bill BS' -> 'Bill' (the set code dropped)

function p33Branch(cmd, enc, bySeed) {
  const pb = cmd.p33Branch, mode = pb.mode, kept = [], eligible = { pri: 0, other: 0 };
  const turns = {}, open = new Map();     // turns: base name -> [turns legal at the turn's first decision, turns played]; open: game seed -> the turn traced
  const mix = (c, salt, r) => (pb.seed ^ salt ^ Math.imul(c.seed, 0x9e3779b1) ^ Math.imul(c.step + 1, 0x85ebca6b) ^ Math.imul(r + 1, 0xc2b2ae35)) >>> 0;
  const evalSeed = (c, r) => (mix(c, 0x33e1, r) & 0xfffffffe) >>> 0;      // even
  const close = T => { for (const n of T.start) { const x = turns[n] || (turns[n] = [0, 0]); x[0]++; if (T.played.has(n)) x[1]++; } };

  // Sees every asked decision of the main games: traces the seat's turns and keeps the eligible decisions its coin picks.
  const onDecision = (s, answer) => {
    const g = s.env.game, seat = bySeed.get(s.job.seed).iSeat;
    if (s.t.playerId !== seat) return;
    const opts = s.env.current.options, prompt = !!g.decision().prompt, chosen = opts[answer.action].key;
    let T = open.get(s.job.seed);
    if (T && T.turn !== g.state.turn) { close(T); open.delete(s.job.seed); T = null; }
    if (!T && !prompt) {
      T = { turn: g.state.turn, start: new Set(s.t.legal.map(a => cardOf(opts[a].key)).filter(Boolean).map(baseOf)), played: new Set() };
      open.set(s.job.seed, T);
    }
    if (T && !prompt && cardOf(chosen)) T.played.add(baseOf(cardOf(chosen)));
    if (mode === 'turns' || prompt || s.t.legal.length < 2) return;
    const trKeys = s.t.legal.map(a => opts[a].key).filter(k => k.startsWith('trainer|'));
    if (!trKeys.length) return;
    if (mode === 'A' && !(chosen === 'pass' || chosen.startsWith('attack|'))) return;
    if (mode === 'A2' && !chosen.startsWith('trainer|')) return;              // F0's A': only where the pilot played a Trainer
    const stratum = trKeys.some(k => baseOf(cardOf(k)) === pb.pri) ? 'pri' : 'other';
    eligible[stratum]++;
    const coin = new Rng((pb.seed ^ 0x33c0ffee ^ Math.imul(s.job.seed, 0x9e3779b1) ^ Math.imul(g.steps + 1, 0x85ebca6b)) >>> 0).float();
    if (coin >= (stratum === 'pri' ? pb.pPri : pb.pOther) || (pb.max && kept.length >= pb.max)) return;
    const rank = (answer.top || []).map(a => opts[a].key);
    const lp = answer.topLp && answer.top && answer.topLp.length === answer.top.length ? answer.topLp : null;
    const mass = {};                       // the policy's probability on each Trainer card, summed over its keys (its top 64)
    if (lp) rank.forEach((k, i) => { const c = cardOf(k); if (c) mass[c] = +((mass[c] || 0) + Math.exp(lp[i])).toFixed(6); });
    let forced = mode === 'A' ? [...new Set(trKeys.map(cardOf))].map(c => rank.find(k => cardOf(k) === c) || trKeys.find(k => cardOf(k) === c)) : [];
    if (mode === 'A2') {                    // F0's A': the pilot's best-ranked non-Trainer move instead of the Trainer it played
      const alt = rank.find(k => !k.startsWith('trainer|')) || s.t.legal.map(a => opts[a].key).find(k => !k.startsWith('trainer|'));
      if (!alt) return;
      forced = [alt];
    }
    kept.push({ seed: s.job.seed, seat, turn: g.state.turn, step: g.steps, stratum, chosen, forced, mass, game: g.clone(), decklists: s.env.decklists,
                show: s.env.showOpponentDecklist });
  };

  // Plays lines [{ c, key, seed (null: no re-deal) }] to the game's end in one batched Runner run; one result per line.
  const runLines = async (lines, agents, name, enc) => {
    const out = lines.map(() => ({ q: null, v: null, end: null, w: null }));
    let q = 0;
    const runner = new Runner(enc, { concurrency: cmd.concurrency || 64, deckoutWin: 1 });
    const onDec = (s, answer) => { const o = out[s.job.tag]; if (s.t.playerId === lines[s.job.tag].c.seat && o.v0 === undefined) o.v0 = (answer.value + 1) / 2; };
    const res = await runner.run(() => {
      if (q >= lines.length) return null;
      const i = q++, L = lines[i];
      return { seats: { 1: name, 2: name }, seed: i, tag: i, decklists: L.c.decklists, first: L.key,
               fromGame: () => (L.seed === null ? L.c.game.clone() : L.c.game.clone(new Rng(L.seed), L.c.seat)) };
    }, agents, { onDecision: onDec });
    for (const r of res.results) {
      const o = out[r.tag], me = lines[r.tag].c.seat, w = r.winner;
      if (r.error) { o.end = /not on offer/.test(r.error) ? 'missing' : 'error'; continue; }
      if (w !== 1 && w !== 2 && r.steps >= MAX_STEPS) { o.end = 'cut'; continue; }
      o.w = w;
      o.q = w === me ? 1 : w === 1 || w === 2 ? 0 : 0.5;
      o.v = o.v0 === undefined ? o.q : +o.v0.toFixed(5);
      o.end = r.ending || 'draw';
    }
    return out.map(({ q, v, end, w }) => ({ q, v, end, w }));
  };

  // B's selection, the branches on the evaluation re-deals and the check; returns the worker's P33 reply.
  const play = async (agents, name, enc, finals, RemotePilot, PolicySearchAgent) => {
    const t0 = Date.now(), nE = pb.dets;
    for (const T of open.values()) close(T);
    open.clear();
    const sel = { searched: 0, picks: 0, priPicks: 0, kept: 0, lines: 0, lineErrors: 0, seeds: 0, overlap: 0 };
    let live = kept;
    if (mode === 'B' && kept.length) {
      const { Env } = require('./env.js');
      const k = pb.k || 64, nS = pb.selDets || 2, pilot = new RemotePilot(0, k);
      live = [];
      for (let i = 0; i < kept.length; i += 32) {
        const part = kept.slice(i, i + 32);
        const seed = (pb.seed ^ 0x5e1b ^ Math.imul(i + 1, 0x9e3779b1) ^ Math.imul(part[0].seed, 0x85ebca6b) ^ Math.imul(part[0].step + 1, 0xc2b2ae35)) >>> 0;
        const S = new PolicySearchAgent(pilot, enc, { k, dets: nS, maxSteps: pb.maxSteps || 40, seed, crn: true });
        const mirror = new Rng(seed);
        const items = part.map(c => {
          const env = new Env(enc, { showOpponentDecklist: c.show });
          env.game = c.game; env.decklists = c.decklists;
          const t = env.observe();
          return { obs: t.obs, legal: t.legal, env };
        });
        const res = await S.act(items);
        part.forEach((c, j) => {
          const ev = new Set(Array.from({ length: nE }, (_, d) => evalSeed(c, d)));
          for (let r = 0; r < nS; r++) { sel.seeds++; sel.overlap += ev.has(mirror.u32()) ? 1 : 0; }
          c.pick = items[j].env.current.options[res[j].action].key;
          if (!c.pick.startsWith('trainer|') || c.pick === c.chosen) return;
          // a pick of the priority card is always kept; any other pick by a second coin qPick (its row carries q2 for the weights)
          const pri = baseOf(cardOf(c.pick)) === pb.pri, q2 = pri ? 1 : (pb.qPick ?? 1);
          sel.picks++; sel.priPicks += pri ? 1 : 0;
          const coin2 = new Rng((pb.seed ^ 0x9a1c ^ Math.imul(c.seed, 0x9e3779b1) ^ Math.imul(c.step + 1, 0x85ebca6b)) >>> 0).float();
          if (coin2 < q2) { c.forced = [c.pick]; c.q2 = q2; live.push(c); }
        });
        sel.searched += part.length; sel.lines += S.stats.lines; sel.lineErrors += S.stats.lineErrors;
      }
      sel.kept = live.length;
    }
    const rows = live.map(c => ({ seed: c.seed, seat: c.seat, turn: c.turn, step: c.step, stratum: c.stratum, chosen: c.chosen, mass: c.mass,
      ...(c.pick ? { pick: c.pick, q2: c.q2 } : {}), branches: [c.chosen, ...c.forced].map(key => ({ key, card: cardOf(key), q: [], v: [], end: [] })) }));
    const lines = [];
    live.forEach((c, ci) => rows[ci].branches.forEach((b, bi) => { for (let d = 0; d < nE; d++) lines.push({ c, ci, bi, d, key: b.key, seed: evalSeed(c, d) }); }));
    const res = lines.length ? await runLines(lines, agents, name, enc) : [];
    const count = { lines: lines.length, errors: 0, missing: 0, cuts: 0 };
    lines.forEach((L, li) => {
      const x = res[li], b = rows[L.ci].branches[L.bi];
      b.q[L.d] = x.q; b.v[L.d] = x.v; b.end[L.d] = x.end;
      if (x.end === 'error') count.errors++; else if (x.end === 'missing') count.missing++; else if (x.end === 'cut') count.cuts++;
    });
    let check;
    if (pb.check) {                         // with no re-deal, the chosen move continued must reproduce the replay's winner and ending
      const cs = kept.slice(0, pb.check), b = { n: cs.length, match: 0, errors: 0, bad: [] };
      const rs = cs.length ? await runLines(cs.map(c => ({ c, key: c.chosen, seed: null })), agents, name, enc) : [];
      rs.forEach((x, i) => {
        const f = finals.get(cs[i].seed) || {};
        b.errors += x.end === 'error' ? 1 : 0;
        if (x.w === f.winner && x.end === (f.ending || 'draw')) b.match++;
        else b.bad.push({ seed: cs[i].seed, step: cs[i].step, line: [x.w, x.end], actual: [f.winner, f.ending] });
      });
      check = b;
    }
    const keptBy = { pri: kept.filter(c => c.stratum === 'pri').length, other: kept.filter(c => c.stratum === 'other').length };   // caught, before B's selection
    return { mode, eligible, kept: kept.length, keptBy, rows, turns, sel, count, seconds: (Date.now() - t0) / 1000, ...(check ? { check } : {}) };
  };
  return { onDecision, play };
}

module.exports = { p33Branch, cardOf, baseOf };

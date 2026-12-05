// P27 (plan row P27, rl/p27_bench.py; opt-in through cmd.trainerSearch in env/remote_worker.js games(), off: nothing runs;
// evaluation only, the game's moves are untouched): at the job seat's main-phase decisions with two or more options and a legal
// Trainer play, a copy of the game is caught (a hash coin keeps a share p; the same decisions on a rerun). search() then searches
// every copy exactly as P7b's probe and P7d's gate did (probeCatch in env/remote_worker.js): PolicySearchAgent over the pilot,
// k = 64 (every legal option is a candidate), dets re-dealt copies shared by all candidates (CRN), lines greedy to the end of the
// turn, scored by the recipe's default leaf (no `leaf` option), in batches of 32.
// cmd.trainerSearch = { p, k, dets, seed, maxSteps }. search(RemotePilot, PolicySearchAgent) ->
//   { rows: [{ seed, seat, turn, keys (the candidates, the policy's order), legal (the engine's option keys), pi (the policy's
//     probability on each candidate), scores (per candidate, per re-deal: null where the move did not exist in that copy), chosen
//     (the index of the option the game's greedy policy played) }], stats: { searches, lines, lineErrors, capped } }
// M0 (plan row M0, rl/m0_bench.py; opt-in, off: P27's behaviour exactly): ts.only = [card base names]: only decisions where a play of one of
// them is legal qualify; ts.features = true: each row also carries f, the deciding seat's state (descriptive, evaluation only): Active HP and
// damage, hand and deck counts, occupied Bench slots, whether a Basic Pokemon is in hand; and lp, the policy's log-probability per candidate.
'use strict';
const { unit } = require('./state_dump.js');
const { C } = require('./engine.js');

const baseOf = name => name.replace(/ [A-Z0-9]{2,3}$/, '');                       // 'Bill BS' -> 'Bill'
function features(g, seat) {                      // M0's state facts of the deciding seat
  const me = g.state.players.find(p => p.id === seat), pc = me.active.getPokemonCard();
  return { hp: pc ? pc.hp || 0 : 0, dmg: me.active.damage, hand: me.hand.cards.length, deck: me.deck.cards.length,
           bench: me.bench.filter(b => b.pokemons.cards.length > 0).length,
           basicInHand: me.hand.cards.some(c => c.superType === C.SuperType.POKEMON && c.stage === C.Stage.BASIC) };
}

function trainerSearch(cmd, enc, bySeed) {
  const ts = cmd.trainerSearch;
  const caught = [], seen = new Map();            // seen: game seed -> qualifying decisions so far
  const onDecision = (s, answer) => {
    const g = s.env.game;
    if (g.decision().prompt || s.t.legal.length < 2 || s.t.playerId !== bySeed.get(s.job.seed).iSeat) return;
    const opts = s.env.current.options;
    if (!s.t.legal.some(a => opts[a].key.startsWith('trainer|'))) return;
    if (ts.only && !s.t.legal.some(a => opts[a].key.startsWith('trainer|') && ts.only.includes(baseOf(opts[a].key.split('|')[1])))) return;   // M0
    const n = seen.get(s.job.seed) || 0;
    seen.set(s.job.seed, n + 1);
    if (unit(s.job.seed, n, ts.seed) >= ts.p) return;
    caught.push({ seed: s.job.seed, seat: s.t.playerId, turn: g.state.turn, chosen: opts[answer.action].key,
                  game: g.clone(), decklists: s.env.decklists, show: s.env.showOpponentDecklist, ...(ts.features ? { f: features(g, s.t.playerId) } : {}) });
  };
  const search = async (RemotePilot, PolicySearchAgent) => {
    if (!caught.length) return { rows: [], stats: { searches: 0, lines: 0, lineErrors: 0, capped: 0 } };
    const { Env } = require('./env.js');
    const k = ts.k || 64;
    const pilot = new RemotePilot(0, k);
    const S = new PolicySearchAgent(pilot, enc, { k, dets: ts.dets || 4, maxSteps: ts.maxSteps || 40, seed: ts.seed >>> 0,
      crn: true, keepLines: true });
    const rows = [];
    const nb = ts.batch || 32;                       // decisions searched together (M0/L0's opt-in smaller batch for GPU memory; default P27's 32)
    for (let i = 0; i < caught.length; i += nb) {
      const part = caught.slice(i, i + nb);
      const items = part.map(c => {
        const env = new Env(enc, { showOpponentDecklist: c.show });
        env.game = c.game;
        env.decklists = c.decklists;
        const t = env.observe();
        return { obs: t.obs, legal: t.legal, env };
      });
      const base = await pilot.evaluate(items, k);     // the policy's order and log-probabilities, as policyLog reads them
      const res = await S.act(items);                  // the search asks the same pilot again for its candidates
      part.forEach((c, j) => {
        const r = res[j], opts = items[j].env.current.options;
        if (!r.cands) return;
        const e = base[j];
        const lp = new Map(e.order.map((a, q) => [a, e.lp ? e.lp[q] : null]));
        rows.push({ seed: c.seed, seat: c.seat, turn: c.turn, keys: r.cands.map(a => opts[a].key), legal: items[j].legal.map(a => opts[a].key),
          pi: r.cands.map(a => (lp.get(a) === null || lp.get(a) === undefined ? null : +Math.exp(lp.get(a)).toFixed(6))),
          scores: r.scores, chosen: r.cands.findIndex(a => opts[a].key === c.chosen),
          ...(c.f ? { f: c.f, lp: r.cands.map(a => (lp.get(a) === null || lp.get(a) === undefined ? null : +lp.get(a).toFixed(5))) } : {}) });   // M0: raw log-probabilities
      });
    }
    return { rows, stats: { searches: S.stats.searches, lines: S.stats.lines, lineErrors: S.stats.lineErrors, capped: S.stats.capped } };
  };
  return { onDecision, search };
}

module.exports = { trainerSearch };

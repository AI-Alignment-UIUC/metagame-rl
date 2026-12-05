// A rollout worker whose policies run in the learner process (rl/remote.py), on the GPU: it
// plays the games and sends each batch of decisions to the learner as a framed request
// (env/framing.js), getting actions, log-probabilities and values back.
//
// Commands (JSON frames), answered with one JSON frame each:
//   { "cmd": "info" }
//   { "cmd": "collect", "encoding": "identity" | "tokens", "transitions": 20000, "out": "<file>",
//     "seed": 1, "concurrency": 64, "matchups": [[deckA, deckB], ...],
//     "opponents": [{ "spec": "self" | "slot:<k>", "weight": 1 }] }
//     each recorded decision says whether it was sampled ("sampled"; a greedy model seat's are not, log #81)
//   { "cmd": "games", "encoding": "tokens", "decks": [{ name, cards }], "greedy": true, "concurrency": 64,
//     "jobs": [{ "i": 0, "j": 1, "iSeat": 1, "seed": 7, "rec": true }], "slots": [0, 3, ...], "out": "<file>",
//     "deckoutWin": 1, "maxTurns": 0 }
//     each listed game once: deck i is piloted by model slot slots[i] (slot 0 in both seats without
//     "slots"); with "out", every decision of both seats of the jobs with "rec" is recorded there
//     (rl/metagame.py training games); with maxTurns = T > 0 a game unfinished at turn T is a draw (env/game.js,
//     log #140); roundTurns = T or
//     [a, b] plays every game under the 2000 round rule cut at T (drawn per deal from a..b; env/game.js, log #160), its
//     rewards the event's points, its results with roundT (also in collect)
//     with "judgeSearch": { k, dets, maxSteps, concurrency, seed, crn } (rl/metagame.py --judge-search, log #148) the jobs
//     with "search" are played in a second Runner beside the plain one, both seats by env/agents.js PolicySearchAgent
//     over the learner (RemotePilot below), never recorded; their results carry search: true and the reply searchStats
//   { "cmd": "qprobe", "decks", "jobs", "out", "probeP": 0.1, "maxProbes": 4, "maxOptions": 8, "rollouts": 8,
//     "seed", "concurrency", "deckoutWin", "redeal": false, "history": 0, "focus": null, "greedyLines": false }
//     the jobs' games recorded (both seats), plus Monte Carlo values of the options at sampled decisions (qprobe below)
//   { "cmd": "quit" }
//   "slotEnc": { "<slot>": { canon, chain, history } } (collect and games): each seat is encoded with the options of the
//   model slot it uses, instead of the command's one set; a slot without an entry is an error
//   collect, games and qprobe take "history": W and "chain": K, the token encoder's action-history window and chain
//   rows (env/tokens.js; 0 = none); "canon": 1 the one-token-per-card-per-zone encoding of a state_canon pilot (rl/token_model.py)
// The learner is model slot 0; "slot:k" is another model the learner holds (a league snapshot).
'use strict';
const fs = require('fs');
const { Encoder } = require('./encode.js');
const { TokenEncoder, PRIZE_GLOB } = require('./tokens.js');
const { Runner, packRollout } = require('./runner.js');
const { archivedDecks } = require('./decks.js');
const { SimpleBotAgent, TBotAgent, PolicySearchAgent } =require('./agents.js');
const { trainerCheck } = require('./trainer_check.js');
const { stateDump } = require('./state_dump.js');
const { trainerSearch } = require('./trainer_search.js');
const { p33Branch } = require('./p33_branch.js');
const { Rng } = require('./rng.js');
const F = require('./framing.js');

const decks = archivedDecks();
const identity = new Encoder([...new Set(decks.flatMap(d => d.cards))]);
const tokens = new TokenEncoder();
const deckByName = name => {
  if (typeof name === 'object') return name;   // a decklist { name, cards } (built decks, A5)
  const d = decks.find(x => x.name === name) || decks.find(x => x.name.toLowerCase().includes(name.toLowerCase()));
  if (!d) throw new Error('no archived deck matches ' + name);
  return d;
};

// A seat's encoder options when the command has slotEnc: those of the model slot it uses (env/env.js seatEnc).
const seatEnc = (cmd, slotOf) => {
  if (!cmd.slotEnc) return {};
  const e = s => { if (!cmd.slotEnc[slotOf[s]]) throw new Error('slotEnc has no entry for slot ' + slotOf[s]); return cmd.slotEnc[slotOf[s]]; };
  return { seatEnc: { 1: e(1), 2: e(2) } };
};

const pending = new Map();
let nextId = 1;
// Memory keys (log #76): each request row carries its game's uid * 2 + seat - 1, so a pilot with memory (rl/remote.py)
// can carry its state between a seat's decisions; finished games' uids go with the next request, to be dropped.
let nextGameUid = 1;
let drops = [];

// topk = k (log #148; null: not sent, as before): the request is a search's (rl/remote.py forwards such batches in chunks),
// and with k > 0 asks for each row's k most likely legal options too, returned as `top` (best first, by logit), for
// PolicySearchAgent's candidates.
class RemoteAgent {
  constructor(slot, encoding, greedy = false, topk = null) {
    this.slot = slot; this.encoding = encoding; this.greedy = greedy; this.topk = topk;
  }

  forget(game) { if (game.uid) { drops.push(game.uid); game.uid = 0; } }

  act(batch) {
    const n = batch.length;
    const id = nextId++;
    const keys = new Int32Array(n);
    batch.forEach((b, i) => {
      const g = b.env.game;
      if (!g.uid) g.uid = nextGameUid++;
      keys[i] = g.uid * 2 + (b.env.current.playerId - 1);
    });
    const L = batch.reduce((a, b) => a + b.legal.length, 0);
    const offsets = new Int32Array(n + 1), ids = new Int32Array(L);
    let p = 0;
    batch.forEach((b, i) => { offsets[i] = p; ids.set(b.legal, p); p += b.legal.length; });
    offsets[n] = p;
    let arrays;
    if (this.encoding === 'tokens') {
      const e = tokens;
      const tc = new Int16Array(n * e.MAX_TOK), tk = new Uint8Array(n * e.MAX_TOK), ta = new Uint8Array(n * e.MAX_TOK);
      const gl = new Uint8Array(n * e.GLOB_F), sl = new Uint8Array(n * 12 * e.SLOT_F), cd = new Int16Array(n * e.MAX_CAND * 6);
      const nc = new Int32Array(n);
      batch.forEach((b, i) => {
        const o = b.obs;
        tc.set(o.tokCard, i * e.MAX_TOK); tk.set(o.tokKind, i * e.MAX_TOK); ta.set(o.tokAux, i * e.MAX_TOK);
        gl.set(o.glob, i * e.GLOB_F); sl.set(o.slots, i * 12 * e.SLOT_F); cd.set(o.cand, i * e.MAX_CAND * 6); nc[i] = o.nCand;
      });
      arrays = [['tok_card', tc], ['tok_kind', tk], ['tok_aux', ta], ['glob', gl], ['slots', sl], ['cand', cd], ['n_cand', nc]];
    } else {
      const O = identity.obsSize;
      const x = new Uint8Array(n * O);
      batch.forEach((b, i) => x.set(b.obs, i * O));
      arrays = [['obs', x]];
    }
    arrays.push(['legal_offsets', offsets], ['legal_ids', ids], ['keys', keys], ['drop', Int32Array.from(drops)]);
    drops = [];
    F.writeFrame(process.stdout, F.REQUEST, F.packArrays({ id, slot: this.slot, n, encoding: this.encoding, greedy: this.greedy,
      ...(this.topk != null ? { topk: this.topk } : {}) }, arrays));
    return new Promise(resolve => pending.set(id, resolve));
  }
}

// A model slot as env/agents.js PolicySearchAgent's pilot (log #148): evaluate(batch, k) -> [{ order, best, value }], best
// the slot's top option (greedy), order best and then the rest of its k most likely options (k = 0: best alone, for the
// search lines, which need only the move and the value). Items need env (RemoteAgent keys rows by game).
// C138 (runs/screens/C138-search-in-loop/record.md): the drafting loop's searched games. At a main-phase decision with two or more
// options and a legal Trainer play, the move is the searcher's (PolicySearchAgent over the learner: the top k plus every legal Trainer
// play, dets, CRN, horizon 1, scored by V), recorded with sampled 0 so PPO's policy loss skips it, and with the policy's own V(s) as its
// value; every other decision is the policy's own sampled action, as in an unsearched game.
class LoopSearchAgent {
  constructor(base, searcher) { this.base = base; this.searcher = searcher; this.slot = base.slot; this.stats = { decisions: 0, searched: 0 }; }
  forget(game) { this.base.forget(game); }
  async act(batch) {
    const out = await this.base.act(batch);
    const idx = [];
    batch.forEach((b, i) => {
      if (!b.env.game.decision().prompt && b.legal.length >= 2 && b.legal.some(a => b.env.current.options[a].key.startsWith('trainer|'))) idx.push(i);
    });
    this.stats.decisions += batch.length;
    if (idx.length) {
      const res = await this.searcher.act(idx.map(i => batch[i]));
      idx.forEach((i, q) => { out[i] = { action: res[q].action, logp: 0, value: out[i].value, sampled: 0 }; });
      this.stats.searched += idx.length;
    }
    return out;
  }
}

class RemotePilot {
  constructor(slot, k) { this.slot = slot; this.k = k; this.agents = new Map(); }

  evaluate(batch, k = this.k) {
    if (!this.agents.has(k)) this.agents.set(k, new RemoteAgent(this.slot, 'tokens', true, k));
    return this.agents.get(k).act(batch).then(out => out.map(o => {
      const order = [o.action, ...(o.top || []).filter(a => a !== o.action)];
      const lpOf = o.top && o.topLp && o.top.length === o.topLp.length ? new Map(o.top.map((a, i) => [a, o.topLp[i]])) : null;   // P3: lp, in order's order
      return { order, best: o.action, value: o.value, ...(lpOf ? { lp: order.map(a => lpOf.get(a)) } : {}),
               ...(o.valueOther !== undefined ? { valueOther: o.valueOther } : {}) };   // V4: the other seat's points, from an outcome head
    }));
  }
}

// Soft search targets (C49, log #169; rl/train.py and rl/metagame.py --search-distill): cmd.probe = { p, k, dets,
// maxSteps, seed }. onDecision takes, at a share p of the recorded decisions in the main phase with two or more options,
// a copy of the game; search() then searches every copy (PolicySearchAgent over the learner, its k most likely moves in
// dets re-dealt copies shared by all of them, CRN, lines greedy to the end of the turn), in batches of 32, and returns
// per copy the decision's transition index, the moves searched and each copy's score (undefined without cmd.probe).
function probeCatch(cmd, enc) {
  const probe = cmd.probe || null;
  if (!probe) return { onDecision: null, search: async () => undefined, leafStats: () => null };
  const prng = new Rng((cmd.seed ^ 0x2545f491) >>> 0);
  const caught = [];
  let leaf = null;
  const onDecision = (s, answer, k) => {
    if (k < 0 || s.t.legal.length < 2) return;
    const g = s.env.game;
    if (g.decision().prompt) return;
    // trainerOnly (C137): only decisions where a Trainer play is legal (checked before the draw, so other decisions take no number)
    if (probe.trainerOnly && !s.t.legal.some(a => s.env.current.options[a].key.startsWith('trainer|'))) return;
    if (prng.float() >= probe.p) return;
    caught.push({ k, game: g.clone(), decklists: s.env.decklists, show: s.env.showOpponentDecklist });
  };
  const search = async () => {
    if (!caught.length) return [];
    const { Env } = require('./env.js');
    const items = caught.map(c => {
      const env = new Env(enc, { showOpponentDecklist: c.show });
      env.game = c.game;
      env.decklists = c.decklists;
      const t = env.observe();
      return { obs: t.obs, legal: t.legal, env };
    });
    const S = new PolicySearchAgent(new RemotePilot(0, probe.k || 4), enc, { k: probe.k || 4, dets: probe.dets || 4,
      maxSteps: probe.maxSteps || 40, seed: (probe.seed || 0) ^ cmd.seed, crn: true, keepLines: true,
      // probe.leaf (opt-in; plan row P7): the search's leaf, 'seat' for V4's fix (env/agents.js); without it the default, as before
      ...(probe.leaf ? { leaf: probe.leaf } : {}),
      followups: (probe.followups && probe.followups.n) || 1 });
    const res = [];
    for (let i = 0; i < items.length; i += 32) res.push(...await S.act(items.slice(i, i + 32)));
    // probe.leaf (P7): the search's own counts, so a run shows its leaf was used (decisions scored under both leaves, and
    // those where the old leaf would have chosen another move)
    if (probe.leaf) leaf = { searches: S.stats.searches, both: S.stats.leafBoth, differ: S.stats.leafDiffer };
    if (probe.log) {                                 // C137 (log only): per probe, the top-1 and best-scored moves by key and the margin
      const mean = s => { const v = (s || []).filter(x => x !== null); return v.length ? v.reduce((a, b) => a + b, 0) / v.length : null; };
      fs.appendFileSync(probe.log, res.map((r, i) => {
        if (!r.cands) return '';
        const q = r.scores.map(mean), opts = items[i].env.current.options, keys = r.cands.map(a => opts[a].key);
        let b = 0;
        q.forEach((x, j) => { if (x !== null && (q[b] === null || x > q[b])) b = j; });
        return JSON.stringify({ seed: probe.seed, top1: keys[0], best: keys[b], margin: q[b] !== null && q[0] !== null ? q[b] - q[0] : null,
          pp: keys.some(k => k.startsWith('trainer|PlusPower')) }) + '\n';
      }).join(''));
    }
    if (process.env.C137_PROBE_LOG) {                // C137's acceptance (log only): each probe's moves by key, scores and Prizes
      fs.appendFileSync(process.env.C137_PROBE_LOG, res.map((r, i) => r.cands ? JSON.stringify({ seed: cmd.seed,
        keys: r.cands.map(a => items[i].env.current.options[a].key), scores: r.scores, prizes: r.prizes }) + '\n' : '').join(''));
    }
    return caught.map((c, i) => ({ k: c.k, cands: res[i].cands || null, scores: res[i].scores || null })).filter(p => p.cands);
  };
  return { onDecision, search, leafStats: () => leaf };
}

// BENCH-P5 (runs/probe/BENCH/P5/record.md; cmd.ppBranch, off: nothing runs): at the learner's main-phase decisions with a
// "play PlusPower" option and an attack option legal, a copy of the game is caught (a seeded coin keeps cmd.ppFrac of them,
// default all). search() plays two candidates on 4 CRN re-dealt copies each to the end of the turn (PolicySearchAgent, the
// pilot greedy, scored by its value): PlusPower and the pilot's greedy action (the best other option if greedy is PlusPower).
// Returns { eligible, rows: [{ k (the rollout row), pp, other, q: [Q(pp), Q(other)], n }], seconds }; the action taken is untouched.
function ppCatch(cmd, enc) {
  const isPP = o => o.key.startsWith('trainer|PlusPower');
  const coin = new Rng((cmd.seed ^ 0x5bd1e995) >>> 0);
  const caught = [];
  let eligible = 0;
  const onDecision = (s, answer, k) => {
    if (k < 0 || s.env.game.decision().prompt) return;
    const opts = s.env.current.options;
    if (!s.t.legal.some(a => isPP(opts[a])) || !s.t.legal.some(a => opts[a].key.startsWith('attack|'))) return;
    eligible++;
    if ((cmd.ppFrac ?? 1) < 1 && coin.float() >= cmd.ppFrac) return;
    caught.push({ k, game: s.env.game.clone(), decklists: s.env.decklists, show: s.env.showOpponentDecklist });
  };
  const search = async () => {
    const t0 = Date.now();
    const { Env } = require('./env.js');
    const pilot = new RemotePilot(0, 4);
    const S = new PolicySearchAgent(pilot, enc, { k: 2, dets: 4, maxSteps: 40, seed: cmd.seed ^ 0x7f4a7c15, crn: true, keepLines: true });
    const rows = [];
    for (let i = 0; i < caught.length; i += 32) {
      const part = caught.slice(i, i + 32);
      const items = part.map(c => {
        const env = new Env(enc, { showOpponentDecklist: c.show });
        env.game = c.game;
        env.decklists = c.decklists;
        const t = env.observe();
        return { obs: t.obs, legal: t.legal, env };
      });
      const top = await pilot.evaluate(items, 4);
      const todo = [];
      items.forEach((b, j) => {
        const opts = b.env.current.options;
        const pp = b.legal.find(a => isPP(opts[a]));
        const other = !isPP(opts[top[j].best]) ? top[j].best : top[j].order.find(a => b.legal.includes(a) && !isPP(opts[a]));
        if (pp !== undefined && other !== undefined) todo.push({ b, e: { order: [pp, other], best: top[j].best }, k: part[j].k, pp, other });
      });
      const res = todo.length ? await S.searchAll(todo.map(x => ({ b: x.b, e: x.e }))) : [];
      todo.forEach((x, j) => {
        const qs = res[j].scores.map(sc => sc.filter(v => v !== null));
        if (qs.some(q => !q.length)) return;
        rows.push({ k: x.k, pp: x.pp, other: x.other, greedy: x.e.best, q: qs.map(q => q.reduce((a, b) => a + b, 0) / q.length), n: qs.map(q => q.length) });
      });
    }
    return { eligible, caught: caught.length, rows, seconds: (Date.now() - t0) / 1000 };
  };
  return { onDecision, search };
}

// BENCH-P8 (runs/probe/BENCH/P8/record.md; cmd.trBranch, off: nothing runs): P5's catch without the card list. At the learner's
// main-phase decisions with a "play a Trainer" option legal (a seeded coin keeps cmd.trFrac of them, default all), two candidates
// are played on 4 CRN re-dealt copies to the end of the turn: the pilot's greedy action and u. If greedy is not a Trainer play,
// u is uniform over the legal Trainer plays; if it is, u is uniform over all other legal options. No u, no branch.
// Returns { eligible, caught, rows: [{ k, greedy, u, card: { u, g } (Trainer names, null if not a Trainer play), q: [Q(greedy), Q(u)], n }], seconds }.
function trCatch(cmd, enc) {
  const isTr = o => o.key.startsWith('trainer|');
  const nameOf = o => isTr(o) ? o.key.split('|')[1].replace(/ [A-Z0-9]+$/, '') : null;
  const coin = new Rng((cmd.seed ^ 0x3c6ef372) >>> 0), pick = new Rng((cmd.seed ^ 0x1b873593) >>> 0);
  const caught = [];
  let eligible = 0;
  const onDecision = (s, answer, k) => {
    if (k < 0 || s.env.game.decision().prompt) return;
    const opts = s.env.current.options;
    if (!s.t.legal.some(a => isTr(opts[a]))) return;
    eligible++;
    if ((cmd.trFrac ?? 1) < 1 && coin.float() >= cmd.trFrac) return;
    caught.push({ k, legal: s.t.legal.slice(), game: s.env.game.clone(), decklists: s.env.decklists, show: s.env.showOpponentDecklist });
  };
  const search = async () => {
    const t0 = Date.now();
    const { Env } = require('./env.js');
    const pilot = new RemotePilot(0, 4);
    const S = new PolicySearchAgent(pilot, enc, { k: 2, dets: 4, maxSteps: 40, seed: cmd.seed ^ 0x7f4a7c15, crn: true, keepLines: true });
    const rows = [];
    for (let i = 0; i < caught.length; i += 32) {
      const part = caught.slice(i, i + 32);
      const items = part.map(c => {
        const env = new Env(enc, { showOpponentDecklist: c.show });
        env.game = c.game;
        env.decklists = c.decklists;
        const t = env.observe();
        return { obs: t.obs, legal: t.legal, env };
      });
      const top = await pilot.evaluate(items, 4);
      const todo = [];
      items.forEach((b, j) => {
        const opts = b.env.current.options, g = top[j].best, rec = part[j].legal;   // both candidates must be in the recorded row's options
        if (!rec.includes(g)) return;
        const pool = (isTr(opts[g]) ? b.legal.filter(a => a !== g) : b.legal.filter(a => isTr(opts[a]))).filter(a => rec.includes(a));
        if (!pool.length) return;
        const u = pool[pick.int(pool.length)];
        todo.push({ b, e: { order: [g, u], best: g }, k: part[j].k, greedy: g, u, card: { u: nameOf(opts[u]), g: nameOf(opts[g]) } });
      });
      const res = todo.length ? await S.searchAll(todo.map(x => ({ b: x.b, e: x.e }))) : [];
      todo.forEach((x, j) => {
        const qs = res[j].scores.map(sc => sc.filter(v => v !== null));
        if (qs.some(q => !q.length)) return;
        rows.push({ k: x.k, greedy: x.greedy, u: x.u, card: x.card, q: qs.map(q => q.reduce((a, b) => a + b, 0) / q.length), n: qs.map(q => q.length) });
      });
    }
    return { eligible, caught: caught.length, rows, seconds: (Date.now() - t0) / 1000 };
  };
  return { onDecision, search };
}

// C110 (runs/probe/C110-ko-math/record.md; cmd.koMath, off: nothing runs): at the learner's main-phase decisions with a "play
// PlusPower" option and an attack option legal, every legal attack is played on a copy of the game (its own RNG clone, so a coin
// flip lands as it would in the game; no PlusPower newly played) and the engine's PutDamageEffect on the Defending Pokemon is read:
// dmg (final, Weakness, Resistance and PlusPowers already attached in), left (its HP left before the hit), coins (coin flips
// answered), choice (a non-automatic prompt had to be answered, with its first option). Log only; the action taken is untouched.
// Returns [{ k (the rollout row), atk: [{ key, dmg, left, coins, choice }] }].
function koCatch(cmd) {
  const rows = [];
  const onDecision = (s, answer, k) => {
    if (k < 0 || s.env.game.decision().prompt) return;
    const opts = s.env.current.options;
    if (!s.t.legal.some(a => opts[a].key.startsWith('trainer|PlusPower')) || !s.t.legal.some(a => opts[a].key.startsWith('attack|'))) return;
    const atk = [];
    for (const a of s.t.legal) {
      if (!opts[a].key.startsWith('attack|')) continue;
      const g = s.env.game.clone(), r = { key: opts[a].key, dmg: 0, left: null, coins: 0, choice: false };
      const store = g.store, orig = store.reduceEffect, auto = g.autoAnswer;
      store.reduceEffect = function (state, effect) {
        const t = effect.type === 'PUT_DAMAGE_EFFECT' && effect.target === effect.opponent.active && effect.target.getPokemonCard() ? effect.target : null;
        const before = t ? t.getPokemonCard().hp - t.damage : null;
        const res = orig.call(this, state, effect);
        if (t) { r.dmg += Math.max(0, effect.damage); if (r.left === null) r.left = before; }
        return res;
      };
      g.autoAnswer = function (prompt) { if (prompt.type === 'Coin flip') r.coins++; return auto.call(this, prompt); };
      try {
        g.step(s.t.legal.indexOf(a));
        for (let n = 0; n < 8 && !g.done && g.decision().prompt; n++) { r.choice = true; g.step(0); }
      } catch (e) { r.error = String(e.message || e); }
      atk.push(r);
    }
    rows.push({ k, atk });
  };
  return { onDecision, rows };
}

async function collect(cmd) {
  const t0 = Date.now();
  const rng = new Rng(cmd.seed);
  const encoding = cmd.encoding || 'identity';
  const enc = encoding === 'tokens' ? tokens : identity;
  const agents = { learner: new RemoteAgent(0, encoding, false) };
  const opponents = [];
  for (const [i, o] of (cmd.opponents || [{ spec: 'self', weight: 1 }]).entries()) {
    const name = 'opp' + i;
    if (o.spec === 'self') { opponents.push({ name: 'learner', weight: o.weight }); continue; }
    if (o.spec.startsWith('slot:')) agents[name] = new RemoteAgent(Number(o.spec.slice(5)), encoding, false);
    else throw new Error('unknown opponent ' + o.spec);
    opponents.push({ name, weight: o.weight });
  }
  const totalWeight = opponents.reduce((a, o) => a + o.weight, 0);
  const matchups = cmd.matchups.map(([a, b]) => [deckByName(a), deckByName(b)]);
  let n = 0;
  const nextJob = recorded => {
    if (recorded >= cmd.transitions) return null;
    const [da, db] = matchups[rng.int(matchups.length)];
    let u = rng.float() * totalWeight, opp = opponents[0];
    for (const o of opponents) { u -= o.weight; if (u <= 0) { opp = o; break; } }
    const learnerSeat = rng.int(2) + 1;
    const seats = learnerSeat === 1 ? { 1: 'learner', 2: opp.name } : { 1: opp.name, 2: 'learner' };
    const [deckA, deckB] = learnerSeat === 1 ? [da, db] : [db, da];
    return { deckA: deckA.cards, deckB: deckB.cards, deckName: deckA.name, deckBName: deckB.name, seed: cmd.seed * 100003 + n++, seats,
             ...seatEnc(cmd, { 1: agents[seats[1]].slot, 2: agents[seats[2]].slot }) };
  };
  const runner = new Runner(enc, { concurrency: cmd.concurrency || 64, deckoutWin: cmd.deckoutWin ?? 1, roundTurns: cmd.roundTurns || 0 });
  // probe (C49, log #169): copies of a share of the learner's recorded decisions, searched after the games (probeCatch).
  const pc = probeCatch(cmd, enc);
  // trainerCounts (opt-in, log only): every decision taken while a prompt is open, by "<resolving Trainer>|<prompt>|<seat>"
  const tcounts = cmd.trainerCounts ? {} : null;
  const onDecision0 = !tcounts ? pc.onDecision : (s, answer, k) => {
    const g = s.env.game, d = g.decision();
    if (d && d.prompt) {
      const ck = g.chain && g.chain.key;
      const trainer = ck && ck.startsWith('trainer|') ? ck.split('|')[1].replace(/ [A-Z0-9]+$/, '') : 'none';
      const key = trainer + '|' + String(d.prompt.message || d.prompt.type) + '|' + s.t.playerId;
      const c = tcounts[key] || (tcounts[key] = { prompts: 0, picks: 0 });
      const o = d.options[answer.action];
      c.prompts++;
      if (o && o.key !== 'cancel' && o.key !== 'done') c.picks++;
    }
    if (pc.onDecision) pc.onDecision(s, answer, k);
  };
  const pp = cmd.ppBranch ? ppCatch(cmd, enc) : null;      // BENCH-P5
  const onDecision1 = !pp ? onDecision0 : (s, answer, k) => { if (onDecision0) onDecision0(s, answer, k); pp.onDecision(s, answer, k); };
  const tr = cmd.trBranch ? trCatch(cmd, enc) : null;      // BENCH-P8
  const onDecision2 = !tr ? onDecision1 : (s, answer, k) => { if (onDecision1) onDecision1(s, answer, k); tr.onDecision(s, answer, k); };
  const ko = cmd.koMath ? koCatch(cmd) : null;      // C110
  const onDecision = !ko ? onDecision2 : (s, answer, k) => { if (onDecision2) onDecision2(s, answer, k); ko.onDecision(s, answer, k); };
  const tc = cmd.trainerCheck ? trainerCheck(cmd, tokens) : null;      // P25 (env/trainer_check.js)
  const onDecisionT = !tc ? onDecision : (s, answer, k) => { if (onDecision) onDecision(s, answer, k); tc.onDecision(s, answer, k); };
  const out = await runner.run(nextJob, agents, { record: new Set(['learner']), onDecision: onDecisionT });
  const probes = await pc.search();
  const ppBranch = pp ? await pp.search() : null;
  const trBranch = tr ? await tr.search() : null;
  fs.writeFileSync(cmd.out, packRollout(out.rec, enc.obsSize || 0, { encoding, actionSize: enc.actionSize || enc.MAX_CAND }));
  const results = out.results.map(r => ({ id: r.id, winner: r.winner, ending: r.ending, seats: r.seats, decks: r.decks, steps: r.steps, error: r.error,
                                          ...(cmd.roundTurns ? { turns: r.turns, roundT: r.roundT } : {}) }));
  return { ok: true, out: cmd.out, transitions: out.rec.action.length, games: out.stats.games, seconds: (Date.now() - t0) / 1000, results,
           ...(probes ? { probes } : {}), ...(pc.leafStats() ? { probeLeaf: pc.leafStats() } : {}), ...(tcounts ? { trainerCounts: tcounts } : {}), ...(ppBranch ? { ppBranch } : {}), ...(trBranch ? { trBranch } : {}), ...(ko ? { koMath: ko.rows } : {}), ...(tc ? { trainerCheck: tc.result() } : {}) };
}

// P24 (plan row P24, rl/p24_bench.py; cmd.holdBranch = { pThin, pHold, dets, seed, [max], [check] }, off: nothing runs; evaluation
// only, deck counts only): at the job seat's main-phase decisions with a deck of 7 cards or fewer and both a thinning option
// (one after which its own deck is smaller, labelled as P23 does) and a non-thinning one legal, a copy of the game is caught
// (a coin seeded by the game and step keeps pThin of the thinned decisions, where the pilot's choice thins, and pHold of the held
// ones). play() then plays a_t (the pilot's best thinning option) and a_h (its best other option) on `dets` common re-deals each
// (the clone with the seat as viewer, one seed per decision and re-deal), greedy on both seats to the end of the game, and reads
// per line Q (win 1, loss 0, draw or cut 0.5), Q_train (a deck-out win 0.5), the pilot's value at the seat's next asked
// decision ((v + 1) / 2, the final Q_train if the game ends first) and, on the a_h line, tie: whether the seat's first
// qualifying main-phase decision of its next turn thins. check = n: the first n caught decisions are also tested (see play()).
const deckCount = (g, seat) => g.state.players.find(p => p.id === seat).deck.cards.length;

// Each legal option of g's decision played on a clone (the seat's prompts answered 0 within the turn): { thin, keep, errors },
// the option keys after which the seat's deck is smaller, and the others.
function thinLabels(g, seat, deck, turn) {
  const thin = new Set(), keep = new Set();
  let errors = 0;
  for (const o of g.decision().options) {
    try {
      const g2 = g.clone(), i2 = g2.decision().options.findIndex(x => x.key === o.key);
      g2.step(i2);
      for (let n = 0; n < 50 && !g2.done; n++) {
        const d2 = g2.decision();
        if (!d2 || !d2.prompt || d2.playerId !== seat || g2.state.turn !== turn) break;
        g2.step(0);
      }
      (deckCount(g2, seat) < deck ? thin : keep).add(o.key);
    } catch (e) { errors++; }
  }
  return { thin, keep, errors };
}

// What the seat can see of g (zone sizes, its own hand, boards, discards, prize counts) and, apart, the hidden order (its own
// deck and prizes, the other seat's hand, deck and prizes), both as strings, for the re-deal check.
function seenAndHidden(g, seat) {
  const nm = z => z.cards.map(c => c.fullName);
  const seen = [], hidden = [];
  for (const p of g.state.players) {
    seen.push([p.id, p.deck.cards.length, p.hand.cards.length, p.prizes.map(z => z.cards.length), nm(p.discard),
      [p.active, ...p.bench].map(s => [nm(s.pokemons), nm(s.energies), nm(s.trainers)]), p.id === seat ? nm(p.hand) : null]);
    hidden.push(nm(p.deck), p.prizes.flatMap(nm), p.id === seat ? [] : nm(p.hand));
  }
  return { seen: JSON.stringify(seen), hidden: JSON.stringify(hidden) };
}

function holdCatch(cmd, bySeed) {
  const hb = cmd.holdBranch, caught = [], eligible = { thinned: 0, held: 0 };
  const redeal = (c, r) => (hb.seed ^ Math.imul(c.seed, 0x9e3779b1) ^ Math.imul(c.step + 1, 0x85ebca6b) ^ Math.imul(r + 1, 0xc2b2ae35)) >>> 0;
  const onDecision = (s, answer) => {
    const g = s.env.game, seat = bySeed.get(s.job.seed).iSeat;
    if (s.t.playerId !== seat || g.decision().prompt || s.t.legal.length < 2 || !answer.top) return;
    const deck = deckCount(g, seat), turn = g.state.turn;
    if (deck > 7) return;
    const { thin, keep } = thinLabels(g, seat, deck, turn);
    if (!thin.size || !keep.size) return;
    const opts = s.env.current.options, chosen = opts[answer.action].key, kind = thin.has(chosen) ? 'thinned' : 'held';
    eligible[kind]++;
    const coin = new Rng((hb.seed ^ 0x2545f491 ^ Math.imul(s.job.seed, 0x9e3779b1) ^ Math.imul(g.steps + 1, 0x85ebca6b)) >>> 0).float();
    if (coin >= (kind === 'thinned' ? hb.pThin : hb.pHold) || (hb.max && caught.length >= hb.max)) return;
    const rank = answer.top.filter(a => a >= 0).map(a => opts[a].key);
    const aT = rank.find(k => thin.has(k)), aH = rank.find(k => keep.has(k));
    if (aT === undefined || aH === undefined) return;
    caught.push({ seed: s.job.seed, seat, turn, step: g.steps, kind, deck, chosen, aT, aH, game: g.clone(), decklists: s.env.decklists });
  };
  // Plays lines [{ c (a caught decision), key, seed (the re-deal's, null: none), tie }] in one batched Runner run; one row per line.
  const run = async (lines, agents, name, enc) => {
    const rows = lines.map(() => ({}));
    let q = 0;
    const runner = new Runner(enc, { concurrency: cmd.concurrency || 64, deckoutWin: 1 });
    const onDec = (s, answer) => {
      const L = lines[s.job.tag], g = s.env.game, row = rows[s.job.tag];
      if (s.t.playerId !== L.c.seat) return;
      if (row.v === undefined) row.v = (answer.value + 1) / 2;                 // the seat's first asked decision after the option
      if (L.tie && row.tie === undefined && !g.decision().prompt && g.state.turn > L.c.turn) {
        if (row.tieTurn === undefined) row.tieTurn = g.state.turn;             // the seat's next turn with a main-phase decision
        if (g.state.turn === row.tieTurn && s.t.legal.length >= 2 && deckCount(g, L.c.seat) <= 7) {
          const { thin, keep } = thinLabels(g, L.c.seat, deckCount(g, L.c.seat), g.state.turn);
          if (thin.size && keep.size) row.tie = thin.has(s.env.current.options[answer.action].key) ? 1 : 0;
        }
      }
    };
    const out = await runner.run(() => {
      if (q >= lines.length) return null;
      const i = q++, L = lines[i];
      return { seats: { 1: name, 2: name }, seed: i, tag: i, decklists: L.c.decklists, first: L.key,
               fromGame: () => L.seed === null ? L.c.game.clone() : L.c.game.clone(new Rng(L.seed), L.c.seat) };
    }, agents, { onDecision: onDec });
    for (const r of out.results) {
      const L = lines[r.tag], row = rows[r.tag], w = r.winner, me = L.c.seat;
      row.w = w; row.ending = r.ending; row.error = r.error || null;
      row.q = w === me ? 1 : w === 1 || w === 2 ? 0 : 0.5;
      row.qt = w === me ? (r.ending === 'deck-out' ? 0.5 : 1) : w === 1 || w === 2 ? 0 : 0.5;
      if (row.v === undefined) row.v = row.qt;                                 // the game ended before the seat was asked
    }
    return rows;
  };
  // Returns { eligible, caught, rows: [{ seed, seat, turn, kind, deck, aT, aH, q: {t, h}, qt, v (8 values each, null where a line
  // errored or the option was not on offer in a re-deal), tie (the a_h lines'), errors }], seconds, [check] }. With hb.check the
  // first hb.check caught decisions also give: (a) per re-deal, whether the seat's seen fields differ from the true state's
  // (they must not) and whether the hidden order does (it should); (b) the chosen option played on a plain clone through the
  // Runner against the actual game's winner and ending (finals: seed -> { winner, ending }).
  const play = async (agents, name, enc, finals) => {
    const t0 = Date.now();
    const lines = [];
    caught.forEach((c, ci) => { for (const o of ['t', 'h']) for (let r = 0; r < hb.dets; r++) lines.push({ c, ci, o, r, key: o === 't' ? c.aT : c.aH, seed: redeal(c, r), tie: o === 'h' }); });
    const res = lines.length ? await run(lines, agents, name, enc) : [];
    const rows = caught.map((c, ci) => {
      const m = { seed: c.seed, seat: c.seat, turn: c.turn, kind: c.kind, deck: c.deck, aT: c.aT, aH: c.aH, q: { t: [], h: [] }, qt: { t: [], h: [] },
                  v: { t: [], h: [] }, tie: [], errors: 0 };
      lines.forEach((L, li) => {
        if (L.ci !== ci) return;
        const x = res[li], bad = !!x.error;
        m.errors += bad;
        m.q[L.o][L.r] = bad ? null : x.q; m.qt[L.o][L.r] = bad ? null : x.qt; m.v[L.o][L.r] = bad ? null : +x.v.toFixed(5);
        if (L.o === 'h') m.tie[L.r] = bad || x.tie === undefined ? null : x.tie;
      });
      return m;
    });
    let check;
    if (hb.check) {
      const cs = caught.slice(0, hb.check), a = { n: cs.length, redeals: 0, seenDiff: 0, hiddenChanged: 0 };
      for (const c of cs) {
        const base = seenAndHidden(c.game, c.seat);
        for (let r = 0; r < hb.dets; r++) {
          const d = seenAndHidden(c.game.clone(new Rng(redeal(c, r)), c.seat), c.seat);
          a.redeals++; a.seenDiff += d.seen !== base.seen; a.hiddenChanged += d.hidden !== base.hidden;
        }
      }
      const ls = cs.map(c => ({ c, key: c.chosen, seed: null, tie: false }));
      const rs = ls.length ? await run(ls, agents, name, enc) : [];
      const b = { n: cs.length, match: 0, errors: 0, bad: [] };
      rs.forEach((x, i) => {
        const f = finals.get(cs[i].seed);
        b.errors += !!x.error;
        if (!x.error && f && x.w === f.winner && x.ending === f.ending) b.match++;
        else b.bad.push({ seed: cs[i].seed, step: cs[i].step, line: [x.w, x.ending, x.error], actual: f ? [f.winner, f.ending] : null });
      });
      check = { a, b };
    }
    return { eligible, caught: caught.length, rows, seconds: (Date.now() - t0) / 1000, ...(check ? { check } : {}) };
  };
  return { onDecision, play };
}

// P28 (plan row P28, rl/p28_bench.py; cmd.csBranch = { p, dets, selDets, seed, [max], [check] }, off: nothing runs; evaluation only):
// at the job seat's main-phase decisions where playing Computer Search (an option key starting "trainer|Computer Search") is legal,
// a copy is caught (a seeded coin keeps a share p). play() then plays, on `dets` evaluation re-deals shared by the branches
// (Game.clone with the seat as viewer, one seed per decision and re-deal; greedy on both seats to the game's end through the Runner):
//   n: the policy's own choice (only where it is not Computer Search); b: Computer Search with the policy's own discard and search picks;
//   v: Computer Search with the value's best picks. The value's picks are chosen on `selDets` selection re-deals, whose seeds are odd
//   where the evaluation seeds are even (never equal). Factorized: each discard pair (with the pilot answering the search), then each
//   search target (with the policy's own discard pair), scored by the value at the seat's next asked main-phase decision, (v + 1) / 2,
//   averaged over the selection re-deals; the best of each. A chosen target missing from the deck in an evaluation re-deal falls back
//   to the pilot's own search answer there (counted). The lines are forced by stepping option keys on the re-dealt clone before the
//   Runner takes it (fromGame). Returns { eligible, caught, rows, seconds, [check] }; one row per caught decision:
//   { seed, seat, turn, step, group ('cs': the policy chose it, 'other'), chosen, own: { discard, search }, val: { discard, search },
//     q: { n, b, v } (8 payoffs each, null where a line errored; n null in the 'cs' group), fallbacks, errors (evaluation lines),
//     selErrors, pairs, targets (scored) }. cmd.csBranch.check = n: also, for the first n decisions, the chosen option on a plain clone
//   against the replay's winner and ending, and every decision's evaluation and selection seeds for any equal pair.
const CS_KEY = k => k.startsWith('trainer|Computer Search');
const stepKey = (g, key) => {
  const d = g.decision(), i = d ? d.options.findIndex(o => o.key === key) : -1;
  if (i < 0) throw new Error('option ' + key + ' not on offer');
  g.step(i);
  if (g.error) throw g.error;
};
const hasKey = (g, key) => { const d = g.decision(); return !!d && d.options.some(o => o.key === key); };
const pickKeys = g => g.decision().options.filter(o => o.key.startsWith('pick|')).map(o => o.key);

function csCatch(cmd, bySeed) {
  const cb = cmd.csBranch, caught = [], eligible = { cs: 0, other: 0 };
  const mix = (c, salt, r) => (cb.seed ^ salt ^ Math.imul(c.seed, 0x9e3779b1) ^ Math.imul(c.step + 1, 0x85ebca6b) ^ Math.imul(r + 1, 0xc2b2ae35)) >>> 0;
  const evalSeed = (c, r) => (mix(c, 0x28e1, r) & 0xfffffffe) >>> 0;      // even
  const selSeed = (c, r) => (mix(c, 0x5e1a, r) | 1) >>> 0;                // odd
  const onDecision = (s, answer) => {
    const g = s.env.game, seat = bySeed.get(s.job.seed).iSeat;
    if (s.t.playerId !== seat || g.decision().prompt || s.t.legal.length < 2) return;
    const opts = s.env.current.options, cs = s.t.legal.map(a => opts[a].key).find(CS_KEY);
    if (cs === undefined) return;
    const chosen = opts[answer.action].key, group = CS_KEY(chosen) ? 'cs' : 'other';
    eligible[group]++;
    const coin = new Rng((cb.seed ^ 0x2545f491 ^ Math.imul(s.job.seed, 0x9e3779b1) ^ Math.imul(g.steps + 1, 0x85ebca6b)) >>> 0).float();
    if (coin >= cb.p || (cb.max && caught.length >= cb.max)) return;
    caught.push({ seed: s.job.seed, seat, turn: g.state.turn, step: g.steps, group, chosen, cs, game: g.clone(), decklists: s.env.decklists });
  };
  // Plays lines [{ c, build () -> a Game (throws: the line is an error), stop (stop at the seat's next main-phase decision), onStop }]
  // in one batched Runner run; one row per line: error, q (a game played out), v ((value + 1) / 2 at the stop; q if the game ended first).
  const run = async (lines, agents, name, enc) => {
    const rows = lines.map(() => ({ error: null }));
    let q = 0;
    const runner = new Runner(enc, { concurrency: cmd.concurrency || 64, deckoutWin: 1 });
    const out = await runner.run(() => {
      while (q < lines.length) {
        const i = q++, L = lines[i];
        try {
          const g = L.build();
          return { seats: { 1: name, 2: name }, seed: i, tag: i, decklists: L.c.decklists, fromGame: () => g,
                   ...(L.stop ? { stopAtMain: L.c.seat, onStop: s => { if (L.onStop) L.onStop(s, rows[i]); } } : {}) };
        } catch (e) { rows[i].error = String(e.message || e); }
      }
      return null;
    }, agents, {});
    for (const r of out.results) {
      const row = rows[r.tag], w = r.winner, me = lines[r.tag].c.seat;
      row.error = r.error || null;
      row.w = w; row.ending = r.ending;
      row.q = w === me ? 1 : w === 1 || w === 2 ? 0 : 0.5;
      row.v = r.stopped ? (r.stopped.value + 1) / 2 : row.q;
    }
    return rows;
  };
  const play = async (agents, name, enc, finals) => {
    const t0 = Date.now(), nE = cb.dets, nS = cb.selDets;
    const rows = caught.map(c => ({ seed: c.seed, seat: c.seat, turn: c.turn, step: c.step, group: c.group, chosen: c.chosen, own: null, val: null,
      q: { n: null, b: [], v: [] }, fallbacks: 0, errors: 0, selErrors: 0, pairs: 0, targets: 0 }));
    // Stage 1: the policy's own picks at the true state: the card played, the pilot answering, stopped at the next main-phase decision.
    const own = await run(caught.map(c => ({ c, stop: true,
      build: () => { const g = c.game.clone(); c.h0 = g.history.length; stepKey(g, c.cs); return g; },
      onStop: (s, row) => {
        const ks = s.env.game.history.slice(c.h0 + 1).filter(e => e.p === c.seat && e.pr).map(e => e.k);
        const part = [[]];
        for (const k of ks) { if (k === 'done') part.push([]); else if (k.startsWith('pick|')) part[part.length - 1].push(k); }
        row.picks = { discard: part[0], search: part[1] && part[1].length ? part[1][0] : null, cancelled: ks.includes('cancel') };
      } })), agents, name, enc);
    const live = [];
    caught.forEach((c, ci) => {
      const o = own[ci].picks;
      if (own[ci].error || !o || o.cancelled || o.discard.length !== 2 || !o.search) { rows[ci].errors++; return; }
      rows[ci].own = { discard: o.discard, search: o.search };
      live.push(ci);
    });
    // Stage 2: the selection lines (pairs with the pilot's own search answer; targets with the policy's own discard pair).
    const sel = [];
    for (const ci of live) {
      const c = caught[ci], D0 = rows[ci].own.discard;
      const pairs = new Map();
      try {
        const g0 = c.game.clone();
        stepKey(g0, c.cs);
        for (const X of pickKeys(g0)) {
          const g1 = c.game.clone();
          stepKey(g1, c.cs); stepKey(g1, X);
          for (const Y of pickKeys(g1)) { const p = [X, Y].sort(); pairs.set(p.join('~'), p); }
        }
        pairs.set(D0.slice().sort().join('~'), D0.slice().sort());
      } catch (e) { rows[ci].selErrors++; }
      const P = [...pairs.values()], T = new Map();
      const base = r => { const g = c.game.clone(new Rng(selSeed(c, r)), c.seat); stepKey(g, c.cs); return g; };
      for (let r = 0; r < nS; r++) {
        for (const p of P) sel.push({ c, ci, kind: 'pair', key: p.join('~'), r, stop: true, build: () => { const g = base(r); p.forEach(k => stepKey(g, k)); stepKey(g, 'done'); return g; } });
        try {
          const g = base(r);
          D0.forEach(k => stepKey(g, k)); stepKey(g, 'done');
          for (const t of pickKeys(g)) T.set(t, 1);
          for (const t of pickKeys(g)) sel.push({ c, ci, kind: 'target', key: t, r, stop: true,
            build: () => { const g2 = base(r); D0.forEach(k => stepKey(g2, k)); stepKey(g2, 'done'); stepKey(g2, t); stepKey(g2, 'done'); return g2; } });
        } catch (e) { rows[ci].selErrors++; }
      }
    }
    const sres = sel.length ? await run(sel, agents, name, enc) : [];
    const score = new Map();                       // ci -> { pair: Map(key -> [v]), target: Map(key -> [v]) }
    sel.forEach((L, li) => {
      const x = sres[li], S = score.get(L.ci) || score.set(L.ci, { pair: new Map(), target: new Map() }).get(L.ci), m = S[L.kind];
      if (x.error) { if (L.kind === 'target' || !/not on offer/.test(x.error)) rows[L.ci].selErrors++; return; }
      if (!m.has(L.key)) m.set(L.key, []);
      m.get(L.key).push(x.v);
    });
    const best = (m, ownKey) => {                   // the highest mean; the policy's own on a tie
      let bk = null, bv = -Infinity;
      const mean = a => a.reduce((u, v) => u + v, 0) / a.length;
      for (const [k, a] of m) if (mean(a) > bv + 1e-9 || (k === ownKey && mean(a) >= bv - 1e-9)) { bk = k; bv = mean(a); }
      return bk;
    };
    for (const ci of live) {
      const S = score.get(ci), r = rows[ci];
      if (!S || !S.pair.size || !S.target.size) { r.val = null; continue; }
      r.pairs = S.pair.size; r.targets = S.target.size;
      const own = r.own;
      const bp = best(S.pair, own.discard.slice().sort().join('~'));
      r.val = { discard: bp.split('~'), search: best(S.target, own.search) };
    }
    // Stage 3: the branches on the evaluation re-deals, to the game's end.
    const lines = [];
    for (const ci of live) {
      const c = caught[ci], r = rows[ci];
      if (!r.val) { r.errors++; continue; }
      for (let d = 0; d < nE; d++) {
        const base = () => c.game.clone(new Rng(evalSeed(c, d)), c.seat);
        if (c.group === 'other') lines.push({ c, ci, o: 'n', d, build: () => { const g = base(); stepKey(g, c.chosen); return g; } });
        lines.push({ c, ci, o: 'b', d, build: () => { const g = base(); stepKey(g, c.cs); return g; } });
        lines.push({ c, ci, o: 'v', d, build: () => {
          const g = base();
          stepKey(g, c.cs); r.val.discard.forEach(k => stepKey(g, k)); stepKey(g, 'done');
          if (hasKey(g, r.val.search)) { stepKey(g, r.val.search); stepKey(g, 'done'); } else r.fallbacks++;
          return g;
        } });
      }
    }
    const eres = lines.length ? await run(lines, agents, name, enc) : [];
    for (const ci of live) { if (rows[ci].val) { rows[ci].q.n = caught[ci].group === 'other' ? [] : null; } }
    lines.forEach((L, li) => {
      const x = eres[li], r = rows[L.ci], bad = !!x.error;
      r.errors += bad;
      r.q[L.o][L.d] = bad ? null : x.q;
    });
    // The check: the chosen option on a plain clone against the replay's winner and ending; the two seed sets.
    let check;
    if (cb.check) {
      const cs = caught.slice(0, cb.check), b = { n: cs.length, match: 0, errors: 0, bad: [] };
      const rs = cs.length ? await run(cs.map(c => ({ c, build: () => { const g = c.game.clone(); stepKey(g, c.chosen); return g; } })), agents, name, enc) : [];
      rs.forEach((x, i) => {
        const f = finals.get(cs[i].seed);
        b.errors += !!x.error;
        if (!x.error && f && x.w === f.winner && x.ending === f.ending) b.match++;
        else b.bad.push({ seed: cs[i].seed, step: cs[i].step, line: [x.w, x.ending, x.error], actual: f ? [f.winner, f.ending] : null });
      });
      let overlap = 0, seeds = 0;
      for (const c of caught) {
        const ev = new Set(Array.from({ length: nE }, (_, d) => evalSeed(c, d)));
        for (let r = 0; r < nS; r++) { seeds++; overlap += ev.has(selSeed(c, r)); }
        seeds += ev.size;
      }
      check = { b, seeds: { decisions: caught.length, seeds, overlap } };
    }
    return { eligible, caught: caught.length, rows, seconds: (Date.now() - t0) / 1000, ...(check ? { check } : {}) };
  };
  return { onDecision, play };
}

// P29 (plan row P29, rl/p29_bench.py; cmd.koTrace = true, off: nothing runs; evaluation only, Prize and deck counts only): at the
// first asked main-phase decision (no prompt open) of each own turn of BOTH seats, the seat's Prizes left and deck count are taken and
// every legal option (at most 64) is played on a plain clone of the true state (no re-deal), then the pilot greedy on both seats to the
// end of that turn (a Runner job with first + untilTurnEnd). A line takes a knockout if the seat's Prizes left fall before or at the
// stop (or it wins by Prizes); it is known if the seat's deck count never fell at or before the first observation of the fall (the
// mask hook sees every asked decision, the stop's too), else draw-dependent. play() returns one koTrace per game:
// { [seat]: { turns: [[turn, availKnown, availAny, taken]], prizesLeftEnd, lines, lineErrs, chk: [n, bad] } }; taken: the seat's Prizes
// left fell, by how many, between this turn's first decision and the next caught turn's (or the game's end); chk: the line of the option actually
// played against taken (equal for a greedy game, which the clone replays exactly).
const prizesLeft = (g, seat) => g.state.players.find(p => p.id === seat).prizes.reduce((a, z) => a + z.cards.length, 0);

// P29's line labels (also P31's, koBranchCatch): every key of each caught decision played on a plain clone, then the pilot greedy on both
// seats to the end of the turn. Returns { lines: [{ c, key }], rows: [{ err, minDeck, drop }] }; drop 1: a known knockout, 0: a draw-dependent
// one, undefined: none (see above).
async function koLines(cmd, caught, agents, name, enc) {
  const lines = [];
  caught.forEach(c => c.keys.forEach(key => lines.push({ c, key })));
  const rows = lines.map(L => ({ err: false, minDeck: L.c.d0, drop: undefined }));
  const seenAt = (L, row, g) => {       // known (1) or draw-dependent (0) at the first observed fall of the seat's Prizes left
    const d = deckCount(g, L.c.seat);
    if (d < row.minDeck) row.minDeck = d;
    if (row.drop === undefined && prizesLeft(g, L.c.seat) < L.c.p0) row.drop = row.minDeck >= L.c.d0 ? 1 : 0;
  };
  const runner = new Runner(enc, { concurrency: cmd.concurrency || 64, deckoutWin: cmd.deckoutWin ?? 1,
                                   mask: s => { seenAt(lines[s.job.tag], rows[s.job.tag], s.env.game); return null; } });
  let q = 0;
  const out = await runner.run(() => {
    if (q >= lines.length) return null;
    const i = q++, L = lines[i];
    return { seats: { 1: name, 2: name }, seed: i, tag: i, decklists: L.c.decklists, first: L.key, untilTurnEnd: true,
             fromGame: () => L.c.game.clone() };
  }, agents, {});
  for (const r of out.results) {
    const L = lines[r.tag], row = rows[r.tag];
    if (r.error) { row.err = true; continue; }
    if (row.drop === undefined && (r.prizesLeft[L.c.seat] < L.c.p0 || (r.ending === 'prizes' && r.winner === L.c.seat))) row.drop = row.minDeck >= L.c.d0 ? 1 : 0;
  }
  return { lines, rows };
}

function koCatch(cmd) {
  const caught = [], seen = new Set();
  const onDecision = (s, answer) => {
    const g = s.env.game, seat = s.t.playerId, turn = g.state.turn, id = s.job.seed + '|' + seat + '|' + turn;
    if (g.decision().prompt || seen.has(id)) return;
    seen.add(id);
    const opts = s.env.current.options;
    caught.push({ seed: s.job.seed, seat, turn, p0: prizesLeft(g, seat), d0: deckCount(g, seat), chosen: opts[answer.action].key,
                  keys: [...new Set(opts.map(o => o.key))].slice(0, 64), game: g.clone(), decklists: s.env.decklists });
  };
  const play = async (agents, name, enc, finals) => {
    const t0 = Date.now();
    const { lines, rows } = await koLines(cmd, caught, agents, name, enc);
    const by = new Map(), stats = { turns: caught.length, lines: lines.length, lineErrors: rows.filter(r => r.err).length };
    const turnOf = new Map();             // caught -> { known, any, chosenTook }
    lines.forEach((L, i) => {
      const T = turnOf.get(L.c) || turnOf.set(L.c, { known: 0, any: 0, chosenTook: 0 }).get(L.c), row = rows[i];
      if (row.drop === 1) T.known = 1;
      if (row.drop !== undefined) T.any = 1;
      if (L.key === L.c.chosen && !row.err) T.chosenTook = row.drop !== undefined ? 1 : 0;
      const G = by.get(L.c.seed) || by.set(L.c.seed, {}).get(L.c.seed);
      const S = G[L.c.seat] || (G[L.c.seat] = { turns: [], prizesLeftEnd: 0, lines: 0, lineErrs: 0, chk: [0, 0] });
      S.lines++; S.lineErrs += row.err;
    });
    caught.forEach((c, i) => {            // caught is in play order, so the seat's next turn is the next entry with its seat
      const next = caught.slice(i + 1).find(x => x.seed === c.seed && x.seat === c.seat);
      const end = next ? next.p0 : (finals.get(c.seed) || { prizesLeft: { [c.seat]: c.p0 } }).prizesLeft[c.seat];
      const taken = Math.max(c.p0 - end, 0), T = turnOf.get(c), S = by.get(c.seed)[c.seat];
      S.turns.push([c.turn, T.known, T.any, taken]);
      S.chk[0]++; S.chk[1] += T.chosenTook !== (taken > 0 ? 1 : 0);
    });
    for (const [seed, G] of by) for (const seat of Object.keys(G)) G[seat].prizesLeftEnd = (finals.get(seed) || { prizesLeft: {} }).prizesLeft[seat] ?? 0;
    stats.seconds = (Date.now() - t0) / 1000;
    return { by: seed => by.get(seed) || {}, stats };
  };
  return { onDecision, play };
}

// P31 (plan row P31, rl/p31_bench.py; cmd.koBranch = { targets: { "<job seed>": [[turn, 'declined' | 'taken'], ...] }, dets, seed, search, [check] },
// off: nothing runs; evaluation only): at the job seat's first asked main-phase decision (no prompt) of each target turn, a copy of the true
// state is caught (no re-deal; the same decision koCatch catches). play() then, per decision:
//   1. labels the options as P29 does (koLines); K = the first moves whose line takes a known knockout (drop 1);
//   2. a_take = the move in K the pilot ranks highest (its top 64); a_dec = the move played. A 'declined' decision whose a_dec is in K is
//      counted and skipped. A 'taken' one (a_dec in K, so a_take = a_dec) is the calibration: it is read against a_dec = the pilot's
//      best-ranked move that takes no Prize in its line (the decline it passed up), so that taking is compared with declining;
//   3. runs the search once on the true state (PolicySearchAgent, cmd.koBranch.search = { k, dets, maxSteps, leaf }, CRN) and records its
//      choice and whether it is in K;
//   4. plays a_take and a_dec on `dets` common re-deals (Game.clone with the seat as viewer, one seed per decision and re-deal, as P24's
//      holdCatch) greedy on both seats to the game's end through the Runner: q (win 1, loss 0, draw or cut 0.5), v (the pilot's value at the
//      seat's next asked decision, (v + 1) / 2; q if the game ends first) and the ending.
// Returns { rows, stats, [check] }. One row per caught decision: { seed, seat, turn, kind, p0 (Prizes the seat still needed), gameEnding,
// [skip: 'chosenInK' | 'noRank' | 'notInK' | 'noAlt' | 'labelErr'], a_take, a_dec, K (its size), s, sDeclines, q: { take, dec }, v, end,
// errors }. check = n: the first n decisions' chosen option also on a plain clone to the end, against the replay's winner and ending.
function koBranchCatch(cmd, bySeed) {
  const kb = cmd.koBranch, caught = [], seen = new Set();
  const redeal = (c, r) => (kb.seed ^ Math.imul(c.seed, 0x9e3779b1) ^ Math.imul(c.step + 1, 0x85ebca6b) ^ Math.imul(r + 1, 0xc2b2ae35)) >>> 0;
  const onDecision = (s, answer) => {
    const targets = kb.targets[s.job.seed], g = s.env.game, seat = s.t.playerId, turn = g.state.turn;
    if (!targets || seat !== bySeed.get(s.job.seed).iSeat || g.decision().prompt) return;
    const id = s.job.seed + '|' + turn, T = targets.find(x => x[0] === turn);
    if (!T || seen.has(id)) return;
    seen.add(id);
    const opts = s.env.current.options;
    caught.push({ seed: s.job.seed, seat, turn, kind: T[1], step: g.steps, p0: prizesLeft(g, seat), d0: deckCount(g, seat), chosen: opts[answer.action].key,
                  keys: [...new Set(opts.map(o => o.key))].slice(0, 64), rank: (answer.top || []).filter(a => a >= 0).map(a => opts[a].key),
                  game: g.clone(), decklists: s.env.decklists });
  };
  const play = async (agents, name, enc, finals) => {
    const t0 = Date.now(), { Env } = require('./env.js');
    const { lines: ls, rows: lr } = await koLines(cmd, caught, agents, name, enc);
    const stats = { caught: caught.length, labelLines: ls.length, labelErrs: lr.filter(r => r.err).length, branchLines: 0, branchErrs: 0,
                    searched: 0, searchLines: 0, searchLineErrs: 0 };
    const drop = new Map();                      // caught -> Map(key -> drop of its line)
    const err = new Set();
    ls.forEach((L, i) => {
      const m = drop.get(L.c) || drop.set(L.c, new Map()).get(L.c);
      if (lr[i].err) err.add(L.c); else m.set(L.key, lr[i].drop);
    });
    const finalOf = seed => finals.get(seed) || {};
    const rows = caught.map(c => {
      const m = drop.get(c), row = { seed: c.seed, seat: c.seat, turn: c.turn, kind: c.kind, p0: c.p0, gameEnding: finalOf(c.seed).ending, errors: 0 };
      const K = new Set([...m].filter(([, d]) => d === 1).map(([k]) => k));
      row.K = K.size;
      row.take = c.rank.find(k => K.has(k));
      if (err.has(c)) row.skip = 'labelErr';
      else if (row.take === undefined) row.skip = 'noRank';
      else if (c.kind === 'declined' && K.has(c.chosen)) row.skip = 'chosenInK';
      else if (c.kind === 'taken' && !K.has(c.chosen)) row.skip = 'notInK';
      else {
        row.a_take = row.take;
        row.a_dec = c.chosen;
        if (c.kind === 'taken') {
          row.a_dec = c.rank.find(k => m.has(k) && m.get(k) === undefined);
          if (row.a_dec === undefined) row.skip = 'noAlt';
        }
      }
      delete row.take;
      return row;
    });
    const live = caught.map((c, i) => i).filter(i => !rows[i].skip);
    // 3. The search at the true state, a few decisions at a time (each search holds up to k x dets copies).
    const sc = kb.search || {};
    for (let a = 0; a < live.length; a += 4) {
      await Promise.all(live.slice(a, a + 4).map(async i => {
        const c = caught[i], r = rows[i];
        try {
          const env = new Env(enc, { u8: true });
          env.game = c.game.clone(); env.decklists = c.decklists;
          const t = env.observe();
          const sa = new PolicySearchAgent(new RemotePilot(0, sc.k || 64), enc, { k: sc.k || 64, dets: sc.dets || 4, maxSteps: sc.maxSteps || 40, crn: true,
            leaf: sc.leaf || 'minus', seed: (kb.seed ^ Math.imul(c.seed, 0x9e3779b1) ^ Math.imul(c.step + 1, 0x85ebca6b)) >>> 0 });
          const out = await sa.act([{ obs: t.obs, legal: t.legal, env }]);
          r.s = env.current.options[out[0].action].key;
          const K = [...drop.get(c)].filter(([, d]) => d === 1).map(([k]) => k);
          r.sDeclines = !K.includes(r.s);
          stats.searched++; stats.searchLines += sa.stats.lines; stats.searchLineErrs += sa.stats.lineErrors;
        } catch (e) { r.errors++; r.sError = String(e.message || e); }
      }));
    }
    // 4. The branches on the common re-deals, to the game's end.
    const brs = [];
    for (const i of live) for (const o of ['take', 'dec']) for (let d = 0; d < kb.dets; d++) brs.push({ i, o, d, key: rows[i]['a_' + o], seed: redeal(caught[i], d) });
    const run = async lines => {
      const out = lines.map(() => ({}));
      let q = 0;
      const runner = new Runner(enc, { concurrency: cmd.concurrency || 64, deckoutWin: 1 });
      const onDec = (s, answer) => {
        if (s.t.playerId === lines[s.job.tag].c.seat && out[s.job.tag].v === undefined) out[s.job.tag].v = (answer.value + 1) / 2;   // as P24
      };
      const res = await runner.run(() => {
        if (q >= lines.length) return null;
        const i = q++, L = lines[i];
        return { seats: { 1: name, 2: name }, seed: i, tag: i, decklists: L.c.decklists, first: L.key,
                 fromGame: () => L.seed === null ? L.c.game.clone() : L.c.game.clone(new Rng(L.seed), L.c.seat) };
      }, agents, { onDecision: onDec });
      for (const r of res.results) {
        const row = out[r.tag], me = lines[r.tag].c.seat, w = r.winner;
        row.w = w; row.ending = r.ending; row.error = r.error || null;
        row.q = w === me ? 1 : w === 1 || w === 2 ? 0 : 0.5;
        if (row.v === undefined) row.v = row.q;
      }
      return out;
    };
    const res = brs.length ? await run(brs.map(b => ({ ...b, c: caught[b.i] }))) : [];
    for (const i of live) rows[i].q = { take: [], dec: [] }, rows[i].v = { take: [], dec: [] }, rows[i].end = { take: [], dec: [] };
    brs.forEach((b, li) => {
      const x = res[li], r = rows[b.i], bad = !!x.error;
      stats.branchLines++; stats.branchErrs += bad; r.errors += bad;
      r.q[b.o][b.d] = bad ? null : x.q; r.v[b.o][b.d] = bad ? null : +x.v.toFixed(5); r.end[b.o][b.d] = bad ? null : x.ending;
    });
    let check;
    if (kb.check) {                             // the chosen option on a plain clone against the replay's winner and ending
      const cs = caught.slice(0, kb.check), b = { n: cs.length, match: 0, errors: 0, bad: [] };
      const rs = cs.length ? await run(cs.map(c => ({ c, key: c.chosen, seed: null }))) : [];
      rs.forEach((x, i) => {
        const f = finalOf(cs[i].seed);
        b.errors += !!x.error;
        if (!x.error && x.w === f.winner && x.ending === f.ending) b.match++;
        else b.bad.push({ seed: cs[i].seed, step: cs[i].step, line: [x.w, x.ending, x.error], actual: [f.winner, f.ending] });
      });
      check = b;
    }
    stats.seconds = (Date.now() - t0) / 1000;
    return { rows, stats, ...(check ? { check } : {}) };
  };
  return { onDecision, play };
}

// Plays the listed games and reports each one's result (rl/gpu_matrix.py, rl/metagame.py). Deck i is
// piloted by model slot cmd.slots[i], or by slot 0 in both seats. With cmd.out, both seats' decisions
// are recorded and written there.
async function games(cmd) {
  const t0 = Date.now();
  const encoding = cmd.encoding || 'tokens';
  const enc = encoding === 'tokens' ? tokens : identity;
  if (cmd.slotEnc && (cmd.judgeSearch || cmd.probe)) throw new Error('slotEnc is not supported with judgeSearch or probe');
  const agents = {};
  // A recorded seat plays as 'r<slot>', an unrecorded one as 'o<slot>': the same model slot, but only the
  // 'r' names are recorded.
  const pilot = (i, rec) => {
    const slot = cmd.slots ? cmd.slots[i] : 0;
    const name = (rec ? 'r' : 'o') + slot;
    if (!agents[name]) agents[name] = new RemoteAgent(slot, encoding, !!cmd.greedy, cmd.policyLog || cmd.holdBranch || cmd.koBranch || cmd.p33Branch ? 64 : null);   // policyLog, holdBranch, koBranch, p33Branch: below
    return name;
  };
  // C138: cmd.loopSearch = { k, dets, maxSteps, seed }; a job with lsearch: true has both seats played by LoopSearchAgent, as
  // 'lsr<slot>' when recorded and 'lso<slot>' when not. Off (no loopSearch): nothing changes.
  const ls = cmd.loopSearch || null;
  const lsName = (slot, rec) => {
    const name = 'ls' + (rec ? 'r' : 'o') + slot;
    if (!agents[name]) agents[name] = new LoopSearchAgent(new RemoteAgent(slot, encoding, false),
      new PolicySearchAgent(new RemotePilot(slot, ls.k || 3), tokens, { k: ls.k || 3, dets: ls.dets || 2, maxSteps: ls.maxSteps || 40,
        seed: (ls.seed || 0) + slot, crn: true, horizon: 1, trainerOnly: true, allTrainers: true }));
    return name;
  };
  let k = 0;
  // judgeSearch (log #148): the jobs with "search" go to their own Runner below, the rest to the plain one as before.
  const js = cmd.judgeSearch || null;
  const plainJobs = js ? cmd.jobs.filter(j => !j.search) : cmd.jobs;
  // A job with bot: "simplebot" has deck j played by SimpleBot instead of a model (pilots with memory, which have no
  // ONNX export, against SimpleBot; log #76).
  // F0: "tbot" (T-bot, env/agents.js) beside it; a job with botI has deck i (not j) played by that bot.
  const bots = { simplebot: () => new SimpleBotAgent(), tbot: () => new TBotAgent() };
  const nextJob = () => {
    if (k >= plainJobs.length) return null;
    const job = plainJobs[k++];
    const [ia, ib] = job.iSeat === 1 ? [job.i, job.j] : [job.j, job.i];
    const [a, b] = [cmd.decks[ia], cmd.decks[ib]];
    const rec = !!cmd.out && job.rec !== false;
    const seat = i => {
      if (job.lsearch && ls) return lsName(cmd.slots ? cmd.slots[i] : 0, rec);   // C138: a searched game, both seats
      const bn = job.bot && i === job.j ? job.bot : job.botI && i === job.i ? job.botI : null;
      if (!bn) return pilot(i, rec);
      if (!agents['bot:' + bn]) agents['bot:' + bn] = bots[bn]();
      return 'bot:' + bn;
    };
    return { deckA: a.cards, deckB: b.cards, deckName: a.name, deckBName: b.name, seed: job.seed,
             seats: { 1: seat(ia), 2: seat(ib) },
             ...seatEnc(cmd, { 1: cmd.slots ? cmd.slots[ia] : 0, 2: cmd.slots ? cmd.slots[ib] : 0 }) };
  };
  const recorded = new Set();
  for (const s of new Set(cmd.slots || [0])) recorded.add(pilot(cmd.slots ? cmd.slots.indexOf(s) : 0, true));
  if (ls) for (const s of new Set(cmd.slots || [0])) recorded.add('lsr' + s);   // C138: recorded searched games (C138-S)
  // drawMask (C206, runs/probe/C206-draw-mask-price/record.md; evaluation only, off: nothing changes): { n, names, dry }. At a
  // main-phase decision (no prompt) whose acting player's deck holds n cards or fewer, the plays of the named Trainers (bare
  // names) are not offered to either seat; dry counts the decisions it would mask without masking (the M0 control). A mask
  // that would leave no option masks nothing and is counted (empty, the record's kill).
  const dm = cmd.drawMask || null;
  const dmS = dm ? { asked: 0, main: 0, low: 0, masked: 0, removed: 0, empty: 0 } : null;
  const dmNames = dm ? new Set(dm.names) : null;
  const dmMask = !dm ? null : s => {
    dmS.asked++;
    const g = s.env.game;
    if (g.decision().prompt) return null;
    dmS.main++;
    const me = g.state.players.find(p => p.id === s.t.playerId);
    if (!me || me.deck.cards.length > dm.n) return null;
    dmS.low++;
    const opts = s.env.current.options;               // options[k] is legal[k]'s option (env/env.js), either encoding
    const keep = s.t.legal.filter((a, k) => !(opts[k].key.startsWith('trainer|') && dmNames.has(opts[k].key.split('|')[1].replace(/ [A-Z0-9]+$/, ''))));
    if (keep.length === s.t.legal.length) return null;
    if (!keep.length) { dmS.empty++; return null; }
    dmS.masked++; dmS.removed += s.t.legal.length - keep.length;
    return dm.dry ? null : keep;
  };
  // trainerMask (F0, evaluation only; opt-in { deck: 0 | 1 }, off: nothing changes): the seat holding that job deck (deck 0 is job.i,
  // at seat iSeat) is offered only its non-Trainer legal options whenever one exists; plays counts that seat's chosen 'trainer|' options.
  const tm = cmd.trainerMask || null;
  const tmS = tm ? { asked: 0, masked: 0, empty: 0, plays: 0 } : null;
  const tmJobs = tm ? new Map(cmd.jobs.map(j => [j.seed, j])) : null;
  const tmSeat = s => { const j = tmJobs.get(s.job.seed); return tm.deck === 0 ? j.iSeat : 3 - j.iSeat; };
  const tmMask = !tm ? dmMask : s => {
    const base = dmMask ? dmMask(s) : null, legal = base || s.t.legal;
    if (s.t.playerId !== tmSeat(s)) return base;
    tmS.asked++;
    const opts = s.env.current.options;
    const keep = legal.filter(a => !opts[a].key.startsWith('trainer|'));
    if (keep.length === legal.length) return base;
    if (!keep.length) { tmS.empty++; return base; }
    tmS.masked++;
    return keep;
  };
  const runner = new Runner(enc, { concurrency: cmd.concurrency || 64, deckoutWin: cmd.deckoutWin ?? 1,
                                   maxTurns: cmd.maxTurns || 0, roundTurns: cmd.roundTurns || 0, mask: tmMask });
  // Searched games (log #148): both seats of deck i's model slot played by PolicySearchAgent (k candidates from the slot's
  // top k, dets re-dealt copies each, lines greedy to the end of the turn, scored by the slot's value), in a second Runner
  // run alongside the plain one (a Runner waits for every agent's answer each step, so a search's many line requests
  // would hold up the plain games), under the same turn limit, never recorded.
  const searchJobs = js ? cmd.jobs.filter(j => j.search) : [];
  const jsAll = js;
  let sOut = null, sSeconds = 0;
  const searchers = {};
  const searchRun = async () => {
    if (encoding !== 'tokens') throw new Error('judgeSearch needs the token encoding');
    const s0 = Date.now();
    let q = 0;
    const nextSearch = () => {
      if (q >= searchJobs.length) return null;
      const job = searchJobs[q++];
      const [ia, ib] = job.iSeat === 1 ? [job.i, job.j] : [job.j, job.i];
      const [a, b] = [cmd.decks[ia], cmd.decks[ib]];
      const seat = i => {
        const slot = cmd.slots ? cmd.slots[i] : 0;
        if (!searchers['s' + slot]) {
          const js = { ...jsAll, ...((jsAll.bySlot || {})[slot] || {}) };          // C143: a slot's own search settings
          searchers['s' + slot] = new PolicySearchAgent(new RemotePilot(slot, js.k || 4), tokens,
            { k: js.k || 4, dets: js.dets || 4, maxSteps: js.maxSteps || 40, seed: (js.seed || 0) + slot, crn: !!js.crn,
              trainerOnly: !!js.trainerOnly, includeTrainer: !!js.includeTrainer,     // C122's options, off by default
              score: js.score || 'value',                                             // C132's "prizes" score, off by default
              horizon: js.horizon || 1, lineOpponent: js.lineOpponent || null,        // C132b's horizon and line opponent
              searchKey: js.searchKey || null, allTrainers: !!js.allTrainers,       // C136's trigger; C138's candidate rule
              trace: !!js.trace,                                                      // C202 Amendment 3's rule-9 check
              leaf: js.leaf || 'minus',                                               // V4: the leaf's side (env/agents.js)
              // P3: a path stem; this worker appends its searched roots' lines to <stem>-<pid>.jsonl (env/agents.js rootLog)
              rootLog: js.rootLog ? (o => fs.appendFileSync(`${js.rootLog}-${process.pid}.jsonl`, JSON.stringify(o) + String.fromCharCode(10))) : null });
        }
        return 's' + slot;
      };
      return { deckA: a.cards, deckB: b.cards, deckName: a.name, deckBName: b.name, seed: job.seed, seats: { 1: seat(ia), 2: seat(ib) } };
    };
    const sRunner = new Runner(enc, { concurrency: js.concurrency || cmd.concurrency || 64,
                                      deckoutWin: cmd.deckoutWin ?? 1, maxTurns: cmd.maxTurns || 0, roundTurns: cmd.roundTurns || 0 });
    // deckTrace (plan row D8o, opt-in) and koTrace (P29): the searched games traced too; onDecSearch is defined below and set before searchRun is called
    const o = await sRunner.run(nextSearch, searchers, { record: new Set(), ...(cmd.deckTrace || cmd.koTrace ? { onDecision: onDecSearch } : {}) });
    sSeconds = (Date.now() - s0) / 1000;
    return o;
  };
  let out;
  const pc = probeCatch(cmd, enc);                     // soft search targets on the recorded decisions (log #169)
  // trainerPlay (C160; opt-in, off: nothing runs): per game and seat-turn, the Trainers with a play legal at a main-phase decision
  // and those played, by bare name; each game's result row then carries tplay { name: [turns legal, turns played] }.
  const tp = cmd.trainerPlay ? new Map() : null;
  const EC = tp ? require('./engine.js').C.EnergyCard : null;
  const bare = o => o.key.split('|')[1].replace(/ [A-Z0-9]+$/, '');
  const onDec = !tp ? pc.onDecision : (s, answer, k) => {
    if (!s.env.game.decision().prompt) {
      const opts = s.env.current.options, t = s.env.game.state.turn + '|' + s.t.playerId;
      const g = tp.get(s.job.seed) || tp.set(s.job.seed, new Map()).get(s.job.seed);
      const fresh = !g.has(t);
      const T = g.get(t) || g.set(t, { held: new Set(), played: new Set() }).get(t);
      // C199 rule 9 (research, #1018): starvation against misplay. noE: no Energy in hand at the turn's first main-phase
      // decision; atk / atkUnused: attacked, or passed with an attack legal; trE: own discard's Energy count change from
      // a Trainer's play to the next main-phase decision (its costs and effects, e.g. Oak's discard).
      const st = s.env.game.state, me = st.players[st.activePlayer];
      const discE = me.discard.cards.filter(c => c instanceof EC).length;
      if (fresh) T.noE = !me.hand.cards.some(c => c instanceof EC);
      T.deck = me.deck.cards.length;                   // C204: the seat's deck size at its latest main-phase decision this turn
      if (T.pend) { (T.trE = T.trE || []).push([T.pend[0], discE - T.pend[1]]); T.pend = null; }
      for (const a of s.t.legal) if (opts[a].key.startsWith('trainer|')) T.held.add(bare(opts[a]));
      const o = opts[answer.action];
      if (o && o.key.startsWith('trainer|')) { T.played.add(bare(o)); T.pend = [bare(o), discE]; }
      if (o && o.key.startsWith('attack|')) T.atk = true;
      if (o && o.key === 'pass' && s.t.legal.some(a => opts[a].key.startsWith('attack|'))) T.atkUnused = true;
      if (cmd.trainerPlayTrace) fs.appendFileSync(cmd.trainerPlayTrace, JSON.stringify({ seed: s.job.seed, t,   // C160's acceptance
        legal: s.t.legal.map(a => opts[a].key), chosen: o ? o.key : null }) + '\n');
    }
    if (pc.onDecision) pc.onDecision(s, answer, k);
  };
  const tplay = seed => {
    const c = {};
    for (const T of (tp.get(seed) || new Map()).values()) {
      for (const n of T.held) { c[n] = c[n] || [0, 0]; c[n][0]++; c[n][1] += T.played.has(n) ? 1 : 0; }
    }
    return c;
  };
  const tplaySeat = seed => {                         // C199's rule-9 check: the same counts, by seat (the key is turn|playerId)
    const c = {};
    for (const [t, T] of (tp.get(seed) || new Map()).entries()) {
      const p = t.split('|')[1], s = c[p] = c[p] || {};
      for (const n of T.held) { s[n] = s[n] || [0, 0]; s[n][0]++; s[n][1] += T.played.has(n) ? 1 : 0; }
    }
    return c;
  };
  const turnSeat = seed => {                          // C199 rule 9: per seat, own turns, noE, atk, atkUnused, trE {name: [plays, +E, net E]}
    const c = {};
    for (const [t, T] of (tp.get(seed) || new Map()).entries()) {
      const p = t.split('|')[1], s = c[p] = c[p] || { turns: 0, noE: 0, atk: 0, atkUnused: 0, trE: {}, lastTurn: -1, deckEnd: null };
      s.turns++; s.noE += T.noE ? 1 : 0; s.atk += T.atk ? 1 : 0; s.atkUnused += T.atkUnused ? 1 : 0;
      const tn = Number(t.split('|')[0]);              // C204: deck left at the seat's last own turn
      if (tn > s.lastTurn) { s.lastTurn = tn; s.deckEnd = T.deck; }
      for (const [n, d] of T.trE || []) { const e = s.trE[n] = s.trE[n] || [0, 0, 0]; e[0]++; e[1] += Math.max(d, 0); e[2] += d; }
    }
    return c;
  };
  // watch (plan row D1, rl/pair_bench.py; opt-in, off: nothing runs): card full names. Each plain game's result then carries
  // watched { seat: n }, the copies of those names still in that seat's deck or face-down Prizes at the game's last asked decision.
  const wt = cmd.watch ? { names: new Set(cmd.watch), by: new Map() } : null;
  const onDecW = !wt ? onDec : (s, answer, k) => {
    const c = {};
    for (const p of s.env.game.state.players) c[p.id] = [p.deck, ...p.prizes].reduce((n, z) => n + z.cards.filter(x => wt.names.has(x.fullName)).length, 0);
    wt.by.set(s.job.seed, c);
    if (onDec) onDec(s, answer, k);
  };
  // policyLog (plan row P0, rl/policy_mass.py; opt-in, off: nothing runs): a file. The plain games' pilots then ask for their top-64
  // reply (the same move is played), and each main-phase decision with two or more legal options appends one JSON line: seed, seat,
  // game turn, the acting player's deck and hand sizes, every legal option's key with the policy's probability (best first; the
  // first 64), and the option played.
  const pl = cmd.policyLog || null;
  const onDecP = !pl ? onDecW : (s, answer, k) => {
    if (!s.env.game.decision().prompt && s.t.legal.length >= 2 && answer.top && answer.topLp) {
      const opts = s.env.current.options, me = s.env.game.state.players.find(p => p.id === s.t.playerId);
      fs.appendFileSync(pl, JSON.stringify({ seed: s.job.seed, seat: s.t.playerId, turn: s.env.game.state.turn, deck: me.deck.cards.length,
        hand: me.hand.cards.length, n: s.t.legal.length, opts: answer.top.map((a, i) => [opts[a].key, +Math.exp(answer.topLp[i]).toFixed(5)]),
        played: opts[answer.action].key }) + '\n');
    }
    if (onDecW) onDecW(s, answer, k);
  };
  const bySeed = new Map(cmd.jobs.map(j => [j.seed, j]));
  // deckTrace (plan row P23, rl/p23_bench.py; opt-in, off: nothing runs; evaluation only, deck counts only): for each plain game's
  // job seat (iSeat), (1) reach7: an asked decision with its deck at 7 cards or fewer; (2) thinPlays: main-phase moves after which
  // its own deck was smaller (at the seat's next main-phase decision this turn, or the opponent's next decision; a later turn's
  // draw discards it), bucketed by the deck before [<=7, 8-15, >=16], and thin7; (3) at main-phase decisions with deck <= 7, each
  // option played out on a clone (its prompts answered 0): restraint [decisions with a thinning and a non-thinning option,
  // those where the chosen option thins], turns7 [turns with a thinning option, those where no chosen move thinned]; (4) probes, probeErrors.
  const dt = cmd.deckTrace ? new Map() : null;
  const deckOf = (g, seat) => g.state.players.find(p => p.id === seat).deck.cards.length;
  const onDecT = !dt ? onDecP : (s, answer, k) => {
    const seat = bySeed.get(s.job.seed).iSeat, g = s.env.game, dec = g.decision(), turn = g.state.turn;
    const T = dt.get(s.job.seed) || dt.set(s.job.seed, { reach7: 0, thinPlays: [0, 0, 0], thin7: 0, restraint: [0, 0], probes: 0,
      probeErrors: 0, turns: new Map(), pend: null }).get(s.job.seed);
    const mine = s.t.playerId === seat, main = !dec.prompt, deck = deckOf(g, seat);
    if (T.pend && (main || !mine)) {                   // the pending move's result: counted unless a later turn's own draw came first
      if (!mine || T.pend.turn === turn) {
        if (deckOf(g, seat) < T.pend.deck) {
          T.thinPlays[T.pend.deck <= 7 ? 0 : T.pend.deck <= 15 ? 1 : 2]++;
          if (T.pend.deck <= 7) T.thin7 = 1;
        }
      }
      T.pend = null;
    }
    if (mine && deck <= 7) T.reach7 = 1;
    if (mine && main) {
      T.pend = { deck, turn };
      if (deck <= 7 && s.t.legal.length >= 2) {
        const chosen = s.env.current.options[answer.action].key, thin = new Set(), keep = new Set();
        for (const o of dec.options) {
          T.probes++;
          try {
            const g2 = g.clone(), i2 = g2.decision().options.findIndex(x => x.key === o.key);
            g2.step(i2);
            for (let n = 0; n < 50 && !g2.done; n++) {
              const d2 = g2.decision();
              if (!d2 || !d2.prompt || d2.playerId !== seat || g2.state.turn !== turn) break;
              g2.step(0);
            }
            (deckOf(g2, seat) < deck ? thin : keep).add(o.key);
          } catch (e) { T.probeErrors++; }
        }
        const tt = T.turns.get(turn) || T.turns.set(turn, [0, 0]).get(turn);
        if (thin.size) tt[0] = 1;
        if (thin.has(chosen)) tt[1] = 1;
        if (thin.size && keep.size) { T.restraint[0]++; T.restraint[1] += thin.has(chosen) ? 1 : 0; }
      }
    }
    if (onDecP) onDecP(s, answer, k);
  };
  const dtrace = seed => {
    const T = dt.get(seed) || { reach7: 0, thinPlays: [0, 0, 0], thin7: 0, restraint: [0, 0], probes: 0, probeErrors: 0, turns: new Map() };
    const ts = [...T.turns.values()].filter(v => v[0]);
    return { reach7: T.reach7, thinPlays: T.thinPlays, thin7: T.thin7, restraint: T.restraint, turns7: [ts.length, ts.filter(v => !v[1]).length],
             probes: T.probes, probeErrors: T.probeErrors };
  };
  const hold = cmd.holdBranch ? holdCatch(cmd, bySeed) : null;      // P24: chained like the hooks above
  const onDecH0 = !hold ? onDecT : (s, answer, k) => { if (onDecT) onDecT(s, answer, k); hold.onDecision(s, answer); };
  const tc = cmd.trainerCheck ? trainerCheck(cmd, tokens) : null;      // P25 (env/trainer_check.js): chained like the hooks above
  const onDecH = !tc ? onDecH0 : (s, answer, k) => { if (onDecH0) onDecH0(s, answer, k); tc.onDecision(s, answer, k); };
  const sd = cmd.stateDump ? stateDump(cmd) : null;      // P26 (env/state_dump.js): chained like the hooks above
  const onDecS = !sd ? onDecH : (s, answer, k) => { if (onDecH) onDecH(s, answer, k); sd.onDecision(s, answer); };
  const tsr = cmd.trainerSearch ? trainerSearch(cmd, enc, bySeed) : null;      // P27 (env/trainer_search.js): chained like the hooks above
  const onDecR = !tsr ? onDecS : (s, answer, k) => { if (onDecS) onDecS(s, answer, k); tsr.onDecision(s, answer); };
  const csb = cmd.csBranch ? csCatch(cmd, bySeed) : null;      // P28: chained like the hooks above
  const onDecC = !csb ? onDecR : (s, answer, k) => { if (onDecR) onDecR(s, answer, k); csb.onDecision(s, answer); };
  const kt = cmd.koTrace ? koCatch(cmd) : null;      // P29: chained after the last hook; the searched games get it with deckTrace's
  const onDecK = !kt ? onDecC : (s, answer, k) => { if (onDecC) onDecC(s, answer, k); kt.onDecision(s, answer); };
  const kbr = cmd.koBranch ? koBranchCatch(cmd, bySeed) : null;      // P31: chained after P29's
  const onDecB = !kbr ? onDecK : (s, answer, k) => { if (onDecK) onDecK(s, answer, k); kbr.onDecision(s, answer); };
  const p33 = cmd.p33Branch ? p33Branch(cmd, enc, bySeed) : null;      // P33 (env/p33_branch.js): chained after P31's
  const onDecP33 = !p33 ? onDecB : (s, answer, k) => { if (onDecB) onDecB(s, answer, k); p33.onDecision(s, answer); };
  const onDecT2 = !tm ? onDecP33 : (s, answer, k) => {       // F0: the masked seat's chosen Trainer plays (must be 0)
    if (onDecP33) onDecP33(s, answer, k);
    if (s.t.playerId === tmSeat(s) && s.env.current.options[answer.action].key.startsWith('trainer|')) tmS.plays++;
  };
  const onDecSearch = (s, answer, k) => { if (cmd.deckTrace) onDecT(s, answer, k); if (kt) kt.onDecision(s, answer); };
  if (searchJobs.length) [out, sOut] = await Promise.all([runner.run(nextJob, agents, { record: cmd.out ? recorded : new Set(), onDecision: onDecT2 }), searchRun()]);
  else out = await runner.run(nextJob, agents, { record: cmd.out ? recorded : new Set(), onDecision: onDecT2 });
  const trainerSearchOut = tsr ? await tsr.search(RemotePilot, PolicySearchAgent) : null;
  const holdBranch = hold ? await hold.play({ h0: new RemoteAgent(0, encoding, true) }, 'h0', enc, new Map(out.results.map(r => [r.seed, { winner: r.winner, ending: r.ending }]))) : null;
  const csBranch = csb ? await csb.play({ h0: new RemoteAgent(0, encoding, true) }, 'h0', enc, new Map(out.results.map(r => [r.seed, { winner: r.winner, ending: r.ending }]))) : null;
  const koOut = kt ? await kt.play({ h0: new RemoteAgent(0, encoding, true) }, 'h0', enc, new Map([...out.results, ...(sOut ? sOut.results : [])].map(r => [r.seed, r]))) : null;
  const koBranch = kbr ? await kbr.play({ h0: new RemoteAgent(0, encoding, true) }, 'h0', enc, new Map(out.results.map(r => [r.seed, r]))) : null;
  const p33Out = p33 ? await p33.play({ h0: new RemoteAgent(0, encoding, true) }, 'h0', enc, new Map(out.results.map(r => [r.seed, r])), RemotePilot, PolicySearchAgent) : null;
  const probes = cmd.out ? await pc.search() : undefined;
  if (cmd.out) fs.writeFileSync(cmd.out, packRollout(out.rec, 0, { encoding, actionSize: enc.MAX_CAND }));
  const row = (r, extra) => {
    const job = bySeed.get(r.seed);
    return { i: job.i, j: job.j, iSeat: job.iSeat, seed: job.seed, winner: r.winner, ending: r.ending, turns: r.turns,
             prizesLeft: r.prizesLeft, steps: r.steps, error: r.error, ...(r.roundT !== undefined ? { roundT: r.roundT } : {}),
             ...(tp && !extra.search ? { tplay: tplay(r.seed), tplaySeat: tplaySeat(r.seed), turnSeat: turnSeat(r.seed) } : {}),
             ...(wt && !extra.search ? { watched: wt.by.get(r.seed) || null } : {}),
             ...(dt ? { deckTrace: dtrace(r.seed) } : {}), ...(koOut ? { koTrace: koOut.by(r.seed) } : {}), ...extra };          // searched games traced too (D8o)
  };
  const results = out.results.map(r => row(r, {}));
  if (sOut) results.push(...sOut.results.map(r => row(r, { search: true })));
  const searchStats = js ? Object.values(searchers).reduce((a, s) => {
    for (const q of Object.keys(a)) if (q !== 'seconds' && typeof a[q] === 'number') a[q] += s.stats[q] || 0;
    for (const q of ['lineSteps', 'cappedKeys']) if (s.stats[q]) {                  // C202's trace: counts merged by key
      a[q] = a[q] || {};
      for (const [k, v] of Object.entries(s.stats[q])) a[q][k] = (a[q][k] || 0) + v;
    }
    return a;
  }, { searches: 0, changed: 0, lines: 0, lineErrors: 0, capped: 0, seconds: sSeconds, leafOwn: 0, leafOther: 0,   // D8p: where leaves fall
       cands: 0, opt9: 0, opt13: 0, opt17: 0, opt25: 0, leafBoth: 0, leafDiffer: 0,                 // V4's counters (env/agents.js)
       ...(js.score === 'prizes' ? { pCmp: 0, pChosen: 0, pValue: 0, pWorse: 0 } : {}),            // C132's check
       ...(js.lineOpponent ? { oppActs: 0, oppBad: 0 } : {}) }) : null;                            // C132b's check
  return { ok: true, games: results.length, seconds: (Date.now() - t0) / 1000, results,
           ...(cmd.out ? { out: cmd.out, transitions: out.rec.action.length } : {}), ...(js ? { searchStats } : {}),
           ...(dmS ? { drawMask: dmS } : {}),                                                   // C206's counters
           ...(tmS ? { trainerMask: tmS } : {}),                                                // F0's counters
           ...(agents['bot:tbot'] ? { tbotStats: agents['bot:tbot'].stats } : {}),              // F0: T-bot's counts
           ...(ls ? { loopSearch: Object.entries(agents).filter(([n]) => n.startsWith('ls')).reduce((a, [, x]) => ({
             decisions: a.decisions + x.stats.decisions, searched: a.searched + x.stats.searched,
             changed: a.changed + x.searcher.stats.changed, lines: a.lines + x.searcher.stats.lines,
             lineErrors: a.lineErrors + x.searcher.stats.lineErrors, capped: a.capped + x.searcher.stats.capped }),
             { decisions: 0, searched: 0, changed: 0, lines: 0, lineErrors: 0, capped: 0 }) } : {}),
           ...(probes ? { probes } : {}), ...(holdBranch ? { holdBranch } : {}), ...(csBranch ? { csBranch } : {}), ...(koOut ? { koStats: koOut.stats } : {}), ...(koBranch ? { koBranch } : {}), ...(tc ? { trainerCheck: tc.result() } : {}),
           ...(trainerSearchOut ? { trainerSearch: trainerSearchOut } : {}), ...(p33Out ? { p33Branch: p33Out } : {}) };
}

// Ground-truth action values for the credit diagnostic (notes/scripts/credit_diag.py, log #75); evaluation only.
// Phase 1 plays cmd.jobs (as `games`) with model slot 0 sampling in both seats and records every asked decision of
// both seats to cmd.out. At a main-phase decision (no prompt open) with two or more options it takes a probe with
// probability probeP, at most maxProbes a game: a copy of the game as it stands. Phase 2 plays each probed option
// `rollouts` times to the end of the game, each from a fresh copy (the hidden cards where they are, fresh
// randomness from then on), slot 0 sampling in both seats: Q^pi of the option. An option list longer than
// maxOptions is cut to the option played plus a random sample of the others. A line's result, from the deciding
// player's side, is the reward training pays (win 1, by deck-out deckoutWin, loss -1, draw or cut 0).
const LAMS = [0, 0.5, 0.8, 0.9, 0.95, 0.98, 0.99, 1];

async function qprobe(cmd) {
  const t0 = Date.now();
  const rng = new Rng(cmd.seed);
  const deckoutWin = cmd.deckoutWin ?? 1;
  const R = cmd.rollouts || 8, maxOptions = cmd.maxOptions || 8, maxProbes = cmd.maxProbes || 4, probeP = cmd.probeP ?? 0.1;
  // greedyLines: the probe's lines are played greedily (the recorded games still sample): Q under the pilot's best play
  const agents = { r0: new RemoteAgent(0, 'tokens', false), o0: new RemoteAgent(0, 'tokens', !!cmd.greedyLines) };
  let k = 0;
  const nextGame = () => {
    if (k >= cmd.jobs.length) return null;
    const job = cmd.jobs[k++];
    const [ia, ib] = job.iSeat === 1 ? [job.i, job.j] : [job.j, job.i];
    const [a, b] = [cmd.decks[ia], cmd.decks[ib]];
    return { deckA: a.cards, deckB: b.cards, deckName: a.name, deckBName: b.name, seed: job.seed, seats: { 1: 'r0', 2: 'r0' } };
  };
  const probes = [], perGame = new Map();
  const onDecision = (s, ans, idx) => {
    if (idx < 0 || s.t.legal.length < 2) return;
    const d = s.env.game.decision();
    if (d.prompt || (perGame.get(s.id) || 0) >= maxProbes) return;
    // focus (a verb, e.g. 'trainer'; log #79): probe only decisions that offer an option with that verb
    if (cmd.focus && !d.options.some(o => o.key.split('|')[0] === cmd.focus)) return;
    if (rng.float() >= probeP) return;
    let copy;
    try { copy = s.env.game.clone(new Rng(1)); } catch (e) { return; }
    perGame.set(s.id, (perGame.get(s.id) || 0) + 1);
    probes.push({ k: idx, game: copy, decklists: s.env.decklists, player: s.t.playerId, turn: s.env.game.state.turn, v: ans.value,
                  steps: s.env.game.steps, keys: d.options.map(o => o.key), chosen: ans.action, gameSeed: s.job.seed });
  };
  const runner = new Runner(tokens, { concurrency: cmd.concurrency || 64, deckoutWin, maxTurns: cmd.maxTurns || 0 });
  const base = await runner.run(nextGame, agents, { record: new Set(['r0']), onDecision });
  fs.writeFileSync(cmd.out, packRollout(base.rec, 0, { encoding: 'tokens', actionSize: tokens.MAX_CAND }));

  const lines = [];
  probes.forEach((p, pi) => {
    let opts = p.keys.map((_, i) => i);
    if (opts.length > maxOptions && cmd.focus) {
      // focus: the option played, then every attack and pass (the ways to end the turn instead), then the focus
      // verb's options, then the rest; random order within each group
      const verb = i => p.keys[i].split('|')[0];
      const rank = i => i === p.chosen ? 0 : verb(i) === 'attack' || verb(i) === 'pass' ? 1 : verb(i) === cmd.focus ? 2 : 3;
      const order = rng.permutation(opts.length);
      opts = order.map(j => opts[j]).sort((x, y) => rank(x) - rank(y)).slice(0, maxOptions).sort((x, y) => x - y);
    } else if (opts.length > maxOptions) {
      const others = opts.filter(i => i !== p.chosen);
      const order = rng.permutation(others.length);
      opts = [p.chosen, ...order.slice(0, maxOptions - 1).map(i => others[i])].sort((x, y) => x - y);
    }
    p.probed = opts;
    p.q = opts.map(() => []);
    p.after = opts.map(() => []);
    p.sig = opts.map(() => LAMS.map(() => []));
    opts.forEach((o, oi) => {
      for (let r = 0; r < R; r++) lines.push({ pi, oi, seed: rng.u32(), vals: [] });
    });
  });
  let n = 0;
  const nextLine = () => {
    if (n >= lines.length) return null;
    const l = lines[n++];
    const p = probes[l.pi];
    // redeal: what the deciding player can't see is re-dealt in each copy (Game.clone with a viewer), so Q is the
    // option's value over the player's information set rather than the true deal.
    return { fromGame: () => p.game.clone(new Rng(l.seed), cmd.redeal ? p.player : undefined), decklists: p.decklists,
             first: p.keys[p.probed[l.oi]],
             seats: { 1: 'o0', 2: 'o0' }, seed: n, tag: [l.pi, l.oi, n - 1] };
  };
  // The probing player's values along each line: the advantage training would give the probed decision on that
  // line, GAE(lambda) from the probe's own value p.v (gamma 1, reward only at the end), for each of LAMS.
  const onLine = (s, ans) => { const l = lines[s.job.tag[2]]; if (s.t.playerId === probes[l.pi].player) l.vals.push(ans.value); };
  const roll = await runner.run(nextLine, agents, { onDecision: onLine });
  let errors = 0;
  for (const r of roll.results) {
    const [pi, oi] = r.tag;
    const p = probes[pi];
    if (r.error) errors++;
    const win = r.ending === 'deck-out' ? deckoutWin : 1;
    const z = r.winner === p.player ? win : (r.winner === 1 || r.winner === 2) ? -1 : 0;
    p.q[oi].push(z);
    p.after[oi].push(r.steps - p.steps);
    const seq = [p.v, ...lines[r.tag[2]].vals];
    LAMS.forEach((lam, li) => {
      let a = 0;
      for (let i = seq.length - 1; i >= 0; i--) a = ((i === seq.length - 1 ? z : seq[i + 1]) - seq[i]) + lam * a;
      p.sig[oi][li].push(Math.round(a * 1e4) / 1e4);
    });
  }
  const results = base.results.map(r => ({ seed: r.seed, winner: r.winner, ending: r.ending, turns: r.turns, steps: r.steps, error: r.error }));
  return { ok: true, out: cmd.out, transitions: base.rec.action.length, games: results.length, lines: lines.length, lineErrors: errors,
           seconds: (Date.now() - t0) / 1000, results,
           probes: probes.map(p => ({ k: p.k, player: p.player, turn: p.turn, steps: p.steps, nOptions: p.keys.length, chosen: p.chosen,
                                      probed: p.probed, keys: p.probed.map(i => p.keys[i]), q: p.q, after: p.after, gameSeed: p.gameSeed,
                                      v: p.v, sig: p.sig, lams: LAMS, ...(cmd.focus ? { allKeys: p.keys } : {}) })) };
}

let queue = Promise.resolve();
F.readFrames(process.stdin, (type, payload) => {
  if (type === F.RESPONSE) {
    const { header, arrays } = F.unpackArrays(payload);
    const resolve = pending.get(header.id);
    pending.delete(header.id);
    const K = header.k || 0;                     // a top-k reply (log #148): K options a row, -1 past its legal ones
    resolve(Array.from({ length: header.n }, (_, i) => ({ action: arrays.action[i], logp: arrays.logp[i], value: arrays.value[i],
                                                          sampled: arrays.sampled ? arrays.sampled[i] : 1,
                                                          ...(arrays.value_other ? { valueOther: arrays.value_other[i] } : {}),   // V4
                                                          ...(K && arrays.top ? { top: Array.from(arrays.top.subarray(i * K, (i + 1) * K)).filter(a => a >= 0) } : {}),
                                                          ...(K && arrays.top_lp ? { topLp: Array.from(arrays.top_lp.subarray(i * K, (i + 1) * K)).filter(x => x > -1e8) } : {}) })));   // C133
    return;
  }
  if (type !== F.JSON_FRAME) return;
  const msg = JSON.parse(payload.toString('utf8'));
  queue = queue.then(async () => {
    try {
      if (msg.cmd === 'quit') process.exit(0);
      if (msg.cmd === 'info') {
        F.writeJson(process.stdout, { ok: true, decks: decks.map(d => d.name), identity: { obsSize: identity.obsSize, actionSize: identity.actionSize },
          tokens: { maxTok: tokens.MAX_TOK, maxCand: tokens.MAX_CAND, globF: tokens.GLOB_F, slotF: tokens.SLOT_F, names: tokens.names.length,
                    prizeGlob: PRIZE_GLOB } });
        return;
      }
      if (msg.cmd === 'collect' || msg.cmd === 'games' || msg.cmd === 'qprobe') { tokens.history = msg.history || 0; tokens.chain = msg.chain || 0; tokens.canon = msg.canon || 0; }
      if (msg.cmd === 'collect') { F.writeJson(process.stdout, await collect(msg)); return; }
      if (msg.cmd === 'games') { F.writeJson(process.stdout, await games(msg)); return; }
      if (msg.cmd === 'qprobe') { F.writeJson(process.stdout, await qprobe(msg)); return; }
      // An extension command (opt-in; plan row P6): none is registered unless a hook worker (env/tools/p6_worker.js) adds
      // one to global.__workerCommands before requiring this file, and then the handler gets the classes it needs. With none
      // registered nothing changes.
      const ext = (global.__workerCommands || {})[msg.cmd];
      if (ext) {
        tokens.history = msg.history || 0; tokens.chain = msg.chain || 0; tokens.canon = msg.canon || 0;
        F.writeJson(process.stdout, await ext(msg, { RemoteAgent, RemotePilot, Runner, tokens, PolicySearchAgent, Rng }));
        return;
      }
      throw new Error('unknown command ' + msg.cmd);
    } catch (e) {
      F.writeJson(process.stdout, { ok: false, error: String(e && e.stack || e) });
    }
  });
});

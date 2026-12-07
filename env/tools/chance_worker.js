'use strict';
// Plan row T1, the value arm (design T.3 and T.5 step 2; A214 addendum 2; evaluation only): chance corrections from the
// frozen value (AIVAT's chance terms). It installs hooks and then runs env/remote_worker.js unchanged; both seats keep
// the greedy pilot's own moves, so stored greedy games replay. In a game whose seat deck name starts with "probe:" (the
// base seat), two kinds of chance node are corrected, each against K alternatives drawn on their own Rng, never the
// game's:
//  - the opening: everything from the deal to the base seat's first main-phase decision that reaches the pilot (two or
//    more options, no prompt open): both deals, mulligans, the coin flip and any first turn before it, since a game
//    cannot be copied while a setup prompt is open. Its alternatives are the same decks dealt from other seeds and played
//    by the same pilot to the same point, as "shadow" games whose rows ride on the real games' requests (no real game
//    waits for them; any still running when the games end are finished before the worker replies);
//  - every later draw of either seat that is luck: at each of a seat's main-phase decisions, the cards that entered its
//    hand from the top of its deck (the deck as it stood at the seat's previous main-phase decision) or from its
//    face-down Prizes since then. An alternative re-draws as many cards, uniformly, from the same hidden zone (the cards
//    still there plus the drawn ones), on an exact copy of the game. Not luck, so not corrected: cards a search took from
//    the deck (not its top), draws from a deck top the seat has seen and ordered (Pokédex) until the deck changes other
//    than by losing its top, and Prizes taken face up (Here Comes Team Rocket!).
// A node's correction is the value after the actual outcome (the real decision's own row) minus the mean over the
// alternatives, both read from the deciding seat's view by the served model's second column (rl/outcome_head.py
// second="score": the mover's expected score) and turned to the base seat's (the other seat's score is one minus it).
// With $CHANCE_TRACE set, one JSON line per finished game goes to $CHANCE_TRACE-<pid>.jsonl: the seed, the deck names,
// the base seat, the corrections, their sum and the nodes skipped as not luck.
const fs = require('fs');
const path = require('path');
const ENV = path.join(__dirname, '..');
const { Runner } = require(path.join(ENV, 'runner.js'));
const { Env } = require(path.join(ENV, 'env.js'));
const { Rng } = require(path.join(ENV, 'rng.js'));

const OUT = process.env.CHANCE_TRACE ? `${process.env.CHANCE_TRACE}-${process.pid}.jsonl` : null;
const K = Number(process.env.CHANCE_K || 2);
const names = new WeakMap();
const stats = { rows: 0, shadowRows: 0, nodes: 0, openings: 0, dead: 0 };

const val = r => (r.valueOther !== undefined ? r.valueOther : r.value);
const isPokedex = c => /^Pok[eé]dex/.test(c.fullName || c.name || '');

// A seat's snapshot at a main-phase decision. `known`: deck cards whose place the seat has seen (Pokédex), kept while
// the deck has only lost cards from its top since the previous snapshot; a shuffle or an insertion clears it.
function snapAt(p, prev) {
  const deck = p.deck.cards.slice();
  let known = new Set();
  if (prev) {
    const off = prev.deck.length - deck.length;
    if (off >= 0 && deck.every((c, i) => c === prev.deck[off + i])) known = new Set([...prev.known].filter(c => deck.includes(c)));
    if ([...prev.hand].some(c => isPokedex(c) && p.discard.cards.includes(c))) for (const c of deck.slice(0, 5)) known.add(c);
  } else if (p.discard.cards.some(isPokedex)) {
    for (const c of deck.slice(0, 5)) known.add(c);         // a Pokédex played before the opening closed
  }
  return { hand: new Set(p.hand.cards), deck, prizes: p.prizes.flatMap(z => z.cards), known };
}

function write(ch) {
  ch.written = true;
  if (!OUT) return;
  const done = ch.nodes.filter(nd => nd.actual !== null && nd.alts.length && nd.alts.every(x => x !== null));
  const corr = nd => nd.sign * (nd.actual - nd.alts.reduce((u, x) => u + x, 0) / nd.alts.length);
  fs.appendFileSync(OUT, JSON.stringify({ seed: ch.seed, names: ch.names, seat: ch.seat,
    opening: done.filter(nd => nd.kind === 'opening').map(corr)[0] ?? null,
    draws: done.filter(nd => nd.kind === 'draw').map(nd => +corr(nd).toFixed(5)),
    sum: +done.reduce((u, nd) => u + corr(nd), 0).toFixed(5), nodes: ch.nodes.length, incomplete: ch.nodes.length - done.length,
    skips: ch.skips }) + '\n');
}

class ChanceAgent {
  constructor(base) { this.base = base; this.stats = {}; this.slot = base.slot; this.shadows = []; }
  forget(game) { if (this.base.forget) this.base.forget(game); }
  row(env) { env.game.cached = null; const t = env.observe(); return t.done ? null : { obs: t.obs, legal: t.legal, env }; }
  fresh(b) {
    const env = new Env(b.env.encoder, { showOpponentDecklist: b.env.showOpponentDecklist, u8: b.env.u8 });
    env.seatEnc = b.env.seatEnc;
    return env;
  }
  copyOf(b) {
    const env = this.fresh(b);
    env.game = b.env.game.clone(new Rng(1));       // an exact copy: nothing re-dealt
    env.decklists = b.env.decklists;
    return env;
  }
  // A shadow game for the opening: the same decks from another seed, its forced moves stepped as the Runner steps them.
  shadow(b, ch, node, j) {
    const env = this.fresh(b);
    const seed = (ch.rng.u32() % 0x7fffffff) || 1;
    const t = env.reset(b.env.decklists[1], b.env.decklists[2], seed, { maxTurns: b.env.game.maxTurns || 0, roundTurns: b.env.game.roundTurns || 0 });
    env.game._ch = null;                             // the reset hook marked it a probe game; a shadow is not one
    const s = { env, t, node, j, ch, done: false };
    this.advance(s);
    if (!s.done) this.shadows.push(s);
  }
  atStop(s) { return s.t.playerId === s.ch.seat && s.t.legal.length >= 2 && !s.env.game.decision().prompt; }
  advance(s) {
    while (!s.t.done && s.t.legal.length === 1) s.t = s.env.step(s.t.legal[0]);
    if (s.t.done) this.finish(s, null);
  }
  finish(s, v) {
    s.done = true;
    if (v === null) stats.dead++; else s.node.alts[s.j] = v;
    s.node.pending--;
    this.forget(s.env.game);
    if (s.node.pending === 0 && s.ch.ended && !s.ch.written && s.ch.nodes.every(nd => nd.pending === 0)) write(s.ch);
  }
  // the shadows' rows answered: a shadow at its stop gives its value, any other takes its move
  stepShadows(sh, v, at) {
    sh.forEach((s, q) => {
      const r = v[at + q];
      if (this.atStop(s)) this.finish(s, val(r));
      else { s.t = s.env.step(r.action); this.advance(s); }
    });
    this.shadows = this.shadows.filter(s => !s.done);
  }
  async drain() {
    while (this.shadows.length) {
      const sh = this.shadows.slice();
      const v = await this.base.act(sh.map(s => ({ obs: s.t.obs, legal: s.t.legal, env: s.env })));
      stats.shadowRows += sh.length;
      this.stepShadows(sh, v, 0);
    }
  }
  // re-draw a zone's drawn cards on a copy: as many cards, uniformly, from the drawn ones plus the zone's hidden cards
  redraw(env, seat, drawn, handOf, zone, rng) {
    const q = env.game.state.players.find(x => x.id === seat);
    const hidx = drawn.map(c => handOf.indexOf(c));
    const lists = zone === 'deck' ? [q.deck] : q.prizes;
    const pool = hidx.map(h => ({ z: 'hand', i: h })).concat(lists.flatMap((z, zi) => z.cards.map((c, ci) => ({ z: zi, i: ci }))));
    if (pool.length < drawn.length) return false;
    const pick = [], used = new Set();
    while (pick.length < drawn.length) {
      const j = rng.int(pool.length);
      if (!used.has(j)) { used.add(j); pick.push(pool[j]); }
    }
    const take = pick.map(e => (e.z === 'hand' ? q.hand.cards[e.i] : lists[e.z].cards[e.i]));
    const give = hidx.map(h => q.hand.cards[h]);
    hidx.forEach((h, i) => { q.hand.cards[h] = take[i]; });
    const back = give.filter(c => !take.includes(c));       // a picked hand card stays in the hand: a swap with itself
    let r = 0;
    pick.forEach(e => { if (e.z !== 'hand') lists[e.z].cards[e.i] = back[r++]; });
    return true;
  }
  async act(batch) {
    const rows = batch.slice();                     // the real decisions first; their answers are the Runner's
    const own = [], alts = [], copies = [];
    for (let bi = 0; bi < batch.length; bi++) {
      const b = batch[bi];
      const g = b.env.game, ch = g._ch;
      if (!ch || ch.ended) continue;
      const d = g.decision();
      if (!d || d.prompt) continue;
      const seat = b.env.current.playerId, p = g.state.players.find(x => x.id === seat);
      if (!ch.opened) {
        if (seat !== ch.seat) continue;             // the opening closes at the base seat's first main decision here
        ch.opened = true;
        const node = { kind: 'opening', actual: null, alts: new Array(K).fill(null), pending: K, sign: 1 };
        ch.nodes.push(node);
        own.push([node, bi]);
        for (let j = 0; j < K; j++) this.shadow(b, ch, node, j);
        stats.openings++;
        for (const s of [1, 2]) ch.snap[s] = snapAt(g.state.players.find(x => x.id === s), null);
        continue;
      }
      const snap = ch.snap[seat];
      if (snap) {
        const fresh = p.hand.cards.filter(c => !snap.hand.has(c));
        let fromDeck = fresh.filter(c => snap.deck.includes(c));
        let fromPrizes = fresh.filter(c => snap.prizes.includes(c));
        if (fromDeck.length) {
          const top = new Set(snap.deck.slice(0, fromDeck.length));
          if (!fromDeck.every(c => top.has(c))) { ch.skips.searched++; fromDeck = []; }
          else if (fromDeck.some(c => snap.known.has(c))) { ch.skips.ordered++; fromDeck = []; }
        }
        if (fromPrizes.length && p.prizes.some(z => z.isPublic && !z.isSecret)) { ch.skips.faceUp++; fromPrizes = []; }
        if (fromDeck.length || fromPrizes.length) {
          const node = { kind: 'draw', seat, turn: g.state.turn, n: fromDeck.length + fromPrizes.length, actual: null, alts: [], pending: 0, sign: seat === ch.seat ? 1 : -1 };
          ch.nodes.push(node);
          own.push([node, bi]);
          for (let k = 0; k < K; k++) {
            const env = this.copyOf(b);
            const ok = (!fromDeck.length || this.redraw(env, seat, fromDeck, p.hand.cards, 'deck', ch.rng))
              && (!fromPrizes.length || this.redraw(env, seat, fromPrizes, p.hand.cards, 'prizes', ch.rng));
            if (!ok) { ch.skips.short++; continue; }
            const x = this.row(env);
            if (!x) continue;
            rows.push(x); copies.push(env); alts.push([node, node.alts.length]); node.alts.push(null);
          }
          stats.nodes++;
        }
      }
      ch.snap[seat] = snapAt(p, snap);
    }
    const sh = this.shadows.slice();                 // the shadows' rows ride on this request
    const at = rows.length;
    for (const s of sh) rows.push({ obs: s.t.obs, legal: s.t.legal, env: s.env });
    const v = await this.base.act(rows);
    stats.rows += rows.length - batch.length; stats.shadowRows += sh.length;
    for (const [node, bi] of own) node.actual = val(v[bi]);
    alts.forEach(([node, j], q) => { node.alts[j] = val(v[batch.length + q]); });
    for (const env of copies) this.forget(env.game);
    this.stepShadows(sh, v, at);
    return v.slice(0, batch.length);
  }
}

const origReset = Env.prototype.reset;
Env.prototype.reset = function (deckA, deckB, seed, o) {
  const t = origReset.apply(this, arguments);
  const n = [names.get(deckA) || '', names.get(deckB) || ''];
  const seat = n[0].startsWith('probe:') ? 1 : n[1].startsWith('probe:') ? 2 : 0;
  if (seat) this.game._ch = { seed, names: n, seat, opened: false, ended: false, written: false, nodes: [], snap: { 1: null, 2: null },
    skips: { searched: 0, ordered: 0, faceUp: 0, short: 0 }, rng: new Rng(((seed % 0x7fffffff) ^ 0x6a09e667) >>> 0 || 1) };
  return t;
};

const origStep = Env.prototype.step;
Env.prototype.step = function (a) {
  const t = origStep.apply(this, arguments);
  const ch = this.game && this.game._ch;
  if (ch && !ch.ended && t.done) {
    ch.ended = true;
    if (ch.nodes.every(nd => nd.pending === 0)) write(ch);    // else the last shadow of its opening writes it
  }
  return t;
};

const origRun = Runner.prototype.run;
Runner.prototype.run = async function (nextJob, agents, o) {
  const wrapped = (...x) => {
    const job = nextJob(...x);
    if (job && !job.fromGame) {
      names.set(job.deckA, job.deckName);
      names.set(job.deckB, job.deckBName);
      if (String(job.deckName).startsWith('probe:') || String(job.deckBName).startsWith('probe:')) {
        for (const s of [1, 2]) {
          const base = agents[job.seats[s]];
          const name = 'chance:' + job.seats[s];
          if (!agents[name]) agents[name] = new ChanceAgent(base);
          job.seats = { ...job.seats, [s]: name };
        }
      }
    }
    return job;
  };
  const res = await origRun.call(this, wrapped, agents, o);
  for (const a of Object.values(agents)) if (a instanceof ChanceAgent) await a.drain();   // openings still in play
  return res;
};

require(path.join(ENV, 'remote_worker.js'));

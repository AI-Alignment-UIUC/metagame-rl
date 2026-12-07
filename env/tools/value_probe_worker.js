'use strict';
// Plan row T2 (evaluation only): "had I drawn X here" read from the frozen value. It installs hooks and then runs
// env/remote_worker.js unchanged. The seat whose deck name starts with "probe:" is played by the same greedy pilot as
// before (its moves are the pilot's own, so a stored greedy game replays), and at each of that seat's turn-start draws
// (its first main-phase decision of a turn, where its deck is one card shorter than at its last decision and the hand's
// last card is that deck's former top card) every name in $PROBE_CANDS is tried in place of the drawn card: an exact
// copy of the game (nothing re-dealt) with the drawn card replaced in hand by a fresh card of that name, and one copy of
// the drawn card's name replaced by it in the seat's decklist. The copies are valued by the served model's second value
// column (rl/outcome_head.py with second="score": the mover's expected score), each against an unchanged copy valued
// the same way. With $PROBE_TRACE set, one JSON line per finished game goes to $PROBE_TRACE-<pid>.jsonl: the seed, both
// deck names, the probe seat, and each event's turn, drawn card, base value and the candidates' differences.
const fs = require('fs');
const path = require('path');
const ENV = path.join(__dirname, '..');
const { Runner } = require(path.join(ENV, 'runner.js'));
const { Env } = require(path.join(ENV, 'env.js'));
const { Rng } = require(path.join(ENV, 'rng.js'));
const { cm } = require(path.join(ENV, 'engine.js'));

const OUT = process.env.PROBE_TRACE ? `${process.env.PROBE_TRACE}-${process.pid}.jsonl` : null;
const CANDS = JSON.parse(process.env.PROBE_CANDS || '[]');
const names = new WeakMap();

class ProbeAgent {
  constructor(base) { this.base = base; this.stats = {}; this.slot = base.slot; }
  forget(game) { if (this.base.forget) this.base.forget(game); }
  copy(b, seat, drawn, c) {                        // an exact copy, the drawn card replaced by c (null: unchanged)
    const env = new Env(b.env.encoder, { showOpponentDecklist: b.env.showOpponentDecklist, u8: b.env.u8 });
    env.game = b.env.game.clone(new Rng(1));       // no viewer: nothing is re-dealt
    env.decklists = { ...b.env.decklists };
    if (c !== null) {
      const list = env.decklists[seat].slice(), k = list.indexOf(drawn);
      if (k < 0) return null;
      list[k] = c;
      env.decklists[seat] = list;
      const p = env.game.state.players.find(x => x.id === seat);
      const card = cm.getCardByName(c);
      if (!card) return null;
      p.hand.cards[p.hand.cards.length - 1] = card;
    }
    env.game.cached = null;
    const t = env.observe();
    if (t.done || t.playerId !== seat) return null;
    return { obs: t.obs, legal: t.legal, env };
  }
  async act(batch) {
    const out = await this.base.act(batch);
    const items = [], meta = [];
    batch.forEach(b => {
      const g = b.env.game, pr = g._probe;
      if (!pr) return;
      const d = g.decision();
      if (!d || d.prompt) return;
      const seat = b.env.current.playerId, st = g.state, p = st.players.find(x => x.id === seat);
      if (pr.turn !== st.turn) {
        if (pr.turn !== -1) {
          const top = p.hand.cards[p.hand.cards.length - 1];
          if (pr.top && top === pr.top && p.deck.cards.length === pr.deckLen - 1) {
            const drawn = top.fullName, ev = { turn: st.turn, drawn, base: null, d: new Array(CANDS.length).fill(null) };
            const c0 = this.copy(b, seat, drawn, null);
            if (c0) {
              items.push(c0); meta.push([ev, -1]);
              CANDS.forEach((c, j) => { const x = this.copy(b, seat, drawn, c); if (x) { items.push(x); meta.push([ev, j]); } });
              pr.events.push(ev);
            } else pr.skipped++;
          } else pr.skipped++;
        }
        pr.turn = st.turn;
      }
      pr.top = p.deck.cards[0] || null;              // the last own decision before the next turn sets what the draw is checked against
      pr.deckLen = p.deck.cards.length;
    });
    if (items.length) {
      const v = await this.base.act(items);
      items.forEach((x, i) => { const [ev, j] = meta[i]; const val = v[i].valueOther !== undefined ? v[i].valueOther : v[i].value; if (j < 0) ev.base = val; else ev.d[j] = val; });
      for (const [ev] of meta) if (ev.base !== null && !ev.done) { ev.d = ev.d.map(x => x === null ? null : +(x - ev.base).toFixed(5)); ev.base = +ev.base.toFixed(5); ev.done = true; }
      for (const x of items) this.forget(x.env.game);
    }
    return out;
  }
}

const origReset = Env.prototype.reset;
Env.prototype.reset = function (deckA, deckB, seed, o) {
  const t = origReset.apply(this, arguments);
  const n = [names.get(deckA) || '', names.get(deckB) || ''];
  const seat = n[0].startsWith('probe:') ? 1 : n[1].startsWith('probe:') ? 2 : 0;
  if (seat) this.game._probe = { seed, names: n, seat, turn: -1, top: null, deckLen: 0, events: [], skipped: 0 };
  return t;
};

const origStep = Env.prototype.step;
Env.prototype.step = function (a) {
  const t = origStep.apply(this, arguments);
  const pr = this.game && this.game._probe;
  if (pr && !pr.written && t.done) {
    pr.written = true;
    if (OUT) fs.appendFileSync(OUT, JSON.stringify({ seed: pr.seed, names: pr.names, seat: pr.seat, skipped: pr.skipped,
      events: pr.events.map(e => ({ turn: e.turn, drawn: e.drawn, base: e.base, d: e.d })) }) + '\n');
  }
  return t;
};

const origRun = Runner.prototype.run;
Runner.prototype.run = function (nextJob, agents, o) {
  const wrapped = (...x) => {
    const job = nextJob(...x);
    if (job && !job.fromGame) {
      names.set(job.deckA, job.deckName);
      names.set(job.deckB, job.deckBName);
      for (const s of [1, 2]) {
        if (String(s === 1 ? job.deckName : job.deckBName).startsWith('probe:')) {
          const base = agents[job.seats[s]];
          const name = 'probe:' + job.seats[s];
          if (!agents[name]) agents[name] = new ProbeAgent(base);
          job.seats = { ...job.seats, [s]: name };
        }
      }
    }
    return job;
  };
  return origRun.call(this, wrapped, agents, o);
};

require(path.join(ENV, 'remote_worker.js'));

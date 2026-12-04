// P25 (plan row P25, rl/p25_bench.py; opt-in through cmd.trainerCheck in env/remote_worker.js, off: nothing runs; evaluation only,
// it reads the game and the encoded observation and changes neither): does the token encoding of Trainer plays and of the prompts
// a Trainer opens match the engine's own options and zones? Its onDecision(s, answer, k) sees every asked decision before it is
// played. Checks (the engine's side is read from the game, never from the encoder):
//   (a) main-phase decisions with a Trainer play legal: candidate count = option count, no candidate row past it, each engine
//       `trainer|<card>|<slot>` option's row has the play verb, the id of the card the option's action plays (hand[handIndex])
//       and its slot, and appears exactly once; no other option's row carries the play verb.
//   (b) prompt decisions opened by a Trainer (the game's last main-phase move was a `trainer|` play): candidate count = option
//       count and each card pick's row names its card; for prompts that list cards, the listed-card flags (a fresh encoder with
//       canon = 1, origin = 1: flags on the zone tokens, the pick rows' origin) name the engine's listed cards, every selectable
//       card is listed, each pick's origin is the card's true zone (found by the prompt's own CardList, else by card identity);
//       the pilot's own observation (its PROMPT tokens when canon = 0) lists the selectable cards. Listed cards the prompt does
//       not let the player pick (its filter, blocked cards) are counted as information (b.info.*), not as failures.
//   (z) at every asked decision: the HAND, MY_DISCARD, OPP_DISCARD and MY_UNSEEN tokens equal the engine's zones (hand, discard,
//       opponent's discard, deck + Prizes), split by whether the last main-phase move was a Trainer play (zTr) or not.
// result() -> { counts, fails (the first few of each group, whole state), names {card: [decisions with its play legal, plays,
// decisions inside its prompts]}, rows [[k, class]] for recorded decisions (class bits: 1 Trainer play legal, 2 a Trainer play
// chosen, 4 prompt opened by a Trainer, 8 ... and the prompt is the playing seat's own)}.
'use strict';
const { TokenEncoder, KIND, VERB } = require('./tokens.js');

const SLOT_CODES = ['A', 'B0', 'B1', 'B2', 'B3', 'B4', 'oA', 'oB0', 'oB1', 'oB2', 'oB3', 'oB4'];
const slotId = c => (c === 'E' ? 13 : SLOT_CODES.indexOf(c) + 1);
const CARD_PROMPTS = new Set(['Choose cards', 'Attach energy', 'Order cards']);
const ZONE_KINDS = [KIND.HAND, KIND.MY_DISCARD, KIND.MY_UNSEEN, KIND.OPP_DISCARD];

function listedOf(prompt) {
  if (prompt.options && prompt.options.isSecret) return null;
  const l = prompt.cards ? (prompt.cards.cards || prompt.cards) : prompt.cardList ? prompt.cardList.cards : null;
  return Array.isArray(l) ? l : null;
}

function trainerCheck(cmd, enc) {
  const opt = cmd.trainerCheck === true ? {} : cmd.trainerCheck;
  const maxFail = opt.maxFail || 20;
  const probe = new TokenEncoder();            // flags and origin as encoder options canon = 1, origin = 1 give them
  probe.canon = 1; probe.origin = 1;
  const counts = {}, fails = [], failN = {}, names = {}, rows = [], games = new Map();
  const bump = (k, n = 1) => { counts[k] = (counts[k] || 0) + n; };
  const tally = (name, i) => { (names[name] = names[name] || [0, 0, 0])[i]++; };
  const idOf = c => enc.id(c);
  const bare = k => k.split('|')[1];

  const onDecision = (s, answer, k) => {
    const g = s.env.game, dec = g.decision(), st = g.state, prompt = dec.prompt;
    const options = s.env.current.options, legal = s.t.legal, obs = s.t.obs, pid = s.t.playerId;
    const me = st.players.find(p => p.id === pid), opp = st.players.find(p => p.id !== pid);
    const gs = games.get(s.job.seed) || games.set(s.job.seed, { mainSeat: 0, prompt: null }).get(s.job.seed);
    const ck = g.chain && g.chain.key;
    const inTr = !!(ck && ck.startsWith('trainer|'));
    const keys = options.map(o => o.key);
    // a failure of `group`: counted once per decision in `bad`, listed with the whole state while the group has room
    const bad = new Set();
    const F = (group, why, extra) => {
      bump(group + '.fail.' + why);
      if (!bad.has(group)) { bad.add(group); bump(group + '.failDec'); }
      failN[group] = (failN[group] || 0) + 1;
      if (failN[group] <= maxFail) {
        const nc = Math.min(options.length, obs.nCand);
        fails.push({ group, why, seed: s.job.seed, turn: st.turn, seat: pid, prompt: prompt ? prompt.type + ': ' + prompt.message : null,
          lastMain: ck, hand: me.hand.cards.map(c => c.fullName), options: keys,
          cand: Array.from({ length: nc }, (_, i) => Array.from(obs.cand.subarray(i * 6, i * 6 + 6))), ...extra });
      }
    };
    bump('asked');
    let cls = 0;
    const row = i => Array.from(obs.cand.subarray(i * 6, i * 6 + 6));

    // ---- (a) and (b)'s candidate count, on every checked decision
    const candCount = group => {
      if (legal.length !== options.length || legal.some((x, i) => x !== i)) F(group, 'legal');
      if (obs.nCand !== options.length) F(group, 'nCand', { nCand: obs.nCand });
      for (let i = options.length * 6; i < obs.cand.length; i++) if (obs.cand[i]) { F(group, 'candBeyond'); break; }
    };
    if (!prompt) {
      gs.mainSeat = pid;
      const tOpts = options.map((o, i) => [o, i]).filter(([o]) => o.key.startsWith('trainer|'));
      if (tOpts.length) {
        cls |= 1;
        bump('a.dec');
        candCount('a');
        for (const n of new Set(tOpts.map(([o]) => bare(o.key)))) tally(n, 0);
        const seenKeys = new Set();
        options.forEach((o, i) => {
          const r = row(i);
          if (!o.key.startsWith('trainer|')) { if (r[0] === VERB.trainer) F('a', 'extraTrainerRow', { i }); return; }
          bump('a.plays');
          const [, name, slot] = o.key.split('|');
          if (seenKeys.has(o.key)) F('a', 'dupKey', { i });
          seenKeys.add(o.key);
          const hc = me.hand.cards[o.action.handIndex];
          if (!hc || hc.fullName !== name) F('a', 'engineCard', { i, handCard: hc && hc.fullName });
          if (r[0] !== VERB.trainer) F('a', 'verb', { i });
          if (r[1] === 0 || r[1] !== idOf(hc) || r[1] !== (enc.cardId.get(name) || 0)) F('a', 'card', { i, row: r });
          const want = slot === '-' ? 0 : slotId(slot);
          if (r[2] !== want) F('a', 'slot', { i, row: r, want });
          let m = 0;
          for (let j = 0; j < options.length; j++) { const q = row(j); if (q[0] === VERB.trainer && q[1] === r[1] && q[2] === r[2]) m++; }
          if (m !== 1) F('a', 'notOnce', { i, matches: m });
        });
      }
      const ch = options[answer.action];
      if (ch && ch.key.startsWith('trainer|')) { cls |= 2; bump('plays'); tally(bare(ch.key), 1); }
    } else if (inTr) {
      cls |= 4;
      if (pid === gs.mainSeat) cls |= 8;
      tally(bare(ck), 2);
      bump('b.dec');
      bump('b.dec.' + prompt.type);
      candCount('b');
      options.forEach((o, i) => {         // a card pick's row names its card
        if (!o.key.startsWith('pick|')) return;
        const item = o.key.slice(5);
        if (/[>:]/.test(item) || SLOT_CODES.includes(item)) return;
        const r = row(i);
        if (r[0] !== VERB.pick_card || r[1] !== (item === '?' ? 0 : (enc.cardId.get(item) || 0))) F('b', 'pickRow', { i, row: r });
      });
      const listed = CARD_PROMPTS.has(prompt.type) ? listedOf(prompt) : null;
      if (!listed) bump('b.noList.' + (prompt.options && prompt.options.isSecret ? 'secret' : prompt.type));
      else {
        bump('b.flagDec');
        const cardPicks = options.filter(o => o.key.startsWith('pick|')).map(o => o.key.slice(5).split('>')[0]);
        const sel = new Set(cardPicks.map(n => enc.cardId.get(n) || 0));
        const listIds = new Set(listed.map(idOf));
        if (listed.some(c => idOf(c) === 0)) F('b', 'unknownListed');
        // first decision of this prompt: which listed cards the engine lets the player pick at all
        if (!gs.prompt || gs.prompt.id !== prompt.id) {
          gs.prompt = { id: prompt.id, first: sel };
          bump('b.info.listedFirst', listIds.size);
          bump('b.info.listedUnselectable', [...listIds].filter(x => !sel.has(x)).length);
        }
        for (const x of sel) if (!listIds.has(x)) F('b', 'selectableNotListed', { id: x });
        // the pilot's own observation (canon = 0: PROMPT tokens)
        if (!enc.canon) {
          const p0 = new Set();
          for (let i = 0; i < obs.nTok; i++) if (obs.tokKind[i] === KIND.PROMPT) p0.add(obs.tokCard[i]);
          for (const x of sel) if (!p0.has(x)) F('b', 'pilotMissing', { id: x });
          for (const x of p0) if (!listIds.has(x)) F('b', 'pilotExtra', { id: x });
        }
        // flags and origin as canon = 1, origin = 1 encode them
        const o2 = probe.encode(g, pid, s.env.visibleDecks(pid), options);
        const homes = [[me.hand, KIND.HAND, 1], [me.deck, KIND.MY_UNSEEN, 2], ...me.prizes.map(z => [z, KIND.MY_UNSEEN, 2]),
          [me.discard, KIND.MY_DISCARD, 3], [opp.discard, KIND.OPP_DISCARD, 3]];
        const whole = prompt.cards && homes.find(h => h[0] === prompt.cards);      // the prompt lists a whole zone
        const homeOf = c => whole || homes.find(h => h[0].cards.includes(c)) || null;
        const want = new Set(), truth = new Map();        // (kind, id) the listed cards sit on; name -> zone codes
        for (const c of listed) {
          const h = homeOf(c);
          want.add(h ? h[1] + ':' + idOf(c) : KIND.PROMPT + ':' + idOf(c));
          if (!truth.has(c.fullName)) truth.set(c.fullName, new Set());
          truth.get(c.fullName).add(h ? h[2] : 0);
        }
        const flagged = new Set(), promptTok = new Set();
        for (let i = 0; i < o2.nTok; i++) {
          if (o2.tokKind[i] === KIND.PROMPT) promptTok.add(o2.tokCard[i]);
          else if (ZONE_KINDS.includes(o2.tokKind[i]) && (o2.tokAux[i] & 32)) flagged.add(o2.tokKind[i] + ':' + o2.tokCard[i]);
        }
        const zoneTok = new Set();
        for (let i = 0; i < o2.nTok; i++) if (ZONE_KINDS.includes(o2.tokKind[i])) zoneTok.add(o2.tokKind[i] + ':' + o2.tokCard[i]);
        for (const w of want) {
          const [kd, id] = w.split(':').map(Number);
          if (kd === KIND.PROMPT ? !promptTok.has(id) : !(flagged.has(w) || (!zoneTok.has(w) && promptTok.has(id)))) F('b', 'flagMissing', { want: w });
          else if (kd !== KIND.PROMPT && !flagged.has(w)) bump('b.info.flagOnPromptToken');
        }
        for (const f of flagged) if (!want.has(f)) F('b', 'flagStray', { flag: f });
        options.forEach((o, i) => {
          if (!o.key.startsWith('pick|') || prompt.type === 'Attach energy') return;
          const name = o.key.slice(5), t = truth.get(name);
          if (!t) return;
          bump('b.originPicks');
          const r = o2.cand.subarray(i * 6, i * 6 + 6);
          if (!t.has(r[5])) F('b', 'origin', { i, name, got: r[5], truth: [...t] });
          if (t.size > 1) bump('b.info.originAmbiguous');
        });
      }
    }

    // ---- (z) the zone tokens against the engine's zones, at every asked decision
    const zg = inTr ? 'zTr' : 'zOther';
    bump(zg + '.dec');
    const have = kind => {
      const m = new Map();
      for (let i = 0; i < obs.nTok; i++) if (obs.tokKind[i] === kind) m.set(obs.tokCard[i], (m.get(obs.tokCard[i]) || 0) + (enc.canon ? obs.tokAux[i] & 31 : obs.tokAux[i]));
      return m;
    };
    const want = cards => { const m = new Map(); for (const c of cards) m.set(idOf(c), (m.get(idOf(c)) || 0) + 1); return m; };
    const same = (a, b) => a.size === b.size && [...a].every(([x, v]) => b.get(x) === v);
    const zones = [['hand', KIND.HAND, me.hand.cards], ['discard', KIND.MY_DISCARD, me.discard.cards], ['oppDiscard', KIND.OPP_DISCARD, opp.discard.cards],
      ['unseen', KIND.MY_UNSEEN, [...me.deck.cards, ...me.prizes.flatMap(z => z.cards)]]];
    for (const [name, kind, cards] of zones) {
      if (cards.some(c => idOf(c) === 0)) F(zg, 'unknownCard.' + name);
      if (!same(have(kind), want(cards))) F(zg, name, { have: [...have(kind)], want: [...want(cards)] });
    }
    if (k >= 0 && opt.rows !== false) rows.push([k, cls]);
  };
  return { onDecision, result: () => ({ counts, fails, names, rows }) };
}

module.exports = { trainerCheck };

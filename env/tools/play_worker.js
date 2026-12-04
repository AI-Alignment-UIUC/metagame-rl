// One game, a human seat against a bot seat, driven by rl/play_vs_bot.py over stdin/stdout, one JSON object a line
// each way (stdout is JSON only; anything the engine prints goes to stderr).
//
// Commands:
//   { cmd: 'decks' }                                  -> { ok, decks: [{ name, cards }] }
//   { cmd: 'new', humanDeck, botDeck, seed, humanSeat: 1 | 2 | 'random' | 0, history, chain, canon }
//        a deck is a pool name (or a unique part of one) or { name, cards }; humanSeat 0 puts a bot in both seats
//        (the bot-path check, rl/play_vs_bot_check.py); history / chain / canon are the pilot's token-encoder options
//   { cmd: 'step', action }                           action = an index into the options of the open decision
//   { cmd: 'quit' }
// Every game reply: { ok, done, winner, ending, error, turn, steps, next: 'human' | 'bot' | 'none', events, view, prompt,
//   options: [{ i, key, kind, label }], humanSeat, and for next = 'bot' obs (the pilot's token observation as plain arrays) }.
// `events` are the moves played since the last reply, the action itself first, then the single-option decisions of the
// bot seats that are played without asking, as env/runner.js does for every seat. A human's single-option decision is shown.
// The game is built as env/runner.js builds one (Env over the TokenEncoder, both decklists visible), so a bot seat
// sees what it sees in the "games" command of env/remote_worker.js.
'use strict';
const readline = require('readline');
console.log = (...a) => console.error(...a);
const { C } = require('../engine.js');
const { Env } = require('../env.js');
const { TokenEncoder } = require('../tokens.js');
const { allSlots } = require('../legal.js');
const { archivedDecks } = require('../decks.js');
const { Rng } = require('../rng.js');

const decks = archivedDecks();
const tokens = new TokenEncoder();
const STAGE = { [C.Stage.BASIC]: 'Basic', [C.Stage.STAGE_1]: 'Stage 1', [C.Stage.STAGE_2]: 'Stage 2', [C.Stage.RESTORED]: 'Restored' };
const COND = { [C.SpecialCondition.PARALYZED]: 'Paralyzed', [C.SpecialCondition.CONFUSED]: 'Confused', [C.SpecialCondition.ASLEEP]: 'Asleep',
  [C.SpecialCondition.POISONED]: 'Poisoned', [C.SpecialCondition.BURNED]: 'Burned' };
const TYPE_LETTER = ['C', 'G', 'F', 'P', 'W', 'L', 'M', 'D', 'R', 'N', 'Y'];   // CardType: Colorless, Grass, Fighting, ...; Fire = R

const deckByName = d => {
  if (d && typeof d === 'object') return d;
  const x = decks.find(k => k.name === d) || decks.filter(k => k.name.toLowerCase().includes(String(d).toLowerCase()));
  if (Array.isArray(x)) { if (x.length !== 1) throw new Error(`deck "${d}" matches ${x.length} pool decks`); return x[0]; }
  return x;
};

let env = null, t = null, humanId = 0, events = [], deckNames = {};

const humanize = s => String(s || '').toLowerCase().replace(/_/g, ' ');
const otherId = id => (id === 1 ? 2 : 1);
const ownerName = pid => (humanId === 0 ? `P${pid}'s` : pid === humanId ? 'your' : "the bot's");

// "your Active (Pikachu BS)": a slot code relative to the player `actor` that is deciding
function slotText(code, actor, state) {
  if (code === 'E') return 'an empty Bench slot';
  const me = state.players.find(p => p.id === actor);
  const s = allSlots(state, me).find(x => x.code === code);
  const pid = code.startsWith('o') ? otherId(actor) : actor;
  const base = code.replace(/^o/, '');
  const pos = base === 'A' ? 'Active' : `Bench ${Number(base.slice(1)) + 1}`;
  const top = s && s.slot.pokemons.cards.length ? s.slot.pokemons.cards[s.slot.pokemons.cards.length - 1] : null;
  const hidden = s && !s.mine && s.slot.pokemons.isPublic === false;
  return `${ownerName(pid)} ${pos}${top ? ` (${hidden ? 'face down' : top.fullName})` : ''}`;
}

const SLOT_RE = '(?:o?[AB]\\d?|E)';
// A readable label for an option key (the keys of env/legal.js), from the deciding player's side.
function label(key, actor, state, d) {
  const [verb, a, b] = key.split('|');
  const sl = code => slotText(code, actor, state);
  const me = state.players.find(p => p.id === actor);
  switch (verb) {
    case 'pass': return 'End turn';
    case 'attach': return `Attach ${a} to ${sl(b)}`;
    case 'basic': return `Play ${a} to the Bench`;
    case 'evolve': return `Evolve ${sl(b)} into ${a}`;
    case 'trainer': return b === '-' ? `Play ${a}` : `Play ${a} on ${sl(b)}`;
    case 'retreat': return `Retreat to ${sl(a)}`;
    case 'attack': {
      const top = me.active.getPokemonCard();
      const at = top && top.attacks.find(x => x.name === a);
      return at ? `Attack: ${a}${at.damage ? ` (${at.damage})` : ''}` : `Attack: ${a}`;
    }
    case 'power': return /^[HD]/.test(b) && !new RegExp('^' + SLOT_RE + '$').test(b)
      ? `Use Power ${a} (${b[0] === 'H' ? 'from hand' : 'from discard'}: ${b.slice(1)})` : `Use Power ${a} on ${sl(b)}`;
    case 'stadium': return 'Use the Stadium';
    case 'tip': return `Use ${a} on ${sl(b)}`;
    case 'done': return 'Done';
    case 'cancel': return 'Cancel';
    case 'res':
      if (a === 'yes') return 'Yes';
      if (a === 'no') return 'No';
      if (a === 'ok') return 'OK';
      if (b !== undefined) return `${a}: ${b}`;
      return d && d.prompt && d.prompt.values ? `Choose: ${d.prompt.values[Number(a)]}` : `Choice ${a}`;
    case 'pick': {
      const item = key.slice(5);
      let m;
      if ((m = new RegExp(`^(${SLOT_RE}):(.+)>(${SLOT_RE})$`).exec(item))) return `Move ${m[2]} from ${sl(m[1])} to ${sl(m[3])}`;
      if ((m = new RegExp(`^(.+)>(${SLOT_RE})$`).exec(item))) {
        return new RegExp(`^${SLOT_RE}$`).test(m[1]) ? `Move damage from ${sl(m[1])} to ${sl(m[2])}` : `Attach ${m[1]} to ${sl(m[2])}`;
      }
      if (new RegExp(`^${SLOT_RE}$`).test(item)) return `Pick ${sl(item)}`;
      return item === '?' ? 'Pick a hidden card' : `Pick ${item}`;
    }
    default: return key;
  }
}

function slotView(s, mine) {
  const cards = s.pokemons.cards;
  if (!cards.length) return null;
  if (!mine && s.pokemons.isPublic === false) return { hidden: true, name: 'Face-down Pokemon' };
  const top = cards[cards.length - 1];
  const energy = {};
  for (const e of s.energies.cards) energy[e.fullName] = (energy[e.fullName] || 0) + 1;
  return {
    name: top.fullName, stage: STAGE[top.stage] || '', hp: top.hp, damage: s.damage, left: Math.max(0, top.hp - s.damage),
    energy: Object.entries(energy).map(([name, n]) => ({ name, n })), energyCount: s.energies.cards.length,
    tools: s.trainers.cards.map(c => c.fullName), under: cards.slice(0, -1).map(c => c.fullName),
    conditions: s.specialConditions.map(c => COND[c] || String(c)),
    attacks: (top.attacks || []).map(x => ({ name: x.name, cost: (x.cost || []).map(c => TYPE_LETTER[c] || '?').join(''), damage: x.damage })),
    powers: (top.powers || []).map(p => p.name),
  };
}

function sideView(p, pid) {
  const mine = pid === humanId;
  const cardsOf = z => z.cards.map(c => c.fullName);
  return {
    id: pid, name: pid === humanId ? 'You' : humanId === 0 ? `P${pid}` : 'Bot',
    active: slotView(p.active, mine), bench: p.bench.map(b => slotView(b, mine)),
    handCount: p.hand.cards.length, hand: cardsOf(p.hand), deckCount: p.deck.cards.length,
    prizes: p.prizes.reduce((n, z) => n + z.cards.length, 0), discard: cardsOf(p.discard),
    supporter: cardsOf(p.supporter),
  };
}

// The readable state from the human's side (the bot's hand is included for the page's "show bot hand" toggle).
function view() {
  const g = env.game, st = g.state;
  const stadium = C.StateUtils.getStadiumCard(st);
  const players = Object.fromEntries(st.players.map(p => [p.id, sideView(p, p.id)]));
  const hid = humanId || 1;
  return { turn: st.turn, activePlayer: st.players[st.activePlayer].id, human: players[hid], bot: players[otherId(hid)],
           stadium: stadium ? stadium.fullName : null };
}

function promptView(d) {
  if (!d || !d.prompt) return null;
  const p = d.prompt;
  const listed = p.cards ? (p.cards.cards || p.cards) : p.cardList ? p.cardList.cards : null;
  const secret = p.options && p.options.isSecret;
  return { type: p.type, text: humanize(p.message), by: p.playerId,
           cards: Array.isArray(listed) && !secret ? listed.map(c => c.fullName) : null,
           values: p.values || null, picked: env.game.pickKeys(), allowCancel: !!(p.options && p.options.allowCancel) };
}

function toArr(o) {
  return { tokCard: Array.from(o.tokCard), tokKind: Array.from(o.tokKind), tokAux: Array.from(o.tokAux), glob: Array.from(o.glob),
           slots: Array.from(o.slots), cand: Array.from(o.cand), nCand: o.nCand };
}

const seatOf = pid => (humanId === 0 ? 'bot' : pid === humanId ? 'human' : 'bot');

function record(key, d, auto) {
  const st = env.game.state;
  events.push({ seat: seatOf(d.playerId), player: d.playerId, key, label: label(key, d.playerId, st, d), auto: !!auto, turn: st.turn,
                prompt: d.prompt ? humanize(d.prompt.message) : null });
}

// Plays the bot seats' single-option decisions (env/runner.js plays them for every seat).
function settle() {
  while (!t.done) {
    const d = env.game.decision();
    if (!(t.legal.length === 1 && seatOf(t.playerId) === 'bot')) break;
    record(d.options[0].key, d, true);
    t = env.step(t.legal[0]);
  }
}

function reply() {
  const g = env.game;
  const out = { ok: true, done: !!t.done, winner: t.done ? t.winner : null, ending: t.done ? g.ending : null,
                error: t.done && t.error ? String(t.error.message || t.error) : null, turn: g.state.turn, steps: g.steps,
                humanSeat: humanId, deckNames, events, view: view(), prompt: null, options: [], next: 'none' };
  events = [];
  if (!t.done) {
    const d = g.decision();
    out.next = seatOf(t.playerId);
    out.deciding = t.playerId;
    out.prompt = promptView(d);
    out.options = d.options.map((o, i) => ({ i, key: o.key, kind: o.key.split('|')[0], label: label(o.key, t.playerId, g.state, d) }));
    if (out.next === 'bot') { out.obs = toArr(t.obs); out.legal = t.legal; }
  }
  return out;
}

function handle(msg) {
  if (msg.cmd === 'decks') return { ok: true, decks };
  if (msg.cmd === 'new') {
    tokens.history = msg.history || 0; tokens.chain = msg.chain || 0; tokens.canon = msg.canon || 0;
    const seed = msg.seed ?? 1;
    const hs = msg.humanSeat === 'random' ? new Rng((seed ^ 0x9e3779b9) >>> 0).int(2) + 1 : Number(msg.humanSeat ?? 1);
    humanId = hs;
    const hd = deckByName(msg.humanDeck), bd = deckByName(msg.botDeck);
    // humanSeat 0 (both seats bots): humanDeck is seat 1's deck, botDeck seat 2's
    const [deckA, deckB] = hs === 2 ? [bd, hd] : [hd, bd];
    deckNames = { 1: deckA.name, 2: deckB.name };
    env = new Env(tokens, { u8: true });
    events = [];
    t = env.reset(deckA.cards, deckB.cards, seed);
    settle();
    return { ...reply(), seed };
  }
  if (!env) throw new Error('no game: send new first');
  if (msg.cmd === 'step') {
    if (t.done) throw new Error('the game is over');
    const d = env.game.decision();
    if (!Number.isInteger(msg.action) || !t.legal.includes(msg.action)) throw new Error('action ' + msg.action + ' is not on offer');
    record(d.options[msg.action].key, d, false);
    t = env.step(msg.action);
    settle();
    return reply();
  }
  throw new Error('unknown command ' + msg.cmd);
}

const rl = readline.createInterface({ input: process.stdin });
rl.on('line', line => {
  if (!line.trim()) return;
  let out;
  try {
    const msg = JSON.parse(line);
    if (msg.cmd === 'quit') process.exit(0);
    out = handle(msg);
  } catch (e) { out = { ok: false, error: String((e && e.stack) || e) }; }
  process.stdout.write(JSON.stringify(out) + '\n');
});

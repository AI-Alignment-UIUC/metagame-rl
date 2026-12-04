import { atom, read, update } from 'claude-code'
import type { Register } from 'claude-code'

import type { Mood } from '../types'

const PANE = 'perch'
const role = atom({ plugin: 'decidueye-perch', key: 'role' } as const, '')
const root = atom({ plugin: 'decidueye-perch', key: 'root' } as const, '')
const lines = atom({ plugin: 'decidueye-perch', key: 'lines' } as const, [], { shape: 'lines-3' })
const updatedAt = atom({ plugin: 'decidueye-perch', key: 'updatedAt' } as const, 0)
const frame = atom({ plugin: 'decidueye-perch', key: 'frame' } as const, 0)
const calm: Mood = { kind: 'calm', at: 0 }
const mood = atom({ plugin: 'decidueye-perch', key: 'mood' } as const, calm, { shape: 'mood-1' })
const news = atom({ plugin: 'decidueye-perch', key: 'news' } as const, 0)
const sig = atom({ plugin: 'decidueye-perch', key: 'sig' } as const, '')
// What the person set with the pane's buttons.
const petAt = atom({ plugin: 'decidueye-perch', key: 'petAt' } as const, 0)
const pets = atom({ plugin: 'decidueye-perch', key: 'pets' } as const, 0)
const shades = atom({ plugin: 'decidueye-perch', key: 'shades' } as const, false)
const skyPick = atom({ plugin: 'decidueye-perch', key: 'skyPick' } as const, 0)
const detail = atom({ plugin: 'decidueye-perch', key: 'detail' } as const, false)
// Which of DESIGNS is drawn; 0 is the hooded original, Evan's pick so far.
const design = atom({ plugin: 'decidueye-perch', key: 'design' } as const, 0)
// Which of EYE_STYLES draws the eyes; 0 is the pixel eyes.
const eyeStyle = atom({ plugin: 'decidueye-perch', key: 'eyeStyle' } as const, 0)

// One owl per agent: its hood and eye colours, its own night sky, its emoji.
type Sky = { bg: string; stars: string[] }
type Owl = Sky & { name: string; label: string; emoji: string; hood: string; eye: string; iris: [string, string];
  meteor: number; aurora?: boolean }
const OWLS: Record<string, Owl> = {
  implementation: { name: 'fletcher', label: 'implementation', emoji: '🏹', hood: '#4caf50', eye: '#ffcc33',
    bg: '#0b1d1a', stars: ['#e8f6ef', '#9fe3c2', '#ffe9a8'], meteor: 20, iris: ['#ffb300', '#ffd54f'] },
  audit: { name: 'sentinel', label: 'audit', emoji: '🔍', hood: '#3f9f7b', eye: '#ff8a5c',
    bg: '#101533', stars: ['#ffffff', '#b8c7ff', '#ffd8a8'], meteor: 60, iris: ['#ff6a3d', '#ffa07a'] },
  research: { name: 'scholar', label: 'research', emoji: '📖', hood: '#6bbf59', eye: '#c9a0ff',
    bg: '#1b1033', stars: ['#f4e9ff', '#d6b8ff', '#ffe9a8'], meteor: 45, iris: ['#b388ff', '#d9c2ff'] },
}
const OVERSEER: Owl = { name: 'overseer', label: 'coordinator', emoji: '🌙', hood: '#5aa05a', eye: '#7fd4ff',
  bg: '#0a1128', stars: ['#ffffff', '#a8d8ff', '#ffe9a8'], meteor: 45, aurora: true, iris: ['#4fc3f7', '#9be7ff'] }
const owlOf = (r: string) => OWLS[r] ?? OVERSEER
// The sky button walks these after the owl's own sky (pick 0).
const SKIES: Sky[] = [
  { bg: '#2a1030', stars: ['#ffd6e8', '#ffb38a', '#fff0c2'] }, // dusk
  { bg: '#06202b', stars: ['#d9fbff', '#7fe0ff', '#fff3b0'] }, // ocean
  { bg: '#101533', stars: ['#ffffff', '#b8c7ff', '#ffd8a8'] }, // indigo
  { bg: '#1b1033', stars: ['#f4e9ff', '#d6b8ff', '#ffe9a8'] }, // violet
  { bg: '#0b1d1a', stars: ['#e8f6ef', '#9fe3c2', '#ffe9a8'] }, // forest
]

// The owl comes in several designs; the pane's design button walks them. Each
// is drawn on a grid 24 cells wide. MAP names each cell's paint: h hood, f mask
// rim, y eye rim, e eye (two cells an eye, drawn by mood), b beak, k blush, m
// smile, x cord, w wing, c chest, t talon, r branch, i a blank inside the owl;
// a space is sky. A capital letter is the same paint on the filled pale face,
// and F is the bare face.
const FACE = '#f3ecd2'
const PAINT: Record<string, string> = {
  f: '#f3ecd2', y: '#ffffff', b: '#f08a30', k: '#ff9eb5', x: '#e8552d', w: '#8b6b4a', c: '#e6dfc0',
  t: '#f08a30', r: '#7a5535',
}
const ONFACE: Record<string, string> = { b: '#e0701a', k: '#ff8fab', m: '#8a5a3a' }
const BRANCH = String.raw`   ~~~~~~~mm~~mm~~~~~~~ `
const BRANCH_MAP = '   rrrrrrrttrrttrrrrrrr '
// eyes: the top-left cell (art row, column) of each pixel eye's 4 x 2 block, where the design has room.
type Design = { name: string; art: string[]; map: string[]; eyes?: [number, number][] }
const DESIGNS: Design[] = [
  { name: 'goggles', eyes: [[5, 7], [5, 13]],
    art: [
      String.raw`          _/\_          `,
      String.raw`      .--'    '--.      `,
      String.raw`    .'   .-''-.   '.    `,
      String.raw`   /   .'      '.   \   `,
      String.raw`  |  / .--.  .--. \  |  `,
      String.raw`  |  | (o')  (o') |  |  `,
      String.raw`  |  | '--'\/'--' |  |  `,
      String.raw`  |  \ ::  ''  :: /  |  `,
      String.raw`   \  '.        .'  /   `,
      String.raw`    '.  '-.__.-'  .'    `,
      String.raw`      '-._ >< _.-'      `,
      String.raw`     /|/ |||||| \|\     `,
      String.raw`    /_/  ||||||  \_\    `,
      BRANCH,
    ],
    map: [
      '          hhhh          ',
      '      hhhhiiiihhhh      ',
      '    hhiiiffffffiiihh    ',
      '   hiiiffiiiiiiffiiih   ',
      '  hiifiyyyyiiyyyyifiih  ',
      '  hiifiyeeyiiyeeyifiih  ',
      '  hiifiyyyybbyyyyifiih  ',
      '  hiifikkiibbiikkifiih  ',
      '   hiiffiiiiiiiiffiih   ',
      '    hhiiffffffffiihh    ',
      '      hhhhixxihhhh      ',
      '     wwwicccccciwww     ',
      '    wwwiicccccciiwww    ',
      BRANCH_MAP,
    ] },
  // The hood with a leaning crest and a notched brim over a filled pale face:
  // round eyes, blush and a small smile; the cord with its tassels; leaf tips
  // on the wings; long legs.
  { name: 'ranger', eyes: [[4, 7], [4, 13]],
    art: [
      String.raw`           /\_          `,
      String.raw`       .--'   '--.      `,
      String.raw`     .'           '.    `,
      String.raw`    /  '-._ v _.-'  \   `,
      String.raw`   |    o'    o'    |   `,
      String.raw`   |  ::   \/   ::  |   `,
      String.raw`    \              /    `,
      String.raw`     '-.________.-'     `,
      String.raw`        /'-><-'\        `,
      String.raw`      /|/ |||| \|\      `,
      String.raw`     /_/  ||||  \_\     `,
      String.raw`      v   |  |   v      `,
      BRANCH,
    ],
    map: [
      '           hhh          ',
      '       hhhhiiihhhh      ',
      '     hhiiiiiiiiiiihh    ',
      '    hiihhhhFhFhhhhiih   ',
      '   hFFFFEEFFFFEEFFFFh   ',
      '   hFFKKFFFBBFFFKKFFh   ',
      '    hFFFFFFFFFFFFFFh    ',
      '     hhhhhhhhhhhhhh     ',
      '        wxxxxxxw        ',
      '      wwwicccciwww      ',
      '     wwwiicccciiwww     ',
      '      h   ciic   h      ',
      BRANCH_MAP,
    ] },
  // The bow stance: a wing held out to the bow, an arrow quill nocked.
  { name: 'archer',
    art: [
      String.raw`         /\_            `,
      String.raw`      .-'   '-.     )   `,
      String.raw`     /  o' o'  \    |)  `,
      String.raw`     \    \/   /==>>-+->`,
      String.raw`      '-.___.-'     |)  `,
      String.raw`      /'-><-'\     )    `,
      String.raw`     /|/ |||| \|\       `,
      String.raw`    /_/  ||||  \_\      `,
      String.raw`         |  |           `,
      BRANCH,
    ],
    map: [
      '         hhh            ',
      '      hhhiiihhh     w   ',
      '     hFFEEFEEFFh    yw  ',
      '     hFFFFBBFFFhwwhhywyy',
      '      hhhhhhhhh     yw  ',
      '      wxxxxxxw     w    ',
      '     wwwicccciwww       ',
      '    wwwiicccciiwww      ',
      '         ciic           ',
      BRANCH_MAP,
    ] },
  // A small one: the same hood and cord on a round head and a tiny body.
  { name: 'sprout', eyes: [[3, 7], [3, 13]],
    art: [
      String.raw`          _/\_          `,
      String.raw`      .--'    '--.      `,
      String.raw`    .'  '-.  .-'  '.    `,
      String.raw`   /    o'    o'    \   `,
      String.raw`   |  ::   \/   ::  |   `,
      String.raw`    \              /    `,
      String.raw`     '-.__ >< __.-'     `,
      String.raw`         /||||\         `,
      String.raw`         \_||_/         `,
      BRANCH,
    ],
    map: [
      '          hhhh          ',
      '      hhhhiiiihhhh      ',
      '    hhiihhhFFhhhiihh    ',
      '   hFFFFEEFFFFEEFFFFh   ',
      '   hFFKKFFFBBFFFKKFFh   ',
      '    hFFFFFFFFFFFFFFh    ',
      '     hhhhhixxihhhhh     ',
      '         wccccw         ',
      '         wwccww         ',
      BRANCH_MAP,
    ] },
]
const SKY_ROWS = 7
const WIDTH = 24

type Cell = { ch: string; color?: string; bg?: string; dim?: boolean; bold?: boolean }
const hash = (r: number, c: number) => (Math.imul(r + 11, 73856093) ^ Math.imul(c + 7, 19349663)) >>> 0

// The moon sits in the sky's top right corner and walks through its phases.
const MOON_MID = ['(  ', '(| ', '( )', ' |)']
function moon(r: number, c: number, W: number, f: number): Cell | undefined {
  if (r > 2) return undefined
  const row = r === 0 ? ' ,-.' : r === 2 ? " `-'" : ' ' + (MOON_MID[Math.floor(f / 40) % 4] ?? '(  ')
  const ch = row[c - (W - 5)]
  return ch && ch !== ' ' ? { ch, color: f % 8 < 4 ? '#fff3b0' : '#ffe066', bold: true } : undefined
}

// What each owl does in its sky, after Decidueye: it nocks arrow quills hidden
// in its wings and its shots never miss (fletcher's arrows strike a star); a
// quill pins what the sentinel found beside it; the scholar joins stars into a
// constellation; a flock crosses the overseer's sky; and when a turn ends a
// volley of quills rains down over any of them.
function effect(o: Owl, m: Mood, isAlert: boolean, r: number, c: number, f: number, W: number, c0: number, H: number, now: number): Cell | undefined {
  const since = Math.floor((now - m.at) / 1500)
  if (m.kind === 'done' && since < SKY_ROWS + 2 && c % 6 === 2) {
    if (r === since) return { ch: 'v', color: o.hood, bold: true }
    if (r === since - 1 || r === since - 2) return { ch: '|', color: o.hood }
  }
  // Every few minutes another owl glides across the sky, silent as owls fly.
  const glide = f % 160
  const x0 = glide * 2 - 8
  if (r === 4 && x0 < W && c >= x0 && c < x0 + 7) {
    const sprite = glide % 2 ? '-(o,o)-' : '\\(o,o)/'
    return { ch: sprite[c - x0] ?? ' ', color: '#c9a27a', bold: c - x0 === 2 || c - x0 === 4 }
  }
  if (o.name === 'fletcher') {
    const period = m.kind === 'busy' ? 10 : 26
    const t = f % period
    const head = c0 + 18 + t * 4
    if (r === 2 + (Math.floor(f / period) % 3)) {
      if (head >= W - 2) {
        if (c === W - 2 && head < W + 6) return { ch: '*', color: '#ffe066', bold: true }
      } else if (c === head) return { ch: '>', color: '#ffffff', bold: true }
      else if (c >= c0 + 18 && c < head && c >= head - 3) return { ch: '-', color: '#e6dfc0' }
      else if (c >= c0 + 18 && (c === head - 4 || c === head - 5)) return { ch: '>', color: o.hood, bold: true }
    }
  }
  if (o.name === 'sentinel' && isAlert && c === c0 + 22 && r >= H - 5 && r < H - 1) {
    return { ch: r === H - 2 ? 'v' : '|', color: o.eye, bold: true }
  }
  if (o.name === 'scholar') {
    const pts = [[1, 2], [3, 5], [2, 9], [4, 12], [5, 7], [5, 3]]
    const n = Math.floor((f % 44) / 4)
    for (let i = 0; i < pts.length && i < n; i++) {
      const a = pts[i] ?? [0, 0]
      const b = pts[i + 1]
      if (r === a[0] && c === a[1]) return { ch: '*', color: o.eye, bold: true }
      if (b && i + 1 < n && r === Math.round(((a[0] ?? 0) + (b[0] ?? 0)) / 2) && c === Math.round(((a[1] ?? 0) + (b[1] ?? 0)) / 2)) {
        return { ch: '.', color: o.eye }
      }
    }
  }
  if (o.name === 'overseer') {
    const lead = W - 1 - (f % 40) * 3
    for (let i = 0; i < 3; i++) if (r === 3 + (i % 2) && c === lead + i * 3) return { ch: 'v', color: '#c9d1d9' }
  }
  // Fireflies drift low over the branch.
  for (let i = 0; i < 3; i++) {
    const fr = SKY_ROWS - 1 - ((f + i) % 3 === 0 ? 1 : 0)
    const fc = (i * 17 + Math.floor(f / 2) * (i % 2 ? 1 : -1) + 400 * W) % W
    if (r === fr && c === fc && (f + i) % 4 !== 0) return { ch: '.', color: '#b6ff7a', bold: true }
  }
  return undefined
}

// One cell of night sky at frame f: the moon, hearts after a pet, the owl's own
// animation, a falling star now and then, the overseer's aurora, and stars
// that twinkle, change colour and wink out.
function sky(o: Owl, s: Sky, m: Mood, isAlert: boolean, r: number, c: number, f: number, isPetted: boolean, W: number, c0: number, H: number, now: number): Cell {
  const mn = moon(r, c, W, f)
  if (mn) return mn
  if (isPetted && (c + 2 * f) % 7 === 0 && (r + f) % 3 === 0) return { ch: '♥', color: '#ff7aa8', bold: true }
  const fx = effect(o, m, isAlert, r, c, f, W, c0, H, now)
  if (fx) return fx
  const cyc = f % o.meteor
  if (cyc < 7 && r === Math.floor(cyc / 2) && c < W - 6) {
    const head = 2 + cyc * 4
    if (c === head) return { ch: '*', color: '#ffffff', bold: true }
    if (c === head - 1 || c === head - 2) return { ch: '-', color: s.stars[1] }
  }
  if (o.aurora && r < 2 && (c + f + r) % 4 !== 0) {
    return { ch: '~', color: ['#4be3a0', '#7b6cff', '#3fc1c9'][(c + f) % 3], dim: (c + f + r) % 2 === 0 }
  }
  const h = hash(r, c)
  if (h % 9 !== 0) return { ch: ' ' }
  const tw = ((h >>> 5) + f) % 7
  if (tw === 0) return { ch: ' ' }
  const isBig = (h >>> 9) % 5 === 0
  const ch = tw === 1 ? '*' : isBig ? '+' : ['.', "'", '.', '`'][(h >>> 11) % 4] ?? '.'
  return { ch, color: s.stars[((h >>> 14) + Math.floor(f / 12)) % s.stars.length], dim: tw > 4, bold: isBig && tw < 3 }
}

// The eyes. Each eye has an expression, and the pane's eyes button picks how they are drawn: 'pixel'
// paints a round eye 4 cells wide and 2 rows tall in half-block pixels (iris, pupil, catchlight, lids),
// 'iris' paints the two eye cells over a coloured iris, 'line' writes them as text.
type Expr = 'open' | 'wide' | 'narrow' | 'half' | 'closed' | 'happy' | 'heart' | 'low' | 'glint'
type Look = { ex: [Expr, Expr]; emote: string; isAlert: boolean; isAway: boolean }
const EYE_STYLES = ['pixel', 'iris', 'line']
// 4 x 4 pixels an eye: I iris, P pupil, W catchlight, L lid, D lash line, H heart, S lens, '.' the face
// around the eye.
const PIX: Record<Expr, string[]> = {
  open: ['.II.', 'IPWI', 'IPPI', '.II.'],
  wide: ['.II.', 'PPWP', 'PPPP', '.II.'],
  narrow: ['.II.', 'IIWI', 'IPII', '.II.'],
  half: ['LLLL', 'LLLL', 'IPPI', '.II.'],
  closed: ['....', 'LLLL', 'LDDL', '....'],
  happy: ['....', '.DD.', 'D..D', '....'],
  heart: ['H..H', 'HHHH', 'HHHH', '.HH.'],
  low: ['LLLL', 'LLLL', 'IIWI', 'IPPI'],
  glint: ['.II.', 'IPPI', 'IPPI', '.II.'],
}
const SHADES_PIX = ['SSSS', 'SWSS', 'SSSS', '.SS.']
// Where a sweeping glint goes round the iris, one step a frame.
const RING: [number, number][] = [[0, 1], [0, 2], [1, 3], [2, 3], [3, 2], [3, 1], [2, 0], [1, 0]]
// The two eye cells of the 'iris' style: their characters, their paints, and the cell's own paint.
const IRIS: Record<Expr, [string, string, string, string, string]> = {
  open: ['●', '·', 'P', 'W', 'I'],
  wide: ['●', '●', 'P', 'P', 'I'],
  narrow: ['•', '·', 'P', 'W', 'I'],
  half: ['▄', '▄', 'I', 'I', 'L'],
  closed: ['─', '─', 'D', 'D', '.'],
  happy: ['^', '^', 'D', 'D', '.'],
  heart: ['♥', '♥', 'H', 'H', '.'],
  low: ['▄', '▄', 'P', 'P', 'L'],
  glint: ['●', '*', 'P', 'W', 'I'],
}
const LINE: Record<Expr, string> = {
  open: "o'", wide: 'OO', narrow: 'o.', half: "-'", closed: '--', happy: '^^', heart: '<3', low: '..', glint: 'o*',
}

// An eye's pixels this frame: its expression, a glint going round while it scans, and the streak of a
// falling star crossing it (its reflection).
function eyeGrid(ex: Expr, f: number, streak: number, hasShades: boolean): string[] {
  if (hasShades) return SHADES_PIX
  const g = PIX[ex].map(row => row.split(''))
  if (ex === 'glint') {
    const [r, c] = RING[f % RING.length] ?? [0, 1]
    const row = g[r]
    if (row) row[c] = 'W'
  }
  const row1 = g[1]
  if (streak >= 0 && row1 && (ex === 'open' || ex === 'narrow' || ex === 'wide')) row1[streak] = 'W'
  return g.map(row => row.join(''))
}

// The colour of one eye pixel. The iris glows brighter every few seconds, and all the while it is alert.
function pixColor(px: string, o: Owl, f: number, around: string, isFilled: boolean, isAlert: boolean): string {
  if (px === 'I') return isAlert || f % 10 < 3 ? o.iris[1] : o.iris[0]
  if (px === 'P') return '#0b0b0f'
  if (px === 'W') return '#ffffff'
  if (px === 'L') return isFilled ? '#d8cba0' : o.hood
  if (px === 'D') return isFilled ? '#2b1d12' : '#e6dfc0'
  if (px === 'H') return '#ff5d8f'
  if (px === 'S') return '#1d2330'
  return around
}

// The whole drawing as rows of W cells: the sky, then the owl in the middle.
function canvas(o: Owl, s: Sky, dz: Design, f: number, look: Look, hasShades: boolean, isPetted: boolean, W: number, m: Mood, now: number, style: number): Cell[][] {
  const rows: Cell[][] = []
  const c0 = Math.floor((W - WIDTH) / 2)
  const H = SKY_ROWS + dz.art.length
  const isAlert = look.isAlert
  // Owl motion: the head (the rows above the cord) tilts to one side and back, the crest sways,
  // the wings flick out, and with its head turned right round the beak is out of sight.
  const cordRow = Math.max(1, dz.map.findIndex(line => line.includes('x')))
  // Owls can't move their eyes, so this one looks about with its head: a peer to each side, a bob from
  // side to side to judge distance, and now and then a turn right round (about 270 degrees) and back.
  const g = f % 60
  const TURN: Record<number, number> = { 5: -1, 6: -1, 12: 1, 13: 1, 20: 1, 21: -1, 22: 1, 23: -1, 38: 1, 39: 2, 42: -2, 43: -1 }
  const tilt = TURN[g] ?? 0
  const isFlap = f % 16 === 8 || f % 16 === 9
  const isAway = look.isAway
  const isHoot = look.emote === '♪'
  // Pixel eyes need a design with room for them (two 4 x 2 blocks); the others fall back to iris eyes.
  const blocks = dz.eyes ?? []
  const pixelOn = style === 0 && blocks.length === 2
  const cyc = f % o.meteor
  const streak = cyc < 7 ? Math.min(3, Math.floor((cyc * 4) / 7)) : -1
  const grids = pixelOn ? [eyeGrid(look.ex[0], f, streak, hasShades), eyeGrid(look.ex[1], f, streak, hasShades)] : []
  const [b0r, b0c] = blocks[0] ?? [-9, -9]
  const b1c = blocks[1]?.[1] ?? -9
  for (let r = 0; r < H; r++) {
    const row: Cell[] = []
    const a = r - SKY_ROWS
    const map = a >= 0 ? dz.map[a] ?? '' : ''
    const art = a >= 0 ? dz.art[a] ?? '' : ''
    // This row's eye cells, left eye first: two cells an eye.
    const eyeCols: number[] = []
    for (let c = 0; c < WIDTH; c++) if ((map[c] ?? ' ').toLowerCase() === 'e') eyeCols.push(c)
    const half = eyeCols.length / 2
    const first = eyeCols[0] ?? -9
    const lastCol = eyeCols[eyeCols.length - 1] ?? -9
    for (let gc = 0; gc < W; gc++) {
      const lean = a >= 0 && a < cordRow ? tilt + (a === 0 ? [0, 1, 0, -1][f % 4] ?? 0 : 0) : 0
      const c = gc - c0 - lean
      const k = c >= 0 && c < WIDTH ? map[c] ?? ' ' : ' '
      const low = k.toLowerCase()
      const bg = k !== ' ' && k !== low ? FACE : undefined
      const n = eyeCols.indexOf(c)
      const blk = pixelOn && !isAway ? blocks.findIndex(([er, ec]) => a >= er && a <= er + 1 && c >= ec && c <= ec + 3) : -1
      const isBridge = pixelOn && hasShades && !isAway && a === b0r && c > b0c + 3 && c < b1c
      if (!pixelOn && hasShades && !isAway && eyeCols.length >= 4 && c >= first - 1 && c <= lastCol + 1) {
        // Shades: a lens over each eye and a bridge between them.
        const l2 = eyeCols[half - 1] ?? first
        const r1 = eyeCols[half] ?? lastCol
        const ch = n >= 0 ? '#' : c === first - 1 || c === r1 - 1 ? '[' : c === l2 + 1 || c === lastCol + 1 ? ']' : '-'
        row.push({ ch, color: n >= 0 ? '#3a4150' : '#8a93a0', bold: true, bg })
      } else if (k === ' ') row.push(sky(o, s, m, isAlert, r, gc, f, isPetted, W, c0, H, now))
      else if (isAway && a >= 1 && a < cordRow && low !== 'h') {
        // The back of its head: feathers where the face was.
        row.push({ ch: (a * 3 + c) % 4 === 0 ? 'v' : (a + c) % 2 ? "'" : ' ', color: o.hood, dim: (a + c) % 3 === 0 })
      }
      else if (blk >= 0) {
        // One cell of a pixel eye: '▀' paints its top pixel, the cell's background its bottom one.
        const [er, ec] = blocks[blk] ?? [0, 0]
        const grid = grids[blk] ?? SHADES_PIX
        const top = grid[2 * (a - er)]?.[c - ec] ?? '.'
        const bot = grid[2 * (a - er) + 1]?.[c - ec] ?? '.'
        const around = bg ?? s.bg
        row.push({ ch: '▀', color: pixColor(top, o, f, around, !!bg, isAlert), bg: pixColor(bot, o, f, around, !!bg, isAlert) })
      }
      else if (isBridge) row.push({ ch: '▀', color: '#8a93a0', bg })
      else if (k === 'i' || k === 'F') row.push({ ch: ' ', bg })
      else if (low === 'e') {
        const which = n < half ? 0 : 1
        const ex = look.ex[which]
        const idx = which === 0 ? n : n - half
        if (style === 2) {
          // Line eyes: text, with a glint of moonlight every few seconds.
          const text = ex === 'glint' && f % 2 ? "o'" : LINE[ex]
          row.push({ ch: text[idx] ?? 'o', color: bg ? '#2b1d12' : f % 7 < 2 ? '#ffffff' : o.eye, bold: true, bg })
        } else {
          // Iris eyes: a pupil and a catchlight over a coloured iris.
          const spec = IRIS[ex]
          const around = bg ?? s.bg
          const ch = idx === 0 ? spec[0] : ex === 'glint' && f % 2 ? '·' : spec[1]
          const fg = pixColor(idx === 0 ? spec[2] : spec[3], o, f, around, !!bg, isAlert)
          row.push({ ch, color: fg, bold: true, bg: pixColor(spec[4], o, f, around, !!bg, isAlert) })
        }
      } else {
        const paint = low === 'h' ? o.hood : (bg ? ONFACE[low] : undefined) ?? PAINT[low]
        const drawn = art[c] ?? ' '
        // Wings flick out; a hoot puffs the throat where the cord ties.
        const ch = isFlap && low === 'w' ? (c < 12 ? '<' : '>') : isHoot && low === 'x' ? (c < 12 ? '(' : ')') : drawn
        row.push({ ch, color: paint, bg })
      }
    }
    // The emote sits beside the crest and takes the place of the cells it covers.
    if (a === 0 && look.emote) {
      const wide = 1 + [...look.emote].reduce((sum, ch) => sum + (ch.charCodeAt(0) > 127 ? 2 : 1), 0)
      const at = c0 + 18
      row.splice(at, Math.min(wide, W - at), { ch: ' ' + look.emote, color: '#ffffff', bold: true })
    }
    rows.push(row)
  }
  return rows
}

// Neighbouring cells of one paint become one Text.
function runs(cells: Cell[]): Cell[] {
  const out: Cell[] = []
  for (const c of cells) {
    const p = out[out.length - 1]
    if (p && p.color === c.color && p.bg === c.bg && !!p.dim === !!c.dim && !!p.bold === !!c.bold) p.ch += c.ch
    else out.push({ ...c })
  }
  return out
}

// What the owl is doing, as each eye's expression and an emote beside its crest.
const both = (x: Expr): [Expr, Expr] => [x, x]
function face(o: Owl, m: Mood, newsAt: number, pettedAt: number, f: number, now: number): Look {
  const look = (ex: [Expr, Expr], emote = '', isAlert = false, isAway = false): Look => ({ ex, emote, isAlert, isAway })
  if (now - pettedAt < 8000) return look(both('heart'), ['💚', '💛', '💜'][f % 3] ?? '💚')
  if ((m.kind === 'alert' && now - m.at < 90000) || (newsAt > 0 && now - newsAt < 120000)) {
    return look(both('wide'), f % 2 ? '❗' : '!', true)
  }
  if (m.kind === 'busy') {
    // At work: fletcher aims with one eye shut, a glint sweeps the sentinel's eyes, the scholar reads.
    const dots = o.emoji + '.'.repeat(1 + (f % 3))
    if (o.name === 'fletcher') return look(f % 5 === 0 ? both('closed') : ['closed', 'narrow'], dots)
    if (o.name === 'sentinel') return look(f % 6 === 0 ? both('closed') : both('glint'), dots)
    if (o.name === 'scholar') return look(f % 7 === 0 ? both('closed') : both('low'), dots)
    return look(f % 5 === 0 ? both('closed') : both('open'), dots)
  }
  if (m.kind === 'done' && now - m.at < 90000) return look(both('happy'), '✨')
  if (m.at > 0 && now - m.at > 180000) {
    // Asleep, and now and then it peeks with one eye.
    return look(f % 20 === 0 ? ['half', 'closed'] : both('closed'), '💤' + (['z', 'zZ', 'zZz'][f % 3] ?? 'z'))
  }
  // Calm: slow blinks, a wink and a hoot. Its pupils widen in the dark of the new moon and narrow under the
  // full moon. While its head is turned right round (see canvas) its face is out of sight.
  const g = f % 60
  if (g === 40 || g === 41) return look(both('open'), '', false, true)
  if (g === 31) return look(['open', 'closed'])
  if (f % 9 === 0) return look(both('closed'))
  if (f % 9 === 8) return look(both('half'))
  const phase = Math.floor(f / 40) % 4
  return look(both(phase === 2 ? 'narrow' : phase === 0 ? 'wide' : 'open'), g >= 50 && g < 54 ? '♪' : '')
}

const cut = (s: string, n: number) => (s.length > n ? s.slice(0, Math.max(1, n)) : s)
function wrap(s: string, n: number, max: number): string[] {
  const out: string[] = []
  let cur = ''
  for (const w of s.split(/\s+/)) {
    if (cur && cur.length + 1 + w.length > n) { out.push(cur); cur = w } else cur = cur ? cur + ' ' + w : w
  }
  if (cur) out.push(cur)
  return out.slice(0, max).map(l => cut(l, n))
}

// One CSV line: quoted fields may hold commas and doubled quotes.
function parseCsvLine(line: string): string[] {
  const out: string[] = []
  let cur = ''
  let q = false
  for (let i = 0; i < line.length; i++) {
    const c = line[i]
    if (q) {
      if (c === '"' && line[i + 1] === '"') { cur += '"'; i++ }
      else if (c === '"') q = false
      else cur += c
    } else if (c === '"') q = true
    else if (c === ',') { out.push(cur); cur = '' }
    else cur += c
  }
  out.push(cur)
  return out
}

const splitLines = (t: string) => t.split(/\r?\n/)
const last = (ls: string[], re: RegExp) => [...ls].reverse().find(l => re.test(l))
const lastN = (ls: string[], re: RegExp, n: number) => ls.filter(l => re.test(l)).slice(-n)

// Reads the project's files into the section's lines. A line that starts with
// '§' is a heading and one that starts with '+' shows only under "more"; a
// missing or unreadable file shows '-'.
async function refresh($: any, r: string, base: string) {
  const file = async (p: string): Promise<string[] | null> => {
    try {
      const t = await $.fs.read(`${base}/${p}`)
      return typeof t === 'string' ? splitLines(t) : null
    } catch { return null }
  }
  const plan = await file('notes/plan.csv')
  const audits = await file('notes/audits.md')
  const prog = await file('notes/progress-log.md')
  const rows: Record<string, string>[] = []
  if (plan && plan.length) {
    const head = parseCsvLine(plan[0] ?? '').map(h => h.trim())
    for (const l of plan.slice(1)) {
      if (!l.trim()) continue
      const f = parseCsvLine(l)
      const row: Record<string, string> = {}
      head.forEach((h, i) => { row[h] = f[i] ?? '' })
      rows.push(row)
    }
  }
  const more = (ls: string[], n: number) => ls.map((l, i) => (i < n ? l : '+' + l))
  const aud = audits && last(audits, /^## A\d+/)?.replace(/^## /, '')
  const calls = audits ? lastN(audits, /^RESEARCH CALL:/, 3).reverse() : []
  let out: string[] = []
  if (r === 'implementation') {
    const open = rows.filter(x => !(x.status ?? '').startsWith('done'))
    const hot = (x: Record<string, string>) => /^(running|ready|approved)/.test(x.status ?? '')
    const queue = [...open.filter(hot), ...open.filter(x => !hot(x))].slice(0, 16).map(x => `${x.id}  ${x.status}`)
    out = ['§Queue', ...(plan ? (queue.length ? more(queue, 8) : ['(none open)']) : ['-'])]
  } else if (r === 'audit') {
    out = ['§Audit', aud || '-', ...(calls.length ? more(calls, 1) : ['-'])]
  } else if (r === 'research') {
    const design = await file('notes/design.md')
    out = ['§Calls and notes', ...(calls.length ? more(calls, 2) : ['-']), ...(design ? lastN(design, /^## /, 3) : [])]
  } else {
    const counts = new Map<string, number>()
    for (const x of rows) {
      const w = (x.status ?? '').trim().split(/\s+/)[0] || '?'
      counts.set(w, (counts.get(w) ?? 0) + 1)
    }
    out = ['§Flock', aud || '-', plan ? [...counts].map(([w, n]) => `${w} ${n}`).join(' · ') || '-' : '-']
  }
  // Every owl ends with the newest log entries: the most recent progress.
  const latest = prog ? lastN(prog, /^### #\d+/, 3).reverse().map(l => l.replace(/^### /, '')) : []
  out.push('§Latest', ...(latest.length ? more(latest, 1) : ['-']))
  // Something new in what this owl watches raises its exclamation for a while.
  const now = Date.now()
  const before = await read($, sig)
  const after = out.join('|')
  if (before && before !== after) await update($, news, () => now)
  await update($, sig, () => after)
  await update($, lines, () => out)
  await update($, updatedAt, () => now)
}

let timers: { cancel: () => void }[] = []

export const register: Register = (on, options) => {
  on('session.start', async ($, e, next) => {
    const r = (await $.env.get('PERCH_ROLE')) ?? ''
    // cwd may end in a separator or use either kind; metagame-rl is its own root.
    const cwd = e.cwd.replace(/[\\/]+$/, '').replace(/\\/g, '/')
    const base = cwd.split('/').pop() === 'metagame-rl' ? cwd : cwd + '/metagame-rl'
    const o = owlOf(r)
    await update($, role, () => r)
    await update($, root, () => base)
    await $.command.register({ name: 'perch', description: 'Open the perch pane' })
    // Opened unasked, the pane seats only from 144 columns; /perch (a person's
    // ask) seats it at any width. The sky's colour is asked of the surface.
    const title = `${o.name} · ${o.label}`
    void $.ui.open({ id: PANE, title, backgroundColor: o.bg }).catch(() => $.ui.open({ id: PANE, title }))

    timers.forEach(t => t.cancel())
    const go = () => refresh($, r, base).catch(() => {})
    void go()
    timers = [
      $.clock.every(60000, go),
      $.clock.every(1500, () => void update($, frame, n => n + 1)),
    ]
    return next(e)
  })

  on('command.run', { command: 'perch' }, async $ => {
    const o = owlOf(await read($, role))
    await $.ui.open({ id: PANE, title: `${o.name} · ${o.label}`, backgroundColor: o.bg })
    return { text: 'Perch pane opened. Its buttons: p pet, s shades, k sky, m more, r refresh, d design, e eyes.' }
  })

  // The owl's mood follows the session: at work in a turn, startled by a tool
  // that failed, pleased when the turn ends, asleep after a few idle minutes.
  on('turn.start', async ($, e, next) => {
    await update($, mood, () => ({ kind: 'busy', at: Date.now() }))
    return next(e)
  })
  on('turn.complete', async ($, e, next) => {
    const done = await next(e)
    await update($, mood, () => ({ kind: 'done', at: Date.now() }))
    return done
  })
  on('tool.call', async ($, e, next) => {
    const ran = await next(e)
    if ((ran as { isError?: boolean }).isError) await update($, mood, () => ({ kind: 'alert', at: Date.now() }))
    return ran
  })

  on('ui.render', { component: 'Pane', requestId: PANE }, async ($, e) => {
    const { Box, Text, Button } = $.ui.resolve(e)
    const o = owlOf(await read($, role))
    const f = await read($, frame)
    const ls = await read($, lines)
    const at = await read($, updatedAt)
    const pettedAt = await read($, petAt)
    const petCount = await read($, pets)
    const hasShades = await read($, shades)
    const pick = await read($, skyPick)
    const isDetailed = await read($, detail)
    const dz = DESIGNS[(await read($, design)) % DESIGNS.length] ?? DESIGNS[0]!
    const style = (await read($, eyeStyle)) % EYE_STYLES.length
    const w = e.props.bodyColumns
    const now = Date.now()
    const isPetted = now - pettedAt < 8000
    const m = await read($, mood)
    const look = face(o, m, await read($, news), pettedAt, f, now)
    // The sky spans the pane; the owl stays 24 cells wide in its middle.
    const W = Math.max(WIDTH, Math.min(64, w))
    const s: Sky = pick > 0 ? SKIES[(pick - 1) % SKIES.length] ?? o : o

    // The section: headings, one row a line, calls and log entries wrapped;
    // lines marked '+' show only under "more".
    const sec: { text: string; isHead: boolean }[] = []
    for (const raw of ls) {
      if (raw.startsWith('+') && !isDetailed) continue
      const l = raw.startsWith('+') ? raw.slice(1) : raw
      if (l.startsWith('§')) sec.push({ text: cut(l.slice(1), w), isHead: true })
      else if (/^(RESEARCH CALL:|#\d+ )/.test(l)) sec.push(...wrap(l, w, isDetailed ? 5 : 3).map(text => ({ text, isHead: false })))
      else sec.push({ text: cut(l, w), isHead: false })
    }
    if (!ls.length) sec.push({ text: '-', isHead: false })
    const d = new Date(at)
    const pad = (n: number) => String(n).padStart(2, '0')
    const foot = (at ? `updated ${pad(d.getHours())}:${pad(d.getMinutes())}` : 'updated --:--') + (petCount ? ` · pets ${petCount}` : '')

    // The drawing gives way from its top (sky first) when the pane is short,
    // and is cut evenly at both sides when the pane is narrow.
    let art = canvas(o, s, dz, f, look, hasShades, isPetted, W, m, now, style)
    const room = (e.viewport?.rows ?? 46) - 4 - sec.length - 4
    art = art.slice(Math.max(0, art.length - Math.max(0, room)))
    const skip = Math.max(0, Math.floor((W - w) / 2))
    return (
      <Box flexDirection="column">
        {art.map(row => (
          <Box flexDirection="row">
            {runs(row.slice(skip, skip + Math.max(1, w))).map(c => (
              <Text color={c.color} backgroundColor={c.bg ?? s.bg} dimColor={c.dim} bold={c.bold}>{c.ch}</Text>
            ))}
          </Box>
        ))}
        <Text bold color={o.hood}>{cut(`${o.name} · ${o.label} · ${dz.name}`, w)}</Text>
        <Box flexDirection="row">
          <Button key="pet" label="pet" hotkey="p" plain onPress={async () => {
            await update($, petAt, () => Date.now())
            await update($, pets, n => n + 1)
          }} />
          <Text> </Text>
          <Button key="shades" label={hasShades ? 'no shades' : 'shades'} hotkey="s" plain onPress={() => update($, shades, v => !v)} />
          <Text> </Text>
          <Button key="sky" label="sky" hotkey="k" plain onPress={() => update($, skyPick, n => (n + 1) % (SKIES.length + 1))} />
        </Box>
        <Box flexDirection="row">
          <Button key="more" label={isDetailed ? 'less' : 'more'} hotkey="m" plain onPress={() => update($, detail, v => !v)} />
          <Text> </Text>
          <Button key="refresh" label="refresh" hotkey="r" plain onPress={async () => {
            await refresh($, await read($, role), await read($, root))
          }} />
          <Text> </Text>
          <Button key="design" label="design" hotkey="d" plain onPress={() => update($, design, n => (n + 1) % DESIGNS.length)} />
          <Text> </Text>
          <Button key="eyes" label={`eyes: ${EYE_STYLES[style] ?? 'pixel'}`} hotkey="e" plain onPress={() => update($, eyeStyle, n => (n + 1) % EYE_STYLES.length)} />
        </Box>
        {sec.map(l => (
          <Text bold={l.isHead} color={l.isHead ? o.eye : undefined}>{l.text}</Text>
        ))}
        <Text dimColor>{cut(foot, w)}</Text>
      </Box>
    )
  })
}

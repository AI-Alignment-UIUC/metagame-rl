// What the owl is doing: at work in a turn, startled, pleased, or calm; `at` is when it began (epoch ms).
export type Mood = { kind: 'calm' | 'busy' | 'alert' | 'done'; at: number }

declare module 'claude-code' {
  interface PluginState {
    'decidueye-perch': {
      // PERCH_ROLE as read at session start ('' when unset)
      role: string
      // metagame-rl project root, forward slashes
      root: string
      // the role's section, one string per line ('§' starts a heading, '+' a line shown under "more")
      lines: Shaped<string[]>
      // epoch ms of the last successful refresh; 0 before the first
      updatedAt: number
      // animation frame counter, advanced every 1.5 s
      frame: number
      // the owl's mood, set by turn and tool events
      mood: Shaped<Mood>
      // epoch ms when the watched lines last changed; 0 if never
      news: number
      // the watched lines joined, to notice a change at the next refresh
      sig: string
      // the pane's buttons: when the owl was last petted and how often, shades on, the sky picked, more detail
      petAt: number
      pets: number
      shades: boolean
      skyPick: number
      detail: boolean
      // which design of the owl is drawn (an index into the module's DESIGNS)
      design: number
      // how the eyes are drawn (an index into the module's EYE_STYLES)
      eyeStyle: number
    }
  }
}

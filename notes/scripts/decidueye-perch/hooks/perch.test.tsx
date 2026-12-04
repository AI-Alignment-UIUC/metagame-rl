import { expect, mock, test } from 'claude-code/testing'

const PANE = {
  plugin: 'decidueye-perch',
  component: 'Pane',
  requestId: 'perch',
  props: {
    title: 'perch',
    isFocused: false,
    bodyColumns: 40,
    placement: 'dock',
    scroll: { offset: 0, bodyRows: 30 },
    view: {},
  },
} as const

// The role is read at session start; every read of a project file fails, and
// the pane must still draw.
async function seen(on: any, $: any, vars: Record<string, string>, word: RegExp) {
  mock.env(on, vars)
  mock.clock(on)
  on('command.register', () => ({ value: { command: 'perch' } }))
  on('ui.open', () => ({ value: { isPlaced: true } }))
  on('fs.read', () => {
    throw new Error('ENOENT')
  })
  on('session.start', (_: any, e: any) => ({ cwd: e.cwd }))
  await $.session.start({ cwd: 'C:\\x\\metagame-rl', surface: 'desktop', isInteractive: true })
  for (const surface of ['terminal', 'desktop'] as const) {
    const ui = await $.ui.mount({ ...PANE, surface })
    expect((await ui.find({ type: 'Text', text: word }))?.text).toMatch(word)
    // The pixel eyes are drawn in half blocks.
    expect((await ui.find({ type: 'Text', text: /▀/ }))?.text).toMatch(/▀/)
    await ui.unmount()
  }
}

test('research role shows scholar', async ($, on) => {
  await seen(on, $, { PERCH_ROLE: 'research' }, /scholar/)
})

test('no role shows overseer', async ($, on) => {
  await seen(on, $, {}, /overseer/)
})

// A read that succeeds: the queue lists the plan's open rows and leaves out the
// done ones, through a quoted field that holds a comma and doubled quotes.
test('implementation role lists open plan rows', async ($, on) => {
  mock.env(on, { PERCH_ROLE: 'implementation' })
  mock.clock(on)
  on('command.register', () => ({ value: { command: 'perch' } }))
  on('ui.open', () => ({ value: { isPlaced: true } }))
  on('fs.read', (_: any, e: any) => {
    if (!String(e.path).replace(/\\/g, '/').endsWith('notes/plan.csv')) throw new Error('ENOENT')
    return {
      value:
        'id,question,status,result\nV1,"a, quoted ""q""",done,ok\nP2,x,ready,\nD9,y,proposed (needs P2),\n',
    }
  })
  on('session.start', (_: any, e: any) => ({ cwd: e.cwd }))
  await $.session.start({ cwd: 'C:\\x\\metagame-rl', surface: 'terminal', isInteractive: true })
  for (let i = 0; i < 3000; i++) await Promise.resolve() // the first refresh is not awaited
  const ui = await $.ui.mount({ ...PANE, surface: 'terminal' })
  expect((await ui.find({ type: 'Text', text: /P2\s+ready/ }))?.text).toMatch(/P2\s+ready/)
  expect((await ui.find({ type: 'Text', text: /D9\s+proposed/ }))?.text).toMatch(/D9/)
  expect((await ui.find({ type: 'Text', text: /^V1/ }))?.text).toBe(undefined)
  expect((await ui.find({ type: 'Text', text: /fletcher/ }))?.text).toMatch(/fletcher/)
  await ui.unmount()
})

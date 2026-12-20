export {}

type Snapshot = {
  id: string, issue: string, title: string, attempt: number, version: number,
  phase: string, head: string, stage: string, budgetCents: number, spent: number,
  held: number, updated: string, event?: string
}

const sheet = document.createElement('style')
sheet.textContent = `
*{box-sizing:border-box}
body{margin:0;color:#122832;background:#f2f5f6;font:15px/1.5 system-ui,sans-serif}
main{width:min(1140px,94%);margin:0 auto 60px}header,.row,.top{display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap}
header{padding:21px 0;border-bottom:1px solid #d5dfe2}header b{font:bold 17px ui-monospace,monospace}
.top{margin:30px 0 24px}h1,h2,p{margin:0}h1{font-size:34px;letter-spacing:-.05em}h2{font-size:21px;letter-spacing:-.02em;margin:8px 0}
small,code,time{font:13px/1.5 ui-monospace,monospace;color:#4a636e}small{display:block}
button{color:inherit;background:#fff;border:1px solid #cfdbdf;border-radius:10px;padding:10px 18px;font:inherit;cursor:pointer}
button:hover{border-color:#168262}button:disabled{opacity:.6;cursor:progress}button:focus-visible{outline:3px solid #16a07c}
.layout{display:grid;grid-template-columns:minmax(260px,34%) minmax(0,1fr);gap:22px}
aside,article{overflow-wrap:anywhere;min-width:0}aside button{display:block;width:100%;margin-bottom:10px;text-align:left;padding:16px}
aside b{display:block;margin:10px 0}aside button[aria-pressed=true]{border-color:#0f795f;box-shadow:inset 4px 0 #0f795f}
article{background:white;border:1px solid #d8e1e4;border-radius:14px;padding:25px}code{display:block}
i{border-radius:20px;padding:4px 10px;background:#e6eefb;color:#294a87;font:bold 12px ui-monospace,monospace}
i[data-phase=blocked],i[data-phase=cancelled]{background:#feeae3;color:#912f0d}
i[data-phase=approved],i[data-phase=ready]{background:#dbf4ea;color:#075e40}
.metrics{display:grid;grid-template-columns:repeat(3,1fr);gap:12px;margin:20px 0}
.metrics div{background:#f4f7f8;padding:12px;border-radius:10px}.metrics b{font-size:23px}
ol{margin:16px 0 0;padding:0;list-style:none}li{display:grid;grid-template-columns:1fr 85px 1.3fr 1fr;gap:10px;padding:10px 0;border-top:1px solid #e7edef}
li[data-event=stale]{color:#a0391a}footer{margin-top:22px;color:#516972}
@media(max-width:740px){.layout{grid-template-columns:1fr}.metrics{gap:5px}.metrics div{padding:8px}.metrics b{font-size:18px}
article{padding:16px}li{grid-template-columns:1fr 1fr}.top{margin:20px 0 14px}h1{font-size:28px}}
`
document.head.append(sheet)

function el<T extends keyof HTMLElementTagNameMap>(tag: T, text = '', cls = '') {
  const element = document.createElement(tag)
  element.textContent = text
  element.className = cls
  return element
}
function row(...children: HTMLElement[]) {
  const group = el('div', '', 'row')
  group.append(...children)
  return group
}
function badge(r: Snapshot) {
  const chip = el('i', r.stage || r.phase)
  chip.dataset.phase = r.phase
  return chip
}
async function load(path: string): Promise<Snapshot[]> {
  const response = await fetch(path, { cache: 'no-store' })
  if (!response.ok) throw new Error('Request failed')
  return response.json()
}
const main = document.querySelector('main')!
const header = el('header')
header.append(el('b', '>_ exit-status-zero'), el('small', 'LOCAL  /  READ ONLY'))
const top = el('div', '', 'top')
const refresh = el('button', 'Refresh')
const status = el('small')
status.setAttribute('role', 'status')
top.append(el('h1', 'Delivery runs'), row(status, refresh))
const grid = el('div', '', 'layout')
const list = el('aside')
const detail = el('article')
grid.append(list, detail)
main.replaceChildren(header, top, grid, el('footer', 'Timestamps in UTC. Costs are reported by workers. Refresh to see changes.'))

let selected = ''
let generation = 0
const cost = (c: number) => '$' + (c / 100).toFixed(2)
async function select(r: Snapshot) {
  selected = r.id
  const current = ++generation
  for (const button of list.querySelectorAll('button')) {
    button.setAttribute('aria-pressed', String(button.dataset.id === selected))
  }
  detail.replaceChildren(row(el('small', r.issue + ' · ATTEMPT ' + r.attempt), badge(r)),
    el('h2', r.title), el('code', r.head || 'Awaiting candidate'), el('small', 'Run ' + r.id))
  const metrics = el('div', '', 'metrics')
  for (const [label, cents] of [['Spent', r.spent], ['Held', r.held], ['Budget', r.budgetCents]] as const) {
    const cell = el('div')
    cell.append(el('small', label), el('b', cost(cents)))
    metrics.append(cell)
  }
  const timeline = el('ol')
  const heading = el('b', 'Loading history…')
  detail.append(metrics, heading, timeline)
  try {
    const events = await load('/v1/runs/' + encodeURIComponent(r.id) + '/events')
    if (generation !== current) return
    heading.textContent = events.at(-1)?.version === r.version ? 'Run history' : 'New activity available · refresh the summary'
    for (const event of events.reverse()) {
      const item = el('li')
      item.dataset.event = event.event
      item.append(el('time', event.updated.slice(11, 19)), el('code', '#' + event.attempt),
        el('b', event.event), el('span', event.stage || event.phase))
      timeline.append(item)
    }
  } catch { heading.textContent = 'History unavailable. Refresh to try again.' }
}
async function update() {
  refresh.disabled = true
  status.textContent = 'Fetching runs…'
  try {
    const runs = await load('/v1/runs')
    runs.sort((a, b) => Date.parse(b.updated) - Date.parse(a.updated))
    list.replaceChildren()
    for (const r of runs) {
      const button = el('button')
      button.dataset.id = r.id
      button.append(row(el('small', r.issue), badge(r)), el('b', r.title), el('small', 'Attempt ' + r.attempt + ' · ' + cost(r.spent)))
      button.onclick = () => void select(r)
      list.append(button)
    }
    status.textContent = runs.length + (runs.length === 1 ? ' run' : ' runs')
    if (runs.length) await select(runs.find(r => r.id === selected) ?? runs[0])
    else detail.replaceChildren(el('h2', 'No runs yet'), el('p', 'Start a task in the CLI with the same database, then refresh.'))
  } catch { status.textContent = 'Unable to refresh. Check the local server.' }
  finally { refresh.disabled = false }
}
refresh.onclick = () => void update()
void update()

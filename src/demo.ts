import { mkdirSync, mkdtempSync, writeFileSync, readFileSync } from 'node:fs'
import { join, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
import { Ledger, requireThat } from './core.ts'
import { git, plan, worker, check, deliver, branchName } from './delivery.ts'
import { dashboard } from './dashboard.ts'

// A deterministic adapter for a disposable repository. No provider or network.
const original = 'export const pageCount = (items, size) => Math.floor(items / size)'
const partial = 'export const pageCount = (items, size) => Math.floor(items / size) + 1'
const fixed = 'export const pageCount = (items, size) => Math.ceil(items / size)'
function fixture() {
  const { id, stage, attempt, base, head, diff, feedback } = JSON.parse(readFileSync(0, 'utf8'))
  const identity = { id, stage, attempt, base, head }
  if (stage === 'implement') {
    if (attempt === 2) requireThat(feedback?.review?.findings[0]?.severity === 'major', 'Expected review feedback')
    const patch = ['diff --git a/pages.mjs b/pages.mjs', '--- a/pages.mjs', '+++ b/pages.mjs',
      '@@ -1 +1 @@', '-' + original, '+' + (attempt === 1 ? partial : fixed), ''].join('\n')
    return { ...identity, patch, cents: 12 }
  }
  requireThat(stage === 'review' && typeof diff === 'string', 'Expected diff')
  const good = diff.includes('+' + fixed)
  return { ...identity, cents: 4, verdict: good ? 'pass' : 'changes',
    summary: good ? 'Rounding up preserves exact multiples.' : 'The proposed fix overcounts full pages.',
    findings: good ? [] : [{ severity: 'major', message: '20 items at size 10 must yield 2 pages, not 3.' }] }
}
if (import.meta.main && process.argv[2] === 'fixture') console.log(JSON.stringify(fixture()))

export function demo() {
  const home = resolve('.agent-runs')
  mkdirSync(home, { recursive: true, mode: 0o700 })
  const root = mkdtempSync(join(home, 'demo-'))
  const repo = join(root, 'sample')
  mkdirSync(repo)
  git(repo, ['init', '-q', '-b', 'main'])
  writeFileSync(join(repo, 'pages.mjs'), original + '\n')
  writeFileSync(join(repo, 'pages.test.mjs'), [
    "import assert from 'node:assert/strict'", "import test from 'node:test'",
    "import { pageCount } from './pages.mjs'",
    "test('partial page', () => assert.equal(pageCount(21, 10), 3))",
    "test('full page', () => assert.equal(pageCount(20, 10), 2))",
    "test('empty result', () => assert.equal(pageCount(0, 10), 0))", ''
  ].join('\n'))
  git(repo, ['add', '--', 'pages.mjs', 'pages.test.mjs'])
  git(repo, ['-c', 'user.name=ESZ demo', '-c', 'user.email=demo@localhost',
    'commit', '-q', '--no-gpg-sign', '-m', 'Reproduce pagination bug'])
  const database = join(root, 'demo.sqlite')
  const db = new Ledger(database)
  try {
    const { id } = plan(db, repo, { issue: 'SHOP-42', title: 'Count the last partial page',
      criteria: ['21 items at size 10 produce 3 pages', '20 items produce 2 pages', 'An empty result produces 0 pages'],
      budgetCents: 50, check: ['node', '--test', 'pages.test.mjs'] })
    const cmd = [process.execPath, fileURLToPath(import.meta.url), 'fixture']
    const run = (n: number) => {
      worker(db, id, n, 'implement', 'fixture-builder', 15, cmd)
      return worker(db, id, n, 'review', 'fixture-reviewer', 5, cmd)
    }
    const first = run(1)
    requireThat(first.phase === 'blocked', 'Expected a major finding')
    db.change(id, 1, { kind: 'retry', reason: 'Preserve exact multiples and empty results' })
    const second = run(2)
    requireThat(second.phase === 'verify' && second.head, 'Expected a fresh review')
    try { db.change(id, 1, { kind: 'approve', actor: 'old-fixture', head: first.head! }) }
    catch (e) { if (!(e instanceof Error && e.message.startsWith('Stale'))) throw e }
    const ready = check(db, id, 2, second.head)
    requireThat(ready.phase === 'ready', 'Demo check failed')
    // Only the disposable example simulates the final human decision.
    const approved = db.change(id, 2, { kind: 'approve', head: second.head, actor: 'demo-simulated-human' })
    const dir = join(root, 'delivery')
    const manifest = deliver(db, id, 2, second.head, dir)
    const page = join(root, 'run.html')
    writeFileSync(page, dashboard(db.history(id)))
    return { mode: 'Offline demo. Agents, costs and approval are simulated.', id, database,
      phases: db.history(id).map(e => e.kind === 'stale' ? 'stale ignored' : e.run.phase)
        .filter((name, i, all) => name !== all[i - 1]),
      branch: branchName(approved), repo, dashboard: page, delivery: dir, manifest }
  } finally { db.close() }
}

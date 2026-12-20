import { test } from 'node:test'
import assert from 'node:assert/strict'
import { mkdtempSync, rmSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { Ledger, remaining } from '../src/core.ts'
import type { Review, Action } from '../src/core.ts'

const task = { issue: 'T-1', title: 'Title', criteria: ['Works'], budgetCents: 20,
  repo: '.', base: 'a'.repeat(40), check: ['node', '--test'] }
const head = 'b'.repeat(40)
const submit: Action = { kind: 'submit', actor: 'Alice', head, cents: 5 }
const result: Review = { actor: 'Bob', verdict: 'pass', findings: [], summary: 'OK' }
const review: Action = { kind: 'review', result, head, cents: 4 }
const approve: Action = { kind: 'approve', actor: 'Clara', head }
const claim: Action = { kind: 'claim', worker: { key: 'id-1', stage: 'implement', actor: 'Alice', reserve: 10 } }
function setup() {
  const db = new Ledger(':memory:')
  const { id } = db.create(task)
  return { db, id, act: (event: Action, key?: string) => db.change(id, 1, event, key) }
}

test('invalid input cannot introduce a partial or pre-approved run', () => {
  const db = new Ledger(':memory:')
  for (const bad of [{ criteria: [] }, { check: [] }, { title: 'a\nb' }, { base: 'bad' },
    { budgetCents: -1 }, { budgetCents: 0.1 }]) assert.throws(() => db.create({ ...task, ...bad }))
  assert.deepEqual(db.list(), [])
  const injected = { ...task, phase: 'approved', approval: 'forged' }
  assert.equal(db.create(injected).approval, undefined)
  db.close()
})

test('duplicated, misordered and wrong-revision actions leave the version unchanged', () => {
  const { db, id, act } = setup()
  assert.throws(() => act(approve))
  act(submit)
  assert.throws(() => act(submit))
  assert.throws(() => act({ ...review, head: task.base }), /Revision/)
  assert.throws(() => act({ ...review, result: { ...result, actor: '  ALICE ' } }), /differ/)
  assert.throws(() => act({ ...review, cents: 16 }), /Budget/)
  assert.throws(() => act({ ...review, result: { ...result, summary: '' } }), /summary/)
  assert.equal(db.history(id).length, 2)
  assert.equal(db.read(id).spent, 5)
  db.close()
})

for (const severity of ['critical', 'major', 'minor'] as const) {
  test('review with a pass verdict filters ' + severity + ' findings', () => {
    const { db, act } = setup()
    act(submit)
    const r = act({ ...review, result: { ...result, findings: [{ severity, message: 'Finding' }] } })
    assert.equal(r.phase, severity === 'minor' ? 'verify' : 'blocked')
    assert.throws(() => act(approve))
    db.close()
  })
}

test('changes verdict alone blocks delivery', () => {
  const { db, act } = setup()
  act(submit)
  assert.equal(act({ ...review, result: { ...result, verdict: 'changes' } }).phase, 'blocked')
  db.close()
})

test('require actual claimed CI and a third actor. Retry removes all evidence, including approval', () => {
  const { db, id, act } = setup()
  act(submit)
  act(review)
  const verify: Action = { kind: 'verify', exit: 0, output: 'passed', head }
  assert.throws(() => act(verify))
  act({ kind: 'claim', worker: { stage: 'verify', actor: 'check', key: 'ci', reserve: 0 } })
  assert.throws(() => act(verify, 'wrong'), /Stale/)
  assert.equal(act(verify, 'ci').phase, 'ready')
  for (const actor of ['BOB', 'alice']) assert.throws(() => act({ ...approve, actor }))
  assert.throws(() => act({ ...approve, head: task.base }))
  assert.equal(act(approve).phase, 'approved')
  const r = act({ kind: 'retry', reason: 'repeat' })
  assert.equal(r.phase, 'planned')
  assert.equal(r.spent, 9)
  for (const field of ['head', 'author', 'review', 'ci', 'approval']) assert.ok(!(field in r))
  db.change(id, 2, submit)
  assert.throws(() => act(review), /Stale/)
  assert.equal(db.read(id).phase, 'review')
  assert.equal(db.history(id).at(-1)?.kind, 'stale')
  db.close()
})

test('two SQLite connections cannot both reserve or finish a job', t => {
  const dir = mkdtempSync(join(tmpdir(), 'esz-db-'))
  const file = join(dir, 'test.db')
  const a = new Ledger(file), b = new Ledger(file)
  t.after(() => { a.close(); b.close(); rmSync(dir, { recursive: true, force: true }) })
  const { id } = a.create(task)
  a.change(id, 1, claim)
  assert.throws(() => b.change(id, 1, claim), /owns/)
  assert.throws(() => b.change(id, 1, submit), /owns/)
  a.change(id, 1, submit, 'id-1')
  assert.throws(() => b.change(id, 1, submit, 'id-1'), /Stale/)
  assert.equal(b.read(id).held, 0)
  assert.equal(b.read(id).spent, 5)
})

test('unsettled costs survive retry. No record can mutate a cancelled run', () => {
  const { db, id, act } = setup()
  act(claim)
  const r = act({ kind: 'retry', reason: 'lost process' })
  assert.equal(remaining(r), 10)
  assert.throws(() => act(submit, 'id-1'), /Stale/)
  assert.throws(() => db.change(id, 2, { ...claim, worker: { ...claim.worker, reserve: 11 } }))
  db.change(id, 2, { kind: 'cancel', reason: 'stop' })
  assert.throws(() => db.change(id, 2, submit), /cancelled/)
  assert.equal(db.read(id).phase, 'cancelled')
  db.close()
})

test('a provider overrun is recorded and blocks the attempt', () => {
  const { db, act } = setup()
  act(claim)
  const r = act({ ...submit, cents: 12 }, 'id-1')
  assert.equal(r.phase, 'blocked')
  assert.equal(r.spent, 12)
  assert.equal(r.held, 0)
  assert.equal(r.head, undefined)
  db.close()
})

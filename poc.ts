import assert from 'node:assert/strict'
import { Ledger } from './src/core.ts'
import type { Action } from './src/core.ts'

// Exhaust every ordering of three delayed results relative to a replacement
// candidate. Reusing the same SHA makes a SHA-only implementation fail.
function* orders<T>(items: T[]): Generator<T[]> {
  if (!items.length) { yield []; return }
  for (const [i, first] of items.entries()) {
    for (const rest of orders(items.filter((_, n) => n !== i))) yield [first, ...rest]
  }
}

const db = new Ledger(':memory:')
const head = 'a'.repeat(40)
const submit: Action = { kind: 'submit', actor: 'builder', head, cents: 5 }
const late: Action[] = [
  { kind: 'review', result: { actor: 'reviewer', summary: 'OK', verdict: 'pass', findings: [] }, head, cents: 1 },
  { kind: 'verify', head, exit: 0, output: 'old check' },
  { kind: 'approve', head, actor: 'maintainer' }
]
let schedules = 0, ignored = 0
for (const order of orders([submit, ...late])) {
  const { id } = db.create({ issue: 'P-1', title: 'Demonstrate correlation', criteria: ['Require fresh evidence'],
    budgetCents: 20, check: ['example'], repo: '.', base: 'b'.repeat(40) })
  db.change(id, 1, submit)
  db.change(id, 1, { kind: 'retry', reason: 'repeat the exact patch' })
  for (const event of order) {
    if (event === submit) db.change(id, 2, submit)
    else {
      assert.throws(() => db.change(id, 1, event), /Stale/)
      ignored++
    }
    const r = db.read(id)
    assert.equal(r.attempt, 2)
    assert.equal(r.review ?? r.ci ?? r.approval, undefined)
  }
  assert.equal(db.read(id).phase, 'review')
  assert.equal(db.read(id).spent, 10)
  assert.equal(db.history(id).filter(e => e.kind === 'stale').length, 3)
  schedules++
}
db.close()
assert.equal(schedules, 24)
console.log({ schedules, ignored, inheritedApprovals: 0 })

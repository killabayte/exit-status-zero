import { DatabaseSync } from 'node:sqlite'
import { randomUUID } from 'node:crypto'
import { mkdirSync } from 'node:fs'
import { dirname } from 'node:path'

export type Phase = 'planned' | 'review' | 'verify' | 'blocked' | 'ready' | 'approved' | 'cancelled'
export type Stage = 'implement' | 'review' | 'verify'
export type Task = {
  issue: string, title: string, criteria: string[], budgetCents: number,
  check: string[], repo: string, base: string
}
export type Finding = { severity: 'critical' | 'major' | 'minor', message: string }
export type Review = {
  actor: string, verdict: 'pass' | 'changes', findings: Finding[], summary: string
}
type Worker = { key: string, stage: Stage, actor: string, reserve: number }
export type Run = Task & {
  id: string, phase: Phase, attempt: number, version: number, spent: number, held: number,
  updated: string, head?: string, author?: string, review?: Review,
  ci?: { exit: number, output: string }, approval?: string, worker?: Worker, reason?: string
}
export type Action =
  | { kind: 'submit', actor: string, head: string, cents: number }
  | { kind: 'review', result: Review, head: string, cents: number }
  | { kind: 'verify', head: string, exit: number, output: string }
  | { kind: 'approve', head: string, actor: string }
  | { kind: 'retry' | 'cancel', reason: string }
  | { kind: 'claim', worker: Worker }
  | { kind: 'error', reason: string }

export function requireThat(ok: unknown, why: string): asserts ok {
  if (!ok) throw new Error(why)
}
export function line(s: unknown, field: string, limit = 500): string {
  requireThat(typeof s === 'string' && s.trim() && s.length <= limit && !/[\x00-\x1f\x7f]/.test(s),
    field + ' must be a nonempty single line up to ' + limit + ' characters')
  return s.trim()
}
export function money(value: unknown): number {
  requireThat(typeof value === 'number' && Number.isSafeInteger(value) && value >= 0 && value <= 100000000,
    'Cost must be integer cents in [0, 100000000]')
  return value
}
export function oid(s: unknown): string {
  requireThat(typeof s === 'string' && /^(?:[a-f0-9]{40}|[a-f0-9]{64})$/.test(s), 'Full lowercase Git SHA required')
  return s
}
export function validateTask(t: Task): Task {
  requireThat(Array.isArray(t.criteria) && t.criteria.length >= 1 && t.criteria.length <= 20, 'Provide 1 to 20 criteria')
  requireThat(Array.isArray(t.check) && t.check.length >= 1 && t.check.length <= 64, 'check must be an argv array')
  return { issue: line(t.issue, 'issue', 140), title: line(t.title, 'title', 180),
    criteria: t.criteria.map(c => line(c, 'criterion')), budgetCents: money(t.budgetCents),
    check: t.check.map(s => line(s, 'check argument', 2048)),
    repo: line(t.repo, 'repo', 4096), base: oid(t.base) }
}
function identity(s: string) { return line(s, 'actor', 80).toLowerCase() }
function normalizeReview(value: Review): Review {
  requireThat(value && (value.verdict === 'pass' || value.verdict === 'changes'), 'Invalid review verdict')
  requireThat(Array.isArray(value.findings) && value.findings.length <= 50, 'Expected 0 to 50 findings')
  return { actor: identity(value.actor), verdict: value.verdict, summary: line(value.summary, 'summary', 1000),
    findings: value.findings.map(f => {
      requireThat(f && ['minor', 'major', 'critical'].includes(f.severity), 'Invalid severity')
      return { severity: f.severity, message: line(f.message, 'finding', 1000) }
    }) }
}
export function stageFor(phase: Phase): Stage | undefined {
  if (phase === 'planned') return 'implement'
  if (phase === 'review' || phase === 'verify') return phase
}
export function remaining(r: Run) { return r.budgetCents - r.spent - r.held }

// One atomic transition. A replacement attempt never inherits prior evidence.
export function reduce(previous: Run, a: Action, workerKey?: string): Run {
  const r = { ...previous }
  requireThat(r.phase !== 'cancelled', 'Run is cancelled')
  const active = r.worker
  if (active && a.kind !== 'cancel' && a.kind !== 'retry') {
    requireThat(active.key === workerKey, 'A worker already owns this attempt')
    requireThat(a.kind === 'error' || (active.stage === 'implement' ? a.kind === 'submit' : a.kind === active.stage),
      'Worker stage mismatch')
    delete r.worker
  } else if (workerKey) throw new Error('Stale worker')
  if (a.kind === 'cancel' || a.kind === 'retry') {
    const reason = line(a.reason, 'reason')
    delete r.worker
    if (a.kind === 'cancel') {
      requireThat(r.phase !== 'approved', 'Cannot cancel approved evidence')
      return { ...r, phase: 'cancelled', reason }
    }
    const task = validateTask(r)
    return { ...task, id: r.id, version: r.version, updated: r.updated, attempt: r.attempt + 1,
      phase: 'planned', spent: r.spent, held: r.held }
  }
  if (a.kind === 'error') {
    requireThat(active && workerKey, 'Only an active worker can fail')
    return { ...r, phase: 'blocked', reason: line(a.reason, 'reason') }
  }
  if (a.kind === 'claim') {
    const w = a.worker
    requireThat(!active && w.stage === stageFor(r.phase), 'Worker cannot claim this stage')
    const actor = identity(w.actor)
    requireThat(w.stage !== 'review' || actor !== r.author, 'Reviewer must differ from implementer')
    requireThat(money(w.reserve) <= remaining(r), 'Budget exceeded')
    requireThat(w.stage !== 'verify' || w.reserve === 0, 'CI cannot reserve model spend')
    r.worker = { ...w, actor, key: line(w.key, 'worker key') }
    r.held += w.reserve
    return r
  }
  if (a.kind === 'submit' || a.kind === 'review') {
    const cost = money(a.cents)
    if (active) {
      // Unknown cost on failure keeps the reservation. A reported overrun blocks approval.
      r.held -= active.reserve
      requireThat(active.actor === identity(a.kind === 'review' ? a.result.actor : a.actor), 'Unexpected actor')
      if (cost > active.reserve) return { ...r, spent: r.spent + cost, phase: 'blocked', reason: 'Worker exceeded its reservation' }
    }
    requireThat(cost <= remaining(r), 'Budget exceeded')
    r.spent += cost
  }
  if (a.kind === 'submit') {
    requireThat(r.phase === 'planned' && oid(a.head) !== r.base, 'Expected a new candidate on a planned attempt')
    return { ...r, phase: 'review', head: a.head, author: identity(a.actor) }
  }
  if (a.kind === 'review' || a.kind === 'verify' || a.kind === 'approve') {
    requireThat(oid(a.head) === r.head, 'Revision mismatch')
    if (a.kind === 'review') {
      requireThat(r.phase === 'review', 'Not awaiting review')
      const review = normalizeReview(a.result)
      requireThat(review.actor !== r.author, 'Reviewer must differ from implementer')
      const blocker = review.verdict === 'changes' || review.findings.some(f => f.severity !== 'minor')
      return blocker ? { ...r, phase: 'blocked', review, reason: 'Review requires changes' }
        : { ...r, phase: 'verify', review }
    }
    if (a.kind === 'verify') {
      requireThat(r.phase === 'verify' && active && workerKey, 'Expected a running check')
      requireThat(Number.isInteger(a.exit) && typeof a.output === 'string', 'Invalid check result')
      r.ci = { exit: a.exit, output: a.output.slice(-16000) }
      return a.exit === 0 ? { ...r, phase: 'ready' } : { ...r, phase: 'blocked', reason: 'Check failed' }
    }
    requireThat(r.phase === 'ready' && r.review && r.ci?.exit === 0, 'Review and passing CI required')
    const actor = identity(a.actor)
    requireThat(actor !== r.author && actor !== r.review.actor, 'Use a distinct human approver')
    return { ...r, phase: 'approved', approval: actor }
  }
  throw new Error('Unknown action')
}

export type Entry = { version: number, kind: string, note: string, run: Run }
export class Ledger {
  db: DatabaseSync
  constructor(file: string) {
    if (file !== ':memory:') mkdirSync(dirname(file), { recursive: true, mode: 0o700 })
    this.db = new DatabaseSync(file)
    this.db.exec('PRAGMA busy_timeout=5000; PRAGMA journal_mode=WAL; CREATE TABLE IF NOT EXISTS events(' +
      'id TEXT NOT NULL, version INTEGER NOT NULL, kind TEXT NOT NULL, note TEXT NOT NULL, snapshot TEXT NOT NULL, PRIMARY KEY(id, version))')
  }
  close() { this.db.close() }
  read(id: string): Run {
    const row = this.db.prepare('SELECT snapshot FROM events WHERE id=? ORDER BY version DESC LIMIT 1').get(id)
    requireThat(row, 'Unknown run ' + id)
    return JSON.parse(String(row.snapshot))
  }
  list(): Run[] {
    return this.db.prepare('SELECT id FROM events GROUP BY id ORDER BY max(rowid) DESC').all().map(row => this.read(String(row.id)))
  }
  history(id: string): Entry[] {
    return this.db.prepare('SELECT * FROM events WHERE id=? ORDER BY version').all(id).map(row => ({
      version: Number(row.version), kind: String(row.kind), note: String(row.note), run: JSON.parse(String(row.snapshot))
    }))
  }
  private append(r: Run, kind: string, note = '') {
    const next = { ...r, version: r.version + 1, updated: new Date().toISOString() }
    this.db.prepare('INSERT INTO events VALUES(?,?,?,?,?)').run(next.id, next.version, kind, note, JSON.stringify(next))
    return next
  }
  create(task: Task): Run {
    return this.append({ ...validateTask(task), id: randomUUID(), attempt: 1, version: 0,
      phase: 'planned', updated: '', spent: 0, held: 0 }, 'create')
  }
  change(id: string, attempt: number, event: Action, workerKey?: string): Run {
    this.db.exec('BEGIN IMMEDIATE')
    let stale = false
    let next: Run
    try {
      const current = this.read(id)
      stale = current.attempt !== attempt || (workerKey !== undefined && current.worker?.key !== workerKey)
      const note = 'reason' in event ? event.reason : ''
      if (stale) next = this.append(current, 'stale', event.kind + ' ignored for attempt ' + attempt)
      else next = this.append(reduce(current, event, workerKey), event.kind, note)
      this.db.exec('COMMIT')
    } catch (e) {
      this.db.exec('ROLLBACK')
      throw e
    }
    if (stale) throw new Error('Stale attempt or worker. Result ignored and recorded.')
    return next
  }
}

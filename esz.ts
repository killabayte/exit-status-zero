import { readFileSync, writeFileSync } from 'node:fs'
import { resolve } from 'node:path'
import { Ledger, requireThat, money, oid } from './src/core.ts'
import { plan, candidate, worker, pin, check, deliver, draft, markdown, branchName } from './src/delivery.ts'
import { demo } from './src/demo.ts'
import { dashboard } from './src/dashboard.ts'

const help = `exit-status-zero  ·  local delivery gates

  node esz.ts demo
  node esz.ts new REPO TASK.json [BASE_REF]
  node esz.ts list | show ID | history ID
  node esz.ts worker ID ATTEMPT implement|review ACTOR CAP_CENTS -- PROGRAM [ARG ...]
  node esz.ts submit ID ATTEMPT SHA ACTOR CENTS
  node esz.ts review ID REPORT.json
  node esz.ts check ID ATTEMPT SHA
  node esz.ts approve ID ATTEMPT SHA HUMAN
  node esz.ts retry|cancel ID ATTEMPT REASON
  node esz.ts report ID
  node esz.ts dashboard ID NEW_FILE.html
  node esz.ts deliver ID ATTEMPT SHA NEW_DIR
  node esz.ts draft ID ATTEMPT SHA OWNER/REPO BASE_BRANCH HEAD_BRANCH

ESZ_DB defaults to .agent-runs/runs.sqlite. Use only trusted commands and code.
See docs/SPEC.md for the file formats, worker contract and exit codes.`

function integer(text: string, min = 0) {
  const n = Number(text)
  requireThat(/^\d+$/.test(text) && Number.isSafeInteger(n) && n >= min, 'Invalid integer')
  return n
}
function json(path: string) { return JSON.parse(readFileSync(path, 'utf8')) }

function command(db: Ledger, name: string, args: string[]) {
  const [id, n, sha, actor, cost] = args
  const arity = (min: number, max = min) => requireThat(args.length >= min && args.length <= max, 'Check arguments with --help')
  const attempt = () => integer(n, 1)
  switch (name) {
    case 'new': arity(2, 3); return plan(db, id, json(n), sha)
    case 'list': arity(0); return db.list()
    case 'show': arity(1); return db.read(id)
    case 'history': arity(1); return db.history(id)
    case 'submit': {
      arity(5)
      const head = candidate(db.read(id), oid(sha))
      const r = db.change(id, attempt(), { kind: 'submit', head, actor, cents: money(integer(cost)) })
      pin(r)
      return r
    }
    case 'review': {
      arity(2)
      const v = json(n)
      requireThat(v.id === id && Number.isSafeInteger(v.attempt) && v.attempt >= 1, 'Expected matching id and attempt')
      return db.change(id, v.attempt, { kind: 'review', result: v, head: v.head, cents: v.cents })
    }
    case 'worker':
      arity(7, 128)
      requireThat((sha === 'implement' || sha === 'review') && args[5] === '--', 'Expected stage and -- before worker')
      return worker(db, id, attempt(), sha, actor, money(integer(cost)), args.slice(6))
    case 'check': arity(3); return check(db, id, attempt(), sha)
    case 'approve': arity(4); return db.change(id, attempt(), { kind: 'approve', head: sha, actor })
    case 'retry':
    case 'cancel': arity(3); return db.change(id, attempt(), { kind: name, reason: sha })
    case 'report': arity(1); return markdown(db.read(id))
    case 'dashboard': {
      arity(2)
      const page = dashboard(db.history(id))
      writeFileSync(n, page, { flag: 'wx', mode: 0o600 })
      return { dashboard: resolve(n) }
    }
    case 'deliver': arity(4); return deliver(db, id, attempt(), sha, actor)
    case 'draft': arity(6); return { url: draft(db, id, attempt(), sha, actor, cost, args[5]) }
    default: throw new Error('Unknown command. Run node esz.ts --help')
  }
}

function main([name, ...args]: string[]) {
  if (!name || ['--help', '-h', 'help'].includes(name)) return console.log(help)
  if (name === 'demo') {
    requireThat(!args.length, 'demo takes no arguments')
    return console.log(JSON.stringify(demo(), null, 2))
  }
  const db = new Ledger(process.env.ESZ_DB || '.agent-runs/runs.sqlite')
  try {
    const value = command(db, name, args)
    if (typeof value === 'string') return process.stdout.write(value)
    const result = 'phase' in value && value.head ? { ...value, branch: branchName(value) } : value
    console.log(JSON.stringify(result, null, 2))
    if ('phase' in value && value.phase === 'blocked' && name !== 'show') process.exitCode = 2
  } finally { db.close() }
}
try { main(process.argv.slice(2)) } catch (e) {
  console.error('esz: ' + (e instanceof Error ? e.message : 'Unexpected failure'))
  process.exitCode = 1
}

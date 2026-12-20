import { spawnSync } from 'node:child_process'
import { mkdtempSync, rmSync, writeFileSync, realpathSync, mkdirSync, existsSync } from 'node:fs'
import { join, resolve } from 'node:path'
import { tmpdir } from 'node:os'
import { randomUUID, createHash } from 'node:crypto'
import { Ledger, requireThat, oid, line, money } from './core.ts'
import type { Run, Task, Review, Action } from './core.ts'

const limit = 2 * 1024 * 1024
function scratch() { return mkdtempSync(join(tmpdir(), 'esz-')) }
function environment() {
  const env = { ...process.env }
  for (const k of Object.keys(env)) if (/^GIT_|^ESZ_/.test(k)) delete env[k]
  return env
}
export function git(dir: string, args: string[], input?: string, extra: NodeJS.ProcessEnv = {}): string {
  const p = spawnSync('git', ['-c', 'core.hooksPath=/dev/null', '-C', dir, ...args], {
    input, encoding: 'utf8', env: { ...environment(), ...extra }, timeout: 30000, maxBuffer: limit
  })
  if (p.error || p.status !== 0) throw new Error('Git ' + args[0] + ' failed. ' +
    (p.error?.message ?? p.stderr ?? '').slice(0, 400).trim())
  return p.stdout
}
function resolveCommit(repo: string, ref: string) {
  return oid(git(repo, ['rev-parse', '--verify', '--end-of-options', line(ref, 'ref') + '^{commit}']).trim())
}
export function plan(db: Ledger, repo: string, t: Omit<Task, 'repo'|'base'>, base = 'HEAD') {
  const root = realpathSync(git(resolve(repo), ['rev-parse', '--show-toplevel']).trim())
  return db.create({ ...t, repo: root, base: resolveCommit(root, base) })
}
export function candidate(r: Run, ref: string) {
  const head = resolveCommit(r.repo, ref)
  requireThat(head !== r.base, 'Candidate must differ from base')
  git(r.repo, ['merge-base', '--is-ancestor', r.base, head])
  requireThat(git(r.repo, ['diff', '--no-ext-diff', '--stat', r.base, head, '--']).trim(), 'Empty change')
  return head
}
export function diff(r: Run) {
  requireThat(r.head, 'No candidate')
  return git(r.repo, ['diff', '--no-ext-diff', '--no-textconv', r.base, r.head, '--'])
}
function applyPatch(r: Run, patch: unknown) {
  requireThat(typeof patch === 'string' && patch.startsWith('diff --git ') && !patch.includes('\0'), 'Expected a Git patch')
  const temp = scratch()
  try {
    const env = { GIT_INDEX_FILE: join(temp, 'index'), GIT_AUTHOR_NAME: 'esz worker', GIT_AUTHOR_EMAIL: 'worker@localhost',
      GIT_COMMITTER_NAME: 'exit-status-zero', GIT_COMMITTER_EMAIL: 'esz@localhost' }
    const idx = (args: string[], input?: string) => git(r.repo, args, input, env).trim()
    idx(['read-tree', r.base])
    idx(['apply', '--cached', '--whitespace=nowarn', '-'], patch)
    const tree = idx(['write-tree'])
    const sha = idx(['commit-tree', tree, '-p', r.base], r.title + '\n')
    return candidate(r, sha)
  } finally { rmSync(temp, { recursive: true, force: true }) }
}
export function branchName(r: Run) { return 'esz/' + r.id + '-' + r.attempt }
export function pin(r: Run) {
  requireThat(r.head, 'No candidate')
  const ref = 'refs/heads/' + branchName(r)
  if (git(r.repo, ['for-each-ref', '--format=%(objectname)', ref]).trim() === r.head) return
  git(r.repo, ['update-ref', ref, r.head, '0'.repeat(r.head.length)])
}

type Result = Extract<Action, { kind: 'submit'|'review'|'verify' }>
function execute(db: Ledger, id: string, attempt: number, actor: string, reserve: number,
                 stage: 'implement'|'review'|'verify', work: (r: Run) => Result) {
  const key = randomUUID()
  const run = db.change(id, attempt, { kind: 'claim', worker: { stage, actor, key, reserve } })
  try {
    const event = work(run)
    return db.change(id, attempt, event, key)
  } catch (e) {
    if (db.read(id).worker?.key === key) {
      db.change(id, attempt, { kind: 'error', reason: stage + ' did not complete. Inspect the local error before retrying.' }, key)
    }
    throw e
  }
}

// Adapters run only when invoked explicitly. The command comes from the operator.
// They receive structured context on stdin and return a single JSON object.
export function worker(db: Ledger, id: string, attempt: number, stage: 'implement'|'review', actor: string, reserve: number, argv: string[]) {
  requireThat(argv.length && argv[0], 'Provide a worker executable after --')
  requireThat(stage === 'implement' || stage === 'review', 'Expected implement or review')
  const result = execute(db, id, attempt, actor, reserve, stage, r => {
    const history = stage === 'implement' && attempt > 1 ? db.history(id) : []
    const previous = history.findLast(e => e.run.attempt === attempt - 1)?.run
    const feedback = previous ? {
      attempt: previous.attempt, head: previous.head ?? null, review: previous.review ?? null,
      exit: previous.ci?.exit ?? null, reason: history.findLast(e => e.kind === 'retry')?.note
    } : null
    const input = {
      protocol: 1, feedback, stage, id, attempt, issue: r.issue, title: r.title, criteria: r.criteria,
      base: r.base, head: r.head ?? null, maxCents: reserve, diff: stage === 'review' ? diff(r) : null
    }
    const p = spawnSync(argv[0], argv.slice(1), {
      cwd: r.repo, encoding: 'utf8', input: JSON.stringify(input) + '\n', timeout: 300000,
      maxBuffer: limit, killSignal: 'SIGKILL', env: environment()
    })
    requireThat(!p.error && p.status === 0, 'Worker failed or timed out. Check the adapter locally.')
    let reply
    try { reply = JSON.parse(p.stdout) } catch { throw new Error('Invalid worker JSON') }
    requireThat(reply && reply.id === r.id && reply.attempt === attempt && reply.base === r.base &&
      reply.head === input.head && reply.stage === stage, 'Worker did not echo the run identity')
    const cents = money(reply.cents)
    if (stage === 'implement') return { kind: 'submit', head: applyPatch(r, reply.patch), actor, cents }
    const review: Review = { actor, verdict: reply.verdict, findings: reply.findings, summary: reply.summary }
    return { kind: 'review', result: review, head: r.head!, cents }
  })
  if (stage === 'implement' && result.head) pin(result)
  return result
}

// A detached checkout protects the operator's current files. It is not a sandbox.
export function check(db: Ledger, id: string, attempt: number, head: string) {
  requireThat(db.read(id).head === oid(head), 'Revision mismatch')
  return execute(db, id, attempt, 'local-ci', 0, 'verify', r => {
    const root = scratch(), cwd = join(root, 'checkout')
    let added = false
    try {
      git(r.repo, ['worktree', 'add', '--quiet', '--detach', cwd, head])
      added = true
      const p = spawnSync(r.check[0], r.check.slice(1), { cwd, encoding: 'utf8', timeout: 120000,
        killSignal: 'SIGKILL', maxBuffer: limit, env: { PATH: process.env.PATH, HOME: root, LANG: 'C', CI: 'true' } })
      const changed = resolveCommit(cwd, 'HEAD') !== head || git(cwd, ['status', '--porcelain', '--untracked-files=no']).length > 0
      const exit = changed ? 125 : (p.error ? 124 : p.status ?? 124)
      const output = [p.stdout, p.stderr, p.error?.message, changed ? 'Tracked checkout changed during check' : '']
        .filter(Boolean).join('\n')
      return { kind: 'verify', head, exit, output }
    } finally {
      if (added) git(r.repo, ['worktree', 'remove', '--force', cwd])
      rmSync(root, { recursive: true, force: true })
    }
  })
}
function escapeLine(s: string) { return s.replace(/[\\[\]()<>*_\x60~|#@!]/g, '\\$&') }
export function markdown(r: Run) {
  const md = escapeLine
  const lines = [
    '## ' + md(r.title), '', 'Issue ' + md(r.issue), '',
    'Run ' + r.id + ' · attempt ' + r.attempt + ' · ' + r.phase,
    '', 'Base ' + r.base, '', 'Candidate ' + (r.head ?? 'pending'),
    '', '### Acceptance criteria', '', ...r.criteria.map(c => '- ' + md(c)), '',
    '### Evidence', '', '- Implementation by ' + md(r.author ?? 'pending'),
    '- Review by ' + md(r.review?.actor ?? 'pending') + (r.review ? ' (' + r.review.verdict + ') — ' + md(r.review.summary) : ''),
    ...(r.review?.findings ?? []).map(f => '  - ' + f.severity + ' — ' + md(f.message)),
    '- CI ' + (r.ci ? 'exit ' + r.ci.exit : 'pending') + ' · command digest ' + createHash('sha256').update(JSON.stringify(r.check)).digest('hex'),
    '- Human approval by ' + md(r.approval ?? 'pending'),
    '- Reported cost ' + r.spent + '¢ · held ' + r.held + '¢ · budget ' + r.budgetCents + '¢',
    '', 'Generated locally by exit-status-zero. Verify the commit IDs against the pull request.', ''
  ]
  return lines.join('\n')
}
export function deliver(db: Ledger, id: string, attempt: number, head: string, target: string) {
  const r = db.read(id)
  requireThat(r.phase === 'approved' && r.attempt === attempt && r.head === oid(head), 'Current approved revision required')
  const dir = resolve(target)
  requireThat(!existsSync(dir), 'Choose a new delivery directory')
  const archive = spawnSync('git', ['-C', r.repo, 'archive', '--format=tar', head], { env: environment(), maxBuffer: 64 * 1024 * 1024, timeout: 30000 })
  requireThat(!archive.error && archive.status === 0, 'Git archive failed or exceeded 64 MiB')
  const digest = createHash('sha256').update(archive.stdout).digest('hex')
  const bundle = { run: id, attempt, base: r.base, head, actor: r.approval, budgetCents: r.budgetCents,
    spent: r.spent, held: r.held, ci: r.ci?.exit, reviewer: r.review?.actor, sha256: digest }
  // Serialize publication with retry/cancel so a superseded decision cannot publish.
  db.db.exec('BEGIN IMMEDIATE')
  try {
    requireThat(db.read(id).version === r.version, 'Run changed. Recheck approval.')
    mkdirSync(dir, { mode: 0o700 })
    try {
      writeFileSync(join(dir, 'source.tar'), archive.stdout)
      writeFileSync(join(dir, 'PR.md'), markdown(r))
      writeFileSync(join(dir, 'manifest.json'), JSON.stringify(bundle, null, 2) + '\n')
    } catch (error) {
      rmSync(dir, { recursive: true, force: true })
      throw error
    }
    db.db.exec('COMMIT')
    return bundle
  } catch (e) { db.db.exec('ROLLBACK'); throw e }
}

// A draft is opt-in. The operator owns the push and explicitly selects both branches.
export function draft(db: Ledger, id: string, attempt: number, head: string, target: string, base: string, branch: string) {
  requireThat(/^[a-zA-Z0-9][a-zA-Z0-9-]*\/[a-zA-Z0-9_][a-zA-Z0-9_.-]*$/.test(target), 'Expected OWNER/REPO')
  for (const ref of [base, branch]) {
    requireThat(/^[a-zA-Z0-9][a-zA-Z0-9._/-]*$/.test(ref) && !ref.includes('..'), 'Unsupported branch name')
    git('.', ['check-ref-format', '--branch', ref])
  }
  const r = db.read(id)
  requireThat(r.phase === 'approved' && r.attempt === attempt && r.head === oid(head), 'Current approved revision required')
  const gh = (args: string[], input?: string) => {
    const p = spawnSync('gh', args, { cwd: r.repo, encoding: 'utf8', input, timeout: 30000,
      env: { ...environment(), GH_PROMPT_DISABLED: '1' } })
    requireThat(!p.error && p.status === 0, 'gh failed. Inspect the target for an existing PR before retrying.')
    return p.stdout.trim()
  }
  const remote = (name: string) => gh(['api', 'repos/' + target + '/git/ref/heads/' + name, '--jq', '.object.sha'])
  requireThat(remote(base) === r.base && remote(branch) === head, 'Remote base or head differs from evidence')
  requireThat(db.read(id).version === r.version, 'Run changed. Recheck approval.')
  return gh(['pr', 'create', '--draft', '--repo', target, '--base', base, '--head', branch, '--title',
    r.title, '--body-file', '-'], markdown(r))
}

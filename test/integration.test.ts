import { test, type TestContext } from 'node:test'
import assert from 'node:assert/strict'
import { mkdtempSync, rmSync, writeFileSync, readFileSync, existsSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join, resolve, delimiter } from 'node:path'
import { spawnSync } from 'node:child_process'
import { createHash } from 'node:crypto'
import { git, plan, candidate, worker, check, deliver, draft, markdown } from '../src/delivery.ts'
import { Ledger } from '../src/core.ts'
import { dashboard } from '../src/dashboard.ts'

const cli = resolve('esz.ts')
function scratch(t: TestContext) {
  const dir = mkdtempSync(join(tmpdir(), 'esz-test-'))
  t.after(() => rmSync(dir, { recursive: true, force: true }))
  return dir
}
function repo(t: TestContext, code = 'process.exit(0)') {
  const dir = scratch(t)
  const db = new Ledger(':memory:')
  t.after(() => db.close())
  git(dir, ['init', '-q', '-b', 'main'])
  git(dir, ['config', 'user.name', 'test'])
  git(dir, ['config', 'user.email', 'test@localhost'])
  const commit = (text: string) => {
    writeFileSync(join(dir, 'value.txt'), text)
    git(dir, ['add', '--', 'value.txt'])
    git(dir, ['commit', '--no-gpg-sign', '-qm', 'change'])
    return git(dir, ['rev-parse', 'HEAD']).trim()
  }
  const base = commit('before')
  const task = { issue: 'T-1', title: 'Update value', criteria: ['Value changed'],
    budgetCents: 50, check: [process.execPath, '-e', code] }
  const run = plan(db, dir, task)
  const head = commit('after')
  const id = run.id
  function reviewed() {
    db.change(id, 1, { kind: 'submit', actor: 'dev', head: candidate(run, head), cents: 1 })
    db.change(id, 1, { kind: 'review', head, cents: 1,
      result: { actor: 'qa', summary: 'OK', verdict: 'pass', findings: [] } })
  }
  return { dir, db, base, head, id, reviewed, task, run }
}
function invoke(dir: string, args: string[], expected = 0) {
  const r = spawnSync(process.execPath, [cli, ...args], { cwd: dir, encoding: 'utf8',
    env: { ...process.env, ESZ_DB: join(dir, 'local.db') } })
  assert.equal(r.status, expected, r.stderr + r.stdout)
  return expected === 1 ? r.stderr : JSON.parse(r.stdout)
}

test('demo passes feedback between real child processes and exports only the fixed commit', t => {
  const dir = scratch(t)
  const result = invoke(dir, ['demo'])
  assert.deepEqual(result.phases, ['planned', 'review', 'blocked', 'planned', 'review', 'verify',
    'stale ignored', 'verify', 'ready', 'approved'])
  const { manifest, repo, branch, dashboard, delivery } = result
  assert.equal(manifest.spent, 32)
  assert.equal(manifest.ci, 0)
  assert.equal(git(repo, ['rev-parse', 'HEAD']).trim(), manifest.base)
  assert.equal(git(repo, ['rev-parse', branch]).trim(), manifest.head)
  assert.match(readFileSync(dashboard, 'utf8'), /20 items at size 10|overcounts full pages/)
  const tar = readFileSync(join(delivery, 'source.tar'))
  assert.equal(createHash('sha256').update(tar).digest('hex'), manifest.sha256)
  assert.ok(tar.includes('Math.ceil'))
  assert.match(readFileSync(join(delivery, 'PR.md'), 'utf8'), new RegExp(manifest.head))
  assert.equal(JSON.parse(readFileSync(join(delivery, 'manifest.json'), 'utf8')).head, manifest.head)
  assert.ok(!existsSync(join(dir, 'local.db')))
})

test('manual CLI supports a pre-existing commit and refuses stale approvals and duplicate exports', t => {
  const { dir, base, head, task } = repo(t)
  const call = (args: string[], status = 0) => invoke(dir, args, status)
  writeFileSync(join(dir, 'task.json'), JSON.stringify(task))
  const { id } = call(['new', '.', 'task.json', base])
  call(['submit', id, '1', base, 'dev', '2'], 1)
  call(['submit', id, '1', head.slice(0, 7), 'dev', '2'], 1)
  assert.equal(call(['submit', id, '1', head, 'dev', '2']).phase, 'review')
  writeFileSync(join(dir, 'review.json'), JSON.stringify({
    id, attempt: 1, head, actor: 'qa', summary: 'OK', findings: [], verdict: 'pass', cents: 3
  }))
  assert.equal(call(['review', id, 'review.json']).phase, 'verify')
  call(['deliver', id, '1', head, 'early'], 1)
  assert.equal(call(['check', id, '1', head]).phase, 'ready')
  call(['approve', id, '1', head, 'human'])
  call(['deliver', id, '1', head, 'release'])
  call(['deliver', id, '1', head, 'release'], 1)
  call(['retry', id, '1', 'changed requirements'])
  call(['approve', id, '1', head, 'human'], 1)
  call(['deliver', id, '1', head, 'late'], 1)
  assert.equal(call(['history', id]).at(-1).kind, 'stale')
  assert.equal(call(['show', id]).attempt, 2)
  assert.equal(call(['list']).length, 1)
  call(['dashboard', id, 'state.html'])
  call(['dashboard', id, 'state.html'], 1)
})

for (const [label, code, exit] of [
  ['nonzero', 'process.exit(9)', 9],
  ['tracked mutation', "require('node:fs').writeFileSync('value.txt','changed')", 125],
  ['pinned checkout', "if(require('node:fs').readFileSync('value.txt','utf8')!=='after'||process.env.ESZ_SECRET)process.exit(1)", 0]
] as const) {
  test('check handles ' + label + ' and preserves the operator worktree', t => {
    const { dir, db, id, head, reviewed } = repo(t, code)
    reviewed()
    writeFileSync(join(dir, 'value.txt'), 'unsaved')
    process.env.ESZ_SECRET = 'demo'
    t.after(() => { delete process.env.ESZ_SECRET })
    const r = check(db, id, 1, head)
    assert.equal(r.ci?.exit, exit)
    assert.equal(r.phase, exit === 0 ? 'ready' : 'blocked')
    assert.equal(readFileSync(join(dir, 'value.txt'), 'utf8'), 'unsaved')
    assert.equal(git(dir, ['worktree', 'list', '--porcelain']).match(/^worktree /gm)?.length, 1)
    assert.throws(() => deliver(db, id, 1, head, join(dir, 'early')))
  })
}

test('bad adapter, mismatched identity and invalid patch leave cost held and require a retry', t => {
  const { db, id } = repo(t)
  const commands = ["console.log('bad')", "console.log('{}')",
    "const v=JSON.parse(require('node:fs').readFileSync(0));console.log(JSON.stringify({...v,cents:1,patch:'bad'}))"]
  for (const [i, cmd] of commands.entries()) {
    if (i) db.change(id, i, { kind: 'retry', reason: 'try another' })
    assert.throws(() => worker(db, id, i + 1, 'implement', 'a', 5, [process.execPath, '-e', cmd]))
    assert.equal(db.read(id).phase, 'blocked')
    assert.equal(db.read(id).held, 5 * (i + 1))
    assert.equal(db.read(id).worker, undefined)
  }
})

test('HTML snapshot escapes user content and the PR report omits raw check logs', t => {
  const { db, id, head, reviewed } = repo(t, "console.log('<script>private-output</script>')")
  reviewed()
  const run = check(db, id, 1, head)
  const html = dashboard(db.history(id))
  assert.match(html, /&lt;script&gt;/)
  assert.doesNotMatch(html, /<script>/)
  assert.doesNotMatch(markdown(run), /private-output/)
})

test('draft guards both remote SHAs. The fake gh records one explicit draft and no push', t => {
  const { dir, db, id, head, base, reviewed } = repo(t)
  reviewed()
  check(db, id, 1, head)
  db.change(id, 1, { kind: 'approve', actor: 'human', head })
  const file = join(dir, 'gh')
  writeFileSync(file, [
    '#!/bin/sh', 'set -eu', 'case "$1" in',
    'api) case "$2" in */main) cat remote-base ;; */fix) cat remote-head ;; *) exit 5 ;; esac ;;',
    'pr) test "$2" = create && test "$3" = --draft || exit 6',
    'cat > body.md', 'echo https://example.invalid/pr/1 ;;', '*) exit 7 ;;', 'esac', ''
  ].join('\n'), { mode: 0o700 })
  const saved = process.env.PATH
  process.env.PATH = dir + delimiter + saved
  t.after(() => { process.env.PATH = saved })
  const publish = () => draft(db, id, 1, head, 'test/repo', 'main', 'fix')
  writeFileSync(join(dir, 'remote-base'), head)
  writeFileSync(join(dir, 'remote-head'), base)
  assert.throws(publish, /differs/)
  writeFileSync(join(dir, 'remote-base'), base)
  assert.throws(publish, /differs/)
  assert.equal(existsSync(join(dir, 'body.md')), false)
  writeFileSync(join(dir, 'remote-head'), head)
  assert.equal(publish(), 'https://example.invalid/pr/1')
  assert.match(readFileSync(join(dir, 'body.md'), 'utf8'), new RegExp(head))
})

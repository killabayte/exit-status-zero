import { requireThat, remaining } from './core.ts'
import type { Entry } from './core.ts'

const esc = (x: unknown) => String(x).replaceAll('&', '&amp;').replaceAll('<', '&lt;')
  .replaceAll('>', '&gt;').replaceAll('"', '&quot;').replaceAll("'", '&#39;')
const dollars = (c: number) => '$' + (c / 100).toFixed(2)

export function dashboard(entries: Entry[]) {
  const r = entries.at(-1)?.run
  requireThat(r, 'Unknown run')
  const spent = Math.min(100, 100 * (r.spent + r.held) / (r.budgetCents || 1))
  const blocked = r.phase === 'blocked' || r.phase === 'cancelled'
  const state = r.phase === 'approved' ? 'green' : blocked ? 'red' : 'blue'
  const gate = (title: string, value: string, ok: boolean, fail = false) =>
    `<li class="${fail ? 'red' : ok ? 'green' : ''}"><span class="dot">${fail ? '×' : ok ? '✓' : '·'}</span>
    <div><b>${title}</b><small>${esc(value)}</small></div></li>`
  const cause = r.reason ?? {
    planned: 'Submit a commit or run the implementation worker.',
    review: 'Request review from a different actor.',
    verify: 'Run the configured check on this revision.',
    ready: 'Review the evidence and record a human decision.',
    approved: 'Check the base and candidate before opening a draft.',
    blocked: 'Inspect the evidence before retrying.', cancelled: 'No more work will be accepted.'
  }[r.phase]
  const timeline = entries.slice().reverse().map(({ run: s, kind, note, version }) => {
    const details = note || (kind === 'claim' ? s.worker?.stage + ' · ' + s.worker?.actor :
      kind === 'review' ? s.review?.summary : kind === 'verify' ? 'exit ' + s.ci?.exit :
      kind === 'approve' ? s.approval : kind === 'submit' ? s.head?.slice(0, 12) : s.issue)
    return `<li><time>${s.updated.slice(11, 19)}</time><code>#${s.attempt}</code>
      <b class="${kind === 'stale' ? 'red' : ''}">${esc(kind)}</b><span>${esc(details ?? s.phase)}</span><code>v${version}</code></li>`
  }).join('')
  const findings = r.review?.findings.map(f => `<p><b class="${f.severity === 'minor' ? '' : 'red'}">${f.severity}</b> · ${esc(f.message)}</p>`).join('')
  return `<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>${esc(r.issue)} · exit-status-zero</title><style>
*{box-sizing:border-box}body{margin:0;background:#f3f5f6;color:#152733;font:15px/1.5 system-ui,sans-serif;overflow-wrap:anywhere}
main,header>div{max-width:1120px;padding:0 32px;margin:auto}header{background:#10232c;color:white}
header>div,.row{display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap}
header>div{padding-block:20px}header b{letter-spacing:-.4px;font-size:17px}em{color:#7decc0;font:bold 20px monospace;margin-right:8px}
code,.label,time,small{font:13px/1.5 ui-monospace,monospace}.label{letter-spacing:1.6px;font-size:11px;text-transform:uppercase;font-weight:bold}
h1{font-size:clamp(28px,4vw,43px);letter-spacing:-.045em;line-height:1.12;margin:10px 0 12px}
h2,summary{font-size:16px;letter-spacing:-.2px;margin:0 0 15px;font-weight:650}summary{cursor:pointer;margin:0}
p{margin:8px 0}article{padding:32px 0 22px}.green{color:#087051}.blue{color:#145ac0}.red{color:#a73520}
.badge{padding:6px 12px;border:1px solid currentColor;border-radius:20px;font:bold 13px monospace;text-transform:uppercase}
section,details{background:white;border:1px solid #dfe5e7;padding:22px;border-radius:13px;margin:0 0 16px}
ul{list-style:none;padding:0;margin:0}li{min-width:0}li b{color:#152733}.gates{display:grid;grid-template-columns:repeat(4,1fr);gap:18px}
.gates li{display:flex;gap:11px;align-items:center}.dot{display:grid;place-items:center;flex:0 0 28px;height:28px;border:1.5px solid;border-radius:50%;font-weight:800}
small{display:block;color:#546873;margin-top:3px}ol{padding-left:22px;margin-bottom:0}ol li{padding-left:6px;margin-top:6px}
.grid{display:grid;grid-template-columns:minmax(0,1.65fr) minmax(0,1fr);gap:16px}.amount{font-size:34px;letter-spacing:-1.3px;font-weight:700}
.meter{height:8px;background:#e4ebed;border-radius:6px;overflow:hidden;margin:12px 0}.meter div{background:#13946c;height:100%}
pre{background:#10232c;color:#dbfbed;padding:18px;border-radius:8px;white-space:pre-wrap;overflow-wrap:anywhere;margin-bottom:0}
.history li{display:grid;grid-template-columns:74px 36px 80px 1fr 32px;gap:10px;border-top:1px solid #edf0f2;padding:10px 0;font-size:14px}
.history li:first-child{margin-top:16px}time,.history code,footer{color:#526774}footer{margin:20px 0 42px;font-size:13px}
@media(max-width:760px){.grid{display:block}.gates{grid-template-columns:repeat(2,1fr)}main,header>div{padding-inline:16px}
section,details{padding:16px}.history li{grid-template-columns:70px 26px 1fr 35px}.history span{grid-row:2;grid-column:1/-1}}
</style></head><body>
<header><div><b><em>&gt;_</em>exit-status-zero</b><span class="label">Local run · snapshot</span></div></header>
<main><article><div class="row"><span class="label">${esc(r.issue)} · Attempt ${r.attempt}</span>
<span class="badge ${state}">${r.phase}</span></div><h1>${esc(r.title)}</h1>
<p>${esc(r.worker ? r.worker.stage + ' in progress' : cause)}</p></article>
<section><ul class="gates">
${gate('Implementation', r.author ?? 'Pending', !!r.head)}
${gate('Review', r.review?.actor ?? 'Pending', !!r.review, r.reason === 'Review requires changes')}
${gate('Local CI', r.ci ? 'Exit ' + r.ci.exit : 'Pending', !!r.ci, !!r.ci && r.ci.exit !== 0)}
${gate('Approval', r.approval ?? 'Pending', !!r.approval)}</ul></section>
<div class="grid"><section><h2>Acceptance criteria</h2><ol>${r.criteria.map(c => '<li>' + esc(c) + '</li>').join('')}</ol></section>
<section><h2>Reported spend</h2><div class="row"><span class="amount">${dollars(r.spent)}</span>
<code>of ${dollars(r.budgetCents)}</code></div><div class="meter"><div style="width:${spent}%"></div></div>
<small>${dollars(r.held)} held · ${dollars(remaining(r))} available</small></section></div>
<section><h2>Revision and review</h2><small>Base · ${r.base}</small><small>Head · ${r.head ?? 'Pending'}</small>
<p>${esc(r.review?.summary ?? 'No review on this attempt.')}</p>${findings ?? ''}</section>
<details><summary>Check output</summary><pre>${esc(JSON.stringify(r.check))}

${esc(r.ci?.output || 'No output recorded.')}</pre></details>
<details open><summary>Run history · ${entries.length} events</summary><ul class="history">${timeline}</ul></details>
<footer>${r.id} · ${r.updated} · Times in UTC. Refresh by generating a new snapshot.</footer>
</main></body></html>\n`
}

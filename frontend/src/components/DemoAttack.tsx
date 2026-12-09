import { useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../api/client'
import type { Severity } from '../api/types'
import { SeverityBadge } from './Badges'
import { ErrorBox } from './States'

interface DemoResult {
  scenario: string
  src_ip: string
  result: { stored: number; alerts_created: number }
  alerts: { id: number; title: string; severity: Severity }[]
}

const SCENARIOS = [
  { id: 'ssh_bruteforce', label: 'SSH brute-force → кіріп кету (Linux)' },
  { id: 'rdp_bruteforce', label: 'RDP brute-force → кіріп кету (Windows)' },
  { id: 'password_spray', label: 'Password spraying (көп аккаунт)' },
]

export function DemoAttack() {
  const [scenario, setScenario] = useState(SCENARIOS[0].id)
  const [busy, setBusy] = useState(false)
  const [res, setRes] = useState<DemoResult | null>(null)
  const [err, setErr] = useState<string | null>(null)

  async function start() {
    setBusy(true); setErr(null); setRes(null)
    try { setRes(await api.post<DemoResult>('/demo/attack', { scenario })) } catch (e) { setErr((e as Error).message) }
    setBusy(false)
  }

  return (
    <div className="panel form-col">
      <h2>Шабуылды көрсету <small>Attack demo</small></h2>
      <p className="muted small" style={{ margin: 0 }}>
        Жалған шабуыл журналын жасайды — ешбір нақты жүйеге тимейді. IP мекенжайлар тек құжаттамаға арналған
        (198.51.100.x / 203.0.113.x). Жүйе оны анықтап, алерт жасайды және Telegram-ға хабарлайды.
      </p>
      <div className="filters-row">
        <select value={scenario} onChange={(e) => setScenario(e.target.value)} aria-label="Scenario">
          {SCENARIOS.map((s) => <option key={s.id} value={s.id}>{s.label}</option>)}
        </select>
        <button className="btn primary" disabled={busy} onClick={start}>{busy ? 'Жүріп жатыр…' : '▶ Шабуылды бастау / Run'}</button>
      </div>
      {res && (
        <div className="state">
          <div>Шабуыл көзі: <code>{res.src_ip}</code> · {res.result.stored} оқиға · {res.result.alerts_created} жаңа алерт</div>
          <ul style={{ margin: '.4rem 0 0', paddingLeft: '1.2rem' }}>
            {res.alerts.map((a) => (
              <li key={a.id}><SeverityBadge severity={a.severity} /> <Link to={`/alerts/${a.id}`}>{a.title}</Link></li>
            ))}
          </ul>
        </div>
      )}
      {err && <ErrorBox message={err} />}
    </div>
  )
}

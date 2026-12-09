import { useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../api/client'
import type { Severity } from '../api/types'
import { alertTitle, useI18n } from '../i18n'
import { SeverityBadge } from './Badges'
import { ErrorBox } from './States'

interface DemoResult {
  scenario: string
  src_ip: string
  result: { stored: number; alerts_created: number }
  alerts: { id: number; rule: string; title: string; severity: Severity; username: string | null; host: string | null }[]
}

const SCENARIOS = [
  { id: 'ssh_bruteforce', kk: 'Linux серверге құпиясөзді теріп кіру (SSH)', en: 'SSH brute force → success (Linux)' },
  { id: 'rdp_bruteforce', kk: 'Windows компьютерге құпиясөзді теріп кіру (RDP)', en: 'RDP brute force → success (Windows)' },
  { id: 'password_spray', kk: 'Бір құпиясөзді 7 түрлі аккаунтқа сынау', en: 'Password spraying (many accounts)' },
]

export function DemoAttack() {
  const { lang, t } = useI18n()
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
      <h2>{t('Шабуылды көрсету', 'Attack demo')}</h2>
      <p className="muted small" style={{ margin: 0 }}>
        {t('Жалған шабуыл жазбаларын жасайды — ешбір нақты компьютерге тимейді. IP мекенжайлар тек оқуға арналған (198.51.100.x / 203.0.113.x). Жүйе шабуылды тауып, ескерту жасайды және Telegram-ға хабарлайды.',
          'Generates fake attack log records only — nothing real is touched. IPs are documentation ranges (198.51.100.x / 203.0.113.x). The SOC detects it, raises alerts and notifies Telegram.')}
      </p>
      <div className="filters-row">
        <select value={scenario} onChange={(e) => setScenario(e.target.value)} aria-label={t('Шабуыл түрі', 'Scenario')}>
          {SCENARIOS.map((s) => <option key={s.id} value={s.id}>{t(s.kk, s.en)}</option>)}
        </select>
        <button className="btn primary" disabled={busy} onClick={start}>{busy ? t('Жүріп жатыр…', 'Running…') : `▶ ${t('Шабуылды бастау', 'Run')}`}</button>
      </div>
      {res && (
        <div className="state">
          <div>{t('Шабуыл көзі', 'Source')}: <code>{res.src_ip}</code> · {t(`${res.result.stored} оқиға · ${res.result.alerts_created} жаңа ескерту`, `${res.result.stored} events · ${res.result.alerts_created} new alerts`)}</div>
          <ul style={{ margin: '.4rem 0 0', paddingLeft: '1.2rem' }}>
            {res.alerts.map((a) => (
              <li key={a.id}><SeverityBadge severity={a.severity} /> <Link to={`/alerts/${a.id}`}>{alertTitle(lang, { ...a, src_ip: res.src_ip })}</Link></li>
            ))}
          </ul>
        </div>
      )}
      {err && <ErrorBox message={err} />}
    </div>
  )
}

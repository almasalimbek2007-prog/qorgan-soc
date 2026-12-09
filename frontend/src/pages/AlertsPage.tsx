import { useState } from 'react'
import { Link, useNavigate, useSearchParams } from 'react-router-dom'
import { api } from '../api/client'
import { ALERT_STATUSES, SEVERITIES, type Alert, type Page } from '../api/types'
import { useAuth } from '../auth/AuthContext'
import { SeverityBadge, StatusBadge } from '../components/Badges'
import { Pagination } from '../components/Pagination'
import { Empty, ErrorBox, Loading } from '../components/States'
import { useApi } from '../hooks/useApi'
import { useAssignees } from '../hooks/useAssignees'
import { alertStatusLabel, alertTitle, ruleName, sevLabel, useI18n } from '../i18n'
import { fmtDate } from '../utils/format'

const LIMIT = 50

export function AlertsPage() {
  const [sp, setSp] = useSearchParams()
  const { can } = useAuth()
  const nav = useNavigate()
  const { nameOf } = useAssignees()
  const { lang, t } = useI18n()
  const [checked, setChecked] = useState<number[]>([])
  const [msg, setMsg] = useState<string | null>(null)
  const offset = Number(sp.get('offset') ?? 0)
  const status = sp.getAll('status')
  const severity = sp.getAll('severity')

  const { data, error, loading, reload } = useApi(() => api.get<Page<Alert>>('/alerts', {
    status, severity, rule: sp.get('rule') ?? undefined, q: sp.get('q') ?? undefined,
    src_ip: sp.get('src_ip') ?? undefined, limit: LIMIT, offset,
  }), [sp.toString()])

  function toggle(key: 'status' | 'severity', v: string) {
    const n = new URLSearchParams(sp)
    const cur = n.getAll(key)
    n.delete(key)
    n.delete('offset')
    ;(cur.includes(v) ? cur.filter((x) => x !== v) : [...cur, v]).forEach((x) => n.append(key, x))
    setSp(n)
  }

  async function bulk(newStatus: string) {
    setMsg(null)
    try {
      await api.post('/alerts/bulk-status', { ids: checked, status: newStatus })  // one request, not one per alert
      setChecked([])
      reload()
    } catch (e) { setMsg((e as Error).message) }
  }

  async function createIncident() {
    const sel = data?.items.filter((a) => checked.includes(a.id)) ?? []
    const title = sel.length === 1 ? alertTitle(lang, sel[0]) : t(`${sel.length} байланысты ескерту — ${sel[0]?.src_ip ?? sel[0]?.host ?? ''}`, `${sel.length} related alerts — ${sel[0]?.src_ip ?? sel[0]?.host ?? ''}`)
    try {
      const inc = await api.post<{ id: number }>('/incidents', { title: title.slice(0, 250), alert_ids: checked })
      nav(`/incidents/${inc.id}`)
    } catch (e) { setMsg((e as Error).message) }
  }

  return (
    <section>
      <div className="page-head"><h1>{t('Ескертулер', 'Alerts')} <small>{t('Жүйе тапқан қауіптер', 'Detected threats · triage')}</small></h1></div>
      <div className="panel filters-chips">
        <div><span className="muted">{t('Деңгей', 'Severity')}:</span>
          {SEVERITIES.map((s) => (
            <button key={s} className={`chip ${severity.includes(s) ? 'on' : ''}`} aria-pressed={severity.includes(s)} onClick={() => toggle('severity', s)}>{sevLabel(lang, s)}</button>
          ))}
        </div>
        <div><span className="muted">{t('Күйі', 'Status')}:</span>
          {ALERT_STATUSES.map((s) => (
            <button key={s} className={`chip ${status.includes(s) ? 'on' : ''}`} aria-pressed={status.includes(s)} onClick={() => toggle('status', s)}>{alertStatusLabel(lang, s)}</button>
          ))}
        </div>
        <form onSubmit={(e) => { e.preventDefault(); const q = new FormData(e.currentTarget).get('q') as string; const n = new URLSearchParams(sp); if (q) { n.set('q', q) } else { n.delete('q') } n.delete('offset'); setSp(n) }}>
          <input name="q" defaultValue={sp.get('q') ?? ''} placeholder={t('Атауы бойынша іздеу', 'Search title')} maxLength={200} />
        </form>
        {(sp.get('rule') || sp.get('src_ip')) && (
          <button className="chip on" onClick={() => { const n = new URLSearchParams(sp); n.delete('rule'); n.delete('src_ip'); setSp(n) }}>
            {sp.get('rule') ? ruleName(lang, sp.get('rule')!) : sp.get('src_ip')} ✕
          </button>
        )}
      </div>
      {can('admin', 'analyst') && checked.length > 0 && (
        <div className="panel bulkbar">
          <b>{t(`${checked.length} таңдалды`, `${checked.length} selected`)}</b>
          <button className="btn" onClick={() => bulk('acknowledged')}>{t('Көрдім деп белгілеу', 'Acknowledge')}</button>
          <button className="btn" onClick={() => bulk('resolved')}>{t('Шешілді', 'Resolve')}</button>
          <button className="btn" onClick={() => bulk('false_positive')}>{t('Жалған дабыл', 'False positive')}</button>
          <button className="btn primary" onClick={createIncident}>{t('Тергеу ісін ашу', 'Create incident')}</button>
        </div>
      )}
      {msg && <ErrorBox message={msg} />}
      {error && <ErrorBox message={error} />}
      {loading && !data && <Loading />}
      {data && (data.items.length === 0 ? <Empty text={t('Ескерту жоқ', 'No alerts')} /> : (
        <div className="panel">
          <div className="table-wrap">
            <table className="table">
              <thead><tr>
                {can('admin', 'analyst') && <th><input type="checkbox" aria-label={t('Барлығын таңдау', 'Select all')}
                  checked={checked.length === data.items.length} onChange={(e) => setChecked(e.target.checked ? data.items.map((a) => a.id) : [])} /></th>}
                <th>{t('Деңгей', 'Severity')}</th><th>{t('Ескерту', 'Alert')}</th><th>{t('Қауіп түрі', 'Rule / MITRE')}</th><th>{t('Қайдан', 'Source')}</th><th>{t('Оқиға саны', 'Events')}</th><th>{t('Соңғы рет', 'Last seen')}</th><th>{t('Күйі', 'Status')}</th><th>{t('Жауапты', 'Assignee')}</th>
              </tr></thead>
              <tbody>
                {data.items.map((a) => (
                  <tr key={a.id}>
                    {can('admin', 'analyst') && <td><input type="checkbox" aria-label={`Select alert ${a.id}`} checked={checked.includes(a.id)}
                      onChange={(e) => setChecked(e.target.checked ? [...checked, a.id] : checked.filter((x) => x !== a.id))} /></td>}
                    <td><SeverityBadge severity={a.severity} /></td>
                    <td><Link to={`/alerts/${a.id}`}>{alertTitle(lang, a)}</Link>{a.incident_id && <div className="small"><Link to={`/incidents/${a.incident_id}`}>{t('Тергеу ісі', 'Incident')} #{a.incident_id}</Link></div>}</td>
                    <td className="nowrap">{ruleName(lang, a.rule)}<div className="muted small">{a.mitre_technique ?? ''}</div></td>
                    <td>{a.src_ip ? <Link to={`/investigate?ip=${a.src_ip}`}>{a.src_ip}</Link> : '—'}<div className="muted small">{a.host}</div></td>
                    <td>{a.event_count}</td>
                    <td className="nowrap">{fmtDate(a.last_seen)}</td>
                    <td><StatusBadge status={a.status} /></td>
                    <td>{nameOf(a.assignee_id)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <Pagination total={data.total} limit={LIMIT} offset={offset}
            onChange={(o) => { const n = new URLSearchParams(sp); n.set('offset', String(o)); setSp(n) }} />
        </div>
      ))}
    </section>
  )
}

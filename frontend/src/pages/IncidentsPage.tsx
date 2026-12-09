import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { api } from '../api/client'
import { INCIDENT_STATUSES, SEVERITIES, type Incident, type Page } from '../api/types'
import { useAuth } from '../auth/AuthContext'
import { SeverityBadge, StatusBadge } from '../components/Badges'
import { Empty, ErrorBox, Loading } from '../components/States'
import { useApi } from '../hooks/useApi'
import { useAssignees } from '../hooks/useAssignees'
import { incidentStatusLabel, sevLabel, useI18n } from '../i18n'
import { fmtDate } from '../utils/format'

export function IncidentsPage() {
  const { can } = useAuth()
  const nav = useNavigate()
  const { lang, t } = useI18n()
  const { nameOf } = useAssignees()
  const [status, setStatus] = useState('')
  const [showNew, setShowNew] = useState(false)
  const [form, setForm] = useState({ title: '', description: '', severity: 'medium' })
  const [err, setErr] = useState<string | null>(null)
  const { data, error, loading } = useApi(() => api.get<Page<Incident>>('/incidents', { status: status || undefined, limit: 200 }), [status])

  async function create(e: React.FormEvent) {
    e.preventDefault()
    try {
      const inc = await api.post<Incident>('/incidents', form)
      nav(`/incidents/${inc.id}`)
    } catch (x) { setErr((x as Error).message) }
  }

  return (
    <section>
      <div className="page-head">
        <h1>{t('Тергеу істері', 'Incidents')} <small>{t('Бір шабуылға қатысты ескертулерді біріктіріп тергеу', 'Incident management')}</small></h1>
        <div className="filters-row">
          <select value={status} onChange={(e) => setStatus(e.target.value)} aria-label={t('Күйі бойынша сүзу', 'Status filter')}>
            <option value="">{t('Барлық күйі', 'All statuses')}</option>{INCIDENT_STATUSES.map((s) => <option key={s} value={s}>{incidentStatusLabel(lang, s)}</option>)}
          </select>
          {can('admin', 'analyst') && <button className="btn primary" onClick={() => setShowNew(!showNew)}>+ {t('Жаңа іс', 'New')}</button>}
        </div>
      </div>
      {showNew && (
        <form className="panel form-col" onSubmit={create}>
          <label>{t('Атауы', 'Title')}<input required minLength={3} maxLength={255} value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} /></label>
          <label>{t('Сипаттама', 'Description')}<textarea maxLength={10000} rows={3} value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} /></label>
          <label>{t('Қауіп деңгейі', 'Severity')}<select value={form.severity} onChange={(e) => setForm({ ...form, severity: e.target.value })}>
            {SEVERITIES.map((s) => <option key={s} value={s}>{sevLabel(lang, s)}</option>)}</select></label>
          {err && <ErrorBox message={err} />}
          <button className="btn primary" type="submit">{t('Құру', 'Create')}</button>
        </form>
      )}
      {error && <ErrorBox message={error} />}
      {loading && !data && <Loading />}
      {data && (data.items.length === 0 ? <Empty text={t('Тергеу ісі жоқ. «Ескертулер» бетінен ескертулерді белгілеп, «Тергеу ісін ашу» батырмасын басыңыз.', 'No incidents. Select alerts on the Alerts page and create one.')} /> : (
        <div className="panel table-wrap">
          <table className="table">
            <thead><tr><th>#</th><th>{t('Деңгей', 'Severity')}</th><th>{t('Атауы', 'Title')}</th><th>{t('Күйі', 'Status')}</th><th>{t('Ескертулер', 'Alerts')}</th><th>{t('Жауапты', 'Assignee')}</th><th>{t('Ашылған уақыты', 'Created')}</th></tr></thead>
            <tbody>{data.items.map((i) => (
              <tr key={i.id}>
                <td>{i.id}</td><td><SeverityBadge severity={i.severity} /></td>
                <td><Link to={`/incidents/${i.id}`}>{i.title}</Link></td>
                <td><StatusBadge status={i.status} /></td><td>{i.alert_count}</td>
                <td>{nameOf(i.assignee_id)}</td><td className="nowrap">{fmtDate(i.created_at)}</td>
              </tr>
            ))}</tbody>
          </table>
        </div>
      ))}
      <p className="muted small">{t('Істің кезеңдері', 'Lifecycle')}: {INCIDENT_STATUSES.map((s) => incidentStatusLabel(lang, s)).join(' → ')}</p>
    </section>
  )
}

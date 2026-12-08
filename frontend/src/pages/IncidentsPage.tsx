import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { api } from '../api/client'
import { INCIDENT_STATUSES, SEVERITIES, type Incident, type Page } from '../api/types'
import { useAuth } from '../auth/AuthContext'
import { SeverityBadge, StatusBadge } from '../components/Badges'
import { Empty, ErrorBox, Loading } from '../components/States'
import { useApi } from '../hooks/useApi'
import { useAssignees } from '../hooks/useAssignees'
import { fmtDate, humanize } from '../utils/format'

export function IncidentsPage() {
  const { can } = useAuth()
  const nav = useNavigate()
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
        <h1>Инциденттер <small>Incident management</small></h1>
        <div className="filters-row">
          <select value={status} onChange={(e) => setStatus(e.target.value)} aria-label="Status filter">
            <option value="">All statuses</option>{INCIDENT_STATUSES.map((s) => <option key={s} value={s}>{s}</option>)}
          </select>
          {can('admin', 'analyst') && <button className="btn primary" onClick={() => setShowNew(!showNew)}>+ Жаңа / New</button>}
        </div>
      </div>
      {showNew && (
        <form className="panel form-col" onSubmit={create}>
          <label>Атауы / Title<input required minLength={3} maxLength={255} value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} /></label>
          <label>Сипаттама / Description<textarea maxLength={10000} rows={3} value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} /></label>
          <label>Severity<select value={form.severity} onChange={(e) => setForm({ ...form, severity: e.target.value })}>
            {SEVERITIES.map((s) => <option key={s} value={s}>{s}</option>)}</select></label>
          {err && <ErrorBox message={err} />}
          <button className="btn primary" type="submit">Құру / Create</button>
        </form>
      )}
      {error && <ErrorBox message={error} />}
      {loading && !data && <Loading />}
      {data && (data.items.length === 0 ? <Empty text="Инцидент жоқ. Алерттер бетінен алерттерді таңдап инцидент құрыңыз." /> : (
        <div className="panel table-wrap">
          <table className="table">
            <thead><tr><th>#</th><th>Severity</th><th>Title</th><th>Status</th><th>Alerts</th><th>Assignee</th><th>Created</th></tr></thead>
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
      <p className="muted small">Lifecycle: {INCIDENT_STATUSES.map(humanize).join(' → ')}</p>
    </section>
  )
}

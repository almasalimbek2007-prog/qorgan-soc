import { useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { api } from '../api/client'
import { INCIDENT_STATUSES, SEVERITIES, type IncidentDetail } from '../api/types'
import { useAuth } from '../auth/AuthContext'
import { SeverityBadge, StatusBadge } from '../components/Badges'
import { ErrorBox, Loading } from '../components/States'
import { useApi } from '../hooks/useApi'
import { useAssignees } from '../hooks/useAssignees'
import { fmtDate } from '../utils/format'

export function IncidentDetailPage() {
  const { id } = useParams()
  const { can } = useAuth()
  const { users, nameOf } = useAssignees()
  const [note, setNote] = useState('')
  const [err, setErr] = useState<string | null>(null)
  const { data: inc, error, loading, reload } = useApi(() => api.get<IncidentDetail>(`/incidents/${id}`), [id])
  const editable = can('admin', 'analyst')

  async function update(body: Record<string, unknown>) {
    setErr(null)
    try { await api.patch(`/incidents/${id}`, body); reload() } catch (e) { setErr((e as Error).message) }
  }
  async function addNote(e: React.FormEvent) {
    e.preventDefault()
    try { await api.post(`/incidents/${id}/notes`, { body: note }); setNote(''); reload() } catch (x) { setErr((x as Error).message) }
  }

  if (loading && !inc) return <Loading />
  if (error || !inc) return <ErrorBox message={error ?? 'Not found'} />
  return (
    <section>
      <div className="page-head">
        <h1>Incident #{inc.id}: {inc.title}</h1>
        <Link className="btn" to="/incidents">← Инциденттер</Link>
      </div>
      <div className="grid-2">
        <div className="panel">
          <h2>Ақпарат <small>Overview</small></h2>
          <p>{inc.description || <span className="muted">No description</span>}</p>
          <dl className="kv">
            <dt>Severity</dt><dd><SeverityBadge severity={inc.severity} /></dd>
            <dt>Status</dt><dd><StatusBadge status={inc.status} /></dd>
            <dt>Assignee</dt><dd>{nameOf(inc.assignee_id)}</dd>
            <dt>Created</dt><dd>{fmtDate(inc.created_at)} by {nameOf(inc.created_by_id)}</dd>
            <dt>Closed</dt><dd>{fmtDate(inc.closed_at)}</dd>
          </dl>
        </div>
        {editable && (
          <div className="panel form-col">
            <h2>Басқару <small>Manage</small></h2>
            <label>Status<select value={inc.status} onChange={(e) => update({ status: e.target.value })}>
              {INCIDENT_STATUSES.map((s) => <option key={s} value={s}>{s}</option>)}</select></label>
            <label>Severity<select value={inc.severity} onChange={(e) => update({ severity: e.target.value })}>
              {SEVERITIES.map((s) => <option key={s} value={s}>{s}</option>)}</select></label>
            <label>Assignee<select value={inc.assignee_id ?? ''} onChange={(e) => update({ assignee_id: e.target.value ? Number(e.target.value) : null })}>
              <option value="">— unassigned —</option>{users.map((u) => <option key={u.id} value={u.id}>{u.username}</option>)}</select></label>
            {err && <ErrorBox message={err} />}
          </div>
        )}
      </div>
      <div className="panel">
        <h2>Алерттер <small>Linked alerts ({inc.alerts.length})</small></h2>
        <div className="table-wrap"><table className="table compact">
          <thead><tr><th>Severity</th><th>Alert</th><th>Source</th><th>Status</th><th>Last seen</th></tr></thead>
          <tbody>{inc.alerts.map((a) => (
            <tr key={a.id}><td><SeverityBadge severity={a.severity} /></td><td><Link to={`/alerts/${a.id}`}>{a.title}</Link></td>
              <td>{a.src_ip ?? a.host}</td><td><StatusBadge status={a.status} /></td><td>{fmtDate(a.last_seen)}</td></tr>
          ))}</tbody>
        </table></div>
      </div>
      <div className="panel">
        <h2>Хронология / жазбалар <small>Timeline notes</small></h2>
        <ol className="notes">
          {inc.notes.map((n) => (
            <li key={n.id}><div className="muted small">{fmtDate(n.created_at)} · {nameOf(n.author_id)}</div><div className="note-body">{n.body}</div></li>
          ))}
          {!inc.notes.length && <li className="muted">Жазба жоқ / No notes yet</li>}
        </ol>
        {editable && (
          <form className="form-col" onSubmit={addNote}>
            <textarea required maxLength={5000} rows={3} placeholder="Не жасалды? (мыс. IP файрволда бұғатталды)" value={note} onChange={(e) => setNote(e.target.value)} />
            <button className="btn primary" type="submit">Жазба қосу / Add note</button>
          </form>
        )}
      </div>
    </section>
  )
}

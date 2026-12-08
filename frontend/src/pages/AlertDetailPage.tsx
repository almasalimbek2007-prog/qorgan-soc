import { useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { api } from '../api/client'
import { ALERT_STATUSES, type AlertDetail } from '../api/types'
import { useAuth } from '../auth/AuthContext'
import { SeverityBadge, StatusBadge } from '../components/Badges'
import { ErrorBox, Loading } from '../components/States'
import { useApi } from '../hooks/useApi'
import { useAssignees } from '../hooks/useAssignees'
import { fmtDate, humanize } from '../utils/format'

export function AlertDetailPage() {
  const { id } = useParams()
  const { can } = useAuth()
  const { users, nameOf } = useAssignees()
  const [err, setErr] = useState<string | null>(null)
  const { data: a, error, loading, reload } = useApi(() => api.get<AlertDetail>(`/alerts/${id}`), [id])

  async function update(body: Record<string, unknown>) {
    setErr(null)
    try { await api.patch(`/alerts/${id}`, body); reload() } catch (e) { setErr((e as Error).message) }
  }

  if (loading && !a) return <Loading />
  if (error || !a) return <ErrorBox message={error ?? 'Not found'} />
  return (
    <section>
      <div className="page-head">
        <h1><SeverityBadge severity={a.severity} /> {a.title}</h1>
        <Link className="btn" to="/alerts">← Алерттер</Link>
      </div>
      <div className="grid-2">
        <div className="panel">
          <h2>Сипаттама <small>Details</small></h2>
          <p>{a.description}</p>
          <dl className="kv">
            <dt>Rule</dt><dd>{a.rule}</dd>
            <dt>MITRE ATT&CK</dt><dd>{a.mitre_technique ? <a href={`https://attack.mitre.org/techniques/${a.mitre_technique.replace('.', '/')}/`} target="_blank" rel="noreferrer noopener">{a.mitre_technique}</a> : '—'}</dd>
            <dt>Source IP</dt><dd>{a.src_ip ? <Link to={`/investigate?ip=${a.src_ip}`}>{a.src_ip}</Link> : '—'}</dd>
            <dt>Host</dt><dd>{a.host ?? '—'}</dd>
            <dt>User</dt><dd>{a.username ?? '—'}</dd>
            <dt>First / last seen</dt><dd>{fmtDate(a.first_seen)} → {fmtDate(a.last_seen)}</dd>
            <dt>Events</dt><dd>{a.event_count}</dd>
            <dt>Incident</dt><dd>{a.incident_id ? <Link to={`/incidents/${a.incident_id}`}>#{a.incident_id}</Link> : '—'}</dd>
          </dl>
        </div>
        <div className="panel">
          <h2>Өңдеу <small>Triage</small></h2>
          <dl className="kv">
            <dt>Status</dt><dd><StatusBadge status={a.status} /></dd>
            <dt>Assignee</dt><dd>{nameOf(a.assignee_id)}</dd>
          </dl>
          {can('admin', 'analyst') ? (
            <div className="form-col">
              <label>Статус / Status
                <select value={a.status} onChange={(e) => update({ status: e.target.value })}>
                  {ALERT_STATUSES.map((s) => <option key={s} value={s}>{humanize(s)}</option>)}
                </select>
              </label>
              <label>Жауапты / Assignee
                <select value={a.assignee_id ?? ''} onChange={(e) => update({ assignee_id: e.target.value ? Number(e.target.value) : null })}>
                  <option value="">— unassigned —</option>
                  {users.map((u) => <option key={u.id} value={u.id}>{u.username}</option>)}
                </select>
              </label>
              {err && <ErrorBox message={err} />}
            </div>
          ) : <p className="muted">Viewer рөлі тек оқи алады.</p>}
        </div>
      </div>
      <div className="panel">
        <h2>Байланысты оқиғалар <small>Related events ({a.events.length})</small></h2>
        <div className="table-wrap">
          <table className="table compact">
            <thead><tr><th>Time</th><th>Type</th><th>User</th><th>IP</th><th>Host</th><th>Message</th></tr></thead>
            <tbody>{a.events.map((e) => (
              <tr key={e.id}><td className="nowrap">{fmtDate(e.timestamp)}</td><td>{humanize(e.event_type)}</td><td>{e.username ?? '—'}</td>
                <td>{e.src_ip ?? '—'}</td><td>{e.host}</td><td className="msg">{e.message}</td></tr>
            ))}</tbody>
          </table>
        </div>
      </div>
    </section>
  )
}

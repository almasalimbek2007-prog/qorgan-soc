import { useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { api } from '../api/client'
import { ALERT_STATUSES, type AlertDetail } from '../api/types'
import { useAuth } from '../auth/AuthContext'
import { SeverityBadge, StatusBadge } from '../components/Badges'
import { ErrorBox, Loading } from '../components/States'
import { useApi } from '../hooks/useApi'
import { useAssignees } from '../hooks/useAssignees'
import { alertStatusLabel, alertTitle, eventTypeLabel, ruleName, ruleTodo, ruleWhat, useI18n } from '../i18n'
import { fmtDate } from '../utils/format'

export function AlertDetailPage() {
  const { id } = useParams()
  const { can } = useAuth()
  const { lang, t } = useI18n()
  const { users, nameOf } = useAssignees()
  const [err, setErr] = useState<string | null>(null)
  const { data: a, error, loading, reload } = useApi(() => api.get<AlertDetail>(`/alerts/${id}`), [id])

  async function update(body: Record<string, unknown>) {
    setErr(null)
    try { await api.patch(`/alerts/${id}`, body); reload() } catch (e) { setErr((e as Error).message) }
  }

  if (loading && !a) return <Loading />
  if (error || !a) return <ErrorBox message={error ?? t('Табылмады', 'Not found')} />
  const what = ruleWhat(lang, a.rule), todo = ruleTodo(lang, a.rule)
  return (
    <section>
      <div className="page-head">
        <h1><SeverityBadge severity={a.severity} /> {alertTitle(lang, a)}</h1>
        <Link className="btn" to="/alerts">← {t('Ескертулер', 'Alerts')}</Link>
      </div>
      {(what || todo) && (
        <div className="panel explain">
          {what && <p><b>{t('Не болды?', 'What happened?')}</b> {what}</p>}
          {todo && <p><b>{t('Не істеу керек?', 'What to do?')}</b> {todo}</p>}
        </div>
      )}
      <div className="grid-2">
        <div className="panel">
          <h2>{t('Толық мәлімет', 'Details')}</h2>
          <p className="muted small">{t('Техникалық сипаттама (ағылшынша):', 'Technical description:')} {a.description}</p>
          <dl className="kv">
            <dt>{t('Қауіп түрі', 'Rule')}</dt><dd>{ruleName(lang, a.rule)} <span className="muted small">({a.rule})</span></dd>
            <dt title={t('Шабуыл әдістерінің халықаралық анықтамалығы', 'Adversary technique catalogue')}>MITRE ATT&CK</dt><dd>{a.mitre_technique ? <a href={`https://attack.mitre.org/techniques/${a.mitre_technique.replace('.', '/')}/`} target="_blank" rel="noreferrer noopener">{a.mitre_technique}</a> : '—'}</dd>
            <dt>{t('Шабуыл көзі (IP)', 'Source IP')}</dt><dd>{a.src_ip ? <Link to={`/investigate?ip=${a.src_ip}`}>{a.src_ip}</Link> : '—'}</dd>
            <dt>{t('Компьютер / сервер', 'Host')}</dt><dd>{a.host ?? '—'}</dd>
            <dt>{t('Аккаунт', 'User')}</dt><dd>{a.username ?? '—'}</dd>
            <dt>{t('Алғаш / соңғы рет', 'First / last seen')}</dt><dd>{fmtDate(a.first_seen)} → {fmtDate(a.last_seen)}</dd>
            <dt>{t('Оқиға саны', 'Events')}</dt><dd>{a.event_count}</dd>
            <dt>{t('Тергеу ісі', 'Incident')}</dt><dd>{a.incident_id ? <Link to={`/incidents/${a.incident_id}`}>#{a.incident_id}</Link> : '—'}</dd>
          </dl>
        </div>
        <div className="panel">
          <h2>{t('Шешім қабылдау', 'Triage')}</h2>
          <dl className="kv">
            <dt>{t('Күйі', 'Status')}</dt><dd><StatusBadge status={a.status} /></dd>
            <dt>{t('Жауапты', 'Assignee')}</dt><dd>{nameOf(a.assignee_id)}</dd>
          </dl>
          {can('admin', 'analyst') ? (
            <div className="form-col">
              <label>{t('Күйін өзгерту', 'Status')}
                <select value={a.status} onChange={(e) => update({ status: e.target.value })}>
                  {ALERT_STATUSES.map((s) => <option key={s} value={s}>{alertStatusLabel(lang, s)}</option>)}
                </select>
              </label>
              <label>{t('Жауапты адам', 'Assignee')}
                <select value={a.assignee_id ?? ''} onChange={(e) => update({ assignee_id: e.target.value ? Number(e.target.value) : null })}>
                  <option value="">{t('— ешкім —', '— unassigned —')}</option>
                  {users.map((u) => <option key={u.id} value={u.id}>{u.username}</option>)}
                </select>
              </label>
              {err && <ErrorBox message={err} />}
            </div>
          ) : <p className="muted">{t('Сіздің рөліңіз тек қарауға рұқсат береді.', 'Viewer role is read-only.')}</p>}
        </div>
      </div>
      <div className="panel">
        <h2>{t('Осы ескертуге қатысты жазбалар', 'Related events')} <small>({a.events.length})</small></h2>
        <div className="table-wrap">
          <table className="table compact">
            <thead><tr><th>{t('Уақыт', 'Time')}</th><th>{t('Не болды', 'Type')}</th><th>{t('Аккаунт', 'User')}</th><th>IP</th><th>{t('Компьютер', 'Host')}</th><th>{t('Журналдағы жазба', 'Message')}</th></tr></thead>
            <tbody>{a.events.map((e) => (
              <tr key={e.id}><td className="nowrap">{fmtDate(e.timestamp)}</td><td>{eventTypeLabel(lang, e.event_type)}</td><td>{e.username ?? '—'}</td>
                <td>{e.src_ip ?? '—'}</td><td>{e.host}</td><td className="msg">{e.message}</td></tr>
            ))}</tbody>
          </table>
        </div>
      </div>
    </section>
  )
}

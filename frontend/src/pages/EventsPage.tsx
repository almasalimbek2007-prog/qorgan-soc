import { useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { api } from '../api/client'
import { EVENT_TYPES, SEVERITIES, type Page, type SecurityEvent } from '../api/types'
import { SeverityBadge } from '../components/Badges'
import { Pagination } from '../components/Pagination'
import { Empty, ErrorBox, Loading } from '../components/States'
import { useApi } from '../hooks/useApi'
import { fmtDate, fromLocalInput, humanize, toLocalInput } from '../utils/format'

const LIMIT = 50
const FIELDS = ['q', 'host', 'username', 'src_ip', 'os_type', 'event_type', 'severity', 'date_from', 'date_to'] as const

export function EventsPage() {
  const [sp, setSp] = useSearchParams()
  const [draft, setDraft] = useState<Record<string, string>>(() => Object.fromEntries(FIELDS.map((f) => [f, sp.get(f) ?? ''])))
  const [selected, setSelected] = useState<SecurityEvent | null>(null)
  const offset = Number(sp.get('offset') ?? 0)
  const key = sp.toString()

  const { data, error, loading } = useApi(() => api.get<Page<SecurityEvent>>('/events', {
    ...Object.fromEntries(FIELDS.map((f) => [f, sp.getAll(f).length > 1 ? sp.getAll(f) : sp.get(f) ?? undefined])),
    limit: LIMIT, offset,
  }), [key])

  function apply(e?: React.FormEvent) {
    e?.preventDefault()
    const next = new URLSearchParams()
    for (const [k, v] of Object.entries(draft)) if (v) next.set(k, v)
    setSp(next)
  }

  async function openEvent(id: number) {
    setSelected(await api.get<SecurityEvent>(`/events/${id}`))
  }

  const set = (k: string) => (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>) => setDraft({ ...draft, [k]: e.target.value })

  return (
    <section>
      <div className="page-head"><h1>Оқиғалар <small>Security events · search & filter</small></h1></div>
      <form className="filters panel" onSubmit={apply}>
        <input placeholder="Іздеу / search text" value={draft.q} onChange={set('q')} maxLength={200} />
        <input placeholder="Host" value={draft.host} onChange={set('host')} />
        <input placeholder="Username" value={draft.username} onChange={set('username')} />
        <input placeholder="IP or CIDR (10.0.0.0/8)" value={draft.src_ip} onChange={set('src_ip')} />
        <select value={draft.os_type} onChange={set('os_type')} aria-label="OS">
          <option value="">All OS</option><option value="windows">Windows</option><option value="linux">Linux</option><option value="other">Other</option>
        </select>
        <select value={draft.event_type} onChange={set('event_type')} aria-label="Event type">
          <option value="">All types</option>{EVENT_TYPES.map((t) => <option key={t} value={t}>{humanize(t)}</option>)}
        </select>
        <select value={draft.severity} onChange={set('severity')} aria-label="Severity">
          <option value="">All severities</option>{SEVERITIES.map((s) => <option key={s} value={s}>{s}</option>)}
        </select>
        <label className="inline">From <input type="datetime-local" value={draft.date_from ? toLocalInput(new Date(draft.date_from)) : ''}
          onChange={(e) => setDraft({ ...draft, date_from: fromLocalInput(e.target.value) ?? '' })} /></label>
        <label className="inline">To <input type="datetime-local" value={draft.date_to ? toLocalInput(new Date(draft.date_to)) : ''}
          onChange={(e) => setDraft({ ...draft, date_to: fromLocalInput(e.target.value) ?? '' })} /></label>
        <div className="filter-actions">
          <button className="btn primary" type="submit">Іздеу / Search</button>
          <button className="btn" type="button" onClick={() => { setDraft(Object.fromEntries(FIELDS.map((f) => [f, '']))); setSp({}) }}>Тазалау</button>
        </div>
      </form>
      {error && <ErrorBox message={error} />}
      {loading && !data && <Loading />}
      {data && (data.items.length === 0 ? <Empty /> : (
        <div className="panel">
          <div className="table-wrap">
            <table className="table">
              <thead><tr><th>Time</th><th>Severity</th><th>Type</th><th>Host</th><th>User</th><th>Source IP</th><th>Message</th></tr></thead>
              <tbody>
                {data.items.map((e) => (
                  <tr key={e.id} className="clickable" onClick={() => openEvent(e.id)}>
                    <td className="nowrap">{fmtDate(e.timestamp)}</td>
                    <td><SeverityBadge severity={e.severity} /></td>
                    <td className="nowrap">{humanize(e.event_type)}</td>
                    <td>{e.host}<div className="muted small">{e.os_type} · {e.source}</div></td>
                    <td>{e.username ?? '—'}</td>
                    <td>{e.src_ip ? <Link to={`/investigate?ip=${e.src_ip}`} onClick={(ev) => ev.stopPropagation()}>{e.src_ip}</Link> : '—'}</td>
                    <td className="msg">{e.message}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <Pagination total={data.total} limit={LIMIT} offset={offset}
            onChange={(o) => { const n = new URLSearchParams(sp); n.set('offset', String(o)); setSp(n) }} />
        </div>
      ))}
      {selected && (
        <div className="modal" role="dialog" aria-modal="true" onClick={() => setSelected(null)}>
          <div className="modal-body" onClick={(e) => e.stopPropagation()}>
            <div className="page-head"><h2>Event #{selected.id}</h2><button className="btn" onClick={() => setSelected(null)}>✕</button></div>
            <p>{selected.message}</p>
            <pre className="raw">{JSON.stringify(selected.raw ?? {}, null, 2)}</pre>
          </div>
        </div>
      )}
    </section>
  )
}

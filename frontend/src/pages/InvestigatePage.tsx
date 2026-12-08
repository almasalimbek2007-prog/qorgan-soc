import { useState } from 'react'
import { Link, useNavigate, useSearchParams } from 'react-router-dom'
import { api } from '../api/client'
import type { IpInvestigation } from '../api/types'
import { useAuth } from '../auth/AuthContext'
import { SeverityBadge, StatusBadge } from '../components/Badges'
import { BarList } from '../components/BarList'
import { StatTile } from '../components/StatTile'
import { Empty, ErrorBox, Loading } from '../components/States'
import { TimelineChart } from '../components/TimelineChart'
import { useApi } from '../hooks/useApi'
import { fmtDate, humanize } from '../utils/format'

const IP_RE = /^(\d{1,3}(\.\d{1,3}){3}|[0-9a-fA-F:]+)$/

export function InvestigatePage() {
  const [sp, setSp] = useSearchParams()
  const ip = sp.get('ip') ?? ''
  const [input, setInput] = useState(ip)
  const [msg, setMsg] = useState<string | null>(null)
  const { can } = useAuth()
  const nav = useNavigate()
  const { data, error, loading, reload } = useApi(
    () => (ip ? api.get<IpInvestigation>(`/investigate/ip/${encodeURIComponent(ip)}`) : Promise.resolve(null)), [ip])

  async function addToWatchlist() {
    const reason = window.prompt('Себебі / Reason', 'Observed attacking SOC-monitored hosts')
    if (!reason) return
    try { await api.post('/watchlist', { network: ip, reason }); setMsg('Added to watchlist'); reload() } catch (e) { setMsg((e as Error).message) }
  }

  return (
    <section>
      <div className="page-head"><h1>IP мекенжайын тергеу <small>IP investigation</small></h1></div>
      <form className="panel filters-row" onSubmit={(e) => { e.preventDefault(); if (IP_RE.test(input.trim())) setSp({ ip: input.trim() }) }}>
        <input value={input} onChange={(e) => setInput(e.target.value)} placeholder="203.0.113.45" aria-label="IP address" maxLength={45} />
        <button className="btn primary" type="submit" disabled={!IP_RE.test(input.trim())}>Тексеру / Investigate</button>
      </form>
      {!ip && <Empty text="IP мекенжайын енгізіңіз немесе дашбордтан таңдаңыз." />}
      {error && <ErrorBox message={error} />}
      {loading && ip && !data && <Loading />}
      {msg && <div className="state">{msg}</div>}
      {data && (
        <>
          <div className="tiles">
            <StatTile label="Тәуекел / Risk score" value={<>{data.risk_score}<span className="muted">/100</span></>} hint={undefined}
              tone={data.risk_level} />
            <StatTile label="Деңгей / Level" value={<SeverityBadge severity={data.risk_level} />} hint={`IPv${data.version} · ${data.scope}`} />
            <StatTile label="Сәтсіз / Failures" value={data.login_failures} hint={`${data.login_successes} successful logins`} />
            <StatTile label="Оқиғалар / Events" value={data.total_events} hint={`${fmtDate(data.first_seen)} → ${fmtDate(data.last_seen)}`} />
          </div>
          <div className="panel">
            {data.watchlisted ? <p>⛨ <b>Қара тізімде / On watchlist:</b> {data.watchlist_reason}</p>
              : can('admin', 'analyst') && <button className="btn" onClick={addToWatchlist}>⛨ Қара тізімге қосу / Add to watchlist</button>}
            <p className="muted small">Сыртқы reputation сервистеріне сұрау жіберілмейді (деректер жергілікті қалады).</p>
          </div>
          <div className="grid-2">
            <div className="panel span-2"><h2>Белсенділік <small>Activity timeline (hourly)</small></h2>
              {data.timeline.length ? <TimelineChart data={data.timeline} /> : <Empty />}</div>
            <div className="panel"><h2>Нысана аккаунттар <small>Targeted users</small></h2>
              <BarList ariaLabel="Targeted users" items={data.targeted_users} onSelect={(u) => nav(`/events?src_ip=${ip}&username=${encodeURIComponent(u)}`)} /></div>
            <div className="panel"><h2>Хосттар <small>Hosts</small></h2>
              <BarList ariaLabel="Hosts" items={data.hosts} onSelect={(h) => nav(`/events?src_ip=${ip}&host=${encodeURIComponent(h)}`)} /></div>
            <div className="panel"><h2>Оқиға түрлері <small>Event types</small></h2>
              <BarList ariaLabel="Event types" items={data.event_types} label={humanize} /></div>
            <div className="panel"><h2>Алерттер <small>Alerts ({data.alerts.length})</small></h2>
              <ul className="plain">{data.alerts.map((a) => (
                <li key={a.id}><SeverityBadge severity={a.severity} /> <Link to={`/alerts/${a.id}`}>{a.title}</Link> <StatusBadge status={a.status} /></li>
              ))}</ul>{!data.alerts.length && <Empty />}</div>
          </div>
          <div className="panel"><h2>Соңғы оқиғалар <small>Recent events</small> <Link className="small" to={`/events?src_ip=${ip}`}>all →</Link></h2>
            <div className="table-wrap"><table className="table compact">
              <thead><tr><th>Time</th><th>Type</th><th>User</th><th>Host</th><th>Message</th></tr></thead>
              <tbody>{data.recent_events.map((e) => (
                <tr key={e.id}><td className="nowrap">{fmtDate(e.timestamp)}</td><td>{humanize(e.event_type)}</td><td>{e.username ?? '—'}</td><td>{e.host}</td><td className="msg">{e.message}</td></tr>
              ))}</tbody>
            </table></div>
          </div>
        </>
      )}
    </section>
  )
}

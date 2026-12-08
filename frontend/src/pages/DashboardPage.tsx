import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { api } from '../api/client'
import { SEVERITIES, type DashboardSummary, type Severity } from '../api/types'
import { SeverityBadge, StatusBadge } from '../components/Badges'
import { BarList } from '../components/BarList'
import { StatTile } from '../components/StatTile'
import { ErrorBox, Loading } from '../components/States'
import { TimelineChart } from '../components/TimelineChart'
import { useApi } from '../hooks/useApi'
import { fmtDate, fmtNum, humanize } from '../utils/format'

const RANGES = [{ h: 24, label: '24 сағ' }, { h: 72, label: '3 күн' }, { h: 168, label: '7 күн' }, { h: 720, label: '30 күн' }]

export function DashboardPage() {
  const [hours, setHours] = useState(72)
  const nav = useNavigate()
  const { data, error, loading, reload } = useApi(() => api.get<DashboardSummary>('/dashboard/summary', { hours }), [hours])

  return (
    <section>
      <div className="page-head">
        <h1>Басқару тақтасы <small>Dashboard</small></h1>
        <div className="filters-row">
          <div className="segmented" role="group" aria-label="Time range">
            {RANGES.map((r) => (
              <button key={r.h} className={hours === r.h ? 'on' : ''} onClick={() => setHours(r.h)}>{r.label}</button>
            ))}
          </div>
          <button className="btn" onClick={reload}>↻</button>
        </div>
      </div>
      {error && <ErrorBox message={error} />}
      {loading && !data && <Loading />}
      {data && (
        <>
          <div className="tiles">
            <StatTile label="Оқиғалар / Events" value={fmtNum(data.events_total)} hint={`last ${hours}h`} />
            <StatTile label="Сәтсіз кіру / Failed logins" value={fmtNum(data.login_failures)} hint={`${fmtNum(data.login_successes)} successful`} />
            <StatTile label="Ашық алерттер / Open alerts" value={fmtNum(data.open_alerts)}
              hint={`${data.open_alerts_by_severity.critical} critical · ${data.open_alerts_by_severity.high} high`}
              tone={data.open_alerts_by_severity.critical ? 'critical' : undefined} />
            <StatTile label="Ашық инциденттер / Incidents" value={fmtNum(data.open_incidents)} />
          </div>

          <div className="grid-2">
            <div className="panel span-2">
              <h2>Оқиғалар динамикасы <small>Events over time</small></h2>
              <TimelineChart data={data.timeline} daily={hours > 72} />
            </div>
            <div className="panel">
              <h2>Ашық алерттер деңгейі <small>Open alerts by severity</small></h2>
              <BarList ariaLabel="Open alerts by severity"
                items={SEVERITIES.map((s) => ({ key: s, count: data.open_alerts_by_severity[s] }))}
                colorFor={(k) => `var(--sev-${k})`} label={(k) => k[0].toUpperCase() + k.slice(1)}
                onSelect={(k) => nav(`/alerts?severity=${k}&status=new&status=acknowledged&status=in_progress`)} />
            </div>
            <div className="panel">
              <h2>Оқиғалар деңгейі <small>Events by severity</small></h2>
              <BarList ariaLabel="Events by severity"
                items={SEVERITIES.map((s) => ({ key: s, count: data.events_by_severity[s as Severity] }))}
                colorFor={(k) => `var(--sev-${k})`} label={(k) => k[0].toUpperCase() + k.slice(1)}
                onSelect={(k) => nav(`/events?severity=${k}`)} />
            </div>
            <div className="panel">
              <h2>Шабуылдаушы IP <small>Top failed-login sources</small></h2>
              <BarList ariaLabel="Top source IPs" items={data.top_source_ips} onSelect={(ip) => nav(`/investigate?ip=${ip}`)} />
            </div>
            <div className="panel">
              <h2>Нысана аккаунттар <small>Most targeted accounts</small></h2>
              <BarList ariaLabel="Top targeted users" items={data.top_targeted_users}
                onSelect={(u) => nav(`/events?username=${encodeURIComponent(u)}&event_type=login_failure`)} />
            </div>
            <div className="panel">
              <h2>Іске қосылған ережелер <small>Detection rules fired</small></h2>
              <BarList ariaLabel="Rules" items={data.top_rules} label={humanize} onSelect={(r) => nav(`/alerts?rule=${r}`)} />
            </div>
            <div className="panel">
              <h2>ОЖ бойынша <small>Events by OS</small></h2>
              <BarList ariaLabel="Events by OS" items={Object.entries(data.events_by_os).map(([key, count]) => ({ key, count }))}
                onSelect={(o) => nav(`/events?os_type=${o}`)} />
            </div>
            <div className="panel span-2">
              <h2>Соңғы алерттер <small>Latest alerts</small></h2>
              <div className="table-wrap">
                <table className="table">
                  <thead><tr><th>Severity</th><th>Alert</th><th>Source</th><th>Events</th><th>Last seen</th><th>Status</th></tr></thead>
                  <tbody>
                    {data.latest_alerts.map((a) => (
                      <tr key={a.id}>
                        <td><SeverityBadge severity={a.severity} /></td>
                        <td><Link to={`/alerts/${a.id}`}>{a.title}</Link></td>
                        <td>{a.src_ip ? <Link to={`/investigate?ip=${a.src_ip}`}>{a.src_ip}</Link> : a.host}</td>
                        <td>{a.event_count}</td>
                        <td>{fmtDate(a.last_seen)}</td>
                        <td><StatusBadge status={a.status} /></td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          </div>
        </>
      )}
    </section>
  )
}

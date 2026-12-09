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
import { alertTitle, osLabel, ruleName, sevLabel, useI18n } from '../i18n'
import { fmtDate, fmtNum } from '../utils/format'

const RANGES = [{ h: 24, kk: '24 сағ', en: '24h' }, { h: 72, kk: '3 күн', en: '3d' }, { h: 168, kk: '7 күн', en: '7d' }, { h: 720, kk: '30 күн', en: '30d' }]

export function DashboardPage() {
  const [hours, setHours] = useState(72)
  const nav = useNavigate()
  const { lang, t } = useI18n()
  const { data, error, loading, reload } = useApi(() => api.get<DashboardSummary>('/dashboard/summary', { hours }), [hours])

  return (
    <section>
      <div className="page-head">
        <h1>{t('Басты бет', 'Dashboard')} <small>{t('Соңғы кезеңдегі жалпы жағдай', 'Security overview')}</small></h1>
        <div className="filters-row">
          <div className="segmented" role="group" aria-label={t('Кезең', 'Time range')}>
            {RANGES.map((r) => (
              <button key={r.h} className={hours === r.h ? 'on' : ''} onClick={() => setHours(r.h)}>{t(r.kk, r.en)}</button>
            ))}
          </div>
          <button className="btn" onClick={reload} title={t('Жаңарту', 'Refresh')}>↻</button>
        </div>
      </div>
      {error && <ErrorBox message={error} />}
      {loading && !data && <Loading />}
      {data && (
        <>
          <div className="tiles">
            <StatTile label={t('Барлық оқиғалар', 'Events')} value={fmtNum(data.events_total)} hint={t(`соңғы ${hours} сағатта`, `last ${hours}h`)} />
            <StatTile label={t('Сәтсіз кірулер (қате құпиясөз)', 'Failed logins')} value={fmtNum(data.login_failures)} hint={t(`${fmtNum(data.login_successes)} сәтті кіру`, `${fmtNum(data.login_successes)} successful`)} />
            <StatTile label={t('Жабылмаған ескертулер', 'Open alerts')} value={fmtNum(data.open_alerts)}
              hint={`${data.open_alerts_by_severity.critical} ${sevLabel(lang, 'critical').toLowerCase()} · ${data.open_alerts_by_severity.high} ${sevLabel(lang, 'high').toLowerCase()}`}
              tone={data.open_alerts_by_severity.critical ? 'critical' : undefined} />
            <StatTile label={t('Ашық тергеу істері', 'Open incidents')} value={fmtNum(data.open_incidents)} />
          </div>

          <div className="grid-2">
            <div className="panel span-2">
              <h2>{t('Уақыт бойынша оқиғалар', 'Events over time')}</h2>
              <TimelineChart data={data.timeline} daily={hours > 72} />
            </div>
            <div className="panel">
              <h2>{t('Жабылмаған ескертулер — қауіп деңгейі', 'Open alerts by severity')}</h2>
              <BarList ariaLabel={t('Ескертулер деңгейі', 'Open alerts by severity')}
                items={SEVERITIES.map((s) => ({ key: s, count: data.open_alerts_by_severity[s] }))}
                colorFor={(k) => `var(--sev-${k})`} label={(k) => sevLabel(lang, k as Severity)}
                onSelect={(k) => nav(`/alerts?severity=${k}&status=new&status=acknowledged&status=in_progress`)} />
            </div>
            <div className="panel">
              <h2>{t('Оқиғалар — қауіп деңгейі', 'Events by severity')}</h2>
              <BarList ariaLabel={t('Оқиғалар деңгейі', 'Events by severity')}
                items={SEVERITIES.map((s) => ({ key: s, count: data.events_by_severity[s as Severity] }))}
                colorFor={(k) => `var(--sev-${k})`} label={(k) => sevLabel(lang, k as Severity)}
                onSelect={(k) => nav(`/events?severity=${k}`)} />
            </div>
            <div className="panel">
              <h2>{t('Ең көп қате кірген IP мекенжайлар', 'Top failed-login sources')}</h2>
              <BarList ariaLabel={t('Шабуыл көздері', 'Top source IPs')} items={data.top_source_ips} onSelect={(ip) => nav(`/investigate?ip=${ip}`)} />
            </div>
            <div className="panel">
              <h2>{t('Ең көп шабуыл жасалған аккаунттар', 'Most targeted accounts')}</h2>
              <BarList ariaLabel={t('Нысана аккаунттар', 'Top targeted users')} items={data.top_targeted_users}
                onSelect={(u) => nav(`/events?username=${encodeURIComponent(u)}&event_type=login_failure`)} />
            </div>
            <div className="panel">
              <h2>{t('Қауіп түрлері (қай ереже іске қосылды)', 'Detection rules fired')}</h2>
              <BarList ariaLabel={t('Ережелер', 'Rules')} items={data.top_rules} label={(r) => ruleName(lang, r)} onSelect={(r) => nav(`/alerts?rule=${r}`)} />
            </div>
            <div className="panel">
              <h2>{t('Операциялық жүйе бойынша', 'Events by OS')}</h2>
              <BarList ariaLabel={t('Операциялық жүйе', 'Events by OS')} label={(o) => osLabel(lang, o)} items={Object.entries(data.events_by_os).map(([key, count]) => ({ key, count }))}
                onSelect={(o) => nav(`/events?os_type=${o}`)} />
            </div>
            <div className="panel span-2">
              <h2>{t('Соңғы ескертулер', 'Latest alerts')}</h2>
              <div className="table-wrap">
                <table className="table">
                  <thead><tr><th>{t('Деңгей', 'Severity')}</th><th>{t('Ескерту', 'Alert')}</th><th>{t('Қайдан', 'Source')}</th><th>{t('Оқиға саны', 'Events')}</th><th>{t('Соңғы рет', 'Last seen')}</th><th>{t('Күйі', 'Status')}</th></tr></thead>
                  <tbody>
                    {data.latest_alerts.map((a) => (
                      <tr key={a.id}>
                        <td><SeverityBadge severity={a.severity} /></td>
                        <td><Link to={`/alerts/${a.id}`}>{alertTitle(lang, a)}</Link></td>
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

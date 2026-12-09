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
import { alertTitle, eventTypeLabel, useI18n } from '../i18n'
import { fmtDate } from '../utils/format'

const IP_RE = /^(\d{1,3}(\.\d{1,3}){3}|[0-9a-fA-F:]+)$/

const SCOPE: Record<string, [string, string]> = {
  public: ['интернеттегі сыртқы мекенжай', 'public'],
  private: ['ішкі желі мекенжайы', 'private'],
  loopback: ['осы компьютердің өзі', 'loopback'],
  'documentation (TEST-NET, simulates internet)': ['оқу/демо мекенжайы (интернетті имитациялайды)', 'documentation (TEST-NET, simulates internet)'],
}

export function InvestigatePage() {
  const [sp, setSp] = useSearchParams()
  const ip = sp.get('ip') ?? ''
  const [input, setInput] = useState(ip)
  const [msg, setMsg] = useState<string | null>(null)
  const { can } = useAuth()
  const nav = useNavigate()
  const { lang, t } = useI18n()
  const scope = (s: string) => (SCOPE[s] ? t(SCOPE[s][0], SCOPE[s][1]) : s)
  const { data, error, loading, reload } = useApi(
    () => (ip ? api.get<IpInvestigation>(`/investigate/ip/${encodeURIComponent(ip)}`) : Promise.resolve(null)), [ip])

  async function addToWatchlist() {
    const reason = window.prompt(t('Себебі', 'Reason'), t('Біздің серверлерге шабуыл жасады', 'Observed attacking SOC-monitored hosts'))
    if (!reason) return
    try { await api.post('/watchlist', { network: ip, reason }); setMsg(t('Қара тізімге қосылды', 'Added to watchlist')); reload() } catch (e) { setMsg((e as Error).message) }
  }

  return (
    <section>
      <div className="page-head"><h1>{t('IP мекенжайды тексеру', 'IP investigation')} <small>{t('Бұл мекенжай не істеді?', 'What did this address do?')}</small></h1></div>
      <form className="panel filters-row" onSubmit={(e) => { e.preventDefault(); if (IP_RE.test(input.trim())) setSp({ ip: input.trim() }) }}>
        <input value={input} onChange={(e) => setInput(e.target.value)} placeholder="203.0.113.45" aria-label={t('IP мекенжай', 'IP address')} maxLength={45} />
        <button className="btn primary" type="submit" disabled={!IP_RE.test(input.trim())}>{t('Тексеру', 'Investigate')}</button>
      </form>
      {!ip && <Empty text={t('IP мекенжайды жазыңыз немесе басты беттен таңдаңыз.', 'Enter an IP address or pick one from the dashboard.')} />}
      {error && <ErrorBox message={error} />}
      {loading && ip && !data && <Loading />}
      {msg && <div className="state">{msg}</div>}
      {data && (
        <>
          <div className="tiles">
            <StatTile label={t('Қауіп ұпайы', 'Risk score')} value={<>{data.risk_score}<span className="muted">/100</span></>} hint={undefined}
              tone={data.risk_level} />
            <StatTile label={t('Қауіп деңгейі', 'Level')} value={<SeverityBadge severity={data.risk_level} />} hint={`IPv${data.version} · ${scope(data.scope)}`} />
            <StatTile label={t('Сәтсіз кірулер', 'Failures')} value={data.login_failures} hint={t(`${data.login_successes} сәтті кіру`, `${data.login_successes} successful logins`)} />
            <StatTile label={t('Барлық оқиғалар', 'Events')} value={data.total_events} hint={`${fmtDate(data.first_seen)} → ${fmtDate(data.last_seen)}`} />
          </div>
          <div className="panel">
            {data.watchlisted ? <p>⛨ <b>{t('Қара тізімде тұр:', 'On watchlist:')}</b> {data.watchlist_reason}</p>
              : can('admin', 'analyst') && <button className="btn" onClick={addToWatchlist}>⛨ {t('Қара тізімге қосу', 'Add to watchlist')}</button>}
            <p className="muted small">{t('Мекенжай туралы сыртқы сайттардан ештеңе сұралмайды — деректер тек осы жүйеде қалады.', 'No external reputation services are queried; data stays local.')}</p>
          </div>
          <div className="grid-2">
            <div className="panel span-2"><h2>{t('Сағат бойынша белсенділік', 'Activity timeline (hourly)')}</h2>
              {data.timeline.length ? <TimelineChart data={data.timeline} /> : <Empty />}</div>
            <div className="panel"><h2>{t('Қай аккаунттарға кірмек болды', 'Targeted users')}</h2>
              <BarList ariaLabel={t('Аккаунттар', 'Targeted users')} items={data.targeted_users} onSelect={(u) => nav(`/events?src_ip=${ip}&username=${encodeURIComponent(u)}`)} /></div>
            <div className="panel"><h2>{t('Қай компьютерлерге', 'Hosts')}</h2>
              <BarList ariaLabel={t('Компьютерлер', 'Hosts')} items={data.hosts} onSelect={(h) => nav(`/events?src_ip=${ip}&host=${encodeURIComponent(h)}`)} /></div>
            <div className="panel"><h2>{t('Не істеді', 'Event types')}</h2>
              <BarList ariaLabel={t('Оқиға түрлері', 'Event types')} items={data.event_types} label={(x) => eventTypeLabel(lang, x)} /></div>
            <div className="panel"><h2>{t('Ескертулер', 'Alerts')} <small>({data.alerts.length})</small></h2>
              <ul className="plain">{data.alerts.map((a) => (
                <li key={a.id}><SeverityBadge severity={a.severity} /> <Link to={`/alerts/${a.id}`}>{alertTitle(lang, a)}</Link> <StatusBadge status={a.status} /></li>
              ))}</ul>{!data.alerts.length && <Empty />}</div>
          </div>
          <div className="panel"><h2>{t('Соңғы оқиғалар', 'Recent events')} <Link className="small" to={`/events?src_ip=${ip}`}>{t('барлығы', 'all')} →</Link></h2>
            <div className="table-wrap"><table className="table compact">
              <thead><tr><th>{t('Уақыт', 'Time')}</th><th>{t('Не болды', 'Type')}</th><th>{t('Аккаунт', 'User')}</th><th>{t('Компьютер', 'Host')}</th><th>{t('Журналдағы жазба', 'Message')}</th></tr></thead>
              <tbody>{data.recent_events.map((e) => (
                <tr key={e.id}><td className="nowrap">{fmtDate(e.timestamp)}</td><td>{eventTypeLabel(lang, e.event_type)}</td><td>{e.username ?? '—'}</td><td>{e.host}</td><td className="msg">{e.message}</td></tr>
              ))}</tbody>
            </table></div>
          </div>
        </>
      )}
    </section>
  )
}

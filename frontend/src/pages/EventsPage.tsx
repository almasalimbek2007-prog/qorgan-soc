import { useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { api } from '../api/client'
import { EVENT_TYPES, SEVERITIES, type Page, type SecurityEvent } from '../api/types'
import { SeverityBadge } from '../components/Badges'
import { Pagination } from '../components/Pagination'
import { Empty, ErrorBox, Loading } from '../components/States'
import { useApi } from '../hooks/useApi'
import { eventTypeLabel, osLabel, sevLabel, useI18n } from '../i18n'
import { fmtDate, fromLocalInput, toLocalInput } from '../utils/format'

const LIMIT = 50
const FIELDS = ['q', 'host', 'username', 'src_ip', 'os_type', 'event_type', 'severity', 'date_from', 'date_to'] as const

export function EventsPage() {
  const [sp, setSp] = useSearchParams()
  const { lang, t } = useI18n()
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
      <div className="page-head"><h1>{t('Оқиғалар журналы', 'Security events')} <small>{t('Компьютерлерден келген барлық жазбалар · іздеу және сүзу', 'search & filter')}</small></h1></div>
      <form className="filters panel" onSubmit={apply}>
        <input placeholder={t('Мәтін бойынша іздеу', 'Search text')} value={draft.q} onChange={set('q')} maxLength={200} />
        <input placeholder={t('Компьютер аты', 'Host')} value={draft.host} onChange={set('host')} />
        <input placeholder={t('Аккаунт', 'Username')} value={draft.username} onChange={set('username')} />
        <input placeholder={t('IP мекенжай немесе желі (10.0.0.0/8)', 'IP or CIDR (10.0.0.0/8)')} value={draft.src_ip} onChange={set('src_ip')} />
        <select value={draft.os_type} onChange={set('os_type')} aria-label={t('Операциялық жүйе', 'OS')}>
          <option value="">{t('Барлық ОЖ', 'All OS')}</option><option value="windows">Windows</option><option value="linux">Linux</option><option value="other">{osLabel(lang, 'other')}</option>
        </select>
        <select value={draft.event_type} onChange={set('event_type')} aria-label={t('Оқиға түрі', 'Event type')}>
          <option value="">{t('Барлық түрі', 'All types')}</option>{EVENT_TYPES.map((x) => <option key={x} value={x}>{eventTypeLabel(lang, x)}</option>)}
        </select>
        <select value={draft.severity} onChange={set('severity')} aria-label={t('Деңгей', 'Severity')}>
          <option value="">{t('Барлық деңгей', 'All severities')}</option>{SEVERITIES.map((s) => <option key={s} value={s}>{sevLabel(lang, s)}</option>)}
        </select>
        <label className="inline">{t('Бастап', 'From')} <input type="datetime-local" value={draft.date_from ? toLocalInput(new Date(draft.date_from)) : ''}
          onChange={(e) => setDraft({ ...draft, date_from: fromLocalInput(e.target.value) ?? '' })} /></label>
        <label className="inline">{t('Дейін', 'To')} <input type="datetime-local" value={draft.date_to ? toLocalInput(new Date(draft.date_to)) : ''}
          onChange={(e) => setDraft({ ...draft, date_to: fromLocalInput(e.target.value) ?? '' })} /></label>
        <div className="filter-actions">
          <button className="btn primary" type="submit">{t('Іздеу', 'Search')}</button>
          <button className="btn" type="button" onClick={() => { setDraft(Object.fromEntries(FIELDS.map((f) => [f, '']))); setSp({}) }}>{t('Тазалау', 'Clear')}</button>
        </div>
      </form>
      {error && <ErrorBox message={error} />}
      {loading && !data && <Loading />}
      {data && (data.items.length === 0 ? <Empty /> : (
        <div className="panel">
          <div className="table-wrap">
            <table className="table">
              <thead><tr><th>{t('Уақыт', 'Time')}</th><th>{t('Деңгей', 'Severity')}</th><th>{t('Не болды', 'Type')}</th><th>{t('Компьютер', 'Host')}</th><th>{t('Аккаунт', 'User')}</th><th>{t('IP мекенжай', 'Source IP')}</th><th>{t('Журналдағы жазба', 'Message')}</th></tr></thead>
              <tbody>
                {data.items.map((e) => (
                  <tr key={e.id} className="clickable" onClick={() => openEvent(e.id)}>
                    <td className="nowrap">{fmtDate(e.timestamp)}</td>
                    <td><SeverityBadge severity={e.severity} /></td>
                    <td className="nowrap">{eventTypeLabel(lang, e.event_type)}</td>
                    <td>{e.host}<div className="muted small">{osLabel(lang, e.os_type)} · {e.source}</div></td>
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
            <div className="page-head"><h2>{t('Оқиға', 'Event')} #{selected.id}</h2><button className="btn" onClick={() => setSelected(null)}>✕</button></div>
            <p>{selected.message}</p>
            <pre className="raw">{JSON.stringify(selected.raw ?? {}, null, 2)}</pre>
          </div>
        </div>
      )}
    </section>
  )
}

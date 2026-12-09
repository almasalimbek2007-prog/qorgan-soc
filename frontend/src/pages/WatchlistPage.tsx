import { useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../api/client'
import type { WatchlistEntry } from '../api/types'
import { useAuth } from '../auth/AuthContext'
import { Empty, ErrorBox, Loading } from '../components/States'
import { useApi } from '../hooks/useApi'
import { useI18n } from '../i18n'
import { fmtDate } from '../utils/format'

export function WatchlistPage() {
  const { can } = useAuth()
  const { t } = useI18n()
  const [form, setForm] = useState({ network: '', reason: '' })
  const [err, setErr] = useState<string | null>(null)
  const { data, error, loading, reload } = useApi(() => api.get<WatchlistEntry[]>('/watchlist'), [])

  async function add(e: React.FormEvent) {
    e.preventDefault()
    setErr(null)
    try { await api.post('/watchlist', form); setForm({ network: '', reason: '' }); reload() } catch (x) { setErr((x as Error).message) }
  }
  async function remove(id: number) {
    if (!window.confirm(t('Қара тізімнен өшіру керек пе?', 'Remove from watchlist?'))) return
    try { await api.del(`/watchlist/${id}`); reload() } catch (x) { setErr((x as Error).message) }
  }

  return (
    <section>
      <div className="page-head"><h1>{t('Қара тізім', 'Watchlist')} <small>{t('Белгілі қауіпті IP мекенжайлар', 'IP watchlist (threat intel)')}</small></h1></div>
      <p className="muted">{t('Осы тізімдегі мекенжайлардан біреу кіруге тырысса, жүйе бірден ескерту береді.', 'Any login attempt from these addresses raises a WATCHLIST_IP alert.')}</p>
      {can('admin', 'analyst') && (
        <form className="panel filters-row" onSubmit={add}>
          <input required placeholder={t('IP немесе желі, мысалы 198.51.100.0/24', 'IP or CIDR, e.g. 198.51.100.0/24')} value={form.network} onChange={(e) => setForm({ ...form, network: e.target.value })} maxLength={49} />
          <input required minLength={3} maxLength={255} placeholder={t('Себебі', 'Reason')} value={form.reason} onChange={(e) => setForm({ ...form, reason: e.target.value })} />
          <button className="btn primary" type="submit">{t('Қосу', 'Add')}</button>
        </form>
      )}
      {(err || error) && <ErrorBox message={(err ?? error)!} />}
      {loading && !data && <Loading />}
      {data && (data.length === 0 ? <Empty /> : (
        <div className="panel table-wrap"><table className="table">
          <thead><tr><th>{t('Мекенжай / желі', 'Network')}</th><th>{t('Себебі', 'Reason')}</th><th>{t('Қосылған уақыты', 'Added')}</th><th /></tr></thead>
          <tbody>{data.map((w) => (
            <tr key={w.id}>
              <td><Link to={`/investigate?ip=${w.network.split('/')[0]}`}>{w.network}</Link></td><td>{w.reason}</td><td>{fmtDate(w.created_at)}</td>
              <td>{can('admin', 'analyst') && <button className="btn ghost" onClick={() => remove(w.id)}>{t('Өшіру', 'Remove')}</button>}</td>
            </tr>
          ))}</tbody>
        </table></div>
      ))}
    </section>
  )
}

import { useState } from 'react'
import { api } from '../api/client'
import type { AuditEntry, Role, User } from '../api/types'
import { useAuth } from '../auth/AuthContext'
import { ErrorBox, Loading } from '../components/States'
import { DemoAttack } from '../components/DemoAttack'
import { TelegramSettings } from '../components/TelegramSettings'
import { useApi } from '../hooks/useApi'
import { fmtDate } from '../utils/format'

const ROLES: Role[] = ['admin', 'analyst', 'viewer']

export function AdminPage() {
  const { user: me } = useAuth()
  const users = useApi(() => api.get<User[]>('/users'), [])
  const audit = useApi(() => api.get<AuditEntry[]>('/audit', { limit: 100 }), [])
  const [form, setForm] = useState({ username: '', email: '', full_name: '', password: '', role: 'analyst' })
  const [err, setErr] = useState<string | null>(null)

  async function create(e: React.FormEvent) {
    e.preventDefault()
    setErr(null)
    try {
      await api.post('/users', { ...form, full_name: form.full_name || null })
      setForm({ username: '', email: '', full_name: '', password: '', role: 'analyst' })
      users.reload(); audit.reload()
    } catch (x) { setErr((x as Error).message) }
  }
  async function patch(id: number, body: Record<string, unknown>) {
    setErr(null)
    try { await api.patch(`/users/${id}`, body); users.reload(); audit.reload() } catch (x) { setErr((x as Error).message) }
  }
  const nameOf = (id: number | null) => users.data?.find((u) => u.id === id)?.username ?? (id ? `#${id}` : 'system')

  return (
    <section>
      <div className="page-head"><h1>Әкімшілік <small>Users & audit log</small></h1></div>
      <form className="panel filters" onSubmit={create} aria-label="Create user">
        <input required placeholder="username" minLength={3} maxLength={50} pattern="[a-zA-Z0-9_.\-]+" value={form.username} onChange={(e) => setForm({ ...form, username: e.target.value })} />
        <input required type="email" placeholder="email" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} />
        <input placeholder="Full name" maxLength={120} value={form.full_name} onChange={(e) => setForm({ ...form, full_name: e.target.value })} />
        <input required type="password" autoComplete="new-password" placeholder="Password (12+, Aa1!)" minLength={12} maxLength={128} value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} />
        <select value={form.role} onChange={(e) => setForm({ ...form, role: e.target.value })}>{ROLES.map((r) => <option key={r}>{r}</option>)}</select>
        <div className="filter-actions"><button className="btn primary" type="submit">Пайдаланушы қосу / Add user</button></div>
      </form>
      {err && <ErrorBox message={err} />}
      <DemoAttack />
      <TelegramSettings />
      <div className="panel">
        <h2>Пайдаланушылар <small>Users</small></h2>
        {users.loading && !users.data && <Loading />}
        {users.data && (
          <div className="table-wrap"><table className="table">
            <thead><tr><th>User</th><th>Email</th><th>Role</th><th>Active</th><th>Last login</th></tr></thead>
            <tbody>{users.data.map((u) => (
              <tr key={u.id}>
                <td>{u.username}<div className="muted small">{u.full_name}</div></td><td>{u.email}</td>
                <td><select value={u.role} disabled={u.id === me?.id} onChange={(e) => patch(u.id, { role: e.target.value })}>{ROLES.map((r) => <option key={r}>{r}</option>)}</select></td>
                <td><input type="checkbox" aria-label={`Active ${u.username}`} checked={u.is_active} disabled={u.id === me?.id} onChange={(e) => patch(u.id, { is_active: e.target.checked })} /></td>
                <td>{fmtDate(u.last_login_at)}</td>
              </tr>
            ))}</tbody>
          </table></div>
        )}
      </div>
      <div className="panel">
        <h2>Аудит журналы <small>Audit log (last 100)</small></h2>
        {audit.error && <ErrorBox message={audit.error} />}
        {audit.data && (
          <div className="table-wrap"><table className="table compact">
            <thead><tr><th>Time</th><th>User</th><th>Action</th><th>Target</th><th>Details</th></tr></thead>
            <tbody>{audit.data.map((a) => (
              <tr key={a.id}><td className="nowrap">{fmtDate(a.created_at)}</td><td>{nameOf(a.user_id)}</td><td>{a.action}</td><td>{a.target ?? ''}</td>
                <td className="msg">{a.details ? JSON.stringify(a.details) : ''}</td></tr>
            ))}</tbody>
          </table></div>
        )}
      </div>
    </section>
  )
}

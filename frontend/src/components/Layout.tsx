import { useState } from 'react'
import { NavLink, Outlet } from 'react-router-dom'
import { useAuth } from '../auth/AuthContext'

const NAV = [
  { to: '/', label: 'Басқару тақтасы', en: 'Dashboard', icon: '▦' },
  { to: '/alerts', label: 'Алерттер', en: 'Alerts', icon: '⚑' },
  { to: '/incidents', label: 'Инциденттер', en: 'Incidents', icon: '✚' },
  { to: '/events', label: 'Оқиғалар', en: 'Events', icon: '≡' },
  { to: '/investigate', label: 'IP тергеу', en: 'IP investigation', icon: '⌕' },
  { to: '/watchlist', label: 'Қара тізім', en: 'Watchlist', icon: '⛨' },
  { to: '/reports', label: 'Есептер', en: 'Reports', icon: '⎙' },
]

export function Layout() {
  const { user, logout, can } = useAuth()
  const [open, setOpen] = useState(false)
  const items = can('admin') ? [...NAV, { to: '/admin', label: 'Әкімшілік', en: 'Users & audit', icon: '⚙' }] : NAV

  return (
    <div className="app">
      <header className="topbar">
        <button className="menu-btn" aria-label="Toggle menu" aria-expanded={open} onClick={() => setOpen(!open)}>☰</button>
        <div className="brand"><img src="/shield.svg" alt="" width={22} height={22} /> QORǴAN <span>SOC</span></div>
        <div className="topbar-user">
          <span className="muted">{user?.username} · <b className={`role role-${user?.role}`}>{user?.role}</b></span>
          <button className="btn ghost" onClick={logout}>Шығу</button>
        </div>
      </header>
      <nav className={`sidebar ${open ? 'open' : ''}`} onClick={() => setOpen(false)}>
        {items.map((n) => (
          <NavLink key={n.to} to={n.to} end={n.to === '/'} className={({ isActive }) => (isActive ? 'active' : '')}>
            <span className="nav-icon" aria-hidden="true">{n.icon}</span>
            <span>{n.label}<small>{n.en}</small></span>
          </NavLink>
        ))}
      </nav>
      <main className="content"><Outlet /></main>
    </div>
  )
}

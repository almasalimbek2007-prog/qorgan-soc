import { useState } from 'react'
import { NavLink, Outlet } from 'react-router-dom'
import { useAuth } from '../auth/AuthContext'
import { roleLabel, useI18n } from '../i18n'
import { LangSwitch } from './LangSwitch'

const NAV = [
  { to: '/', kk: 'Басты бет', en: 'Dashboard', hint: ['Жалпы көрініс', 'Overview'], icon: '▦' },
  { to: '/alerts', kk: 'Ескертулер', en: 'Alerts', hint: ['Табылған қауіптер', 'Detected threats'], icon: '⚑' },
  { to: '/incidents', kk: 'Тергеу істері', en: 'Incidents', hint: ['Біріктірілген қауіптер', 'Cases'], icon: '✚' },
  { to: '/events', kk: 'Оқиғалар журналы', en: 'Events', hint: ['Барлық жазбалар', 'All log records'], icon: '≡' },
  { to: '/investigate', kk: 'IP тексеру', en: 'IP investigation', hint: ['Мекенжай туралы', 'Look up an address'], icon: '⌕' },
  { to: '/watchlist', kk: 'Қара тізім', en: 'Watchlist', hint: ['Қауіпті IP-лер', 'Known bad IPs'], icon: '⛨' },
  { to: '/reports', kk: 'Есептер', en: 'Reports', hint: ['Кезең бойынша қорытынды', 'Period summary'], icon: '⎙' },
]
const ADMIN = { to: '/admin', kk: 'Әкімшілік', en: 'Administration', hint: ['Баптаулар, пайдаланушылар', 'Settings & users'], icon: '⚙' }

export function Layout() {
  const { user, logout, can } = useAuth()
  const { lang, t } = useI18n()
  const [open, setOpen] = useState(false)
  const items = can('admin') ? [...NAV, ADMIN] : NAV

  return (
    <div className="app">
      <header className="topbar">
        <button className="menu-btn" aria-label={t('Мәзір', 'Toggle menu')} aria-expanded={open} onClick={() => setOpen(!open)}>☰</button>
        <div className="brand"><img src="/shield.svg" alt="" width={22} height={22} /> QORǴAN <span>SOC</span></div>
        <div className="topbar-user">
          <LangSwitch />
          <span className="muted">{user?.username} · <b className={`role role-${user?.role}`}>{roleLabel(lang, user?.role ?? '')}</b></span>
          <button className="btn ghost" onClick={logout}>{t('Шығу', 'Sign out')}</button>
        </div>
      </header>
      <nav className={`sidebar ${open ? 'open' : ''}`} onClick={() => setOpen(false)}>
        {items.map((n) => (
          <NavLink key={n.to} to={n.to} end={n.to === '/'} className={({ isActive }) => (isActive ? 'active' : '')}>
            <span className="nav-icon" aria-hidden="true">{n.icon}</span>
            <span>{t(n.kk, n.en)}<small>{t(n.hint[0], n.hint[1])}</small></span>
          </NavLink>
        ))}
      </nav>
      <main className="content"><Outlet /></main>
    </div>
  )
}

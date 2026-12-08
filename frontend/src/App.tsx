import { Navigate, Route, Routes } from 'react-router-dom'
import { useAuth } from './auth/AuthContext'
import { Layout } from './components/Layout'
import { Loading } from './components/States'
import { AdminPage } from './pages/AdminPage'
import { AlertDetailPage } from './pages/AlertDetailPage'
import { AlertsPage } from './pages/AlertsPage'
import { DashboardPage } from './pages/DashboardPage'
import { EventsPage } from './pages/EventsPage'
import { IncidentDetailPage } from './pages/IncidentDetailPage'
import { IncidentsPage } from './pages/IncidentsPage'
import { InvestigatePage } from './pages/InvestigatePage'
import { LoginPage } from './pages/LoginPage'
import { ReportsPage } from './pages/ReportsPage'
import { WatchlistPage } from './pages/WatchlistPage'

function Protected() {
  const { user, ready } = useAuth()
  if (!ready) return <Loading />
  return user ? <Layout /> : <Navigate to="/login" replace />
}

function AdminOnly() {
  const { can } = useAuth()
  return can('admin') ? <AdminPage /> : <Navigate to="/" replace />
}

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route element={<Protected />}>
        <Route index element={<DashboardPage />} />
        <Route path="alerts" element={<AlertsPage />} />
        <Route path="alerts/:id" element={<AlertDetailPage />} />
        <Route path="incidents" element={<IncidentsPage />} />
        <Route path="incidents/:id" element={<IncidentDetailPage />} />
        <Route path="events" element={<EventsPage />} />
        <Route path="investigate" element={<InvestigatePage />} />
        <Route path="watchlist" element={<WatchlistPage />} />
        <Route path="reports" element={<ReportsPage />} />
        <Route path="admin" element={<AdminOnly />} />
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  )
}

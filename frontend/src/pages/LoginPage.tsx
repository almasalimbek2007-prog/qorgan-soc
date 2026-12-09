import { useState, type FormEvent } from 'react'
import { Navigate } from 'react-router-dom'
import { useAuth } from '../auth/AuthContext'
import { LangSwitch } from '../components/LangSwitch'
import { useI18n } from '../i18n'

export function LoginPage() {
  const { user, login } = useAuth()
  const { t } = useI18n()
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  if (user) return <Navigate to="/" replace />

  async function submit(e: FormEvent) {
    e.preventDefault()
    setBusy(true)
    setError(null)
    try {
      await login(username.trim(), password)
    } catch (err) {
      setError((err as Error).message)
      setPassword('')
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="login-wrap">
      <form className="login-card" onSubmit={submit} aria-label={t('Кіру формасы', 'Login form')}>
        <div className="login-lang"><LangSwitch /></div>
        <div className="brand big"><img src="/shield.svg" alt="" width={36} height={36} /> QORǴAN <span>SOC</span></div>
        <p className="muted">{t('Киберқауіпсіздікті бақылау орталығы', 'Security Operations Center')}</p>
        <label>{t('Пайдаланушы аты', 'Username')}
          <input autoComplete="username" value={username} onChange={(e) => setUsername(e.target.value)} required minLength={3} maxLength={50} />
        </label>
        <label>{t('Құпиясөз', 'Password')}
          <input type="password" autoComplete="current-password" value={password} onChange={(e) => setPassword(e.target.value)} required maxLength={128} />
        </label>
        {error && <div className="state error" role="alert">{error}</div>}
        <button className="btn primary" type="submit" disabled={busy}>{busy ? '…' : t('Кіру', 'Sign in')}</button>
        <p className="muted small">{t('Оқу мақсатындағы жүйе. Барлық әрекеттер журналға жазылады.', 'Educational system. All actions are audited.')}</p>
      </form>
    </div>
  )
}

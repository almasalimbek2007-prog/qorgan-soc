import { api } from '../api/client'
import { useAuth } from '../auth/AuthContext'
import { useI18n, type Lang } from '../i18n'

/** UI language toggle. When an admin switches, Telegram notifications switch to the same language. */
export function LangSwitch() {
  const { lang, setLang } = useI18n()
  const { user } = useAuth()
  function choose(l: Lang) {
    if (l === lang) return
    setLang(l)
    if (user?.role === 'admin') {
      api.put('/notifications/telegram/language', { language: l }).catch(() => { /* UI still switches */ })
    }
  }
  return (
    <div className="segmented lang-switch" role="group" aria-label="Тіл / Language">
      <button className={lang === 'kk' ? 'on' : ''} aria-pressed={lang === 'kk'} onClick={() => choose('kk')}>ҚАЗ</button>
      <button className={lang === 'en' ? 'on' : ''} aria-pressed={lang === 'en'} onClick={() => choose('en')}>ENG</button>
    </div>
  )
}

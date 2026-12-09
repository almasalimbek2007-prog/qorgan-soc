import { useEffect, useState } from 'react'
import { api } from '../api/client'
import { SEVERITIES, type Severity } from '../api/types'
import { sevLabel, useI18n } from '../i18n'
import { ErrorBox } from './States'

interface Settings { token_configured: boolean; enabled: boolean; chat_id: string | null; min_severity: Severity; language: 'kk' | 'en'; public_url: string }
interface Chat { chat_id: string; title: string; type: string }

export function TelegramSettings() {
  const { lang, t } = useI18n()
  const [s, setS] = useState<Settings | null>(null)
  const [chats, setChats] = useState<Chat[] | null>(null)
  const [msg, setMsg] = useState<string | null>(null)
  const [err, setErr] = useState<string | null>(null)

  // Refetch when the UI language changes: an admin's switch also changes the Telegram language.
  useEffect(() => { api.get<Settings>('/notifications/telegram').then(setS).catch((e) => setErr(e.message)) }, [lang])

  async function run(fn: () => Promise<unknown>, ok?: string) {
    setErr(null); setMsg(null)
    try { await fn(); if (ok) setMsg(ok) } catch (e) { setErr((e as Error).message) }
  }
  const save = (patch: Partial<Settings>) => run(async () => {
    const next = { ...s!, ...patch }
    setS(await api.put<Settings>('/notifications/telegram', { enabled: next.enabled, chat_id: next.chat_id || null, min_severity: next.min_severity }))
  }, t('Сақталды ✅', 'Saved ✅'))

  if (!s) return err ? <ErrorBox message={err} /> : null
  return (
    <div className="panel form-col">
      <h2>{t('Telegram-ға хабарлау', 'Telegram notifications')}</h2>
      {!s.token_configured ? (
        <div className="state">
          {t('Бот әлі қосылмаған. Telegram-да @BotFather арқылы бот жасап, оның токенін хостинг баптауларына (Render → Environment) мына атпен қосыңыз:',
            'No bot token configured. Create a bot with @BotFather and add its token in hosting settings (Render → Environment) as')} <code>TELEGRAM_BOT_TOKEN</code>
        </div>
      ) : (
        <>
          <ol className="muted small" style={{ margin: 0, paddingLeft: '1.2rem' }}>
            <li>{t('Telegram-да ботқа /start жазыңыз (немесе ботты топқа қосыңыз).', 'Send /start to the bot in Telegram (or add it to a group).')}</li>
            <li>{t('«Чатты табу» басып, өз чатыңызды таңдаңыз.', 'Click “Find chats” and pick your chat.')}</li>
            <li>{t('Қай деңгейден бастап хабарлау керек екенін таңдап, «Қосу» басыңыз, сосын «Тест» жіберіңіз.', 'Choose the minimum severity, click “Enable”, then “Send test”.')}</li>
          </ol>
          <div className="filters-row">
            <button className="btn" onClick={() => run(async () => setChats(await api.get<Chat[]>('/notifications/telegram/chats')))}>⌕ {t('Чатты табу', 'Find chats')}</button>
            {chats && chats.length === 0 && <span className="muted">{t('Чат табылмады — ботқа /start жазыңыз', 'No chats found — send /start to the bot')}</span>}
            {chats?.map((c) => (
              <button key={c.chat_id} className={`chip ${s.chat_id === c.chat_id ? 'on' : ''}`}
                onClick={() => setS({ ...s, chat_id: c.chat_id })}>{c.title} ({c.type})</button>
            ))}
          </div>
          <label>{t('Чат нөмірі (Chat ID)', 'Chat ID')}<input value={s.chat_id ?? ''} onChange={(e) => setS({ ...s, chat_id: e.target.value })} placeholder="-1001234567890" maxLength={33} /></label>
          <label>{t('Қай деңгейден бастап хабарлау', 'Minimum severity')}
            <select value={s.min_severity} onChange={(e) => setS({ ...s, min_severity: e.target.value as Severity })}>
              {SEVERITIES.map((x) => <option key={x} value={x}>{t(`${sevLabel(lang, x)} және одан жоғары`, `${sevLabel(lang, x)} and above`)}</option>)}
            </select>
          </label>
          <div className="filters-row">
            <button className="btn primary" onClick={() => save({ enabled: true })}>{s.enabled ? t('Сақтау', 'Save') : t('Қосу', 'Enable')}</button>
            {s.enabled && <button className="btn" onClick={() => save({ enabled: false })}>{t('Өшіру', 'Disable')}</button>}
            <button className="btn" disabled={!s.enabled} onClick={() => run(() => api.post('/notifications/telegram/test'), t('Тест хабарлама жіберілді ✅', 'Test message sent ✅'))}>{t('Тест жіберу', 'Send test')}</button>
            <span className="muted small">{t('Хабарлама тілі', 'Message language')}: <b>{s.language === 'en' ? 'English' : 'Қазақша'}</b> {t('(сайттың тілімен бірге ауысады)', '(follows the site language)')} · {t('Күйі', 'Status')}: {s.enabled ? `${t('қосулы', 'on')} → ${s.chat_id}` : t('өшірулі', 'off')}</span>
          </div>
        </>
      )}
      {msg && <div className="state">{msg}</div>}
      {err && <ErrorBox message={err} />}
    </div>
  )
}

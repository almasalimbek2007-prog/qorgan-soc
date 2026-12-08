import { useEffect, useState } from 'react'
import { api } from '../api/client'
import { SEVERITIES, type Severity } from '../api/types'
import { ErrorBox } from './States'

interface Settings { token_configured: boolean; enabled: boolean; chat_id: string | null; min_severity: Severity; public_url: string }
interface Chat { chat_id: string; title: string; type: string }

export function TelegramSettings() {
  const [s, setS] = useState<Settings | null>(null)
  const [chats, setChats] = useState<Chat[] | null>(null)
  const [msg, setMsg] = useState<string | null>(null)
  const [err, setErr] = useState<string | null>(null)

  useEffect(() => { api.get<Settings>('/notifications/telegram').then(setS).catch((e) => setErr(e.message)) }, [])

  async function run(fn: () => Promise<unknown>, ok?: string) {
    setErr(null); setMsg(null)
    try { await fn(); if (ok) setMsg(ok) } catch (e) { setErr((e as Error).message) }
  }
  const save = (patch: Partial<Settings>) => run(async () => {
    const next = { ...s!, ...patch }
    setS(await api.put<Settings>('/notifications/telegram', { enabled: next.enabled, chat_id: next.chat_id || null, min_severity: next.min_severity }))
  }, 'Сақталды / Saved')

  if (!s) return err ? <ErrorBox message={err} /> : null
  return (
    <div className="panel form-col">
      <h2>Telegram ескертулері <small>Alert notifications</small></h2>
      {!s.token_configured ? (
        <div className="state">
          Серверде <code>TELEGRAM_BOT_TOKEN</code> орнатылмаған. @BotFather арқылы бот жасап, токенді
          хостинг баптауларына (Render → Environment) қосыңыз.
        </div>
      ) : (
        <>
          <ol className="muted small" style={{ margin: 0, paddingLeft: '1.2rem' }}>
            <li>Telegram-да ботқа <b>/start</b> жазыңыз (немесе ботты топқа қосыңыз).</li>
            <li>«Чаттарды табу» басып, чатты таңдаңыз.</li>
            <li>Деңгейді таңдап, «Қосу» басыңыз, сосын «Тест» жіберіңіз.</li>
          </ol>
          <div className="filters-row">
            <button className="btn" onClick={() => run(async () => setChats(await api.get<Chat[]>('/notifications/telegram/chats')))}>⌕ Чаттарды табу / Find chats</button>
            {chats && chats.length === 0 && <span className="muted">Чат табылмады — ботқа /start жазыңыз</span>}
            {chats?.map((c) => (
              <button key={c.chat_id} className={`chip ${s.chat_id === c.chat_id ? 'on' : ''}`}
                onClick={() => setS({ ...s, chat_id: c.chat_id })}>{c.title} ({c.type})</button>
            ))}
          </div>
          <label>Chat ID<input value={s.chat_id ?? ''} onChange={(e) => setS({ ...s, chat_id: e.target.value })} placeholder="-1001234567890" maxLength={33} /></label>
          <label>Ең төменгі деңгей / Minimum severity
            <select value={s.min_severity} onChange={(e) => setS({ ...s, min_severity: e.target.value as Severity })}>
              {SEVERITIES.map((x) => <option key={x} value={x}>{x} және жоғары</option>)}
            </select>
          </label>
          <div className="filters-row">
            <button className="btn primary" onClick={() => save({ enabled: true })}>{s.enabled ? 'Сақтау / Save' : 'Қосу / Enable'}</button>
            {s.enabled && <button className="btn" onClick={() => save({ enabled: false })}>Өшіру / Disable</button>}
            <button className="btn" disabled={!s.enabled} onClick={() => run(() => api.post('/notifications/telegram/test'), 'Тест хабарлама жіберілді ✅')}>Тест / Send test</button>
            <span className="muted small">Күйі: {s.enabled ? `қосулы → ${s.chat_id}` : 'өшірулі'}</span>
          </div>
        </>
      )}
      {msg && <div className="state">{msg}</div>}
      {err && <ErrorBox message={err} />}
    </div>
  )
}

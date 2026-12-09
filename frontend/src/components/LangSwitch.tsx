import { useI18n } from '../i18n'

export function LangSwitch() {
  const { lang, setLang } = useI18n()
  return (
    <div className="segmented lang-switch" role="group" aria-label="Тіл / Language">
      <button className={lang === 'kk' ? 'on' : ''} aria-pressed={lang === 'kk'} onClick={() => setLang('kk')}>ҚАЗ</button>
      <button className={lang === 'en' ? 'on' : ''} aria-pressed={lang === 'en'} onClick={() => setLang('en')}>ENG</button>
    </div>
  )
}

import type { Severity } from '../api/types'
import { sevLabel, statusLabel, useI18n } from '../i18n'

const SEV_ICON: Record<Severity, string> = { critical: '⬤', high: '▲', medium: '◆', low: '●' }

/** Severity is never color-alone: icon shape + text label + color. */
export function SeverityBadge({ severity }: { severity: Severity }) {
  const { lang, t } = useI18n()
  return (
    <span className={`badge sev-${severity}`} title={`${t('Қауіп деңгейі', 'Severity')}: ${sevLabel(lang, severity)}`}>
      <span aria-hidden="true" className="badge-icon">{SEV_ICON[severity]}</span>
      {sevLabel(lang, severity)}
    </span>
  )
}

export function StatusBadge({ status }: { status: string }) {
  const { lang } = useI18n()
  return <span className={`badge status status-${status}`}>{statusLabel(lang, status)}</span>
}

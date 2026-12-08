import type { Severity } from '../api/types'
import { humanize } from '../utils/format'

const SEV_ICON: Record<Severity, string> = { critical: '⬤', high: '▲', medium: '◆', low: '●' }

/** Severity is never color-alone: icon shape + text label + color. */
export function SeverityBadge({ severity }: { severity: Severity }) {
  return (
    <span className={`badge sev-${severity}`} title={`Severity: ${severity}`}>
      <span aria-hidden="true" className="badge-icon">{SEV_ICON[severity]}</span>
      {severity}
    </span>
  )
}

export function StatusBadge({ status }: { status: string }) {
  return <span className={`badge status status-${status}`}>{humanize(status)}</span>
}

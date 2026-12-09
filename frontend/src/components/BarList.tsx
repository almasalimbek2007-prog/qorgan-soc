import type { CountItem } from '../api/types'
import { useI18n } from '../i18n'

interface Props {
  items: CountItem[]
  onSelect?: (key: string) => void
  colorFor?: (key: string) => string
  label?: (key: string) => string
  ariaLabel: string
}

/** Horizontal bar list: one series, value printed beside each bar, hover tooltip, optional click-through. */
export function BarList({ items, onSelect, colorFor, label = (k) => k, ariaLabel }: Props) {
  const { t } = useI18n()
  const max = Math.max(1, ...items.map((i) => i.count))
  if (!items.length) return <div className="state muted">{t('Деректер жоқ', 'No data')}</div>
  return (
    <ul className="barlist" aria-label={ariaLabel}>
      {items.map((it) => {
        const content = (
          <>
            <span className="barlist-label">{label(it.key)}</span>
            <span className="barlist-track">
              <span className="barlist-bar" style={{ width: `${(it.count / max) * 100}%`, background: colorFor?.(it.key) }} />
            </span>
            <span className="barlist-value">{it.count.toLocaleString()}</span>
          </>
        )
        return (
          <li key={it.key} title={`${label(it.key)}: ${it.count.toLocaleString()}`}>
            {onSelect ? <button className="barlist-row" onClick={() => onSelect(it.key)}>{content}</button>
              : <div className="barlist-row">{content}</div>}
          </li>
        )
      })}
    </ul>
  )
}

import { useI18n } from '../i18n'

interface Props { total: number; limit: number; offset: number; onChange: (offset: number) => void }

export function Pagination({ total, limit, offset, onChange }: Props) {
  const { t } = useI18n()
  const page = Math.floor(offset / limit) + 1
  const pages = Math.max(1, Math.ceil(total / limit))
  return (
    <div className="pagination">
      <span className="muted">{t(`Барлығы ${total.toLocaleString()} · ${page}/${pages} бет`, `${total.toLocaleString()} results · page ${page}/${pages}`)}</span>
      <button className="btn" disabled={offset === 0} onClick={() => onChange(Math.max(0, offset - limit))}>‹ {t('Алдыңғы', 'Prev')}</button>
      <button className="btn" disabled={offset + limit >= total} onClick={() => onChange(offset + limit)}>{t('Келесі', 'Next')} ›</button>
    </div>
  )
}

interface Props { total: number; limit: number; offset: number; onChange: (offset: number) => void }

export function Pagination({ total, limit, offset, onChange }: Props) {
  const page = Math.floor(offset / limit) + 1
  const pages = Math.max(1, Math.ceil(total / limit))
  return (
    <div className="pagination">
      <span className="muted">{total.toLocaleString()} results · page {page}/{pages}</span>
      <button className="btn" disabled={offset === 0} onClick={() => onChange(Math.max(0, offset - limit))}>‹ Prev</button>
      <button className="btn" disabled={offset + limit >= total} onClick={() => onChange(offset + limit)}>Next ›</button>
    </div>
  )
}

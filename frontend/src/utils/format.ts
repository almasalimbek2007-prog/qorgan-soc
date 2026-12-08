export function fmtDate(iso: string | null | undefined): string {
  if (!iso) return '—'
  const d = new Date(iso)
  return d.toLocaleString('en-GB', { year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', second: '2-digit' })
}

export function fmtShortTime(iso: string, withDay = false): string {
  const d = new Date(iso)
  const t = d.toLocaleTimeString('en-GB', { hour: '2-digit', minute: '2-digit' })
  return withDay ? `${d.toLocaleDateString('en-GB', { day: '2-digit', month: 'short' })} ${t}` : t
}

export const humanize = (s: string) => s.replace(/_/g, ' ')

export const fmtNum = (n: number) => n.toLocaleString('en-US')

/** datetime-local input value <-> ISO */
export function toLocalInput(d: Date): string {
  const off = d.getTimezoneOffset() * 60000
  return new Date(d.getTime() - off).toISOString().slice(0, 16)
}
export const fromLocalInput = (v: string) => (v ? new Date(v).toISOString() : undefined)

import { useEffect, useRef, useState } from 'react'
import type { TimeBucket } from '../api/types'
import { useI18n } from '../i18n'
import { fmtShortTime } from '../utils/format'

const SERIES_DEF = [
  { key: 'count' as const, kk: 'Барлық оқиғалар', en: 'All events', color: 'var(--series-1)' },
  { key: 'failures' as const, kk: 'Сәтсіз кірулер', en: 'Failed logins', color: 'var(--series-2)' },
]

const H = 220
const PAD = { top: 12, right: 16, bottom: 26, left: 40 }

function niceMax(v: number): number {
  if (v <= 4) return 4
  const pow = 10 ** Math.floor(Math.log10(v))
  for (const m of [1, 2, 2.5, 5, 10]) if (m * pow >= v) return m * pow
  return 10 * pow
}

/** Two-series line chart (same unit: event counts) with crosshair tooltip and a table view. */
export function TimelineChart({ data, daily = false }: { data: TimeBucket[]; daily?: boolean }) {
  const { t } = useI18n()
  const SERIES = SERIES_DEF.map((s) => ({ ...s, name: t(s.kk, s.en) }))
  const ref = useRef<HTMLDivElement>(null)
  const [width, setWidth] = useState(600)
  const [hover, setHover] = useState<number | null>(null)

  useEffect(() => {
    const el = ref.current
    if (!el) return
    const ro = new ResizeObserver(([e]) => setWidth(Math.max(280, e.contentRect.width)))
    ro.observe(el)
    return () => ro.disconnect()
  }, [])

  const n = data.length
  const yMax = niceMax(Math.max(0, ...data.map((d) => d.count)))
  const iw = width - PAD.left - PAD.right
  const ih = H - PAD.top - PAD.bottom
  const x = (i: number) => PAD.left + (n <= 1 ? iw / 2 : (i / (n - 1)) * iw)
  const y = (v: number) => PAD.top + ih - (v / yMax) * ih
  const path = (k: 'count' | 'failures') => data.map((d, i) => `${i ? 'L' : 'M'}${x(i).toFixed(1)},${y(d[k]).toFixed(1)}`).join('')
  const ticks = [0, 0.25, 0.5, 0.75, 1].map((f) => Math.round(yMax * f))
  const labelEvery = Math.max(1, Math.ceil(n / Math.max(2, Math.floor(iw / 70))))
  const fmt = (iso: string) => (daily ? new Date(iso).toLocaleDateString('en-GB', { day: '2-digit', month: 'short' }) : fmtShortTime(iso))

  function onMove(e: React.MouseEvent<SVGRectElement>) {
    if (!n) return
    const rect = (e.target as SVGRectElement).getBoundingClientRect()
    const px = e.clientX - rect.left
    setHover(Math.max(0, Math.min(n - 1, Math.round((px / rect.width) * (n - 1)))))
  }

  const h = hover !== null ? data[hover] : null

  return (
    <div className="chart" ref={ref}>
      <div className="legend" aria-hidden="true">
        {SERIES.map((s) => (
          <span key={s.key}><i style={{ background: s.color }} />{s.name}</span>
        ))}
      </div>
      <div className="chart-plot">
        <svg width={width} height={H} role="img" aria-label={t('Уақыт бойынша оқиғалар', 'Events over time: all events and failed logins')}>
          {ticks.map((t) => (
            <g key={t}>
              <line x1={PAD.left} x2={width - PAD.right} y1={y(t)} y2={y(t)} className="grid" />
              <text x={PAD.left - 6} y={y(t) + 4} className="axis" textAnchor="end">{t}</text>
            </g>
          ))}
          {data.map((d, i) => (i % labelEvery === 0 ? (
            <text key={d.bucket} x={x(i)} y={H - 6} className="axis" textAnchor="middle">{fmt(d.bucket)}</text>
          ) : null))}
          {SERIES.map((s) => (
            <path key={s.key} d={path(s.key)} fill="none" stroke={s.color} strokeWidth={2} strokeLinejoin="round" strokeLinecap="round" />
          ))}
          {n < 3 && data.map((d, i) => SERIES.map((s) => (
            <circle key={`${s.key}-${i}`} cx={x(i)} cy={y(d[s.key])} r={4.5} fill={s.color} stroke="var(--surface-1)" strokeWidth={2} />
          )))}
          {hover !== null && h && (
            <g>
              <line x1={x(hover)} x2={x(hover)} y1={PAD.top} y2={PAD.top + ih} className="crosshair" />
              {SERIES.map((s) => (
                <circle key={s.key} cx={x(hover)} cy={y(h[s.key])} r={4.5} fill={s.color} stroke="var(--surface-1)" strokeWidth={2} />
              ))}
            </g>
          )}
          <rect x={PAD.left} y={PAD.top} width={iw} height={ih} fill="transparent"
            onMouseMove={onMove} onMouseLeave={() => setHover(null)} />
        </svg>
        {h && hover !== null && (
          <div className="tooltip" style={{ left: Math.min(x(hover) + 12, width - 170), top: PAD.top }}>
            <div className="tooltip-title">{daily ? fmt(h.bucket) : fmtShortTime(h.bucket, true)}</div>
            {SERIES.map((s) => (
              <div key={s.key} className="tooltip-row"><i style={{ background: s.color }} />{s.name}<b>{h[s.key]}</b></div>
            ))}
          </div>
        )}
      </div>
      <details className="table-view">
        <summary>{t('Кесте түрінде көрсету', 'Show as table')}</summary>
        <table className="table compact">
          <thead><tr><th>{t('Уақыт', 'Time')}</th><th>{SERIES[0].name}</th><th>{SERIES[1].name}</th></tr></thead>
          <tbody>{data.filter((d) => d.count).map((d) => (
            <tr key={d.bucket}><td>{fmtShortTime(d.bucket, true)}</td><td>{d.count}</td><td>{d.failures}</td></tr>
          ))}</tbody>
        </table>
      </details>
    </div>
  )
}

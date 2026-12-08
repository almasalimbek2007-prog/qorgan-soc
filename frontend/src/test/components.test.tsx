import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { AuthProvider } from '../auth/AuthContext'
import { SeverityBadge } from '../components/Badges'
import { BarList } from '../components/BarList'
import { TimelineChart } from '../components/TimelineChart'
import { LoginPage } from '../pages/LoginPage'

class RO { observe() {} disconnect() {} }
;(globalThis as unknown as { ResizeObserver: typeof RO }).ResizeObserver = RO

afterEach(() => { vi.restoreAllMocks(); sessionStorage.clear() })

describe('SeverityBadge', () => {
  it('shows a text label, not color alone', () => {
    render(<SeverityBadge severity="critical" />)
    expect(screen.getByText('critical')).toHaveClass('sev-critical')
  })
})

describe('BarList', () => {
  it('renders values and calls onSelect', async () => {
    const onSelect = vi.fn()
    render(<BarList ariaLabel="ips" items={[{ key: '203.0.113.5', count: 40 }, { key: '10.0.0.1', count: 4 }]} onSelect={onSelect} />)
    expect(screen.getByText('40')).toBeInTheDocument()
    await userEvent.click(screen.getByText('203.0.113.5'))
    expect(onSelect).toHaveBeenCalledWith('203.0.113.5')
  })
})

describe('TimelineChart', () => {
  it('renders both series and an accessible table view', () => {
    const data = [0, 1, 2].map((i) => ({ bucket: `2026-12-08T0${i}:00:00Z`, count: i * 5, failures: i }))
    const { container } = render(<TimelineChart data={data} />)
    expect(container.querySelectorAll('path')).toHaveLength(2)
    expect(screen.getByText(/show as table/i)).toBeInTheDocument()
  })
})

describe('LoginPage', () => {
  it('shows server error on failed login and clears password', async () => {
    vi.spyOn(globalThis, 'fetch').mockResolvedValue(
      new Response(JSON.stringify({ detail: 'Invalid username or password' }), { status: 401 }))
    render(<MemoryRouter><AuthProvider><LoginPage /></AuthProvider></MemoryRouter>)
    await userEvent.type(screen.getByLabelText(/username/i), 'admin')
    await userEvent.type(screen.getByLabelText(/password/i), 'wrong-pass')
    await userEvent.click(screen.getByRole('button', { name: /sign in/i }))
    expect(await screen.findByRole('alert')).toHaveTextContent('Invalid username or password')
    expect(screen.getByLabelText(/password/i)).toHaveValue('')
  })
})

describe('TelegramSettings', () => {
  it('explains missing bot token', async () => {
    const { TelegramSettings } = await import('../components/TelegramSettings')
    vi.spyOn(globalThis, 'fetch').mockResolvedValue(new Response(JSON.stringify(
      { token_configured: false, enabled: false, chat_id: null, min_severity: 'high', public_url: '' }), { status: 200 }))
    render(<TelegramSettings />)
    expect(await screen.findByText('TELEGRAM_BOT_TOKEN')).toBeInTheDocument()
  })
})

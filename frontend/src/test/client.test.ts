import { afterEach, describe, expect, it, vi } from 'vitest'
import { api, ApiError, buildQuery, tokenStore } from '../api/client'

afterEach(() => { vi.restoreAllMocks(); tokenStore.clear() })

describe('buildQuery', () => {
  it('skips empty values and repeats arrays', () => {
    expect(buildQuery({ a: 'x', b: '', c: undefined, s: ['high', 'critical'], n: 0 })).toBe('?a=x&s=high&s=critical&n=0')
    expect(buildQuery({})).toBe('')
  })
  it('encodes special characters', () => {
    expect(buildQuery({ q: 'a&b=c' })).toBe('?q=a%26b%3Dc')
  })
})

describe('request', () => {
  it('sends bearer token and parses JSON', async () => {
    tokenStore.set('tok123')
    const f = vi.spyOn(globalThis, 'fetch').mockResolvedValue(new Response(JSON.stringify({ ok: 1 }), { status: 200 }))
    expect(await api.get('/x', { a: 1 })).toEqual({ ok: 1 })
    const [url, init] = f.mock.calls[0]
    expect(url).toBe('/api/v1/x?a=1')
    expect((init!.headers as Record<string, string>).Authorization).toBe('Bearer tok123')
  })
  it('turns FastAPI validation errors into readable ApiError', async () => {
    vi.spyOn(globalThis, 'fetch').mockResolvedValue(new Response(JSON.stringify({ detail: [{ loc: ['body', 'title'], msg: 'too short' }] }), { status: 422 }))
    await expect(api.post('/incidents', {})).rejects.toEqual(new ApiError(422, 'title: too short'))
  })
  it('clears token on 401', async () => {
    tokenStore.set('old')
    vi.spyOn(globalThis, 'fetch').mockResolvedValue(new Response(JSON.stringify({ detail: 'nope' }), { status: 401 }))
    await expect(api.get('/auth/me')).rejects.toBeInstanceOf(ApiError)
    expect(tokenStore.get()).toBeNull()
  })
})

import { afterEach, expect, it, vi } from 'vitest'
import { checkBackend } from './health'

afterEach(() => vi.unstubAllGlobals())

it('checks the same-origin API', async () => {
  const request = vi.fn().mockResolvedValue(Response.json({ status: 'ok' }))
  vi.stubGlobal('fetch', request)
  await checkBackend()
  expect(request).toHaveBeenCalledWith('/api/health', { signal: undefined })
})

it('rejects an unavailable API', async () => {
  vi.stubGlobal('fetch', vi.fn().mockResolvedValue(new Response('', { status: 503 })))
  await expect(checkBackend()).rejects.toThrow('HTTP 503')
})

it('rejects a response that is not a health result', async () => {
  vi.stubGlobal('fetch', vi.fn().mockResolvedValue(Response.json({ status: 'failed' })))
  await expect(checkBackend()).rejects.toThrow('Unexpected backend health response')
})

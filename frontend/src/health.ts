export async function checkBackend(signal?: AbortSignal): Promise<void> {
  const response = await fetch('/api/health', { signal })
  if (!response.ok) throw new Error(`Backend returned HTTP ${response.status}`)
  const health: unknown = await response.json()
  if (
    typeof health !== 'object' || health === null ||
    !('status' in health) || health.status !== 'ok'
  ) throw new Error('Unexpected backend health response')
}

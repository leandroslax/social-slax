import { useEffect, useState } from 'react'
import { api, workspaceHeaders } from './api'

type Status = { x: { connected: boolean; bytes: number }; instagram: { connected: boolean; bytes: number }; x_api: boolean; google: boolean }

export function Connections() {
  const [status, setStatus] = useState<Status | null>(null)
  const [error, setError] = useState(''), [notice, setNotice] = useState(''), [busy, setBusy] = useState('')
  const load = () => api<Status>('/connections/status').then(setStatus).catch(e => setError(e.message))
  useEffect(() => { load() }, [])
  const upload = async (platform: 'x' | 'instagram', input: HTMLInputElement) => {
    const file = input.files?.[0]
    if (!file) return
    setBusy(platform); setError(''); setNotice('')
    try {
      const data = new FormData(); data.set('file', file)
      const res = await fetch(`/api/connections/cookies/${platform}`, { method: 'POST', credentials: 'same-origin', headers: { ...workspaceHeaders(), 'X-Slax-Request': '1' }, body: data })
      if (!res.ok) throw new Error((await res.json().catch(() => ({}))).detail || 'Falha no upload.')
      setNotice('Cookies salvos.'); await load()
    } catch (e) { setError((e as Error).message) } finally { setBusy(''); input.value = '' }
  }
  const test = async (platform: 'x' | 'instagram') => {
    setBusy('test-' + platform); setError(''); setNotice('')
    try { const r = await api<{ title: string }>(`/connections/test/${platform}`, {}); setNotice('Teste OK: ' + r.title) }
    catch (e) { setError((e as Error).message) } finally { setBusy('') }
  }
  const remove = async (platform: 'x' | 'instagram') => {
    setBusy(platform)
    try { await api(`/connections/cookies/${platform}`, undefined, 'DELETE'); await load() } catch (e) { setError((e as Error).message) } finally { setBusy('') }
  }
  return (
    <>
      <div className="page-heading"><div><span className="eyebrow muted">CONEXÕES</span><h1>Conexões<span className="green-period">.</span></h1>
        <p>Cookies e chaves ficam apenas na EC2, nunca no navegador.</p></div></div>
      {error && <p className="error" role="alert">{error}</p>}
      {notice && <p role="status">{notice}</p>}
      {(['x', 'instagram'] as const).map(platform => (
        <section className="panel settings-panel" key={platform}>
          <h2>{platform === 'x' ? 'X (Twitter)' : 'Instagram'}</h2>
          <p className="hint">{platform === 'x' ? 'Exporte cookies.txt (Netscape) do navegador logado.' : 'Use conta secundária; o Instagram pode bloquear automação.'}</p>
          <p>Status: {status?.[platform]?.connected ? `conectado (${status[platform].bytes} bytes)` : 'não conectado'}</p>
          <label>Arquivo cookies.txt<input type="file" accept=".txt" onChange={e => upload(platform, e.currentTarget)} disabled={!!busy} /></label>
          <button className="button secondary" onClick={() => test(platform)} disabled={!!busy}>Testar</button>
          <button className="button secondary" onClick={() => remove(platform)} disabled={!!busy}>Remover</button>
        </section>
      ))}
      <section className="panel settings-panel">
        <h2>Google (Custom Search API)</h2>
        <p className="hint">Crie uma chave em console.cloud.google.com e um CX em programmablesearchengine.google.com. Use para descobrir links de posts.</p>
        <p>Status: {status?.google ? 'configurado' : 'não configurado'}</p>
        <form className="pro-form" onSubmit={async e => { e.preventDefault(); const d = new FormData(e.currentTarget); setBusy('google'); setError(''); try { await api('/connections/google', { key: d.get('key'), cx: d.get('cx') }); setNotice('Google configurado.'); await load() } catch (err) { setError((err as Error).message) } finally { setBusy('') } }}>
          <label>API key<input name="key" type="password" required /></label>
          <label>CX (Search Engine ID)<input name="cx" required /></label>
          <button className="button" disabled={!!busy}>Salvar</button>
        </form>
      </section>
    </>
  )
}

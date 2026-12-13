import { useEffect, useState } from 'react'
import { Check, LoaderCircle, Settings2, Sparkles } from 'lucide-react'
import { api } from './api'

type Option = { id: string; label: string; available: boolean }
type Settings = {
  engine: string
  options: Option[]
  custom: { base_url: string; model: string; key_set: boolean }
  budget_remaining_micro_usd: number
}

export function AiSelector({ editable }: { editable: boolean }) {
  const [settings, setSettings] = useState<Settings | null>(null)
  const [open, setOpen] = useState(false)
  const [busy, setBusy] = useState('')
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')

  const load = () => api<Settings>('/ai/settings').then(setSettings).catch(() => setSettings(null))
  useEffect(() => { load() }, [])

  const choose = async (engine: string) => {
    if (!editable) return
    setBusy('choose'); setError(''); setNotice('')
    try {
      setSettings(await api<Settings>('/ai/settings', { engine }, 'PUT'))
      setNotice('Motor de IA atualizado.')
    } catch (e) { setError((e as Error).message) } finally { setBusy('') }
  }

  const saveCustom = async (form: HTMLFormElement) => {
    const data = Object.fromEntries(new FormData(form)) as Record<string, string>
    setBusy('save'); setError(''); setNotice('')
    try {
      setSettings(await api<Settings>('/ai/settings', {
        engine: 'custom', custom_base_url: data.base_url,
        custom_model: data.model, api_key: data.api_key || undefined,
      }, 'PUT'))
      setNotice('API própria salva com chave criptografada.')
      setOpen(false)
    } catch (e) { setError((e as Error).message) } finally { setBusy('') }
  }

  const test = async () => {
    setBusy('test'); setError(''); setNotice('')
    try {
      const r = await api<{ engine: string; latency_ms: number; sample: string }>('/ai/test', {})
      setNotice(`Teste ok: ${r.engine} · ${r.latency_ms} ms · ${r.sample}`)
    } catch (e) { setError((e as Error).message) } finally { setBusy('') }
  }

  if (!settings) return null
  return (
    <div className="ai-selector">
      <Sparkles size={14}/>
      <select aria-label="Motor de IA" value={settings.engine} disabled={!editable || !!busy}
        onChange={e => choose(e.target.value)}>
        {settings.options.map(o => (
          <option key={o.id} value={o.id} disabled={!o.available}>
            {o.label}{o.available ? '' : ' (indisponível)'}
          </option>
        ))}
      </select>
      <button type="button" className="button secondary" style={{minHeight:32,padding:"6px 10px",fontSize:11}} aria-label="Configurar IA" onClick={() => setOpen(true)}>
        <Settings2 size={14}/> Configurar IA
      </button>
      {busy === 'test' && <LoaderCircle className="spin" size={14}/>}
      {notice && <span className="ai-note">{notice}</span>}
      {error && <span className="ai-note error">{error}</span>}
      {open && (
        <div className="modal-backdrop">
          <section className="modal" role="dialog" aria-modal="true" aria-labelledby="ai-title">
            <div className="modal-header">
              <div><span className="eyebrow muted">INTELIGÊNCIA EDITORIAL</span><h2 id="ai-title">Motor de IA</h2></div>
              <button className="icon-button" aria-label="Fechar" onClick={() => setOpen(false)}>×</button>
            </div>
            <div className="modal-body">
              <p>Use o provedor pago já configurado, o modelo local ou a sua própria API compatível com OpenAI.</p>
              <button type="button" className="button secondary" onClick={e => { const form = e.currentTarget.parentElement?.querySelector('form') as HTMLFormElement | null; if (form) { (form.elements.namedItem('base_url') as HTMLInputElement).value = 'https://integrate.api.nvidia.com/v1'; (form.elements.namedItem('model') as HTMLInputElement).value = 'nvidia/nemotron-3-ultra-550b-a55b'; } }}>Preencher NVIDIA Nemotron</button>
              <form onSubmit={e => { e.preventDefault(); saveCustom(e.currentTarget) }}>
                <label>Base URL da API<input name="base_url" type="url" required defaultValue={settings.custom.base_url || 'https://api.openai.com/v1'} placeholder="https://api.openai.com/v1"/></label>
                <label>Modelo<input name="model" required defaultValue={settings.custom.model || 'gpt-4o-mini'} placeholder="gpt-4o-mini"/></label>
                <label>Chave da API<input name="api_key" type="password" placeholder={settings.custom.key_set ? 'Chave já salva (deixe vazio para manter)' : 'sk-...'} autoComplete="off"/></label>
                <p className="hint">A chave é criptografada no servidor e nunca volta para o navegador.</p>
                <div className="pro-actions">
                  <button className="button" disabled={!!busy}>
                    {busy === 'save' ? <LoaderCircle className="spin" size={15}/> : <Check size={15}/>} Salvar e usar minha API
                  </button>
                  <button type="button" className="button secondary" disabled={!!busy} onClick={test}>Testar IA atual</button>
                </div>
              </form>
            </div>
          </section>
        </div>
      )}
    </div>
  )
}

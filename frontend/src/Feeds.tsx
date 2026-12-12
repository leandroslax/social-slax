import { useEffect, useState } from 'react'
import { LoaderCircle, Play, Plus, Trash2 } from 'lucide-react'
import { api } from './api'

const stageOrder: Record<string, number> = { queued: 8, downloading: 22, downloaded: 35, writing: 45, written: 55, rendering: 70, ready: 85, publishing: 92, published: 100, prepared: 100, failed: 100 }
const stageLabel: Record<string, string> = { queued: 'Na fila', downloading: 'Baixando', downloaded: 'Baixado', writing: 'Gerando descrição', written: 'Descrição pronta', rendering: 'Aplicando selo', ready: 'Pronto', publishing: 'Publicando', published: 'Publicado', prepared: 'Prévia pronta', failed: 'Falhou' }

type Feed = { id: string; name: string; url: string; platform: string; interval_minutes: number; active: boolean; publish: boolean; watermark: boolean; captions: boolean; orientation: string; fit: string; last_run_at: string; last_state: string; last_error: string; job_id?: string; job_state?: string; job_stage?: string; job_error?: string }

export function Feeds() {
  const [items, setItems] = useState<Feed[]>([])
  const [localJobs, setLocalJobs] = useState<{id:string;url:string;status:string;error:string;title:string;job_state?:string;job_stage?:string;published_url?:string}[]>([])
  const [results, setResults] = useState<{platform:string;title:string;channel:string;url:string}[]>([])
  const [warnings, setWarnings] = useState<string[]>([]), [picked, setPicked] = useState<string[]>([])
  const [error, setError] = useState(''), [notice, setNotice] = useState(''), [busy, setBusy] = useState('')
  const load = () => { api<{ items: Feed[]; local: {id:string;url:string;status:string;error:string;title:string}[] }>('/feeds').then(r => { setItems(r.items); setLocalJobs(r.local || []) }).catch(e => setError(e.message)) }
  useEffect(() => { load(); const t = setInterval(load, 8000); return () => clearInterval(t) }, [])
  const submit = async (form: HTMLFormElement) => {
    const data = new FormData(form)
    setBusy('new'); setError(''); setNotice('')
    try {
      await api('/feeds', {
        name: data.get('name'), url: data.get('url'), interval_minutes: Number(data.get('interval_minutes')),
        publish: data.get('publish') === 'on', watermark: data.get('watermark') === 'on',
        captions: data.get('captions') === 'on', orientation: data.get('orientation'),
        fit: data.get('fit'), text: data.get('text'),
      })
      form.reset(); setNotice('Agendamento criado.'); await load()
    } catch (e) { setError((e as Error).message) } finally { setBusy('') }
  }
  const run = async (id: string) => {
    setBusy(id); setError('')
    try { await api(`/feeds/${id}/run`, {}); setNotice('Execução disparada.'); await load() }
    catch (e) { setError((e as Error).message) } finally { setBusy('') }
  }
  const remove = async (id: string) => {
    setBusy(id)
    try { await api(`/feeds/${id}`, undefined, 'DELETE'); await load() } catch (e) { setError((e as Error).message) } finally { setBusy('') }
  }
  const search = async (form: HTMLFormElement) => {
    const data = new FormData(form)
    setBusy('search'); setError(''); setNotice(''); setWarnings([]); setResults([]); setPicked([])
    try {
      const platforms = ['youtube','x','instagram','google'].filter(p => data.get(p) === 'on')
      const r = await api<{items:{platform:string;title:string;channel:string;url:string}[];warnings:string[]}>('/feeds/search', { query: data.get('query'), platforms })
      setResults(r.items); setWarnings(r.warnings)
    } catch (e) { setError((e as Error).message) } finally { setBusy('') }
  }
  const pick = (url: string) => setPicked(list => list.includes(url) ? list.filter(v => v !== url) : [...list, url])
  const campaignPicked = async () => {
    if (!picked.length) return
    setBusy('picked')
    try { await api('/feeds/campaign', { theme: 'Busca', links: picked, publish: true }); setNotice('Campanha criada.'); setPicked([]); await load() }
    catch (e) { setError((e as Error).message) } finally { setBusy('') }
  }

  const campaign = async (form: HTMLFormElement) => {
    const data = new FormData(form)
    setBusy('campaign'); setError(''); setNotice('')
    try {
      await api('/feeds/campaign', { theme: data.get('theme'), links: String(data.get('links')).split('\n').map(v => v.trim()).filter(Boolean), publish: data.get('publish') === 'on' })
      form.reset(); setNotice('Campanha criada e jobs disparados.'); await load()
    } catch (e) { setError((e as Error).message) } finally { setBusy('') }
  }

  return (
    <>
      <div className="page-heading"><div><span className="eyebrow muted">CAPTAÇÃO AUTOMÁTICA</span><h1>Agendador de vídeos<span className="green-period">.</span></h1>
        <p>Busca o link no intervalo definido, prepara a descrição e publica.</p></div></div>
      {error && <p className="error" role="alert">{error}</p>}
      {notice && <p role="status">{notice}</p>}
      <section className="panel settings-panel">
        <h2><Plus size={16}/> Repositório de links</h2>
        <p className="hint">Envie links para o repositório. O Mac baixa e envia para a EC2; um publicador diário posta até 6 por dia, até 01/01/2028.</p>
        <form className="pro-form" onSubmit={async e => { e.preventDefault(); const d = new FormData(e.currentTarget); setBusy('local'); setError(''); try { await api('/local-jobs', { urls: String(d.get('links')).split('\n').map(v => v.trim()).filter(Boolean), publish: d.get('publish') === 'on' }); setNotice('Links enviados para a fila local.'); await load() } catch (err) { setError((err as Error).message) } finally { setBusy('') } }}>
          <label>Links (um por linha)<textarea name="links" rows={3} required placeholder="https://youtube.com/...\nhttps://instagram.com/reel/..." /></label>
          <label className="checkbox-label"><input name="publish" type="checkbox" defaultChecked /> Publicar ao chegar</label>
          <button className="button" disabled={!!busy}>{busy === 'local' ? <LoaderCircle className="spin" size={15}/> : <Plus size={15}/>} Enviar para fila local</button>
        </form>
      </section>
      <section className="panel settings-panel">
        <h2><Plus size={16}/> Buscar vídeos por plataforma</h2>
        <form className="pro-form" onSubmit={e => { e.preventDefault(); search(e.currentTarget) }}>
          <label>Busca<input name="query" defaultValue="GTA 6" required /></label>
          <div style={{ display: 'flex', gap: 16, flexWrap: 'wrap' }}>
            <label className="checkbox-label"><input name="youtube" type="checkbox" defaultChecked /> YouTube</label>
            <label className="checkbox-label"><input name="x" type="checkbox" /> X</label>
            <label className="checkbox-label"><input name="instagram" type="checkbox" /> Instagram</label>
            <label className="checkbox-label"><input name="google" type="checkbox" /> Google</label>
          </div>
          <button className="button" disabled={!!busy}>{busy === 'search' ? <LoaderCircle className="spin" size={15}/> : <Plus size={15}/>} Buscar</button>
        </form>
        {warnings.map(w => <p key={w} className="hint">⚠️ {w}</p>)}
        {results.map(r => <label key={r.url} className="checkbox-label"><input type="checkbox" checked={picked.includes(r.url)} onChange={() => pick(r.url)} /> {r.title} · {r.channel} ({r.platform})</label>)}
        {results.length > 0 && <button className="button" disabled={!picked.length || !!busy} onClick={campaignPicked}>Criar campanha com {picked.length} selecionado(s)</button>}
      </section>
      <section className="panel settings-panel">
        <h2><Plus size={16}/> Campanha (vários links)</h2>
        <form className="pro-form" onSubmit={e => { e.preventDefault(); campaign(e.currentTarget) }}>
          <label>Tema<input name="theme" defaultValue="GTA" required /></label>
          <label>Links (um por linha)<textarea name="links" rows={4} required placeholder="https://x.com/...\nhttps://youtube.com/..." /></label>
          <label className="checkbox-label"><input name="publish" type="checkbox" defaultChecked /> Publicar automaticamente</label>
          <button className="button" disabled={!!busy}>{busy === 'campaign' ? <LoaderCircle className="spin" size={15}/> : <Plus size={15}/>} Criar campanha</button>
        </form>
      </section>
      <section className="panel settings-panel">
        <h2><Plus size={16}/> Novo agendamento</h2>
        <form className="pro-form" onSubmit={e => { e.preventDefault(); submit(e.currentTarget) }}>
          <label>Nome<input name="name" placeholder="Ex.: GTA no X" /></label>
          <label>Link (X, YouTube ou Instagram)<input name="url" required placeholder="https://x.com/.../status/..." /></label>
          <label>Intervalo (minutos)<input name="interval_minutes" type="number" min={15} max={10080} defaultValue={360} /></label>
          <label>Formato<select name="orientation" defaultValue="vertical"><option value="vertical">Vertical 9:16</option><option value="original">Manter original</option></select></label>
          <label>Enquadramento<select name="fit" defaultValue="crop"><option value="crop">Cortar laterais</option><option value="pad">Faixas pretas</option></select></label>
          <label>Instrução para a IA<textarea name="text" rows={2} placeholder="Publique com linguagem jovem e hashtags do jogo." /></label>
          <label className="checkbox-label"><input name="publish" type="checkbox" defaultChecked /> Publicar automaticamente</label>
          <label className="checkbox-label"><input name="watermark" type="checkbox" defaultChecked /> Selo R4DAR</label>
          <label className="checkbox-label"><input name="captions" type="checkbox" /> Legendas</label>
          <button className="button" disabled={!!busy}>{busy === 'new' ? <LoaderCircle className="spin" size={15}/> : <Plus size={15}/>} Criar</button>
          <p className="hint">YouTube e Instagram podem bloquear o download na EC2; X funciona. Se falhar, o erro aparece na lista.</p>
        </form>
      </section>
      <section className="panel">
        <h2>Repositório — links ({localJobs.length})</h2>
        {!localJobs.length && <p className="hint">Nenhum link na fila local.</p>}
        {localJobs.map(j => <article className="pro-card" key={j.id}>
          <h3>{j.url.slice(0, 70)}</h3>
          <p>{j.status} · {j.job_stage ? (stageLabel[j.job_stage] || j.job_stage) : (j.status === 'uploaded' ? 'Pronto para publicar' : 'Aguardando Mac')}{j.error ? ' · ' + j.error.slice(0, 80) : ''}</p>
          {j.published_url && <a className="button secondary" href={j.published_url} target="_blank" rel="noreferrer">Abrir vídeo</a>}
        </article>)}
      </section>
      <section className="panel">
        <h2>Agendamentos ({items.length})</h2>
        {!items.length && <p className="hint">Nenhum agendamento.</p>}
        {items.map(f => <article className="pro-card" key={f.id}>
          <h3>{f.name || f.url.slice(0, 50)}</h3>
          <p>{f.platform} · a cada {f.interval_minutes} min · {f.publish ? 'publica' : 'só prévia'} · {f.orientation} / {f.fit}</p>
          <p>Última: {f.last_run_at ? new Date(f.last_run_at).toLocaleString('pt-BR') : 'nunca'} · {f.last_state || '—'}</p>
          <div style={{ height: 8, background: 'rgba(0,0,0,.08)', borderRadius: 4, overflow: 'hidden', margin: '8px 0' }}><div style={{ height: '100%', width: `${stageOrder[f.job_stage || ''] || 0}%`, background: '#4c7a34', transition: 'width .4s' }} /></div>
          <p className="hint">{stageLabel[f.job_stage || ''] || f.job_stage || 'Sem execução'} {f.job_state ? '· ' + f.job_state : ''}</p>
          {f.last_error && <p className="error">{f.last_error}</p>}
          <button className="button secondary" disabled={busy === f.id} onClick={() => run(f.id)}><Play size={14}/> Executar agora</button>
          <button className="button secondary" disabled={busy === f.id} onClick={() => remove(f.id)}><Trash2 size={14}/> Excluir</button>
        </article>)}
      </section>
    </>
  )
}

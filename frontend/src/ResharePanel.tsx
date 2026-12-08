import {LinkDownload} from './LinkDownload'
import {CaptionAssistant} from './CaptionAssistant'
import { workspaceHeaders } from './api'
import { useCallback, useEffect, useRef, useState } from 'react'
import { LoaderCircle, ShieldCheck, Sparkles, Upload } from 'lucide-react'
import { api, apiErrorMessage, date } from './api'

type Source = {
  id: string; title: string; author: string; url: string; caption: string; evidence: string; license: string; rights_class: string; rights_status: string
  duration: number; width: number; height: number; sha256: string; bytes: number; mode: string; created_at: string
}
type Job = {
  id: string; source_id: string; template: string; status: string; state: string; engine: string
  real_output: boolean; download_url: string | null; error: string; has_output: boolean; can_approve: boolean; can_export: boolean; created_at: string
  rights: { ok: boolean; reason: string }
  editorial: { title: string; description: string; hashtags: string[]; cuts: Array<{ start: number; end: number; hint: string }>; disclaimer: string }
  source: Source
}
const classes: Record<string, string> = {
  own: 'Próprio', licensed: 'Licenciado', authorized: 'Autorizado', third_party_unauthorized: 'Terceiros sem autorização',
}
const templates = ['reels', 'shorts', 'tiktok', 'facebook']

export function ResharePanel({ admin }: { admin: boolean }) {
  const [sources, setSources] = useState<Source[]>([])
  const [jobs, setJobs] = useState<Job[]>([])
  const [selected, setSelected] = useState('')
  const [template, setTemplate] = useState('reels')
  const [mode,setMode]=useState('watermark_only')
  const [position, setPosition] = useState('br')
  const [size, setSize] = useState(12)
  const [opacity, setOpacity] = useState(0.18)
  const [subtitle, setSubtitle] = useState('')
  const [busy, setBusy] = useState('')
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const fileRef = useRef<HTMLInputElement>(null)
  const formRef = useRef<HTMLFormElement>(null)

  const mounted = useRef(false)
  useEffect(() => { mounted.current = true; return () => { mounted.current = false } }, [])
  const load = useCallback(async (signal?: AbortSignal) => {
    const [s, j] = await Promise.all([
      api<{ sources: Source[] }>('/reshare48/sources', undefined, 'GET', signal),
      api<{ jobs: Job[] }>('/reshare48/jobs', undefined, 'GET', signal),
    ])
    if (!mounted.current) return
    setSources(s.sources); setJobs(j.jobs)
    if (s.sources.length) setSelected(previous => previous || s.sources[0].id)
  }, [])

  useEffect(() => { load().catch(() => setError('Não foi possível carregar o módulo.')) }, [load])

  const pending = jobs.some(job => ['queued', 'running'].includes(job.status))
  useEffect(() => {
    if (!pending) return
    let cancelled = false
    let timer: ReturnType<typeof setTimeout>
    let controller: AbortController | undefined
    const poll = async () => {
      controller = new AbortController()
      const timeout = setTimeout(() => controller?.abort(), 15000)
      try { await load(controller.signal) } catch { if (!cancelled) setError('Não foi possível atualizar o processamento.') }
      finally { clearTimeout(timeout) }
      if (!cancelled) timer = setTimeout(poll, 3000)
    }
    timer = setTimeout(poll, 3000)
    return () => { cancelled = true; clearTimeout(timer); controller?.abort() }
  }, [pending, load])

  const run = async (key: string, work: () => Promise<unknown>, message: string) => {
    setBusy(key); setError(''); setNotice('')
    try { await work(); if (message) setNotice(message); await load() }
    catch (e) { setError((e as Error).message) }
    finally { setBusy('') }
  }

  const upload = async (form: HTMLFormElement) => {
    const data = new FormData(form)
    const file = fileRef.current?.files?.[0]
    if (!file) { setError('Selecione um arquivo de vídeo.'); return }
    data.set('file', file)
    await run('upload', async () => {
      const response = await fetch('/api/reshare48/sources', {
        method: 'POST', credentials: 'same-origin', headers: { ...workspaceHeaders(), 'X-Slax-Request': '1' }, body: data,
      })
      if (!response.ok) throw new Error(apiErrorMessage(await response.json().catch(() => ({})), 'Não foi possível importar o vídeo.'))
      const created = await response.json() as Source
      setSelected(created.id)
    }, 'Vídeo importado. Confira os direitos e gere a versão.')
    form.reset()
  }

  const createJob = () => run('job', () => api(`/reshare48/sources/${selected}/jobs`, {
    template, config: { mode, watermark: { position, size, opacity }, subtitle },
  }), 'Pedido de processamento registrado. Aguarde o estado concluído antes de revisar a prévia.')

  const analyze = (job: Job) => run('analyze-' + job.id, () => api(`/reshare48/jobs/${job.id}/analyze`, {}), 'Análise editorial atualizada.')
  const approve = (job: Job) => run('approve-' + job.id, () => api(`/reshare48/jobs/${job.id}/approve`, {}), 'Versão aprovada por humano.')
  const exportJob = (job: Job) => run('export-' + job.id, async () => { const result = await api<{ simulated: boolean }>(`/reshare48/jobs/${job.id}/export`, {}); setNotice(result.simulated ? 'Exportação simulada registrada. Nenhum vídeo final real ou publicação foi criado.' : 'Exportação local concluída. Nada foi publicado.') }, '')
  const rerender = (job: Job) => run('render-' + job.id, () => api(`/reshare48/jobs/${job.id}/render`, {}), 'Renderização refeita.')

  const current = jobs.find(job => job.source_id === selected)
  return (
    <>
      <section className="panel pro-card">
        <h2>Recompartilhamento inteligente</h2>
        <p>
          Aplique somente a marca Social SLAX, preservando o enquadramento e a sequência, ou escolha a adaptação 9:16. Autoria original e direitos permanecem registrados.
          Render real no worker FFmpeg; em ambiente local sem FFmpeg, a prévia é simulada e identificada.
        </p>
        {error && <div className="error" role="alert">{error}</div>}
        {notice && <div className="success" role="status">{notice}</div>}
        <LinkDownload onImported={load}/>
        <form className="pro-form" ref={formRef} onSubmit={e => { e.preventDefault(); upload(e.currentTarget) }}>
          <h3>Importar vídeo local</h3>
          <label>Arquivo<input ref={fileRef} type="file" accept="video/mp4,video/quicktime" required /></label>
          <div className="form-row">
            <label>Título<input name="title" required minLength={3} defaultValue="Vídeo para adaptação" /></label>
            <label>Autor original<input name="author" defaultValue="" /></label>
          </div>
          <label>Link original (TikTok, Instagram ou Facebook)<input name="original_url" type="url" maxLength={500}/></label>
          <label>Contexto e descrição original<textarea name="caption" maxLength={1800}/></label>
          <div className="form-row">
            <label>Licença<input name="license" defaultValue="" /></label>
            <label>Evidência da autorização<input name="evidence" defaultValue="" /></label>
          </div>
          <div className="form-row">
            <label>Classificação
              <select name="rights_class" defaultValue="third_party_unauthorized" aria-label="Classificação de direitos">
                {Object.entries(classes).map(([value, label]) => <option key={value} value={value}>{label}</option>)}
              </select>
            </label>
            <label>Tema<input name="theme" defaultValue="brasil" /></label>
          </div>
          <button className="button" disabled={!!busy}>
            {busy === 'upload' ? <LoaderCircle className="spin" size={15} /> : <Upload size={15} />} Importar
          </button>
        </form>
        {sources.length > 0 && (
          <div className="table-wrap curation-table">
            <table>
              <thead><tr><th>Título</th><th>Direitos</th><th>Formato</th><th>Modo</th></tr></thead>
              <tbody>
                {sources.map(row => (
                  <tr key={row.id} onClick={() => setSelected(row.id)} style={{ cursor: 'pointer' }}>
                    <td>{row.title}<small className="table-sub">{row.author} · {date(row.created_at)}</small></td>
                    <td>{classes[row.rights_class]}<small className="table-sub">{row.rights_status}</small></td>
                    <td>{row.width}×{row.height} · {row.duration ? row.duration.toFixed(1) + 's' : '—'}</td>
                    <td><span className="badge"><i />{row.mode.toUpperCase()}</span></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      {selected && (
        <section className="panel pro-card">
          <h2>Editar e aprovar</h2><label>Tipo de processamento<select aria-label="Tipo de processamento" value={mode} onChange={e=>setMode(e.target.value)}><option value="watermark_only">Somente bonequinho branco, sem cortes</option><option value="adapt">Adaptar para 9:16 com template</option></select></label><p>A marca identifica a republicação. Preserve os créditos originais e escolha uma posição que não os cubra. Não há garantia de monetização.</p>
          <div className="form-row">
            <label>Template
              <select value={template} onChange={e => setTemplate(e.target.value)} aria-label="Template">
                {templates.map(value => <option key={value}>{value}</option>)}
              </select>
            </label>
            <label>Posição da marca
              <select value={position} onChange={e => setPosition(e.target.value)} aria-label="Posição da marca">
                <option value="br">Inferior direita</option><option value="bl">Inferior esquerda</option>
                <option value="tr">Superior direita</option><option value="tl">Superior esquerda</option>
              </select>
            </label>
          </div>
          <div className="form-row">
            <label>Tamanho da marca (%)<input type="number" min={5} max={60} value={size} onChange={e => setSize(Number(e.target.value))} /></label>
            <label>Opacidade da marca (0 a 1)<input type="number" min={0} max={1} step={0.05} value={opacity} onChange={e => setOpacity(Number(e.target.value))} /></label>
          </div>
          <label>Legenda queimada<input value={subtitle} onChange={e => setSubtitle(e.target.value)} placeholder="Opcional" /></label>
          <div className="pro-actions">
            <button className="button" disabled={!!busy} onClick={createJob}>
              {busy === 'job' ? <LoaderCircle className="spin" size={15} /> : <Sparkles size={15} />} Gerar versão com marca
            </button>
            {current && <button className="button secondary" disabled={!!busy} onClick={() => analyze(current)}>Atualizar descrição por regras</button>}
            {current && <button className="button secondary" disabled={!!busy} onClick={() => rerender(current)}>Renderizar de novo</button>}
          </div>

          {current && (
            <article className="pro-card">
              <h3>{current.template.toUpperCase()} · {current.state} · {current.status}</h3>
              <p>{current.editorial?.title}</p>
              <p className="hint">{current.editorial?.hashtags?.join(' ')}</p>
              <p>{current.rights.reason}</p>
              {current.error && <p className="error">{apiErrorMessage(current.error, 'Falha no processamento do vídeo. Confira o arquivo e tente novamente.')}</p>}
              <p>{current.real_output ? 'Arquivo real processado.' : current.engine?.startsWith('simulated') ? 'Prévia simulada; nenhum vídeo final real disponível.' : 'Arquivo final real ainda indisponível.'}</p>
              {current.real_output && current.download_url && <a href={current.download_url}>Baixar vídeo final aprovado</a>}
              {current.has_output && (
                <video controls preload="none" style={{ maxWidth: '100%' }} src={`/api/reshare48/jobs/${current.id}/preview`} />
              )}
              <div className="pro-actions">
                <button className="button secondary" disabled={!admin || !!busy || !current.can_approve} onClick={() => approve(current)}>
                  <ShieldCheck size={15} /> Aprovar
                </button>
                <button className="button secondary" disabled={!admin || !!busy || !current.can_export} onClick={() => exportJob(current)}>Exportar</button>
              </div>
            </article>
          )}
          {admin&&sources.find(s=>s.id===selected)&&<form key={'rights:'+selected} className="pro-form" onSubmit={e=>{e.preventDefault();const data=Object.fromEntries(new FormData(e.currentTarget));run('rights',()=>api(`/reshare48/sources/${selected}/rights`,{rights_status:data.rights_status,evidence:data.evidence,license:data.license},'PATCH'),'Revisão dos direitos registrada. Esta ação não publica o vídeo.')}}>
            <h3>Revisar direitos do arquivo enviado</h3><p>Confira a evidência real, plataformas, validade, edição e uso comercial antes de confirmar. O link ou a marca não transferem direitos.</p>
            <label>Estado dos direitos<select aria-label="Estado dos direitos" name="rights_status" defaultValue={sources.find(s=>s.id===selected)?.rights_status}><option value="pending">Pendente</option><option value="confirmed">Confirmado após revisão humana</option><option value="refused">Recusado ou revogado</option></select></label>
            <label>Licença<input name="license" maxLength={80} defaultValue={sources.find(s=>s.id===selected)?.license||''}/></label>
            <label>Evidência verificável<textarea name="evidence" maxLength={2000} defaultValue={sources.find(s=>s.id===selected)?.evidence||''}/></label>
            <button className="button secondary" disabled={!!busy}>Salvar revisão de direitos</button>
          </form>}
          {sources.find(s=>s.id===selected)&&<CaptionAssistant key={'caption:'+selected} source={sources.find(s=>s.id===selected)!}/>}
          <h3>Histórico</h3>
          <div className="table-wrap curation-table">
            <table>
              <thead><tr><th>Template</th><th>Estado</th><th>Engine</th><th>Criado</th></tr></thead>
              <tbody>
                {jobs.map(row => (
                  <tr key={row.id} onClick={() => setSelected(row.source_id)} style={{ cursor: 'pointer' }}>
                    <td>{row.template}</td><td>{row.state}</td><td>{row.engine || '—'}</td><td>{date(row.created_at)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      )}
    </>
  )
}

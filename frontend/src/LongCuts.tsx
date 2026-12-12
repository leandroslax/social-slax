import { useEffect, useRef, useState } from 'react'
import { LoaderCircle, Scissors, Upload } from 'lucide-react'
import { api, date, workspaceHeaders } from './api'

type Clip = { id: string; position: number; start: number; end: number; status: string; error: string; has_output: boolean }
type Video = { id: string; title: string; duration: number; width: number; height: number; status: string; stage?: string; progress?: number; error: string; created_at: string; clips?: Clip[] }

export function LongCuts() {
  const [videos, setVideos] = useState<Video[]>([])
  const [selected, setSelected] = useState('')
  const [count, setCount] = useState(5)
  const [seconds, setSeconds] = useState(30)
  const [sceneAware, setSceneAware] = useState(true)
  const [speechAware, setSpeechAware] = useState(false)
  const [captions, setCaptions] = useState(true)
  const [fit, setFit] = useState('crop')
  const [busy, setBusy] = useState('')
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const fileRef = useRef<HTMLInputElement>(null)

  const load = async () => {
    try {
      const r = await api<{ videos: Video[] }>('/longcuts/videos')
      setVideos(r.videos)
      if (selected) {
        const detail = await api<Video>(`/longcuts/videos/${selected}`)
        setVideos(current => current.map(v => v.id === selected ? { ...v, ...detail } : v))
      }
    } catch (e) { setError((e as Error).message) }
  }
  useEffect(() => { load(); if (!selected) return; const active = videos.find(v => v.id === selected)?.status === 'processing'; if (!active) return; const t = setInterval(load, 8000); return () => clearInterval(t) }, [selected, videos.find(v => v.id === selected)?.status])

  const upload = async (form: HTMLFormElement) => {
    const file = fileRef.current?.files?.[0]
    if (!file) { setError('Selecione um vídeo.'); return }
    const data = new FormData()
    data.set('file', file)
    data.set('title', String(new FormData(form).get('title') || file.name))
    setBusy('upload'); setError(''); setNotice('')
    try {
      const res = await fetch('/api/longcuts/videos', { method: 'POST', credentials: 'same-origin', headers: { ...workspaceHeaders(), 'X-Slax-Request': '1' }, body: data })
      if (!res.ok) throw new Error((await res.json().catch(() => ({}))).detail || 'Falha no upload.')
      const row = await res.json() as Video
      setSelected(row.id)
      setNotice('Vídeo enviado. Escolha a quantidade e a duração dos cortes.')
      await load()
    } catch (e) { setError((e as Error).message) } finally { setBusy('') }
  }

  const plan = async () => {
    setBusy('plan'); setError(''); setNotice('')
    try {
      await api(`/longcuts/videos/${selected}/plan`, { count, seconds, scene_aware: sceneAware, speech_aware: speechAware, captions, fit })
      setNotice('Cortes enfileirados. As prévias aparecem conforme ficam prontas.')
      await load()
    } catch (e) { setError((e as Error).message) } finally { setBusy('') }
  }

  const stageLabel: Record<string,string> = { queued: 'Na fila', transcribing: 'Transcrevendo áudio (Whisper)', rendering: 'Renderizando cortes', done: 'Concluído', failed: 'Falhou' }
  const current = videos.find(v => v.id === selected)
  return (
    <>
      <div className="page-heading"><div><span className="eyebrow muted">VÍDEOS LONGOS</span><h1>Cortes de vídeos longos</h1>
        <p>Envie um vídeo de 2 a 4 horas e gere cortes verticais com marca d’água.</p></div></div>
      {error && <p className="error" role="alert">{error}</p>}
      {notice && <p role="status">{notice}</p>}
      <section className="panel settings-panel">
        <h2><Upload size={16}/> Enviar vídeo longo</h2>
        <form className="pro-form" onSubmit={e => { e.preventDefault(); upload(e.currentTarget) }}>
          <label>Arquivo (MP4)<input ref={fileRef} type="file" accept="video/mp4" required /></label>
          <label>Título<input name="title" placeholder="Ex.: Live de sábado" /></label>
          <button className="button" disabled={!!busy}>{busy === 'upload' ? <LoaderCircle className="spin" size={15}/> : <Upload size={15}/>} Enviar</button>
          <p className="hint">Limite de 8 GB. O processamento roda no worker; o vídeo original é preservado.</p>
        </form>
        <label>Vídeo<select value={selected} onChange={e => setSelected(e.target.value)}>
          <option value="">Selecione</option>
          {videos.map(v => <option key={v.id} value={v.id}>{v.title} · {Math.round(v.duration / 60)} min</option>)}
        </select></label>
        {current && <p className="hint">{current.duration.toFixed(0)} s · {current.width}×{current.height} · {current.status} · enviado em {date(current.created_at)}</p>}
        {current && <video controls preload="metadata" style={{ maxWidth: '100%', maxHeight: 320, marginTop: 10, borderRadius: 8 }} src={`/api/longcuts/videos/${current.id}/source`} />}
        {current && (current.status === 'processing' || current.status === 'failed') && <><div style={{ height: 10, background: 'rgba(0,0,0,.08)', borderRadius: 5, overflow: 'hidden', margin: '10px 0' }}><div style={{ height: '100%', width: `${current.progress || 0}%`, background: '#4c7a34', transition: 'width .4s' }} /></div><p className="hint">{stageLabel[current.stage || ''] || current.stage || ''} · {current.progress || 0}%</p></>}
      </section>

      {current && (
        <section className="panel settings-panel">
          <h2><Scissors size={16}/> Gerar cortes</h2>
          <div className="form-row">
            <label>Quantidade<select value={count} onChange={e => setCount(Number(e.target.value))}>
              {[3, 4, 5, 10].map(n => <option key={n} value={n}>{n} cortes</option>)}
            </select></label>
            <label>Enquadramento<select value={fit} onChange={e => setFit(e.target.value)}><option value="blur">Fundo desfocado (recomendado)</option><option value="crop">Preencher e cortar laterais</option><option value="pad">Faixas pretas</option></select></label>
            <label>Duração de cada corte<select value={seconds} onChange={e => setSeconds(Number(e.target.value))}>
              {[15, 30, 45, 60].map(s => <option key={s} value={s}>{s} s</option>)}
            </select></label>
          </div>
          <label className="checkbox-label"><input type="checkbox" checked={sceneAware} onChange={e => setSceneAware(e.target.checked)}/>Escolher melhores momentos (detecção de cenas)</label>
<label className="checkbox-label"><input type="checkbox" checked={speechAware} onChange={e => setSpeechAware(e.target.checked)}/>Escolher cortes por fala (Whisper)</label>
<label className="checkbox-label"><input type="checkbox" checked={captions} onChange={e => setCaptions(e.target.checked)}/>Gerar legendas automáticas</label>
          <p className="hint">{current.status === 'processing' ? 'Processando: transcrição/renderização em andamento. Os cortes aparecem aqui conforme ficam prontos.' : ''}</p>
          <button className="button" disabled={!!busy || current.status === 'processing'} onClick={plan}>
            {busy === 'plan' ? <LoaderCircle className="spin" size={15}/> : <Scissors size={15}/>} Gerar cortes
          </button>
          <div className="pro-grid">
            {(current.clips || []).map(clip => (
              <article className="pro-card" key={clip.id}>
                <h3>Corte {clip.position + 1} · {Math.round(clip.start)}s → {Math.round(clip.end)}s</h3>
                <p>{clip.status}{clip.error ? ' · ' + clip.error : ''}</p>
                {clip.has_output && <video controls preload="none" poster={`/api/longcuts/clips/${clip.id}/poster`} style={{ maxWidth: '100%' }} src={`/api/longcuts/clips/${clip.id}/preview`} />}
                {clip.has_output && <a className="button secondary" href={`/api/longcuts/clips/${clip.id}/download`}>Baixar corte</a>}{clip.has_output && <button type="button" className="button secondary" onClick={async()=>{const r=await api<{url:string}>(`/longcuts/clips/${clip.id}/share`,{});await navigator.clipboard.writeText(location.origin+r.url)}}>Copiar link (24h)</button>}
              </article>
            ))}
          </div>
        </section>
      )}
    </>
  )
}

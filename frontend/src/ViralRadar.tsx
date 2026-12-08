import {LinkDownload} from './LinkDownload'
import {VideoThumbnail} from './VideoThumbnail'
import {DiscoveryAgent} from './DiscoveryAgent'
import { useCallback, useEffect, useState } from 'react'
import { Activity, LoaderCircle, PlayCircle, ShieldCheck, Sparkles } from 'lucide-react'
import { api } from './api'

type Analysis = {
  score: number
  band: string
  label: string
  confidence: number
  insufficient: boolean
  components: Record<string, { score: number | null; available: boolean; explanation: string }>
}
type Candidate = {
  id: string
  title?: string
  thumbnail_url?: string|null
  platform: string
  url: string
  author: string
  caption: string
  hashtags: string[]
  audio: { name: string; creator: string }
  theme: string
  origin: string
  mode: string
  analysis: Analysis
}
type Recommendation = {
  id: string
  platform: string
  state: string
  rights_ok: boolean
  rights_reason: string
  format: string
  duration: string
  title: string
  integration: string
}

const bands: Record<string, string> = {
  max: 'Prioridade máxima',
  high: 'Alta prioridade',
  monitor: 'Monitoramento',
  low: 'Baixa prioridade',
  insufficient_data: 'Dados insuficientes',
}
const originLabel: Record<string, string> = {
  own: 'Próprio',
  third_party: 'Terceiros',
  manual_own: 'Próprio (manual)',
}

export function ViralRadar({ admin }: { admin: boolean }) {
  const [items, setItems] = useState<Candidate[]>([])
  const [selected, setSelected] = useState('')
  const [recommendations, setRecommendations] = useState<Recommendation[]>([])
  const [rights, setRights] = useState<Array<{ id: string; status: string; platforms: string[]; valid_until: string | null }>>([])
  const [busy, setBusy] = useState('')
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')

  const load = useCallback(async () => {
    const body = await api<{ candidates: Candidate[] }>('/viral47/candidates')
    setItems(body.candidates)
    if (body.candidates.length && !body.candidates.some(item => item.id === selected)) {
      setSelected(body.candidates[0].id)
    }
  }, [selected])

  useEffect(() => {
    load().catch(() => setError('Não foi possível carregar o radar.'))
  }, [load])

  useEffect(() => {
    if (!selected) return
    api<{ rights: typeof rights; recommendations: Recommendation[] }>(`/viral47/candidates/${selected}`)
      .then(body => { setRights(body.rights); setRecommendations(body.recommendations) })
      .catch(() => { setRights([]); setRecommendations([]) })
  }, [selected])

  const run = async (key: string, work: () => Promise<unknown>, message: string) => {
    setBusy(key); setError(''); setNotice('')
    try { await work(); setNotice(message); await load() }
    catch (e) { setError((e as Error).message) }
    finally { setBusy('') }
  }

  const seed = () => run('seed', () => api('/viral47/seed', {}), 'Dataset MOCK carregado (nenhuma coleta ao vivo).')
  const analyze = () => run('analyze', () => api(`/viral47/candidates/${selected}/analyze`, {}), 'Análise recalculada.')
  const recommend = () => run('recommend', async () => {
    const body = await api<{ recommendations: Recommendation[] }>(`/viral47/candidates/${selected}/recommendations`, {})
    setRecommendations(body.recommendations)
    setNotice('Recomendações geradas; direitos ainda precisam ser validados.')
  }, 'Recomendações geradas.')

  const approve = (row: Recommendation) => run('approve-' + row.id, () => api(`/viral47/recommendations/${row.id}/approve`, {}), 'Republicação aprovada por humano.')
  const queue = (row: Recommendation) => run('queue-' + row.id, () => api(`/viral47/recommendations/${row.id}/queue`, {}), 'Adicionada à fila simulada.')

  const registerRights = async (form: HTMLFormElement) => {
    const data = Object.fromEntries(new FormData(form)) as Record<string, string>
    await run('rights', () => api(`/viral47/candidates/${selected}/rights`, {
      holder: data.holder, authorizer: data.authorizer, license_type: data.license_type,
      evidence: data.evidence, platforms: data.platforms.split(',').map(v=>v.trim()).filter(Boolean), commercial: data.commercial==='on', edit_allowed: data.edit_allowed==='on', valid_until: data.valid_until?new Date(data.valid_until).toISOString():null,
      status: 'authorized',
    }), 'Autorização registrada (validação humana registrada no sistema).')
    form.reset()
  }

  const addCandidate = async (form: HTMLFormElement) => {
    const data = Object.fromEntries(new FormData(form)) as Record<string,string>
    await run('add',async()=>{const row=await api<Candidate>('/viral47/candidates',{url:data.url,author:data.author,caption:data.caption,theme:data.theme});setSelected(row.id)},'Link registrado manualmente. Métricas e direitos ainda precisam ser verificados.')
  }
  const current = items.find(item => item.id === selected)
  return (
    <>
      <DiscoveryAgent onImported={()=>{load().catch(()=>setError('Não foi possível atualizar a curadoria.'))}}/>
      <section className="panel pro-card">
        <h2>Curadoria de vídeos — TikTok, Instagram e Facebook</h2>
        <p>
          Links manuais e demonstrações identificadas. <strong>A busca automática nas três redes ainda não está conectada</strong>:
          a API oficial exige app revisado e permissões específicas.
        </p>
        {error && <div className="error" role="alert">{error}</div>}
        {notice && <div className="success" role="status">{notice}</div>}
        <form className="pro-form" onSubmit={e=>{e.preventDefault();addCandidate(e.currentTarget)}}>
          <h3>Registrar link encontrado</h3>
          <label>Link original do vídeo<input name="url" type="url" required placeholder="https://www.instagram.com/reel/..."/></label>
          <label>Autor ou perfil original<input name="author" required maxLength={120}/></label>
          <label>Descrição e contexto que você verificou<textarea name="caption" required maxLength={2200}/></label>
          <label>Tema<input name="theme" maxLength={80}/></label>
          <button className="button" disabled={!!busy}>Registrar candidato</button>
          <p>Use Baixar para revisão nos links públicos compatíveis ou envie o arquivo em Upload de vídeos. A marca não substitui direitos.</p>
        </form>
        <div className="pro-actions">
          <button className="button secondary" disabled={!admin || !!busy} onClick={seed}>
            {busy === 'seed' ? <LoaderCircle className="spin" size={15} /> : <Sparkles size={15} />} Carregar dataset MOCK
          </button>
          <button className="button secondary" disabled={!selected || !!busy} onClick={analyze}>
            <Activity size={15} /> Recalcular prioridade (heurística)
          </button>
          <button className="button secondary" disabled={!selected || !!busy} onClick={recommend}>
            <PlayCircle size={15} /> Sugerir republicação
          </button>
        </div>
        {items.length > 0 && (
          <div className="viral-video-grid">
            {items.map(item=><article className={`viral-video-card ${selected===item.id?'is-selected':''}`} key={item.id}>
              <VideoThumbnail key={item.thumbnail_url||item.id} url={item.thumbnail_url} title={item.title||item.caption||'Vídeo'} platform={item.platform}/>
              <div className="viral-video-body"><h3>{item.title||item.caption.slice(0,120)||'Vídeo sem título'}</h3><p>{item.author||'Autor não informado'} · {item.theme||'Sem tema'}</p>
                <p>{item.analysis.insufficient?'Dados insuficientes':`${item.analysis.score} · ${bands[item.analysis.band]||item.analysis.band}`} · confiança {Math.round(item.analysis.confidence*100)}%</p>
                <span className="badge">{item.mode.toUpperCase()} · {originLabel[item.origin]||item.origin}</span>
                <div className="pro-actions"><button className="button secondary" aria-pressed={selected===item.id} onClick={()=>setSelected(item.id)}>Selecionar vídeo</button>
                  {item.mode!=='mock'&&['youtube','instagram','tiktok'].includes(item.platform)&&<LinkDownload compact url={item.url}/>}
                  {item.mode!=='mock'&&<a href={item.url} target="_blank" rel="noopener noreferrer">Abrir vídeo original</a>}</div>
              </div>
            </article>)}
          </div>
        )}
        {current && (
          <p className="hint">
            Áudio: {current.audio.name || 'não informado'}{current.audio.creator ? ` · ${current.audio.creator}` : ''} ·
            {' '}hashtags: {current.hashtags.join(' ') || '—'}
          </p>
        )}
      </section>

      {current && (
        <section className="panel pro-card">
          <h2>Recomendações multiplataforma</h2>
          <p>Direitos precisam estar autorizados para aprovar. A aprovação não publica nada.</p>
          {recommendations.length === 0 && <p className="hint">Gere recomendações para este candidato.</p>}
          <div className="pro-grid">
            {recommendations.map(row => (
              <article className="pro-card" key={row.id}>
                <h3>{row.platform.toUpperCase()}</h3>
                <p>{row.format} · {row.duration}</p>
                <p className={row.rights_ok ? 'hint' : 'error'}>
                  <ShieldCheck size={14} /> {row.rights_reason}
                </p>
                <p>Estado: {row.state} · integração {row.integration}</p>
                <div className="pro-actions">
                  <button className="button secondary" disabled={!admin || !!busy || !row.rights_ok} onClick={() => approve(row)}>Aprovar</button>
                  <button className="button secondary" disabled={!admin || !!busy || row.state !== 'approved'} onClick={() => queue(row)}>Adicionar à fila</button>
                </div>
              </article>
            ))}
          </div>
          {admin && (
            <form className="pro-form" onSubmit={e => { e.preventDefault(); registerRights(e.currentTarget) }}>
              <h3>Registrar autorização (terceiros)</h3>
              <div className="form-row">
                <label>Titular<input name="holder" required minLength={2} /></label>
                <label>Quem autorizou<input name="authorizer" required minLength={2} /></label>
              </div>
              <div className="form-row">
                <label>Tipo de licença<input name="license_type" required minLength={2} defaultValue="autorizacao escrita" /></label>
                <label>Evidência<input name="evidence" required minLength={10} placeholder="Identifique a evidência real e verificável da autorização" /></label>
              </div>
              <label>Plataformas expressamente autorizadas<input name="platforms" required placeholder="instagram, tiktok, facebook"/></label>
              <label>Validade, se aplicável<input name="valid_until" type="datetime-local"/></label>
              <label><input name="commercial" type="checkbox"/>A evidência permite uso comercial</label>
              <label><input name="edit_allowed" type="checkbox"/>A evidência permite edição e marca d'água</label>
              <button className="button" disabled={!!busy}>Registrar autorização</button>
            </form>
          )}
        </section>
      )}
    </>
  )
}

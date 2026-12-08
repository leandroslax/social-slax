import { useEffect, useState } from 'react'
import { ExternalLink, Flame, RefreshCw, Send } from 'lucide-react'
import { api } from './api'

type Item = {
  id: string; platform: string; url: string; author: string; caption: string; theme: string
  metrics: Record<string, number | null>; audio: { name: string; creator: string }
  mode: string; score: number; band: string; insufficient: boolean
}
type Category = { name: string; items: Item[] }

export function ViralFeed({ onGo }: { onGo: (page: any) => void }) {
  const [categories, setCategories] = useState<Category[]>([])
  const [active, setActive] = useState('')
  const [error, setError] = useState('')

  const load = () => api<{ categories: Category[] }>('/viral47/feed')
    .then(r => { setCategories(r.categories); if (!active && r.categories[0]) setActive(r.categories[0].name) })
    .catch(e => setError((e as Error).message))
  useEffect(() => { load() }, [])

  const repost = (item: Item) => {
    localStorage.setItem('slax:repost', JSON.stringify({ url: item.url, title: item.caption, theme: item.theme }))
    onGo('publishchat')
  }

  const current = categories.find(c => c.name === active)
  return (
    <>
      <div className="page-heading">
        <div><span className="eyebrow muted">DESCOBERTA POR CATEGORIA</span><h1>Virais por categoria</h1>
          <p>Vídeos registrados no radar, com link, descrição e métricas disponíveis. Republicar abre o chat com o link pronto.</p></div>
        <button className="button secondary" onClick={load}><RefreshCw size={15}/> Atualizar</button>
      </div>
      {error && <p className="error" role="alert">{error}</p>}
      <div className="pro-actions" style={{ flexWrap: 'wrap' }}>
        {categories.map(c => (
          <button key={c.name} className={'button ' + (c.name === active ? '' : 'secondary')} onClick={() => setActive(c.name)}>
            {c.name} ({c.items.length})
          </button>
        ))}
      </div>
      <div className="pro-grid">
        {(current?.items || []).map(item => (
          <section className="panel pro-card" key={item.id}>
            <div style={{ display: 'flex', justifyContent: 'space-between', gap: 8 }}>
              <span className="badge"><i />{item.platform}</span>
              <span className="hint">{item.mode.toUpperCase()}</span>
            </div>
            <h2>{item.caption?.slice(0, 90) || 'Vídeo sem descrição'}</h2>
            <p>{item.author || 'Autor não informado'} · {item.theme}</p>
            <p className="hint">
              {Object.entries(item.metrics || {}).map(([k, v]) => `${k}: ${v ?? '—'}`).join(' · ') || 'Métricas indisponíveis'}
            </p>
            <p><Flame size={14}/> Score {item.insufficient ? '—' : item.score} · {item.band}</p>
            <div className="pro-actions">
              <a className="button secondary" href={item.url} target="_blank" rel="noreferrer"><ExternalLink size={14}/> Ver original</a>
              <button className="button secondary" onClick={() => { try { navigator.clipboard.writeText(item.url) } catch {} window.open("https://saveclip.app/pt8", "_blank", "noopener") }}>Abrir para baixar</button><button className="button" onClick={() => repost(item)}><Send size={14}/> Enviar arquivo no chat</button>
            </div>
          </section>
        ))}
      </div>
    </>
  )
}

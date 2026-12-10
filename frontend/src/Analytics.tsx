import { useEffect, useState } from 'react'
import { api, date } from './api'

type Video = { video_id: string; title: string; views: number; likes: number; comments: number; url: string; published_at: string; unavailable: boolean }
type Summary = { counts: { published: number; scheduled: number; failed: number; active: number }; days: { date: string; count: number }[]; videos: Video[] }

export function Analytics() {
  const [data, setData] = useState<Summary | null>(null)
  const [error, setError] = useState('')
  useEffect(() => { api<Summary>('/analytics/summary').then(setData).catch(e => setError((e as Error).message)) }, [])
  const max = Math.max(1, ...(data?.days || []).map(d => d.count))
  return (
    <>
      <div className="page-heading"><div><span className="eyebrow muted">DESEMPENHO</span><h1>Analytics<span className="green-period">.</span></h1>
        <p>Publicações, fila e métricas atuais dos vídeos no YouTube.</p></div></div>
      {error && <p className="error" role="alert">{error}</p>}
      <div className="stats-grid">
        {[['Publicados', data?.counts.published], ['Agendados', data?.counts.scheduled], ['Na fila', data?.counts.active], ['Falhas', data?.counts.failed]].map(([label, value]) => (
          <article className="panel stat-card" key={String(label)}><span className="muted">{label}</span><strong>{value ?? '—'}</strong></article>
        ))}
      </div>
      <section className="panel">
        <h2>Publicações nos últimos 14 dias</h2>
        <div style={{ display: 'flex', alignItems: 'flex-end', gap: 8, height: 140 }}>
          {(data?.days || []).map(day => (
            <div key={day.date} title={`${day.date}: ${day.count}`} style={{ flex: 1, display: 'flex', flexDirection: 'column', justifyContent: 'flex-end', alignItems: 'center', height: '100%' }}>
              <div style={{ width: '100%', background: 'var(--green, #4c7a34)', borderRadius: 4, height: `${(day.count / max) * 100}%`, minHeight: day.count ? 6 : 2, opacity: day.count ? 1 : 0.15 }} />
              <small style={{ fontSize: 10 }}>{day.date.slice(8)}</small>
            </div>
          ))}
        </div>
      </section>
      <section className="panel">
        <h2>Últimos vídeos publicados</h2>
        {!data?.videos.length && <p className="hint">Nenhum vídeo publicado ainda.</p>}
        <div className="table-wrap"><table>
          <thead><tr><th>Vídeo</th><th>Views</th><th>Likes</th><th>Comentários</th><th>Publicado</th></tr></thead>
          <tbody>{(data?.videos || []).map(v => <tr key={v.video_id}>
            <td>{v.url ? <a href={v.url} target="_blank" rel="noreferrer">{v.title || v.video_id}</a> : (v.title || v.video_id)}</td>
            <td>{v.unavailable ? '—' : v.views.toLocaleString('pt-BR')}</td>
            <td>{v.unavailable ? '—' : v.likes.toLocaleString('pt-BR')}</td>
            <td>{v.unavailable ? '—' : v.comments.toLocaleString('pt-BR')}</td>
            <td>{date(v.published_at)}</td>
          </tr>)}</tbody>
        </table></div>
        <p className="hint">Métricas via YouTube Data API. CTR e retenção exigem reconectar o canal com o escopo de Analytics.</p>
      </section>
    </>
  )
}

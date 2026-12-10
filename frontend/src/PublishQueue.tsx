import { useEffect, useState } from 'react'
import { LoaderCircle, RefreshCw, X } from 'lucide-react'
import { date } from './api'

type Item = { id: string; position?: number; state: string; stage: string; publish: boolean; error: string; url: string; published_confirmed: boolean; created_at: string; scheduled_at?: string }

const stageLabel: Record<string, string> = {
  queued: 'Na fila', scheduled: 'Agendado', downloading: 'Baixando', downloaded: 'Baixado',
  writing: 'Escrevendo descrição', written: 'Texto pronto', rendering: 'Aplicando marca',
  ready: 'Pronto', publishing: 'Publicando', published: 'Publicado',
  uploaded: 'Enviado (processando)', prepared: 'Prévia aguardando aprovação',
}

export function PublishQueue() {
  const [items, setItems] = useState<Item[]>([])
  const [error, setError] = useState('')
  const load = () => fetch('/api/publish-chat/queue', { credentials: 'same-origin' })
    .then(r => r.ok ? r.json() : Promise.reject(new Error('Falha ao carregar a fila.')))
    .then(d => setItems(d.items)).catch(e => setError(e.message))
  useEffect(() => { load(); const t = setInterval(load, 5000); return () => clearInterval(t) }, [])

  const cancel = async (id: string) => {
    setError('')
    try {
      const res = await fetch(`/api/publish-chat/scheduled/${id}/cancel`, { method: 'POST', credentials: 'same-origin', headers: { 'X-Slax-Request': '1', 'Content-Type': 'application/json' }, body: '{}' })
      if (!res.ok) throw new Error((await res.json().catch(() => ({}))).detail || 'Falha ao cancelar.')
      await load()
    } catch (e) { setError((e as Error).message) }
  }

  const cancelQueue = async (id: string) => {
    setError('')
    try {
      const res = await fetch(`/api/publish-chat/queue/${id}/cancel`, { method: 'POST', credentials: 'same-origin', headers: { 'X-Slax-Request': '1', 'Content-Type': 'application/json' }, body: '{}' })
      if (!res.ok) throw new Error((await res.json().catch(() => ({}))).detail || 'Falha ao cancelar.')
      await load()
    } catch (e) { setError((e as Error).message) }
  }

  const scheduled = items.filter(i => i.state === 'scheduled')
  const active = items.filter(i => ['queued', 'running'].includes(i.state))
  const done = items.filter(i => !['queued', 'running', 'scheduled'].includes(i.state)).slice(-15).reverse()

  const now = new Date()
  const year = now.getFullYear(), month = now.getMonth()
  const firstWeekday = new Date(year, month, 1).getDay()
  const daysInMonth = new Date(year, month + 1, 0).getDate()
  const byDay: Record<number, number> = {}
  scheduled.forEach(i => {
    if (!i.scheduled_at) return
    const d = new Date(i.scheduled_at)
    if (d.getFullYear() === year && d.getMonth() === month) byDay[d.getDate()] = (byDay[d.getDate()] || 0) + 1
  })

  return (
    <>
      <div className="page-heading"><div><span className="eyebrow muted">PUBLICAÇÃO SERIALIZADA</span><h1>Fila de publicação</h1>
        <p>Um vídeo por vez. Agendados entram na hora marcada; o próximo aguarda o atual.</p></div>
        <button className="button secondary" onClick={load}><RefreshCw size={15}/> Atualizar</button></div>
      {error && <p className="error" role="alert">{error}</p>}
      <section className="panel">
        <h2>Calendário de {now.toLocaleDateString('pt-BR', { month: 'long', year: 'numeric' })}</h2>
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(7,1fr)', gap: 4, maxWidth: 520 }}>
          {['D','S','T','Q','Q','S','S'].map((d, i) => <strong key={i} style={{ textAlign: 'center', fontSize: 12 }}>{d}</strong>)}
          {Array.from({ length: firstWeekday }).map((_, i) => <span key={'b' + i} />)}
          {Array.from({ length: daysInMonth }).map((_, i) => {
            const day = i + 1
            const count = byDay[day] || 0
            return <div key={day} title={`${count} agendado(s)`} style={{ border: '1px solid var(--line)', borderRadius: 6, padding: 6, minHeight: 42, background: count ? 'var(--surface-2)' : 'transparent' }}>
              <small>{day}</small>{count > 0 && <div><strong>{count}</strong></div>}
            </div>
          })}
        </div>
      </section>
      <section className="panel">
        <h2>Agendados ({scheduled.length})</h2>
        {!scheduled.length && <p className="hint">Nenhuma publicação agendada.</p>}
        {scheduled.map(i => <article className="pro-card" key={i.id}>
          <h3>{i.scheduled_at ? date(i.scheduled_at) : 'horário indefinido'}</h3>
          <p>{i.publish ? 'Publicação autorizada' : 'Prévia'}</p>
          <button className="button secondary" onClick={() => cancel(i.id)}><X size={14}/> Cancelar agendamento</button>
        </article>)}
      </section>
      <section className="panel">
        <h2>Em andamento ({active.length})</h2>
        {!active.length && <p className="hint">Nenhum vídeo na fila agora.</p>}
        {active.map(i => <article className="pro-card" key={i.id}>
          <h3>#{i.position} · {i.stage === 'publishing' ? <><LoaderCircle className="spin" size={15}/> Publicando</> : stageLabel[i.stage] || i.stage}</h3>
          <p>{i.publish ? 'Publicação autorizada' : 'Prévia — aguardando aprovação'} · criado em {date(i.created_at)}</p>
          {i.error && <p className="error">{i.error}</p>}
          {i.state !== 'scheduled' && i.stage !== 'publishing' && <button className="button secondary" onClick={() => cancelQueue(i.id)}>Cancelar</button>}
        </article>)}
      </section>
      <section className="panel">
        <h2>Histórico recente</h2>
        {done.map(i => <article className="pro-card" key={i.id}>
          <h3>{stageLabel[i.stage] || i.stage} · {i.state}</h3>
          <p>{date(i.created_at)}{i.published_confirmed ? ' · confirmado' : ''}</p>
          {i.url && <a className="button secondary" href={i.url} target="_blank" rel="noreferrer">Abrir vídeo</a>}
          {i.error && <p className="error">{i.error}</p>}
        </article>)}
      </section>
    </>
  )
}

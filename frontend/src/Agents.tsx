import { useEffect, useState } from 'react'
import { Bot, LoaderCircle, Play } from 'lucide-react'
import { api, date } from './api'

type Role = { id: string; label: string }
type Run = {
  id: string; role: string; task: string; output: Record<string, unknown>
  engine: string; status: string; error: string; cost_micro_usd: number; created_at: string
}

export function Agents() {
  const [roles, setRoles] = useState<Role[]>([])
  const [role, setRole] = useState('marketing')
  const [task, setTask] = useState('')
  const [context, setContext] = useState('')
  const [runs, setRuns] = useState<Run[]>([])
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  const load = async () => {
    const [r, h] = await Promise.all([api<{ roles: Role[] }>('/agents/roles'), api<{ runs: Run[] }>('/agents/runs')])
    setRoles(r.roles); setRuns(h.runs)
  }
  useEffect(() => { load().catch(e => setError((e as Error).message)) }, [])

  const run = async () => {
    setBusy(true); setError('')
    try {
      const row = await api<Run>('/agents/run', { role, task, context })
      setRuns(prev => [row, ...prev])
      if (row.status !== 'done') setError(row.error || 'O agente não concluiu. Nenhuma alteração foi feita.')
    } catch (e) { setError((e as Error).message) } finally { setBusy(false) }
  }

  return (
    <>
    <div className="page-heading">
      <div><span className="eyebrow muted">EQUIPE DE AGENTES</span><h1>Agentes de IA</h1>
        <p>Papéis especializados que analisam e propõem. Nenhum agente executa deploy, publica ou altera arquivos sem aprovação humana.</p></div>
    </div>
    {error && <p className="error" role="alert">{error}</p>}
    <div className="pro-grid">
      <section className="panel settings-panel">
        <h2><Bot size={16}/> Novo trabalho</h2>
        <label>Agente<select value={role} onChange={e => setRole(e.target.value)} aria-label="Papel do agente">
          {roles.map(r => <option key={r.id} value={r.id}>{r.label}</option>)}
        </select></label>
        <label>Tarefa<textarea value={task} onChange={e => setTask(e.target.value)} rows={4} placeholder="Ex.: criar campanha de lançamento do R4DAR para YouTube Shorts" /></label>
        <label>Contexto (dados, links, trechos)<textarea value={context} onChange={e => setContext(e.target.value)} rows={5} placeholder="Cole aqui o contexto que o agente pode usar." /></label>
        <button className="button" disabled={busy || task.trim().length < 3} onClick={run}>
          {busy ? <LoaderCircle className="spin" size={15}/> : <Play size={15}/>} Executar agente
        </button>
        <p className="hint">Usa o motor de IA escolhido na barra superior. O resultado é uma proposta para revisão.</p>
      </section>
      <section className="panel settings-panel">
        <h2>Histórico</h2>
        {!runs.length && <p className="hint">Nenhuma execução ainda.</p>}
        {runs.map(row => (
          <details key={row.id} className="pro-card">
            <summary>{row.role} · {row.status} · {date(row.created_at)}</summary>
            <p>{row.engine} · custo {row.cost_micro_usd} micro-US$</p>
            {row.error && <p className="error">{row.error}</p>}
            <pre style={{ whiteSpace: 'pre-wrap', fontSize: 12 }}>{JSON.stringify(row.output, null, 2)}</pre>
          </details>
        ))}
      </section>
    </div>
    </>
  )
}

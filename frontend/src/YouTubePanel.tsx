import { useCallback, useEffect, useState } from 'react'
import { LoaderCircle, PlayCircle, Upload } from 'lucide-react'
import { api, date } from './api'

type Status = {
  enabled: boolean
  connection: { status: string; channel: string; handle: string; mode: string; official_api: boolean; real: boolean }
  channel_expected: { name: string; handle: string }
  uploads: number
  quota: { daily_units: number; upload_units: number; used_today: number }
  real_publish_enabled: boolean
}
type UploadRow = {
  id: string
  title: string
  description: string
  tags: string[]
  state: string
  receipt: Record<string, unknown>
  published: boolean
  real: boolean
}
const states: Record<string, string> = {
  prepared: 'Preparado (não enviado)',
  simulated_published: 'Enviado (simulado)',
  cancelled: 'Cancelado',
}

export function YouTubePanel({ admin }: { admin: boolean }) {
  const [status, setStatus] = useState<Status | null>(null)
  const [uploads, setUploads] = useState<UploadRow[]>([])
  const [busy, setBusy] = useState('')
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')

  const load = useCallback(async () => {
    const [s, u] = await Promise.all([
      api<Status>('/youtube/status'),
      api<{ uploads: UploadRow[] }>('/youtube/uploads'),
    ])
    setStatus(s)
    setUploads(u.uploads)
  }, [])

  useEffect(() => {
    load().catch((e) => setError((e as Error).message))
  }, [load])

  const run = async (key: string, work: () => Promise<unknown>, message: string) => {
    setBusy(key)
    setError('')
    try {
      await work()
      setNotice(message)
      await load()
    } catch (e) {
      setError((e as Error).message)
    } finally {
      setBusy('')
    }
  }

  const connect = () =>
    run(
      'connect',
      async () => {
        const begin = await api<{ state: string }>('/youtube/connections/begin', {})
        await api('/youtube/connections/callback', {
          state: begin.state,
          code: 'mock-youtube-code-' + Date.now(),
          channel_name: 'R4DAR',
          channel_handle: '@r4darbrasil',
        })
      },
      'Canal R4DAR conectado em modo simulado.',
    )

  const prepare = () =>
    run(
      'prepare',
      () =>
        api('/youtube/uploads', {
          key: 'painel-' + Date.now(),
          title: 'Amostra R4DAR — revisão pendente',
          description: 'Vídeo sintético de demonstração; nenhuma publicação real.',
          tags: ['R4DAR', 'teste'],
          video_ref: 'phase46/videos/fast_news.mp4',
        }),
      'Upload preparado; nada foi enviado ao YouTube.',
    )

  const dispatch = (row: UploadRow) =>
    run(
      'dispatch-' + row.id,
      () => api(`/youtube/uploads/${row.id}/dispatch`, {}),
      'Envio simulado registrado (privado, sem publicação real).',
    )

  const connected = status?.connection.status === 'connected'
  return (
    <section className="panel pro-card">
      <h2>R4DAR / YouTube</h2>
      <p>
        Canal <strong>{status?.channel_expected.name || 'R4DAR'}</strong> ·{' '}
        {status?.channel_expected.handle || '@r4darbrasil'} · integração <strong>simulada</strong>.
        Nenhum upload real é executado e nenhum token do Google é solicitado.
      </p>
      {error && <div className="error" role="alert">{error}</div>}
      {notice && <div className="success" role="status">{notice}</div>}
      <p>
        Status:{' '}
        <span className="badge"><i />{connected ? 'Conectado (simulado)' : 'Não configurado'}</span>{' '}
        · Modo: <strong>MOCK</strong> · API oficial: não
      </p>
      <p>
        Quota: {status?.quota.upload_units ?? 1600} unidades por upload · usado hoje{' '}
        {status?.quota.used_today ?? 0}/{status?.quota.daily_units ?? 10000}
      </p>
      <div className="pro-actions">
        {admin ? (
          <>
            <button className="button secondary" disabled={!!busy} onClick={connect}>
              {busy === 'connect' ? <LoaderCircle className="spin" size={15} /> : <PlayCircle size={15} />} Conectar YouTube (simulado)
            </button>
            <button className="button" disabled={!!busy || !connected} onClick={prepare}>
              <Upload size={15} /> Preparar publicação (simulado)
            </button>
          </>
        ) : (
          <span className="hint">Somente administradores conectam o canal.</span>
        )}
      </div>
      {uploads.length > 0 && (
        <div className="table-wrap">
          <table>
            <thead>
              <tr><th>Título</th><th>Estado</th><th>Recibo</th><th /></tr>
            </thead>
            <tbody>
              {uploads.map((row) => (
                <tr key={row.id}>
                  <td>{row.title}<small className="table-sub">{row.tags.join(' ')}</small></td>
                  <td>{states[row.state] || row.state}</td>
                  <td>{row.receipt && row.receipt.external_id ? String(row.receipt.external_id) : '—'} · {row.real ? 'REAL' : 'mock'}</td>
                  <td>
                    {row.state === 'prepared' && admin && (
                      <button className="button secondary" disabled={!!busy} onClick={() => dispatch(row)}>
                        Despachar (simulado)
                      </button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      <p className="hint">Última atualização: {status ? date(new Date().toISOString()) : '—'}</p>
    </section>
  )
}

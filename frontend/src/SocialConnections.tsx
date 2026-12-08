import { useCallback, useEffect, useState } from 'react'
import { Link2, LoaderCircle, RefreshCw, ShieldAlert, Unplug } from 'lucide-react'
import { api, date } from './api'

type Capabilities = {
  platform: string
  label: string
  max_caption: number
  max_title: number
  media: string
  scopes: string[]
  official: boolean
  reason: string
  real_publish_enabled: boolean
}
type Connection = {
  platform: string
  label: string
  status: string
  account: string
  scopes: string[]
  expires_at: string | null
  last_error: string | null
  capabilities: Capabilities
  real_publish_enabled: boolean
  official_api: boolean
  limitations: string[]
}
type Publication = {
  id: string
  platform: string
  title: string
  caption: string
  state: string
  scheduled_at: string | null
  receipt: Record<string, unknown>
  published: boolean
  real: boolean
}
const statusLabel: Record<string, string> = {
  not_configured: 'Não configurado',
  awaiting_authorization: 'Aguardando autorização',
  connected: 'Conectado (simulado)',
  insufficient_permission: 'Permissão insuficiente',
  expired: 'Credencial expirada',
  error: 'Erro de integração',
  unavailable: 'Indisponível',
}
const states: Record<string, string> = {
  ready: 'Pronta para envio simulado',
  scheduled: 'Agendada',
  simulated_published: 'Enviada (simulada)',
  cancelled: 'Cancelada',
  failed: 'Falhou',
}

export function SocialConnections({ admin }: { admin: boolean }) {
  const [items, setItems] = useState<Connection[]>([])
  const [publications, setPublications] = useState<Publication[]>([])
  const [error, setError] = useState('')
  const [busy, setBusy] = useState('')
  const [notice, setNotice] = useState('')

  const load = useCallback(async () => {
    const [connections, list] = await Promise.all([
      api<{ connections: Connection[] }>('/social/connections'),
      api<{ publications: Publication[] }>('/social/publications'),
    ])
    setItems(connections.connections)
    setPublications(list.publications)
  }, [])

  useEffect(() => {
    load().catch((e) => setError((e as Error).message))
  }, [load])

  const action = async (key: string, work: () => Promise<unknown>, message: string) => {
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

  const connect = (item: Connection) =>
    action(
      'connect-' + item.platform,
      async () => {
        const begin = await api<{ state: string }>(`/social/connections/${item.platform}/begin`, {})
        await api(`/social/connections/${item.platform}/callback`, {
          state: begin.state,
          code: 'mock-authorization-code-' + Date.now(),
          account_label: 'Conta simulada',
        })
      },
      `${item.label}: conexão simulada registrada.`,
    )

  const disconnect = (item: Connection) =>
    action(
      'disconnect-' + item.platform,
      () => api(`/social/connections/${item.platform}/disconnect`, {}),
      `${item.label}: conexão removida e token descartado.`,
    )

  const createPublication = async (form: HTMLFormElement) => {
    const raw = Object.fromEntries(new FormData(form)) as Record<string, string>
    await action(
      'publish',
      async () => {
        const created = await api<Publication>('/social/publications', {
          key: `painel-${Date.now()}`,
          platform: raw.platform,
          title: raw.title,
          caption: raw.caption,
          media_ref: raw.media_ref,
          rights: raw.rights,
        })
        await api(`/social/publications/${created.id}/dispatch`, {})
      },
      'Publicação executada em modo simulado; nada foi enviado às redes.',
    )
    form.reset()
  }

  return (
    <>
      <section className="panel pro-card">
        <h2>Painel de conexões</h2>
        <p>
          OAuth e publicação <strong>simulados</strong>. Nenhum token real é solicitado ou armazenado;
          as APIs oficiais continuam pendentes de documentação, credenciais e homologação.
        </p>
        {error && <div className="error" role="alert">{error}</div>}
        {notice && <div className="success" role="status">{notice}</div>}
        <div className="pro-grid">
          {items.map((item) => (
            <article className="pro-card" key={item.platform}>
              <h3>{item.label}</h3>
              <p>
                <span className="badge">
                  <i />
                  {statusLabel[item.status] || item.status}
                </span>
              </p>
              <p>Conta: {item.account || 'nenhuma'}</p>
              <p>Permissões: {item.scopes.length ? item.scopes.join(', ') : 'nenhuma'}</p>
              <p>Expira: {item.expires_at ? date(item.expires_at) : '—'}</p>
              <p>Mídia: {item.capabilities.media} · limite de texto {item.capabilities.max_caption}</p>
              <p className="hint">{item.limitations.join(' · ')}</p>
              {item.last_error && <p className="error"><ShieldAlert size={14} /> {item.last_error}</p>}
              <div className="pro-actions">
                {admin ? (
                  <>
                    <button
                      className="button secondary"
                      disabled={!!busy}
                      onClick={() => connect(item)}
                    >
                      {busy === 'connect-' + item.platform ? (
                        <LoaderCircle className="spin" size={15} />
                      ) : (
                        <Link2 size={15} />
                      )}{' '}
                      Conectar (simulado)
                    </button>
                    <button
                      className="button secondary"
                      disabled={!!busy || item.status === 'not_configured'}
                      onClick={() => disconnect(item)}
                    >
                      <Unplug size={15} /> Desconectar
                    </button>
                  </>
                ) : (
                  <span className="hint">Somente administradores conectam contas.</span>
                )}
              </div>
            </article>
          ))}
        </div>
      </section>

      <section className="panel pro-card">
        <h2>Fluxo de publicação simulada</h2>
        <p>
          Valida formato, permissão e direitos e registra recibo <strong>mock</strong>. Nenhuma
          publicação real é executada e resultado incerto não autoriza reenvio.
        </p>
        <form
          className="pro-form"
          onSubmit={(e) => {
            e.preventDefault()
            createPublication(e.currentTarget)
          }}
        >
          <label>
            Rede
            <select name="platform" required>
              {items.map((item) => (
                <option value={item.platform} key={item.platform}>
                  {item.label}
                </option>
              ))}
            </select>
          </label>
          <label>
            Título
            <input name="title" required minLength={5} maxLength={300} defaultValue="Teste sintético" />
          </label>
          <label>
            Legenda
            <textarea
              name="caption"
              required
              minLength={5}
              maxLength={5000}
              defaultValue="Conteúdo sintético de teste, sem notícia real."
            />
          </label>
          <label>
            Referência da mídia
            <input name="media_ref" required defaultValue="media/fixture.mp4" />
          </label>
          <label>
            Direitos
            <select name="rights" required>
              <option value="synthetic">Sintético</option>
              <option value="own">Próprio</option>
              <option value="licensed">Licenciado</option>
            </select>
          </label>
          <button className="button" disabled={!admin || !!busy}>
            <RefreshCw size={15} /> Publicar (simulado)
          </button>
        </form>
        {publications.length > 0 && (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Rede</th>
                  <th>Título</th>
                  <th>Estado</th>
                  <th>Recibo</th>
                </tr>
              </thead>
              <tbody>
                {publications.map((row) => (
                  <tr key={row.id}>
                    <td>{row.platform}</td>
                    <td>{row.title}</td>
                    <td>{states[row.state] || row.state}</td>
                    <td>
                      {row.receipt && row.receipt.external_id
                        ? String(row.receipt.external_id)
                        : '—'}
                      {row.published || row.real ? ' · REAL' : ' · mock'}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </>
  )
}

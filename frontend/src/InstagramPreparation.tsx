import { useEffect, useState } from 'react'
import { api } from './api'

type Preparation = { connected: false; connect_enabled: false; publish_enabled: false; owner_reported_context: { account_type: string; category: string; verification: string }; missing_dependencies: string[]; scopes_granted: string[]; callback_registered_or_active: boolean }
const labels: Record<string, string> = {
  meta_developer_registration: 'Cadastro Meta for Developers: temporariamente bloqueado por segurança',
  app_id: 'App ID: indisponível', app_secret: 'App Secret: indisponível', access_token: 'Token de acesso: indisponível',
  app_permissions_and_review: 'Permissões e revisão do aplicativo: pendentes',
  meta_contract_revalidation_and_live_transport: 'OAuth e cofre implementados para mocks; contrato e transporte real pendentes',
}

export function InstagramPreparation() {
  const [data, setData] = useState<Preparation | null>(null), [error, setError] = useState('')
  useEffect(() => { let live = true; api<Preparation>('/instagram/preparation').then(r => live && setData(r)).catch(e => live && setError(e.message)); return () => { live = false } }, [])
  return <section className="panel pro-card" aria-label="Preparação do Instagram"><span className="eyebrow muted">INTEGRAÇÃO INICIAL</span><h2>Instagram</h2><p><strong>Não conectado · preparação sem acesso à conta</strong></p>{error && <p role="alert" className="error">{error}</p>}{data ? <><p>Conta Empresa e categoria “{data.owner_reported_context.category}” informadas pelo proprietário. Ainda não verificadas pela API.</p><h3>Dependências para conectar futuramente</h3><ul>{data.missing_dependencies.map(d => <li key={d}>{labels[d] || 'Dependência pendente'}</li>)}</ul><p>Permissões concedidas: nenhuma. Métricas da conta: indisponíveis.</p><p>Não é necessário informar sua senha do Instagram aqui. Não envie App Secret ou tokens pelo chat ou pelos formulários editoriais.</p><div className="pro-actions"><button className="button secondary" disabled>Conectar Instagram</button><button className="button secondary" disabled>Reconectar Instagram</button></div><div className="soft-note">Conexão, coleta e publicação permanecem bloqueadas. A aprovação de um rascunho não libera envio externo.</div><h3>Escopo planejado</h3><p>Começar pela conta profissional autorizada. A API não está sendo tratada como acesso irrestrito a todos os vídeos públicos do Instagram. Métricas e descoberta dependerão das permissões efetivamente disponíveis.</p></> : !error && <p role="status">Conferindo preparação…</p>}</section>
}

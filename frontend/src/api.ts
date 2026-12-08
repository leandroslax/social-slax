export type User = { id: string; name: string; email: string; role: 'admin' | 'editor' | 'viewer'; active: boolean }
export type Brief = { id: string; title: string; summary: string; category: string; sources: string[]; status: string; risk: string; verification_notes: string; version: number; created_at: string; updated_at: string }
export type Preferences = { brand_name: string; editorial_tone: string; categories: string[]; timezone: string; autonomous: boolean }
export type Dashboard = { briefs: Record<string, number>; total: number; published: number; connected_accounts: number; recent: Brief[]; services: Record<string, string> }
export type AuditEvent = { id: string; action: string; actor: string; created_at: string; target_id: string; details: Record<string, unknown> }

let activeWorkspace: string | null = null
export function setWorkspace(id: string | null) { activeWorkspace = id }
export function workspaceHeaders(): Record<string,string> { return activeWorkspace ? { 'X-Slax-Workspace': activeWorkspace } : {} }

export function apiErrorMessage(payload: unknown, fallback = 'Confira os campos e tente novamente.'): string {
  const detail = typeof payload === 'string' ? payload : payload && typeof payload === 'object' && 'detail' in payload ? (payload as {detail: unknown}).detail : undefined
  const messages: Record<string, string> = {
    supported_public_video_link_required: 'Informe um link de vídeo válido do TikTok, Instagram ou Facebook.',
    media_validation_tools_required: 'A validação de vídeo está indisponível neste ambiente. Tente novamente quando as ferramentas locais estiverem disponíveis.',
    ffprobe_required_for_media_validation: 'A ferramenta local de validação de vídeo está indisponível.',
    media_probe_failed: 'Não foi possível validar o vídeo. Confira se o arquivo é um MP4 válido.',
    media_probe_timeout: 'A validação do vídeo excedeu o tempo limite. Tente um arquivo menor.',
    invalid_media_format_or_metadata: 'Formato ou metadados de vídeo inválidos. Selecione um arquivo de vídeo compatível.',
    workspace_media_quota: 'O espaço disponível neste perfil foi atingido. Remova arquivos que não utiliza antes de enviar novos vídeos.',
    duration_limit_180_seconds: 'Este perfil aceita vídeos de até três minutos.',
    video_resolution_limit: 'Envie um vídeo de até 1080p.',
    media_import_failed: 'Não foi possível importar o vídeo. Tente novamente.',
    file_too_large: 'O arquivo excede o tamanho permitido. Selecione um vídeo menor.',
    render_failed: 'Não foi possível processar o vídeo. Confira o arquivo e tente novamente.',
    render_timeout: 'O processamento do vídeo excedeu o tempo limite. Tente novamente.',
    rights_required_before_download: 'Confirme os direitos de uso antes de baixar o vídeo.',
    approval_required_before_download: 'Aprovação humana necessária antes de baixar o vídeo.',
    real_render_required_before_download: 'Gere um arquivo real antes de baixar o vídeo final.',
    media_file_unavailable: 'O arquivo de mídia está indisponível. Gere uma nova versão.',
    invalid_media_path: 'O arquivo de mídia está indisponível.',
    ffmpeg_required_for_render: 'A ferramenta local de processamento de vídeo está indisponível.',
    ffmpeg_required_for_watermark_only: 'A ferramenta local necessária para aplicar a marca está indisponível.',
    render_required_before_approval: 'Conclua o processamento do vídeo antes de aprovar.',
    rights_required_before_approval: 'Confirme os direitos de uso antes de aprovar o vídeo.',
    approval_required_before_export: 'Aprovação humana necessária antes de exportar o vídeo.',
    rights_required_before_export: 'Confirme os direitos de uso antes de exportar o vídeo.',
    watermark_font_unavailable: 'A fonte necessária para aplicar a marca está indisponível.',
  }
    const validation = Array.isArray(detail) ? detail.slice(0, 5).map((issue: { loc?: unknown[]; type?: string }) => {
      const field = issue.loc?.filter(part => typeof part === 'string' && !['body', 'query', 'path'].includes(part)).join('.') || 'campo'
      const safeField = field.replace(/[^a-zA-Z0-9_.-]/g, '').slice(0, 80)
      const reason = issue.type?.includes('missing') ? 'obrigatório' : issue.type?.includes('too_short') ? 'valor muito curto' : issue.type?.includes('too_long') ? 'valor muito longo' : 'valor inválido'
      return `${safeField}: ${reason}`
    }).join('; ') : ''

  if (typeof detail === 'string') return messages[detail] || (/^[a-z][a-z0-9_]+$/.test(detail) ? fallback : detail)
  return validation || fallback
}

export async function api<T>(path: string, data?: unknown, method = 'POST', signal?: AbortSignal): Promise<T> {
  if (['/auth/login','/auth/bootstrap'].includes(path)) activeWorkspace=null
  const response = await fetch('/api' + path, {
    signal, credentials: 'same-origin', method: data === undefined ? 'GET' : method,
    headers: data === undefined ? workspaceHeaders() : { ...workspaceHeaders(), 'Content-Type': 'application/json', 'X-Slax-Request': '1' },
    body: data === undefined ? undefined : JSON.stringify(data),
  })
  if (!response.ok) {
    if (response.status === 401 && !path.startsWith('/auth/')) window.dispatchEvent(new Event('slax:expired'))
    const body = await response.json().catch(() => ({}))
    if (body.code === 'workspace_context_changed') window.location.reload()
    throw new Error(apiErrorMessage(body))
  }
  if (path === '/auth/logout') activeWorkspace=null
  return response.status === 204 ? undefined as T : response.json()
}

export const labels: Record<string, string> = { draft: 'Rascunho', in_review: 'Em revisão', approved: 'Aprovada', rejected: 'Rejeitada' }
export const roles: Record<string, string> = { admin: 'Administrador', editor: 'Editor', viewer: 'Leitor' }
export function date(value: string) { return new Intl.DateTimeFormat('pt-BR', { dateStyle: 'short', timeStyle: 'short', timeZone: 'America/Sao_Paulo' }).format(new Date(value)) }

import { useCallback, useEffect, useRef, useState } from 'react'
import { api } from './api'
import { GenerationPanel } from './GenerationPanel'

type Scene = { visual_provider?: string; caption_text?: string; local_asset_id?: string; id: string; start: number; end: number; role: string; narration: string; visual_brief: string; evidence_ids: string[]; movement: string; transition: string; caption_style: string; media_kind?: string; claims?: { text: string; kind: string; evidence_ids: string[] }[]; assets: unknown[] }
type Content = { voice_profile?: string; soundtrack?: string; sound_effects?: boolean; duration_seconds: number; mode: string; voice: string; speed: number; scenes: Scene[]; adjustment_notes: string; template_id?: string; style?: string; platform?: string }
type Analysis = { score: number; disclaimer: string; signals: { id: string; passed: boolean; explanation: string }[] }
type Run = { id: string; state: string; error: string | null; output: { pipeline_kind?: string; editorial_state?: string; retention?: Analysis; trace?: { stage: string; duration_ms: number }[]; editorial_memory?: { related: unknown[] }; quality?: { issues: string[] }; metrics?: { processing_ms: number; billed_micro_usd: number } }; reviews?: { action: string; notes: string }[] }
type Plan = { id: string; revision: number; parent_id: string | null; content: Content; stale: boolean; retention?: Analysis; journalism?: { claims: { scene_id: string; issues: string[] }[] }; quality: { issues: string[] }; runs: Run[] }
type Catalog = { topics: { id: string; label: string }[]; styles: { id: string; label: string }[] }
type Capabilities = { voices: { id: string; label: string }[]; cost_scenarios: { mode: string; estimated_micro_usd: number | null; assumptions: string }[] }
type Source = { id: string; source: string; url: string }
const modes: Record<string, string> = { economic: 'Econômica', hybrid: 'Híbrida', premium: 'Premium' }
const issues: Record<string, string> = { sources_not_human_verified: 'Fontes sem confirmação humana', simulated_media: 'Mídia simulada; não existe arquivo real', unverified_usage_rights: 'Licenças e autorizações pendentes', visual_relevance_not_reviewed: 'Pertinência visual não revisada', actual_media_not_measured: 'Áudio/vídeo real não medido', missing_relevant_visuals: 'Cenas sem mídia relevante', insufficient_visual_coverage: 'Cobertura visual insuficiente', text_only_composition: 'Composição apenas textual', speech_too_dense: 'Narração densa para o tempo da cena', unknown_evidence: 'Referência desconhecida' }

function timeline(scenes: Scene[], target: number, fixed = -1, seconds = 0): Scene[] {
  if (fixed >= 0 && (!Number.isFinite(seconds) || seconds <= 0)) throw Error('Informe uma duração positiva.')
  const weights = scenes.map(s => s.end - s.start)
  weights[0] = Math.min(3, fixed === 0 ? seconds : weights[0])
  if (fixed > 0) weights[fixed] = seconds
  const flexible = weights.map((_, i) => i).filter(i => i !== 0 && i !== fixed)
  const available = target - weights[0] - (fixed > 0 ? weights[fixed] : 0)
  if (available < flexible.length * .25) throw Error('Duração incompatível com as demais cenas.')
  const sum = flexible.reduce((n, i) => n + weights[i], 0)
  for (const i of flexible) weights[i] = available * weights[i] / sum
  let cursor = 0
  return scenes.map((s, i) => { const start = cursor; cursor = i === scenes.length - 1 ? target : Math.round((cursor + weights[i]) * 1000) / 1000; return { ...s, start, end: cursor, role: i === 0 ? 'hook' : i === scenes.length - 1 ? 'closing' : 'development' } })
}

export function SceneWorkshop({ productionId, productionVersion, editable, canReview = false, sources = [] }: { productionId: string; productionVersion: number; editable: boolean; canReview?: boolean; sources?: Source[] }) {
  const [plans, setPlans] = useState<Plan[]>([]), [cap, setCap] = useState<Capabilities | null>(null), [catalog, setCatalog] = useState<Catalog | null>(null)
  const [selected, setSelected] = useState(''), [busy, setBusy] = useState(false), [error, setError] = useState(''), [draft, setDraft] = useState<Content | null>(null)
  const [mode, setMode] = useState('economic'), [duration, setDuration] = useState(45), [voice, setVoice] = useState('mock:pt-BR-journalistic')
  const [template, setTemplate] = useState('general'), [style, setStyle] = useState('journalistic'), [platform, setPlatform] = useState('instagram'), [count, setCount] = useState(6)
  const [notes, setNotes] = useState(''), [compare, setCompare] = useState(''), [memory, setMemory] = useState<number | null>(null)
  // O plano precisa do valor do clique, mesmo que o React ainda não tenha
  // commitado o onChange do estilo/quantidade.
  const countRef = useRef(6)
  const styleRef = useRef<HTMLSelectElement>(null)
  const templateRef = useRef<HTMLSelectElement>(null)
  const modeRef = useRef<HTMLSelectElement>(null)
  const durationRef = useRef<HTMLSelectElement>(null)
  const voiceRef = useRef<HTMLSelectElement>(null)
  const platformRef = useRef<HTMLSelectElement>(null)
  const countInputRef = useRef<HTMLInputElement>(null)
  const chooseCount = (value: number) => { countRef.current = value; setCount(value) }
  const load = useCallback(async () => {
    const [p, c, t] = await Promise.all([api<Plan[]>(`/audiovisual/productions/${productionId}/plans`), api<Capabilities>('/audiovisual/capabilities'), api<Catalog>('/audiovisual/templates')]); setPlans(p); setCap(c); setCatalog(t)
  }, [productionId])
  useEffect(() => { load().catch(e => setError(e.message)) }, [load])
  const plan = plans.find(p => p.id === selected) || plans[0]
  useEffect(() => { setDraft(plan ? structuredClone(plan.content) : null) }, [plan?.id]) // Polling must not overwrite unsaved editing.
  const editing = draft || plan?.content
  const pending = plans.some(p => p.runs.some(r => ['queued', 'running'].includes(r.state)))
  useEffect(() => { if (!pending) return; const timer = setInterval(() => load().catch(e => setError(e.message)), 3000); return () => clearInterval(timer) }, [pending, load])
  const action = async (fn: () => Promise<void>) => { setBusy(true); setError(''); try { await fn(); await load() } catch (e) { setError((e as Error).message) } finally { setBusy(false) } }
  const change = (index: number, patch: Partial<Scene>) => { if (!editing) return; setDraft({ ...editing, scenes: editing.scenes.map((s, i) => i !== index ? s : { ...s, ...patch, ...(patch.narration ? { claims: [{ text: patch.narration, kind: 'fact', evidence_ids: s.evidence_ids }] } : {}) }) }) }
  const move = (index: number, direction: number) => { if (!editing) return; const scenes = [...editing.scenes]; [scenes[index], scenes[index + direction]] = [scenes[index + direction], scenes[index]]; setDraft({ ...editing, scenes: timeline(scenes, editing.duration_seconds) }) }
  const previous = plans.find(p => p.id === compare)
  return <section className="scene-workshop" aria-label="Planejamento audiovisual">
    <h3>Planejamento audiovisual · preparação</h3>
    <p className="section-description">Fase 3.2: planejamento, simulação e testes locais isolados. APIs pagas e inferência real bloqueadas. Players acima pertencem ao motor anterior.</p>
    {error && <div className="error" role="alert">{error}</div>}
    <div className="form-row"><label>Template editorial<select ref={templateRef} value={template} onChange={e => setTemplate((e.target as HTMLSelectElement).value)}>{catalog?.topics.map(t => <option value={t.id} key={t.id}>{t.label}</option>)}</select></label><label>Estilo narrativo<select ref={styleRef} value={style} onChange={e => { const v = (e.target as HTMLSelectElement).value; setStyle(v); chooseCount(v === 'dynamic' ? 8 : 6) }}>{catalog?.styles.map(t => <option value={t.id} key={t.id}>{t.label}</option>)}</select></label></div>
    <div className="form-row"><label>Plataforma planejada<select ref={platformRef} value={platform} onChange={e => setPlatform((e.target as HTMLSelectElement).value)}><option value="instagram">Instagram Reels</option><option value="tiktok">TikTok</option><option value="youtube_shorts">YouTube Shorts</option></select></label><label>Quantidade de cenas<input ref={countInputRef} type="number" min={3} max={12} value={count} onChange={e => chooseCount(Number((e.target as HTMLInputElement).value))}/></label></div>
    <div className="form-row"><label>Modalidade de planejamento<select ref={modeRef} value={mode} onChange={e => setMode((e.target as HTMLSelectElement).value)}>{Object.entries(modes).map(([id, label]) => <option value={id} key={id}>{label}</option>)}</select></label><label>Duração do planejamento<select ref={durationRef} value={duration} onChange={e => setDuration(Number((e.target as HTMLSelectElement).value))}>{[15, 30, 45, 60].map(n => <option key={n} value={n}>{n} segundos</option>)}</select></label></div>
    <label>Voz preparada<select ref={voiceRef} value={voice} onChange={e => setVoice((e.target as HTMLSelectElement).value)}>{cap?.voices.map(v => <option key={v.id} value={v.id}>{v.label}</option>)}</select></label>
    <button type="button" className="button secondary" disabled={!editable || busy} onClick={() => action(async () => { const dom = (r: { current: HTMLSelectElement | null }) => r.current?.value; const chosenStyle = dom(styleRef) || style; const chosenCount = chosenStyle === 'dynamic' ? 8 : Number(countInputRef.current?.value || countRef.current); const p = await api<Plan>(`/audiovisual/productions/${productionId}/plans`, { production_version: productionVersion, mode: dom(modeRef) || mode, duration_seconds: Number(dom(durationRef) || duration), voice: dom(voiceRef) || voice, template_id: dom(templateRef) || template, style: chosenStyle, platform: dom(platformRef) || platform, scene_count: chosenCount }); setSelected(p.id) })}>Preparar plano de cenas</button>
    <button type="button" className="button secondary" onClick={() => action(async () => { const r = await api<{ related: unknown[] }>(`/audiovisual/productions/${productionId}/memory`); setMemory(r.related.length) })}>Consultar memória editorial</button>
    {memory !== null && <p>{memory} relação(ões) com versões/produções anteriores. Repetições e possíveis atualizações exigem avaliação editorial.</p>}
    {plans.length > 0 && <label>Histórico de planejamentos<select value={plan?.id || ''} onChange={e => setSelected(e.target.value)}>{plans.map(p => <option key={p.id} value={p.id}>Revisão {p.revision} · {p.content.duration_seconds}s · {p.content.style || 'journalistic'}{p.stale ? ' · desatualizada' : ''}</option>)}</select></label>}
    {plan && editing && <><p className="radar-warning">{plan.stale ? 'Plano desatualizado: prepare novo plano.' : 'Plano estrutural sujeito a revisão. Direitos e qualidade real não foram comprovados.'}</p>
      <div className="scene-timeline" role="img" aria-label="Timeline do planejamento">{editing.scenes.map((s, i) => <span key={s.id} style={{ flexGrow: s.end - s.start }} title={`${s.start}–${s.end}s`}>{i + 1}</span>)}</div>
      <label>Comparar com revisão<select value={compare} onChange={e => setCompare(e.target.value)}><option value="">Selecione uma revisão</option>{plans.filter(p => p.id !== plan.id).map(p => <option key={p.id} value={p.id}>Revisão {p.revision}</option>)}</select></label>
      {previous && <div className="scene-comparison"><strong>Comparação: revisão {previous.revision} → {plan.revision}</strong>{editing.scenes.map((s, i) => { const old = previous.content.scenes.find(o => o.id === s.id); return <p key={s.id}>Cena {i + 1}: {!old ? 'nova' : JSON.stringify(old) === JSON.stringify(s) ? 'sem alterações' : 'alterada'} · anterior: {old?.narration || '—'} · atual: {s.narration}</p> })}</div>}
      {plan.retention && <details><summary>Retenção estrutural: {plan.retention.score}/100 — heurística</summary><p>{plan.retention.disclaimer}</p>{plan.retention.signals.map(s => <p key={s.id}>{s.passed ? '✓' : 'Ajustar'} · {s.explanation}</p>)}</details>}
      <div className="form-row"><label>Perfil de voz do teste<select value={editing.voice_profile || 'mock-pt-br-female'} disabled={!editable} onChange={e => setDraft({ ...editing, voice_profile: e.target.value })}><option value="mock-pt-br-female">PT-BR feminina · simulada/local sintética</option><option value="mock-pt-br-male">PT-BR masculina · simulada/local sintética</option></select></label><label>Trilha preparada<select value={editing.soundtrack || 'none'} disabled={!editable} onChange={e => setDraft({ ...editing, soundtrack: e.target.value })}><option value="none">Sem trilha</option><option value="synthetic-test">Tom original sintético de teste</option></select></label></div>
      <label className="checkbox-label"><input type="checkbox" checked={!!editing.sound_effects} disabled={!editable} onChange={e => setDraft({ ...editing, sound_effects: e.target.checked })}/>Sinais sonoros sintéticos nas mudanças de cena (teste local)</label>
      <label>Velocidade da voz<input type="number" min={.8} max={1.2} step={.1} value={editing.speed} disabled={!editable} onChange={e => setDraft({ ...editing, speed: Number(e.target.value) })}/></label>
      <label>Solicitação de ajustes<textarea value={notes} onChange={e => setNotes(e.target.value)} rows={2} maxLength={1000} disabled={!editable}/></label>
      {editing.scenes.map((scene, index) => <div className="studio-job" key={scene.id}><strong>Cena {index + 1} · {scene.start.toFixed(1)}–{scene.end.toFixed(1)}s · {scene.role === 'hook' ? 'Gancho' : scene.role === 'closing' ? 'Encerramento' : 'Desenvolvimento'}</strong>
        <div className="radar-actions"><button type="button" className="button secondary" aria-label={`Subir cena ${index + 1}`} disabled={!editable || index === 0} onClick={() => move(index, -1)}>↑ Subir</button><button type="button" className="button secondary" aria-label={`Descer cena ${index + 1}`} disabled={!editable || index === editing.scenes.length - 1} onClick={() => move(index, 1)}>↓ Descer</button></div>
        <label>Duração da cena {index + 1}<input type="number" min={.5} max={index === 0 ? 3 : 20} step={.1} value={Number((scene.end - scene.start).toFixed(2))} disabled={!editable} onChange={e => { try { setDraft({ ...editing, scenes: timeline(editing.scenes, editing.duration_seconds, index, Number(e.target.value)) }) } catch (err) { setError((err as Error).message) } }}/></label>
        <label>Narração da cena {index + 1}<textarea value={scene.narration} maxLength={1000} rows={3} disabled={!editable} onChange={e => change(index, { narration: e.target.value })}/></label>
        <label>Proposta visual da {scene.id}<textarea value={scene.visual_brief} onChange={e => change(index, { visual_brief: e.target.value })} maxLength={600} rows={2} disabled={!editable}/></label>
        <div className="form-row"><label>Mídia da cena {index + 1}<select value={scene.media_kind || 'image'} disabled={!editable} onChange={e => change(index, { media_kind: e.target.value })}><option value="image">Imagem</option><option value="video">Vídeo</option><option value="animation">Animação</option></select></label><label>Movimento da cena {index + 1}<select value={scene.movement} disabled={!editable} onChange={e => change(index, { movement: e.target.value })}>{['none', 'pan_left', 'pan_right', 'zoom_in', 'zoom_out'].map(v => <option key={v}>{v}</option>)}</select></label></div>
        <div className="form-row"><label>Transição da cena {index + 1}<select value={scene.transition} disabled={!editable} onChange={e => change(index, { transition: e.target.value })}><option value="cut">Corte</option><option value="crossfade">Fade curto no teste local</option></select></label><label>Legendas da cena {index + 1}<select value={scene.caption_style} disabled={!editable} onChange={e => change(index, { caption_style: e.target.value })}><option value="highlight">Destaque</option><option value="fade">Suave</option></select></label></div>
        <label>Provedor visual da cena {index + 1}<select value={scene.visual_provider || 'mock-local'} disabled={!editable} onChange={e => change(index, { visual_provider: e.target.value })}><option value="mock-local">Mock local — sem geração externa</option><option value="licensed-local">Arquivo local com licença verificada</option><option value="openai-image">OpenAI imagem — somente simulado</option><option value="runway-video">Runway vídeo — somente simulado</option></select></label>
        <label>Legenda ajustada da cena {index + 1}<textarea value={scene.caption_text || scene.narration} disabled={!editable} maxLength={1800} onChange={e => change(index, { caption_text: e.target.value })}/></label>
        <label>Arquivo gerenciado da cena {index + 1}<input value={scene.local_asset_id || ''} disabled={!editable} placeholder="ID de mídia autorizada; sem URL ou caminho" onChange={e => change(index, { local_asset_id: e.target.value || undefined })}/></label>
        <div className="source-links">{scene.evidence_ids.map(id => { const s = sources.find(s => s.id === id); return s ? <a key={id} href={s.url} target="_blank" rel="noopener noreferrer">{s.source}</a> : <span key={id}>Fonte vinculada</span> })}</div>
        <small>Validação da revisão salva: {plan.journalism?.claims.filter(c => c.scene_id === scene.id).some(c => c.issues.length) ? 'revisão humana necessária' : 'fontes vinculadas; conferir contexto'}. Mídia, origem e licença continuam pendentes.</small>
        <button type="button" className="button secondary" disabled={!editable || busy || plan.stale || notes.trim().length < 20} onClick={() => action(async () => { const p = await api<Plan>(`/audiovisual/plans/${plan.id}/scenes/${scene.id}/regenerate`, { notes, visual_brief: scene.visual_brief }); setSelected(p.id) })}>Preparar regeneração desta cena</button>
      </div>)}
      <button type="button" className="button secondary" disabled={!editable || busy || plan.stale} onClick={() => action(async () => { const p = await api<Plan>(`/audiovisual/plans/${plan.id}`, { plan: { ...editing, adjustment_notes: notes } }, 'PUT'); setSelected(p.id) })}>Salvar revisão do planejamento</button>
      <button type="button" className="button" disabled={!editable || busy || pending || plan.stale} onClick={() => action(async () => { await api(`/audiovisual/plans/${plan.id}/simulate`, { idempotency_key: crypto.randomUUID() }) })}>Simular pipeline sem APIs</button>
      {plan.runs.filter(run => run.output.pipeline_kind !== 'generation32').map(run => <div className="studio-job" key={run.id}><strong>{({ queued: 'Simulação na fila', running: 'Simulação em andamento', simulated: 'Simulação concluída · nenhum vídeo criado', failed: 'Falha na simulação', cancelled: 'Simulação cancelada' } as Record<string, string>)[run.state]}</strong><small>Consumo real de API: US$ 0,00 · sem publicação</small>
        {['queued', 'running'].includes(run.state) && editable && <button type="button" className="button secondary" onClick={() => action(async () => { await api(`/audiovisual/runs/${run.id}/cancel`, { notes: notes.length >= 10 ? notes : 'Cancelamento solicitado pelo editor.' }) })}>Cancelar execução</button>}
        {run.error && <p>Falha controlada; solicite outra simulação.</p>}{run.output.quality && <ul>{run.output.quality.issues.map(code => <li key={code}>{issues[code] || 'Revisão técnica pendente'}</li>)}</ul>}
        {run.output.trace && <details><summary>Rastreamento por etapa</summary>{run.output.trace.map(t => <p key={t.stage}>{t.stage} · {t.duration_ms} ms</p>)}</details>}
        {run.state === 'simulated' && canReview && <div><small>Revisão apenas do planejamento; não aprova vídeo ou publica.</small><button type="button" className="button secondary" disabled={notes.length < 20 || busy} onClick={() => action(async () => { await api(`/audiovisual/runs/${run.id}/review`, { action: 'request_changes', notes }) })}>Solicitar ajustes editoriais</button><button type="button" className="button secondary" disabled={notes.length < 20 || busy} onClick={() => action(async () => { await api(`/audiovisual/runs/${run.id}/review`, { action: 'ready_for_future', notes }) })}>Marcar planejamento para produção futura</button></div>}
        {run.reviews?.map((r, i) => <p key={i}>Decisão editorial: {r.action} · {r.notes}</p>)}
      </div>)}
      <GenerationPanel key={plan.id} planId={plan.id} productionId={productionId} editable={editable} canReview={canReview}/>
      <details><summary>Pré-checagem do planejamento</summary><ul>{plan.quality.issues.map(code => <li key={code}>{issues[code] || 'Revisão técnica pendente'}</li>)}</ul></details>
    </>}
    <details><summary>Custos e provedores preparados</summary><p>Tarifas não homologadas; cenários de 45 segundos, sem contratação ou integração ativa.</p>{cap?.cost_scenarios.map(c => <p key={c.mode}><strong>{modes[c.mode]}: {c.estimated_micro_usd === null ? 'não estimado — tarifas não informadas' : new Intl.NumberFormat('pt-BR', { style: 'currency', currency: 'USD' }).format(c.estimated_micro_usd / 1_000_000)}</strong><br/>{c.assumptions}</p>)}<p>Roteiro, imagem, vídeo, voz, transcrição e pesquisa de mídia. Qwen desativado por padrão; provedores pagos bloqueados.</p></details>
  </section>
}

import {useEffect,useState} from 'react'
import {api} from './api'
import type {User} from './api'
type Policy={enabled:boolean;paused:boolean;hour:number;minute:number;daily_limit:number;deadline_authorized:boolean;tts_authorized:boolean;collect_enabled?:boolean;execution_enabled:boolean}
type Run={id:string;day:string;state:string;production_id:string|null;script_id:string|null;job_id:string|null;preview_available?:boolean;media_state?:string;events:{state:string;at:string;code?:string}[];script?:{revision:number;title:string;duration:number;sections:{role:string;text:string;kind?:string}[];sources:{id:string;url:string;source:string}[]}|null;reviews?:{stage:string;action:string;notes:string;created_at:string}[]}
const labels:Record<string,string>={queued:'Na fila',collecting:'Pesquisando fontes',blocked:'Bloqueado',awaiting_script_review:'Aguardando aprovação do roteiro',render_queued:'Em produção',awaiting_video_review:'Pronto para revisão',scheduled:'Agendado para 07:00',simulated_published:'Entrega SIMULADA após aprovação',rejected:'Rejeitado',changes_requested:'Em correção',cancelled:'Cancelado',failed:'Falha'}
const reasons:Record<string,string>={human_video_approval_required_after_deadline:'O prazo passou. A aprovação humana do vídeo continua obrigatória.',automatic_publication_paused:'A entrega simulada está pausada.',sources_changed_or_unverified:'As fontes mudaram ou precisam de verificação.',current_versioned_script_approval_required:'Esta versão do roteiro ainda precisa de aprovação.',script_superseded:'Existe uma versão mais recente. Revise a proposta atual.',video_approval_invalidated:'A revisão do vídeo perdeu validade após uma alteração.',collection_pending_or_failed:'A coleta não terminou ou falhou; consulte o histórico.',collection_recovery_limit:'A coleta atingiu três tentativas. Revise as fontes antes de regenerar.',verified_pauta_required:'Ainda não há pauta com fontes verificadas disponível.',review_window_expired_regenerate:'O dia editorial expirou. Gere uma nova proposta.',coordinator_cancelled_or_lease_lost:'A execução foi cancelada ou substituída.',automation_actor_permission_revoked:'O responsável perdeu a permissão para esta operação.',explicit_local_tts_authorization_required:'Autorize a voz local antes de produzir.',demo_integrity_failed:'O arquivo mudou: prévia e aprovação estão bloqueadas.'}
const terminal=(r:Run)=>['cancelled','rejected','changes_requested','simulated_published'].includes(r.state)
export function Automation37({user}:{user:User}){
 const [p,setP]=useState<Policy|null>(null),[runs,setRuns]=useState<Run[]>([]),[error,setError]=useState(''),[busy,setBusy]=useState(false),[notes,setNotes]=useState(''),[tts,setTts]=useState(false),[collect,setCollect]=useState(false),[hour,setHour]=useState(2),[minute,setMinute]=useState(0),[limit,setLimit]=useState(3)
 const load=async()=>{const [policy,items]=await Promise.all([api<Policy>('/automation37/status'),api<Run[]>('/automation37/runs')]);setP(policy);setRuns(items)}
 useEffect(()=>{load().catch(e=>setError(e.message))},[])
 useEffect(()=>{if(!p)return;setHour(p.hour);setMinute(p.minute);setLimit(p.daily_limit);setTts(p.tts_authorized);setCollect(p.collect_enabled||false)},[p?.hour,p?.minute,p?.daily_limit,p?.tts_authorized,p?.collect_enabled])
 useEffect(()=>{if(!runs.some(r=>!terminal(r)))return;const t=setInterval(()=>load().catch(e=>setError(e.message)),4000);return()=>clearInterval(t)},[runs])
 async function act(path:string,body:unknown){setBusy(true);setError('');try{await api(path,body);await load()}catch(e){setError((e as Error).message)}finally{setBusy(false)}}
 async function review(r:Run,stage:'script'|'video',action:'approve'|'reject'|'request_changes'){
  if(!r.script_id)return
  if(action==='approve'&&!window.confirm(stage==='script'?'Revisei esta versão e suas fontes. Aprovar somente para render?':'Assisti ao vídeo e revisei fontes, direitos e qualidade. Aprovar apenas a simulação agendada?'))return
  setBusy(true);setError('')
  try{
   const query=new URLSearchParams({action});if(stage==='video'&&r.job_id)query.set('job_id',r.job_id)
   const bindings=await api<Record<string,string>>(`/automation37/bindings/${r.script_id}?${query}`)
   await api('/automation37/decisions',{stage,action,script_id:r.script_id,job_id:stage==='video'?r.job_id:null,binding:bindings[stage],notes,watched:stage==='video'&&action==='approve'});await load()
  }catch(e){setError((e as Error).message)}finally{setBusy(false)}
 }
 return <section className="panel pro-card automation38" aria-label="Automação editorial Fase 3.7">
  <div className="automation38-heading"><div><span className="eyebrow">Homologação · Fase 3.8</span><h2>Automação editorial · simulação</h2></div><span className="automation38-badge">Revisão humana obrigatória</span></div>
  <p>America/Sao_Paulo · referência 07:00. Publicação externa desabilitada. Silêncio não é aprovação editorial e nunca libera entrega automática.</p>
  <p className="automation38-policy"><strong>{p?.execution_enabled?'AMBIENTE ISOLADO':'EXECUÇÃO BLOQUEADA'}</strong> · {p?.paused?'publicação automática pausada':'simulação agendada somente após aprovação'} · {p?.hour.toString().padStart(2,'0')}:{p?.minute.toString().padStart(2,'0')} · limite {p?.daily_limit||'—'}/dia</p>
  {error&&<p className="error" role="alert">{error}</p>}
  <div className="pro-actions">{user.role!=='viewer'&&<button className="button" disabled={busy||!p?.execution_enabled} onClick={()=>act('/automation37/runs',{key:'manual37:'+crypto.randomUUID()})}>Criar agora</button>}{user.role==='admin'&&<button className="button secondary" disabled={busy||!p?.execution_enabled} onClick={()=>act('/automation37/pause',{})}>Pausar publicação automática</button>}</div>
  {user.role==='admin'&&<>
   <details className="automation38-config"><summary>Configurar madrugada e autorizações de simulação</summary>
    <p>O prazo das 07:00 é uma referência de agenda. Vídeos sem decisão humana permanecem bloqueados.</p>
    <label className="automation38-check"><input type="checkbox" checked={collect} onChange={e=>setCollect(e.target.checked)}/>Coletar RSS público pelas fontes e limites já configurados.</label>
    <div className="automation38-fields"><label>Hora da execução (Brasília)<input type="number" min={0} max={6} value={hour} onChange={e=>setHour(+e.target.value)}/></label><label>Minuto<input type="number" min={0} max={59} value={minute} onChange={e=>setMinute(+e.target.value)}/></label><label>Limite diário<input type="number" min={1} max={10} value={limit} onChange={e=>setLimit(+e.target.value)}/></label></div>
    <label className="automation38-check"><input type="checkbox" checked={tts} onChange={e=>setTts(e.target.checked)}/>Autorizo narração local neste ambiente isolado.</label>
    <button className="button secondary" disabled={busy||!p?.execution_enabled||notes.length<20} onClick={()=>act('/automation37/policy',{enabled:true,paused:false,hour,minute,daily_limit:limit,authorize_deadline_simulation:false,authorize_local_tts:tts,collect_public_sources:collect,notes})}>Salvar política simulada</button>
   </details>
   <label>Justificativa editorial ou de configuração<textarea value={notes} minLength={20} maxLength={2000} placeholder="Registre o que foi revisado ou quais ajustes são necessários." onChange={e=>setNotes(e.target.value)}/></label>
  </>}
  {runs.length===0&&<p className="automation38-empty">Nenhuma execução neste ambiente. Selecione uma pauta com fontes verificadas; nenhum roteiro editorial é renderizado sem revisão humana.</p>}
  <div className="automation38-list">{runs.map(r=><article key={r.id} className="automation38-run">
   <span className={`automation38-state state-${r.state}`}>{labels[r.state]||r.state}</span>
   <h3>{r.script?.title||labels[r.state]||r.state}</h3><p>{r.day} · {r.script?`roteiro v${r.script.revision} · ${r.script.duration}s`:'aguardando roteiro'} · sem publicação real</p>
   {r.events[r.events.length-1]?.code&&<p className="automation38-block" role="status">{reasons[r.events[r.events.length-1]!.code!]||'Há uma pendência técnica. Consulte o histórico para detalhes.'}</p>}
   {r.script&&<details open={r.state==='awaiting_script_review'}><summary>Roteiro desta versão e suas fontes</summary>{r.script.sections.map((s,i)=><p key={i}><strong>{s.kind==='fact'?'Fato atribuído':s.kind==='allegation'?'Alegação':s.kind==='opinion'?'Opinião':s.role==='hook'?'Abertura':'Contexto'}:</strong> {s.text}</p>)}<ul>{r.script.sources.map(s=><li key={s.id}>{/^https?:\/\//.test(s.url)?<a href={s.url} target="_blank" rel="noopener noreferrer nofollow">{s.source}</a>:<span>{s.source}</span>}</li>)}</ul></details>}
   {r.job_id&&r.preview_available&&<div className="automation38-preview"><video controls preload="metadata" src={`/api/production35/jobs/${r.job_id}/preview`}/><a href={`/api/production35/jobs/${r.job_id}/preview`} download>Baixar prévia autenticada</a><p>Qualidade técnica não substitui escuta e avaliação humana.</p></div>}
   <div className="pro-actions">{user.role!=='viewer'&&!terminal(r)&&<><button className="button secondary" disabled={busy||!p?.execution_enabled} onClick={()=>act(`/automation37/runs/${r.id}/advance`,{})}>Continuar e verificar bloqueios</button><button className="text-button" disabled={busy||!p?.execution_enabled} onClick={()=>act(`/automation37/runs/${r.id}/cancel`,{})}>Cancelar tarefa</button></>}{user.role!=='viewer'&&r.production_id&&<button className="button secondary" disabled={busy||!p?.execution_enabled} onClick={()=>act(`/automation37/runs/${r.id}/regenerate`,{key:'regenerate37:'+crypto.randomUUID()})}>Solicitar regeneração como nova versão</button>}</div>
   {user.role==='admin'&&r.script_id&&!terminal(r)&&<div className="pro-actions">{(['approve','reject','request_changes'] as const).map(action=><button key={action} className="button secondary" disabled={busy||notes.length<20||!p?.execution_enabled||(action==='approve'&&!!r.job_id&&!r.preview_available)} onClick={()=>review(r,r.job_id?'video':'script',action)}>{action==='approve'?(r.job_id?'Aprovar vídeo para simulação':'Aprovar versão do roteiro'):action==='reject'?'Rejeitar':'Solicitar correções'}</button>)}</div>}
   {!!r.reviews?.length&&<details><summary>Decisões e motivos registrados</summary>{r.reviews.map((v,i)=><div key={i}><p><strong>{v.stage==='script'?'Roteiro':'Vídeo'} · {v.action==='approve'?'Aprovado':v.action==='reject'?'Rejeitado':'Ajustes solicitados'}</strong> · {new Date(v.created_at).toLocaleString('pt-BR',{timeZone:'America/Sao_Paulo'})}</p><p>{v.notes}</p></div>)}</details>}
   <details><summary>Histórico e bloqueios</summary><p className="automation38-id">Execução {r.id}</p>{r.events.map((e,i)=><p key={i}>{new Date(e.at).toLocaleString('pt-BR',{timeZone:'America/Sao_Paulo'})} · {labels[e.state]||e.state}{e.code&&<> · {reasons[e.code]||e.code}</>}</p>)}</details>
  </article>)}</div>
 </section>
}

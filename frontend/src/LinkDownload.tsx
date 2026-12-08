import {useEffect, useState} from 'react'
import {api} from './api'
type Download = {id:string; state:string; error:string; url:string; result:{source_id?:string}}
const errors:Record<string,string> = {platform_access_restricted:'A plataforma bloqueou o acesso ou exige login. Baixe por um meio permitido e envie o arquivo em Upload de vídeos.', download_unavailable:'Não foi possível obter um MP4 público. Use o upload manual.', download_timeout:'O download excedeu cinco minutos. Use o upload manual.', duration_limit_180_seconds:'Importação por link aceita vídeos de até três minutos.', file_too_large:'O vídeo excede o limite de 200 MB.', download_storage_quota:'O espaço reservado às importações está cheio.', supported_public_video_link_required:'Use um link de vídeo do YouTube, Instagram ou TikTok.'}
const states:Record<string,string> = {queued:'Na fila',running:'Baixando',succeeded:'Importado para revisão',failed:'Não foi possível baixar',blocked:'Acesso bloqueado',cancelled:'Cancelado'}
export function LinkDownload({url:initial='',compact=false,onImported}:{url?:string;compact?:boolean;onImported?:()=>void}) {
 const [url,setUrl]=useState(initial),[job,setJob]=useState<Download|null>(null),[busy,setBusy]=useState(false),[error,setError]=useState('')
 useEffect(()=>{setUrl(initial);setJob(null);setError('')},[initial])
 useEffect(()=>{
  if(!job||!['queued','running'].includes(job.state))return
  let active=true
  const timer=setInterval(()=>{api<{downloads:Download[]}>('/reshare48/link-downloads').then(body=>{if(!active)return;const row=body.downloads.find(x=>x.id===job.id);if(row){setJob(row);if(row.state==='succeeded')onImported?.()}}).catch(()=>{if(active)setError('Não foi possível atualizar o download.')})},3000)
  return()=>{active=false;clearInterval(timer)}
 },[job?.id,job?.state,onImported])
 const start=async()=>{setBusy(true);setError('');try{const row=await api<Download>('/reshare48/sources/url',{url});setJob(row);if(row.state==='succeeded')onImported?.()}catch(e){setError((e as Error).message)}finally{setBusy(false)}}
 return <div className="pro-form">
  {!compact&&<><h3>Baixar vídeo por link</h3><p>YouTube, Instagram e TikTok · até 3 minutos e 200 MB. A disponibilidade depende da plataforma. O arquivo entra para revisão, com direitos pendentes.</p><label>Link público do vídeo<input type="url" value={url} onChange={e=>{setUrl(e.target.value);setJob(null)}} placeholder="https://www.youtube.com/shorts/..." maxLength={500}/></label></>}
  <button type="button" className="button secondary" disabled={busy||!url||!!job&&['queued','running','succeeded'].includes(job.state)} onClick={start}>{busy?'Solicitando…':'Baixar para revisão'}</button>
  {job&&<p role="status">{states[job.state]||job.state}{job.error?' — '+(errors[job.error]||'Download indisponível. Use o upload manual.'):''}{job.state==='succeeded'?' · Disponível em Upload de vídeos. Nada foi publicado.':''}</p>}
  {error&&<p role="alert" className="error">{error}</p>}
 </div>
}

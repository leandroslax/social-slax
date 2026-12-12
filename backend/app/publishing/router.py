import hashlib,json,re
from datetime import datetime, timezone
from uuid import UUID
from typing import Literal
from types import SimpleNamespace
from fastapi import APIRouter,Depends,HTTPException,UploadFile,File
from pydantic import BaseModel,Field,ConfigDict
from sqlalchemy import select
from sqlalchemy.orm import Session
from ..audiovisual.contracts import Contract
from ..db import database
from ..models import User
from ..security import roles,limited
from ..editorchat.models import Conversation,Turn
from ..editorialpro.models import Job
from ..editorialpro.service import enqueue
from ..reshare48 import service,linkdownload
from ..reshare48.models import ReshareSource
from .common import require,MARKER,KIND,CHANNEL,CHANNEL_NAME,gateway,root_scope
from .workflow import readable
router=APIRouter(prefix='/api/publish-chat',tags=['chat-de-publicacao'],dependencies=[Depends(require)])
class Message(BaseModel):
    model_config=ConfigDict(extra='forbid')
    key:UUID
    text:str=Field(min_length=3,max_length=2000)
    source_id:UUID|None=None
    url:str=Field(default='',max_length=500)
    publish:bool=True
    mode:Literal['prepare','publish','download','schedule']='publish'
    scheduled_at:str=''
    cover_id:str=''
    clip_id:str=''
    video_id:str=''
    orientation:Literal['vertical','original']='vertical'
    fit:Literal['crop','pad']='crop'
    recurrence:Literal['none','daily','weekly']='none'
    rights_confirmed:bool=False
    watermark:bool=True
    captions:bool=True
    cover:bool=True
    targets:list[Literal['youtube','instagram','facebook','tiktok']]=Field(default_factory=lambda:['youtube'],min_length=1,max_length=4)

def conversation(db,identifier,user):
    row=db.get(Conversation,str(identifier))
    if not row or row.baseline!=MARKER or row.created_by!=user.id:raise HTTPException(404,'Conversa não encontrada.')
    return row

def dispatch(job):
    from ..worker import celery
    celery.send_task('slax.publishing.execute',args=[job.id],queue='slax-video')

def result(db,chat):
    rows=list(reversed(list(db.scalars(select(Job).where(Job.kind==KIND,Job.created_by==chat.created_by,Job.payload['conversation_id'].as_string()==chat.id).order_by(Job.created_at.desc()).limit(100)))))
    source_ids={x.result.get('source_id') for x in rows if x.result.get('source_id')}
    source_rows={v.id:v for v in db.scalars(select(ReshareSource).where(ReshareSource.id.in_(source_ids)))}
    return {'id':chat.id,'title':chat.title,'messages':[{'id':x.id,'text':x.payload['text'],'state':x.state,'stage':x.result.get('stage','queued'),'error':readable(x.error) if x.error else '', 'result':{**x.result,'rights_confirmed':service.rights_ok(source_rows.get(x.result.get('source_id')),db,'shorts')[0]},'publish':x.payload['publish'],'created_at':x.created_at} for x in rows if x.payload.get('conversation_id')==chat.id]}

@router.get('/status')
def status(user:User=Depends(roles('admin','editor'))):
    from ..editorchat.alibaba import status as ai_status
    try:connection=gateway('GET','/status',timeout=3)
    except Exception:connection={'configured':False,'channel_id':None,'channel_name':''}
    return {'youtube':connection,'ai':ai_status(),'platforms':[{'id':'youtube','name':'YouTube Shorts','available':connection['configured']},{'id':'instagram','name':'Instagram','available':False},{'id':'facebook','name':'Facebook','available':False},{'id':'tiktok','name':'TikTok','available':False}],'can_publish':user.role=='admin'}
@router.get('/conversations')
def listing(user:User=Depends(roles('admin','editor')),db:Session=Depends(database)):
    return [{'id':c.id,'title':c.title} for c in db.scalars(select(Conversation).where(Conversation.baseline==MARKER,Conversation.created_by==user.id).order_by(Conversation.created_at.desc()).limit(50))]
@router.post('/conversations',status_code=201)
def start(user:User=Depends(roles('admin')),db:Session=Depends(database)):
    limited('publishing-chat:start:'+user.id,20,3600)
    c=Conversation(title='Chat de publicação',content={'title':'Chat de publicação','body':'','sources':[]},baseline=MARKER,created_by=user.id);db.add(c);db.commit();return result(db,c)
@router.get('/conversations/{identifier}')
def detail(identifier:UUID,user:User=Depends(roles('admin','editor')),db:Session=Depends(database)):
    return result(db,conversation(db,identifier,user))
@router.post('/conversations/{identifier}/messages',status_code=202)
def message(identifier:UUID,data:Message,user:User=Depends(roles('admin')),db:Session=Depends(database)):
    chat=conversation(db,identifier,user)
    if data.mode=='schedule' and not data.scheduled_at:
        raise HTTPException(422,'Informe data e hora para agendar.')
    if data.mode=='schedule':
        try:
            when=datetime.fromisoformat(data.scheduled_at.replace('Z','+00:00'))
        except ValueError:
            raise HTTPException(422,'Data de agendamento inválida.') from None
        if when<=datetime.now(timezone.utc): raise HTTPException(422,'Escolha uma data futura para agendar.')
    request_fingerprint=hashlib.sha256(json.dumps({'conversation_id':chat.id,**data.model_dump(mode='json')},sort_keys=True).encode()).hexdigest()
    key=user.id+':'+str(data.key)
    old=db.scalar(select(Job).where(Job.kind==KIND,Job.key==key))
    if old:
        if old.payload.get('request_fingerprint')!=request_fingerprint:raise HTTPException(409,'Chave já usada com outro pedido.')
        if old.state=='queued':dispatch(old)
        return result(db,chat)
    if re.search(r'(?:publique|publicar|poste|postar|suba|subir|envie|enviar)\s+(?:(?:este|esse|o|um|vídeo|video)\s+){0,3}(?:no|na|para o|para a|em)\s+(?:instagram|facebook|tiktok)',data.text,re.I):raise HTTPException(409,'Essa plataforma ainda não está conectada para publicação. Nenhum pedido foi criado.')
    if data.targets!=['youtube']:raise HTTPException(409,'Publicação disponível no YouTube Shorts. Conecte as demais plataformas antes de solicitar o envio nelas.')
    # Negative instructions take precedence over the automatic-publication control.
    preview_only=bool(re.search(r'(?:não|nao)\s+publi|(?:s[oó]|apenas)\s+(?:prepar|pr[eé]via)',data.text,re.I))
    if data.publish and not preview_only and not root_scope():raise HTTPException(409,'Conecte o YouTube deste perfil antes de publicar.')
    source=None;url=data.url.strip()
    if data.video_id:
        from ..longcuts.models import LongVideo
        video=db.get(LongVideo,data.video_id)
        if not video or not video.path or video.status not in ("uploaded","done","processing"):raise HTTPException(404,'Vídeo não encontrado ou indisponível.')
        source=ReshareSource(title=(video.title or 'Vídeo importado')[:200],origin='import',path=video.path,author='R4DAR',rights_class='third_party_unauthorized',rights_status='pending',mode='real',duration=float(video.duration or 0),width=int(video.width or 0),height=int(video.height or 0),bytes=int(video.size or 0),created_by=user.id)
        db.add(source);db.commit()
    if data.clip_id:
        from ..longcuts.models import LongClip, LongVideo
        clip=db.get(LongClip,data.clip_id)
        if not clip or clip.status!='done':raise HTTPException(404,'Corte não encontrado ou ainda não está pronto.')
        video=db.get(LongVideo,clip.video_id)
        source=ReshareSource(title=((video.title if video else 'Corte')+' · corte '+str(clip.position+1))[:200],origin='longcut',path=clip.path,author='R4DAR',rights_class='third_party_unauthorized',rights_status='pending',mode='real',duration=max(0.0,clip.end-clip.start),width=1080,height=1920,bytes=__import__('os').path.getsize(clip.path) if __import__('os').path.exists(clip.path) else 0,created_by=user.id)
        db.add(source);db.commit()
    if data.source_id and not data.clip_id and not data.video_id:
        source=db.get(ReshareSource,str(data.source_id))
        if not source or source.created_by!=user.id:raise HTTPException(404,'Arquivo não encontrado para este usuário.')
    if not url and not source:
        urls=re.findall(r'https?://[^\s<>]+',data.text)
        if len(urls)>1:raise HTTPException(422,'Envie um único link por pedido.')
        if len(urls)==1:url=urls[0].rstrip('.,;)')
        elif re.search(r'\b[a-z]+://',data.text,re.I):raise HTTPException(422,'Link de vídeo não compatível.')
    if url:
        try:url,_=linkdownload.canonical(url)
        except Exception:raise HTTPException(422,'Use um link público de vídeo do YouTube, Instagram ou TikTok.') from None
    if not source and not url:
        previous=list(db.scalars(select(Job).where(Job.kind==KIND,Job.created_by==user.id,Job.payload['conversation_id'].as_string()==chat.id).order_by(Job.created_at.desc()).limit(20)))
        for prior in previous:
            source=db.get(ReshareSource,prior.result.get('source_id',''))
            if source:break
    if url and (data.video_id or data.clip_id or data.source_id):raise HTTPException(422,'Escolha o link ou um vídeo da lista (não os dois).')
    if bool(source)==bool(url):raise HTTPException(422,'Envie um arquivo ou um único link de vídeo.')
    existing_rights=bool(source and service.rights_ok(source,db,'shorts')[0])
    if data.publish and not preview_only and not (data.rights_confirmed or existing_rights):raise HTTPException(422,'Confirme que tem direitos para editar e publicar este vídeo, ou escolha preparar prévia.')
    payload={'conversation_id':chat.id,'text':data.text,'source_id':source.id if source else None,'url':url,'publish':data.publish and not preview_only,'rights_confirmed':data.rights_confirmed or existing_rights,'rights_declared':data.rights_confirmed,'request_fingerprint':request_fingerprint,'targets':['youtube'],'mode':data.mode,'scheduled_at':data.scheduled_at,'cover_id':data.cover_id,'recurrence':data.recurrence,'clip_id':data.clip_id,'video_id':data.video_id,'orientation':data.orientation,'fit':data.fit}
    if chat.title=='Chat de publicação':chat.title='Publicação · '+re.sub(r'https://\S+','vídeo',data.text)[:65]
    key=user.id+':'+str(data.key)
    job=enqueue(db,user,KIND,key,payload)
    if job.state=='queued':dispatch(job)
    return result(db,chat)
@router.post('/conversations/{identifier}/jobs/{job_id}/{action}')
def action(identifier:UUID,job_id:UUID,action:Literal['cancel','retry'],user:User=Depends(roles('admin')),db:Session=Depends(database)):
    chat=conversation(db,identifier,user);job=db.get(Job,str(job_id))
    if not job or job.kind!=KIND or job.created_by!=user.id or job.payload.get('conversation_id')!=chat.id:raise HTTPException(404,'Pedido não encontrado.')
    if action=='cancel':
        if job.state not in ('queued','running') or job.result.get('stage') in ('publishing','uploaded','published'):raise HTTPException(409,'Envio iniciado ou pedido encerrado; não é possível cancelar pelo chat.')
        job.state='cancelled';job.lease=None;db.commit()
    else:
        if not (job.state=='failed' and job.attempts<3 or job.state=='succeeded' and job.result.get('stage')=='uploaded' and job.attempts<12):raise HTTPException(409,'Retentativa indisponível.')
        job.state='queued';job.error='';db.commit();dispatch(job)
    return result(db,chat)


class RewriteIn(Contract):
    instruction: str = Field(min_length=3, max_length=1000)


@router.post("/conversations/{identifier}/messages/{job_identifier}/rewrite")
def rewrite(identifier: UUID, job_identifier: str, data: RewriteIn,
            user: User = Depends(roles("admin")), db: Session = Depends(database)):
    chat = conversation(db, identifier, user)
    job = db.get(Job, job_identifier)
    if not job or job.payload.get("conversation_id") != chat.id:
        raise HTTPException(404, "Pedido não encontrado.")
    editorial = job.result.get("editorial") or {}
    source = db.get(ReshareSource, job.result.get("source_id")) if job.result.get("source_id") else None
    from ..agents import service as agents
    context = json.dumps({
        "titulo_original": source.title if source else "",
        "descricao_atual": editorial.get("description", ""),
        "titulo_atual": editorial.get("title", ""),
        "hashtags_atuais": editorial.get("hashtags", []),
    }, ensure_ascii=False)
    run = agents.run(db, user, "description", data.instruction, context)
    if run.status != "done":
        raise HTTPException(409, run.error or "agent_failed")
    out = run.output or {}
    job.result = {**job.result, "editorial": {
        "title": str(out.get("title", editorial.get("title", "")))[:120],
        "description": str(out.get("description", editorial.get("description", "")))[:1500],
        "hashtags": out.get("hashtags", editorial.get("hashtags", [])),
        "engine": run.engine,
    }}
    db.commit()
    return result(db, chat)


@router.post('/conversations/{identifier}/messages/{job_identifier}/approve')
def approve_prepared(identifier:UUID,job_identifier:str,user:User=Depends(roles('admin')),db:Session=Depends(database)):
    chat=conversation(db,identifier,user)
    job=db.get(Job,job_identifier)
    if not job or job.payload.get('conversation_id')!=chat.id:
        raise HTTPException(404,'Pedido não encontrado.')
    if job.result.get('stage')!='prepared':
        raise HTTPException(409,'A prévia ainda não está pronta para aprovação.')
    if not job.payload.get('rights_confirmed'):
        raise HTTPException(409,'Confirme a autorização de direitos antes de publicar.')
    job.payload={**job.payload,'publish':True,'mode':'publish','rights_declared':True}
    job.state='queued';job.error='';job.lease=None
    db.commit()
    dispatch(job)
    return result(db,chat)


@router.get('/queue')
def publishing_queue(user:User=Depends(roles('admin','editor')),db:Session=Depends(database)):
    rows=list(db.scalars(select(Job).where(Job.kind==KIND).order_by(Job.created_at.asc()).limit(100)))
    items=[]
    for job in rows:
        stage=job.result.get('stage','queued')
        receipt=job.result.get('receipt') or {}
        items.append({
            'id':job.id,'state':job.state,'stage':stage,'publish':job.payload.get('publish',False),
            'error':readable(job.error) if job.error else '',
            'url':receipt.get('url',''),'scheduled_at':job.payload.get('scheduled_at',''),'published_confirmed':bool(receipt.get('published_confirmed')),
            'created_at':job.created_at.isoformat(),
        })
    active=[i for i in items if i['state'] in ('queued','running','scheduled')]
    for index, item in enumerate(active, start=1):
        item['position']=index
    return {'items':items,'active':len(active),'publishing':any(i['stage']=='publishing' for i in active)}


@router.post('/scheduled/{identifier}/cancel')
def cancel_scheduled(identifier:str,user:User=Depends(roles('admin')),db:Session=Depends(database)):
    job=db.get(Job,identifier)
    if not job or job.kind!=KIND or job.state!='scheduled':
        raise HTTPException(404,'Agendamento não encontrado.')
    job.state='cancelled'
    job.payload={**job.payload,'publish':False,'mode':'prepare'}
    db.commit()
    return {'id':job.id,'state':job.state}


@router.post('/queue/{identifier}/cancel')
def cancel_queued(identifier:str,user:User=Depends(roles('admin')),db:Session=Depends(database)):
    job=db.get(Job,identifier)
    if not job or job.kind!=KIND or job.state not in ('queued','running'):
        raise HTTPException(404,'Pedido ativo não encontrado.')
    if job.result.get('stage') in ('publishing','uploaded','published'):
        raise HTTPException(409,'Publicação já iniciada; não é possível cancelar.')
    job.state='cancelled'
    job.lease=None
    db.commit()
    return {'id':job.id,'state':job.state}

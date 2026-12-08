import hashlib,json,re
from uuid import UUID
from typing import Literal
from types import SimpleNamespace
from fastapi import APIRouter,Depends,HTTPException,UploadFile,File
from pydantic import BaseModel,Field,ConfigDict
from sqlalchemy import select
from sqlalchemy.orm import Session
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
    rights_confirmed:bool=False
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
    if data.source_id:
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
    if bool(source)==bool(url):raise HTTPException(422,'Envie um arquivo ou um único link de vídeo.')
    existing_rights=bool(source and service.rights_ok(source,db,'shorts')[0])
    if data.publish and not preview_only and not (data.rights_confirmed or existing_rights):raise HTTPException(422,'Confirme que tem direitos para editar e publicar este vídeo, ou escolha preparar prévia.')
    payload={'conversation_id':chat.id,'text':data.text,'source_id':source.id if source else None,'url':url,'publish':data.publish and not preview_only,'rights_confirmed':data.rights_confirmed or existing_rights,'rights_declared':data.rights_confirmed,'request_fingerprint':request_fingerprint,'targets':['youtube']}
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

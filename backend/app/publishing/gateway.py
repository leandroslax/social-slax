"""Internal publisher: no host port; DB authorization is checked again before Google calls."""
import hashlib,hmac,json,os,re,time,fcntl
from pathlib import Path
from http.server import HTTPServer,BaseHTTPRequestHandler
from uuid import UUID
from sqlalchemy import select
from ..db import SessionLocal
from ..models import User,now
from ..editorialpro.models import Job
from ..reshare48.models import ReshareJob,ReshareSource
from ..reshare48 import service
from .common import KIND,CHANNEL,CHANNEL_NAME,TOKEN
from .youtube_upload import Publisher,PublishError,atomic
STATE=Path('/state')

def authorized(db,identifier):
    job=db.get(Job,str(UUID(identifier)))
    if not job or job.kind!=KIND or job.state!='running' or job.result.get('stage')!='publishing':raise PublishError('publication_request_not_active')
    user=db.get(User,job.created_by)
    if not user or not user.active or user.role!='admin':raise PublishError('publication_actor_revoked')
    if not job.payload.get('publish') or not job.payload.get('rights_confirmed') or job.payload.get('targets')!=['youtube']:
        raise PublishError('publication_not_authorized')
    source=db.get(ReshareSource,job.result.get('source_id',''))
    render=db.get(ReshareJob,job.result.get('render_id',''))
    if not source or not render or render.source_id!=source.id or render.created_by!=user.id or render.template!='shorts':raise PublishError('publication_media_mismatch')
    if not service.rights_ok(source,db,'shorts')[0]:raise PublishError('publication_rights_revoked')
    path=service.download_file(render,source,db)
    duration,width,height=service.probe(path)
    if not 0<duration<=180.1 or width>height:raise PublishError('shorts_format_required')
    sha=hashlib.sha256(path.read_bytes()).hexdigest()
    if sha!=job.result.get('sha256'):raise PublishError('publication_file_changed')
    editorial=job.result.get('editorial',{})
    if not editorial.get('title') or len(editorial['title'])>100 or not editorial.get('description') or len(editorial['description'])>5000:raise PublishError('publication_editorial_invalid')
    manifest={'job_id':render.id,'channel_id':CHANNEL,'rights_confirmed':True,'state':'exported','visibility':'public','valid_until':int(time.time())+600,'sha256':sha,'title':editorial['title'],'description':editorial['description'],'tags':editorial['tags'],'audio_language':'en' if source.url else 'pt-BR'}
    return job,user,render,path,manifest

def verification(pub,video_id):
    data=pub.read('videos',{'part':'id,snippet,status,processingDetails,contentDetails','id':video_id})
    row=next((x for x in data if x.get('id')==video_id),None)
    if not row or row.get('snippet',{}).get('channelId')!=CHANNEL:raise PublishError('published_video_channel_mismatch')
    status=row.get('status',{});snippet=row.get('snippet',{})
    return {'video_id':video_id,'url':'https://www.youtube.com/shorts/'+video_id,'channel_id':CHANNEL,'channel_name':CHANNEL_NAME,'privacy':status.get('privacyStatus'),'upload_status':status.get('uploadStatus'),'processing_status':row.get('processingDetails',{}).get('processingStatus'),'description_matches':snippet.get('description')==pub.manifest['description'],'tags_match':set(snippet.get('tags',[]))==set(pub.manifest['tags']),'published_confirmed':status.get('privacyStatus')=='public' and status.get('uploadStatus')=='processed','real':True,'method':'youtube_data_api_from_ec2'}

def stats(ids):
    if not ids:return {'items':[]}
    publisher=Publisher('/state',{'job_id':'stats'},'/data/media')
    data=publisher.read('videos',{'part':'statistics,snippet','id':','.join(ids)})
    items=[]
    for row in data.get('items',[]):
        stats=(row.get('statistics') or {})
        items.append({'id':row['id'],'title':(row.get('snippet') or {}).get('title',''),
                      'views':int(stats.get('viewCount',0)),'likes':int(stats.get('likeCount',0)),
                      'comments':int(stats.get('commentCount',0))})
    return {'items':items}


def thumbnail(job_id,image_path):
    if not image_path.startswith('/data/media/covers/'):raise PublishError('invalid_cover_path')
    with SessionLocal() as db:
        job=db.get(Job,job_id)
        video_id=(job.result.get('receipt') or {}).get('video_id','') if job else ''
    if not video_id:raise PublishError('video_not_published')
    publisher=Publisher('/state',{'job_id':job_id},'/data/media')
    return publisher.set_thumbnail(video_id,image_path)


def publish(identifier):
    lock=os.open(STATE/'publisher.lock',os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600)
    try:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        with SessionLocal() as db:
            job,user,render,path,manifest=authorized(db,identifier)
            pub=Publisher(STATE,manifest,path)
            # A repeated file never creates a second public video, even from a new chat.
            prior=None
            for file in STATE.glob('receipt-*.json'):
                if file.stat().st_size>16384:continue
                item=json.loads(file.read_text())
                if item.get('sha256')==manifest['sha256'] and item.get('channel_id')==CHANNEL and re.fullmatch(r'[A-Za-z0-9_-]{11}',item.get('video_id','')):
                    prior=item;break
            if prior:
                receipt=verification(pub,prior['video_id']);receipt['reused_existing_video']=True
            else:
                # Retries with an existing encrypted operation resume the same upload.
                if not pub.op:
                    from ..security import limited
                    from ..config import settings as _settings
                    _limit=_settings().publish_daily_limit
                    if _limit>0:
                        try:limited('publishing-chat:youtube:daily',_limit,86400)
                        except Exception:raise PublishError('publication_daily_limit') from None
                # Revalidate after the potentially slow local probe, immediately before the external action.
                db.expire_all();authorized(db,identifier)
                uploaded=pub.run();receipt=verification(pub,uploaded['video_id'])
            receipt['verified_at']=now().isoformat()
            existing=STATE/('receipt-'+render.id+'.json')
            if existing.exists():
                saved=json.loads(existing.read_text());saved.update(verification=receipt,published_confirmed=receipt['published_confirmed']);atomic(existing,json.dumps(saved).encode())
            return receipt
    finally:os.close(lock)

class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args):pass
    def respond(self,status,body):
        payload=json.dumps(body).encode();self.send_response(status);self.send_header('Content-Type','application/json');self.send_header('Content-Length',str(len(payload)));self.end_headers();self.wfile.write(payload)
    def permitted(self):
        token=Path(TOKEN).read_text().strip()
        return len(token)>=40 and hmac.compare_digest(self.headers.get('Authorization',''),'Bearer '+token)
    def do_GET(self):
        if not self.permitted():return self.respond(401,{'error':'unauthorized'})
        if self.path!='/status':return self.respond(404,{})
        ready=all(p.is_file() for p in [Path('/run/secrets/youtube_oauth_client.json'),Path('/run/secrets/youtube_vault_keys'),STATE/'youtube-token.fernet'])
        self.respond(200,{'configured':ready,'channel_id':CHANNEL,'channel_name':CHANNEL_NAME})
    def do_POST(self):
        if not self.permitted():return self.respond(401,{'error':'unauthorized'})
        if self.path not in ('/publish','/thumbnail','/stats'):return self.respond(404,{})
        try:
            size=int(self.headers.get('Content-Length','0'))
            if not 0<size<=16384:raise ValueError()
            body=json.loads(self.rfile.read(size))
            if self.path=='/stats':
                self.respond(200,stats([str(value) for value in body.get('ids',[])][:50]));return
            identifier=str(UUID(body['job_id']))
            if self.path=='/thumbnail':
                self.respond(200,thumbnail(identifier,str(body.get('image_path',''))))
            else:
                self.respond(200,publish(identifier))
        except (PublishError,BlockingIOError) as exc:
            self.respond(409,{'error':str(exc) if isinstance(exc,PublishError) else 'publisher_busy'})
        except Exception:self.respond(503,{'error':'publishing_gateway_unavailable'})
class Server(HTTPServer):
    def get_request(self):
        sock,addr=super().get_request();sock.settimeout(15);return sock,addr
if __name__=='__main__':Server(('0.0.0.0',8090),Handler).serve_forever()

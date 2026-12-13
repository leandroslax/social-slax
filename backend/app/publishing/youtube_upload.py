"""Controlled single-video YouTube API publisher. State encrypted; no browser or scheduler."""
import argparse,fcntl,hashlib,json,os,re,time
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
import httpx
from cryptography.fernet import Fernet

EXPECTED='UCimnPyxiCCxl3i0HTYRtVWw'
BASE='https://www.googleapis.com/youtube/v3/'
UPLOAD='https://www.googleapis.com/upload/youtube/v3/videos'
THUMB='https://www.googleapis.com/upload/youtube/v3/thumbnails/set'
TOKEN='https://oauth2.googleapis.com/token'

SCOPES={'https://www.googleapis.com/auth/youtube.upload','https://www.googleapis.com/auth/youtube.readonly'}

class PublishError(Exception):pass


def atomic(path,data):
    tmp=path.with_name(path.name+'.tmp-'+str(os.getpid()))
    fd=os.open(tmp,os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o600)
    with os.fdopen(fd,'wb') as f:f.write(data);f.flush();os.fsync(f.fileno())
    os.replace(tmp,path)


def session_url(value):
    p=urlsplit(value)
    if p.scheme!='https' or p.hostname!='www.googleapis.com' or p.port is not None or p.username or p.password or p.fragment or p.path!='/upload/youtube/v3/videos' or not parse_qs(p.query).get('upload_id'):
        raise PublishError('invalid_upload_session_endpoint')
    return value


class Publisher:
    def __init__(self,state,manifest,media,transport=None):
        self.root=Path(state);self.manifest=manifest;self.media=Path(media)
        self.cipher=Fernet(Path('/run/secrets/youtube_vault_keys').read_bytes().strip())
        self.client=json.loads(Path('/run/secrets/youtube_oauth_client.json').read_text())
        self.auth=json.loads(self.cipher.decrypt((self.root/'youtube-token.fernet').read_bytes()))
        if self.auth.get('expected_channel')!=EXPECTED or self.auth.get('client_id')!=self.client['client_id']:
            raise PublishError('credential_binding_mismatch')
        self.http=httpx.Client(timeout=httpx.Timeout(60,connect=5,write=60),follow_redirects=False,trust_env=False,transport=transport)
        self.op_path=self.root/('upload-'+manifest['job_id']+'.fernet')
        self.op=json.loads(self.cipher.decrypt(self.op_path.read_bytes())) if self.op_path.exists() else {}
    def save(self):atomic(self.op_path,self.cipher.encrypt(json.dumps(self.op).encode()))
    def refresh(self):
        tokens=self.auth['tokens']
        r=self.http.post(TOKEN,data={'client_id':self.client['client_id'],'client_secret':self.client['client_secret'],'refresh_token':tokens['refresh_token'],'grant_type':'refresh_token'})
        if r.status_code!=200:raise PublishError('oauth_refresh_failed')
        new=r.json()
        if not new.get('access_token'):raise PublishError('oauth_refresh_invalid')
        self.auth['tokens']={**tokens,**new};self.auth['expires_at']=int(time.time())+int(new.get('expires_in',3600))
        atomic(self.root/'youtube-token.fernet',self.cipher.encrypt(json.dumps(self.auth).encode()))
    def request(self,method,url,**kwargs):
        if url not in (TOKEN,UPLOAD,THUMB) and not url.startswith(BASE):session_url(url)
        if self.auth.get('expires_at',0)<time.time()+120:self.refresh()
        headers=kwargs.pop('headers',{});headers['Authorization']='Bearer '+self.auth['tokens']['access_token']
        r=self.http.request(method,url,headers=headers,**kwargs)
        if r.status_code==401:
            self.refresh();headers['Authorization']='Bearer '+self.auth['tokens']['access_token'];r=self.http.request(method,url,headers=headers,**kwargs)
        return r
    def set_thumbnail(self,video_id,image_path):
        data=Path(image_path).read_bytes()
        ctype='image/png' if str(image_path).lower().endswith('.png') else 'image/jpeg'
        r=self.request('POST',THUMB,params={'videoId':video_id,'uploadType':'media'},content=data,headers={'Content-Type':ctype})
        if r.status_code not in (200,201):raise PublishError('thumbnail_failed_'+str(r.status_code))
        return {'ok':True,'video_id':video_id}
    def read(self,resource,params):
        if resource not in ('channels','playlistItems','videos','videoCategories'):raise PublishError('resource_not_allowed')
        r=self.request('GET',BASE+resource,params=params)
        if r.status_code!=200:raise PublishError('youtube_read_failed_'+str(r.status_code))
        return r.json().get('items',[])
    def verify_channel(self):
        channels=self.read('channels',{'part':'id,snippet,contentDetails','mine':'true'})
        channel=next((x for x in channels if x.get('id')==EXPECTED),None)
        if not channel:raise PublishError('wrong_channel')
        return channel
    def verify_manifest(self):
        m=self.manifest
        if m.get('channel_id')!=EXPECTED or not m.get('rights_confirmed') or m.get('state')!='exported' or m.get('visibility')!='public':raise PublishError('approved_manifest_required')
        if not self.op and m.get('valid_until',0)<time.time():raise PublishError('manifest_expired')
        h=hashlib.sha256()
        with self.media.open('rb') as f:
            for chunk in iter(lambda:f.read(1048576),b''):h.update(chunk)
        if h.hexdigest()!=m['sha256']:raise PublishError('file_hash_mismatch')
        if self.op and self.op.get('sha256')!=m['sha256']:raise PublishError('operation_hash_mismatch')
    def check_duplicate(self,channel):
        playlist=channel.get('contentDetails',{}).get('relatedPlaylists',{}).get('uploads')
        if not playlist:return
        rows=self.read('playlistItems',{'part':'snippet,contentDetails','playlistId':playlist,'maxResults':25})
        titles={self.manifest['title'].casefold(),'gta6-shorts-mascot','gta6 shorts mascot'}
        for row in rows:
            if row.get('snippet',{}).get('title','').casefold() in titles:raise PublishError('possible_existing_upload_review_required')
    def finish(self,data):
        identifier=data.get('id','')
        if not re.fullmatch(r'[A-Za-z0-9_-]{11}',identifier):raise PublishError('invalid_video_receipt')
        self.op.update(video_id=identifier,status='uploaded',url='https://www.youtube.com/watch?v='+identifier)
        self.op.pop('session_url',None);self.save()
        receipt={'job_id':self.manifest['job_id'],'video_id':identifier,'url':self.op['url'],'channel_id':EXPECTED,'requested_visibility':'public','sha256':self.manifest['sha256'],'status':'uploaded','uploaded_at':int(time.time())}
        atomic(self.root/('receipt-'+self.manifest['job_id']+'.json'),json.dumps(receipt,indent=2).encode())
        return receipt
    def _recent_match(self,channel):
        playlist=(channel.get('contentDetails') or {}).get('relatedPlaylists',{}).get('uploads')
        if not playlist:return ''
        try:items=self.read('playlistItems',{'part':'snippet','playlistId':playlist,'maxResults':20})
        except Exception:return ''
        want=self.manifest['title'].casefold()
        for item in items:
            snippet=item.get('snippet') or {}
            if (snippet.get('title') or '').casefold()==want:
                return (snippet.get('resourceId') or {}).get('videoId','')
        return ''
    def run(self):
        self.verify_manifest();channel=self.verify_channel()
        if self.op.get('video_id'):return {'video_id':self.op['video_id'],'url':self.op['url'],'already_uploaded':True}
        if not self.op:
            self.check_duplicate(channel)
            m=self.manifest;self.op={'job_id':m['job_id'],'sha256':m['sha256'],'status':'initializing'};self.save()
            body={'snippet':{'title':m['title'],'description':m['description'],'tags':m['tags'],'categoryId':'20','defaultLanguage':'pt-BR','defaultAudioLanguage':m.get('audio_language','pt-BR')},'status':{'privacyStatus':'public','selfDeclaredMadeForKids':False,'license':'youtube','embeddable':True}}
            try:r=self.request('POST',UPLOAD,params={'uploadType':'resumable','part':'snippet,status','notifySubscribers':'true'},json=body,headers={'X-Upload-Content-Type':'video/mp4','X-Upload-Content-Length':str(self.media.stat().st_size)})
            except httpx.HTTPError as exc:
                self.op={}; self.save()
                found=self._recent_match(channel)
                if found:return self.finish({'id':found})
                raise PublishError('init_http_'+type(exc).__name__+'_'+str(exc)[:90].replace(' ','_')) from None
            if r.status_code not in (200,201):
                self.op={}; self.save()
                raise PublishError('upload_initialization_failed_'+str(r.status_code)+'_'+(r.text or '')[:120].replace(' ','_'))
            self.op.update(session_url=session_url(r.headers.get('Location','')),status='uploading');self.save()
        if not self.op.get('session_url'):
            found=self._recent_match(channel)
            if found:return self.finish({'id':found})
            raise PublishError('ambiguous_initialization_review_required')
        total=self.media.stat().st_size;url=session_url(self.op['session_url']);offset=0
        r=self.request('PUT',url,headers={'Content-Length':'0','Content-Range':'bytes */'+str(total)},content=b'')
        if r.status_code in (200,201):return self.finish(r.json())
        if r.status_code!=308:raise PublishError('upload_resume_failed_'+str(r.status_code))
        match=re.fullmatch(r'bytes=0-([0-9]+)',r.headers.get('Range',''));offset=int(match[1])+1 if match else 0
        with self.media.open('rb') as f:
            while offset<total:
                f.seek(offset);chunk=f.read(min(8*1024*1024,total-offset));end=offset+len(chunk)-1
                try:r=self.request('PUT',url,headers={'Content-Type':'video/mp4','Content-Length':str(len(chunk)),'Content-Range':f'bytes {offset}-{end}/{total}'},content=chunk)
                except httpx.HTTPError:raise PublishError('chunk_unconfirmed_resume_same_session') from None
                if r.status_code in (200,201):return self.finish(r.json())
                if r.status_code!=308:raise PublishError('upload_chunk_failed_'+str(r.status_code))
                match=re.fullmatch(r'bytes=0-([0-9]+)',r.headers.get('Range',''))
                new_offset=int(match[1])+1 if match else 0
                if not offset<new_offset<=total:raise PublishError('upload_progress_invalid')
                offset=new_offset;self.op['offset']=offset;self.save();print(json.dumps({'uploaded_bytes':offset,'total_bytes':total}),flush=True)
        raise PublishError('final_upload_receipt_missing')


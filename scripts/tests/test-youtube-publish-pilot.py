import importlib.util,tempfile,json,time,hashlib
from pathlib import Path
import httpx
from cryptography.fernet import Fernet
spec=importlib.util.spec_from_file_location('publisher','/code/youtube-publish-pilot.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
with tempfile.TemporaryDirectory() as temp:
 root=Path(temp);media=root/'pilot.mp4';media.write_bytes(b'synthetic-video-for-network-mocks')
 counts={'post':0,'chunks':0};interrupted={'enabled':True,'offset':0}
 def handler(request):
  url=str(request.url)
  if request.method=='GET' and '/channels?' in url:return httpx.Response(200,json={'items':[{'id':m.EXPECTED,'contentDetails':{'relatedPlaylists':{'uploads':'playlist'}}}]})
  if request.method=='GET' and '/playlistItems?' in url:return httpx.Response(200,json={'items':[]})
  if request.method=='POST':counts['post']+=1;return httpx.Response(200,headers={'Location':m.UPLOAD+'?upload_id=synthetic'})
  if request.method=='PUT' and request.headers.get('Content-Range','').startswith('bytes */'):
   return httpx.Response(308,headers={'Range':'bytes=0-2'} if interrupted['offset'] else {})
  if request.method=='PUT':
   counts['chunks']+=1
   if interrupted['enabled']:
    interrupted['enabled']=False;interrupted['offset']=3;raise httpx.ReadError('synthetic interrupted response')
   assert request.headers['Content-Range'].startswith('bytes 3-')
   return httpx.Response(200,json={'id':'abcdefghijk'})
  raise AssertionError('unexpected mock request')
 pub=m.Publisher.__new__(m.Publisher);pub.root=root;pub.media=media;pub.manifest={'job_id':'synthetic-job','channel_id':m.EXPECTED,'rights_confirmed':True,'state':'exported','visibility':'public','valid_until':time.time()+300,'sha256':hashlib.sha256(media.read_bytes()).hexdigest(),'title':'Synthetic pilot title','description':'Synthetic description','tags':['test']}
 m.AUTHORIZED_PILOTS['synthetic-job']=pub.manifest['sha256']
 pub.cipher=Fernet(Fernet.generate_key());pub.client={'client_id':'synthetic','client_secret':'synthetic'};pub.auth={'tokens':{'access_token':'synthetic'},'expires_at':time.time()+3600};pub.http=httpx.Client(transport=httpx.MockTransport(handler),trust_env=False);pub.op_path=root/'operation.fernet';pub.op={}
 try:pub.run()
 except m.PublishError as exc:assert str(exc)=='chunk_unconfirmed_resume_same_session'
 else:raise AssertionError('network interruption was ignored')
 assert counts['post']==1 and pub.op.get('session_url')
 receipt=pub.run();assert receipt['video_id']=='abcdefghijk' and counts['post']==1
 again=pub.run();assert again['already_uploaded'] and counts['post']==1
 payload=json.loads(pub.cipher.decrypt(pub.op_path.read_bytes()));assert payload['video_id']=='abcdefghijk' and 'session_url' not in payload
 original_sha=pub.manifest['sha256'];pub.manifest['job_id']='unapproved-job'
 try:pub.verify_manifest()
 except m.PublishError as exc:assert str(exc)=='specific_pilot_not_authorized'
 else:raise AssertionError('unapproved pilot accepted')
 pub.manifest['job_id']='synthetic-job'
 pub.manifest['sha256']='0'*64
 m.AUTHORIZED_PILOTS['synthetic-job']='0'*64
 try:pub.verify_manifest()
 except m.PublishError as exc:assert str(exc)=='file_hash_mismatch'
 else:raise AssertionError('wrong file accepted')
 for bad in ['http://www.googleapis.com/upload/youtube/v3/videos?upload_id=x','https://evil.example/upload/youtube/v3/videos?upload_id=x','https://user@www.googleapis.com/upload/youtube/v3/videos?upload_id=x']:
  try:m.session_url(bad)
  except m.PublishError:pass
  else:raise AssertionError('unsafe session URL accepted')
 print('Synthetic publisher passed: resumed same session after interruption, one initialization, idempotent receipt, encrypted state, file hash and endpoint validation. No real upload.')

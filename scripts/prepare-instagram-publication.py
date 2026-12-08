import json,time,hashlib,os
from pathlib import Path
from sqlalchemy import select
from app.db import SessionLocal
from app.models import User
from app.reshare48.models import ReshareJob,ReshareSource
from app.reshare48 import service
with SessionLocal() as db:
 j=db.get(ReshareJob,'a94fa52b-89c4-4fcf-b712-4633a84ad8e7');s=db.get(ReshareSource,j.source_id)
 path=service.download_file(j,s,db);ed=j.editorial
 h=hashlib.sha256()
 with path.open('rb') as f:
  for chunk in iter(lambda:f.read(1048576),b''):h.update(chunk)
 assert h.hexdigest()==ed['pilot_validation']['output_sha256']
 manifest={'job_id':j.id,'channel_id':'UCimnPyxiCCxl3i0HTYRtVWw','rights_confirmed':True,'rights_basis':'user_declared_creator_authorization','state':j.state,'visibility':'public','valid_until':int(time.time())+600,'sha256':h.hexdigest(),'title':ed['title'],'description':ed.get('description') or ed['caption'],'tags':ed['tags'],'audio_language':'en'}
 assert len(manifest['title'])<=100 and len(manifest['description'])<=5000
 target=path.parent/'youtube-publish-manifest.json';target.write_text(json.dumps(manifest,ensure_ascii=False,indent=2));target.chmod(0o600)
 user=db.scalar(select(User).where(User.role=='admin',User.active==True));service._audit(db,user,'reshare.youtube_api_publish_requested',j.id,{'channel_id':manifest['channel_id'],'visibility':'public','sha256':manifest['sha256']});db.commit()
 print('Fresh approved manifest prepared; no transmission yet.')

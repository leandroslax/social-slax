from pathlib import Path
import json,subprocess
p=Path('/home/ubuntu/social-instagram-upload/publication-check.json');data=json.loads(p.read_text())
assert data['video_id']=='x0C9uK2j1wc' and data['channel_id']=='UCimnPyxiCCxl3i0HTYRtVWw'
code='''import json,sys
from sqlalchemy import select
from app.db import SessionLocal
from app.models import User,now
from app.reshare48.models import ReshareJob
from app.reshare48.service import _audit
r=json.loads(sys.argv[1]);confirmed=r.get("privacy")=="public" and r.get("upload_status")=="processed"
with SessionLocal() as db:
 j=db.get(ReshareJob,"a94fa52b-89c4-4fcf-b712-4633a84ad8e7");e=dict(j.editorial or {})
 receipt={**r,"real":True,"method":"youtube_data_api_from_ec2","published_confirmed":confirmed,"verified_at":now().isoformat()}
 e["publication_receipt"]=receipt;e["publication_executed"]=True;e["publication_blockers"]=[];e["publication_attempt"]={"status":"published" if confirmed else "uploaded_processing","method":"youtube_data_api_from_ec2"};j.editorial=e
 u=db.scalar(select(User).where(User.role=="admin",User.active==True));_audit(db,u,"reshare.youtube_api_publication_verified" if confirmed else "reshare.youtube_api_uploaded",j.id,receipt);db.commit()
 print(json.dumps({"recorded":True,"published_confirmed":confirmed,"url":r["url"]}))
'''
subprocess.run(['docker','exec','slax-social-ohio-api-1','python','-c',code,json.dumps(data)],check=True)
r=Path('/opt/slax-social/private/youtube-live-state');receipt=r/'receipt-a94fa52b-89c4-4fcf-b712-4633a84ad8e7.json';v=json.loads(receipt.read_text());v.update(verification=data,published_confirmed=data.get('privacy')=='public' and data.get('upload_status')=='processed');receipt.write_text(json.dumps(v,indent=2));receipt.chmod(0o600)

"""Operator-only profile materialization. No HTTP endpoint executes Docker."""
import json,sys
from datetime import timedelta
from uuid import UUID
from sqlalchemy import select,text
from ..db import RootSessionLocal,SessionLocal,Base
from ..models import User,EditorialSettings,now
from .models import Registration,Identity,Workspace,Membership
from .service import utc,runtime,materialize,event
from .context import current_workspace

def next_plan():
    with RootSessionLocal() as db:
        rows=list(db.scalars(select(Registration).where(Registration.state=='provisioning').order_by(Registration.confirmed_at).with_for_update(skip_locked=True).limit(5)))
        for row in rows:
            if row.lease_until and utc(row.lease_until)>now():continue
            if row.attempts>=3:
                row.state='failed';row.error_code='profile_provisioning_failed';db.commit();continue
            row.attempts+=1;row.lease_until=now()+timedelta(minutes=5);db.commit()
            return {'registration_id':row.id,'workspace_id':str(UUID(row.workspace_id)),'identity_id':str(UUID(row.identity_id))}
    return None

def profiles():
    with RootSessionLocal() as db:
        return [{'workspace_id':w.id,'active':w.active} for w in db.scalars(select(Workspace)) if not w.runtime.get('root') and (w.active or w.runtime.get('provisioning'))]

def initialize(identifier,data):
    identifier=str(UUID(identifier))
    with RootSessionLocal() as db:
        row=db.scalar(select(Registration).where(Registration.workspace_id==identifier).with_for_update())
        if not row or not row.confirmed_at or row.state not in ('provisioning','active'):raise ValueError('verified_registration_required')
        person=db.get(Identity,row.identity_id);w=db.get(Workspace,identifier)
        if not person or not person.email_verified_at or not w or w.owner_id!=person.id:raise ValueError('registration_binding_mismatch')
        expected={'db_host':'accounts18-'+identifier+'-db','redis_host':'accounts18-'+identifier+'-redis','db_name':'accounts18_'+identifier.replace('-',''),'db_user':'accounts18_'+identifier.replace('-',''),'media_root':'/data/workspaces/'+identifier,'secret_dir':'/run/secrets/accounts18/'+identifier}
        if data!=expected:raise ValueError('private_runtime_mismatch')
        w.runtime={**data,'provisioning':True};db.commit()
        context=runtime(w,person,'owner');mark=current_workspace.set(context)
        try:
            with SessionLocal() as leaf:
                Base.metadata.create_all(leaf.get_bind())
                if not leaf.get(EditorialSettings,1):leaf.add(EditorialSettings(id=1,brand_name=w.name[:60]))
                leaf.execute(text('CREATE TABLE IF NOT EXISTS alembic_version (version_num VARCHAR(32) NOT NULL PRIMARY KEY)'))
                if not leaf.execute(text('SELECT version_num FROM alembic_version')).first():leaf.execute(text("INSERT INTO alembic_version VALUES ('021_public_registration')"))
                leaf.commit()
        finally:current_workspace.reset(mark)
        materialize(person,w,'owner')
        person.active=True;w.active=True;w.runtime=data;membership=db.get(Membership,(w.id,person.id));membership.active=True
        row.state='active';row.lease_until=None;row.error_code='';event(db,'registration.profile_ready',w.id,person.id);db.commit()
        return {'active':True,'workspace_id':identifier}

def failed(identifier):
    with RootSessionLocal() as db:
        row=db.get(Registration,str(UUID(identifier)))
        if row and row.state=='provisioning':row.error_code='profile_provisioning_failed';row.lease_until=now()+timedelta(seconds=30);db.commit()

def root_identity():
    from uuid import uuid4
    with RootSessionLocal() as db:
        owners=list(db.scalars(select(User)))
        if len(owners)!=1 or owners[0].role!='admin':raise ValueError('legacy_team_review_required')
        user=owners[0];person=db.get(Identity,user.id)
        if person:return {'root_workspace_id':person.default_workspace_id,'existing':True}
        wid=str(uuid4());person=Identity(id=user.id,email=user.email.lower(),name=user.name,password_hash=user.password_hash,default_workspace_id=wid,active=user.active,email_verified_at=now());db.add(person);db.flush();db.add(Workspace(id=wid,name='Meu perfil',kind='private',owner_id=user.id,runtime={'root':True},active=True));db.flush();db.add(Membership(workspace_id=wid,identity_id=user.id,role='owner',active=True));db.commit();return {'root_workspace_id':wid,'existing':False}

if __name__=='__main__':
    # Imports register all business models before metadata materialization.
    from ..main import app
    action=sys.argv[1]
    if action=='next':value=next_plan()
    elif action=='list':value=profiles()
    elif action=='initialize':value=initialize(sys.argv[2],json.load(sys.stdin))
    elif action=='failed':value=failed(sys.argv[2])
    elif action=='root':value=root_identity()
    else:raise SystemExit(2)
    print(json.dumps(value),flush=True)

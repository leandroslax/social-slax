from celery import Celery

from .config import settings

celery = Celery('slax_social', broker=settings().redis_url, backend=settings().redis_url)
celery.conf.update(timezone='America/Sao_Paulo', enable_utc=True, worker_concurrency=1,
                   worker_prefetch_multiplier=1, task_time_limit=300, task_soft_time_limit=270,
                   task_serializer='json', accept_content=['json'], result_serializer='json',
                   result_expires=3600, task_default_queue='slax-social')

from .intelligence.tasks import analyze, collect, scheduled_collection  # noqa: E402

celery.task(name='slax.radar.collect')(collect)
celery.task(name='slax.radar.analyze')(analyze)
celery.task(name='slax.radar.scheduled')(scheduled_collection)
celery.conf.beat_schedule = {'rss-every-four-hours': {'task': 'slax.radar.scheduled', 'schedule': 14400.0}}

from .studio.tasks import produce, maintenance  # noqa: E402
celery.task(bind=True, name='slax.studio.produce', acks_late=True, reject_on_worker_lost=True,
            soft_time_limit=850, time_limit=900)(produce)
celery.task(name='slax.studio.maintenance')(maintenance)
celery.conf.beat_schedule['studio-maintenance'] = {'task': 'slax.studio.maintenance', 'schedule': 300.0,
                                                'options': {'queue': 'slax-video'}}


@celery.task(name='slax.health')
def health():
    return {'status': 'ok', 'publication_enabled': False}


from .audiovisual.tasks import execute as simulate_audiovisual  # noqa: E402
celery.task(bind=True, name='slax.audiovisual.simulate', acks_late=True, reject_on_worker_lost=True,
            soft_time_limit=550, time_limit=600)(simulate_audiovisual)

from .audiovisual.tasks import maintenance as audiovisual_maintenance  # noqa: E402
celery.task(name='slax.audiovisual.maintenance')(audiovisual_maintenance)
celery.conf.beat_schedule['audiovisual-maintenance'] = {
    'task':'slax.audiovisual.maintenance','schedule':300.0,'options':{'queue':'slax-social'}}

from .professional.tasks import render_job  # noqa: E402
celery.task(name='slax.professional.render', acks_late=True, soft_time_limit=280,
            time_limit=300)(render_job)

# Pure local planning, disabled by default and unavailable in production environment.
from .editorial.tasks import plan_due  # noqa: E402
celery.task(name='slax.editorial.plan', acks_late=True)(plan_due)
if settings().environment in ('test', 'development') and settings().editorial_planner_enabled:
    celery.conf.beat_schedule['editorial-local-planning'] = {'task': 'slax.editorial.plan', 'schedule': 60.0}

from .production35.service import execute as production35_execute  # noqa: E402
celery.task(name='slax.production35.render', acks_late=True, reject_on_worker_lost=True, soft_time_limit=550, time_limit=600)(production35_execute)
from .production35.service import maintenance as production35_maintenance  # noqa: E402
celery.task(name='slax.production35.maintenance')(production35_maintenance)
if settings().environment in ('test', 'development') and settings().av35_enabled:
    celery.conf.beat_schedule['production35-isolated-recovery'] = {'task':'slax.production35.maintenance','schedule':60.0}

from .videoapi.service import tick_job as videoapi_tick  # noqa: E402
celery.task(name='slax.videoapi.tick')(videoapi_tick)
if settings().environment in ('test', 'development') and settings().videoapi_enabled:
    celery.conf.beat_schedule['videoapi-poll'] = {'task': 'slax.videoapi.tick', 'schedule': 60.0}

from .social.service import tick_job as social_tick  # noqa: E402
celery.task(name='slax.social.tick')(social_tick)
if settings().environment in ('test', 'development') and settings().social_enabled:
    celery.conf.beat_schedule['social-tick'] = {'task': 'slax.social.tick', 'schedule': 60.0}

from .automation37.service import tick as automation37_tick, execute as automation37_execute  # noqa: E402
celery.task(name='slax.automation37.advance', acks_late=True, soft_time_limit=250, time_limit=270)(automation37_execute)
celery.task(name='slax.automation37.tick', soft_time_limit=50, time_limit=60)(automation37_tick)
if settings().environment in ('test','development') and settings().av35_enabled:
    celery.conf.beat_schedule['automation37-isolated']={'task':'slax.automation37.tick','schedule':60.0}


from .reshare48.tasks import render as reshare_render  # noqa: E402
celery.task(name='slax.reshares.render', acks_late=True, soft_time_limit=550, time_limit=600)(reshare_render)

from .editorialpro.service import run_job as pro_execute, tick as pro_tick, available as pro_available  # noqa: E402
celery.task(name='slax.pro.execute',acks_late=True,reject_on_worker_lost=True,soft_time_limit=550,time_limit=600)(pro_execute)
celery.task(name='slax.pro.tick',soft_time_limit=50,time_limit=60)(pro_tick)
if pro_available():
    celery.conf.beat_schedule['pro-isolated-tick']={'task':'slax.pro.tick','schedule':60.0,'options':{'queue':'slax-video'}}

from .publishing.workflow import execute as publishing_execute
celery.task(name='slax.publishing.execute',acks_late=True,reject_on_worker_lost=True,soft_time_limit=1120,time_limit=1200)(publishing_execute)

# Only the HTTP gateway uses dynamic routing; dedicated workers have static DB/broker scope.
if settings().accounts_enabled:
    from .accounts18.dispatch import WorkspaceDispatcher
    celery = WorkspaceDispatcher(celery)


from .publishing.scheduler import run_scheduled as publishing_scheduled
celery.task(name='slax.publishing.scheduled')(publishing_scheduled)
celery.conf.beat_schedule['publishing-scheduled']={'task':'slax.publishing.scheduled','schedule':60.0}
from .longcuts.tasks import render as longcuts_render  # noqa: E402
celery.task(name='slax.longcuts.render', acks_late=True, soft_time_limit=3000, time_limit=3600)(longcuts_render)

from .feeds.service import tick as feeds_tick, run_by_id as feeds_run  # noqa: E402
celery.task(name='slax.feeds.tick')(feeds_tick)
celery.task(name='slax.feeds.run', acks_late=True)(feeds_run)
celery.conf.beat_schedule['feeds-tick'] = {'task': 'slax.feeds.tick', 'schedule': 120.0}


from celery.schedules import crontab  # noqa: E402
from .publishing.daily import requeue_quota as publishing_daily, publish_pool  # noqa: E402
celery.task(name='slax.publishing.daily')(publishing_daily)
celery.conf.beat_schedule['publishing-daily'] = {'task': 'slax.publishing.daily', 'schedule': crontab(hour=9, minute=0)}
celery.task(name='slax.publishing.pool')(publish_pool)
celery.conf.beat_schedule['publishing-pool'] = {'task': 'slax.publishing.pool', 'schedule': crontab(minute=15)}

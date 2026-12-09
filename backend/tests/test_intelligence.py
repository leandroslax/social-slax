import json
import socket
from datetime import timedelta
from email.utils import format_datetime
from unittest.mock import Mock

import httpx
import pytest
from sqlalchemy import func, select

from app.db import SessionLocal
from app.models import Brief, now
from app.intelligence import fetch as net, qwen, router, tasks
from app.intelligence.feeds import canonical_url, parse_feed, plain
from app.intelligence.models import Analysis, Article, ResearchJob, Source, Trend
from app.intelligence.service import RIGHTS, assess, evidence, fingerprint, ingest, trend_dict


def rss(title='Florianópolis amplia atendimento na rede municipal de saúde', link='https://news.example.com/noticia', excerpt='Informações do serviço público municipal.', published=None):
    return f'<rss version="2.0"><channel><item><title>{title}</title><link>{link}</link><description>{excerpt}</description><pubDate>{published or format_datetime(now())}</pubDate></item></channel></rss>'.encode()


@pytest.fixture
def seeded(admin, monkeypatch):
    with SessionLocal() as db:
        for sid, group in [('one', 'Instituição A'), ('two', 'Instituição B'), ('three', 'Instituição C')]:
            db.add(Source(id=sid, name='Fonte ' + sid, feed_url=f'https://{sid}.example.com/feed/',
                          publisher_group=group, region='Santa Catarina', rights_notes=RIGHTS))
        db.commit()
        ingest(db, db.get(Source, 'one'), parse_feed(rss(), 'https://news.example.com/feed/'))
        db.commit()
    monkeypatch.setattr(router, 'dispatch', lambda job: None)
    return admin


def trend_id():
    with SessionLocal() as db:
        return db.scalar(select(Trend.id))


def test_rss_atom_dates_and_html():
    article = parse_feed(rss(excerpt='&lt;script&gt;bad()&lt;/script&gt;Texto &lt;b&gt;seguro&lt;/b&gt;'), 'https://news.example.com/feed/')[0]
    assert article['excerpt'] == 'Texto seguro'
    assert article['published_at'] and article['date_warning'] is None
    atom = b'<feed xmlns="http://www.w3.org/2005/Atom"><entry><title>Uma noticia cientifica</title><link href="https://news.example.com/atom"/><updated>2099-01-01T00:00:00Z</updated></entry></feed>'
    article = parse_feed(atom, 'https://news.example.com/feed/')[0]
    assert article['published_at'] is None and article['date_warning'] == 'future_date'
    assert plain('<style>x</style>ok', 100) == 'ok'
    assert canonical_url('https://news.example.com/path/?utm_source=a&amp=1') == 'https://news.example.com/path?amp=1'


@pytest.mark.parametrize('url', ['http://example.com/feed', 'https://127.0.0.1/x', 'https://[::1]/x', 'https://169.254.169.254/latest/meta-data', 'https://user:password@example.com/rss', 'https://example.com:8080/rss', 'https://service.local/rss', 'https://localhost/rss', 'https://example.com/feed#fragment'])
def test_ssrf_url_rejected(url):
    with pytest.raises(net.FetchError):
        net.validate_url(url)


@pytest.mark.parametrize('address', ['127.0.0.1', '10.0.0.1', '169.254.169.254', '172.16.0.1', '192.168.1.1', '::1', '::ffff:127.0.0.1'])
def test_private_dns_rejected(address, monkeypatch):
    monkeypatch.setattr(socket, 'getaddrinfo', lambda *a, **k: [(2, 1, 6, '', (address, 443))])
    with pytest.raises(net.FetchError, match='address_blocked'):
        net.public_addresses('public.example.com')


def test_dns_pinning(monkeypatch):
    connected = Mock()
    monkeypatch.setattr(socket, 'create_connection', connected)
    connection = net.PinnedConnection('news.example.com', '93.184.216.34')
    context = Mock()
    connection._context = context
    connection.connect()
    connected.assert_called_once_with(('93.184.216.34', 443), timeout=8)
    context.wrap_socket.assert_called_once_with(connected.return_value, server_hostname='news.example.com')


def test_redirect_and_body_limits(monkeypatch):
    monkeypatch.setattr(net, 'public_addresses', lambda host: ['93.184.216.34'])
    response = Mock(status=302)
    response.getheaders.return_value = [('Location', 'https://evil.example.com/feed')]
    connection = Mock()
    connection.getresponse.return_value = response
    monkeypatch.setattr(net, 'PinnedConnection', lambda *a: connection)
    with pytest.raises(net.FetchError, match='redirect_blocked'):
        net.fetch('https://news.example.com/feed')
    response.status = 200
    response.getheaders.return_value = []
    response.read1.side_effect = [b'x' * 11]
    with pytest.raises(net.FetchError, match='body_too_large'):
        net.fetch('https://news.example.com/feed', max_bytes=10)
    response.status = 429
    response.getheaders.return_value = [('Retry-After', '999999')]
    with pytest.raises(net.FetchError) as error:
        net.fetch('https://news.example.com/feed')
    assert error.value.retry_seconds == 86400


def test_xml_entities_rejected():
    xml = b'<!DOCTYPE rss [<!ENTITY secret SYSTEM "file:///etc/passwd">]><rss><channel><item><title>&secret;</title></item></channel></rss>'
    with pytest.raises(net.FetchError, match='invalid_xml'):
        parse_feed(xml, 'https://news.example.com/feed/')
    with pytest.raises(net.FetchError, match='body_too_large'):
        parse_feed(b'x' * 524289, 'https://news.example.com/feed/')


def test_deduplication_and_ranking(seeded):
    with SessionLocal() as db:
        source = db.get(Source, 'one')
        result = ingest(db, source, parse_feed(rss(), 'https://news.example.com/feed/'))
        assert result['duplicates'] == 1 and result['created'] == 0
        ingest(db, db.get(Source, 'two'), parse_feed(rss(link='https://news.example.com/outra', excerpt='Outra instituição detalha os horários e os locais.'), 'https://news.example.com/feed/'))
        db.commit()
        assert db.scalar(select(func.count()).select_from(Trend)) == 1
        trend = db.scalar(select(Trend))
        value = trend_dict(db, trend)
        assert value['article_count'] == 2 and value['publisher_groups'] == 2
        assert value['verification'] == 'partial' and value['human_reviewed'] is False
        assert value['region'] == 'Florianópolis' and 0 <= value['editorial_score'] <= 100
        assert 'popularity' not in value
        old = parse_feed(rss(link='https://news.example.com/old', published=format_datetime(now() - timedelta(days=9))), 'https://news.example.com/feed/')
        assert ingest(db, source, old)['stale'] == 1


def test_verification_and_stale_evidence(seeded):
    client = seeded
    tid = trend_id()
    detail = client.get('/api/radar/trends/' + tid).json()
    data = {'state': 'confirmed', 'notes': 'A equipe conferiu os dados nas fontes originais.',
            'evidence_ids': [a['id'] for a in detail['articles']], 'fingerprint': detail['fingerprint']}
    assert client.post(f'/api/radar/trends/{tid}/verification', json=data).status_code == 422
    with SessionLocal() as db:
        ingest(db, db.get(Source, 'two'), parse_feed(rss(link='https://news.example.com/second', excerpt='Horários conferidos por uma instituição distinta.'), 'https://news.example.com/feed/'))
        db.commit()
    assert client.post(f'/api/radar/trends/{tid}/verification', json=data).status_code == 409
    detail = client.get('/api/radar/trends/' + tid).json()
    data.update(evidence_ids=[a['id'] for a in detail['articles']], fingerprint=detail['fingerprint'])
    response = client.post(f'/api/radar/trends/{tid}/verification', json=data)
    assert response.json()['human_reviewed'] is True
    with SessionLocal() as db:
        ingest(db, db.get(Source, 'three'), parse_feed(rss(link='https://news.example.com/third', excerpt='Nova informação modifica o conjunto de evidências.'), 'https://news.example.com/feed/'))
        db.commit()
    assert client.get('/api/radar/trends/' + tid).json()['human_reviewed'] is False


def test_numeric_inconsistency_and_copies(seeded):
    with SessionLocal() as db:
        for i, sid in enumerate(['one', 'two']):
            ingest(db, db.get(Source, sid), parse_feed(rss(title=f'Florianópolis confirma {10 + i} vagas novas na rede de saúde', link=f'https://news.example.com/number{i}', excerpt=f'Informe {i}.'), 'https://news.example.com/feed/'))
        db.commit()
        flagged = list(db.scalars(select(Trend).where(Trend.verification == 'contradictory')))
        assert flagged and flagged[0].flags
        first = db.scalar(select(Trend).where(Trend.title.like('%amplia%')))
        ingest(db, db.get(Source, 'two'), parse_feed(rss(link='https://news.example.com/copy'), 'https://news.example.com/feed/'))
        db.commit()
        assert trend_dict(db, first)['publisher_groups'] == 1


def test_conversion_preserves_human_approval(seeded):
    client = seeded
    tid = trend_id()
    detail = client.get('/api/radar/trends/' + tid).json()
    path = f'/api/radar/trends/{tid}/convert'
    result = client.post(path, json={'fingerprint': detail['fingerprint']})
    assert result.status_code == 201 and result.json()['status'] == 'draft'
    assert client.post(path, json={'fingerprint': detail['fingerprint']}).json()['brief_id'] == result.json()['brief_id']
    with SessionLocal() as db:
        brief = db.get(Brief, result.json()['brief_id'])
        assert brief.risk == 'sensitive' and brief.verified_by is None
        assert db.scalar(select(func.count()).select_from(Brief)) == 1
    assert client.post('/api/briefs/' + result.json()['brief_id'] + '/review', json={'action': 'approve', 'version': 1}).status_code == 409


def test_collection_and_robots_failure(seeded, monkeypatch):
    monkeypatch.setattr(tasks, 'robots_policy', lambda url: 0)
    monkeypatch.setattr(tasks, 'fetch', lambda *a, **k: net.Document(200, rss(link='https://one.example.com/coleta'), {'etag': 'version1'}))
    job = seeded.post('/api/radar/collect', json={}).json()
    tasks.collect(job['id'])
    result = seeded.get('/api/radar/jobs/' + job['id']).json()
    assert result['state'] == 'succeeded'
    assert result['details']['sources_ok'] == 3
    assert seeded.post('/api/radar/collect', json={}).status_code == 429
    with SessionLocal() as db:
        for source in db.scalars(select(Source)):
            source.next_allowed = now() - timedelta(minutes=1)
        failure = ResearchJob(kind='collect')
        db.add(failure)
        db.commit()
        fid = failure.id
    def denied(url):
        raise net.FetchError('robots_denied')
    monkeypatch.setattr(tasks, 'robots_policy', denied)
    tasks.collect(fid)
    assert seeded.get('/api/radar/jobs/' + fid).json()['state'] == 'failed'
    assert seeded.get('/api/radar/sources').json()[0]['last_error'] == 'robots_denied'


def suggestion(rows):
    return {'summary': 'Segundo os trechos consultados, a cidade amplia o atendimento.',
            'suggested_titles': ['Florianópolis amplia serviços de saúde'], 'category': 'Saúde', 'keywords': ['saúde'],
            'comparison': 'Os trechos são limitados; confira as matérias completas.', 'evidence_ids': [rows[0][0].id]}


def test_qwen_contract_failure_and_timeout(seeded, monkeypatch):
    with SessionLocal() as db:
        rows = evidence(db, trend_id())
        good = suggestion(rows)
        def responder(request):
            if request.url.path == '/v1/models':
                return httpx.Response(200, json={'data': [{'id': '/models/Qwen-local.gguf'}]})
            payload = json.loads(request.content)
            assert payload['max_tokens'] <= 640 and payload['stream'] is False
            assert len(payload['messages'][1]['content']) < 6000
            return httpx.Response(200, json={'choices': [{'message': {'content': json.dumps(good)}}], 'usage': {'prompt_tokens': 250, 'completion_tokens': 120}})
        monkeypatch.setattr(qwen, 'client', lambda: httpx.Client(transport=httpx.MockTransport(responder), base_url='http://test'))
        result, model, tokens, _ = qwen.generate(rows)
        assert model == 'Qwen-local.gguf' and tokens['completion_tokens'] == 120
        assert result['evidence_ids'] == good['evidence_ids']
        good['evidence_ids'] = ['invented-id']
        with pytest.raises(qwen.QwenError, match='qwen_invalid_evidence'):
            qwen.generate(rows)
        def timeout(request):
            raise httpx.ReadTimeout('sensitive upstream diagnostic')
        monkeypatch.setattr(qwen, 'client', lambda: httpx.Client(transport=httpx.MockTransport(timeout), base_url='http://test'))
        with pytest.raises(qwen.QwenError, match='^qwen_timeout$'):
            qwen.generate(rows)


def test_analysis_metrics_cache_and_invalid_output(seeded, monkeypatch):
    calls = []
    def generate(rows):
        calls.append(1)
        return suggestion(rows), 'Qwen-local.gguf', {'prompt_tokens': 250, 'completion_tokens': 120}, 300
    monkeypatch.setattr(tasks, 'generate', generate)
    tid = trend_id()
    first = seeded.post(f'/api/radar/trends/{tid}/analyze', json={}).json()
    tasks.analyze(first['id'])
    second = seeded.post(f'/api/radar/trends/{tid}/analyze', json={}).json()
    tasks.analyze(second['id'])
    assert len(calls) == 1
    assert seeded.get('/api/radar/jobs/' + second['id']).json()['details']['cached'] is True
    with SessionLocal() as db:
        trend = db.get(Trend, tid)
        assert trend.verification != 'confirmed' and trend.reviewed_by is None
        analysis = db.scalar(select(Analysis))
        assert analysis.prompt_tokens == 250 and analysis.state == 'succeeded'
        assert analysis.result['summary'].startswith('Segundo')


def test_radar_rbac_and_inputs(seeded):
    client = seeded
    assert client.post('/api/radar/sources', json={'name': 'Fonte', 'region': 'SC', 'publisher_group': 'Grupo', 'feed_url': 'https://127.0.0.1/rss', 'rights_notes': RIGHTS}).status_code == 422
    assert client.get('/api/radar/trends?region=Florian%C3%B3polis').json()['total'] == 1
    assert client.get('/api/radar/trends?region=Outra').json()['total'] == 0
    assert client.get('/api/radar/analyses?limit=500').status_code == 422
    client.post('/api/users', json={'name': 'Leitor', 'email': 'reader@example.com', 'password': 'reader-password-long', 'role': 'viewer'})
    client.post('/api/auth/logout', json={})
    client.post('/api/auth/login', json={'email': 'reader@example.com', 'password': 'reader-password-long'})
    assert client.get('/api/radar/trends').status_code == 200
    assert client.post('/api/radar/collect', json={}).status_code == 403
    assert client.post(f'/api/radar/trends/{trend_id()}/analyze', json={}).status_code == 403
    client.post('/api/auth/logout', json={})
    assert client.get('/api/radar/trends').status_code == 401


def test_missing_dates_have_no_freshness(seeded):
    with SessionLocal() as db:
        trend = db.scalar(select(Trend))
        article = db.scalar(select(Article))
        article.published_at = None
        db.flush()
        assert trend_dict(db, trend)['score_components']['recency'] == 0
        assert fingerprint(evidence(db, trend.id))
        assess(db, trend)


def test_host_resource_guard(seeded, monkeypatch):
    from app.config import settings
    monkeypatch.setattr(settings(), 'environment', 'production')
    monkeypatch.setattr(qwen.Path, 'read_text', lambda self: 'MemAvailable: 12000000 kB\n')
    monkeypatch.setattr(qwen.os, 'getloadavg', lambda: (5.0, 1.0, 1.0))
    with pytest.raises(qwen.QwenError, match='host_busy'):
        qwen.generate([])
    monkeypatch.setattr(qwen.os, 'getloadavg', lambda: (0.1, 0.1, 0.1))
    monkeypatch.setattr(qwen.Path, 'read_text', lambda self: 'MemAvailable: 1000000 kB\n')
    with pytest.raises(qwen.QwenError, match='host_busy'):
        qwen.generate([])


def test_jobs_expire_before_retry_and_timestamps(seeded):
    client = seeded
    tid = trend_id()
    with SessionLocal() as db:
        job = ResearchJob(kind='analyze', trend_id=tid, created_at=now()-timedelta(minutes=16))
        db.add(job)
        db.commit()
        jid = job.id
    assert client.post(f'/api/radar/trends/{tid}/analyze', json={}).status_code == 202
    assert client.get('/api/radar/jobs/' + jid).json()['error'] == 'job_expired'
    detail = client.get('/api/radar/trends/' + tid).json()
    assert detail['articles'][0]['published_at'].endswith('Z') or detail['articles'][0]['published_at'].endswith('+00:00')


def test_periodic_collection_configuration(seeded, monkeypatch):
    from app.worker import celery
    seen = []
    monkeypatch.setattr(tasks, 'collect', lambda job_id: seen.append(job_id))
    tasks.scheduled_collection()
    assert len(seen) == 1
    with SessionLocal() as db:
        job = db.get(ResearchJob, seen[0])
        assert job.kind == 'collect' and job.actor_id is None
    schedule = celery.conf.beat_schedule['rss-every-four-hours']
    assert schedule['task'] == 'slax.radar.scheduled' and schedule['schedule'] == 14400
    assert all(entry['task']!='slax.publishing.execute' for entry in celery.conf.beat_schedule.values())

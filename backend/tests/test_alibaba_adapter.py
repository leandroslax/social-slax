import json
from concurrent.futures import ThreadPoolExecutor
import httpx
import pytest
from fastapi import HTTPException
from app.config import settings
from app.editorchat import alibaba, provider
from app import security


@pytest.fixture
def enabled(monkeypatch, tmp_path):
    key = tmp_path / 'synthetic-key'
    key.write_text('mock-secret-never-expose')
    cfg = settings()
    for k, v in dict(editor_alibaba_enabled=True, editor_alibaba_authorized=True,
                     editor_alibaba_key_file=str(key), editor_alibaba_budget_micro_usd=500000).items():
        monkeypatch.setattr(cfg, k, v)
    return cfg


def response(request):
    body = json.loads(request.content)
    assert str(request.url) == alibaba.ENDPOINT + '/chat/completions'
    assert body['model'] == 'qwen-flash'
    assert body['max_tokens'] == 512 and body['enable_thinking'] is False
    return httpx.Response(200, json={'choices': [{'message': {'content': '{"reply":"Pronto","body":"Texto original"}'}}],
                                   'usage': {'prompt_tokens': 100, 'completion_tokens': 20}})


def test_success_and_reconcile(enabled):
    text, usage, reserved = alibaba.generate('test', httpx.MockTransport(response))
    assert json.loads(text)['reply'] == 'Pronto'
    assert int(security.cache.get(alibaba.TOTAL)) == reserved
    assert alibaba.reconcile(security.cache, reserved, usage) == 13
    assert security.cache.ttl(alibaba.TOTAL) == -1
    assert int(security.cache.get(alibaba.TOTAL)) == 13


@pytest.mark.parametrize('failure', [401,403,429,'timeout','missing','oversize'])
def test_failures_keep_reservation(enabled, failure):
    def handler(request):
        if failure == 'timeout':
            raise httpx.ReadTimeout('mock-secret-never-expose', request=request)
        if failure == 'missing':
            return httpx.Response(200, json={'choices': []})
        if failure == 'oversize':
            return httpx.Response(200, content=b'x' * 65537)
        return httpx.Response(failure)
    with pytest.raises(HTTPException) as exc:
        alibaba.generate('test', httpx.MockTransport(handler))
    assert 'mock-secret' not in str(exc.value)
    assert int(security.cache.get(alibaba.TOTAL)) > 0


@pytest.mark.parametrize('field,value', [('editor_alibaba_enabled',False), ('editor_alibaba_authorized',False),
    ('editor_alibaba_endpoint','https://example.com'), ('editor_alibaba_model','other'), ('editor_alibaba_budget_micro_usd',0)])
def test_gate_no_requests(enabled, monkeypatch, field, value):
    monkeypatch.setattr(enabled, field, value)
    def forbidden(request):
        pytest.fail('request forbidden')
    with pytest.raises(HTTPException):
        alibaba.generate('test', httpx.MockTransport(forbidden))


def test_atomic_budget(enabled, monkeypatch):
    monkeypatch.setattr(enabled, 'editor_alibaba_budget_micro_usd', 250)
    def attempt(_):
        try:
            alibaba.reserve(security.cache, 220, enabled)
            return True
        except HTTPException:
            return False
    with ThreadPoolExecutor(max_workers=8) as pool:
        assert sum(pool.map(attempt, range(8))) == 1
    assert int(security.cache.get(alibaba.TOTAL)) == 220


def test_editorial_validation(enabled, monkeypatch):
    original = alibaba.generate
    monkeypatch.setattr(alibaba, 'generate', lambda prompt: original(prompt, httpx.MockTransport(response)))
    reply, proposed, metrics = provider.generate({'title':'Titulo original','body':'Texto original','sources':[]}, 'ajuste', [], 'alibaba')
    assert proposed['body'] == 'Texto original'
    assert metrics['external_cost_verified'] is False
    def invented(prompt):
        return '{"reply":"Pronto", "body":"Número 999"}', {'prompt_tokens':100,'completion_tokens':20}, 300
    monkeypatch.setattr(alibaba, 'generate', invented)
    with pytest.raises(HTTPException):
        provider.generate({'title':'Titulo original','body':'Texto original','sources':[]}, 'ajuste', [], 'alibaba')


def test_redis_unavailable(enabled, monkeypatch):
    monkeypatch.setattr(provider, 'shared_cache', lambda: (_ for _ in ()).throw(RuntimeError('cache down')))
    with pytest.raises(HTTPException):
        alibaba.generate('test', httpx.MockTransport(lambda r: pytest.fail('request forbidden')))


def test_daily_limit_and_status_no_model_probe(enabled, monkeypatch):
    monkeypatch.setattr(enabled, 'editor_alibaba_daily_calls', 1)
    alibaba.reserve(security.cache, 220, enabled)
    assert alibaba.status()['alibaba_available'] is False
    with pytest.raises(HTTPException):
        alibaba.generate('test', httpx.MockTransport(lambda r: pytest.fail('request forbidden')))


def test_other_workspace_cannot_borrow_budget(enabled, tmp_path):
    from types import SimpleNamespace
    from app.accounts18.service import runtime
    workspace = SimpleNamespace(id='isolated', name='Other', kind='private', runtime={
        'database_url': 'sqlite:///' + str(tmp_path / 'other.db'),
        'redis_url': 'redis://other', 'media_root': str(tmp_path / 'other')})
    clone = runtime(workspace, SimpleNamespace(id='identity'), 'owner').config
    assert not clone.editor_alibaba_authorized and not clone.editor_alibaba_enabled
    assert clone.editor_alibaba_budget_micro_usd == 0 and clone.editor_alibaba_key_file == ''
    assert enabled.editor_alibaba_authorized


def test_global_provider_lock_prevents_request(enabled, monkeypatch):
    security.cache.set('radar:qwen-lock', 'another-request', ex=120)
    monkeypatch.setattr(alibaba, 'generate', lambda *a: pytest.fail('request forbidden'))
    with pytest.raises(HTTPException) as exc:
        provider.generate({'title':'Titulo original','body':'Texto original','sources':[]}, 'ajuste', [], 'alibaba')
    assert exc.value.status_code == 409

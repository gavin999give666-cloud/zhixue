"""@AI 助理与管理端接口配置的测试。

大模型调用外部接口，测试里 monkeypatch 掉 call_qianwen_api，
只验 @AI 语义、消息落库和 is_ai 标记这些自己的逻辑。
"""

import json

import pytest

from xueban.models import ChatMessage, SystemConfig

pytestmark = pytest.mark.django_db


def _post(client, url, payload):
    return client.post(url, data=json.dumps(payload), content_type='application/json')


@pytest.fixture
def fake_ai(monkeypatch):
    """把大模型调用换成固定回话，顺便记录拿到的提问。"""
    calls = []

    def _fake(question, chat_context=''):
        calls.append({'question': question, 'context': chat_context})
        return '这是AI的解答', None

    monkeypatch.setattr('xueban.views.ai_chat.call_qianwen_api', _fake)
    return calls


class TestAiMention:
    def test_at_ai_replies_as_assistant(self, auth_client, user, anon_user, fake_ai):
        resp = _post(auth_client, '/api/chat/ai-send/', {
            'partner_id': anon_user.id, 'content': '@AI 这道积分怎么解'})
        body = resp.json()
        assert body['success'] is True
        # 用户消息 + AI 回复，AI 那条带 is_ai 标记且已读
        msgs = body['messages']
        assert msgs[-2]['content'] == '@AI 这道积分怎么解'
        assert msgs[-1]['content'] == '这是AI的解答'
        assert msgs[-1]['is_ai'] is True
        assert msgs[-1]['is_read'] is True
        assert fake_ai[0]['question'] == '这道积分怎么解'

    def test_at_ai_with_colon(self, fake_ai):
        # 冒号写法也要认：@AI：问题
        from xueban.views.ai_chat import _strip_ai_mention
        assert _strip_ai_mention('@AI：线性代数怎么复习') == '线性代数怎么复习'
        assert _strip_ai_mention('@ai  help me'.strip()) == 'help me'

    def test_plain_message_without_mention_rejected(self, auth_client, user, anon_user, fake_ai):
        resp = _post(auth_client, '/api/chat/ai-send/', {
            'partner_id': anon_user.id, 'content': '普通消息不走AI'})
        body = resp.json()
        assert body['success'] is False
        assert '@AI' in body['message']
        assert ChatMessage.objects.count() == 0

    def test_ai_not_configured(self, auth_client, user, anon_user, monkeypatch, settings):
        settings.QIANWEN_API_KEY = ''
        monkeypatch.setattr('xueban.views.ai_chat.call_qianwen_api',
                            lambda q, c='': (None, 'AI助理暂未开通，请联系管理员配置接口'))
        resp = _post(auth_client, '/api/chat/ai-send/', {
            'partner_id': anon_user.id, 'content': '@AI 没配Key时会怎样'})
        body = resp.json()
        assert body['success'] is False
        # 用户消息已经落库，只是 AI 答不上来
        assert ChatMessage.objects.filter(sender=user, content__startswith='@AI').exists()

    def test_ai_status_reflects_config(self, auth_client, settings):
        settings.QIANWEN_API_KEY = ''
        resp = auth_client.get('/api/chat/ai-status/')
        assert resp.json()['enabled'] is False

        SystemConfig.objects.create(key='ai_api_key', value='sk-test-123')
        resp = auth_client.get('/api/chat/ai-status/')
        assert resp.json()['enabled'] is True

        SystemConfig.objects.create(key='ai_enabled', value='false')
        resp = auth_client.get('/api/chat/ai-status/')
        assert resp.json()['enabled'] is False


class TestAdminAiConfig:
    def test_normal_user_denied(self, auth_client):
        resp = auth_client.get('/api/admin/ai-config/')
        assert resp.json()['success'] is False

    def test_save_and_read_back(self, admin_client, settings):
        settings.QIANWEN_API_KEY = ''
        resp = _post(admin_client, '/api/admin/ai-config/save/', {
            'api_key': 'sk-admin-key-12345678', 'model': 'qwen-turbo', 'enabled': True})
        assert resp.json()['success'] is True

        resp = admin_client.get('/api/admin/ai-config/')
        cfg = resp.json()['config']
        assert cfg['source'] == 'db'
        assert cfg['model'] == 'qwen-turbo'
        assert cfg['enabled'] is True
        # Key 只给打码值，明文不回传
        assert 'sk-admin-key-12345678' not in json.dumps(resp.json())
        assert cfg['api_key_masked'].startswith('sk-a')

    def test_empty_key_keeps_old(self, admin_client):
        SystemConfig.objects.create(key='ai_api_key', value='sk-old-key-99999999')
        resp = _post(admin_client, '/api/admin/ai-config/save/', {
            'api_key': '', 'enabled': True})
        assert resp.json()['success'] is True
        assert SystemConfig.objects.get(key='ai_api_key').value == 'sk-old-key-99999999'

    def test_disable_switch(self, admin_client):
        resp = _post(admin_client, '/api/admin/ai-config/save/', {'enabled': False})
        assert resp.json()['success'] is True
        assert SystemConfig.objects.get(key='ai_enabled').value == 'false'

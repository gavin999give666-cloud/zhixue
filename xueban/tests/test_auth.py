"""认证链路冒烟测试：注册、登录、封禁拦截、改密、退出、忘记密码。

接口走 Session 鉴权，用 Django test client 直连；全量接口
请求体都是 JSON，post 时显式 content_type='application/json'。
"""

import json

import pytest
from django.contrib.auth.hashers import check_password

from xueban.models import User

pytestmark = pytest.mark.django_db


def _post(client, url, payload):
    return client.post(url, data=json.dumps(payload), content_type='application/json')


class TestRegister:
    def test_register_success(self, client):
        resp = _post(client, '/api/register/', {
            'nickname': '新生小明',
            'phone': '13700000001',
            'password': 'abc123456',
        })
        body = resp.json()
        assert body['success'] is True
        assert body['user']['role'] == 'normal'
        user = User.objects.get(phone='13700000001')
        assert user.role == 'normal'
        assert check_password('abc123456', user.password)

    def test_register_duplicate_phone(self, client, user):
        resp = _post(client, '/api/register/', {
            'nickname': '重复注册',
            'phone': user.phone,
            'password': 'abc123456',
        })
        body = resp.json()
        assert body['success'] is False
        assert body['message'] == '该手机号已被注册'

    def test_register_missing_fields(self, client):
        resp = _post(client, '/api/register/', {'nickname': '', 'phone': '', 'password': ''})
        body = resp.json()
        assert body['success'] is False
        assert '完整' in body['message']


class TestLogin:
    def test_login_success(self, client, user):
        resp = _post(client, '/api/login/', {'phone': user.phone, 'password': 'demo123456'})
        body = resp.json()
        assert body['success'] is True
        assert body['user']['id'] == user.id
        assert body['user']['role'] == 'normal'
        # session 里种上了登录态
        assert client.session.get('user_id') == user.id

    def test_login_wrong_password(self, client, user):
        resp = _post(client, '/api/login/', {'phone': user.phone, 'password': 'wrongpass'})
        body = resp.json()
        assert body['success'] is False
        assert body['message'] == '密码错误'

    def test_login_unknown_phone(self, client):
        resp = _post(client, '/api/login/', {'phone': '13999999999', 'password': 'demo123456'})
        body = resp.json()
        assert body['success'] is False
        assert body['message'] == '用户不存在'

    def test_login_disabled_account(self, client, user):
        user.is_disabled = True
        user.save(update_fields=['is_disabled'])
        resp = _post(client, '/api/login/', {'phone': user.phone, 'password': 'demo123456'})
        body = resp.json()
        assert body['success'] is False
        assert '封禁' in body['message']


class TestChangePassword:
    def test_change_password_flow(self, auth_client, user):
        resp = _post(auth_client, '/api/user/change-password/', {
            'old_password': 'demo123456',
            'new_password': 'newpass666',
            'confirm_password': 'newpass666',
        })
        assert resp.json()['success'] is True
        user.refresh_from_db()
        assert check_password('newpass666', user.password)

    def test_change_password_wrong_old(self, auth_client):
        resp = _post(auth_client, '/api/user/change-password/', {
            'old_password': 'wrong-old',
            'new_password': 'newpass666',
            'confirm_password': 'newpass666',
        })
        assert resp.json()['message'] == '原密码错误'


class TestLogout:
    def test_logout_then_protected_denied(self, auth_client):
        resp = auth_client.post('/api/logout/', data=json.dumps({}), content_type='application/json')
        assert resp.json()['success'] is True
        # 会话已清空，受保护接口应拦截
        resp = auth_client.get('/api/tasks/')
        body = resp.json()
        assert body['success'] is False
        assert body['message'] == '未登录'


class TestForgotPassword:
    def test_full_reset_flow(self, client, user):
        # 第一步：发验证码（演示环境验证码随响应回传）
        resp = _post(client, '/api/auth/send-reset-code/', {'phone': user.phone})
        body = resp.json()
        assert body['success'] is True
        code = body['demo_code']
        assert len(code) == 6

        # 错误验证码被拦截
        resp = _post(client, '/api/auth/reset-password/', {
            'phone': user.phone,
            'code': '000000',
            'new_password': 'newpass666',
            'confirm_password': 'newpass666',
        })
        assert resp.json()['success'] is False

        # 正确验证码 + 新密码重置成功
        resp = _post(client, '/api/auth/reset-password/', {
            'phone': user.phone,
            'code': code,
            'new_password': 'newpass666',
            'confirm_password': 'newpass666',
        })
        assert resp.json()['success'] is True

        # 新密码可登录、旧密码失效
        assert _post(client, '/api/login/', {'phone': user.phone, 'password': 'newpass666'}).json()['success'] is True
        assert _post(client, '/api/login/', {'phone': user.phone, 'password': 'demo123456'}).json()['success'] is False

    def test_reset_without_code_rejected(self, client, user):
        resp = _post(client, '/api/auth/reset-password/', {
            'phone': user.phone,
            'code': '123456',
            'new_password': 'newpass666',
            'confirm_password': 'newpass666',
        })
        assert resp.json()['success'] is False
        assert resp.json()['message'] == '请先获取验证码'

    def test_send_code_unknown_phone(self, client):
        resp = _post(client, '/api/auth/send-reset-code/', {'phone': '13900000000'})
        body = resp.json()
        assert body['success'] is False
        assert '尚未注册' in body['message']
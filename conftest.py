"""项目级 pytest 公共 fixtures。

项目鉴权走 Session（session['user_id']）+ 自定义 User 模型（手机号注册），
跟 Django 内置 auth 和 DRF 的 APIClient 都不搭，这里全部换成
Django test client + 手工造用户的方式。测试期间关闭 django-ratelimit，
避免限流计数把测试互相干扰。
"""

import pytest

from xueban.models import User
from xueban.views.auth import hash_password


@pytest.fixture(autouse=True)
def disable_ratelimit(settings):
    """测试环境统一关掉接口频率限制（注册 3/h、登录 5/m 等会互相踩线）。"""
    settings.RATELIMIT_ENABLE = False


def _create_user(phone='13800000001', nickname='测试用户', password='demo123456', role='normal', **kwargs):
    """项目自定义 User 模型：phone 唯一 + password 存 PBKDF2 哈希。"""
    return User.objects.create(
        phone=phone,
        nickname=nickname,
        password=hash_password(password),
        role=role,
        **kwargs,
    )


@pytest.fixture
def user(db):
    """创建并返回一个普通用户。"""
    return _create_user()


@pytest.fixture
def admin_user(db):
    """创建并返回一个管理员账号。"""
    return _create_user(phone='13800000009', nickname='管理员', role='admin')


@pytest.fixture
def client():
    """Django test client 实例，无登录态。"""
    from django.test import Client

    return Client()


@pytest.fixture
def auth_client(client, user):
    """已登录普通用户的 client（直接种 session，注册成功跳登录不是必经之路）。"""
    session = client.session
    session['user_id'] = user.id
    session['user_nickname'] = user.nickname
    session.save()
    return client


@pytest.fixture
def admin_client(client, admin_user):
    """已登录管理员的 client。"""
    session = client.session
    session['user_id'] = admin_user.id
    session['user_nickname'] = admin_user.nickname
    session.save()
    return client


@pytest.fixture
def anon_user(db):
    """供学习账号直接构造模型（免走注册接口，专注测业务侧）。"""
    return _create_user(phone='13800000002', nickname='路人')
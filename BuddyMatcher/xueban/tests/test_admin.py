"""管理端冒烟测试：权限拦截、举报处理、用户封禁/重置密码、帖子管理、话题审核。"""

import json

import pytest

from xueban.models import Notification, Post, User, UserReport

pytestmark = pytest.mark.django_db


def _post(client, url, payload):
    return client.post(url, data=json.dumps(payload), content_type='application/json')


class TestAdminAuth:
    def test_anon_user_denied(self, client):
        resp = client.get('/api/admin/overview/')
        body = resp.json()
        assert body['success'] is False
        assert body['message'] == '未登录'

    def test_normal_user_denied(self, auth_client):
        resp = auth_client.get('/api/admin/overview/')
        body = resp.json()
        assert body['success'] is False
        assert body['message'] == '需要管理员权限'

    def test_admin_overview(self, admin_client):
        resp = admin_client.get('/api/admin/overview/')
        body = resp.json()
        assert body['success'] is True
        for key in ('user_count', 'partner_count', 'group_count', 'post_count',
                    'pending_reports', 'pending_topics'):
            assert key in body

    def test_admin_user_list_search(self, admin_client, user, anon_user):
        resp = admin_client.get(f'/api/admin/users/?keyword={user.phone}')
        body = resp.json()
        assert body['success'] is True
        assert len(body['users']) == 1
        assert body['users'][0]['phone'] == user.phone

    def test_admin_todos(self, admin_client, user, anon_user):
        UserReport.objects.create(reporter=user, target_user=anon_user,
                                  report_type='spam', description='垃圾广告')
        Post.objects.create(author=user, title='待审核', post_type='topic', status='pending')
        resp = admin_client.get('/api/admin/todos/')
        body = resp.json()
        assert body['success'] is True
        assert len(body['reports']) == 1
        assert len(body['topics']) == 1


class TestAdminReports:
    def test_process_report_resolved(self, admin_client, user, anon_user):
        report = UserReport.objects.create(reporter=user, target_user=anon_user,
                                           report_type='harassment', description='言语骚扰')
        resp = _post(admin_client, '/api/admin/process-report/', {
            'report_id': report.id, 'action': 'resolved'})
        assert resp.json()['success'] is True
        report.refresh_from_db()
        assert report.status == 'resolved'
        assert report.resolved_at is not None
        # 举报人收到系统通知
        assert Notification.objects.filter(user=user, category='system').exists()

    def test_process_report_dismissed(self, admin_client, user, anon_user):
        report = UserReport.objects.create(reporter=user, target_user=anon_user,
                                           report_type='other', description='误报')
        resp = _post(admin_client, '/api/admin/process-report/', {
            'report_id': report.id, 'action': 'dismissed'})
        assert resp.json()['success'] is True
        report.refresh_from_db()
        assert report.status == 'dismissed'

    def test_process_report_already_done(self, admin_client, user, anon_user):
        report = UserReport.objects.create(reporter=user, target_user=anon_user,
                                           report_type='spam', description='x', status='resolved')
        resp = _post(admin_client, '/api/admin/process-report/', {
            'report_id': report.id, 'action': 'dismissed'})
        assert resp.json()['success'] is False


class TestAdminUsers:
    def test_toggle_user_disabled(self, admin_client, anon_user):
        resp = _post(admin_client, '/api/admin/toggle-user-disabled/', {'user_id': anon_user.id})
        assert resp.json()['success'] is True
        anon_user.refresh_from_db()
        assert anon_user.is_disabled is True
        # 再点一次解封
        resp = _post(admin_client, '/api/admin/toggle-user-disabled/', {'user_id': anon_user.id})
        assert resp.json()['success'] is True
        anon_user.refresh_from_db()
        assert anon_user.is_disabled is False

    def test_cannot_ban_admin(self, admin_client, user):
        # 把一名普通用户提升为管理员后，对其进行封禁应被拒绝
        user.role = 'admin'
        user.save(update_fields=['role'])
        resp = _post(admin_client, '/api/admin/toggle-user-disabled/', {'user_id': user.id})
        assert resp.json()['success'] is False
        assert resp.json()['message'] == '不能封禁管理员账号'
        user.refresh_from_db()
        assert user.is_disabled is False

    def test_reset_user_password(self, admin_client, anon_user):
        resp = _post(admin_client, '/api/admin/reset-user-password/', {
            'user_id': anon_user.id, 'new_password': 'brandnew123'})
        assert resp.json()['success'] is True
        anon_user.refresh_from_db()
        from django.contrib.auth.hashers import check_password
        assert check_password('brandnew123', anon_user.password)
        # 被重置者收到通知
        assert Notification.objects.filter(user=anon_user).exists()


class TestAdminPosts:
    def test_toggle_post_pinned(self, admin_client, user):
        post = Post.objects.create(author=user, title='备考经验', content='干货')
        resp = _post(admin_client, '/api/admin/toggle-post-pinned/', {'post_id': post.id})
        assert resp.json()['success'] is True
        post.refresh_from_db()
        assert post.is_pinned is True

    def test_delete_post(self, admin_client, user):
        post = Post.objects.create(author=user, title='违规内容', content='删我')
        resp = _post(admin_client, '/api/admin/delete-post/', {'post_id': post.id})
        assert resp.json()['success'] is True
        assert not Post.objects.filter(id=post.id).exists()

    def test_post_list(self, admin_client, user):
        Post.objects.create(author=user, title='经验帖A', content='内容A')
        resp = admin_client.get('/api/admin/posts/')
        body = resp.json()
        assert body['success'] is True
        assert len(body['posts']) == 1


class TestAdminTopics:
    # 话题并进 Post 之后测试里造的都是 post_type='topic' 的帖子
    def test_approve_topic(self, admin_client, user):
        topic = Post.objects.create(author=user, title='期末复习攻略',
                                    post_type='topic', status='pending')
        resp = _post(admin_client, '/api/topics/approve/', {'topic_id': topic.id})
        assert resp.json()['success'] is True
        topic.refresh_from_db()
        assert topic.status == 'approved'
        # 发布者收到审核通知
        assert Notification.objects.filter(user=user).exists()

    def test_reject_topic(self, admin_client, user):
        topic = Post.objects.create(author=user, title='重复话题',
                                    post_type='topic', status='pending')
        resp = _post(admin_client, '/api/topics/reject/', {'topic_id': topic.id})
        assert resp.json()['success'] is True
        topic.refresh_from_db()
        assert topic.status == 'rejected'

    def test_normal_user_cannot_approve(self, auth_client, user):
        topic = Post.objects.create(author=user, title='待审核',
                                    post_type='topic', status='pending')
        resp = _post(auth_client, '/api/topics/approve/', {'topic_id': topic.id})
        assert resp.json()['success'] is False
        assert resp.json()['message'] == '需要管理员权限'
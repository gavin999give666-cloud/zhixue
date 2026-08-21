"""学习任务 CRUD 冒烟测试：创建、列表、打卡、删除、归属校验。"""

import json

import pytest

from xueban.models import Task

pytestmark = pytest.mark.django_db


def _post(client, url, payload):
    return client.post(url, data=json.dumps(payload), content_type='application/json')


class TestTasks:
    def test_task_crud_flow(self, auth_client, user):
        # 创建
        resp = _post(auth_client, '/api/tasks/add/', {'name': '背50个单词', 'repeat_type': 'daily'})
        body = resp.json()
        assert body['success'] is True
        task_id = body['task']['id']
        assert Task.objects.filter(id=task_id, user=user).exists()

        # 列表
        resp = auth_client.get('/api/tasks/')
        body = resp.json()
        assert body['success'] is True
        assert len(body['tasks']) == 1

        # 打卡完成
        resp = _post(auth_client, '/api/tasks/update/', {'id': task_id, 'is_completed': True})
        assert resp.json()['success'] is True
        assert Task.objects.get(id=task_id).is_completed is True

        # 删除
        resp = _post(auth_client, '/api/tasks/delete/', {'id': task_id})
        assert resp.json()['success'] is True
        assert not Task.objects.filter(id=task_id).exists()

    def test_task_belonging_check(self, auth_client, anon_user):
        # 别人的任务 ID 不能改、不能删
        other_task = Task.objects.create(user=anon_user, name='别人的任务')
        resp = _post(auth_client, '/api/tasks/update/', {'id': other_task.id, 'is_completed': True})
        assert resp.json()['success'] is False
        assert resp.json()['message'] == '任务不存在'
        resp = _post(auth_client, '/api/tasks/delete/', {'id': other_task.id})
        assert resp.json()['success'] is False

    def test_task_empty_name_rejected(self, auth_client):
        resp = _post(auth_client, '/api/tasks/add/', {'name': ''})
        assert resp.json()['success'] is False
        assert resp.json()['message'] == '请输入任务名称'
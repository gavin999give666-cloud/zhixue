"""成长轨迹与专注计时冒烟测试：专注记录落库、学科归档、积分发放、统计接口结构。"""

import json

import pytest

from xueban.models import FocusRecord, StudyStat

pytestmark = pytest.mark.django_db


def _post(client, url, payload):
    return client.post(url, data=json.dumps(payload), content_type='application/json')


class TestFocusRecord:
    def test_add_focus_with_subject(self, auth_client, user):
        resp = _post(auth_client, '/api/study/add-focus-time/', {'minutes': 30, 'subject': 'math'})
        body = resp.json()
        assert body['success'] is True
        record = FocusRecord.objects.get(user=user)
        assert record.duration_minutes == 30
        assert record.subject == 'math'
        assert record.status == 'completed'

    def test_add_focus_invalid_subject_falls_back(self, auth_client, user):
        resp = _post(auth_client, '/api/study/add-focus-time/', {'minutes': 20, 'subject': '量子力学'})
        assert resp.json()['success'] is True
        record = FocusRecord.objects.get(user=user)
        # 不在白名单的学科统一兜底为"其他"，脏数据不进统计
        assert record.subject == 'other'

    def test_add_focus_grants_points_and_stat(self, auth_client, user):
        resp = _post(auth_client, '/api/study/add-focus-time/', {'minutes': 30})
        assert resp.json()['success'] is True
        user.refresh_from_db()
        # 初始积分 20 + 30 分钟专注得 1.5 分（每10分钟0.5分）
        assert user.points == 21
        stat = StudyStat.objects.get(user=user)
        assert stat.week_study_hours == 0.5

    def test_add_focus_zero_minutes_rejected(self, auth_client):
        resp = _post(auth_client, '/api/study/add-focus-time/', {'minutes': 0})
        assert resp.json()['success'] is False


class TestGrowthStats:
    def test_stats_shape(self, auth_client):
        resp = auth_client.get('/api/study/stats/')
        assert resp.status_code == 200
        body = resp.json()
        assert body['success'] is True
        stats = body['stats']
        # 基础统计 + 四图表字段应齐全
        for key in ('week_study_hours', 'week_trend', 'checkin_dates', 'milestones', 'focus_records'):
            assert key in stats
        for key in ('badges', 'subject_dist', 'heatmap', 'radar'):
            assert key in stats
        assert isinstance(stats['badges'], list)
        assert isinstance(stats['heatmap'], list)
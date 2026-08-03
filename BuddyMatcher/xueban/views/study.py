"""学习统计接口：成长看板数据与专注时长上报。

从老的单文件 views.py 拆出来，专注积分的计算规则是产品调过两轮的，
没敢动公式，只是把响应壳换成了 helpers，文案也一个没改。
"""

from datetime import datetime

from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods

from ..models import User, StudyStat, Notification
from .decorators import api_login_required
from .helpers import json_ok, json_fail, parse_json_body


@csrf_exempt
@require_http_methods(["GET"])
@api_login_required
def fetch_growth_stats(request):
    try:
        # get_or_create 兜底，老用户第一次进成长页也有数据可看
        study_stat, created = StudyStat.objects.get_or_create(user_id=request.session.get('user_id'))

        return json_ok(stats={
            'week_study_hours': study_stat.week_study_hours,
            'completed_tasks': study_stat.completed_tasks,
            'consecutive_checkins': study_stat.consecutive_checkins,
            'partner_interactions': study_stat.partner_interactions
        })
    except Exception as e:
        return json_fail(f'获取学习统计失败: {str(e)}')


@csrf_exempt
@require_http_methods(["POST"])
@api_login_required
def record_focus_minutes(request):
    try:
        shuju = parse_json_body(request)
        if shuju is None:
            return json_fail('请求数据格式错误')

        jishi = shuju.get('minutes', 0)

        if jishi <= 0:
            return json_fail('专注时长必须大于0')

        yonghu = User.objects.get(id=request.session.get('user_id'))
        jintian = datetime.now().date()

        # 跨天要重置每日积分额度，当时漏了这一步，第二天额度直接叠加，后来补上的
        if yonghu.last_points_update != jintian:
            yonghu.daily_upload_points = 0
            yonghu.daily_focus_points = 0
            yonghu.last_points_update = jintian

        points_earned = 0
        max_daily_focus = 10
        points_per_10_minutes = 0.5

        possible_points = (jishi // 10) * points_per_10_minutes
        available_points = max_daily_focus - yonghu.daily_focus_points
        points_earned = min(possible_points, available_points)

        if points_earned > 0:
            yonghu.points = int(yonghu.points + points_earned)
            yonghu.daily_focus_points += points_earned
            Notification.objects.create(
                user_id=request.session.get('user_id'),
                category='focus',
                title='专注时间奖励',
                content=f'专注{jishi}分钟，获得积分+{points_earned}',
                icon='',
                related_id=0
            )

        yonghu.save()

        study_stat, created = StudyStat.objects.get_or_create(user_id=request.session.get('user_id'))
        study_stat.week_study_hours += jishi / 60
        study_stat.save()

        message = '专注时长记录成功'
        if points_earned > 0:
            message = f'专注奖励！积分+{points_earned}'

        return json_ok(message, points_earned=points_earned,
                       total_points=yonghu.points,
                       daily_focus_points_remaining=max_daily_focus - yonghu.daily_focus_points)
    except Exception as e:
        return json_fail(f'记录专注时长失败: {str(e)}')

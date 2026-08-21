"""学习统计接口：成长看板数据与专注时长上报。

提供成长轨迹页面所需的全部数据，包括：
- 基础统计（本周时长、连续打卡、搭子评分）
- 每日学习趋势（最近7天折线图数据）
- 打卡日历（本月已打卡日期）
- 学习里程碑（基于用户成就自动生成）
- 专注记录列表（最近的专注会话）
- 徽章墙 / 学科占比 / 学习热力图 / 能力雷达图（四图表）
"""

from datetime import datetime, timedelta

from django.views.decorators.http import require_http_methods

from ..models import User, StudyStat, Notification, FocusRecord, UploadedFile
from .decorators import api_login_required
from .helpers import json_ok, json_fail, json_fail_safe, parse_json_body

# 徽章定义统一放这里，判定逻辑和展示文案不散落在视图各处
SUBJECT_LABELS = {
    'math': '数学',
    'english': '英语',
    'major': '专业课',
    'programming': '编程',
    'other': '其他',
}


@require_http_methods(["GET"])
@api_login_required
def fetch_growth_stats(request):
    """获取成长轨迹页面的完整数据。"""
    try:
        user_id = request.session.get('user_id')
        user = User.objects.get(id=user_id)

        # 基础统计：get_or_create 兜底，老用户第一次进成长页也有数据
        study_stat, created = StudyStat.objects.get_or_create(user_id=user_id)

        # === 每日学习趋势（最近7天） ===
        today = datetime.now().date()
        week_trend = []
        for i in range(6, -1, -1):
            day = today - timedelta(days=i)
            day_start = datetime.combine(day, datetime.min.time())
            day_end = datetime.combine(day, datetime.max.time())
            # 当天所有已完成专注记录的总时长（小时）
            minutes = FocusRecord.objects.filter(
                user_id=user_id,
                status='completed',
                created_at__range=(day_start, day_end)
            ).values_list('duration_minutes', flat=True)
            hours = sum(m for m in minutes) / 60.0
            week_trend.append(round(hours, 1))

        # === 打卡日历（本月已打卡日期） ===
        month_start = today.replace(day=1)
        if today.month == 12:
            month_end = today.replace(year=today.year + 1, month=1, day=1) - timedelta(days=1)
        else:
            month_end = today.replace(month=today.month + 1, day=1) - timedelta(days=1)

        focus_dates = FocusRecord.objects.filter(
            user_id=user_id,
            status='completed',
            created_at__date__range=(month_start, month_end)
        ).values_list('created_at', flat=True)

        checkin_dates = list(set(d.day for d in focus_dates))
        checkin_dates.sort()

        # === 总学习时长 ===
        total_minutes = FocusRecord.objects.filter(
            user_id=user_id,
            status='completed'
        ).values_list('duration_minutes', flat=True)
        total_study_hours = round(sum(m for m in total_minutes) / 60.0, 1)

        # === 专注记录列表（最近10条） ===
        recent_records = FocusRecord.objects.filter(
            user_id=user_id,
            status='completed'
        ).order_by('-created_at')[:10]

        focus_records = []
        for r in recent_records:
            focus_records.append({
                'time': r.created_at.strftime('%Y-%m-%d %H:%M'),
                'duration': r.duration_minutes,
                'status': r.get_status_display(),
                'subject': SUBJECT_LABELS.get(r.subject, '其他'),
            })

        # === 学习里程碑（基于用户成就自动生成） ===
        milestones = build_milestones(user)

        # === 四图表数据：徽章墙 / 学科占比 / 热力图 / 雷达图 ===
        badges = build_badges(user, study_stat, total_study_hours)
        subject_dist = build_subject_dist(user_id)
        heatmap = build_heatmap(user_id, today)
        radar = build_radar(user, study_stat)

        return json_ok(stats={
            'week_study_hours': study_stat.week_study_hours,
            'completed_tasks': study_stat.completed_tasks,
            'consecutive_checkins': study_stat.consecutive_checkins,
            'partner_interactions': study_stat.partner_interactions,
            # 扩展字段
            'total_study_hours': total_study_hours,
            'week_trend': week_trend,
            'checkin_dates': checkin_dates,
            'milestones': milestones,
            'focus_records': focus_records,
            'daily_hours': week_trend,
            # 四图表
            'badges': badges,
            'subject_dist': subject_dist,
            'heatmap': heatmap,
            'radar': radar,
        })
    except Exception:
        return json_fail_safe('获取学习统计失败，请稍后重试', exc=True)


def build_badges(user, study_stat, total_hours):
    """徽章墙：8 枚徽章，按用户真实数据点亮。

    每枚徽章带进度描述，没点亮时前端置灰显示，用户能看出
    距离下一枚徽章还差多少，比单纯列已获得的更有激励感。
    """
    focus_count = FocusRecord.objects.filter(user_id=user.id, status='completed').count()
    upload_count = UploadedFile.objects.filter(user_id=user.id).count()
    points = user.points or 0
    streak = study_stat.consecutive_checkins or 0

    badge_defs = [
        {
            'key': 'newcomer', 'icon': '🎉', 'name': '初来乍到',
            'lit': True,
            'desc': '注册加入挚学平台',
            'progress': '已完成',
        },
        {
            'key': 'first_focus', 'icon': '📖', 'name': '初次专注',
            'lit': focus_count >= 1,
            'desc': '完成第一次专注学习',
            'progress': '已完成' if focus_count >= 1 else '尚未开始',
        },
        {
            'key': 'focus_10', 'icon': '📚', 'name': '专注学徒',
            'lit': focus_count >= 10,
            'desc': '累计完成 10 次专注',
            'progress': f'{focus_count}/10 次',
        },
        {
            'key': 'focus_50', 'icon': '🧠', 'name': '深度专注者',
            'lit': focus_count >= 50,
            'desc': '累计完成 50 次专注',
            'progress': f'{focus_count}/50 次',
        },
        {
            'key': 'hours_50', 'icon': '⏰', 'name': '五十小时俱乐部',
            'lit': total_hours >= 50,
            'desc': '累计学习 50 小时',
            'progress': f'{total_hours}/50 小时',
        },
        {
            'key': 'streak_7', 'icon': '🔥', 'name': '七日之约',
            'lit': streak >= 7,
            'desc': '连续打卡 7 天',
            'progress': f'{streak}/7 天',
        },
        {
            'key': 'streak_21', 'icon': '🌟', 'name': '习惯养成家',
            'lit': streak >= 21,
            'desc': '连续打卡 21 天',
            'progress': f'{streak}/21 天',
        },
        {
            'key': 'resource_5', 'icon': '📦', 'name': '资源共享家',
            'lit': upload_count >= 5,
            'desc': '上传 5 份学习资源',
            'progress': f'{upload_count}/5 份',
        },
        {
            'key': 'points_100', 'icon': '💎', 'name': '积分达人',
            'lit': points >= 100,
            'desc': '积分累计满 100 分',
            'progress': f'{int(points)}/100 分',
        },
        {
            'key': 'social', 'icon': '🤝', 'name': '社交学习家',
            'lit': (study_stat.partner_interactions or 0) >= 20,
            'desc': '搭子互动累计 20 次',
            'progress': f'{study_stat.partner_interactions or 0}/20 次',
        },
    ]
    return badge_defs


def build_subject_dist(user_id):
    """学科占比：FocusRecord 按 subject 聚合出总分钟数，供饼图渲染。"""
    rows = FocusRecord.objects.filter(
        user_id=user_id, status='completed'
    ).values_list('subject', 'duration_minutes')

    bucket = {}
    for subject, minutes in rows:
        bucket[subject] = bucket.get(subject, 0) + (minutes or 0)

    dist = [
        {'key': s, 'label': SUBJECT_LABELS.get(s, '其他'), 'minutes': m}
        for s, m in bucket.items()
    ]
    # 按时长倒序，饼图从 12 点方向顺时针由大到小
    dist.sort(key=lambda x: -x['minutes'])
    total = sum(d['minutes'] for d in dist)
    for d in dist:
        d['percent'] = round(d['minutes'] * 100.0 / total, 1) if total else 0
    return dist


def build_heatmap(user_id, today):
    """学习热力图：最近 12 周每日学习分钟数。

    返回从 12 周前的周一开始、按天排列的列表，前端按 7 行网格
    排布即可还原 GitHub 风格的贡献图。
    """
    # 回退到本周周一，再往前推 11 周，保证网格左边界对齐周一
    offset_days = today.weekday()
    grid_start = today - timedelta(days=offset_days + 7 * 11)

    rows = FocusRecord.objects.filter(
        user_id=user_id,
        status='completed',
        created_at__date__gte=grid_start,
    ).values_list('created_at', 'duration_minutes')

    day_minutes = {}
    for created_at, minutes in rows:
        key = created_at.date().isoformat()
        day_minutes[key] = day_minutes.get(key, 0) + (minutes or 0)

    heatmap = []
    for i in range(84):
        day = grid_start + timedelta(days=i)
        key = day.isoformat()
        heatmap.append({
            'date': key,
            'minutes': day_minutes.get(key, 0),
        })
    return heatmap


def build_radar(user, study_stat):
    """能力雷达图：五个维度各 0-100 归一化。

    维度选取对应平台五大核心行为：专注、坚持、任务、社交、贡献。
    封顶值不是拍脑袋：按"每天满负荷使用一个月"的量级估的，
    超过封顶按 100 算，雷达图不出现溢出。
    """
    week_hours = study_stat.week_study_hours or 0
    streak = study_stat.consecutive_checkins or 0
    tasks = study_stat.completed_tasks or 0
    interactions = study_stat.partner_interactions or 0
    upload_count = UploadedFile.objects.filter(user_id=user.id).count()

    def cap(value, ceiling):
        return min(100, round(value * 100.0 / ceiling))

    radar = [
        {'key': 'focus', 'label': '专注投入', 'value': cap(week_hours, 20)},
        {'key': 'persistence', 'label': '打卡坚持', 'value': cap(streak, 21)},
        {'key': 'task', 'label': '任务完成', 'value': cap(tasks, 50)},
        {'key': 'social', 'label': '搭子互动', 'value': cap(interactions, 100)},
        {'key': 'resource', 'label': '资源贡献', 'value': cap(upload_count, 20)},
    ]
    return radar


def build_milestones(user):
    """根据用户数据自动生成学习里程碑列表。"""
    milestones = []

    # 注册里程碑
    if user.created_at:
        milestones.append({
            'date': user.created_at.strftime('%Y.%m'),
            'title': '加入挚学平台',
            'desc': '注册成为挚学用户，开启学习搭子匹配之旅。',
            'icon': '🎉',
            'color': 'primary',
            'tags': ['注册', '起点'],
        })

    # 搭子评分里程碑
    if user.partner_score and user.partner_score > 0:
        score = float(user.partner_score)
        if score >= 80:
            milestones.append({
                'date': datetime.now().strftime('%Y.%m'),
                'title': '搭子评分突破80分',
                'desc': f'当前搭子评分 {score:.1f} 分，属于高匹配度用户，深受学习搭子青睐。',
                'icon': '🏆',
                'color': 'warning',
                'tags': ['搭子评分', '优秀'],
            })
        elif score >= 60:
            milestones.append({
                'date': datetime.now().strftime('%Y.%m'),
                'title': '搭子评分达到良好水平',
                'desc': f'当前搭子评分 {score:.1f} 分，学习习惯和作息规律匹配度较高。',
                'icon': '⭐',
                'color': 'success',
                'tags': ['搭子评分', '良好'],
            })

    # 积分里程碑
    if user.points and user.points >= 50:
        milestones.append({
            'date': datetime.now().strftime('%Y.%m'),
            'title': f'累计积分达到 {int(user.points)} 分',
            'desc': '通过专注学习和上传资源等行为积累积分，可用于赠送礼物和下载资源。',
            'icon': '💎',
            'color': 'info',
            'tags': ['积分', '活跃'],
        })

    # 专注学习里程碑
    total_focus = FocusRecord.objects.filter(
        user_id=user.id,
        status='completed'
    ).count()
    if total_focus >= 10:
        milestones.append({
            'date': datetime.now().strftime('%Y.%m'),
            'title': f'完成 {total_focus} 次专注学习',
            'desc': '坚持专注学习，累计完成多次会话，养成了良好的学习习惯。',
            'icon': '📚',
            'color': 'success',
            'tags': ['专注', '坚持'],
        })
    elif total_focus >= 1:
        milestones.append({
            'date': datetime.now().strftime('%Y.%m'),
            'title': '完成首次专注学习',
            'desc': '迈出专注学习的第一步，继续坚持将收获更多成长。',
            'icon': '📖',
            'color': 'info',
            'tags': ['专注', '入门'],
        })

    # 学习目标里程碑
    if user.current_goal:
        goal_labels = {
            'exam': '期末冲刺',
            'postgraduate': '考研备战',
            'certificate': '考证准备',
            'interest': '兴趣学习',
            'other': '自定义目标',
        }
        goal_text = goal_labels.get(user.current_goal, user.current_goal)
        milestones.append({
            'date': user.created_at.strftime('%Y.%m') if user.created_at else datetime.now().strftime('%Y.%m'),
            'title': f'设定学习目标：{goal_text}',
            'desc': f'明确了学习方向，专注于{goal_text}，与搭子共同进步。',
            'icon': '🎯',
            'color': 'primary',
            'tags': ['目标', goal_text],
        })

    return milestones


@require_http_methods(["POST"])
@api_login_required
def record_focus_minutes(request):
    """记录专注时长：同时写入 FocusRecord 和 StudyStat，并发放积分。"""
    try:
        data = parse_json_body(request)
        if data is None:
            return json_fail('请求数据格式错误')

        minutes = data.get('minutes', 0)

        if minutes <= 0:
            return json_fail('专注时长必须大于0')

        # 学科可选，不在白名单里一律按"其他"落库，脏数据不进统计
        subject = (data.get('subject') or 'other').strip()
        if subject not in SUBJECT_LABELS:
            subject = 'other'

        user = User.objects.get(id=request.session.get('user_id'))
        today = datetime.now().date()

        # 跨天要重置每日积分额度
        if user.last_points_update != today:
            user.daily_upload_points = 0
            user.daily_focus_points = 0
            user.last_points_update = today

        # 计算积分：每10分钟0.5分，每日上限10分
        points_earned = 0
        max_daily_focus = 10
        points_per_10_minutes = 0.5

        possible_points = (minutes // 10) * points_per_10_minutes
        available_points = max_daily_focus - user.daily_focus_points
        points_earned = min(possible_points, available_points)

        if points_earned > 0:
            user.points = int(user.points + points_earned)
            user.daily_focus_points += points_earned
            Notification.objects.create(
                user_id=request.session.get('user_id'),
                category='focus',
                title='专注时间奖励',
                content=f'专注{minutes}分钟，获得积分+{points_earned}',
                icon='',
                related_id=0
            )

        user.save()

        # 更新学习统计
        study_stat, created = StudyStat.objects.get_or_create(user_id=request.session.get('user_id'))
        study_stat.week_study_hours += minutes / 60
        study_stat.save()

        # 创建专注记录条目
        FocusRecord.objects.create(
            user_id=request.session.get('user_id'),
            duration_minutes=int(minutes),
            status='completed',
            subject=subject,
        )

        message = '专注时长记录成功'
        if points_earned > 0:
            message = f'专注奖励！积分+{points_earned}'

        return json_ok(message, points_earned=points_earned,
                       total_points=user.points,
                       daily_focus_points_remaining=max_daily_focus - user.daily_focus_points)
    except Exception:
        return json_fail_safe('记录专注时长失败，请稍后重试', exc=True)

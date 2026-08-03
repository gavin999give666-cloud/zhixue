"""帖子广场接口：小组 + 搭子 + 虚拟小组混排的 feed。

这里的"帖子"其实是两类东西：学习小组和可结伴的用户，前端统一当帖子渲染，
所以筛选逻辑都压在 type 参数上，虚拟小组那档还单独区分了进度条。
"""

import logging

from django.db import models
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods

from ..models import Group, GroupMember, StudyPartner, User
from .decorators import api_login_required
from .helpers import json_ok, json_fail

logger = logging.getLogger(__name__)


@csrf_exempt
@require_http_methods(["GET"])
@api_login_required
def fetch_post_feed(request):
    """帖子广场主接口，type 决定拉哪一类：all/group/partner/virtual/near。"""
    user_id = request.session.get('user_id')  # 装饰器挡过未登录，这里闭眼取

    try:
        post_type = request.GET.get('type', 'all')
        keyword = request.GET.get('keyword', '')

        posts = []

        # 已加入的小组和已结对的搭子要排除掉，不然广场上全是自己人
        joined_group_ids = set(GroupMember.objects.filter(
            user_id=user_id,
            status='accepted'
        ).values_list('group_id', flat=True))

        partner_user_ids = set()
        partner_relations = StudyPartner.objects.filter(
            (models.Q(user_id=user_id) | models.Q(partner_id=user_id)),
            status='accepted'
        )
        for relation in partner_relations:
            partner_user_ids.add(relation.partner_id if relation.user_id == user_id else relation.user_id)

        # 小组帖：只推人多的组（max_members>2），关键字可以同时匹配组名和简介
        if post_type == 'all' or post_type == 'group':
            groups = Group.objects.filter(
                max_members__gt=2
            ).exclude(id__in=joined_group_ids)

            if keyword:
                groups = groups.filter(name__icontains=keyword) | groups.filter(description__icontains=keyword)

            for group in groups:
                chengyuan_shu = GroupMember.objects.filter(group_id=group.id, status='accepted').count()
                is_joined = group.id in joined_group_ids
                has_applied = GroupMember.objects.filter(group_id=group.id, user_id=user_id, status='pending').exists()
                progress = chengyuan_shu / group.max_members if group.max_members > 0 else 0

                posts.append({
                    'id': group.id,
                    'name': group.name,
                    'description': group.description or '',
                    'member_count': chengyuan_shu,
                    'max_members': group.max_members,
                    'is_joined': is_joined,
                    'has_applied': has_applied,
                    'type': 'group',
                    'progress': progress,
                    'created_at': group.created_at.strftime('%Y-%m-%d %H:%M:%S')
                })

        # 搭子帖：公开可见的、没结对过的用户，描述是把专业、学校和目标拼一起
        if post_type == 'all' or post_type == 'partner':
            users = User.objects.filter(
                is_hidden=False,
                friend_only=False
            ).exclude(id=user_id).exclude(id__in=partner_user_ids)

            if keyword:
                users = users.filter(nickname__icontains=keyword) | users.filter(major__icontains=keyword) | users.filter(college__icontains=keyword)

            for yonghu in users:
                has_sent_request = StudyPartner.objects.filter(user_id=user_id, partner_id=yonghu.id).exists()
                has_received_request = StudyPartner.objects.filter(user_id=yonghu.id, partner_id=user_id).exists()

                desc_parts = []
                if yonghu.major:
                    desc_parts.append(yonghu.major)
                if yonghu.college:
                    desc_parts.append(yonghu.college)
                desc_parts.append(yonghu.current_goal or "未设置目标")
                description = ' · '.join(desc_parts) if desc_parts else '未设置信息'

                posts.append({
                    'id': yonghu.id,
                    'name': yonghu.nickname,
                    'description': description,
                    'member_count': 1,
                    'max_members': 2,
                    'is_joined': False,
                    'has_applied': has_sent_request or has_received_request,
                    'type': 'partner',
                    'progress': 0.5,
                    'created_at': yonghu.created_at.strftime('%Y-%m-%d %H:%M:%S'),
                    'partner_score': yonghu.partner_score,
                    'major': yonghu.major,
                    'college': yonghu.college,
                    'study_time_type': yonghu.study_time_type,
                    'study_pace': yonghu.study_pace,
                    'current_goal': yonghu.current_goal,
                    'daily_study_duration': yonghu.daily_study_duration
                })

        # 虚拟小组：不限人数上限，全量推
        if post_type == 'virtual':
            groups = Group.objects.all().exclude(id__in=joined_group_ids)

            if keyword:
                groups = groups.filter(name__icontains=keyword) | groups.filter(description__icontains=keyword)

            for group in groups:
                chengyuan_shu = GroupMember.objects.filter(group_id=group.id, status='accepted').count()
                is_joined = group.id in joined_group_ids
                has_applied = GroupMember.objects.filter(group_id=group.id, user_id=user_id, status='pending').exists()
                progress = chengyuan_shu / group.max_members if group.max_members > 0 else 0

                posts.append({
                    'id': group.id,
                    'name': group.name,
                    'description': group.description or '',
                    'member_count': chengyuan_shu,
                    'max_members': group.max_members,
                    'is_joined': is_joined,
                    'has_applied': has_applied,
                    'type': 'group',
                    'progress': progress,
                    'created_at': group.created_at.strftime('%Y-%m-%d %H:%M:%S')
                })

        # near 只看进度过七成的，前端用来做"附近"tab
        if post_type == 'near':
            posts = [p for p in posts if p['progress'] >= 0.7]

        posts.sort(key=lambda x: x['progress'], reverse=True)

        return json_ok(posts=posts)
    except Exception as e:
        # 以前这里把整个堆栈拼进 message 回给前端，纯属调试残留，改成记日志就好
        logger.error('获取帖子失败: %s', e)
        return json_fail('获取帖子失败')

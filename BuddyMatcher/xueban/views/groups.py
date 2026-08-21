"""小组相关接口：创建、加入、申请审核、成员管理、群聊。

从老的单文件 views.py 里拆出来的，代码逻辑一行没动，只是把手写的
JsonResponse 换成了 helpers 里收口的 json_ok/json_fail。
"""

import random
import string

from django.views.decorators.http import require_http_methods

from ..models import Group, GroupMember, GroupMessage, User, Notification
from .helpers import json_ok, json_fail, json_fail_safe, parse_json_body
from .decorators import api_login_required


def generate_invite_code():
    # 邀请码就 8 位，大写字母加数字，撞号了再生成一次，量小够用
    return ''.join(random.choices(string.ascii_uppercase + string.digits, k=8))


@require_http_methods(["GET"])
@api_login_required
def fetch_my_groups(request):
    # 我的小组页三个列表一起给：已加入的 + 我提交的待审核申请 + 别人申请进我组的待处理请求
    yonghu_id = request.session.get('user_id')

    try:
        memberships = GroupMember.objects.filter(user_id=yonghu_id, status='accepted').select_related('group')
        pending_applications = GroupMember.objects.filter(user_id=yonghu_id, status='pending').select_related('group')
        
        groups_list = []
        pending_list = []

        for membership in memberships:
            group = membership.group
            member_count = GroupMember.objects.filter(group_id=group.id, status='accepted').count()

            groups_list.append({
                'id': group.id,
                'name': group.name,
                'description': group.description,
                'invite_code': group.invite_code,
                'discussion_topic': group.discussion_topic,
                'notice': group.notice,
                'progress': group.progress,
                'max_members': group.max_members,
                'member_count': member_count,
                'role': membership.role,
                'created_at': group.created_at.strftime('%Y-%m-%d %H:%M:%S')
            })
        
        for application in pending_applications:
            group = application.group
            member_count = GroupMember.objects.filter(group_id=group.id, status='accepted').count()

            pending_list.append({
                'id': group.id,
                'name': group.name,
                'description': group.description,
                'max_members': group.max_members,
                'member_count': member_count,
                'created_at': group.created_at.strftime('%Y-%m-%d %H:%M:%S')
            })

        # 我作为组长的小组里，别人提交的待审核加入申请（给组长审批用）
        owned_group_ids = list(Group.objects.filter(owner_id=yonghu_id).values_list('id', flat=True))
        join_requests_list = []
        if owned_group_ids:
            pending_reqs = GroupMember.objects.filter(
                group_id__in=owned_group_ids, status='pending'
            ).select_related('user', 'group')
            for req in pending_reqs:
                req_group = req.group
                req_member_count = GroupMember.objects.filter(group_id=req_group.id, status='accepted').count()
                join_requests_list.append({
                    'application_id': req.id,  # GroupMember 记录 id，审批接口要用
                    'group_id': req_group.id,
                    'group_name': req_group.name,
                    'user_id': req.user.id,
                    'nickname': req.user.nickname,
                    'avatar': req.user.avatar,
                    'major': req.user.major,
                    'member_count': req_member_count,
                    'max_members': req_group.max_members,
                    'created_at': req.joined_at.strftime('%Y-%m-%d %H:%M:%S')
                })

        return json_ok('获取成功', groups=groups_list, pending_applications=pending_list, join_requests=join_requests_list)
    except Exception:
        return json_fail_safe('获取我的小组失败，请稍后重试', exc=True)


@require_http_methods(["GET"])
@api_login_required
def fetch_group_detail(request, group_id):
    yonghu_id = request.session.get('user_id')

    try:
        xiaozu = Group.objects.get(id=group_id)
        member_count = GroupMember.objects.filter(group_id=xiaozu.id, status='accepted').count()

        is_member = GroupMember.objects.filter(
            group_id=group_id, user_id=yonghu_id, status='accepted'
        ).exists()

        if not is_member:
            return json_fail('您不是该小组的成员')

        members = GroupMember.objects.filter(group_id=group_id, status='accepted').select_related('user')
        members_list = []
        for member in members:
            members_list.append({
                'id': member.user.id,
                'member_id': member.id,  # GroupMember 记录 id，踢人时要用
                'nickname': member.user.nickname,
                'avatar': member.user.avatar,
                'major': member.user.major,
                'role': member.role,
                'joined_at': member.joined_at.strftime('%Y-%m-%d %H:%M:%S')
            })

        return json_ok('获取成功', group={
            'id': xiaozu.id,
            'name': xiaozu.name,
            'description': xiaozu.description,
            'invite_code': xiaozu.invite_code,
            'discussion_topic': xiaozu.discussion_topic,
            'notice': xiaozu.notice,
            'progress': xiaozu.progress,
            'max_members': xiaozu.max_members,
            'member_count': member_count,
            'owner_id': xiaozu.owner_id,
            'members': members_list,
            'created_at': xiaozu.created_at.strftime('%Y-%m-%d %H:%M:%S')
        })
    except Group.DoesNotExist:
        return json_fail('小组不存在')
    except Exception:
        return json_fail_safe('获取小组详情失败，请稍后重试', exc=True)


@require_http_methods(["POST"])
@api_login_required
def create_study_group(request):
    # 建组的人直接就是 owner，不用再走一遍申请流程
    yonghu_id = request.session.get('user_id')

    try:
        data = parse_json_body(request)
        if data is None:
            return json_fail('请求数据格式错误')
        name = data.get('name', '')
        description = data.get('description', '')
        discussion_topic = data.get('discussion_topic', '')
        max_members = data.get('max_members', 10)

        if not name:
            return json_fail('请输入小组名称')

        yaoqing_ma = generate_invite_code()
        while Group.objects.filter(invite_code=yaoqing_ma).exists():
            yaoqing_ma = generate_invite_code()

        xiaozu = Group.objects.create(
            name=name,
            description=description,
            invite_code=yaoqing_ma,
            owner_id=yonghu_id,
            discussion_topic=discussion_topic,
            max_members=max_members
        )

        GroupMember.objects.create(
            group_id=xiaozu.id,
            user_id=yonghu_id,
            role='owner',
            status='accepted'
        )

        return json_ok('小组创建成功', group={
            'id': xiaozu.id,
            'name': xiaozu.name,
            'invite_code': xiaozu.invite_code
        })
    except Exception:
        return json_fail_safe('创建小组失败，请稍后重试', exc=True)


@require_http_methods(["POST"])
@api_login_required
def join_group_by_code(request):
    # 填邀请码进组，走的是 pending 审核，等群主点头
    yonghu_id = request.session.get('user_id')

    try:
        data = parse_json_body(request)
        if data is None:
            return json_fail('请求数据格式错误')
        yaoqing_ma = data.get('invite_code', '')

        if not yaoqing_ma:
            return json_fail('请输入邀请码')

        try:
            xiaozu = Group.objects.get(invite_code=yaoqing_ma)
        except Group.DoesNotExist:
            return json_fail('邀请码无效')

        existing = GroupMember.objects.filter(group_id=xiaozu.id, user_id=yonghu_id).first()
        if existing:
            if existing.status == 'accepted':
                return json_fail('您已经是该小组的成员')
            elif existing.status == 'pending':
                return json_fail('您已经申请过加入该小组，请等待审核')

        member_count = GroupMember.objects.filter(group_id=xiaozu.id, status='accepted').count()
        if member_count >= xiaozu.max_members:
            return json_fail('小组已满员')

        GroupMember.objects.create(
            group_id=xiaozu.id,
            user_id=yonghu_id,
            role='member',
            status='pending'
        )

        current_user = User.objects.get(id=yonghu_id)
        Notification.objects.create(
            user_id=xiaozu.owner_id,
            category='group',
            icon='',
            title=f'{current_user.nickname} 申请加入{xiaozu.name}',
            content='请及时审核申请',
            related_id=xiaozu.id
        )

        return json_ok('加入申请已提交，请等待审核')
    except Exception:
        return json_fail_safe('加入小组失败，请稍后重试', exc=True)


@require_http_methods(["POST"])
@api_login_required
def apply_to_join_group(request):
    # 广场上点"申请加入"走的是这个，跟邀请码进组逻辑基本一样
    yonghu_id = request.session.get('user_id')

    try:
        data = parse_json_body(request)
        if data is None:
            return json_fail('请求数据格式错误')
        group_id = data.get('group_id')

        if not group_id:
            return json_fail('小组ID不能为空')

        try:
            xiaozu = Group.objects.get(id=group_id)
        except Group.DoesNotExist:
            return json_fail('小组不存在')

        existing = GroupMember.objects.filter(group_id=xiaozu.id, user_id=yonghu_id).first()
        if existing:
            if existing.status == 'accepted':
                return json_fail('您已经是该小组的成员')
            elif existing.status == 'pending':
                return json_fail('您已经申请过加入该小组，请等待审核')

        member_count = GroupMember.objects.filter(group_id=xiaozu.id, status='accepted').count()
        if member_count >= xiaozu.max_members:
            return json_fail('小组已满员')

        GroupMember.objects.create(
            group_id=xiaozu.id,
            user_id=yonghu_id,
            role='member',
            status='pending'
        )

        return json_ok('加入申请已提交，请等待审核')
    except Exception:
        return json_fail_safe('加入小组失败，请稍后重试', exc=True)


@require_http_methods(["POST"])
@api_login_required
def leave_study_group(request):
    yonghu_id = request.session.get('user_id')

    try:
        data = parse_json_body(request)
        if data is None:
            return json_fail('请求数据格式错误')
        group_id = data.get('group_id')
        action = data.get('action', 'leave')

        if not group_id:
            return json_fail('小组ID不能为空')

        membership = GroupMember.objects.get(group_id=group_id, user_id=yonghu_id)

        if membership.role == 'owner':
            if action == 'dissolve':
                # 组长选择解散小组：删除所有成员记录、消息和小组本身
                GroupMember.objects.filter(group_id=group_id).delete()
                GroupMessage.objects.filter(group_id=group_id).delete()
                Group.objects.filter(id=group_id).delete()
                return json_ok('小组已解散')
            else:
                return json_fail('创建者不能退出小组，请先转让组长权限或解散小组')
        else:
            membership.delete()
            return json_ok('已退出小组')
    except GroupMember.DoesNotExist:
        return json_fail('您不是该小组的成员')
    except Exception:
        return json_fail_safe('退出小组失败，请稍后重试', exc=True)


@require_http_methods(["GET"])
@api_login_required
def fetch_group_chat(request, group_id):
    # 聊天记录直接全量拉，小组人不多，先不做分页
    yonghu_id = request.session.get('user_id')

    try:
        is_member = GroupMember.objects.filter(
            group_id=group_id, user_id=yonghu_id, status='accepted'
        ).exists()

        if not is_member:
            return json_fail('您不是该小组的成员')

        messages = GroupMessage.objects.filter(group_id=group_id).select_related('sender')
        messages_list = []

        for msg in messages:
            messages_list.append({
                'id': msg.id,
                'sender_id': msg.sender_id,
                'sender_nickname': msg.sender.nickname,
                'sender_avatar': msg.sender.avatar,
                'content': msg.content,
                'created_at': msg.created_at.strftime('%Y-%m-%d %H:%M:%S'),
                'is_mine': msg.sender_id == yonghu_id
            })

        return json_ok('获取成功', messages=messages_list)
    except Exception:
        return json_fail_safe('获取小组消息失败，请稍后重试', exc=True)


@require_http_methods(["POST"])
@api_login_required
def send_group_chat(request):
    # 发完把这条消息原样回给前端，方便它直接插进聊天流
    yonghu_id = request.session.get('user_id')

    try:
        data = parse_json_body(request)
        if data is None:
            return json_fail('请求数据格式错误')
        group_id = data.get('group_id')
        content = data.get('content', '')

        if not group_id:
            return json_fail('小组ID不能为空')

        if not content:
            return json_fail('消息内容不能为空')

        is_member = GroupMember.objects.filter(
            group_id=group_id, user_id=yonghu_id, status='accepted'
        ).exists()

        if not is_member:
            return json_fail('您不是该小组的成员')

        message = GroupMessage.objects.create(
            group_id=group_id,
            sender_id=yonghu_id,
            content=content
        )

        sender = User.objects.get(id=yonghu_id)

        return json_ok('消息发送成功', msg={
            'id': message.id,
            'sender_id': message.sender_id,
            'sender_nickname': sender.nickname,
            'sender_avatar': sender.avatar,
            'content': message.content,
            'created_at': message.created_at.strftime('%Y-%m-%d %H:%M:%S'),
            'is_mine': True
        })
    except Exception:
        return json_fail_safe('发送消息失败，请稍后重试', exc=True)


@require_http_methods(["POST"])
@api_login_required
def manage_group_member(request):
    # 成员管理入口，只有群主能操作：接受/拒绝加入申请、踢人
    yonghu_id = request.session.get('user_id')

    try:
        data = parse_json_body(request)
        if data is None:
            return json_fail('请求数据格式错误')
        member_id = data.get('member_id')  # GroupMember 记录 id
        action = data.get('action')
        group_id = data.get('group_id')

        if not member_id or not action:
            return json_fail('参数不完整')

        if action not in ['accept', 'reject', 'kick']:
            return json_fail('操作无效')

        # 踢人：针对已加入的成员
        if action == 'kick':
            if not group_id:
                return json_fail('小组ID不能为空')
            try:
                member = GroupMember.objects.get(id=member_id, group_id=group_id, status='accepted')
            except GroupMember.DoesNotExist:
                return json_fail('成员不存在')
            xiaozu = Group.objects.get(id=group_id)
            if xiaozu.owner_id != yonghu_id:
                return json_fail('无权操作')
            if member.role == 'owner':
                return json_fail('不能移除组长')
            if member.user_id == yonghu_id:
                return json_fail('不能移除自己')
            member.delete()
            return json_ok('已移除该成员')

        # 接受/拒绝：针对待审核申请
        try:
            member = GroupMember.objects.get(id=member_id, status='pending')
        except GroupMember.DoesNotExist:
            return json_fail('成员记录不存在或已处理')

        xiaozu = Group.objects.get(id=member.group_id)
        if xiaozu.owner_id != yonghu_id:
            return json_fail('无权操作')

        if action == 'accept':
            # 接受前再校验一次人数，防止审核期间已满员
            member_count = GroupMember.objects.filter(group_id=xiaozu.id, status='accepted').count()
            if member_count >= xiaozu.max_members:
                return json_fail('小组已满员，无法接受该申请')
            member.status = 'accepted'
            member.save()
            Notification.objects.create(
                user_id=member.user_id,
                category='group',
                title=f'{xiaozu.name} 已接受你的加入申请',
                content='欢迎加入小组，开始学习吧！',
                icon='',
                related_id=xiaozu.id
            )
            return json_ok('已接受申请')
        else:
            member.status = 'rejected'
            member.save()
            Notification.objects.create(
                user_id=member.user_id,
                category='group',
                title=f'{xiaozu.name} 拒绝了你的加入申请',
                content='继续寻找其他学习小组吧',
                icon='',
                related_id=xiaozu.id
            )
            return json_ok('已拒绝申请')
    except Exception:
        return json_fail_safe('操作失败，请稍后重试', exc=True)

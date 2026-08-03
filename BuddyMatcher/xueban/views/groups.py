"""小组相关接口：创建、加入、申请审核、成员管理、群聊。

从老的单文件 views.py 里拆出来的，代码逻辑一行没动，只是把手写的
JsonResponse 换成了 helpers 里收口的 json_ok/json_fail。
"""

import random
import string

from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods

from ..models import Group, GroupMember, GroupMessage, User, Notification
from .helpers import json_ok, json_fail, parse_json_body
from .decorators import api_login_required


def generate_invite_code():
    # 邀请码就 8 位，大写字母加数字，撞号了再生成一次，量小够用
    return ''.join(random.choices(string.ascii_uppercase + string.digits, k=8))


@csrf_exempt
@require_http_methods(["GET"])
@api_login_required
def fetch_my_groups(request):
    # 我的小组页两个列表一起给：已加入的 + 正在等审核的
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

        return json_ok('获取成功', groups=groups_list, pending_applications=pending_list)
    except Exception as e:
        return json_fail(f'获取我的小组失败: {str(e)}')


@csrf_exempt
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
                'nickname': member.user.nickname,
                'avatar': member.user.avatar,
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
    except Exception as e:
        return json_fail(f'获取小组详情失败: {str(e)}')


@csrf_exempt
@require_http_methods(["POST"])
@api_login_required
def create_study_group(request):
    # 建组的人直接就是 owner，不用再走一遍申请流程
    yonghu_id = request.session.get('user_id')

    try:
        data = parse_json_body(request)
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
    except Exception as e:
        return json_fail(f'创建小组失败: {str(e)}')


@csrf_exempt
@require_http_methods(["POST"])
@api_login_required
def join_group_by_code(request):
    # 填邀请码进组，走的是 pending 审核，等群主点头
    yonghu_id = request.session.get('user_id')

    try:
        data = parse_json_body(request)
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
    except Exception as e:
        return json_fail(f'加入小组失败: {str(e)}')


@csrf_exempt
@require_http_methods(["POST"])
@api_login_required
def apply_to_join_group(request):
    # 广场上点"申请加入"走的是这个，跟邀请码进组逻辑基本一样
    yonghu_id = request.session.get('user_id')

    try:
        data = parse_json_body(request)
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
    except Exception as e:
        return json_fail(f'加入小组失败: {str(e)}')


@csrf_exempt
@require_http_methods(["POST"])
@api_login_required
def leave_study_group(request):
    yonghu_id = request.session.get('user_id')

    try:
        data = parse_json_body(request)
        group_id = data.get('group_id')

        if not group_id:
            return json_fail('小组ID不能为空')

        membership = GroupMember.objects.get(group_id=group_id, user_id=yonghu_id)

        if membership.role == 'owner':
            return json_fail('创建者不能退出小组，请先转让组长权限')

        membership.delete()

        return json_ok('已退出小组')
    except GroupMember.DoesNotExist:
        return json_fail('您不是该小组的成员')
    except Exception as e:
        return json_fail(f'退出小组失败: {str(e)}')


@csrf_exempt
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
    except Exception as e:
        return json_fail(f'获取小组消息失败: {str(e)}')


@csrf_exempt
@require_http_methods(["POST"])
@api_login_required
def send_group_chat(request):
    # 发完把这条消息原样回给前端，方便它直接插进聊天流
    yonghu_id = request.session.get('user_id')

    try:
        data = parse_json_body(request)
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
    except Exception as e:
        return json_fail(f'发送消息失败: {str(e)}')


@csrf_exempt
@require_http_methods(["POST"])
@api_login_required
def manage_group_member(request):
    # 审核申请的入口，只有群主能点接受/拒绝
    yonghu_id = request.session.get('user_id')

    try:
        data = parse_json_body(request)
        member_id = data.get('member_id')
        action = data.get('action')

        if not member_id or not action:
            return json_fail('参数不完整')

        if action not in ['accept', 'reject']:
            return json_fail('操作无效')

        try:
            member = GroupMember.objects.get(id=member_id, status='pending')
        except GroupMember.DoesNotExist:
            return json_fail('成员记录不存在或已处理')

        xiaozu = Group.objects.get(id=member.group_id)
        if xiaozu.owner_id != yonghu_id:
            return json_fail('无权操作')

        if action == 'accept':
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
            return json_ok('已拒绝申请')
    except Exception as e:
        return json_fail(f'操作失败: {str(e)}')

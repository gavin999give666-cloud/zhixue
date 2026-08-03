"""学习搭子模块接口。

从老的单文件 views.py 里拆出来的第一部分，全是搭子模块的活：
列表、详情、推荐、发邀请、处理邀请、解除关系、评分。
函数名顺手改成了更好懂的说法，路由那边后续会对齐。
"""

import json

from django.db import models
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods

from ..library_score import calculate_partner_score_similarity
from ..models import Notification, StudyPartner, StudyStat, User
from .decorators import api_login_required
from .helpers import json_fail, json_ok


@csrf_exempt
@require_http_methods(["GET"])
@api_login_required
def fetch_partner_list(request):
    # 我发起的、对方发起的、我发起的还没被处理的，三类关系一起查出来
    # 用一个集合记下已经出现过的 id，防止同一个人既在已接受里又在待处理里
    user_id = request.session.get('user_id')

    try:
        sent_partners = StudyPartner.objects.filter(user_id=user_id, status='accepted').select_related('partner')
        received_partners = StudyPartner.objects.filter(partner_id=user_id, status='accepted').select_related('user')

        pending_invites = StudyPartner.objects.filter(user_id=user_id, status='pending').select_related('partner')

        partners_list = []
        pending_list = []
        yi_jian_guo = set()

        for sp in sent_partners:
            if sp.partner.id not in yi_jian_guo:
                partners_list.append({
                    'id': sp.partner.id,
                    'nickname': sp.partner.nickname,
                    'avatar': sp.partner.avatar,
                    'status': sp.partner.status,
                    'major': sp.partner.major,
                    'college': sp.partner.college,
                    'match_rate': sp.match_rate,
                    'is_online': True,
                    'relationship': 'accepted'
                })
                yi_jian_guo.add(sp.partner.id)

        for sp in received_partners:
            if sp.user.id not in yi_jian_guo:
                partners_list.append({
                    'id': sp.user.id,
                    'nickname': sp.user.nickname,
                    'avatar': sp.user.avatar,
                    'status': sp.user.status,
                    'major': sp.user.major,
                    'college': sp.user.college,
                    'match_rate': sp.match_rate,
                    'is_online': True,
                    'relationship': 'accepted'
                })
                yi_jian_guo.add(sp.user.id)

        for sp in pending_invites:
            if sp.partner.id not in yi_jian_guo:
                pending_list.append({
                    'id': sp.partner.id,
                    'nickname': sp.partner.nickname,
                    'avatar': sp.partner.avatar,
                    'status': sp.partner.status,
                    'major': sp.partner.major,
                    'college': sp.partner.college,
                    'match_rate': sp.match_rate,
                    'is_online': False,
                    'relationship': 'pending'
                })
                yi_jian_guo.add(sp.partner.id)

        return json_ok('', partners=partners_list, pending_invites=pending_list)
    except Exception as e:
        return json_fail(f'获取学习搭子列表失败: {str(e)}')


@csrf_exempt
@require_http_methods(["GET"])
@api_login_required
def fetch_partner_detail(request, partner_id):
    # 详情页要把学习数据一起带上，对方没建档的话按 0 处理，别让前端炸
    user_id = request.session.get('user_id')

    try:
        partner = User.objects.get(id=partner_id)

        try:
            study_stat = StudyStat.objects.get(user_id=partner_id)
            week_study_hours = study_stat.week_study_hours
            completed_tasks = study_stat.completed_tasks
            consecutive_checkins = study_stat.consecutive_checkins
        except StudyStat.DoesNotExist:
            week_study_hours = 0
            completed_tasks = 0
            consecutive_checkins = 0

        try:
            study_partner = StudyPartner.objects.filter(
                user_id=user_id, partner_id=partner_id
            ).first()
            match_rate = study_partner.match_rate if study_partner else 0
        except StudyPartner.DoesNotExist:
            match_rate = 0

        return json_ok('', partner={
            'id': partner.id,
            'nickname': partner.nickname,
            'avatar': partner.avatar,
            'status': partner.status,
            'major': partner.major,
            'college': partner.college,
            'study_time_type': partner.study_time_type,
            'study_pace': partner.study_pace,
            'current_goal': partner.current_goal,
            'mbti': partner.mbti,
            'match_rate': match_rate,
            'week_study_hours': week_study_hours,
            'completed_tasks': completed_tasks,
            'consecutive_checkins': consecutive_checkins
        })
    except User.DoesNotExist:
        return json_fail('用户不存在')
    except Exception as e:
        return json_fail(f'获取学习搭子详情失败: {str(e)}')


@csrf_exempt
@require_http_methods(["GET"])
@api_login_required
def recommend_study_buddies(request):
    # 推荐算法：学习时段、节奏、目标、每日时长四个维度各占 20 分，
    # 再叠加上图书馆画像的相似度，加起来封顶 100。分数越高排越前，只取前 5 个。
    user_id = request.session.get('user_id')

    try:
        dang_qian_yonghu = User.objects.get(id=user_id)
        potential_partners = User.objects.exclude(id=user_id)

        # 已经搭过对、或者已经发过邀请的人不再推，避免同一个人的卡片反复出现
        related_ids = StudyPartner.objects.filter(
            models.Q(user_id=user_id) | models.Q(partner_id=user_id)
        ).values_list('user_id', 'partner_id')
        yijing_lianxi = {rid for pair in related_ids for rid in pair}
        potential_partners = potential_partners.exclude(id__in=yijing_lianxi)

        partners_list = []
        for partner in potential_partners:
            pipai_du = 0
            if partner.study_time_type == dang_qian_yonghu.study_time_type:
                pipai_du += 20
            if partner.study_pace == dang_qian_yonghu.study_pace:
                pipai_du += 20
            if partner.current_goal == dang_qian_yonghu.current_goal:
                pipai_du += 20
            if partner.daily_study_duration == dang_qian_yonghu.daily_study_duration:
                pipai_du += 20

            score_similarity = calculate_partner_score_similarity(dang_qian_yonghu.partner_score, partner.partner_score)
            pipai_du += score_similarity

            pipai_du = min(pipai_du, 100)

            partners_list.append({
                'id': partner.id,
                'nickname': partner.nickname,
                'match_rate': pipai_du,
                'bio': f'{partner.major}专业，{partner.college}，{partner.current_goal}目标',
                'tags': [partner.current_goal, partner.major.split(' ')[0] if partner.major else '']
            })

        partners_list.sort(key=lambda x: x['match_rate'], reverse=True)
        partners_list = partners_list[:5]

        return json_ok('', partners=partners_list)
    except Exception as e:
        return json_fail(f'获取推荐伙伴失败: {str(e)}')


@csrf_exempt
@require_http_methods(["POST"])
@api_login_required
def send_buddy_invite(request):
    # 发邀请前先按推荐页同一套算法算匹配度，两边数字保持一致，不然前端会懵
    # 双向各建一条通知：发的人看到"等待对方确认"，收的人看到"有人邀请你"
    user_id = request.session.get('user_id')

    try:
        data = json.loads(request.body)
        partner_id = data.get('partner_id')

        if not partner_id:
            return json_fail('伙伴ID不能为空')

        existing_request = StudyPartner.objects.filter(user_id=user_id, partner_id=partner_id).first()
        if existing_request:
            return json_fail('已经发送过请求')

        current_user = User.objects.get(id=user_id)
        partner = User.objects.get(id=partner_id)

        pipai_du = 0
        if partner.study_time_type == current_user.study_time_type:
            pipai_du += 20
        if partner.study_pace == current_user.study_pace:
            pipai_du += 20
        if partner.current_goal == current_user.current_goal:
            pipai_du += 20
        if partner.daily_study_duration == current_user.daily_study_duration:
            pipai_du += 20

        score_similarity = calculate_partner_score_similarity(current_user.partner_score, partner.partner_score)
        pipai_du += score_similarity

        pipai_du = min(pipai_du, 100)

        StudyPartner.objects.create(
            user_id=user_id,
            partner_id=partner_id,
            match_rate=pipai_du
        )

        Notification.objects.create(
            user_id=partner_id,
            category='invite',
            title=f'{current_user.nickname} 发送了学习搭子邀请',
            content=f'匹配度 {pipai_du}%，快来看看吧！',
            icon='🤝',
            related_id=user_id
        )

        Notification.objects.create(
            user_id=user_id,
            category='invite',
            title=f'已向{partner.nickname}发出搭子邀请',
            content=f'匹配度 {pipai_du}%，等待对方确认',
            icon='🤝',
            related_id=partner_id
        )

        return json_ok('已向伙伴发送联系请求')
    except User.DoesNotExist:
        return json_fail('用户不存在')
    except Exception as e:
        return json_fail(f'发送请求失败: {str(e)}')


@csrf_exempt
@require_http_methods(["GET"])
@api_login_required
def fetch_pending_invites(request):
    # 只看别人发给我的、还没处理的邀请
    user_id = request.session.get('user_id')

    try:
        pending_requests = StudyPartner.objects.filter(
            partner_id=user_id, status='pending'
        ).select_related('user')

        qing_qiu_list = []
        for req in pending_requests:
            qing_qiu_list.append({
                'id': req.id,
                'from_user_id': req.user.id,
                'from_user_nickname': req.user.nickname,
                'from_user_major': req.user.major,
                'from_user_college': req.user.college,
                'match_rate': req.match_rate,
                'created_at': req.created_at.strftime('%Y-%m-%d %H:%M:%S')
            })

        return json_ok('', requests=qing_qiu_list)
    except Exception as e:
        return json_fail(f'获取待处理请求失败: {str(e)}')


@csrf_exempt
@require_http_methods(["POST"])
@api_login_required
def handle_buddy_invite(request):
    # 只允许动"发给我的"且还在 pending 的记录，别人的请求碰都不能碰
    user_id = request.session.get('user_id')

    try:
        data = json.loads(request.body)
        request_id = data.get('request_id')
        action = data.get('action')

        if not request_id or not action:
            return json_fail('请求ID和操作不能为空')

        if action not in ['accept', 'reject']:
            return json_fail('操作无效')

        try:
            partner_request = StudyPartner.objects.get(
                id=request_id, partner_id=user_id, status='pending'
            )
        except StudyPartner.DoesNotExist:
            return json_fail('请求不存在或已处理')

        if action == 'accept':
            partner_request.status = 'accepted'
            partner_request.save()
            Notification.objects.create(
                user_id=partner_request.user_id,
                category='invite',
                title=f'{partner_request.partner.nickname} 接受了你的搭子邀请',
                content='你们已经成为学习搭子，开始共同学习吧！',
                icon='',
                related_id=partner_request.id
            )
            return json_ok('已接受请求')
        else:
            partner_request.status = 'rejected'
            partner_request.save()
            return json_ok('已拒绝请求')
    except Exception as e:
        return json_fail(f'响应请求失败: {str(e)}')


@csrf_exempt
@require_http_methods(["POST"])
@api_login_required
def disband_partner_link(request, partner_id):
    # 解除关系得双向删：我发起的和他发起的记录都要处理，只删一条会残留脏数据
    user_id = request.session.get('user_id')

    try:
        partner_request1 = StudyPartner.objects.filter(
            user_id=user_id, partner_id=partner_id
        ).first()

        partner_request2 = StudyPartner.objects.filter(
            user_id=partner_id, partner_id=user_id
        ).first()

        if not partner_request1 and not partner_request2:
            return json_fail('搭子关系不存在')

        if partner_request1:
            partner_request1.delete()
        if partner_request2:
            partner_request2.delete()

        user = User.objects.get(id=user_id)
        partner = User.objects.get(id=partner_id)

        Notification.objects.create(
            user_id=partner_id,
            category='invite',
            title=f'{user.nickname} 删除了搭子关系',
            content='对方已解除搭子关系',
            icon='👋',
            related_id=user_id
        )

        return json_ok('已成功删除搭子')
    except User.DoesNotExist:
        return json_fail('用户不存在')
    except Exception as e:
        return json_fail(f'删除搭子失败: {str(e)}')


@csrf_exempt
@require_http_methods(["POST"])
@api_login_required
def refresh_partner_score(request):
    # 打分就是直接改 partner_score，改完推荐算法那边就会用到新数字
    try:
        data = json.loads(request.body)
        target_user_id = data.get('user_id')
        fen_shu_bian_hua = data.get('score_change', 0)

        if not target_user_id:
            return json_fail('用户ID不能为空')

        user = User.objects.get(id=target_user_id)
        user.partner_score += fen_shu_bian_hua
        user.save()

        return json_ok(f'评分已更新，当前评分: {user.partner_score}', new_score=user.partner_score)
    except User.DoesNotExist:
        return json_fail('用户不存在')
    except Exception as e:
        return json_fail(f'更新评分失败: {str(e)}')

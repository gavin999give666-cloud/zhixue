"""学习搭子模块接口。

从老的单文件 views.py 里拆出来的第一部分，全是搭子模块的活：
列表、详情、推荐、发邀请、处理邀请、解除关系、评分。
函数名顺手改成了更好懂的说法，路由那边后续会对齐。
"""

from django.db import models, transaction
from django.db.models import Q, Case, When, Value, IntegerField
from django.views.decorators.http import require_http_methods

from ..library_score import calculate_partner_score_similarity
from ..similarity_engine import calculate_real_match, library_similarity_to_score, buchong_partner_with_match
from ..models import Notification, StudyPartner, StudyStat, User
from .decorators import api_login_required
from .helpers import json_fail, json_fail_safe, json_ok, parse_json_body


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
        seen_ids = set()

        for sp in sent_partners:
            if sp.partner.id not in seen_ids:
                partners_list.append({
                    'id': sp.partner.id,
                    'nickname': sp.partner.nickname,
                    'avatar': sp.partner.avatar,
                    'status': sp.partner.status,
                    'major': sp.partner.major,
                    'college': sp.partner.college,
                    'match_rate': sp.match_rate,
                    # 隐身模式用户对他人显示为离线，避免暴露其在线状态
                    'is_online': not sp.partner.is_hidden,
                    'relationship': 'accepted'
                })
                seen_ids.add(sp.partner.id)

        for sp in received_partners:
            if sp.user.id not in seen_ids:
                partners_list.append({
                    'id': sp.user.id,
                    'nickname': sp.user.nickname,
                    'avatar': sp.user.avatar,
                    'status': sp.user.status,
                    'major': sp.user.major,
                    'college': sp.user.college,
                    'match_rate': sp.match_rate,
                    # 隐身模式用户对他人显示为离线，避免暴露其在线状态
                    'is_online': not sp.user.is_hidden,
                    'relationship': 'accepted'
                })
                seen_ids.add(sp.user.id)

        for sp in pending_invites:
            if sp.partner.id not in seen_ids:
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
                seen_ids.add(sp.partner.id)

        return json_ok('', partners=partners_list, pending_invites=pending_list)
    except Exception:
        return json_fail_safe('获取学习搭子列表失败，请稍后重试', exc=True)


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

        # 真实图书馆行为匹配明细（供详情弹窗展示"你们共同借阅了N本"等）
        try:
            current_user = User.objects.get(id=user_id)
            real_match = calculate_real_match(current_user.student_id, partner.student_id)
            match_detail = {
                'book_sim': real_match['book_sim'],
                'time_sim': real_match['time_sim'],
                'space_sim': real_match['space_sim'],
                'kekaoxing_sim': real_match['kekaoxing_sim'],
                'common_books': real_match['common_books'],
                'has_data': real_match['has_data'],
            }
        except Exception:
            match_detail = {
                'book_sim': 0, 'time_sim': 0, 'space_sim': 0,
                'kekaoxing_sim': 0, 'common_books': 0, 'has_data': False,
            }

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
            'match_detail': match_detail,
            'week_study_hours': week_study_hours,
            'completed_tasks': completed_tasks,
            'consecutive_checkins': consecutive_checkins,
            # 在线状态：隐身模式用户显示为离线，供详情弹窗直接使用
            'is_online': not partner.is_hidden
        })
    except User.DoesNotExist:
        return json_fail('用户不存在')
    except Exception:
        return json_fail_safe('获取学习搭子详情失败，请稍后重试', exc=True)


@require_http_methods(["GET"])
@api_login_required
def recommend_study_buddies(request):
    """推荐学习搭子，支持关键词搜索、专业/标签筛选与分页加载。

    查询参数：
        keyword:    搜索关键词，匹配昵称、专业、学院，命中目标标签时也纳入
        major:      专业精确筛选
        tag:        标签筛选，对应"当下目标"的取值（如 exam、postgraduate）
        page:       页码，从 1 开始，默认 1
        page_size:  每页数量，默认 8，上限 40

    推荐算法：学习时段、节奏、目标、每日时长四个维度各占 20 分，
    再叠加上图书馆画像的相似度，加起来封顶 100。分数越高排越前。
    优化：四维匹配度下推到数据库层用 Case/When 计算，先取候选池前 30 再在
    Python 里叠加图书馆画像相似度重新排序，避免把全部用户加载进内存。
    """
    user_id = request.session.get('user_id')

    # 读取搜索与筛选参数，统一兜底防止脏值
    keyword = request.GET.get('keyword', '').strip()
    major = request.GET.get('major', '').strip()
    tag = request.GET.get('tag', '').strip()
    try:
        page = max(int(request.GET.get('page', 1)), 1)
    except (TypeError, ValueError):
        page = 1
    try:
        page_size = max(int(request.GET.get('page_size', 8)), 1)
    except (TypeError, ValueError):
        page_size = 8
    page_size = min(page_size, 40)  # 单页上限，防止恶意拉取过多数据

    # 目标取值到中文标签的映射，用于展示与关键词命中
    goal_labels = dict(User.GOAL_CHOICES)

    try:
        current_user = User.objects.get(id=user_id)

        # 排除已搭子/已邀请的用户，避免重复推荐
        related = StudyPartner.objects.filter(
            Q(user_id=user_id) | Q(partner_id=user_id)
        ).values_list('user_id', 'partner_id')
        contacted_ids = {rid for pair in related for rid in pair}

        # 基础候选集：排除自己和已联系的人，且对方未开启隐身
        base_qs = User.objects.exclude(
            id__in=list(contacted_ids) + [user_id]
        ).filter(is_hidden=False)

        # 筛选下拉选项：基于全部可推荐用户，保持选项稳定（不受当前筛选影响）
        major_options = [m for m in base_qs.values_list('major', flat=True).distinct() if m]
        tag_options = [
            {'value': g, 'label': goal_labels.get(g, g)}
            for g in base_qs.values_list('current_goal', flat=True).distinct() if g
        ]

        # 应用搜索与筛选条件
        filtered_qs = base_qs
        if keyword:
            # 关键词命中目标标签时，把对应的取值也纳入搜索条件
            goal_q = Q()
            for value, label in User.GOAL_CHOICES:
                if keyword in label:
                    goal_q |= Q(current_goal=value)
            filtered_qs = filtered_qs.filter(
                Q(nickname__icontains=keyword) |
                Q(major__icontains=keyword) |
                Q(college__icontains=keyword) |
                goal_q
            )
        if major:
            filtered_qs = filtered_qs.filter(major=major)
        if tag:
            filtered_qs = filtered_qs.filter(current_goal=tag)

        # 数据库层计算四维匹配度，取候选池前 30 用于叠加图书馆画像相似度
        candidates = filtered_qs.annotate(
            match_score=Case(
                When(study_time_type=current_user.study_time_type, then=Value(20)),
                default=Value(0),
                output_field=IntegerField(),
            ) + Case(
                When(study_pace=current_user.study_pace, then=Value(20)),
                default=Value(0),
                output_field=IntegerField(),
            ) + Case(
                When(current_goal=current_user.current_goal, then=Value(20)),
                default=Value(0),
                output_field=IntegerField(),
            ) + Case(
                When(daily_study_duration=current_user.daily_study_duration, then=Value(20)),
                default=Value(0),
                output_field=IntegerField(),
            )
        ).order_by('-match_score', 'id')[:30]

        partners_list = []
        for partner in candidates:
            # 真实图书馆行为相似度：书籍偏好/入馆时段/空间偏好/行为可靠性 四维加权
            real_match = calculate_real_match(current_user.student_id, partner.student_id)
            library_score = library_similarity_to_score(real_match['similarity'])
            final_score = min(partner.match_score + library_score, 100)

            goal_label = goal_labels.get(partner.current_goal, '') if partner.current_goal else ''
            major_short = partner.major.split(' ')[0] if partner.major else ''
            # 构造简介：专业、学院、目标，缺省项跳过避免出现空字段
            bio_parts = []
            if partner.major:
                bio_parts.append(partner.major + '专业')
            if partner.college:
                bio_parts.append(partner.college)
            if goal_label:
                bio_parts.append(goal_label + '目标')
            bio = '，'.join(bio_parts) if bio_parts else '暂无简介'

            item = {
                'id': partner.id,
                'nickname': partner.nickname,
                'match_rate': final_score,
                'bio': bio,
                'major': partner.major or '',
                'college': partner.college or '',
                'current_goal': partner.current_goal or '',
                'current_goal_label': goal_label,
                'tags': [t for t in [goal_label, major_short] if t],
            }
            # 附加真实画像标签与匹配明细（命中真实数据时才有内容）
            buchong_partner_with_match(partner.student_id, current_user.student_id, item)
            partners_list.append(item)

        # 按最终匹配度排序（叠加了图书馆画像相似度后重新排序）
        partners_list.sort(key=lambda x: x['match_rate'], reverse=True)

        # 分页切片
        total = len(partners_list)
        start = (page - 1) * page_size
        end = start + page_size
        page_partners = partners_list[start:end]
        has_more = end < total

        return json_ok(
            '',
            partners=page_partners,
            total=total,
            page=page,
            page_size=page_size,
            has_more=has_more,
            majors=major_options,
            tags=tag_options,
        )
    except Exception:
        return json_fail_safe('获取推荐伙伴失败，请稍后重试', exc=True)


@require_http_methods(["POST"])
@api_login_required
@transaction.atomic
def send_buddy_invite(request):
    # 发邀请前先按推荐页同一套算法算匹配度，两边数字保持一致，不然前端会懵
    # 双向各建一条通知：发的人看到"等待对方确认"，收的人看到"有人邀请你"
    user_id = request.session.get('user_id')

    try:
        data = parse_json_body(request)
        if data is None:
            return json_fail('请求数据格式错误')
        partner_id = data.get('partner_id')

        if not partner_id:
            return json_fail('伙伴ID不能为空')

        existing_request = StudyPartner.objects.filter(user_id=user_id, partner_id=partner_id).first()
        if existing_request:
            return json_fail('已经发送过请求')

        current_user = User.objects.get(id=user_id)
        partner = User.objects.get(id=partner_id)

        match_score = 0
        if partner.study_time_type == current_user.study_time_type:
            match_score += 20
        if partner.study_pace == current_user.study_pace:
            match_score += 20
        if partner.current_goal == current_user.current_goal:
            match_score += 20
        if partner.daily_study_duration == current_user.daily_study_duration:
            match_score += 20

        # 真实图书馆行为相似度（与推荐列表同一套算法，保证数字一致）
        real_match = calculate_real_match(current_user.student_id, partner.student_id)
        match_score += library_similarity_to_score(real_match['similarity'])

        match_score = min(match_score, 100)

        StudyPartner.objects.create(
            user_id=user_id,
            partner_id=partner_id,
            match_rate=match_score
        )

        Notification.objects.create(
            user_id=partner_id,
            category='invite',
            title=f'{current_user.nickname} 发送了学习搭子邀请',
            content=f'匹配度 {match_score}%，快来看看吧！',
            icon='🤝',
            related_id=user_id
        )

        Notification.objects.create(
            user_id=user_id,
            category='invite',
            title=f'已向{partner.nickname}发出搭子邀请',
            content=f'匹配度 {match_score}%，等待对方确认',
            icon='🤝',
            related_id=partner_id
        )

        return json_ok('已向伙伴发送联系请求')
    except User.DoesNotExist:
        return json_fail('用户不存在')
    except Exception:
        return json_fail_safe('发送请求失败，请稍后重试', exc=True)


@require_http_methods(["GET"])
@api_login_required
def fetch_pending_invites(request):
    # 只看别人发给我的、还没处理的邀请
    user_id = request.session.get('user_id')

    try:
        pending_requests = StudyPartner.objects.filter(
            partner_id=user_id, status='pending'
        ).select_related('user')

        request_list = []
        for req in pending_requests:
            request_list.append({
                'id': req.id,
                'from_user_id': req.user.id,
                'from_user_nickname': req.user.nickname,
                'from_user_major': req.user.major,
                'from_user_college': req.user.college,
                'match_rate': req.match_rate,
                'created_at': req.created_at.strftime('%Y-%m-%d %H:%M:%S')
            })

        return json_ok('', requests=request_list)
    except Exception:
        return json_fail_safe('获取待处理请求失败，请稍后重试', exc=True)


@require_http_methods(["POST"])
@api_login_required
def handle_buddy_invite(request):
    # 只允许动"发给我的"且还在 pending 的记录，别人的请求碰都不能碰
    user_id = request.session.get('user_id')

    try:
        data = parse_json_body(request)
        if data is None:
            return json_fail('请求数据格式错误')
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
    except Exception:
        return json_fail_safe('响应请求失败，请稍后重试', exc=True)


@require_http_methods(["POST"])
@api_login_required
@transaction.atomic
def jiesan_partner_link(request, partner_id):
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
    except Exception:
        return json_fail_safe('删除搭子失败，请稍后重试', exc=True)


@require_http_methods(["POST"])
@api_login_required
def refresh_partner_score(request):
    # 打分就是直接改 partner_score，改完推荐算法那边就会用到新数字
    user_id = request.session.get('user_id')
    data = parse_json_body(request)
    if data is None:
        return json_fail('请求数据格式错误')
    target_user_id = data.get('user_id')
    score_change = data.get('score_change', 0)

    if not target_user_id:
        return json_fail('用户ID不能为空')

    # 校验：必须是已搭子关系才能评分
    is_partner = StudyPartner.objects.filter(
        Q(user_id=user_id, partner_id=target_user_id, status='accepted') |
        Q(user_id=target_user_id, partner_id=user_id, status='accepted')
    ).exists()
    if not is_partner:
        return json_fail('只能为学习搭子评分')

    try:
        user = User.objects.get(id=target_user_id)
        user.partner_score += score_change
        user.save()

        return json_ok(f'评分已更新，当前评分: {user.partner_score}', new_score=user.partner_score)
    except User.DoesNotExist:
        return json_fail('用户不存在')
    except Exception:
        return json_fail_safe('更新评分失败，请稍后重试', exc=True)

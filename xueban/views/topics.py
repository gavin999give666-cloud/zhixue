"""话题相关接口：话题广场、话题详情、评论、发布与审核。

这一批是从单文件 views.py 里拆出来的，逻辑一行没改，只是把响应换成
helpers 里的收口函数、登录检查换成装饰器。审核那三个接口以前在函数开头
手写登录判断，看着特别啰嗦，现在清爽多了。
"""

from django.views.decorators.http import require_http_methods

from ..models import Topic, TopicComment, User, Notification
from .decorators import api_login_required, api_admin_required
from .helpers import json_ok, json_fail, json_fail_safe, parse_json_body


@require_http_methods(["GET"])
def fetch_topic_board(request):
    """话题广场，按参与人数倒序取前 5 个上榜。"""
    try:
        # 上榜的就取前五，人多的排前面，rank 是给前端画榜单用的序号
        huati_list = Topic.objects.filter(status='approved').order_by('-participant_count')[:5]
        topics = []
        rank = 1
        for huati in huati_list:
            topics.append({
                'id': huati.id,
                'title': huati.title,
                'participant_count': huati.participant_count,
                'rank': rank
            })
            rank += 1

        return json_ok(topics=topics)
    except Exception:
        return json_fail_safe('获取话题失败，请稍后重试', exc=True)


@require_http_methods(["GET"])
def fetch_topic_detail(request, topic_id):
    """话题详情 + 评论列表，评论按时间正序，最早的评论在最上面。"""
    try:
        huati = Topic.objects.get(id=topic_id, status='approved')
        comments = TopicComment.objects.filter(topic_id=topic_id).order_by('created_at')

        comments_list = []
        for pinglun in comments:
            comments_list.append({
                'id': pinglun.id,
                'user_id': pinglun.user_id,
                'user_nickname': pinglun.user.nickname,
                'user_avatar': pinglun.user.avatar,
                'content': pinglun.content,
                'created_at': pinglun.created_at.strftime('%Y-%m-%d %H:%M:%S')
            })

        return json_ok(
            topic={
                'id': huati.id,
                'title': huati.title,
                'participant_count': huati.participant_count,
                'rank': huati.topic_rank,
                'created_at': huati.created_at.strftime('%Y-%m-%d %H:%M:%S')
            },
            comments=comments_list
        )
    except Topic.DoesNotExist:
        return json_fail('话题不存在')
    except Exception:
        return json_fail_safe('获取话题详情失败，请稍后重试', exc=True)


@require_http_methods(["POST"])
@api_login_required
def post_topic_comment(request, topic_id):
    """给话题发评论，顺手把参与人数刷成去重后的评论人数。"""
    user_id = request.session.get('user_id')  # 装饰器挡过未登录，这里闭眼取

    try:
        data = parse_json_body(request)
        if data is None:
            return json_fail('请求数据格式错误')
        # 评论内容去个空格再判断，免得一堆空格也算有效输入
        neirong = data.get('content', '').strip()

        if not neirong:
            return json_fail('评论内容不能为空')

        huati = Topic.objects.get(id=topic_id, status='approved')
        yonghu = User.objects.get(id=user_id)

        pinglun = TopicComment.objects.create(
            topic_id=topic_id,
            user_id=user_id,
            content=neirong
        )

        unique_participants = TopicComment.objects.filter(topic_id=topic_id).values('user_id').distinct().count()
        huati.participant_count = unique_participants
        huati.save()

        # 参与话题讨论奖励 2 积分，帮助页的积分说明里承诺过这条，
        # 直接把 yonghu 对象的积分加上再落库，省一次查询
        yonghu.points = (yonghu.points or 0) + 2
        yonghu.save(update_fields=['points'])

        return json_ok(
            '评论成功，获得 2 积分',
            comment={
                'id': pinglun.id,
                'user_id': yonghu.id,
                'user_nickname': yonghu.nickname,
                'user_avatar': yonghu.avatar,
                'content': pinglun.content,
                'created_at': pinglun.created_at.strftime('%Y-%m-%d %H:%M:%S')
            },
            participant_count=huati.participant_count,
            points=yonghu.points
        )
    except Topic.DoesNotExist:
        return json_fail('话题不存在')
    except User.DoesNotExist:
        return json_fail('用户不存在')
    except Exception:
        return json_fail_safe('评论失败，请稍后重试', exc=True)


@require_http_methods(["POST"])
@api_login_required
def publish_topic(request):
    """发布话题，先走待审核，管理员通过后才上榜。"""
    user_id = request.session.get('user_id')  # 装饰器挡过未登录，这里闭眼取

    try:
        data = parse_json_body(request)
        if data is None:
            return json_fail('请求数据格式错误')
        biaoti = data.get('title', '').strip()

        if not biaoti:
            return json_fail('话题标题不能为空')

        if len(biaoti) > 15:
            return json_fail('话题标题不能超过15个字')

        User.objects.get(id=user_id)

        # 新话题排在现有审核通过话题的后面，序号直接拿最大值 +1
        max_rank = Topic.objects.filter(status='approved').order_by('-topic_rank').first()
        new_rank = (max_rank.topic_rank + 1) if max_rank else 1

        Topic.objects.create(
            title=biaoti,
            creator_id=user_id,
            status='pending',
            topic_rank=new_rank
        )

        return json_ok('话题已提交，等待管理员审核')
    except User.DoesNotExist:
        return json_fail('用户不存在')
    except Exception:
        return json_fail_safe('创建话题失败，请稍后重试', exc=True)


@require_http_methods(["GET"])
@api_admin_required
def fetch_pending_topics(request):
    """管理端用的：拉出所有待审核话题，按提交时间倒序。"""
    try:
        huati_list = Topic.objects.filter(status='pending').order_by('-created_at')
        topics = []
        for huati in huati_list:
            topics.append({
                'id': huati.id,
                'title': huati.title,
                'creator_nickname': huati.creator.nickname if huati.creator else '未知',
                'created_at': huati.created_at.strftime('%Y-%m-%d %H:%M:%S')
            })

        return json_ok(topics=topics)
    except Exception:
        return json_fail_safe('获取待审核话题失败，请稍后重试', exc=True)


@require_http_methods(["POST"])
@api_admin_required
def approve_topic(request):
    """审核通过：pending → approved，状态一改话题就上榜了。"""
    try:
        data = parse_json_body(request)
        if data is None:
            return json_fail('请求数据格式错误')
        topic_id = data.get('topic_id')

        if not topic_id:
            return json_fail('话题ID不能为空')

        huati = Topic.objects.get(id=topic_id, status='pending')
        huati.status = 'approved'
        huati.save()

        # 通知发布者审核结果，不然用户提交完只能干等，不知道话题上没上榜
        if huati.creator_id:
            Notification.objects.create(
                user_id=huati.creator_id,
                category='interaction',
                title='话题审核通过',
                content=f'您发布的话题「{huati.title}」已通过审核，现在可以在话题广场看到它了',
                icon='interaction',
                related_id=huati.id,
            )

        return json_ok('话题已审核通过')
    except Topic.DoesNotExist:
        return json_fail('话题不存在或已审核')
    except Exception:
        return json_fail_safe('审核话题失败，请稍后重试', exc=True)


@require_http_methods(["POST"])
@api_admin_required
def reject_topic(request):
    """审核拒绝：pending → rejected，跟通过逻辑只差一个状态值。"""
    try:
        data = parse_json_body(request)
        if data is None:
            return json_fail('请求数据格式错误')
        topic_id = data.get('topic_id')

        if not topic_id:
            return json_fail('话题ID不能为空')

        huati = Topic.objects.get(id=topic_id, status='pending')
        huati.status = 'rejected'
        huati.save()

        # 拒绝也要说一声，写明原因方便用户修改后重新提交
        if huati.creator_id:
            Notification.objects.create(
                user_id=huati.creator_id,
                category='interaction',
                title='话题未通过审核',
                content=f'您发布的话题「{huati.title}」未通过审核，可能是标题重复或内容不适合展示，可修改后重新提交',
                icon='interaction',
                related_id=huati.id,
            )

        return json_ok('话题已拒绝')
    except Topic.DoesNotExist:
        return json_fail('话题不存在或已审核')
    except Exception:
        return json_fail_safe('审核话题失败，请稍后重试', exc=True)

from django.shortcuts import render, get_object_or_404
from django.http import JsonResponse, HttpResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.core.files.storage import default_storage
from django.core.files.base import ContentFile
from django.conf import settings
from django.db import models
from openai import OpenAI
import json
import hashlib
import random
import string
import requests
import os
from datetime import datetime
from .models import User, ChatMessage, Task, StudyPartner, StudyStat, Topic, TopicComment, Group, GroupMember, GroupMessage, UploadedFile, Notification
from .library_score import calculate_single_user_score, calculate_partner_score_similarity


def index(request):
    return render(request, 'index.html')


def dashboard(request):
    return render(request, 'dashboard.html')


def find_partner(request):
    return render(request, 'find_partner.html')


def study_partner(request):
    return render(request, 'study_partner.html')


def my_group(request):
    return render(request, 'my_group.html')


def post_square(request):
    return render(request, 'post_square.html')


def growth_track(request):
    return render(request, 'growth_track.html')


def resource_station(request):
    return render(request, 'resource_station.html')


def settings_view(request):
    return render(request, 'settings.html')


def resource_explore(request):
    return render(request, 'resource_explore.html')


def login_view(request):
    return render(request, 'login.html')


def register_step1(request):
    return render(request, 'register_step1.html')


def register_step2(request):
    return render(request, 'register_step2.html')


def register_step3(request):
    return render(request, 'register_step3.html')


def help_guide(request):
    return render(request, 'help_guide.html')


def help_faq(request):
    return render(request, 'help_faq.html')


def help_feedback(request):
    return render(request, 'help_feedback.html')


def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()


def generate_invite_code():
    return ''.join(random.choices(string.ascii_uppercase + string.digits, k=8))


@csrf_exempt
@require_http_methods(["POST"])
def api_login(request):
    try:
        data = json.loads(request.body)
        phone = data.get('phone', '')
        password = data.get('password', '')

        if not phone or not password:
            return JsonResponse({
                'success': False,
                'message': '请输入手机号和密码'
            })

        try:
            user = User.objects.get(phone=phone)
        except User.DoesNotExist:
            return JsonResponse({
                'success': False,
                'message': '用户不存在'
            })

        if user.password != hash_password(password):
            return JsonResponse({
                'success': False,
                'message': '密码错误'
            })

        request.session['user_id'] = user.id
        request.session['user_nickname'] = user.nickname

        return JsonResponse({
            'success': True,
            'message': '登录成功',
            'user': {
                'id': user.id,
                'nickname': user.nickname,
                'phone': user.phone,
                'status': user.status,
                'avatar': user.avatar,
                'student_id': user.student_id,
                'real_name': user.real_name,
                'major': user.major,
                'college': user.college,
            }
        })

    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': f'登录失败: {str(e)}'
        })


@csrf_exempt
@require_http_methods(["POST"])
def api_register(request):
    try:
        data = json.loads(request.body)

        nickname = data.get('nickname', '')
        phone = data.get('phone', '')
        password = data.get('password', '')
        email = data.get('email', '')

        student_id = data.get('studentId', '')
        real_name = data.get('realName', '')
        major = data.get('majorText', '')
        college = data.get('collegeText', '')

        study_time_type = data.get('studyTimeType', '')
        study_pace = data.get('studyPace', '')
        current_goal = data.get('currentGoal', '')
        daily_study_duration = data.get('dailyStudyDuration', '')
        mbti = data.get('mbti', '')
        future_plan = data.get('futurePlan', '')

        if not nickname or not phone or not password:
            return JsonResponse({
                'success': False,
                'message': '请填写完整的账号信息'
            })

        if User.objects.filter(phone=phone).exists():
            return JsonResponse({
                'success': False,
                'message': '该手机号已被注册'
            })

        partner_score = 0.0
        if student_id:
            try:
                partner_score = calculate_single_user_score(int(student_id))
            except:
                partner_score = 0.0

        user = User.objects.create(
            nickname=nickname,
            email=email,
            password=hash_password(password),
            phone=phone,
            student_id=student_id,
            real_name=real_name,
            major=major,
            college=college,
            study_time_type=study_time_type,
            study_pace=study_pace,
            current_goal=current_goal,
            daily_study_duration=daily_study_duration,
            mbti=mbti,
            future_plan=future_plan,
            status='学习中',
            partner_score=partner_score
        )

        return JsonResponse({
            'success': True,
            'message': '注册成功',
            'user': {
                'id': user.id,
                'nickname': user.nickname,
                'phone': user.phone
            }
        })

    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': f'注册失败: {str(e)}'
        })


@csrf_exempt
@require_http_methods(["GET"])
def api_get_user_info(request):
    user_id = request.session.get('user_id')

    if not user_id:
        return JsonResponse({
            'success': False,
            'message': '未登录'
        })

    try:
        user = User.objects.get(id=user_id)
        return JsonResponse({
            'success': True,
            'user': {
                'id': user.id,
                'nickname': user.nickname,
                'phone': user.phone,
                'status': user.status,
                'avatar': user.avatar,
                'student_id': user.student_id,
                'real_name': user.real_name,
                'major': user.major,
                'college': user.college,
                'study_time_type': user.study_time_type,
                'study_pace': user.study_pace,
                'current_goal': user.current_goal,
                'daily_study_duration': user.daily_study_duration,
                'mbti': user.mbti,
                'future_plan': user.future_plan,
                'points': user.points,
                'partner_score': user.partner_score,
                'is_hidden': user.is_hidden,
                'friend_only': user.friend_only,
                'library_data_enabled': user.library_data_enabled,
            }
        })
    except User.DoesNotExist:
        return JsonResponse({
            'success': False,
            'message': '用户不存在'
        })


@csrf_exempt
@require_http_methods(["POST"])
def api_update_user(request):
    user_id = request.session.get('user_id')

    if not user_id:
        return JsonResponse({
            'success': False,
            'message': '未登录'
        })

    try:
        user = User.objects.get(id=user_id)
        data = json.loads(request.body)

        if 'nickname' in data:
            user.nickname = data['nickname']
        if 'status' in data:
            user.status = data['status']
        if 'avatar' in data:
            user.avatar = data['avatar']
        if 'phone' in data:
            user.phone = data['phone']
        if 'major' in data:
            user.major = data['major']
        if 'college' in data:
            user.college = data['college']
        if 'email' in data:
            user.email = data['email']
        if 'student_id' in data:
            user.student_id = data['student_id']
        if 'real_name' in data:
            user.real_name = data['real_name']
        if 'study_time_type' in data:
            user.study_time_type = data['study_time_type']
        if 'study_pace' in data:
            user.study_pace = data['study_pace']
        if 'current_goal' in data:
            user.current_goal = data['current_goal']
        if 'daily_study_duration' in data:
            user.daily_study_duration = data['daily_study_duration']
        if 'mbti' in data:
            user.mbti = data['mbti']
        if 'future_plan' in data:
            user.future_plan = data['future_plan']
        if 'is_hidden' in data:
            user.is_hidden = data['is_hidden']
        if 'friend_only' in data:
            user.friend_only = data['friend_only']
        if 'library_data_enabled' in data:
            library_data_changed = user.library_data_enabled != data['library_data_enabled']
            user.library_data_enabled = data['library_data_enabled']
            
            if library_data_changed and not user.library_data_enabled:
                user.partner_score = max(0, user.partner_score - 80)
                user.save()
                return JsonResponse({
                    'success': True,
                    'message': '已关闭高安全社交计划，搭子评分已调整',
                    'user': {
                        'id': user.id,
                        'nickname': user.nickname,
                        'phone': user.phone,
                        'status': user.status,
                        'avatar': user.avatar,
                        'student_id': user.student_id,
                        'real_name': user.real_name,
                        'major': user.major,
                        'college': user.college,
                        'study_time_type': user.study_time_type,
                        'study_pace': user.study_pace,
                        'current_goal': user.current_goal,
                        'daily_study_duration': user.daily_study_duration,
                        'mbti': user.mbti,
                        'future_plan': user.future_plan,
                        'points': user.points,
                        'partner_score': user.partner_score,
                        'is_hidden': user.is_hidden,
                        'friend_only': user.friend_only,
                        'library_data_enabled': user.library_data_enabled,
                    }
                })

        user.save()

        return JsonResponse({
            'success': True,
            'message': '更新成功',
            'user': {
                'id': user.id,
                'nickname': user.nickname,
                'status': user.status,
                'avatar': user.avatar,
                'phone': user.phone,
                'student_id': user.student_id,
                'real_name': user.real_name,
                'major': user.major,
                'college': user.college,
                'study_time_type': user.study_time_type,
                'study_pace': user.study_pace,
                'current_goal': user.current_goal,
                'daily_study_duration': user.daily_study_duration,
                'mbti': user.mbti,
                'future_plan': user.future_plan,
                'points': user.points,
                'partner_score': user.partner_score,
                'is_hidden': user.is_hidden,
                'friend_only': user.friend_only,
                'library_data_enabled': user.library_data_enabled,
            }
        })

    except User.DoesNotExist:
        return JsonResponse({
            'success': False,
            'message': '用户不存在'
        })


@csrf_exempt
@require_http_methods(["POST"])
def api_change_password(request):
    user_id = request.session.get('user_id')

    if not user_id:
        return JsonResponse({
            'success': False,
            'message': '未登录'
        })

    try:
        user = User.objects.get(id=user_id)
        data = json.loads(request.body)

        old_password = data.get('old_password', '')
        new_password = data.get('new_password', '')
        confirm_password = data.get('confirm_password', '')

        if not old_password or not new_password or not confirm_password:
            return JsonResponse({
                'success': False,
                'message': '请填写完整信息'
            })

        if user.password != hash_password(old_password):
            return JsonResponse({
                'success': False,
                'message': '原密码错误'
            })

        if new_password != confirm_password:
            return JsonResponse({
                'success': False,
                'message': '两次输入的密码不一致'
            })

        if len(new_password) < 6:
            return JsonResponse({
                'success': False,
                'message': '新密码长度不能少于6位'
            })

        user.password = hash_password(new_password)
        user.save()

        return JsonResponse({
            'success': True,
            'message': '密码修改成功'
        })

    except User.DoesNotExist:
        return JsonResponse({
            'success': False,
            'message': '用户不存在'
        })
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': f'修改密码失败: {str(e)}'
        })


@csrf_exempt
@require_http_methods(["POST"])
def api_logout(request):
    try:
        request.session.flush()
        return JsonResponse({
            'success': True,
            'message': '退出成功'
        })
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': f'退出失败: {str(e)}'
        })


@csrf_exempt
@require_http_methods(["GET"])
def api_get_tasks(request):
    user_id = request.session.get('user_id')

    if not user_id:
        return JsonResponse({
            'success': False,
            'message': '未登录'
        })

    try:
        tasks = Task.objects.filter(user_id=user_id)
        task_list = []
        for task in tasks:
            task_list.append({
                'id': task.id,
                'name': task.name,
                'is_completed': task.is_completed,
                'repeat_type': task.repeat_type,
                'repeat_interval': task.repeat_interval,
                'created_at': task.created_at.strftime('%Y-%m-%d %H:%M:%S')
            })

        return JsonResponse({
            'success': True,
            'tasks': task_list
        })
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': f'获取任务失败: {str(e)}'
        })


@csrf_exempt
@require_http_methods(["POST"])
def api_add_task(request):
    user_id = request.session.get('user_id')

    if not user_id:
        return JsonResponse({
            'success': False,
            'message': '未登录'
        })

    try:
        data = json.loads(request.body)
        name = data.get('name', '')
        repeat_type = data.get('repeat_type', 'once')
        repeat_interval = data.get('repeat_interval', 1)

        if not name:
            return JsonResponse({
                'success': False,
                'message': '请输入任务名称'
            })

        task = Task.objects.create(
            user_id=user_id,
            name=name,
            repeat_type=repeat_type,
            repeat_interval=repeat_interval
        )

        return JsonResponse({
            'success': True,
            'message': '任务添加成功',
            'task': {
                'id': task.id,
                'name': task.name,
                'is_completed': task.is_completed,
                'repeat_type': task.repeat_type,
                'repeat_interval': task.repeat_interval,
                'created_at': task.created_at.strftime('%Y-%m-%d %H:%M:%S')
            }
        })
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': f'添加任务失败: {str(e)}'
        })


@csrf_exempt
@require_http_methods(["POST"])
def api_update_task(request):
    user_id = request.session.get('user_id')

    if not user_id:
        return JsonResponse({
            'success': False,
            'message': '未登录'
        })

    try:
        data = json.loads(request.body)
        task_id = data.get('id')
        is_completed = data.get('is_completed')

        if not task_id:
            return JsonResponse({
                'success': False,
                'message': '任务ID不能为空'
            })

        task = Task.objects.get(id=task_id, user_id=user_id)
        task.is_completed = is_completed
        task.save()

        return JsonResponse({
            'success': True,
            'message': '任务更新成功',
            'task': {
                'id': task.id,
                'is_completed': task.is_completed
            }
        })
    except Task.DoesNotExist:
        return JsonResponse({
            'success': False,
            'message': '任务不存在'
        })
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': f'更新任务失败: {str(e)}'
        })


@csrf_exempt
@require_http_methods(["POST"])
def api_delete_task(request):
    user_id = request.session.get('user_id')

    if not user_id:
        return JsonResponse({
            'success': False,
            'message': '未登录'
        })

    try:
        data = json.loads(request.body)
        task_id = data.get('id')

        if not task_id:
            return JsonResponse({
                'success': False,
                'message': '任务ID不能为空'
            })

        task = Task.objects.get(id=task_id, user_id=user_id)
        task.delete()

        return JsonResponse({
            'success': True,
            'message': '任务删除成功'
        })
    except Task.DoesNotExist:
        return JsonResponse({
            'success': False,
            'message': '任务不存在'
        })
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': f'删除任务失败: {str(e)}'
        })


@csrf_exempt
@require_http_methods(["GET"])
def api_get_partners_list(request):
    user_id = request.session.get('user_id')

    if not user_id:
        return JsonResponse({
            'success': False,
            'message': '未登录'
        })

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
                    'is_online': True,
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
                    'is_online': True,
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

        return JsonResponse({
            'success': True,
            'partners': partners_list,
            'pending_invites': pending_list
        })
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': f'获取学习搭子列表失败: {str(e)}'
        })


@csrf_exempt
@require_http_methods(["GET"])
def api_get_partner_detail(request, partner_id):
    user_id = request.session.get('user_id')

    if not user_id:
        return JsonResponse({
            'success': False,
            'message': '未登录'
        })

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

        return JsonResponse({
            'success': True,
            'partner': {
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
            }
        })
    except User.DoesNotExist:
        return JsonResponse({
            'success': False,
            'message': '用户不存在'
        })
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': f'获取学习搭子详情失败: {str(e)}'
        })


@csrf_exempt
@require_http_methods(["GET"])
def api_get_recommended_partners(request):
    user_id = request.session.get('user_id')

    if not user_id:
        return JsonResponse({
            'success': False,
            'message': '未登录'
        })

    try:
        current_user = User.objects.get(id=user_id)
        potential_partners = User.objects.exclude(id=user_id)

        partners_list = []
        for partner in potential_partners:
            match_rate = 0
            if partner.study_time_type == current_user.study_time_type:
                match_rate += 20
            if partner.study_pace == current_user.study_pace:
                match_rate += 20
            if partner.current_goal == current_user.current_goal:
                match_rate += 20
            if partner.daily_study_duration == current_user.daily_study_duration:
                match_rate += 20
            
            score_similarity = calculate_partner_score_similarity(current_user.partner_score, partner.partner_score)
            match_rate += score_similarity

            match_rate = min(match_rate, 100)

            partners_list.append({
                'id': partner.id,
                'nickname': partner.nickname,
                'match_rate': match_rate,
                'bio': f'{partner.major}专业，{partner.college}，{partner.current_goal}目标',
                'tags': [partner.current_goal, partner.major.split(' ')[0] if partner.major else '']
            })

        partners_list.sort(key=lambda x: x['match_rate'], reverse=True)
        partners_list = partners_list[:5]

        return JsonResponse({
            'success': True,
            'partners': partners_list
        })
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': f'获取推荐伙伴失败: {str(e)}'
        })


@csrf_exempt
@require_http_methods(["POST"])
def api_connect_partner(request):
    user_id = request.session.get('user_id')

    if not user_id:
        return JsonResponse({
            'success': False,
            'message': '未登录'
        })

    try:
        data = json.loads(request.body)
        partner_id = data.get('partner_id')

        if not partner_id:
            return JsonResponse({
                'success': False,
                'message': '伙伴ID不能为空'
            })

        existing_request = StudyPartner.objects.filter(user_id=user_id, partner_id=partner_id).first()
        if existing_request:
            return JsonResponse({
                'success': False,
                'message': '已经发送过请求'
            })

        current_user = User.objects.get(id=user_id)
        partner = User.objects.get(id=partner_id)

        match_rate = 0
        if partner.study_time_type == current_user.study_time_type:
            match_rate += 20
        if partner.study_pace == current_user.study_pace:
            match_rate += 20
        if partner.current_goal == current_user.current_goal:
            match_rate += 20
        if partner.daily_study_duration == current_user.daily_study_duration:
            match_rate += 20
        
        score_similarity = calculate_partner_score_similarity(current_user.partner_score, partner.partner_score)
        match_rate += score_similarity

        match_rate = min(match_rate, 100)

        StudyPartner.objects.create(
            user_id=user_id,
            partner_id=partner_id,
            match_rate=match_rate
        )

        
        Notification.objects.create(
            user_id=partner_id,
            category='invite',
            title=f'{current_user.nickname} 发送了学习搭子邀请',
            content=f'匹配度 {match_rate}%，快来看看吧！',
            icon='🤝',
            related_id=user_id
        )

        
        Notification.objects.create(
            user_id=user_id,
            category='invite',
            title=f'已向{partner.nickname}发出搭子邀请',
            content=f'匹配度 {match_rate}%，等待对方确认',
            icon='🤝',
            related_id=partner_id
        )

        return JsonResponse({
            'success': True,
            'message': '已向伙伴发送联系请求'
        })
    except User.DoesNotExist:
        return JsonResponse({
            'success': False,
            'message': '用户不存在'
        })
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': f'发送请求失败: {str(e)}'
        })


@csrf_exempt
@require_http_methods(["GET"])
def api_get_chat_messages(request, partner_id):
    user_id = request.session.get('user_id')

    if not user_id:
        return JsonResponse({
            'success': False,
            'message': '未登录'
        })

    try:
        messages = ChatMessage.objects.filter(
            sender_id=user_id, receiver_id=partner_id
        ) | ChatMessage.objects.filter(
            sender_id=partner_id, receiver_id=user_id
        )

        messages = messages.order_by('created_at')

        messages_list = []
        for msg in messages:
            messages_list.append({
                'id': msg.id,
                'sender_id': msg.sender_id,
                'receiver_id': msg.receiver_id,
                'content': msg.content,
                'is_read': msg.is_read,
                'created_at': msg.created_at.strftime('%Y-%m-%d %H:%M:%S'),
                'is_mine': msg.sender_id == user_id
            })

        return JsonResponse({
            'success': True,
            'messages': messages_list
        })
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': f'获取聊天消息失败: {str(e)}'
        })


@csrf_exempt
@require_http_methods(["GET"])
def api_get_pending_partner_requests(request):
    user_id = request.session.get('user_id')

    if not user_id:
        return JsonResponse({
            'success': False,
            'message': '未登录'
        })

    try:
        pending_requests = StudyPartner.objects.filter(
            partner_id=user_id, status='pending'
        ).select_related('user')

        requests_list = []
        for req in pending_requests:
            requests_list.append({
                'id': req.id,
                'from_user_id': req.user.id,
                'from_user_nickname': req.user.nickname,
                'from_user_major': req.user.major,
                'from_user_college': req.user.college,
                'match_rate': req.match_rate,
                'created_at': req.created_at.strftime('%Y-%m-%d %H:%M:%S')
            })

        return JsonResponse({
            'success': True,
            'requests': requests_list
        })
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': f'获取待处理请求失败: {str(e)}'
        })


@csrf_exempt
@require_http_methods(["POST"])
def api_respond_partner_request(request):
    user_id = request.session.get('user_id')

    if not user_id:
        return JsonResponse({
            'success': False,
            'message': '未登录'
        })

    try:
        data = json.loads(request.body)
        request_id = data.get('request_id')
        action = data.get('action')

        if not request_id or not action:
            return JsonResponse({
                'success': False,
                'message': '请求ID和操作不能为空'
            })

        if action not in ['accept', 'reject']:
            return JsonResponse({
                'success': False,
                'message': '操作无效'
            })

        try:
            partner_request = StudyPartner.objects.get(
                id=request_id, partner_id=user_id, status='pending'
            )
        except StudyPartner.DoesNotExist:
            return JsonResponse({
                'success': False,
                'message': '请求不存在或已处理'
            })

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
            return JsonResponse({
                'success': True,
                'message': '已接受请求'
            })
        else:
            partner_request.status = 'rejected'
            partner_request.save()
            return JsonResponse({
                'success': True,
                'message': '已拒绝请求'
            })
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': f'响应请求失败: {str(e)}'
        })


@csrf_exempt
@require_http_methods(["POST"])
def api_delete_partner(request, partner_id):
    user_id = request.session.get('user_id')

    if not user_id:
        return JsonResponse({
            'success': False,
            'message': '未登录'
        })

    try:
        partner_request1 = StudyPartner.objects.filter(
            user_id=user_id, partner_id=partner_id
        ).first()

        partner_request2 = StudyPartner.objects.filter(
            user_id=partner_id, partner_id=user_id
        ).first()

        if not partner_request1 and not partner_request2:
            return JsonResponse({
                'success': False,
                'message': '搭子关系不存在'
            })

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

        return JsonResponse({
            'success': True,
            'message': '已成功删除搭子'
        })
    except User.DoesNotExist:
        return JsonResponse({
            'success': False,
            'message': '用户不存在'
        })
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': f'删除搭子失败: {str(e)}'
        })


@csrf_exempt
@require_http_methods(["POST"])
def api_send_message(request):
    user_id = request.session.get('user_id')

    if not user_id:
        return JsonResponse({
            'success': False,
            'message': '未登录'
        })

    try:
        data = json.loads(request.body)
        receiver_id = data.get('receiver_id')
        content = data.get('content', '')

        if not receiver_id:
            return JsonResponse({
                'success': False,
                'message': '接收者ID不能为空'
            })

        if not content:
            return JsonResponse({
                'success': False,
                'message': '消息内容不能为空'
            })

        message = ChatMessage.objects.create(
            sender_id=user_id,
            receiver_id=receiver_id,
            content=content
        )

        sender = User.objects.get(id=user_id)
        receiver = User.objects.get(id=receiver_id)
        Notification.objects.create(
            user_id=receiver_id,
            category='message',
            icon='💬',
            title=f'{sender.nickname} 给你留言了',
            content=content[:50] + ('...' if len(content) > 50 else ''),
            related_id=message.id
        )

        return JsonResponse({
            'success': True,
            'message': '消息发送成功',
            'msg': {
                'id': message.id,
                'sender_id': message.sender_id,
                'receiver_id': message.receiver_id,
                'content': message.content,
                'is_read': message.is_read,
                'created_at': message.created_at.strftime('%Y-%m-%d %H:%M:%S'),
                'is_mine': True
            }
        })
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': f'发送消息失败: {str(e)}'
        })


@csrf_exempt
@require_http_methods(["GET"])
def api_get_recent_chats(request):
    user_id = request.session.get('user_id')

    if not user_id:
        return JsonResponse({
            'success': False,
            'message': '未登录'
        })

    try:
        sent_messages = ChatMessage.objects.filter(sender_id=user_id).values('receiver_id')
        received_messages = ChatMessage.objects.filter(receiver_id=user_id).values('sender_id')

        partner_ids = set()
        for msg in sent_messages:
            partner_ids.add(msg['receiver_id'])
        for msg in received_messages:
            partner_ids.add(msg['sender_id'])

        recent_chats = []
        for partner_id in partner_ids:
            try:
                partner = User.objects.get(id=partner_id)
                last_message = ChatMessage.objects.filter(
                    sender_id=user_id, receiver_id=partner_id
                ) | ChatMessage.objects.filter(
                    sender_id=partner_id, receiver_id=user_id
                )

                last_message = last_message.order_by('-created_at').first()

                unread_count = ChatMessage.objects.filter(
                    sender_id=partner_id, receiver_id=user_id, is_read=False
                ).count()

                recent_chats.append({
                    'partner_id': partner.id,
                    'nickname': partner.nickname,
                    'avatar': partner.avatar,
                    'status': partner.status,
                    'last_message': last_message.content if last_message else '',
                    'last_message_time': last_message.created_at.strftime('%Y-%m-%d %H:%M:%S') if last_message else '',
                    'unread_count': unread_count
                })
            except User.DoesNotExist:
                continue

        recent_chats.sort(key=lambda x: x['last_message_time'], reverse=True)

        return JsonResponse({
            'success': True,
            'recent_chats': recent_chats
        })
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': f'获取最近聊天失败: {str(e)}'
        })


@csrf_exempt
@require_http_methods(["POST"])
def api_mark_messages_read(request):
    user_id = request.session.get('user_id')

    if not user_id:
        return JsonResponse({
            'success': False,
            'message': '未登录'
        })

    try:
        data = json.loads(request.body)
        partner_id = data.get('partner_id')

        if not partner_id:
            return JsonResponse({
                'success': False,
                'message': '伙伴ID不能为空'
            })

        ChatMessage.objects.filter(
            sender_id=partner_id, receiver_id=user_id, is_read=False
        ).update(is_read=True)

        return JsonResponse({
            'success': True,
            'message': '消息已标记为已读'
        })
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': f'标记消息已读失败: {str(e)}'
        })


@csrf_exempt
@require_http_methods(["GET"])
def api_get_study_stats(request):
    user_id = request.session.get('user_id')

    if not user_id:
        return JsonResponse({
            'success': False,
            'message': '未登录'
        })

    try:
        study_stat, created = StudyStat.objects.get_or_create(user_id=user_id)

        return JsonResponse({
            'success': True,
            'stats': {
                'week_study_hours': study_stat.week_study_hours,
                'completed_tasks': study_stat.completed_tasks,
                'consecutive_checkins': study_stat.consecutive_checkins,
                'partner_interactions': study_stat.partner_interactions
            }
        })
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': f'获取学习统计失败: {str(e)}'
        })


@csrf_exempt
@require_http_methods(["POST"])
def api_add_focus_time(request):
    user_id = request.session.get('user_id')

    if not user_id:
        return JsonResponse({
            'success': False,
            'message': '未登录'
        })

    try:
        data = json.loads(request.body)
        focus_minutes = data.get('minutes', 0)

        if focus_minutes <= 0:
            return JsonResponse({
                'success': False,
                'message': '专注时长必须大于0'
            })

        user = User.objects.get(id=user_id)
        today = datetime.now().date()

        if user.last_points_update != today:
            user.daily_upload_points = 0
            user.daily_focus_points = 0
            user.last_points_update = today

        points_earned = 0
        max_daily_focus = 10
        points_per_10_minutes = 0.5

        possible_points = (focus_minutes // 10) * points_per_10_minutes
        available_points = max_daily_focus - user.daily_focus_points
        points_earned = min(possible_points, available_points)

        if points_earned > 0:
            user.points = int(user.points + points_earned)
            user.daily_focus_points += points_earned
            Notification.objects.create(
                user_id=user_id,
                category='focus',
                title='专注时间奖励',
                content=f'专注{focus_minutes}分钟，获得积分+{points_earned}',
                icon='',
                related_id=0
            )

        user.save()

        study_stat, created = StudyStat.objects.get_or_create(user_id=user_id)
        study_stat.week_study_hours += focus_minutes / 60
        study_stat.save()

        message = '专注时长记录成功'
        if points_earned > 0:
            message = f'专注奖励！积分+{points_earned}'

        return JsonResponse({
            'success': True,
            'message': message,
            'points_earned': points_earned,
            'total_points': user.points,
            'daily_focus_points_remaining': max_daily_focus - user.daily_focus_points
        })
    except json.JSONDecodeError:
        return JsonResponse({
            'success': False,
            'message': '请求数据格式错误'
        })
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': f'记录专注时长失败: {str(e)}'
        })


@csrf_exempt
@require_http_methods(["GET"])
def api_get_topics(request):
    try:
        topics = Topic.objects.filter(status='approved').order_by('-participant_count')[:5]
        topics_list = []
        rank = 1
        for topic in topics:
            topics_list.append({
                'id': topic.id,
                'title': topic.title,
                'participant_count': topic.participant_count,
                'rank': rank
            })
            rank += 1

        return JsonResponse({
            'success': True,
            'topics': topics_list
        })
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': f'获取话题失败: {str(e)}'
        })


@csrf_exempt
@require_http_methods(["GET"])
def api_get_topic_detail(request, topic_id):
    user_id = request.session.get('user_id')

    try:
        topic = Topic.objects.get(id=topic_id, status='approved')
        comments = TopicComment.objects.filter(topic_id=topic_id).order_by('created_at')

        comments_list = []
        for comment in comments:
            comments_list.append({
                'id': comment.id,
                'user_id': comment.user_id,
                'user_nickname': comment.user.nickname,
                'user_avatar': comment.user.avatar,
                'content': comment.content,
                'created_at': comment.created_at.strftime('%Y-%m-%d %H:%M:%S')
            })

        return JsonResponse({
            'success': True,
            'topic': {
                'id': topic.id,
                'title': topic.title,
                'participant_count': topic.participant_count,
                'rank': topic.topic_rank,
                'created_at': topic.created_at.strftime('%Y-%m-%d %H:%M:%S')
            },
            'comments': comments_list
        })
    except Topic.DoesNotExist:
        return JsonResponse({
            'success': False,
            'message': '话题不存在'
        })
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': f'获取话题详情失败: {str(e)}'
        })


@csrf_exempt
@require_http_methods(["POST"])
def api_add_topic_comment(request, topic_id):
    user_id = request.session.get('user_id')

    if not user_id:
        return JsonResponse({
            'success': False,
            'message': '未登录'
        })

    try:
        data = json.loads(request.body)
        content = data.get('content', '').strip()

        if not content:
            return JsonResponse({
                'success': False,
                'message': '评论内容不能为空'
            })

        topic = Topic.objects.get(id=topic_id, status='approved')
        user = User.objects.get(id=user_id)

        comment = TopicComment.objects.create(
            topic_id=topic_id,
            user_id=user_id,
            content=content
        )

        unique_participants = TopicComment.objects.filter(topic_id=topic_id).values('user_id').distinct().count()
        topic.participant_count = unique_participants
        topic.save()

        return JsonResponse({
            'success': True,
            'message': '评论成功',
            'comment': {
                'id': comment.id,
                'user_id': user.id,
                'user_nickname': user.nickname,
                'user_avatar': user.avatar,
                'content': comment.content,
                'created_at': comment.created_at.strftime('%Y-%m-%d %H:%M:%S')
            },
            'participant_count': topic.participant_count
        })
    except Topic.DoesNotExist:
        return JsonResponse({
            'success': False,
            'message': '话题不存在'
        })
    except User.DoesNotExist:
        return JsonResponse({
            'success': False,
            'message': '用户不存在'
        })
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': f'评论失败: {str(e)}'
        })


@csrf_exempt
@require_http_methods(["POST"])
def api_create_topic(request):
    user_id = request.session.get('user_id')

    if not user_id:
        return JsonResponse({
            'success': False,
            'message': '未登录'
        })

    try:
        data = json.loads(request.body)
        title = data.get('title', '').strip()

        if not title:
            return JsonResponse({
                'success': False,
                'message': '话题标题不能为空'
            })

        if len(title) > 15:
            return JsonResponse({
                'success': False,
                'message': '话题标题不能超过15个字'
            })

        user = User.objects.get(id=user_id)

        max_rank = Topic.objects.filter(status='approved').order_by('-topic_rank').first()
        new_rank = (max_rank.topic_rank + 1) if max_rank else 1

        topic = Topic.objects.create(
            title=title,
            creator_id=user_id,
            status='pending',
            topic_rank=new_rank
        )

        return JsonResponse({
            'success': True,
            'message': '话题已提交，等待管理员审核'
        })
    except User.DoesNotExist:
        return JsonResponse({
            'success': False,
            'message': '用户不存在'
        })
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': f'创建话题失败: {str(e)}'
        })


@csrf_exempt
@require_http_methods(["GET"])
def api_get_pending_topics(request):
    user_id = request.session.get('user_id')

    if not user_id:
        return JsonResponse({
            'success': False,
            'message': '未登录'
        })

    try:
        topics = Topic.objects.filter(status='pending').order_by('-created_at')
        topics_list = []
        for topic in topics:
            topics_list.append({
                'id': topic.id,
                'title': topic.title,
                'creator_nickname': topic.creator.nickname if topic.creator else '未知',
                'created_at': topic.created_at.strftime('%Y-%m-%d %H:%M:%S')
            })

        return JsonResponse({
            'success': True,
            'topics': topics_list
        })
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': f'获取待审核话题失败: {str(e)}'
        })


@csrf_exempt
@require_http_methods(["POST"])
def api_approve_topic(request):
    user_id = request.session.get('user_id')

    if not user_id:
        return JsonResponse({
            'success': False,
            'message': '未登录'
        })

    try:
        data = json.loads(request.body)
        topic_id = data.get('topic_id')

        if not topic_id:
            return JsonResponse({
                'success': False,
                'message': '话题ID不能为空'
            })

        topic = Topic.objects.get(id=topic_id, status='pending')
        topic.status = 'approved'
        topic.save()

        return JsonResponse({
            'success': True,
            'message': '话题已审核通过'
        })
    except Topic.DoesNotExist:
        return JsonResponse({
            'success': False,
            'message': '话题不存在或已审核'
        })
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': f'审核话题失败: {str(e)}'
        })


@csrf_exempt
@require_http_methods(["POST"])
def api_reject_topic(request):
    user_id = request.session.get('user_id')

    if not user_id:
        return JsonResponse({
            'success': False,
            'message': '未登录'
        })

    try:
        data = json.loads(request.body)
        topic_id = data.get('topic_id')

        if not topic_id:
            return JsonResponse({
                'success': False,
                'message': '话题ID不能为空'
            })

        topic = Topic.objects.get(id=topic_id, status='pending')
        topic.status = 'rejected'
        topic.save()

        return JsonResponse({
            'success': True,
            'message': '话题已拒绝'
        })
    except Topic.DoesNotExist:
        return JsonResponse({
            'success': False,
            'message': '话题不存在或已审核'
        })
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': f'审核话题失败: {str(e)}'
        })


@csrf_exempt
@require_http_methods(["POST"])
def api_update_partner_score(request):
    user_id = request.session.get('user_id')

    if not user_id:
        return JsonResponse({
            'success': False,
            'message': '未登录'
        })

    try:
        data = json.loads(request.body)
        target_user_id = data.get('user_id')
        score_change = data.get('score_change', 0)

        if not target_user_id:
            return JsonResponse({
                'success': False,
                'message': '用户ID不能为空'
            })

        user = User.objects.get(id=target_user_id)
        user.partner_score += score_change
        user.save()

        return JsonResponse({
            'success': True,
            'message': f'评分已更新，当前评分: {user.partner_score}',
            'new_score': user.partner_score
        })
    except User.DoesNotExist:
        return JsonResponse({
            'success': False,
            'message': '用户不存在'
        })
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': f'更新评分失败: {str(e)}'
        })


@csrf_exempt
@require_http_methods(["GET"])
def api_get_my_groups(request):
    user_id = request.session.get('user_id')

    if not user_id:
        return JsonResponse({
            'success': False,
            'message': '未登录'
        })

    try:
        memberships = GroupMember.objects.filter(user_id=user_id, status='accepted').select_related('group')
        pending_applications = GroupMember.objects.filter(user_id=user_id, status='pending').select_related('group')
        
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

        return JsonResponse({
            'success': True,
            'groups': groups_list,
            'pending_applications': pending_list
        })
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': f'获取我的小组失败: {str(e)}'
        })


@csrf_exempt
@require_http_methods(["GET"])
def api_get_group_detail(request, group_id):
    user_id = request.session.get('user_id')

    if not user_id:
        return JsonResponse({
            'success': False,
            'message': '未登录'
        })

    try:
        group = Group.objects.get(id=group_id)
        member_count = GroupMember.objects.filter(group_id=group.id, status='accepted').count()

        is_member = GroupMember.objects.filter(
            group_id=group_id, user_id=user_id, status='accepted'
        ).exists()

        if not is_member:
            return JsonResponse({
                'success': False,
                'message': '您不是该小组的成员'
            })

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

        return JsonResponse({
            'success': True,
            'group': {
                'id': group.id,
                'name': group.name,
                'description': group.description,
                'invite_code': group.invite_code,
                'discussion_topic': group.discussion_topic,
                'notice': group.notice,
                'progress': group.progress,
                'max_members': group.max_members,
                'member_count': member_count,
                'owner_id': group.owner_id,
                'members': members_list,
                'created_at': group.created_at.strftime('%Y-%m-%d %H:%M:%S')
            }
        })
    except Group.DoesNotExist:
        return JsonResponse({
            'success': False,
            'message': '小组不存在'
        })
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': f'获取小组详情失败: {str(e)}'
        })


@csrf_exempt
@require_http_methods(["POST"])
def api_create_group(request):
    user_id = request.session.get('user_id')

    if not user_id:
        return JsonResponse({
            'success': False,
            'message': '未登录'
        })

    try:
        data = json.loads(request.body)
        name = data.get('name', '')
        description = data.get('description', '')
        discussion_topic = data.get('discussion_topic', '')
        max_members = data.get('max_members', 10)

        if not name:
            return JsonResponse({
                'success': False,
                'message': '请输入小组名称'
            })

        invite_code = generate_invite_code()
        while Group.objects.filter(invite_code=invite_code).exists():
            invite_code = generate_invite_code()

        group = Group.objects.create(
            name=name,
            description=description,
            invite_code=invite_code,
            owner_id=user_id,
            discussion_topic=discussion_topic,
            max_members=max_members
        )

        GroupMember.objects.create(
            group_id=group.id,
            user_id=user_id,
            role='owner',
            status='accepted'
        )

        return JsonResponse({
            'success': True,
            'message': '小组创建成功',
            'group': {
                'id': group.id,
                'name': group.name,
                'invite_code': group.invite_code
            }
        })
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': f'创建小组失败: {str(e)}'
        })


@csrf_exempt
@require_http_methods(["POST"])
def api_join_group(request):
    user_id = request.session.get('user_id')

    if not user_id:
        return JsonResponse({
            'success': False,
            'message': '未登录'
        })

    try:
        data = json.loads(request.body)
        invite_code = data.get('invite_code', '')

        if not invite_code:
            return JsonResponse({
                'success': False,
                'message': '请输入邀请码'
            })

        try:
            group = Group.objects.get(invite_code=invite_code)
        except Group.DoesNotExist:
            return JsonResponse({
                'success': False,
                'message': '邀请码无效'
            })

        existing = GroupMember.objects.filter(group_id=group.id, user_id=user_id).first()
        if existing:
            if existing.status == 'accepted':
                return JsonResponse({
                    'success': False,
                    'message': '您已经是该小组的成员'
                })
            elif existing.status == 'pending':
                return JsonResponse({
                    'success': False,
                    'message': '您已经申请过加入该小组，请等待审核'
                })

        member_count = GroupMember.objects.filter(group_id=group.id, status='accepted').count()
        if member_count >= group.max_members:
            return JsonResponse({
                'success': False,
                'message': '小组已满员'
            })

        GroupMember.objects.create(
            group_id=group.id,
            user_id=user_id,
            role='member',
            status='pending'
        )

        current_user = User.objects.get(id=user_id)
        Notification.objects.create(
            user_id=group.owner_id,
            category='group',
            icon='',
            title=f'{current_user.nickname} 申请加入{group.name}',
            content='请及时审核申请',
            related_id=group.id
        )

        return JsonResponse({
            'success': True,
            'message': '加入申请已提交，请等待审核'
        })
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': f'加入小组失败: {str(e)}'
        })


@csrf_exempt
@require_http_methods(["POST"])
def api_apply_group(request):
    user_id = request.session.get('user_id')

    if not user_id:
        return JsonResponse({
            'success': False,
            'message': '未登录'
        })

    try:
        data = json.loads(request.body)
        group_id = data.get('group_id')

        if not group_id:
            return JsonResponse({
                'success': False,
                'message': '小组ID不能为空'
            })

        try:
            group = Group.objects.get(id=group_id)
        except Group.DoesNotExist:
            return JsonResponse({
                'success': False,
                'message': '小组不存在'
            })

        existing = GroupMember.objects.filter(group_id=group.id, user_id=user_id).first()
        if existing:
            if existing.status == 'accepted':
                return JsonResponse({
                    'success': False,
                    'message': '您已经是该小组的成员'
                })
            elif existing.status == 'pending':
                return JsonResponse({
                    'success': False,
                    'message': '您已经申请过加入该小组，请等待审核'
                })

        member_count = GroupMember.objects.filter(group_id=group.id, status='accepted').count()
        if member_count >= group.max_members:
            return JsonResponse({
                'success': False,
                'message': '小组已满员'
            })

        GroupMember.objects.create(
            group_id=group.id,
            user_id=user_id,
            role='member',
            status='pending'
        )

        return JsonResponse({
            'success': True,
            'message': '加入申请已提交，请等待审核'
        })
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': f'加入小组失败: {str(e)}'
        })


@csrf_exempt
@require_http_methods(["POST"])
def api_leave_group(request):
    user_id = request.session.get('user_id')

    if not user_id:
        return JsonResponse({
            'success': False,
            'message': '未登录'
        })

    try:
        data = json.loads(request.body)
        group_id = data.get('group_id')

        if not group_id:
            return JsonResponse({
                'success': False,
                'message': '小组ID不能为空'
            })

        membership = GroupMember.objects.get(group_id=group_id, user_id=user_id)

        if membership.role == 'owner':
            return JsonResponse({
                'success': False,
                'message': '创建者不能退出小组，请先转让组长权限'
            })

        membership.delete()

        return JsonResponse({
            'success': True,
            'message': '已退出小组'
        })
    except GroupMember.DoesNotExist:
        return JsonResponse({
            'success': False,
            'message': '您不是该小组的成员'
        })
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': f'退出小组失败: {str(e)}'
        })


@csrf_exempt
@require_http_methods(["GET"])
def api_get_group_messages(request, group_id):
    user_id = request.session.get('user_id')

    if not user_id:
        return JsonResponse({
            'success': False,
            'message': '未登录'
        })

    try:
        is_member = GroupMember.objects.filter(
            group_id=group_id, user_id=user_id, status='accepted'
        ).exists()

        if not is_member:
            return JsonResponse({
                'success': False,
                'message': '您不是该小组的成员'
            })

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
                'is_mine': msg.sender_id == user_id
            })

        return JsonResponse({
            'success': True,
            'messages': messages_list
        })
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': f'获取小组消息失败: {str(e)}'
        })


@csrf_exempt
@require_http_methods(["GET"])
def api_get_posts(request):
    user_id = request.session.get('user_id')
    
    if not user_id:
        return JsonResponse({
            'success': False,
            'message': '未登录'
        })

    try:
        post_type = request.GET.get('type', 'all')
        keyword = request.GET.get('keyword', '')
        
        posts = []
        
        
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
        
        
        if post_type == 'all' or post_type == 'group':
            groups = Group.objects.filter(
                max_members__gt=2
            ).exclude(id__in=joined_group_ids)
            
            if keyword:
                groups = groups.filter(name__icontains=keyword) | groups.filter(description__icontains=keyword)
            
            for group in groups:
                member_count = GroupMember.objects.filter(group_id=group.id, status='accepted').count()
                is_joined = group.id in joined_group_ids
                has_applied = GroupMember.objects.filter(group_id=group.id, user_id=user_id, status='pending').exists()
                progress = member_count / group.max_members if group.max_members > 0 else 0
                
                posts.append({
                    'id': group.id,
                    'name': group.name,
                    'description': group.description or '',
                    'member_count': member_count,
                    'max_members': group.max_members,
                    'is_joined': is_joined,
                    'has_applied': has_applied,
                    'type': 'group',
                    'progress': progress,
                    'created_at': group.created_at.strftime('%Y-%m-%d %H:%M:%S')
                })
        
        
        if post_type == 'all' or post_type == 'partner':
            users = User.objects.filter(
                is_hidden=False,
                friend_only=False
            ).exclude(id=user_id).exclude(id__in=partner_user_ids)
            
            if keyword:
                users = users.filter(nickname__icontains=keyword) | users.filter(major__icontains=keyword) | users.filter(college__icontains=keyword)
            
            for user in users:
                has_sent_request = StudyPartner.objects.filter(user_id=user_id, partner_id=user.id).exists()
                has_received_request = StudyPartner.objects.filter(user_id=user.id, partner_id=user_id).exists()
                
                desc_parts = []
                if user.major:
                    desc_parts.append(user.major)
                if user.college:
                    desc_parts.append(user.college)
                desc_parts.append(user.current_goal or "未设置目标")
                description = ' · '.join(desc_parts) if desc_parts else '未设置信息'
                
                posts.append({
                    'id': user.id,
                    'name': user.nickname,
                    'description': description,
                    'member_count': 1,
                    'max_members': 2,
                    'is_joined': False,
                    'has_applied': has_sent_request or has_received_request,
                    'type': 'partner',
                    'progress': 0.5,
                    'created_at': user.created_at.strftime('%Y-%m-%d %H:%M:%S'),
                    'partner_score': user.partner_score,
                    'major': user.major,
                    'college': user.college,
                    'study_time_type': user.study_time_type,
                    'study_pace': user.study_pace,
                    'current_goal': user.current_goal,
                    'daily_study_duration': user.daily_study_duration
                })
        
        
        if post_type == 'virtual':
            groups = Group.objects.all().exclude(id__in=joined_group_ids)
            
            if keyword:
                groups = groups.filter(name__icontains=keyword) | groups.filter(description__icontains=keyword)
            
            for group in groups:
                member_count = GroupMember.objects.filter(group_id=group.id, status='accepted').count()
                is_joined = group.id in joined_group_ids
                has_applied = GroupMember.objects.filter(group_id=group.id, user_id=user_id, status='pending').exists()
                progress = member_count / group.max_members if group.max_members > 0 else 0
                
                posts.append({
                    'id': group.id,
                    'name': group.name,
                    'description': group.description or '',
                    'member_count': member_count,
                    'max_members': group.max_members,
                    'is_joined': is_joined,
                    'has_applied': has_applied,
                    'type': 'group',
                    'progress': progress,
                    'created_at': group.created_at.strftime('%Y-%m-%d %H:%M:%S')
                })
        
        if post_type == 'near':
            posts = [p for p in posts if p['progress'] >= 0.7]
        
        posts.sort(key=lambda x: x['progress'], reverse=True)
        
        return JsonResponse({
            'success': True,
            'posts': posts
        })
    except Exception as e:
        import traceback
        return JsonResponse({
            'success': False,
            'message': f'获取帖子失败: {str(e)}\n{traceback.format_exc()}'
        })


@csrf_exempt
@require_http_methods(["POST"])
def api_send_group_message(request):
    user_id = request.session.get('user_id')

    if not user_id:
        return JsonResponse({
            'success': False,
            'message': '未登录'
        })

    try:
        data = json.loads(request.body)
        group_id = data.get('group_id')
        content = data.get('content', '')

        if not group_id:
            return JsonResponse({
                'success': False,
                'message': '小组ID不能为空'
            })

        if not content:
            return JsonResponse({
                'success': False,
                'message': '消息内容不能为空'
            })

        is_member = GroupMember.objects.filter(
            group_id=group_id, user_id=user_id, status='accepted'
        ).exists()

        if not is_member:
            return JsonResponse({
                'success': False,
                'message': '您不是该小组的成员'
            })

        message = GroupMessage.objects.create(
            group_id=group_id,
            sender_id=user_id,
            content=content
        )

        sender = User.objects.get(id=user_id)

        return JsonResponse({
            'success': True,
            'message': '消息发送成功',
            'msg': {
                'id': message.id,
                'sender_id': message.sender_id,
                'sender_nickname': sender.nickname,
                'sender_avatar': sender.avatar,
                'content': message.content,
                'created_at': message.created_at.strftime('%Y-%m-%d %H:%M:%S'),
                'is_mine': True
            }
        })
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': f'发送消息失败: {str(e)}'
        })


QIANWEN_API_KEY = 'sk-2c4ac86c9f2445bd82270da0f3ee932a'


def call_qianwen_api(prompt):
    client = OpenAI(
        api_key=QIANWEN_API_KEY,
        base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
    )
    
    try:
        response = client.chat.completions.create(
            model="qwen-plus",
            messages=[{"role": "user", "content": prompt}]
        )
        return response.choices[0].message.content
    except Exception as e:
        return f'AI请求失败: {str(e)}'


@csrf_exempt
@require_http_methods(["POST"])
def api_send_ai_message(request):
    user_id = request.session.get('user_id')

    if not user_id:
        return JsonResponse({
            'success': False,
            'message': '未登录'
        })

    try:
        data = json.loads(request.body)
        partner_id = data.get('partner_id')
        content = data.get('content', '')

        if not partner_id:
            return JsonResponse({
                'success': False,
                'message': '伙伴ID不能为空'
            })

        if not content:
            return JsonResponse({
                'success': False,
                'message': '消息内容不能为空'
            })

        user = User.objects.get(id=user_id)
        partner = User.objects.get(id=partner_id)

        ChatMessage.objects.create(
            sender_id=user_id,
            receiver_id=partner_id,
            content=content
        )

        ai_response = call_qianwen_api(content)

        ChatMessage.objects.create(
            sender_id=user_id,
            receiver_id=partner_id,
            content=f'🤖 {ai_response}',
            is_read=True
        )

        messages = ChatMessage.objects.filter(
            sender_id=user_id, receiver_id=partner_id
        ) | ChatMessage.objects.filter(
            sender_id=partner_id, receiver_id=user_id
        )
        messages = messages.order_by('created_at')

        messages_list = []
        for msg in messages:
            messages_list.append({
                'id': msg.id,
                'sender_id': msg.sender_id,
                'receiver_id': msg.receiver_id,
                'content': msg.content,
                'is_read': msg.is_read,
                'created_at': msg.created_at.strftime('%Y-%m-%d %H:%M:%S'),
                'is_mine': msg.sender_id == user_id,
                'is_ai': msg.content.startswith('🤖 ')
            })

        return JsonResponse({
            'success': True,
            'message': '消息发送成功',
            'messages': messages_list
        })
    except User.DoesNotExist:
        return JsonResponse({
            'success': False,
            'message': '用户不存在'
        })
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': f'发送消息失败: {str(e)}'
        })


@csrf_exempt
@require_http_methods(["POST"])
def api_upload_file(request):
    user_id = request.session.get('user_id')

    if not user_id:
        return JsonResponse({
            'success': False,
            'message': '未登录'
        })

    try:
        if 'file' not in request.FILES:
            return JsonResponse({
                'success': False,
                'message': '请选择要上传的文件'
            })

        file = request.FILES['file']
        description = request.POST.get('description', '')
        is_public = request.POST.get('is_public', 'false').lower() == 'true'

        
        MAX_PERSONAL_STORAGE = 500 * 1024 * 1024  

        if not is_public:
            
            user_files = UploadedFile.objects.filter(user_id=user_id, is_public=False)
            used_space = sum(f.file_size for f in user_files)

            if used_space + file.size > MAX_PERSONAL_STORAGE:
                return JsonResponse({
                    'success': False,
                    'message': f'个人云盘空间不足！当前已使用 {used_space / (1024 * 1024):.1f}MB，限制为500MB'
                })

        file_type = file.content_type.split('/')[0] if '/' in file.content_type else 'other'

        import os
        from django.conf import settings
        from django.core.files.storage import FileSystemStorage

        if is_public:
            file_dir = os.path.join('shared')
        else:
            file_dir = os.path.join('private', str(user_id))

        fs = FileSystemStorage(location=os.path.join(settings.MEDIA_ROOT, file_dir))
        filename = fs.save(file.name, file)

        uploaded_file = UploadedFile.objects.create(
            user_id=user_id,
            file=os.path.join(file_dir, filename),
            filename=file.name,
            file_size=file.size,
            file_type=file_type,
            description=description,
            is_public=is_public
        )

        user = User.objects.get(id=user_id)
        today = datetime.now().date()
        
        if user.last_points_update != today:
            user.daily_upload_points = 0
            user.daily_focus_points = 0
            user.last_points_update = today
        
        points_earned = 0
        max_daily_upload = 3
        if user.daily_upload_points < max_daily_upload:
            user.points += 1
            user.daily_upload_points += 1
            points_earned = 1
            Notification.objects.create(
                user_id=user_id,
                category='upload',
                title='上传文件奖励',
                content=f'成功上传{file.name}，获得积分+{points_earned}',
                icon='',
                related_id=uploaded_file.id
            )
        
        user.save()

        message = '文件上传成功'
        if points_earned > 0:
            message = f'感谢分享！积分+{points_earned}'

        return JsonResponse({
            'success': True,
            'message': message,
            'file': {
                'id': uploaded_file.id,
                'filename': uploaded_file.filename,
                'file_size': uploaded_file.file_size,
                'file_type': uploaded_file.file_type,
                'description': uploaded_file.description,
                'url': f'/media/{uploaded_file.file.name}',
                'uploaded_at': uploaded_file.uploaded_at.strftime('%Y-%m-%d %H:%M:%S')
            },
            'points_earned': points_earned,
            'total_points': user.points
        })
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': f'文件上传失败: {str(e)}'
        })


@csrf_exempt
@require_http_methods(["GET"])
def api_get_files(request):
    user_id = request.session.get('user_id')

    if not user_id:
        return JsonResponse({
            'success': False,
            'message': '未登录'
        })

    try:
        files = UploadedFile.objects.filter(user_id=user_id, is_public=False).order_by('-uploaded_at')
        files_list = []
        
        for f in files:
            files_list.append({
                'id': f.id,
                'filename': f.filename,
                'file_size': f.file_size,
                'file_type': f.file_type,
                'description': f.description,
                'is_public': f.is_public,
                'url': f'/media/{f.file.name}',
                'uploaded_at': f.uploaded_at.strftime('%Y-%m-%d %H:%M:%S')
            })

        return JsonResponse({
            'success': True,
            'files': files_list
        })
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': f'获取文件列表失败: {str(e)}'
        })


@csrf_exempt
@require_http_methods(["GET"])
def api_get_shared_files(request):
    user_id = request.session.get('user_id')

    if not user_id:
        return JsonResponse({
            'success': False,
            'message': '未登录'
        })

    try:
        files = UploadedFile.objects.filter(is_public=True).order_by('-uploaded_at')
        files_list = []

        for f in files:
            files_list.append({
                'id': f.id,
                'filename': f.filename,
                'file_size': f.file_size,
                'file_type': f.file_type,
                'description': f.description,
                'uploader_nickname': f.user.nickname,
                'uploader_avatar': f.user.avatar,
                'is_public': f.is_public,
                'url': f'/media/{f.file.name}',
                'uploaded_at': f.uploaded_at.strftime('%Y-%m-%d %H:%M:%S')
            })

        return JsonResponse({
            'success': True,
            'files': files_list
        })
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': f'获取共享文件列表失败: {str(e)}'
        })


@csrf_exempt
@require_http_methods(["DELETE"])
def api_delete_file(request, file_id):
    user_id = request.session.get('user_id')

    if not user_id:
        return JsonResponse({
            'success': False,
            'message': '未登录'
        })

    try:
        uploaded_file = UploadedFile.objects.get(id=file_id, user_id=user_id)
        
        file_path = os.path.join(settings.MEDIA_ROOT, str(uploaded_file.file))
        if os.path.exists(file_path):
            os.remove(file_path)
        
        uploaded_file.delete()

        return JsonResponse({
            'success': True,
            'message': '文件删除成功'
        })
    except UploadedFile.DoesNotExist:
        return JsonResponse({
            'success': False,
            'message': '文件不存在或无权限'
        })
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': f'删除文件失败: {str(e)}'
        })


@csrf_exempt
@require_http_methods(["POST"])
def api_send_file_message(request):
    user_id = request.session.get('user_id')

    if not user_id:
        return JsonResponse({
            'success': False,
            'message': '未登录'
        })

    try:
        if 'file' not in request.FILES:
            return JsonResponse({
                'success': False,
                'message': '请选择要发送的文件'
            })

        receiver_id = request.POST.get('receiver_id')
        file = request.FILES['file']
        description = request.POST.get('description', '')

        if not receiver_id:
            return JsonResponse({
                'success': False,
                'message': '接收者ID不能为空'
            })

        file_type = file.content_type.split('/')[0] if '/' in file.content_type else 'other'

        uploaded_file = UploadedFile.objects.create(
            user_id=user_id,
            file=file,
            filename=file.name,
            file_size=file.size,
            file_type=file_type,
            description=description,
            is_public=False
        )

        file_url = f'/media/{uploaded_file.file.name}'
        content = f'📎 [文件] {file.name}\n{file_url}'
        
        ChatMessage.objects.create(
            sender_id=user_id,
            receiver_id=receiver_id,
            content=content
        )

        return JsonResponse({
            'success': True,
            'message': '文件消息发送成功',
            'file': {
                'id': uploaded_file.id,
                'filename': uploaded_file.filename,
                'url': file_url
            }
        })
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': f'发送文件消息失败: {str(e)}'
        })


@csrf_exempt
@require_http_methods(["GET"])
def api_download_file(request, file_id):
    user_id = request.session.get('user_id')

    if not user_id:
        return JsonResponse({
            'success': False,
            'message': '未登录'
        })

    try:
        uploaded_file = UploadedFile.objects.get(id=file_id)
        
        file_path = os.path.join(settings.MEDIA_ROOT, str(uploaded_file.file))
        
        if not os.path.exists(file_path):
            return JsonResponse({
                'success': False,
                'message': '文件不存在'
            })

        with open(file_path, 'rb') as f:
            response = HttpResponse(f.read(), content_type='application/octet-stream')
            response['Content-Disposition'] = f'attachment; filename="{uploaded_file.filename}"'
            return response
            
    except UploadedFile.DoesNotExist:
        return JsonResponse({
            'success': False,
            'message': '文件不存在'
        })
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': f'下载文件失败: {str(e)}'
        })


@csrf_exempt
@require_http_methods(["POST"])
def api_handle_group_member(request):
    user_id = request.session.get('user_id')

    if not user_id:
        return JsonResponse({
            'success': False,
            'message': '未登录'
        })

    try:
        data = json.loads(request.body)
        member_id = data.get('member_id')
        action = data.get('action')

        if not member_id or not action:
            return JsonResponse({
                'success': False,
                'message': '参数不完整'
            })

        if action not in ['accept', 'reject']:
            return JsonResponse({
                'success': False,
                'message': '操作无效'
            })

        try:
            member = GroupMember.objects.get(id=member_id, status='pending')
        except GroupMember.DoesNotExist:
            return JsonResponse({
                'success': False,
                'message': '成员记录不存在或已处理'
            })

        group = Group.objects.get(id=member.group_id)
        if group.owner_id != user_id:
            return JsonResponse({
                'success': False,
                'message': '无权操作'
            })

        if action == 'accept':
            member.status = 'accepted'
            member.save()
            Notification.objects.create(
                user_id=member.user_id,
                category='group',
                title=f'{group.name} 已接受你的加入申请',
                content='欢迎加入小组，开始学习吧！',
                icon='',
                related_id=group.id
            )
            return JsonResponse({
                'success': True,
                'message': '已接受申请'
            })
        else:
            member.status = 'rejected'
            member.save()
            return JsonResponse({
                'success': True,
                'message': '已拒绝申请'
            })
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': f'操作失败: {str(e)}'
        })


GIFT_PRICES = {
    'flower': 1,
    'thumbs_up': 3,
    'coffee': 10,
    'best_partner': 20
}

@csrf_exempt
@require_http_methods(["POST"])
def api_send_gift(request):
    user_id = request.session.get('user_id')

    if not user_id:
        return JsonResponse({
            'success': False,
            'message': '未登录'
        })

    try:
        data = json.loads(request.body)
        partner_id = data.get('partner_id')
        gift_type = data.get('gift_type')

        if not partner_id or not gift_type:
            return JsonResponse({
                'success': False,
                'message': '参数不完整'
            })

        gift_price = GIFT_PRICES.get(gift_type, 0)
        if gift_price == 0:
            return JsonResponse({
                'success': False,
                'message': '无效的礼物类型'
            })

        sender = User.objects.get(id=user_id)
        receiver = User.objects.get(id=partner_id)

        if sender.points < gift_price:
            return JsonResponse({
                'success': False,
                'message': '积分不足'
            })

        sender.points -= gift_price
        sender.save()

        receiver_got = round(gift_price * 0.1, 1)
        receiver.points += receiver_got
        receiver.partner_score += receiver_got * 0.5
        receiver.save()

        gift_names = {
            'flower': '送你花花',
            'thumbs_up': '你真棒',
            'coffee': '喝杯茶吧',
            'best_partner': '最棒搭档'
        }
        gift_name = gift_names.get(gift_type, '礼物')

        
        Notification.objects.create(
            user_id=user_id,
            category='gift',
            icon='🎁',
            title=f'成功赠送{gift_name}',
            content=f'消耗积分-{gift_price}，对方获得积分+{receiver_got}',
            related_id=receiver.id
        )

        
        Notification.objects.create(
            user_id=partner_id,
            category='gift',
            icon='🎁',
            title=f'收到{sender.nickname}赠送的{gift_name}',
            content=f'获得积分+{receiver_got}，搭子评分+{receiver_got * 0.5}',
            related_id=sender.id
        )

        return JsonResponse({
            'success': True,
            'message': '礼物赠送成功',
            'data': {
                'cost': gift_price,
                'receiver_got': receiver_got,
                'score_added': receiver_got * 0.5,
                'sender_remaining_points': sender.points,
                'receiver_points': receiver.points,
                'receiver_score': receiver.partner_score
            }
        })
    except User.DoesNotExist:
        return JsonResponse({
            'success': False,
            'message': '用户不存在'
        })
    except json.JSONDecodeError:
        return JsonResponse({
            'success': False,
            'message': '请求数据格式错误'
        })
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': f'赠送礼物失败: {str(e)}'
        })


@csrf_exempt
@require_http_methods(["GET"])
def api_get_notifications(request):
    user_id = request.session.get('user_id')

    if not user_id:
        return JsonResponse({
            'success': False,
            'message': '未登录'
        })

    try:
        category = request.GET.get('category', 'all')
        is_read = request.GET.get('is_read', None)

        notifications = Notification.objects.filter(user_id=user_id)

        if category != 'all':
            notifications = notifications.filter(category=category)

        if is_read is not None:
            notifications = notifications.filter(is_read=is_read == 'true')

        notifications = notifications.order_by('-created_at')[:50]

        notif_list = []
        for n in notifications:
            notif_list.append({
                'id': n.id,
                'category': n.category,
                'title': n.title,
                'content': n.content,
                'icon': n.icon,
                'is_read': n.is_read,
                'related_id': n.related_id,
                'created_at': n.created_at.strftime('%Y-%m-%d %H:%M:%S')
            })

        unread_count = Notification.objects.filter(user_id=user_id, is_read=False).count()

        return JsonResponse({
            'success': True,
            'notifications': notif_list,
            'unread_count': unread_count
        })
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': f'获取通知失败: {str(e)}'
        })


@csrf_exempt
@require_http_methods(["POST"])
def api_mark_notification_read(request):
    user_id = request.session.get('user_id')

    if not user_id:
        return JsonResponse({
            'success': False,
            'message': '未登录'
        })

    try:
        data = json.loads(request.body)
        notification_id = data.get('notification_id')

        if notification_id:
            n = Notification.objects.get(id=notification_id, user_id=user_id)
            n.is_read = True
            n.save()
        else:
            Notification.objects.filter(user_id=user_id).update(is_read=True)

        return JsonResponse({
            'success': True,
            'message': '操作成功'
        })
    except Notification.DoesNotExist:
        return JsonResponse({
            'success': False,
            'message': '通知不存在'
        })
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': f'操作失败: {str(e)}'
        })


@csrf_exempt
@require_http_methods(["POST"])
def api_clear_notifications(request):
    user_id = request.session.get('user_id')

    if not user_id:
        return JsonResponse({
            'success': False,
            'message': '未登录'
        })

    try:
        Notification.objects.filter(user_id=user_id).delete()
        return JsonResponse({
            'success': True,
            'message': '通知已清空'
        })
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': f'清空通知失败: {str(e)}'
        })
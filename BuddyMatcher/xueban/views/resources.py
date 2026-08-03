"""资源站：上传、我的文件、共享文件、删除、聊天发文件、下载。

这一坨最早是从一个大函数里拆出来的，上传一个文件要写三十行，
后来统一走 helpers 收口响应，再拆到独立模块，逻辑还是那些逻辑，只是好找多了。
"""

import os
from datetime import datetime

from django.conf import settings
from django.core.files.storage import FileSystemStorage
from django.http import HttpResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods

from ..models import UploadedFile, User, ChatMessage, Notification
from .decorators import api_login_required
from .helpers import json_ok, json_fail


@csrf_exempt
@require_http_methods(["POST"])
@api_login_required
def upload_resource(request):
    yonghu_id = request.session['user_id']

    # 500MB 个人云盘上限，先写死，以后做成配置项再说
    MAX_PERSONAL_STORAGE = 500 * 1024 * 1024

    try:
        if 'file' not in request.FILES:
            return json_fail('请选择要上传的文件')

        wenjian = request.FILES['file']
        description = request.POST.get('description', '')
        is_public = request.POST.get('is_public', 'false').lower() == 'true'

        if not is_public:
            # 只有私有文件算个人占用，共享区是公共池子，传多大的都不占额度
            geren_wenjian = UploadedFile.objects.filter(user_id=yonghu_id, is_public=False)
            yiyong_kongjian = sum(f.file_size for f in geren_wenjian)

            if yiyong_kongjian + wenjian.size > MAX_PERSONAL_STORAGE:
                return json_fail(f'个人云盘空间不足！当前已使用 {yiyong_kongjian / (1024 * 1024):.1f}MB，限制为500MB')

        file_type = wenjian.content_type.split('/')[0] if '/' in wenjian.content_type else 'other'

        if is_public:
            wenjian_mulu = os.path.join('shared')
        else:
            wenjian_mulu = os.path.join('private', str(yonghu_id))

        fs = FileSystemStorage(location=os.path.join(settings.MEDIA_ROOT, wenjian_mulu))
        filename = fs.save(wenjian.name, wenjian)

        uploaded_file = UploadedFile.objects.create(
            user_id=yonghu_id,
            file=os.path.join(wenjian_mulu, filename),
            filename=wenjian.name,
            file_size=wenjian.size,
            file_type=file_type,
            description=description,
            is_public=is_public
        )

        yonghu = User.objects.get(id=yonghu_id)
        today = datetime.now().date()

        # 跨天重置每日上传/专注积分，不然刷一天的积分太离谱
        if yonghu.last_points_update != today:
            yonghu.daily_upload_points = 0
            yonghu.daily_focus_points = 0
            yonghu.last_points_update = today

        huode_jifen = 0
        max_daily_upload = 3
        if yonghu.daily_upload_points < max_daily_upload:
            yonghu.points += 1
            yonghu.daily_upload_points += 1
            huode_jifen = 1
            Notification.objects.create(
                user_id=yonghu_id,
                category='upload',
                title='上传文件奖励',
                content=f'成功上传{wenjian.name}，获得积分+{huode_jifen}',
                icon='',
                related_id=uploaded_file.id
            )

        yonghu.save()

        message = '文件上传成功'
        if huode_jifen > 0:
            message = f'感谢分享！积分+{huode_jifen}'

        return json_ok(
            message,
            file={
                'id': uploaded_file.id,
                'filename': uploaded_file.filename,
                'file_size': uploaded_file.file_size,
                'file_type': uploaded_file.file_type,
                'description': uploaded_file.description,
                'url': f'/media/{uploaded_file.file.name}',
                'uploaded_at': uploaded_file.uploaded_at.strftime('%Y-%m-%d %H:%M:%S')
            },
            points_earned=huode_jifen,
            total_points=yonghu.points
        )
    except Exception as e:
        return json_fail(f'文件上传失败: {str(e)}')


@csrf_exempt
@require_http_methods(["GET"])
@api_login_required
def fetch_my_resources(request):
    yonghu_id = request.session['user_id']

    try:
        # 这里只查自己的私有文件，共享文件走另一个接口
        wenjian_jilu = UploadedFile.objects.filter(user_id=yonghu_id, is_public=False).order_by('-uploaded_at')
        wenjian_liebiao = []

        for wenjian in wenjian_jilu:
            wenjian_liebiao.append({
                'id': wenjian.id,
                'filename': wenjian.filename,
                'file_size': wenjian.file_size,
                'file_type': wenjian.file_type,
                'description': wenjian.description,
                'is_public': wenjian.is_public,
                'url': f'/media/{wenjian.file.name}',
                'uploaded_at': wenjian.uploaded_at.strftime('%Y-%m-%d %H:%M:%S')
            })

        return json_ok('获取文件列表成功', files=wenjian_liebiao)
    except Exception as e:
        return json_fail(f'获取文件列表失败: {str(e)}')


@csrf_exempt
@require_http_methods(["GET"])
@api_login_required
def fetch_public_resources(request):
    try:
        # 共享区就是资源站，谁登录了都能看，免得有人直接扒接口拿数据
        wenjian_jilu = UploadedFile.objects.filter(is_public=True).order_by('-uploaded_at')
        wenjian_liebiao = []

        for wenjian in wenjian_jilu:
            wenjian_liebiao.append({
                'id': wenjian.id,
                'filename': wenjian.filename,
                'file_size': wenjian.file_size,
                'file_type': wenjian.file_type,
                'description': wenjian.description,
                'uploader_nickname': wenjian.user.nickname,
                'uploader_avatar': wenjian.user.avatar,
                'is_public': wenjian.is_public,
                'url': f'/media/{wenjian.file.name}',
                'uploaded_at': wenjian.uploaded_at.strftime('%Y-%m-%d %H:%M:%S')
            })

        return json_ok('获取共享文件列表成功', files=wenjian_liebiao)
    except Exception as e:
        return json_fail(f'获取共享文件列表失败: {str(e)}')


@csrf_exempt
@require_http_methods(["DELETE"])
@api_login_required
def remove_resource(request, file_id):
    yonghu_id = request.session['user_id']

    try:
        uploaded_file = UploadedFile.objects.get(id=file_id, user_id=yonghu_id)

        # 先删物理文件再删数据库记录，不然 MEDIA 目录里全是删不掉的僵尸文件
        wenjian_lujing = os.path.join(settings.MEDIA_ROOT, str(uploaded_file.file))
        if os.path.exists(wenjian_lujing):
            os.remove(wenjian_lujing)

        uploaded_file.delete()

        return json_ok('文件删除成功')
    except UploadedFile.DoesNotExist:
        return json_fail('文件不存在或无权限')
    except Exception as e:
        return json_fail(f'删除文件失败: {str(e)}')


@csrf_exempt
@require_http_methods(["POST"])
@api_login_required
def send_file_in_chat(request):
    yonghu_id = request.session['user_id']

    try:
        if 'file' not in request.FILES:
            return json_fail('请选择要发送的文件')

        jieshouzhe_id = request.POST.get('receiver_id')
        wenjian = request.FILES['file']
        description = request.POST.get('description', '')

        if not jieshouzhe_id:
            return json_fail('接收者ID不能为空')

        file_type = wenjian.content_type.split('/')[0] if '/' in wenjian.content_type else 'other'

        # 聊天发文件本质也是上传，只是顺带塞一条 ChatMessage，前端好直接渲染气泡
        uploaded_file = UploadedFile.objects.create(
            user_id=yonghu_id,
            file=wenjian,
            filename=wenjian.name,
            file_size=wenjian.size,
            file_type=file_type,
            description=description,
            is_public=False
        )

        wenjian_url = f'/media/{uploaded_file.file.name}'
        content = f'📎 [文件] {wenjian.name}\n{wenjian_url}'

        ChatMessage.objects.create(
            sender_id=yonghu_id,
            receiver_id=jieshouzhe_id,
            content=content
        )

        return json_ok(
            '文件消息发送成功',
            file={
                'id': uploaded_file.id,
                'filename': uploaded_file.filename,
                'url': wenjian_url
            }
        )
    except Exception as e:
        return json_fail(f'发送文件消息失败: {str(e)}')


@csrf_exempt
@require_http_methods(["GET"])
@api_login_required
def download_resource(request, file_id):
    try:
        uploaded_file = UploadedFile.objects.get(id=file_id)

        wenjian_lujing = os.path.join(settings.MEDIA_ROOT, str(uploaded_file.file))

        # 先确认物理文件还在，不然 open 一个不存在的路径直接给你 500
        if not os.path.exists(wenjian_lujing):
            return json_fail('文件不存在')

        with open(wenjian_lujing, 'rb') as f:
            response = HttpResponse(f.read(), content_type='application/octet-stream')
            response['Content-Disposition'] = f'attachment; filename="{uploaded_file.filename}"'
            return response

    except UploadedFile.DoesNotExist:
        return json_fail('文件不存在')
    except Exception as e:
        return json_fail(f'下载文件失败: {str(e)}')

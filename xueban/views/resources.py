"""资源站：上传、我的文件、共享文件、删除、聊天发文件、下载。

这一坨最早是从一个大函数里拆出来的，上传一个文件要写三十行，
后来统一走 helpers 收口响应，再拆到独立模块，逻辑还是那些逻辑，只是好找多了。
"""

import os
import uuid
from datetime import datetime

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.files.storage import FileSystemStorage
from django.http import HttpResponse
from django.views.decorators.http import require_http_methods

from ..models import UploadedFile, User, ChatMessage, Notification
from .decorators import api_login_required
from .helpers import json_ok, json_fail, json_fail_safe


# 文件上传允许的扩展名白名单
ALLOWED_EXTENSIONS = {
    '.jpg', '.jpeg', '.png', '.gif', '.webp',
    '.pdf', '.doc', '.docx', '.ppt', '.pptx', '.xls', '.xlsx', '.txt', '.csv',
    '.zip', '.rar', '.7z',
    '.mp4', '.avi', '.mkv', '.mov',
    '.mp3', '.wav', '.flac',
}
# 危险扩展名黑名单（即使白名单里有也拒绝）
BLOCKED_EXTENSIONS = {'.exe', '.bat', '.cmd', '.sh', '.php', '.py', '.js', '.html', '.htm', '.jsp', '.asp', '.aspx'}


@require_http_methods(["POST"])
@api_login_required
def upload_resource(request):
    user_id = request.session['user_id']

    # 500MB 个人云盘上限，先写死，以后做成配置项再说
    MAX_PERSONAL_STORAGE = 500 * 1024 * 1024

    try:
        if 'file' not in request.FILES:
            return json_fail('请选择要上传的文件')

        uploaded_file = request.FILES['file']
        description = request.POST.get('description', '')
        is_public = request.POST.get('is_public', 'false').lower() == 'true'

        if not is_public:
            # 只有私有文件算个人占用，共享区是公共池子，传多大的都不占额度
            personal_files = UploadedFile.objects.filter(user_id=user_id, is_public=False)
            used_space = sum(f.file_size for f in personal_files)

            if used_space + uploaded_file.size > MAX_PERSONAL_STORAGE:
                return json_fail(f'个人云盘空间不足！当前已使用 {used_space / (1024 * 1024):.1f}MB，限制为500MB')

        file_type = uploaded_file.content_type.split('/')[0] if '/' in uploaded_file.content_type else 'other'

        # 校验文件扩展名
        ext = os.path.splitext(uploaded_file.name)[1].lower()
        if ext not in ALLOWED_EXTENSIONS or ext in BLOCKED_EXTENSIONS:
            return json_fail(f'不支持的文件类型: {ext}')

        if is_public:
            file_dir = os.path.join('shared')
        else:
            file_dir = os.path.join('private', str(user_id))

        fs = FileSystemStorage(location=os.path.join(settings.MEDIA_ROOT, file_dir))
        safe_filename = f'{uuid.uuid4().hex}{ext}'
        filename = fs.save(safe_filename, uploaded_file)

        file_record = UploadedFile.objects.create(
            user_id=user_id,
            file=os.path.join(file_dir, filename),
            filename=uploaded_file.name,
            file_size=uploaded_file.size,
            file_type=file_type,
            description=description,
            is_public=is_public
        )

        user = User.objects.get(id=user_id)
        today = datetime.now().date()

        # 跨天重置每日上传/专注积分，不然刷一天的积分太离谱
        if user.last_points_update != today:
            user.daily_upload_points = 0
            user.daily_focus_points = 0
            user.last_points_update = today

        gained_points = 0
        max_daily_upload = 3
        if user.daily_upload_points < max_daily_upload:
            user.points += 1
            user.daily_upload_points += 1
            gained_points = 1
            Notification.objects.create(
                user_id=user_id,
                category='upload',
                title='上传文件奖励',
                content=f'成功上传{uploaded_file.name}，获得积分+{gained_points}',
                icon='',
                related_id=file_record.id
            )

        user.save()

        message = '文件上传成功'
        if gained_points > 0:
            message = f'感谢分享！积分+{gained_points}'

        return json_ok(
            message,
            file={
                'id': file_record.id,
                'filename': file_record.filename,
                'file_size': file_record.file_size,
                'file_type': file_record.file_type,
                'description': file_record.description,
                'url': f'/media/{file_record.file.name}',
                'uploaded_at': file_record.uploaded_at.strftime('%Y-%m-%d %H:%M:%S')
            },
            points_earned=gained_points,
            total_points=user.points
        )
    except Exception:
        return json_fail_safe('操作失败，请稍后重试', exc=True)


@require_http_methods(["GET"])
@api_login_required
def fetch_my_resources(request):
    user_id = request.session['user_id']

    try:
        # 返回用户自己的全部文件（含公开），前端按 is_public 区分展示"我的文件/已公开"
        file_records = UploadedFile.objects.filter(user_id=user_id).order_by('-uploaded_at')
        file_list = []

        for uploaded_file in file_records:
            file_list.append({
                'id': uploaded_file.id,
                'filename': uploaded_file.filename,
                'file_size': uploaded_file.file_size,
                'file_type': uploaded_file.file_type,
                'description': uploaded_file.description,
                'is_public': uploaded_file.is_public,
                'url': f'/media/{uploaded_file.file.name}',
                'uploaded_at': uploaded_file.uploaded_at.strftime('%Y-%m-%d %H:%M:%S')
            })

        return json_ok('获取文件列表成功', files=file_list)
    except Exception:
        return json_fail_safe('操作失败，请稍后重试', exc=True)


@require_http_methods(["GET"])
@api_login_required
def fetch_public_resources(request):
    try:
        # 共享区就是资源站，谁登录了都能看，免得有人直接扒接口拿数据
        file_records = UploadedFile.objects.filter(is_public=True).order_by('-uploaded_at')
        file_list = []

        for uploaded_file in file_records:
            file_list.append({
                'id': uploaded_file.id,
                'filename': uploaded_file.filename,
                'file_size': uploaded_file.file_size,
                'file_type': uploaded_file.file_type,
                'description': uploaded_file.description,
                'uploader_nickname': uploaded_file.user.nickname,
                'uploader_avatar': uploaded_file.user.avatar,
                'is_public': uploaded_file.is_public,
                'url': f'/media/{uploaded_file.file.name}',
                'uploaded_at': uploaded_file.uploaded_at.strftime('%Y-%m-%d %H:%M:%S')
            })

        return json_ok('获取共享文件列表成功', files=file_list)
    except Exception:
        return json_fail_safe('操作失败，请稍后重试', exc=True)


@require_http_methods(["POST"])
@api_login_required
def update_resource_public(request, file_id):
    """切换文件公开状态：私有 ↔ 公开。

    公开文件会出现在资源广场供其他用户下载，私有文件仅自己可见。
    切换为公开时不占用个人存储额度。
    """
    user_id = request.session['user_id']

    try:
        import json
        try:
            data = json.loads(request.body)
        except (ValueError, TypeError):
            data = {}

        is_public = data.get('is_public', False)

        uploaded_file = UploadedFile.objects.get(id=file_id, user_id=user_id)

        # 从私有切到公开前，检查目标目录是否存在
        if is_public and not uploaded_file.is_public:
            old_path = os.path.join(settings.MEDIA_ROOT, str(uploaded_file.file))
            # 公开文件存到 shared 目录
            file_dir = os.path.join('shared')
            ext = os.path.splitext(uploaded_file.filename)[1].lower()
            safe_filename = f'{uuid.uuid4().hex}{ext}'
            new_rel_path = os.path.join(file_dir, safe_filename)
            new_abs_path = os.path.join(settings.MEDIA_ROOT, new_rel_path)

            # 确保目录存在
            os.makedirs(os.path.dirname(new_abs_path), exist_ok=True)

            # 移动物理文件
            if os.path.exists(old_path):
                import shutil
                shutil.move(old_path, new_abs_path)
                uploaded_file.file = new_rel_path

        uploaded_file.is_public = bool(is_public)
        uploaded_file.save()

        return json_ok(
            '公开状态已更新' if is_public else '文件已设为私有',
            is_public=uploaded_file.is_public
        )
    except UploadedFile.DoesNotExist:
        return json_fail('文件不存在或无权限')
    except Exception:
        return json_fail_safe('操作失败，请稍后重试', exc=True)


@require_http_methods(["DELETE"])
@api_login_required
def remove_resource(request, file_id):
    user_id = request.session['user_id']

    try:
        uploaded_file = UploadedFile.objects.get(id=file_id, user_id=user_id)

        # 先删物理文件再删数据库记录，不然 MEDIA 目录里全是删不掉的僵尸文件
        file_path = os.path.join(settings.MEDIA_ROOT, str(uploaded_file.file))
        if os.path.exists(file_path):
            os.remove(file_path)

        uploaded_file.delete()

        return json_ok('文件删除成功')
    except UploadedFile.DoesNotExist:
        return json_fail('文件不存在或无权限')
    except Exception:
        return json_fail_safe('操作失败，请稍后重试', exc=True)


@require_http_methods(["POST"])
@api_login_required
def send_file_in_chat(request):
    user_id = request.session['user_id']

    try:
        if 'file' not in request.FILES:
            return json_fail('请选择要发送的文件')

        receiver_id = request.POST.get('receiver_id')
        uploaded_file = request.FILES['file']
        description = request.POST.get('description', '')

        if not receiver_id:
            return json_fail('接收者ID不能为空')

        file_type = uploaded_file.content_type.split('/')[0] if '/' in uploaded_file.content_type else 'other'

        # 聊天发文件本质也是上传，只是顺带塞一条 ChatMessage，前端好直接渲染气泡
        file_record = UploadedFile.objects.create(
            user_id=user_id,
            file=uploaded_file,
            filename=uploaded_file.name,
            file_size=uploaded_file.size,
            file_type=file_type,
            description=description,
            is_public=False
        )

        file_url = f'/media/{file_record.file.name}'
        content = f'📎 [文件] {uploaded_file.name}\n{file_url}'

        ChatMessage.objects.create(
            sender_id=user_id,
            receiver_id=receiver_id,
            content=content
        )

        return json_ok(
            '文件消息发送成功',
            file={
                'id': file_record.id,
                'filename': file_record.filename,
                'url': file_url
            }
        )
    except Exception:
        return json_fail_safe('操作失败，请稍后重试', exc=True)


@require_http_methods(["GET"])
@api_login_required
def download_resource(request, file_id):
    """下载资源文件。

    下载规则和页面展示保持一致：
    - 公开资源：登录用户都能下
    - 私有资源：只有上传者本人能下
    之前这里连登录都没拦，拿到文件 id 就能随便拉别人的私有文件，
    属于越权漏洞，这次补上。
    """
    user_id = request.session.get('user_id')
    if not user_id:
        return json_fail('请先登录后再下载')

    try:
        uploaded_file = UploadedFile.objects.get(id=file_id)

        if not uploaded_file.is_public and uploaded_file.user_id != user_id:
            return json_fail('该资源为私有文件，仅上传者本人可下载')

        file_path = os.path.join(settings.MEDIA_ROOT, str(uploaded_file.file))

        # 先确认物理文件还在，不然 open 一个不存在的路径直接给你 500
        if not os.path.exists(file_path):
            return json_fail('文件不存在')

        with open(file_path, 'rb') as f:
            response = HttpResponse(f.read(), content_type='application/octet-stream')
            response['Content-Disposition'] = f'attachment; filename="{uploaded_file.filename}"'
            return response

    except UploadedFile.DoesNotExist:
        return json_fail('文件不存在')
    except Exception:
        return json_fail_safe('操作失败，请稍后重试', exc=True)

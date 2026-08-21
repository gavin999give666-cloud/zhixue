"""学习任务接口：任务的增、删、改、查。

从老的单文件 views.py 里拆出来，函数名按业务语义重新起的，
里头的查询和保存逻辑一行没动，前端靠 message 文案判断结果，所以提示语都原样保留。
"""

from django.views.decorators.http import require_http_methods

from ..models import Task
from .decorators import api_login_required
from .helpers import json_ok, json_fail, json_fail_safe, parse_json_body


@require_http_methods(["GET"])
@api_login_required
def fetch_learning_tasks(request):
    # 列表一次全量返回，个人任务量不大，先不做分页
    try:
        tasks = Task.objects.filter(user_id=request.session.get('user_id'))
        renwu_list = []
        for task in tasks:
            renwu_list.append({
                'id': task.id,
                'name': task.name,
                'is_completed': task.is_completed,
                'repeat_type': task.repeat_type,
                'repeat_interval': task.repeat_interval,
                'created_at': task.created_at.strftime('%Y-%m-%d %H:%M:%S')
            })

        return json_ok(tasks=renwu_list)
    except Exception:
        return json_fail_safe('获取任务失败，请稍后重试', exc=True)


@require_http_methods(["POST"])
@api_login_required
def create_learning_task(request):
    try:
        shuju = parse_json_body(request)
        if shuju is None:
            return json_fail('请求数据格式错误')
        name = shuju.get('name', '')
        repeat_type = shuju.get('repeat_type', 'once')
        repeat_interval = shuju.get('repeat_interval', 1)

        # 空名字直接挡掉，免得库里存一堆没意义的任务
        if not name:
            return json_fail('请输入任务名称')

        task = Task.objects.create(
            user_id=request.session.get('user_id'),
            name=name,
            repeat_type=repeat_type,
            repeat_interval=repeat_interval
        )

        return json_ok('任务添加成功', task={
            'id': task.id,
            'name': task.name,
            'is_completed': task.is_completed,
            'repeat_type': task.repeat_type,
            'repeat_interval': task.repeat_interval,
            'created_at': task.created_at.strftime('%Y-%m-%d %H:%M:%S')
        })
    except Exception:
        return json_fail_safe('添加任务失败，请稍后重试', exc=True)


@require_http_methods(["POST"])
@api_login_required
def refresh_learning_task(request):
    try:
        data = parse_json_body(request)
        if data is None:
            return json_fail('请求数据格式错误')
        task_id = data.get('id')
        is_completed = data.get('is_completed')

        if not task_id:
            return json_fail('任务ID不能为空')

        # get 的时候带上 user_id，顺带做了归属校验，别人改不了你的任务
        task = Task.objects.get(id=task_id, user_id=request.session.get('user_id'))
        task.is_completed = is_completed
        task.save()

        return json_ok('任务更新成功', task={
            'id': task.id,
            'is_completed': task.is_completed
        })
    except Task.DoesNotExist:
        return json_fail('任务不存在')
    except Exception:
        return json_fail_safe('更新任务失败，请稍后重试', exc=True)


@require_http_methods(["POST"])
@api_login_required
def remove_learning_task(request):
    try:
        data = parse_json_body(request)
        if data is None:
            return json_fail('请求数据格式错误')
        task_id = data.get('id')

        if not task_id:
            return json_fail('任务ID不能为空')

        # 先 get 再 delete，是为了能区分"任务不存在"，直接 filter().delete() 就分不清了
        task = Task.objects.get(id=task_id, user_id=request.session.get('user_id'))
        task.delete()

        return json_ok('任务删除成功')
    except Task.DoesNotExist:
        return json_fail('任务不存在')
    except Exception:
        return json_fail_safe('删除任务失败，请稍后重试', exc=True)

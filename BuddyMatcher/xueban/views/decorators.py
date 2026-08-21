"""接口装饰器。

原来每个 api 函数开头都手写一段"取 session、判断未登录"，写了四十多遍，
后来实在看不下去了，抽成装饰器统一处理。
"""

from functools import wraps

from django.http import JsonResponse


def api_login_required(view_func):
    """需要登录的接口套上这个装饰器，未登录直接返回 JSON 提示。

    注意这里只判断 session 里有没有 user_id，不做二次查询用户，
    减少一次数据库访问，用户被删的情况交给业务函数兜底。
    """
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.session.get('user_id'):
            return JsonResponse({'success': False, 'message': '未登录'})
        return view_func(request, *args, **kwargs)
    return wrapper


def api_admin_required(view_func):
    """管理员专属接口的门槛：先看登录，再查角色。

    角色这一步躲不开数据库查询，但管理接口本来调用频率就低，
    多一次查询无所谓。之前审核接口只挡未登录，任何学生都能
    调话题审核，属于历史遗留问题，这次一并堵上。
    """
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        user_id = request.session.get('user_id')
        if not user_id:
            return JsonResponse({'success': False, 'message': '未登录'})
        from ..models import User
        role = User.objects.filter(id=user_id).values_list('role', flat=True).first()
        if role != 'admin':
            return JsonResponse({'success': False, 'message': '需要管理员权限'})
        return view_func(request, *args, **kwargs)
    return wrapper

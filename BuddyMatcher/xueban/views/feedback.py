"""意见反馈：帮助页里收集用户建议。

前端把类型、内容、星级、联系方式一次 POST 过来，这边做基础校验，
合格的入库，不合格的直接打回。反馈表很小，就不做分页了。
"""

import logging

from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods

from ..models import Feedback
from .decorators import api_login_required
from .helpers import json_ok, json_fail, parse_json_body

logger = logging.getLogger(__name__)


@csrf_exempt
@require_http_methods(["POST"])
@api_login_required
def submit_feedback(request):
    try:
        shuju = parse_json_body(request)
        if shuju is None:
            return json_fail('请求数据格式错误')

        leixing = shuju.get('type', '')
        neirong = shuju.get('content', '')
        pingfen = shuju.get('rating', 0)
        lianxi = shuju.get('contact', '')

        if not neirong:
            return json_fail('反馈内容不能为空')

        if not pingfen or pingfen < 1 or pingfen > 5:
            return json_fail('请选择评价星级')

        Feedback.objects.create(
            user_id=request.session.get('user_id'),
            feedback_type=leixing or '其他',
            content=neirong,
            rating=pingfen,
            contact=lianxi,
        )
        logger.info('收到反馈，类型=%s，评分=%s', leixing, pingfen)
        return json_ok('反馈提交成功，感谢你的建议')
    except Exception as e:
        return json_fail(f'提交反馈失败: {str(e)}')

"""挚学平台 ASGI 入口，供异步服务器加载。"""

import os

from django.core.asgi import get_asgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'zhixue.settings.dev')

application = get_asgi_application()

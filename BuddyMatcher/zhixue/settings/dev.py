"""开发环境配置。

继承 base 全部配置，开启 DEBUG 并接入 django-debug-toolbar。
"""

from .base import *  # noqa: F401,F403
from .base import INSTALLED_APPS, MIDDLEWARE

# 开发环境强制开启调试
DEBUG = True

# debug-toolbar 需要识别本地请求来源
INTERNAL_IPS = ["127.0.0.1", "localhost"]

# debug-toolbar 暂时关闭，避免遮挡页面视觉检查
# INSTALLED_APPS = list(INSTALLED_APPS) + ["debug_toolbar"]
# MIDDLEWARE = list(MIDDLEWARE) + [
#     "debug_toolbar.middleware.DebugToolbarMiddleware",
# ]

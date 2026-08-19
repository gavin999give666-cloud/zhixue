"""生产环境配置。

继承 base 全部配置，关闭 DEBUG 并启用 HTTPS / HSTS 等安全策略。
部署时通过 DJANGO_SETTINGS_MODULE=zhixue.settings.prod 加载。
"""

from .base import *  # noqa: F401,F403

# 生产环境强制关闭调试
DEBUG = False

# ---------------------------------------------------------------------------
# HTTPS / 安全头
# ---------------------------------------------------------------------------

SECURE_SSL_REDIRECT = True
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_HSTS_SECONDS = 31536000
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_BROWSER_XSS_FILTER = True
X_FRAME_OPTIONS = "DENY"

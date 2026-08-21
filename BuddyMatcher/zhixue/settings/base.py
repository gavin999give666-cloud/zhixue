"""挚学平台公共配置。

所有环境（dev / prod）共享的配置项集中在此。敏感值一律从环境变量读取，
本地开发时通过项目根目录的 .env 文件注入，生产部署通过系统环境变量注入。
"""

import os
from pathlib import Path
from urllib.parse import urlparse

from django.core.exceptions import ImproperlyConfigured

# 尝试加载项目根目录的 .env 文件（python-dotenv）
try:
    from dotenv import load_dotenv

    BASE_DIR = Path(__file__).resolve().parent.parent.parent
    load_dotenv(BASE_DIR / ".env")
except ImportError:
    BASE_DIR = Path(__file__).resolve().parent.parent.parent


# ---------------------------------------------------------------------------
# 核心安全配置
# ---------------------------------------------------------------------------

# 会话与签名密钥：必须从环境变量注入，缺失时直接报错，不提供兜底默认值
SECRET_KEY = os.environ.get("ZHIXUE_SECRET_KEY")
if not SECRET_KEY:
    raise ImproperlyConfigured(
        "必须在环境变量 ZHIXUE_SECRET_KEY 中设置密钥，"
        "请在项目根目录创建 .env 文件（参考 .env.example）。"
    )

# 调试模式：默认开启（开发友好），生产环境由 prod.py 强制关闭
DEBUG = os.environ.get("DJANGO_DEBUG", "True").lower() == "true"

# 允许访问的主机
ALLOWED_HOSTS = os.environ.get(
    "DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1"
).split(",")

# CSRF 信任来源，基于 ALLOWED_HOSTS 自动生成 http / https 两种协议
CSRF_TRUSTED_ORIGINS = [
    origin
    for host in ALLOWED_HOSTS
    for origin in (f"http://{host}", f"https://{host}")
]


# ---------------------------------------------------------------------------
# AI 服务配置（通义千问）
# ---------------------------------------------------------------------------

QIANWEN_API_KEY = os.environ.get("QIANWEN_API_KEY", "")
QIANWEN_BASE_URL = os.environ.get(
    "QIANWEN_BASE_URL", "https://dashscope.aliyuncs.com/compatible-mode/v1"
)
QIANWEN_MODEL = os.environ.get("QIANWEN_MODEL", "qwen-plus")


# ---------------------------------------------------------------------------
# 应用注册
# ---------------------------------------------------------------------------

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    # 业务应用
    "xueban",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "zhixue.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "zhixue.wsgi.application"


# ---------------------------------------------------------------------------
# 数据库：从 DATABASE_URL 读取，默认 SQLite
# ---------------------------------------------------------------------------

def _parse_database_url(url):
    """解析 DATABASE_URL，返回 Django DATABASES 单库配置字典。"""
    parsed = urlparse(url)
    scheme = parsed.scheme.lower()

    if scheme == "sqlite":
        path = parsed.path
        if path.startswith("//"):
            # 绝对路径：sqlite:////abs/path → path = '//abs/path'
            db_path = path[1:]
        elif path and path != "/":
            stripped = path.lstrip("/")
            # Windows 盘符路径（如 C:/data/db.sqlite3）
            if len(stripped) > 1 and stripped[1] == ":":
                db_path = stripped
            else:
                db_path = BASE_DIR / stripped
        else:
            db_path = BASE_DIR / "db.sqlite3"
        return {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": db_path,
        }

    engine_map = {
        "postgres": "django.db.backends.postgresql",
        "postgresql": "django.db.backends.postgresql",
        "mysql": "django.db.backends.mysql",
    }
    return {
        "ENGINE": engine_map.get(scheme, "django.db.backends.sqlite3"),
        "NAME": parsed.path.lstrip("/"),
        "USER": parsed.username or "",
        "PASSWORD": parsed.password or "",
        "HOST": parsed.hostname or "",
        "PORT": str(parsed.port) if parsed.port else "",
    }


DATABASE_URL = os.environ.get(
    "DATABASE_URL", f"sqlite:///{(BASE_DIR / 'db.sqlite3')}"
)
DATABASES = {"default": _parse_database_url(DATABASE_URL)}


# ---------------------------------------------------------------------------
# 密码校验
# ---------------------------------------------------------------------------

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]


# ---------------------------------------------------------------------------
# 国际化与时区
# ---------------------------------------------------------------------------

LANGUAGE_CODE = "zh-hans"
TIME_ZONE = "Asia/Shanghai"
USE_I18N = True
# 全站统一用本地时间存库，不启用 UTC 转换，避免前端展示差 8 小时
USE_TZ = False


# ---------------------------------------------------------------------------
# 静态文件与媒体上传
# ---------------------------------------------------------------------------

STATIC_URL = "static/"

# 上传文件统一放 media 目录，按 shared/private/uploads 区分可见性
MEDIA_URL = "media/"
MEDIA_ROOT = BASE_DIR / "media"

# 50MB 以内的文件直接进内存处理
FILE_UPLOAD_MAX_MEMORY_SIZE = 52428800

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"


# ---------------------------------------------------------------------------
# 缓存：默认 locmem，设置 REDIS_URL 时自动切换到 Redis
# ---------------------------------------------------------------------------

REDIS_URL = os.environ.get("REDIS_URL", "")

if REDIS_URL:
    CACHES = {
        "default": {
            "BACKEND": "django.core.cache.backends.redis.RedisCache",
            "LOCATION": REDIS_URL,
        }
    }
else:
    CACHES = {
        "default": {
            "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
            "LOCATION": "zhixue-default",
        }
    }


# ---------------------------------------------------------------------------
# 运行日志
# ---------------------------------------------------------------------------

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "verbose": {
            "format": "[{asctime}] {levelname} {name} {message}",
            "style": "{",
        },
    },
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "formatter": "verbose",
        },
    },
    "loggers": {
        "xueban": {
            "handlers": ["console"],
            "level": "INFO",
        },
        "django": {
            "handlers": ["console"],
            "level": "INFO",
        },
    },
}

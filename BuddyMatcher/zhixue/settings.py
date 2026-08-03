"""挚学平台 Django 配置。

开发过程中把数据库、时区、上传目录这些参数都集中放在这里，方便切换。
"""

import os
from pathlib import Path

# 项目根目录，媒体文件、数据库都基于它计算
BASE_DIR = Path(__file__).resolve().parent.parent

# 会话与签名密钥。正式部署时务必从环境变量注入，别把仓库里的值带到线上
SECRET_KEY = os.environ.get(
    'ZHIXUE_SECRET_KEY',
    'oIqh@Pyqm#!9MZ6B*ah!pidv%JKdA0V5#%&d$m=qqIOdaracPA'
)

DEBUG = True

ALLOWED_HOSTS = ['localhost', '127.0.0.1']

# 通义千问 API Key。本地开发直接写默认值，线上用环境变量覆盖
QIANWEN_API_KEY = os.environ.get('QIANWEN_API_KEY', 'sk-2c4ac86c9f2445bd82270da0f3ee932a')
QIANWEN_BASE_URL = os.environ.get('QIANWEN_BASE_URL', 'https://dashscope.aliyuncs.com/compatible-mode/v1')
QIANWEN_MODEL = os.environ.get('QIANWEN_MODEL', 'qwen-plus')


INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'xueban',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'zhixue.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'zhixue.wsgi.application'


# 数据库：默认 SQLite，生产可换 MySQL/PostgreSQL
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
    }
}


# 密码校验沿用 Django 默认策略，注册接口里自己再做一遍格式校验
AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]


LANGUAGE_CODE = 'zh-hans'
TIME_ZONE = 'Asia/Shanghai'
USE_I18N = True
# 全站统一用本地时间存库，不启用 UTC 转换，避免前端展示差 8 小时
USE_TZ = False


STATIC_URL = 'static/'

# 上传文件统一放 media 目录，按 shared/private/uploads 区分可见性
MEDIA_URL = 'media/'
MEDIA_ROOT = BASE_DIR / 'media'

# 50MB 以内的文件直接进内存处理
FILE_UPLOAD_MAX_MEMORY_SIZE = 52428800

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'


# 运行日志：业务模块用 xueban 前缀打点，方便按应用过滤
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'verbose': {
            'format': '[{asctime}] {levelname} {name} {message}',
            'style': '{',
        },
    },
    'handlers': {
        'console': {
            'class': 'logging.StreamHandler',
            'formatter': 'verbose',
        },
    },
    'loggers': {
        'xueban': {
            'handlers': ['console'],
            'level': 'INFO',
        },
    },
}

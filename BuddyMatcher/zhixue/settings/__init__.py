"""挚学平台 settings 包。

按环境分离配置：
- base：公共配置，所有环境共享
- dev ：本地开发，DEBUG=True，启用 debug-toolbar
- prod：生产部署，DEBUG=False，启用各项安全策略

使用时通过 DJANGO_SETTINGS_MODULE 指定，例如：
    DJANGO_SETTINGS_MODULE=zhixue.settings.dev
"""

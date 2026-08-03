# 挚学-大学生学习伙伴智能匹配平台

基于 Django 5.2.12 开发的学习伙伴匹配与协作系统，面向大学生学习场景，围绕伙伴匹配、小组协作、资源共享、AI 助学与成长记录五块核心功能。

## 环境要求

- Python 3.10+
- Django 5.2.12
- SQLite（默认），可切换 MySQL / PostgreSQL

## 快速开始

```bash
# 1. 安装依赖
pip install "django==5.2.12" openai requests

# 2. 进入项目目录
cd Zhixue   # 原 BuddyMatcher 目录

# 3. 数据库迁移
python manage.py makemigrations
python manage.py migrate

# 4. 启动开发服务器
python manage.py runserver

# 5. 浏览器访问 http://127.0.0.1:8000/
```

## 目录结构

```
Zhixue/
├── zhixue/               # 项目配置包
│   ├── settings.py       # 全局配置（数据库、密钥、AI Key、日志）
│   ├── urls.py           # 根路由
│   └── wsgi.py / asgi.py # 部署入口
├── xueban/               # 学伴应用
│   ├── models.py         # 13 个数据模型
│   ├── admin.py          # 管理后台
│   ├── urls.py           # 应用路由（页面 + 接口）
│   ├── library_score.py  # 图书馆行为数据评分算法
│   ├── views/            # 视图包，按业务域拆模块
│   │   ├── auth.py       # 注册、登录、改密
│   │   ├── profile.py    # 用户资料与隐私
│   │   ├── partners.py   # 伙伴匹配与邀请
│   │   ├── chat.py       # 私聊
│   │   ├── groups.py     # 学习小组
│   │   ├── topics.py     # 话题社区
│   │   ├── resources.py  # 文件资源
│   │   └── ...           # 其余模块见包内
│   ├── static/js/        # 前端公共脚本
│   └── templates/        # 页面模板
└── manage.py
```

## 核心功能

- 三步注册收集学习画像（时间类型、节奏、目标、时长、MBTI、未来规划）
- 图书馆借阅/门禁/预约数据计算搭子评分（满分 80），结合画像做多维匹配
- 搭子邀请、私聊、AI 助学回复、礼物互动
- 学习小组：建组、邀请码加入、群聊、成员审核
- 学习任务打卡、专注计时、积分激励、成长轨迹
- 个人云盘（500MB 限额）+ 公共资源库
- 话题发布与审核、意见反馈

## AI 配置

AI 助学默认调用阿里云通义千问（qwen-plus）。密钥通过环境变量注入：

```bash
set QIANWEN_API_KEY=sk-xxxx
set QIANWEN_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1
set QIANWEN_MODEL=qwen-plus
```

仓库内仅保留占位符，使用前请在 settings.py 中填入真实密钥或设置环境变量。

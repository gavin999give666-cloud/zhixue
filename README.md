# 挚学-大学生学习伙伴智能匹配平台

基于 Django 5.2.12 开发的学习伙伴匹配与协作系统，面向大学生学习场景，围绕伙伴匹配、小组协作、资源共享、AI 助学与成长记录五块核心功能。系统采用 Session 鉴权 + 全 JSON 接口的轻客户端架构，前端为服务端渲染页面配合原生 JS 调用接口，无任何前端框架依赖。

## 环境要求

- Python 3.10+
- Django 5.2.12
- SQLite（默认），可切换 MySQL / PostgreSQL
- pip 依赖详见 `requirements.txt`

## 快速开始

```bash
# 1. 安装依赖
pip install -r requirements.txt

# 2. 进入项目根目录（manage.py 所在目录）
cd <项目根目录>

# 3. 数据库迁移
python manage.py migrate

# 4. 初始化演示数据（可选：导入演示账号与示例内容）
python manage.py seed_demo

# 5. 启动开发服务器
python manage.py runserver

# 6. 浏览器访问 http://127.0.0.1:8000/
```

## 默认账号

`seed_demo` 命令会创建 12 个演示学生用户（手机号 `13800000001` ~ `13800000012`，密码统一为 `demo123456`），其中第一个账号兼任平台管理员：

| 角色 | 手机号 | 密码 |
| ---- | ------ | ---- |
| 平台管理员（陈晨） | 13800000001 | demo123456 |
| 普通用户（林晓） | 13800000002 | demo123456 |

另创建 Django 内置站点管理员 `admin`（仅用于 /admin/ 后台），密码 `admin123`。

## 目录结构

```
<项目根目录>/
├── zhixue/               # 项目配置包
│   ├── settings/         # 按环境分离的配置
│   │   ├── base.py       # 公共配置（数据库、密钥、AI Key、日志）
│   │   ├── dev.py        # 本地开发（DEBUG=True）
│   │   └── prod.py       # 生产部署（DEBUG=False，安全策略）
│   ├── urls.py           # 根路由
│   └── wsgi.py / asgi.py # 部署入口
├── xueban/               # 学伴应用
│   ├── models.py         # 数据模型（用户/伙伴/小组/帖子/话题/任务/资源等）
│   ├── admin.py          # 站内管理后台
│   ├── urls.py           # 应用路由（页面 + 接口）
│   ├── library_data.py   # 图书馆行为数据模拟与导入
│   ├── library_score.py  # 图书馆行为数据评分算法
│   ├── similarity_engine.py # 搭子画像多维匹配算法
│   ├── views/            # 视图包，按业务域拆模块（详见下方）
│   ├── static/           # 前端脚本与样式
│   └── templates/        # 页面模板
├── conftest.py           # 测试夹具
└── manage.py
```

### 视图模块

| 模块 | 职责 |
| ---- | ---- |
| `pages.py` | 全部页面渲染（首页/登录/注册/看板/广场/帮助/管理后台等） |
| `auth.py` | 注册、登录、改密、忘记密码（手机号+验证码两步重置） |
| `profile.py` | 用户资料与隐私设置 |
| `partners.py` | 搭子匹配、邀请、处理、解散、评分 |
| `chat.py` | 私聊历史与发送 |
| `ai_chat.py` | AI 助学回复（通义千问） |
| `groups.py` | 学习小组：建组、邀请码、群聊、成员管理 |
| `tasks.py` | 学习任务打卡 |
| `study.py` | 成长轨迹：专注计时、徽章、热力图、雷达图、学科分布 |
| `topics.py` | 话题广场：发布、评论、审核 |
| `post_square.py` | 帖子广场：发帖、评论、点赞、删除 |
| `reports.py` | 举报与拉黑 |
| `resources.py` | 个人云盘与公共资源库（含下载鉴权） |
| `gifts.py` | 搭子礼物互动 |
| `notifications.py` | 通知收件箱 |
| `feedback.py` | 意见反馈 |
| `admin_api.py` | 管理接口：统计、举报处理、用户管理、帖子管理 |
| `decorators.py` | 登录/管理员鉴权装饰器 |
| `helpers.py` | JSON 响应与公共工具 |

## 核心功能

- 三步注册收集学习画像（时间类型、节奏、目标、时长、MBTI、未来规划）
- 图书馆借阅/门禁/预约行为数据计算搭子评分（满分 80），叠加 `similarity_engine.py` 画像多维匹配
- 搭子邀请、私聊、AI 助学回复、礼物互动
- 学习小组：建组、邀请码加入、群聊、成员审核
- 学习任务打卡、专注计时（分学科统计）、积分激励
- 成长轨迹：10 枚徽章墙、学科投入饼图、12 周学习热力图、五维能力雷达图（纯 SVG 自绘，无第三方图表库）
- 个人云盘（500MB 限额）+ 公共资源库，私有文件仅上传者可下载
- 话题广场：发布、评论（评论得积分）、管理员审核
- 帖子广场：发帖、评论、点赞、置顶、删除（作者或管理员）
- 忘记密码：手机号 + 验证码两步验证重置（验证码存 Session，10 分钟有效）
- 管理看板：举报处理、话题审核、用户搜索/重置密码/封禁、帖子置顶/删除
- 站内通知收件箱、意见反馈
- 帮助中心七大静态页：使用指南、常见问题、意见反馈、平台介绍、联系我们、隐私政策、用户协议

## 管理员说明

普通账号注册后默认为普通用户。可通过以下任一方式获得管理员权限：

```bash
# 方式一：运行初始化命令（会一并创建演示数据）
python manage.py seed_demo

# 方式二：手动将某个用户提升为管理员
python manage.py shell -c "from xueban.models import User; User.objects.filter(phone='13800000000').update(role='admin')"
```

管理员登录后访问 `/admin-dashboard/` 进入管理看板。

## AI 配置

AI 助学默认调用阿里云通义千问（qwen-plus）。密钥通过环境变量注入：

```bash
set QIANWEN_API_KEY=sk-xxxx
set QIANWEN_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1
set QIANWEN_MODEL=qwen-plus
```

仓库内仅保留占位符，使用前请在 `zhixue/settings/base.py` 中填入真实密钥或设置环境变量。未配置 AI Key 时，AI 助学接口会返回友好降级提示，不影响其余功能。

## 运行测试

```bash
python -m pytest -v
```

测试覆盖核心业务流程冒烟：注册、登录、忘记密码重置、专注计时记录、任务打卡、管理端举报处理等。
# 学习伙伴匹配系统 - 项目说明

## 项目简介

这是一个基于 Django + HTML 的学习伙伴匹配系统，包含用户注册登录、学习伙伴匹配、资源分享等功能。

## 环境要求

- Python 3.8+
- Django 5.2.12
- SQLite（默认）/ MySQL / PostgreSQL（可选）

## 快速开始

### 1. 安装依赖

```bash
pip install django
```

### 2. 进入项目目录

```bash
cd myproject
```

### 3. 数据库迁移

```bash
python manage.py makemigrations
python manage.py migrate
```

### 4. 创建超级用户（可选）

```bash
python manage.py createsuperuser
# 按提示输入用户名、邮箱和密码
name:superuser
email:superuser@super.com
Password:123456
```

### 5. 启动开发服务器

```bash
python manage.py runserver
```

### 6. 访问应用

打开浏览器访问：http://127.0.0.1:8000/

## 功能模块

### 前端页面

- 首页（发现页）- `/`
- 学习室 - `/dashboard/`
- 学习伙伴 - `/study-partner/`
- 觅友广场 - `/find-partner/`
- 我的小组 - `/my-group/`
- 帖子广场 - `/post-square/`
- 成长轨迹 - `/growth-track/`
- 资源驿站 - `/resource-station/`
- 资源探索 - `/resource-explore/`
- 个人设置 - `/settings/`
- 登录 - `/login/`
- 注册（三步）- `/register/step1/`, `/register/step2/`, `/register/step3/`

### 后端 API

- 用户登录 - `POST /api/login/`
- 用户注册 - `POST /api/register/`
- 获取用户信息 - `GET /api/user/info/`
- 更新用户信息 - `POST /api/user/update/`
- 退出登录 - `POST /api/logout/`

### Admin 后台

访问地址：http://127.0.0.1:8000/admin/
默认超级用户：

- 用户名：admin
- 密码：admin123

## 数据库结构

### 主要表

- `users` - 用户表
- `articles` - 文章表
- `tasks` - 任务表
- `study_groups` - 学习小组表
- `group_members` - 小组成员表
- `messages` - 消息表
- `resources` - 资源表
- `achievements` - 成就表
- `user_achievements` - 用户成就表
- `notifications` - 通知表
- `feedback` - 反馈表

### SQL 文件

- `myapp/sql/init.sql` - 数据库初始化脚本
- `myapp/sql/mock_data.sql` - 模拟数据插入脚本

### 配置文件

- `myapp/config/database.php` - 数据库配置（支持 SQLite/MySQL/PostgreSQL）

## 项目结构

```
myproject/
├── myapp/
│   ├── templates/          # HTML 模板文件
│   ├── static/            # 静态文件（CSS、JS、图片）
│   ├── models.py          # 数据模型
│   ├── views.py           # 视图函数
│   ├── urls.py            # URL 路由配置
│   ├── admin.py           # Admin 后台配置
│   ├── sql/              # SQL 脚本
│   │   ├── init.sql
│   │   └── mock_data.sql
│   └── config/           # 配置文件
│       └── database.php
├── myproject/
│   ├── settings.py        # 项目设置
│   ├── urls.py           # 主路由配置
│   └── wsgi.py           # WSGI 配置
├── manage.py              # Django 管理脚本
├── db.sqlite3            # SQLite 数据库文件
└── README.md             # 项目说明

## 常见问题

### Q: 如何修改端口？
A: 运行 `python manage.py runserver 8001` 使用 8001 端口

### Q: 如何清空数据库？
A: 删除 `db.sqlite3` 文件，然后重新运行 `python manage.py migrate`

### Q: 如何查看数据库？
A: 运行 `python manage.py shell` 进入 Django Shell，使用 ORM 查询

### Q: 如何切换到 MySQL？
A: 修改 `myproject/settings.py` 中的 DATABASES 配置

## 技术栈
- 后端：Django 5.2.12
- 前端：HTML5 + CSS3 + JavaScript
- 数据库：SQLite3（可切换 MySQL/PostgreSQL）
- ORM：Django ORM

## 注意事项
1. 首次运行前请确保已安装 Django
2. 数据库文件 `db.sqlite3` 会自动创建
3. 开发服务器仅用于测试，生产环境请使用 WSGI/ASGI
4. 修改代码后服务器会自动重载
5.根目录内create_开头的文件为临时填充代码，仅作测试使用。

## 联系方式
如有问题请联系项目维护者。
```

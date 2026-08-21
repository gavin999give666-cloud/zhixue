# BuddyMatcher 企业级商用升级方案

## 概要

将觅知-智能学习伙伴匹配系统从半成品状态升级为企业级可直接商用落地产品。项目基于 Django 5.2 + 原生 HTML/CSS/JS，包含 16 个页面、12 个数据模型、52 个 API 接口。当前存在严重安全漏洞、代码质量问题、前端粗制滥造和功能缺失，需系统性升级。

**实施策略**：先出具方案书 HTML 文档，再按 7 个阶段逐步实施，通过多子代理并行协作完成。

## 当前状态分析

### 安全漏洞（P0 - 阻断级）

| 编号 | 问题 | 位置 | 证据 |
|------|------|------|------|
| S1 | 密码 SHA-256 无盐哈希 | `xueban/views/auth.py` hash_password | `hashlib.sha256(password.encode()).hexdigest()` |
| S2 | 全局 `@csrf_exempt` | 所有 view 文件 | 每个 API 函数都标注 |
| S3 | DEBUG=True + SECRET_KEY 硬编码 | `zhixue/settings.py:13-18` | 有硬编码默认密钥 |
| S4 | XSS: innerHTML 渲染用户数据 | 12 个模板 | 85 处 innerHTML 拼接用户可控数据 |
| S5 | 评分接口越权 | `partners.py:378-396` | `refresh_partner_score` 无权限校验 |
| S6 | 文件下载越权 | `resources.py:247-265` | `download_resource` 无所有权校验 |
| S7 | 无速率限制 | 全局 | 无限流中间件 |
| S8 | 文件名路径遍历 | `resources.py:54` | `fs.save(wenjian.name, wenjian)` |

### 代码质量问题（P1）

| 编号 | 问题 | 证据 |
|------|------|------|
| Q1 | 拼音变量名遍布 | `dang_qian_yonghu`/`pipai_du`/`yonghu_id`/`wenjian`/`jieshouzhe` 等 |
| Q2 | 无分页 | 所有列表接口全量返回 |
| Q3 | 零测试覆盖 | 无 test 文件 |
| Q4 | N+1 查询 | `fetch_recent_conversations` 循环内逐个查询 |
| Q5 | 无事务管理 | 礼物发送两次独立 save 无 atomic |
| Q6 | 未用 DRF | 全函数视图 + 手动 JsonResponse |
| Q7 | 手动 dict 序列化 | 无 serializer 层 |
| Q8 | JSON 解析不一致 | 部分用 `parse_json_body`，部分用 `json.loads` |
| Q9 | CSV 每次重读 | `library_score.py` 每次注册读 3 个 CSV |

### 前端问题（P1）

| 编号 | 问题 | 证据 |
|------|------|------|
| F1 | 无 base 模板继承 | 16 个模板各自完整 HTML |
| F2 | CSS/JS 重复 16 遍 | navbar/footer/modal 样式重复 |
| F3 | 硬编码 mock 数据 | `dashboard.html` SVG 图表和搭子信息为静态 |
| F4 | alert() 反馈 | 全站用 alert 做用户提示 |
| F5 | 无表单验证 | 前端无输入校验 |
| F6 | 无可访问性 | 无 ARIA 标签 |
| F7 | 颜色不一致 | `#FF7A2E` vs `#f77a28` |

### 架构问题（P2）

| 编号 | 问题 |
|------|------|
| A1 | 无 API 版本控制 |
| A2 | 无 service 层 |
| A3 | 无缓存层 |
| A4 | 聊天无 WebSocket |
| A5 | 单一 settings.py |
| A6 | 无 CI/CD |

### 功能缺失（P2）

| 编号 | 问题 |
|------|------|
| G1 | 无实时聊天 |
| G2 | 无邮件通知 |
| G3 | 无密码重置 |
| G4 | 帖子广场不完整 |
| G5 | 无举报/拉黑 |
| G6 | 无搜索功能 |

## 拟定变更

### 交付物一：方案书 HTML 文档

**文件**: `e:\31939\下载\软著\学习搭子\软著版本\upgrade_proposal.html`

使用 `html-report` 技能生成企业级商用升级方案书，包含以下章节：
1. 项目概述与现状审计
2. 安全加固方案（P0）
3. 代码质量提升方案（P1）
4. 前端现代化方案（P1）
5. 架构升级方案（P2）
6. 功能补全方案（P2）
7. 实施计划与并行协作策略
8. 验证与质量保障

### 交付物二：分阶段代码实施

#### 阶段零：工程基础设施搭建（前置依赖）

**文件变更**:
- 新建 `requirements.txt` / `requirements-dev.txt`
- `zhixue/settings.py` → `zhixue/settings/{base,dev,prod}.py`
- 新建 `.env.example`
- 更新 `manage.py` 指向 `zhixue.settings.dev`
- 新建 `conftest.py` + `pytest.ini`

**为什么**: 环境分离是所有安全修复的前提，必须最先完成。

**怎么做**: 
1. 创建 settings 包，base.py 放公共配置，dev.py 放 DEBUG=True，prod.py 放安全配置
2. SECRET_KEY/DEBUG/ALLOWED_HOSTS/DATABASE_URL 全部从环境变量读取
3. 锁定依赖：django==5.2, djangorestframework, django-ratelimit, channels, channels-redis, python-dotenv, pytest-django, factory-boy

#### 阶段一：安全漏洞修复（P0）

**文件变更与具体操作**:

**S1 密码存储迁移** — `xueban/views/auth.py`
- 将 `hash_password` 改为 Django 内置 `make_password`（PBKDF2）
- 旧用户惰性迁移：登录时检测旧 SHA-256 哈希格式，验证成功后用 `make_password` 重新哈希
- 新增 migration 添加 `password_algo` 字段标记哈希算法

**S2 CSRF 防护恢复** — 所有 `xueban/views/*.py`
- 移除所有 `@csrf_exempt` 装饰器
- 确认 `api.js` 的 `getCSRFToken()` 已正确从 cookie 读取
- 登录接口需确保首次响应设置 csrftoken cookie
- 配置 `CSRF_TRUSTED_ORIGINS`

**S3 生产配置** — `zhixue/settings/prod.py`
- DEBUG=False, SECURE_SSL_REDIRECT=True, SESSION_COOKIE_SECURE=True
- CSRF_COOKIE_SECURE=True, SECURE_HSTS_SECONDS=31536000
- SECURE_CONTENT_TYPE_NOSNIFF=True, SECURE_BROWSER_XSS_FILTER=True

**S4 XSS 修复** — 12 个 `xueban/templates/*.html`
- 将所有 `innerHTML = ...${userData}...` 替换为 `textContent` 或 DOM API
- 对必须渲染 HTML 的场景引入 DOMPurify
- 逐模板审查 85 处 innerHTML

**S5 评分接口鉴权** — `xueban/views/partners.py`
- `refresh_partner_score` 改为仅允许修改自己的评分
- `target_user_id` 必须等于 `request.session['user_id']`

**S6 文件下载鉴权** — `xueban/views/resources.py`
- `download_resource` 增加校验：文件公开 OR 请求者为所有者 OR 为所有者的已结对搭子

**S7 速率限制** — `zhixue/settings/base.py` + 各 view
- 引入 `django-ratelimit`
- 登录/注册 5 次/分钟，通用 API 60 次/分钟，文件上传 10 次/分钟

**S8 文件名安全** — `xueban/views/resources.py`
- 上传时用 `uuid4().hex + 扩展名` 生成存储文件名
- 原始文件名仅存 DB 的 `filename` 字段
- 增加扩展名白名单校验

#### 阶段二：代码质量提升（P1 后端）

**Q1 变量重命名** — 所有 `xueban/views/*.py` + `library_score.py`
- 建立映射表：`dang_qian_yonghu`→`current_user`, `pipai_du`→`match_score`, `yonghu_id`→`user_id`, `wenjian`→`file_obj`, `jieshouzhe`→`receiver`, `liwu_leixing`→`gift_type`, `dazi_id`→`partner_id` 等
- 逐文件重命名，每文件完成后验证

**Q3 测试体系** — 新建 `tests/` 目录
- `tests/test_auth.py`: 登录/注册/改密/密码迁移
- `tests/test_partners.py`: 推荐算法/邀请/接受/拒绝/删除
- `tests/test_gifts.py`: 送礼事务/积分联动/余额不足
- `tests/test_resources.py`: 上传/下载权限/空间限制
- 使用 `factory_boy` 构建测试数据

**Q5 事务管理** — `xueban/views/gifts.py`
- `send_buddy_gift` 包裹 `transaction.atomic`
- 积分扣减使用 `select_for_update` 防并发

**Q8 JSON 解析统一** — 所有 view 文件
- 移除直接 `json.loads(request.body)`，统一用 `parse_json_body`

**Q9 CSV 缓存** — `xueban/library_score.py`
- 模块级缓存 CSV 统计结果，避免每次注册重读

#### 阶段三：前端现代化（P1）

**F1 base 模板** — 新建 `xueban/templates/base.html`
- 抽取 navbar、footer、modal 容器、公共 CSS/JS
- 16 个模板改为 `{% extends 'base.html' %}` + `{% block content %}`

**F2 设计系统** — 新建 `xueban/static/css/design-system.css`
- CSS 变量：`--color-primary: #FF7A2E`, `--spacing-*`, `--radius-*`
- 统一所有颜色引用，抽取公共组件样式

**F3 硬编码数据清理** — `xueban/templates/dashboard.html`
- SVG 图表和搭子信息改为从 API 动态加载

**F4 交互提升** — 新建 `xueban/static/js/components.js`
- Toast 通知组件替换 `alert()`
- 加载骨架屏组件
- 前端表单验证工具函数

**F6 可访问性** — 所有模板
- 补全 ARIA 标签，确保键盘导航

#### 阶段四：DRF 迁移与 API 现代化

**文件变更**:
- 新建 `xueban/serializers.py` — 8+ Serializer 类
- 新建 `xueban/permissions.py` — IsOwner, IsOwnerOrPartner, IsGroupMember
- 逐模块迁移函数视图 → ViewSet
- `xueban/urls.py` 引入 `/api/v1/` 版本前缀
- 所有列表接口引入 DRF PageNumberPagination

**关键决策**: 保持 API 响应结构 `{success, message, ...}` 不变，前端无需同步改动。

#### 阶段五：架构升级（P2）

**A2 Service 层** — 新建 `xueban/services/` 目录
- 推荐算法、礼物逻辑、评分计算从 view 下沉到 service

**A4 实时聊天** — 新建 `xueban/consumers.py`
- Django Channels + WebSocket
- `ChatConsumer` 管理连接、消息推送、在线状态
- 前端 WebSocket 客户端替代轮询

**A3 缓存层** — `zhixue/settings/base.py`
- 配置 Redis CACHES backend
- 推荐结果、搭子评分等热数据缓存

**A5 容器化** — 新建 `Dockerfile` + `docker-compose.yml`

**A6 CI/CD** — 新建 `.github/workflows/ci.yml`

#### 阶段六：功能补全（P2）

- **G4 帖子广场**: 新增 Post/PostLike/PostComment 模型，实现发帖/点赞/评论
- **G2 邮件通知**: 配置 email backend，关键通知触发邮件
- **G3 密码重置**: 基于邮箱的密码重置流程
- **G5 举报拉黑**: 新增 Report/Block 模型
- **G6 搜索功能**: 全局搜索（用户/小组/资源/帖子）

#### 阶段七：N+1 查询与性能优化

**Q4 N+1 修复** — `xueban/views/chat.py`
- `fetch_recent_conversations` 重写为单 SQL
- `fetch_post_feed` 使用 `annotate(member_count=Count(...))`

**Q2 分页** — 与 DRF 迁移同步
- 索引审查：为 ChatMessage(sender_id, receiver_id, created_at) 等添加复合索引

## 子代理协作策略

### 并行波次

```
波次1（阶段零 + 阶段一无依赖项）
├── 代理A：工程基础设施（requirements/settings/env分离）
├── 代理B：XSS修复（12模板85处innerHTML）—— 与后端文件不重叠
├── 代理C：接口鉴权修复（partners.py/resources.py）—— 纯view层
└── 代理D：CSRF移除+速率限制 —— 需等代理A完成settings分离

波次2（阶段二代码质量 + 阶段三前端）
├── 代理E1：auth.py + library_score.py 变量重命名
├── 代理E2：partners.py + gifts.py 变量重命名
├── 代理E3：resources.py + chat.py 变量重命名
├── 代理F：base模板体系（base.html + 16模板改造）
├── 代理G：事务管理 + JSON统一 + CSV缓存
└── 代理H：测试编写（待E完成后启动）

波次3（阶段四DRF + 阶段七性能）
├── 代理I：DRF Serializer + Permission 设计
├── 代理J：N+1查询修复 + 索引优化
└── 代理K：DRF ViewSet 逐模块迁移（依赖代理I）

波次4（阶段五架构 + 阶段六功能）
├── 代理L：Service 层重构
├── 代理M：Django Channels 实时聊天
├── 代理N：Docker + CI/CD
├── 代理O：帖子广场功能补全
├── 代理P：邮件通知 + 密码重置
└── 代理Q：举报拉黑 + 搜索
```

### 冲突避免规则

1. **文件级锁**: 同一文件同一时间仅一个代理修改
2. **settings.py 串行**: 所有 settings 修改由代理A统一处理
3. **models.py 串行**: 模型变更由指定代理统一执行
4. **前端独立**: 前端改造与后端改造文件不重叠，可全程并行
5. **测试后置**: 测试编写在对应功能完成后启动

## 假设与决策

1. **前向兼容**: 保持对现有用户数据的前向兼容（SQLite → PostgreSQL 迁移保留存量数据）
2. **前端策略**: 不引入 React/Vue，仍以 Django 模板 + 原生 JS 为基础现代化改造（降低迁移风险）
3. **实时聊天**: 采用 Django Channels + WebSocket，非第三方 SaaS
4. **部署目标**: 单节点或小规模集群，PostgreSQL + Redis
5. **优先级**: 安全(P0) > 代码质量(P1) > 架构(P2) > 功能(P2)
6. **DRF 响应格式**: 保持 `{success, message, ...}` 结构不变，前端无需同步改动
7. **密码迁移**: 惰性升级策略，旧 SHA-256 仍可验证，登录后自动升级

## 技术选型

| 决策点 | 选型 | 理由 |
|--------|------|------|
| 密码哈希 | Django PBKDF2 | 零依赖、原生支持 |
| API 框架 | DRF | Django 生态标准 |
| 实时通信 | Django Channels 4 | 原生 ASGI 集成 |
| 限流 | django-ratelimit | 装饰器式、简单 |
| 缓存 | Redis | 同时服务 Channels 和缓存 |
| 前端策略 | 模板继承 + 原生 JS | 迁移成本最低 |
| 容器化 | Docker + compose | 单机部署足够 |
| 测试 | pytest-django + factory_boy | Python 生态标准 |
| API 文档 | drf-spectacular | DRF 原生 OpenAPI 生成 |

## 验证步骤

### 安全验证清单

| 验证项 | 方法 | 通过标准 |
|--------|------|----------|
| 密码哈希 | 检查 DB password 字段 | 含 `pbkdf2_` 前缀 |
| CSRF | 不带 token 发 POST | 返回 403 |
| DEBUG | 访问不存在 URL | 不暴露调试页 |
| XSS | 注入 `<script>` 到 bio/comment | 不执行 |
| 越权评分 | A 用户改 B 评分 | 返回 403 |
| 越权下载 | 下载他人私有文件 | 返回 403 |
| 速率限制 | 快速连续请求 | 第 6 次返回 429 |
| 路径遍历 | 上传 `../` 文件名 | 文件名 UUID 化 |

### 自动化测试策略

- 单元测试（70%）: service 函数、序列化器，核心模块覆盖率 ≥ 80%
- 集成测试（20%）: API 端到端，覆盖鉴权/权限/事务/分页
- E2E 测试（10%）: 浏览器自动化验证关键用户旅程

### 性能基准

| 接口 | 当前 | 目标 |
|------|------|------|
| 推荐搭子 | 全表扫描 | < 200ms |
| 最近会话 | N+1 查询 | < 100ms |
| 帖子广场 | 循环 count | < 300ms |
| 文件列表 | 全量返回 | < 100ms |
| 注册 | 读 3 个 CSV | < 500ms |

### 上线检查清单

- `python manage.py check --deploy` 零 warning
- 所有密码已迁移至 PBKDF2
- DEBUG=False，静态文件由 nginx 服务
- HTTPS 强制跳转生效
- CSRF/Session cookie 设置 Secure + HttpOnly
- 速率限制在生产配置中启用
- Redis 缓存可用
- 日志收集配置完成
- 数据备份策略就绪

## 风险与缓解

| 风险 | 缓解措施 |
|------|----------|
| CSRF 移除后前端请求失败 | 分批移除，先确保 api.js token 机制正确 |
| 密码迁移导致老用户无法登录 | 惰性迁移，旧哈希仍可验证 |
| DRF 迁移破坏响应格式 | 保持 `{success, message, ...}` 结构 |
| 变量重命名引入 bug | 每文件重命名后立即运行测试 |
| Channels ASGI 兼容问题 | 先在开发环境验证，保留 WSGI 回退 |

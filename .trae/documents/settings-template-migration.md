# settings.html 模板迁移计划

## 概述

将 `settings.html` 迁移到 Django 模板继承体系，继承 `base.html`。这是 BuddyMatcher 项目模板迁移的第三步（前两步 dashboard.html 和 find_partner.html 已完成）。迁移后用 Grep 验证所有三个核心页面均已正确继承。

## 当前状态分析

### 已完成的工作
- `templates/base.html` — 基础模板，包含导航栏、全局 CSS/JS 引入（已创建并验证）
- `static/css/design-system.css` — CSS 设计系统，包含变量、全局重置、导航栏、卡片、按钮等组件样式（已创建并验证）
- `templates/dashboard.html` — 已迁移，以 `{% extends "base.html" %}` 开头
- `templates/find_partner.html` — 已迁移，以 `{% extends "base.html" %}` 开头

### settings.html 当前结构（未迁移）

文件路径：`e:\31939\下载\软著\学习搭子\软著版本\BuddyMatcher\xueban\templates\settings.html`
文件大小：约 69KB（1786 行）

| 行号范围 | 内容 | 迁移处理 |
|----------|------|----------|
| 1-6 | DOCTYPE, html, head, meta, title | 删除（base.html 已提供） |
| 7-963 | `<style>` 页面 CSS | 拆分：冗余样式删除，页面特有样式移入 `{% block extra_css %}` |
| 964 | `</head>` | 删除 |
| 965 | `<body>` | 删除 |
| 966-982 | `<nav>` 导航栏 HTML | 删除（base.html 已提供） |
| 983-1095 | 主内容区（.container > .main-wrapper） | 移入 `{% block content %}` |
| 1096-1118 | 邀请详情弹窗（#inviteDetailModal） | 移入 `{% block content %}` |
| 1119-1151 | 反馈弹窗（#feedbackModal） | 移入 `{% block content %}` |
| 1153 | `<script src="/static/js/api.js">` | 删除（base.html 已全局引入） |
| 1154-1769 | `<script>` 页面特有 JS | 移入 `{% block extra_js %}`，需添加 null check 兼容性修复 |
| 1770-1784 | 帮助弹窗（#libraryDataHelpModal） | 移入 `{% block content %}` |
| 1785-1786 | `</body></html>` | 删除 |

### 需要删除的冗余 CSS（第 8-84 行）

这些样式已在 `design-system.css` 中定义，迁移时删除：
- `* { margin:0; padding:0; box-sizing:border-box; }` — 全局重置
- `body { font-family; background-color; }` — body 基础样式
- `.navbar` 及相关类（navbar-container, logo, nav-menu, nav-menu li a, user-info, user-name, user-status, user-avatar, user-points）— 导航栏样式

### 需要保留的页面特有 CSS（第 85-963 行）

所有 `.container`、`.main-wrapper`、`.main-content`、`.settings-card`、`.card-header`、`.save-btn`、`.profile-section`、`.avatar-section`、`.form-group`、`.form-input`、`.tags-section`、`.status-section`、`.preferences-card`、`.privacy-card`、`.password-card`、`.right-sidebar`、`.notification-card`、`.help-modal-overlay`、`.modal-overlay`、`.feedback-modal` 等页面特有样式。

### JS 兼容性问题

settings.html 的 `updateNavUserInfo` 函数（第 1332-1343 行）和 `handleAvatarUpload` 函数（第 1431 行）直接访问导航栏元素 ID（`navUserName`、`navUserStatus`、`navUserPoints`、`navUserAvatar`）而**没有 null check**。

迁移后这些元素将不存在（旧导航栏被删除，base.html 使用不同的 ID：`userName`、`userAvatar`），直接访问会导致 `Cannot set property of null` 错误。

**解决方案**：仿照已迁移的 dashboard.html 和 find_partner.html 的模式，添加 null check。这不是业务逻辑修改，而是兼容性修复——函数行为（更新导航栏用户信息）不变，只是在元素不存在时静默跳过。

## 拟定变更

### 文件 1：`templates/settings.html`（修改）

#### 变更内容：重写为继承 base.html 的模板

**新文件结构：**

```
{% extends "base.html" %}

{% block title %}设置 - 觅知{% endblock %}

{% block extra_css %}
<style>
    /* .content-area 覆盖（与 dashboard.html / find_partner.html 一致） */
    .content-area { max-width: none; padding-top: 60px; }

    /* .container 调整：移除 margin-top: 80px（content-area 已处理顶部间距） */
    .container { padding: 0 20px; max-width: 1200px; margin-left: auto; margin-right: auto; }

    /* 第 92-963 行的所有页面特有样式原样保留 */
    /* .main-wrapper, .main-content, .settings-card, .card-header, ... */
</style>
{% endblock %}

{% block content %}
<!-- 第 983-1095 行：主内容区 -->
<div class="container">
    <div class="main-wrapper">
        <div class="main-content">
            ...设置页面内容...
        </div>
        <div class="right-sidebar">
            ...通知卡片...
        </div>
    </div>
</div>

<!-- 第 1096-1118 行：邀请详情弹窗 -->
<div class="modal-overlay" id="inviteDetailModal" style="display: none;">
    ...
</div>

<!-- 第 1119-1151 行：反馈弹窗 -->
<div class="modal-overlay" id="feedbackModal">
    ...
</div>

<!-- 第 1770-1784 行：帮助弹窗 -->
<div class="help-modal-overlay" id="libraryDataHelpModal">
    ...
</div>
{% endblock %}

{% block extra_js %}
<script>
    // 第 1154-1769 行：页面特有 JavaScript 原样保留
    // 仅对 updateNavUserInfo 和 handleAvatarUpload 添加 null check
</script>
{% endblock %}
```

#### JS null check 修改详情

**修改 1：`updateNavUserInfo` 函数（原第 1332-1343 行）**

原代码：
```javascript
function updateNavUserInfo(user) {
    document.getElementById('navUserName').textContent = user.nickname;
    document.getElementById('navUserStatus').textContent = user.status || '学习中';
    document.getElementById('navUserPoints').textContent = `🍊 ${user.points || 0}`;
    if (user.avatar) {
        document.getElementById('navUserAvatar').innerHTML = `<img src="${user.avatar}" style="width: 100%; height: 100%; border-radius: 50%; object-fit: cover;">`;
    } else {
        document.getElementById('navUserAvatar').textContent = user.nickname.charAt(0);
    }
    const notificationDate = document.getElementById('notificationDate');
    const now = new Date();
    notificationDate.textContent = `${now.getFullYear()}年${String(now.getMonth() + 1).padStart(2, '0')}月${String(now.getDate()).padStart(2, '0')}日`;
}
```

修改后（添加 null check，与 dashboard.html 模式一致）：
```javascript
function updateNavUserInfo(user) {
    const navUserName = document.getElementById('navUserName');
    const navUserStatus = document.getElementById('navUserStatus');
    const navUserPoints = document.getElementById('navUserPoints');
    const navUserAvatar = document.getElementById('navUserAvatar');
    if (navUserName) navUserName.textContent = user.nickname;
    if (navUserStatus) navUserStatus.textContent = user.status || '学习中';
    if (navUserPoints) navUserPoints.textContent = `🍊 ${user.points || 0}`;
    if (navUserAvatar) {
        if (user.avatar) {
            navUserAvatar.innerHTML = `<img src="${user.avatar}" style="width: 100%; height: 100%; border-radius: 50%; object-fit: cover;">`;
        } else {
            navUserAvatar.textContent = user.nickname.charAt(0);
        }
    }
    const notificationDate = document.getElementById('notificationDate');
    const now = new Date();
    if (notificationDate) notificationDate.textContent = `${now.getFullYear()}年${String(now.getMonth() + 1).padStart(2, '0')}月${String(now.getDate()).padStart(2, '0')}日`;
}
```

**修改 2：`handleAvatarUpload` 函数（原第 1431 行）**

原代码：
```javascript
document.getElementById('navUserAvatar').innerHTML = `<img src="${avatarData}" style="width: 100%; height: 100%; border-radius: 50%; object-fit: cover;">`;
```

修改后：
```javascript
const navAvatar = document.getElementById('navUserAvatar');
if (navAvatar) navAvatar.innerHTML = `<img src="${avatarData}" style="width: 100%; height: 100%; border-radius: 50%; object-fit: cover;">`;
```

#### 关于导航高亮

settings.html 没有对应的导航菜单项（base.html 导航菜单为：仪表盘、找搭子、小组、广场、资源站、成长轨迹，无"设置"项），因此不设置 `{% block nav_xxx %}active{% endblock %}`。

### 文件 2：无新文件创建

本步骤不创建任何新文件，仅修改现有的 `settings.html`。

## 假设与决策

1. **假设**：dashboard.html 和 find_partner.html 的迁移模式（覆盖 `.content-area`、移除冗余 CSS、JS 添加 null check）是正确且经过验证的，settings.html 应遵循相同模式。

2. **决策**：添加 JS null check 被视为兼容性修复而非业务逻辑修改。函数行为不变（尝试更新导航栏用户信息），只是在目标元素不存在时静默跳过，避免运行时错误。这与已迁移的两个模板的处理方式完全一致。

3. **决策**：不修改 base.html 的导航栏 ID（`userName`、`userAvatar`）来匹配 settings.html 的旧 ID（`navUserName`、`navUserAvatar`），因为 dashboard.html 和 find_partner.html 已采用 null check 方式处理，保持一致性。

4. **假设**：`{% load static %}` 已在 base.html 中声明，子模板无需重复声明（Django 模板继承机制保证）。

5. **决策**：帮助弹窗 HTML（原位于 `</script>` 之后、`</body>` 之前）移入 `{% block content %}` 而非 `{% block extra_js %}`，因为它是 HTML 内容而非脚本。

## 验证步骤

1. **Grep 验证 extends**：确认 settings.html 以 `{% extends "base.html" %}` 开头
   ```
   Grep pattern: "^{% extends" in settings.html
   ```

2. **Grep 验证所有三个核心页面**：确认 dashboard.html、find_partner.html、settings.html 均以 extends 开头
   ```
   Grep pattern: "^{% extends" in templates/ directory
   ```

3. **Grep 验证无残留 DOCTYPE**：确认 settings.html 不再包含 `<!DOCTYPE html>`
   ```
   Grep pattern: "<!DOCTYPE" in settings.html → 应无匹配
   ```

4. **Grep 验证无残留 navbar**：确认 settings.html 不再包含 `<nav class="navbar">`
   ```
   Grep pattern: "<nav class=\"navbar\">" in settings.html → 应无匹配
   ```

5. **Grep 验证无残留 api.js 引入**：确认 settings.html 不再包含 `<script src="/static/js/api.js">`
   ```
   Grep pattern: "static/js/api.js" in settings.html → 应无匹配（base.html 已全局引入）
   ```

6. **Read 验证文件结构**：读取迁移后的 settings.html 前 20 行，确认结构为 extends → title → extra_css → content → extra_js

## 执行步骤

1. 读取 settings.html 完整内容（分段读取：1-400, 400-800, 800-1200, 1200-1786）
2. 构建新文件内容：
   - extends + title + nav block 声明
   - extra_css：.content-area 覆盖 + .container 调整 + 第 85-963 行页面特有样式
   - content：第 983-1095 行 + 第 1096-1118 行 + 第 1119-1151 行 + 第 1770-1784 行
   - extra_js：第 1154-1769 行（含 null check 修改）
3. 用 Write 工具写入新 settings.html
4. 执行验证步骤 1-6

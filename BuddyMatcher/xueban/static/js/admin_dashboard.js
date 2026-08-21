/* === 管理看板数据加载 === */

const loadErrorHtml =
    '<div class="empty-state">' +
    '<div class="empty-icon">⚠️</div>' +
    '<div class="empty-title">加载失败</div>' +
    '<div class="empty-desc">请稍后重试</div>' +
    '</div>';

function setStat(id, value) {
    const el = document.getElementById(id);
    if (el) el.textContent = (value === null || value === undefined) ? '--' : value;
}

async function apiFetch(url) {
    const response = await fetch(url, { headers: { 'X-Requested-With': 'XMLHttpRequest' } });
    if (!response.ok) throw new Error('HTTP ' + response.status);
    return response.json();
}

/* 平台统计（4 个接口之一：/api/admin/overview/） */
async function loadOverview() {
    const statIds = [
        'statUserCount', 'statPartnerCount', 'statGroupCount', 'statPostCount',
        'statFileCount', 'statFeedbackCount', 'statPendingReports'
    ];
    try {
        const result = await apiFetch('/api/admin/overview/');
        if (!result.success) throw new Error(result.message || '加载失败');
        setStat('statUserCount', result.user_count);
        setStat('statPartnerCount', result.partner_count);
        setStat('statGroupCount', result.group_count);
        setStat('statPostCount', result.post_count);
        setStat('statFileCount', result.file_count);
        setStat('statFeedbackCount', result.feedback_count);
        setStat('statPendingReports', result.pending_reports);
    } catch (e) {
        console.error('加载平台统计失败:', e);
        statIds.forEach(function(id) { setStat(id, '--'); });
    }
}

/* 最近注册用户（/api/admin/recent-users/） */
async function loadRecentUsers() {
    const container = document.getElementById('recentUsersContainer');
    try {
        const result = await apiFetch('/api/admin/recent-users/');
        if (!result.success) throw new Error(result.message || '加载失败');
        const users = result.users || [];
        if (!users.length) {
            container.innerHTML =
                '<div class="empty-state">' +
                '<div class="empty-icon">🧑‍🎓</div>' +
                '<div class="empty-title">暂无注册用户</div>' +
                '</div>';
            return;
        }
        let html = '';
        users.forEach(function(u) {
            html += '<div class="user-list-item">' +
                '<div class="avatar-circle avatar-sm">' + escapeHtml((u.nickname || 'U').charAt(0)) + '</div>' +
                '<div class="user-info">' +
                '<div class="user-name">' + escapeHtml(u.nickname || '匿名用户') + '</div>' +
                '<div class="user-phone">' + escapeHtml(u.phone || '') + '</div>' +
                '</div>' +
                '<div class="user-time">' + escapeHtml(u.created_at || '') + '</div>' +
                '</div>';
        });
        container.innerHTML = html;
    } catch (e) {
        console.error('加载最近用户失败:', e);
        container.innerHTML = loadErrorHtml;
    }
}

/* 待办事项（/api/admin/todos/） */
async function loadTodos() {
    const container = document.getElementById('todosContainer');
    try {
        const result = await apiFetch('/api/admin/todos/');
        if (!result.success) throw new Error(result.message || '加载失败');
        const reports = result.reports || [];
        const topics = result.topics || [];

        const badge = document.getElementById('todoBadge');
        if (badge) badge.textContent = '待处理 ' + (reports.length + topics.length);

        if (!reports.length && !topics.length) {
            container.innerHTML =
                '<div class="empty-state">' +
                '<div class="empty-icon">✅</div>' +
                '<div class="empty-title">暂无待办事项</div>' +
                '<div class="empty-desc">举报与话题审核都已处理完毕</div>' +
                '</div>';
            return;
        }

        let html = '';
        reports.forEach(function(r) {
            html += '<div class="admin-todo-item report">' +
                '<div class="admin-todo-icon">🚨</div>' +
                '<div class="admin-todo-body">' +
                '<div class="admin-todo-title"><span class="badge badge-danger">举报</span> ' +
                escapeHtml(r.report_type_display || '举报') + ' · 被举报：' + escapeHtml(r.target_user_nickname || '未知') +
                '（举报人：' + escapeHtml(r.reporter_nickname || '匿名') + '）</div>' +
                '<div class="admin-todo-desc">' + escapeHtml(r.description || '') + '</div>' +
                '<div class="admin-todo-time">' + escapeHtml(r.created_at || '') + '</div>' +
                '<div class="todo-actions">' +
                '<button class="todo-btn pass" onclick="handleReportAction(' + r.id + ', \'resolved\')">查实处理</button>' +
                '<button class="todo-btn deny" onclick="handleReportAction(' + r.id + ', \'dismissed\')">核实驳回</button>' +
                '</div>' +
                '</div>' +
                '</div>';
        });
        topics.forEach(function(t) {
            html += '<div class="admin-todo-item topic">' +
                '<div class="admin-todo-icon">🗂️</div>' +
                '<div class="admin-todo-body">' +
                '<div class="admin-todo-title"><span class="badge badge-warning">话题审核</span> ' +
                escapeHtml(t.title || '') + '</div>' +
                '<div class="admin-todo-desc">创建者：' + escapeHtml(t.creator_nickname || '未知') + '</div>' +
                '<div class="admin-todo-time">' + escapeHtml(t.created_at || '') + '</div>' +
                '<div class="todo-actions">' +
                '<button class="todo-btn pass" onclick="handleTopicAction(' + t.id + ', \'approve\')">审核通过</button>' +
                '<button class="todo-btn deny" onclick="handleTopicAction(' + t.id + ', \'reject\')">拒绝</button>' +
                '</div>' +
                '</div>' +
                '</div>';
        });
        container.innerHTML = html;
    } catch (e) {
        console.error('加载待办事项失败:', e);
        container.innerHTML = loadErrorHtml;
    }
}

/* ===== 举报处理：resolved=查实 dismissed=驳回 ===== */
async function handleReportAction(reportId, action) {
    const actionText = action === 'resolved' ? '查实处理' : '驳回';
    if (!confirm('确认对这条举报执行【' + actionText + '】？处理后会给举报人发送结果通知。')) return;
    try {
        const result = await API.admin.processReport(reportId, action);
        if (result.success) {
            showToast(result.message || '操作成功', 'success');
            loadTodos();
            loadOverview();
        } else {
            showToast(result.message || '操作失败', 'error');
        }
    } catch (e) {
        showToast('网络错误，请稍后重试', 'error');
    }
}

/* ===== 话题审核：approve=通过 reject=拒绝 ===== */
async function handleTopicAction(topicId, action) {
    const actionText = action === 'approve' ? '审核通过（话题将上榜）' : '拒绝（话题不再展示）';
    if (!confirm('确认对该话题执行【' + actionText + '】？')) return;
    try {
        const result = action === 'approve'
            ? await API.topic.approve(topicId)
            : await API.topic.reject(topicId);
        if (result.success) {
            showToast(result.message || '操作成功', 'success');
            loadTodos();
            loadOverview();
        } else {
            showToast(result.message || '操作失败', 'error');
        }
    } catch (e) {
        showToast('网络错误，请稍后重试', 'error');
    }
}

/* ===== 用户管理列表 ===== */
async function loadUsers() {
    const container = document.getElementById('userManageContainer');
    try {
        const keyword = (document.getElementById('userSearchInput') || {}).value || '';
        const result = await API.admin.getUsers(keyword.trim());
        if (!result.success) throw new Error(result.message || '加载失败');
        const users = result.users || [];
        if (!users.length) {
            container.innerHTML =
                '<div class="empty-state">' +
                '<div class="empty-icon">🔍</div>' +
                '<div class="empty-title">没有匹配的用户</div>' +
                '</div>';
            return;
        }
        let html = '<table class="manage-table"><thead><tr>' +
            '<th>昵称</th><th>手机号</th><th>学院</th><th>角色</th><th>积分</th><th>状态</th><th>注册时间</th><th>操作</th>' +
            '</tr></thead><tbody>';
        users.forEach(function(u) {
            const roleChip = u.role === 'admin'
                ? '<span class="status-chip admin-chip">管理员</span>'
                : '<span class="text-muted">普通用户</span>';
            const stateChip = u.is_disabled
                ? '<span class="status-chip banned">已封禁</span>'
                : '<span class="status-chip ok">正常</span>';
            html += '<tr>' +
                '<td><b>' + escapeHtml(u.nickname || '匿名') + '</b></td>' +
                '<td class="text-muted">' + escapeHtml(u.phone || '') + '</td>' +
                '<td class="ellipsis-cell text-muted">' + escapeHtml(u.college || '-') + '</td>' +
                '<td>' + roleChip + '</td>' +
                '<td>' + (u.points || 0) + '</td>' +
                '<td>' + stateChip + '</td>' +
                '<td class="text-muted" style="white-space:nowrap;">' + escapeHtml(u.created_at || '') + '</td>' +
                '<td><div class="row-actions">';
            // 管理员账号不给封禁和重置密码，防止误操作把自己锁外面
            if (u.role !== 'admin') {
                html += '<button class="row-btn warn" onclick="openPwdResetModal(' + u.id + ', \'' + escapeHtml(u.nickname || '').replace(/'/g, "\\'") + '\')">重置密码</button>';
                html += u.is_disabled
                    ? '<button class="row-btn" onclick="handleUserToggle(' + u.id + ')">解封</button>'
                    : '<button class="row-btn danger" onclick="handleUserToggle(' + u.id + ')">封禁</button>';
            } else {
                html += '<span class="text-muted text-xs">--</span>';
            }
            html += '</div></td></tr>';
        });
        html += '</tbody></table>';
        container.innerHTML = html;
    } catch (e) {
        console.error('加载用户列表失败:', e);
        container.innerHTML = loadErrorHtml;
    }
}

function searchUsers() { loadUsers(); }

/* 回车触发用户搜索 */
document.addEventListener('DOMContentLoaded', function() {
    const input = document.getElementById('userSearchInput');
    if (input) input.addEventListener('keydown', function(e) {
        if (e.key === 'Enter') searchUsers();
    });
});

/* ===== 封禁/解封 ===== */
async function handleUserToggle(userId) {
    if (!confirm('确认切换该用户的封禁状态？封禁后该账号将无法登录。')) return;
    try {
        const result = await API.admin.toggleUserDisabled(userId);
        if (result.success) {
            showToast(result.message || '操作成功', 'success');
            loadUsers();
        } else {
            showToast(result.message || '操作失败', 'error');
        }
    } catch (e) {
        showToast('网络错误，请稍后重试', 'error');
    }
}

/* ===== 重置密码弹窗 ===== */
let pwdResetTargetId = null;

function openPwdResetModal(userId, nickname) {
    pwdResetTargetId = userId;
    document.getElementById('pwdResetTargetDesc').textContent =
        '将为用户「' + nickname + '」设置新密码，操作会通过系统通知告知对方。';
    document.getElementById('pwdResetInput').value = '';
    document.getElementById('pwdResetOverlay').classList.add('show');
    document.getElementById('pwdResetInput').focus();
}

function closePwdResetModal() {
    document.getElementById('pwdResetOverlay').classList.remove('show');
    pwdResetTargetId = null;
}

async function submitPwdReset() {
    const newPwd = (document.getElementById('pwdResetInput') || {}).value || '';
    if (newPwd.trim().length < 6) {
        showToast('新密码至少 6 位', 'warning');
        return;
    }
    const btn = document.getElementById('pwdResetConfirmBtn');
    btn.disabled = true;
    btn.textContent = '提交中...';
    try {
        const result = await API.admin.resetUserPassword(pwdResetTargetId, newPwd.trim());
        if (result.success) {
            showToast(result.message || '密码已重置', 'success');
            closePwdResetModal();
        } else {
            showToast(result.message || '重置失败', 'error');
        }
    } catch (e) {
        showToast('网络错误，请稍后重试', 'error');
    } finally {
        btn.disabled = false;
        btn.textContent = '确认重置';
    }
}

/* ===== 帖子管理列表 ===== */
async function loadPosts() {
    const container = document.getElementById('postManageContainer');
    try {
        const result = await API.admin.getPosts();
        if (!result.success) throw new Error(result.message || '加载失败');
        const posts = result.posts || [];
        if (!posts.length) {
            container.innerHTML =
                '<div class="empty-state">' +
                '<div class="empty-icon">📝</div>' +
                '<div class="empty-title">暂无帖子</div>' +
                '</div>';
            return;
        }
        let html = '<table class="manage-table"><thead><tr>' +
            '<th>标题</th><th>作者</th><th>赞</th><th>评论</th><th>浏览</th><th>发布时间</th><th>操作</th>' +
            '</tr></thead><tbody>';
        posts.forEach(function(p) {
            const pinFlag = p.is_pinned ? '<span class="pin-flag">置顶</span>' : '';
            html += '<tr>' +
                '<td class="ellipsis-cell">' + pinFlag + escapeHtml(p.title || '无标题') + '</td>' +
                '<td>' + escapeHtml(p.author_nickname || '未知') + '</td>' +
                '<td>' + (p.likes_count || 0) + '</td>' +
                '<td>' + (p.comments_count || 0) + '</td>' +
                '<td>' + (p.views_count || 0) + '</td>' +
                '<td class="text-muted" style="white-space:nowrap;">' + escapeHtml(p.created_at || '') + '</td>' +
                '<td><div class="row-actions">' +
                '<button class="row-btn warn" onclick="handlePostTogglePin(' + p.id + ')">' +
                (p.is_pinned ? '取消置顶' : '置顶') + '</button>' +
                '<button class="row-btn danger" onclick="handlePostDelete(' + p.id + ')">删除</button>' +
                '</div></td></tr>';
        });
        html += '</tbody></table>';
        container.innerHTML = html;
    } catch (e) {
        console.error('加载帖子列表失败:', e);
        container.innerHTML = loadErrorHtml;
    }
}

/* ===== 帖子置顶切换 ===== */
async function handlePostTogglePin(postId) {
    try {
        const result = await API.admin.togglePostPinned(postId);
        if (result.success) {
            showToast(result.message || '操作成功', 'success');
            loadPosts();
        } else {
            showToast(result.message || '操作失败', 'error');
        }
    } catch (e) {
        showToast('网络错误，请稍后重试', 'error');
    }
}

/* ===== 帖子删除（连带评论一起清） ===== */
async function handlePostDelete(postId) {
    if (!confirm('确认删除该帖子？帖子下的评论和点赞会一并删除，不可恢复。')) return;
    try {
        const result = await API.admin.deletePost(postId);
        if (result.success) {
            showToast(result.message || '帖子已删除', 'success');
            loadPosts();
            loadOverview();
        } else {
            showToast(result.message || '删除失败', 'error');
        }
    } catch (e) {
        showToast('网络错误，请稍后重试', 'error');
    }
}

/* 真实数据统计（/api/admin/library-stats/） */
async function loadLibraryStats() {
    const container = document.getElementById('libraryStatsContainer');
    try {
        const result = await apiFetch('/api/admin/library-stats/');
        if (!result.success) throw new Error(result.message || '加载失败');
        setStat('statLibraryUsers', result.total_users);
        container.innerHTML =
            '<div class="lib-stats-grid">' +
            '<div class="lib-stat"><div class="lib-stat-value">' + (result.borrow_records || 0) + '</div><div class="lib-stat-label">借阅记录数</div></div>' +
            '<div class="lib-stat"><div class="lib-stat-value">' + (result.visit_records || 0) + '</div><div class="lib-stat-label">门禁记录数</div></div>' +
            '<div class="lib-stat"><div class="lib-stat-value">' + (result.reserve_records || 0) + '</div><div class="lib-stat-label">预约记录数</div></div>' +
            '<div class="lib-stat"><div class="lib-stat-value">' + (result.total_users || 0) + '</div><div class="lib-stat-label">覆盖用户数</div></div>' +
            '</div>';
    } catch (e) {
        console.error('加载真实数据统计失败:', e);
        container.innerHTML = loadErrorHtml;
    }
}

/* ===== AI助理设置：读取 + 保存 ===== */
async function loadAiConfig() {
    const badge = document.getElementById('aiConfigBadge');
    try {
        const result = await API.admin.getAiConfig();
        if (!result.success) throw new Error(result.message || '加载失败');
        const cfg = result.config || {};
        document.getElementById('aiModelInput').value = cfg.model || '';
        document.getElementById('aiEnabledInput').checked = !!cfg.enabled;
        document.getElementById('aiKeyMasked').textContent = cfg.api_key_masked
            ? '当前Key：' + cfg.api_key_masked : '尚未配置 Key（使用环境变量兜底）';
        badge.textContent = cfg.source === 'db' ? '后台配置' : '环境变量';
    } catch (e) {
        console.error('加载AI配置失败:', e);
        badge.textContent = '加载失败';
    }
}

async function saveAiConfig() {
    const btn = document.getElementById('aiConfigSaveBtn');
    const payload = {
        api_key: (document.getElementById('aiApiKeyInput') || {}).value || '',
        model: (document.getElementById('aiModelInput') || {}).value || '',
        enabled: document.getElementById('aiEnabledInput').checked
    };
    btn.disabled = true;
    btn.textContent = '保存中...';
    try {
        const result = await API.admin.saveAiConfig(payload);
        if (result.success) {
            showToast(result.message || '已保存', 'success');
            document.getElementById('aiApiKeyInput').value = '';
            loadAiConfig();
        } else {
            showToast(result.message || '保存失败', 'error');
        }
    } catch (e) {
        showToast('网络错误，请稍后重试', 'error');
    } finally {
        btn.disabled = false;
        btn.textContent = '保存配置';
    }
}

/* HTML 里的按钮统一走 AdminBoard 命名空间，这里挂上别名 */
const AdminBoard = {
    searchUsers: searchUsers,
    loadUsers: loadUsers,
    closePwdModal: closePwdResetModal,
    submitPwdReset: submitPwdReset,
    saveAiConfig: saveAiConfig
};

document.addEventListener('DOMContentLoaded', function() {
    loadOverview();
    loadRecentUsers();
    loadTodos();
    loadLibraryStats();
    loadUsers();
    loadPosts();
    loadAiConfig();
});

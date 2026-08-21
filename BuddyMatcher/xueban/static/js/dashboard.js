/* === 专注时钟 === */
let focusTimer = null;
let focusRemainingSeconds = 45 * 60;
let isFocusMode = false;
let isPaused = false;
let accumulatedFocusMinutes = 0;
let focusSubject = 'other';

const FOCUS_SUBJECT_NAMES = {
    math: '数学',
    english: '英语',
    major: '专业课',
    programming: '编程',
    other: '其他'
};

function openFocusModal() {
    /* 先停在学科选择这一步，选完才开始计时 */
    focusRemainingSeconds = 45 * 60;
    accumulatedFocusMinutes = 0;
    isFocusMode = false;
    isPaused = false;
    focusSubject = 'other';
    document.getElementById('focusOverlay').style.display = 'block';
    document.getElementById('focusModal').style.display = 'block';
    document.getElementById('focusSubjectPicker').style.display = 'block';
    document.getElementById('focusTimerPanel').style.display = 'none';
    updateFocusDisplay();
}

function startFocusWithSubject(subject) {
    focusSubject = FOCUS_SUBJECT_NAMES[subject] ? subject : 'other';
    isFocusMode = true;
    document.getElementById('focusSubjectPicker').style.display = 'none';
    document.getElementById('focusTimerPanel').style.display = 'block';
    document.getElementById('focusSubjectName').textContent = FOCUS_SUBJECT_NAMES[focusSubject];
    document.getElementById('focusModeIndicator').textContent = '专注中 保持专注 效率加倍';
    document.getElementById('focusPauseBtn').textContent = '暂停';
    startFocusTimer();
}

function closeFocusModal() {
    if (focusTimer) { clearInterval(focusTimer); focusTimer = null; }
    isFocusMode = false;
    isPaused = false;
    document.getElementById('focusOverlay').style.display = 'none';
    document.getElementById('focusModal').style.display = 'none';
}

function showCancelConfirm() {
    if (isFocusMode) {
        document.getElementById('cancelConfirmModal').style.display = 'flex';
    } else {
        closeFocusModal();
    }
}

function closeCancelConfirm() {
    document.getElementById('cancelConfirmModal').style.display = 'none';
}

function confirmCancelFocus() {
    closeCancelConfirm();
    if (accumulatedFocusMinutes >= 5) {
        try {
            API.study.addFocusTime(Math.floor(accumulatedFocusMinutes), focusSubject);
            loadStudyStats();
        } catch (error) {
            console.error('保存专注时长失败:', error);
        }
    }
    closeFocusModal();
}

function togglePauseFocus() {
    if (isPaused) {
        isPaused = false;
        document.getElementById('focusModeIndicator').textContent = '专注中 保持专注 效率加倍';
        document.getElementById('focusPauseBtn').textContent = '暂停';
        startFocusTimer();
    } else {
        isPaused = true;
        document.getElementById('focusModeIndicator').textContent = '已暂停';
        document.getElementById('focusPauseBtn').textContent = '继续';
        if (focusTimer) { clearInterval(focusTimer); focusTimer = null; }
    }
}

function updateFocusDisplay() {
    var minutes = Math.floor(focusRemainingSeconds / 60);
    var seconds = focusRemainingSeconds % 60;
    document.getElementById('focusTime').textContent =
        String(minutes).padStart(2, '0') + ':' + String(seconds).padStart(2, '0');
    var progress = ((45 * 60 - focusRemainingSeconds) / (45 * 60)) * 100;
    document.getElementById('focusProgress').style.width = progress + '%';
}

function startFocusTimer() {
    focusTimer = setInterval(async function() {
        focusRemainingSeconds--;
        accumulatedFocusMinutes = (45 * 60 - focusRemainingSeconds) / 60;
        updateFocusDisplay();
        if (focusRemainingSeconds <= 0) {
            clearInterval(focusTimer);
            focusTimer = null;
            try {
                await API.study.addFocusTime(45, focusSubject);
            } catch (error) {
                console.error('保存专注时长失败:', error);
            }
            loadStudyStats();
            closeFocusModal();
            showToast('专注完成 获得积分奖励', 'success');
        }
    }, 1000);
}

/* === 学习统计 === */
async function loadStudyStats() {
    try {
        var result = await API.study.getStats();
        if (result.success && result.stats) {
            var stats = result.stats;
            document.getElementById('statWeekHours').textContent = (stats.week_study_hours || 0).toFixed(1) + 'h';
            document.getElementById('statCheckin').textContent = stats.consecutive_checkins || 0;

            var userInfo = Auth.getUserInfo();
            if (userInfo && userInfo.partner_score > 0) {
                document.getElementById('statPartnerScore').textContent = userInfo.partner_score.toFixed(1);
            } else {
                document.getElementById('statPartnerScore').textContent = '--';
            }
            renderChart(stats.daily_hours || []);
        } else {
            showChartEmpty();
        }
    } catch (error) {
        console.error('加载学习统计失败:', error);
        showChartEmpty();
    }
}

function showChartEmpty() {
    var skel = document.getElementById('chartSkeleton');
    if (skel) skel.style.display = 'none';
    var empty = document.getElementById('chartEmpty');
    if (empty) empty.style.display = 'flex';
}

function renderChart(dailyHours) {
    var skel = document.getElementById('chartSkeleton');
    if (skel) skel.style.display = 'none';
    var empty = document.getElementById('chartEmpty');
    if (empty) empty.style.display = 'none';
    var data = dailyHours.length === 7 ? dailyHours : [2, 3, 1.5, 4, 3.5, 5, 2.5];
    var maxVal = Math.max.apply(null, data) * 1.2 || 6;
    var points = data.map(function(val, i) {
        var x = 80 + i * 103;
        var y = 180 - (val / maxVal) * 150;
        return { x: x, y: y };
    });
    var linePath = 'M ' + points.map(function(p) { return p.x + ',' + p.y; }).join(' L ');
    var areaPath = linePath + ' L 800,200 L 80,200 Z';
    document.getElementById('chartLine').setAttribute('d', linePath);
    document.getElementById('chartArea').setAttribute('d', areaPath);
    var pointsHtml = points.map(function(p) {
        return '<circle cx="' + p.x + '" cy="' + p.y + '" r="4" fill="#fff" stroke="#FF7A2E" stroke-width="2"/>';
    }).join('');
    document.getElementById('chartPoints').innerHTML = pointsHtml;
}

/* === 待办与动态 === */
async function loadTodos() {
    var container = document.getElementById('todoListContainer');
    try {
        var pendingRequests = await API.partner.getPendingRequests();
        var tasksResult = await API.task.getList();
        var html = '';

        if (pendingRequests.success && pendingRequests.requests && pendingRequests.requests.length > 0) {
            pendingRequests.requests.forEach(function(req) {
                html += '<div class="todo-item invitation">' +
                    '<div class="avatar-circle avatar-sm" style="background:linear-gradient(135deg,#FF7A2E,#FF9A5E);">' + escapeHtml((req.from_user_nickname || 'U').charAt(0)) + '</div>' +
                    '<div class="todo-content">' +
                    '<div class="todo-title">来自 ' + escapeHtml(req.from_user_nickname || '匿名') + ' 的搭子邀请</div>' +
                    '<div class="todo-subtitle">' + escapeHtml(req.from_user_major || '') + (req.match_rate ? ' · 匹配度 ' + req.match_rate + '%' : '') + '</div>' +
                    '</div>' +
                    '<button class="btn btn-primary btn-sm" onclick="showPartnerRequestModal(' + req.id + ',\'' + escapeHtml(req.from_user_nickname || '') + '\',\'' + escapeHtml(req.from_user_major || '') + '\',' + (req.match_rate || 0) + ',' + req.from_user_id + ')">回应</button>' +
                    '</div>';
            });
        }

        if (tasksResult.success && tasksResult.tasks && tasksResult.tasks.length > 0) {
            tasksResult.tasks.forEach(function(task) {
                html += '<div class="todo-item task ' + (task.is_completed ? 'completed' : '') + '">' +
                    '<div class="todo-content">' +
                    '<div class="todo-title">' + escapeHtml(task.name) + '</div>' +
                    (task.repeat_type === 'daily' ? '<div class="todo-subtitle">每日任务</div>' : '') +
                    '</div>' +
                    '<div class="todo-checkbox ' + (task.is_completed ? 'completed' : '') + '" onclick="toggleTask(' + task.id + ',' + task.is_completed + ')">' + (task.is_completed ? '✓' : '') + '</div>' +
                    '</div>';
            });
        }

        if (!html) {
            html = '<div class="todo-empty">' +
                '<div class="empty-icon">📝</div>' +
                '<div class="empty-title">暂无待办事项</div>' +
                '<div class="empty-desc">点击右上角「+ 新增」开始安排学习计划</div>' +
                '</div>';
        }
        container.innerHTML = html;

        var pendingCount = (pendingRequests.success && pendingRequests.requests) ? pendingRequests.requests.length : 0;
        if (pendingCount > 0) {
            document.getElementById('pendingNotice').textContent = '你有 ' + pendingCount + ' 个搭子邀请待处理';
        }
    } catch (error) {
        console.error('加载待办失败:', error);
        container.innerHTML = '<div class="todo-empty"><div class="empty-icon">⚠️</div><div class="empty-title">加载失败</div><div class="empty-desc">请稍后重试</div></div>';
    }
}

function openAddTaskModal() {
    document.getElementById('addTaskModal').style.display = 'flex';
    document.getElementById('taskNameInput').focus();
}

function closeAddTaskModal() {
    document.getElementById('addTaskModal').style.display = 'none';
    document.getElementById('taskNameInput').value = '';
    document.getElementById('taskRepeatType').value = 'once';
}

async function addTask() {
    var taskName = document.getElementById('taskNameInput').value.trim();
    var repeatType = document.getElementById('taskRepeatType').value;
    if (!taskName) { showToast('请输入待办名称', 'warning'); return; }
    try {
        var result = await API.task.add({ name: taskName, repeat_type: repeatType });
        if (result.success) {
            showToast('待办已添加', 'success');
            closeAddTaskModal();
            loadTodos();
        } else {
            showToast(result.message || '添加失败', 'error');
        }
    } catch (error) {
        console.error('添加待办失败:', error);
        showToast('添加失败', 'error');
    }
}

async function toggleTask(taskId, isCompleted) {
    try {
        var result = await API.task.update(taskId, { is_completed: !isCompleted });
        if (result.success) { loadTodos(); }
    } catch (error) { console.error('更新任务失败:', error); }
}

/* === 搭子邀请处理 === */
var currentPartnerRequest = { requestId: null, userId: null, nickname: null };

function showPartnerRequestModal(requestId, nickname, major, matchRate, userId) {
    currentPartnerRequest = { requestId: requestId, userId: userId, nickname: nickname };
    document.getElementById('inviterAvatar').textContent = (nickname || 'U').charAt(0);
    document.getElementById('inviterName').textContent = nickname || '用户';
    document.getElementById('inviterMatchRate').textContent = '匹配度 ' + matchRate + '%';
    document.getElementById('inviterMajor').textContent = major || '';
    document.getElementById('inviterMessage').textContent = '希望与你成为学习搭子 一起进步';
    openModal('invitationModal');
}

async function acceptPartnerRequest() {
    if (!currentPartnerRequest.requestId) return;
    try {
        var result = await API.partner.respondRequest(currentPartnerRequest.requestId, 'accept');
        if (result.success) {
            showToast('已接受搭子邀请', 'success');
            closeModal('invitationModal');
            loadTodos();
            loadPartnerActivity();
        } else {
            showToast(result.message || '操作失败', 'error');
        }
    } catch (error) {
        console.error('接受请求失败:', error);
        showToast('操作失败', 'error');
    }
}

async function rejectPartnerRequest() {
    if (!currentPartnerRequest.requestId) return;
    try {
        var result = await API.partner.respondRequest(currentPartnerRequest.requestId, 'reject');
        if (result.success) {
            showToast('已拒绝邀请', 'info');
            closeModal('invitationModal');
            loadTodos();
        } else {
            showToast(result.message || '操作失败', 'error');
        }
    } catch (error) {
        console.error('拒绝请求失败:', error);
        showToast('操作失败', 'error');
    }
}

function reportAndBlockPartner() {
    closeModal('invitationModal');
    openModal('reportModal');
}

async function submitReport() {
    if (!currentPartnerRequest.userId) return;
    var reportType = document.getElementById('reportType').value;
    var description = document.getElementById('reportDesc').value.trim();
    if (!description) { showToast('请填写举报描述', 'warning'); return; }
    try {
        await API.report.reportUser(currentPartnerRequest.userId, reportType, description);
        await API.report.blockUser(currentPartnerRequest.userId);
        showToast('举报已提交 已拉黑该用户', 'success');
        closeModal('reportModal');
        closeModal('invitationModal');
        loadTodos();
        document.getElementById('reportDesc').value = '';
    } catch (error) {
        console.error('举报失败:', error);
        showToast('操作失败', 'error');
    }
}

/* === 学习搭子动态 === */
async function loadPartnerActivity() {
    var container = document.getElementById('partnerActivity');
    try {
        var result = await API.partner.getList();
        if (result.success && result.partners && result.partners.length > 0) {
            var partner = result.partners[0];
            container.innerHTML = '<div class="flex items-center gap-md">' +
                '<div class="avatar-circle avatar-md" style="background:linear-gradient(135deg,#FF7A2E,#FF9A5E);">' + escapeHtml((partner.nickname || 'U').charAt(0)) + '</div>' +
                '<div class="flex-1">' +
                '<div style="font-weight:600;">' + escapeHtml(partner.nickname || '搭子') + '</div>' +
                '<div class="text-muted text-sm">' + escapeHtml(partner.major || '学习中') + '</div>' +
                '</div>' +
                '<a href="/study-partner/" class="btn btn-ghost btn-sm">聊天</a>' +
                '</div>';
        } else {
            container.innerHTML = '<div class="empty-state" style="padding:var(--space-lg);">' +
                '<div class="empty-icon">👥</div>' +
                '<div class="empty-title">还没有学习搭子</div>' +
                '<div class="empty-desc">去广场找一个志同道合的搭子吧</div>' +
                '<a href="/find-partner/" class="btn btn-primary btn-sm mt-md">找搭子</a>' +
                '</div>';
        }
    } catch (error) {
        console.error('加载搭子动态失败:', error);
        container.innerHTML = '<div class="empty-state" style="padding:var(--space-lg);"><div class="empty-icon">👥</div><div class="empty-title">暂无搭子动态</div></div>';
    }
}

/* === 小组进度 === */
async function loadGroupProgress() {
    var container = document.getElementById('groupProgress');
    try {
        var result = await API.group.getMyGroups();
        if (result.success && result.groups && result.groups.length > 0) {
            var html = '';
            result.groups.slice(0, 3).forEach(function(group) {
                var progress = group.progress || 0;
                html += '<div class="group-progress-item">' +
                    '<div>' +
                    '<div style="font-weight:600; font-size:var(--text-sm);">' + escapeHtml(group.name || '小组') + '</div>' +
                    '<div class="text-muted text-xs mt-sm">' + (group.member_count || 0) + '人</div>' +
                    '</div>' +
                    '<div style="text-align:right;">' +
                    '<div class="progress" style="width:100px; margin-bottom:4px;"><div class="progress-bar" style="width:' + progress + '%;"></div></div>' +
                    '<span class="text-xs text-muted">' + progress + '%</span>' +
                    '</div>' +
                    '</div>';
            });
            container.innerHTML = html;
            document.getElementById('statGroupActivity').textContent = result.groups.length > 0 ? 'A' : '--';
        } else {
            document.getElementById('statGroupActivity').textContent = '--';
            container.innerHTML = '<div class="empty-state" style="padding:var(--space-lg);">' +
                '<div class="empty-icon">📁</div>' +
                '<div class="empty-title">还没有学习小组</div>' +
                '<div class="empty-desc">创建或加入一个小组</div>' +
                '<a href="/my-group/" class="btn btn-primary btn-sm mt-md">去创建</a>' +
                '</div>';
        }
    } catch (error) {
        console.error('加载小组进度失败:', error);
        container.innerHTML = '<div class="empty-state" style="padding:var(--space-lg);"><div class="empty-icon">📁</div><div class="empty-title">暂无小组</div></div>';
    }
}

/* === 日期与问候 === */
function updateDateAndGreeting() {
    var now = new Date();
    var year = now.getFullYear();
    var month = String(now.getMonth() + 1).padStart(2, '0');
    var day = String(now.getDate()).padStart(2, '0');
    var weekdays = ['星期日', '星期一', '星期二', '星期三', '星期四', '星期五', '星期六'];
    var weekday = weekdays[now.getDay()];
    document.getElementById('dateDisplay').textContent = year + '年' + month + '月' + day + '日 ' + weekday;

    var hour = now.getHours();
    var greeting = '';
    if (hour < 6) greeting = '夜深了 注意休息';
    else if (hour < 12) greeting = '上午好';
    else if (hour < 14) greeting = '中午好';
    else if (hour < 18) greeting = '下午好';
    else greeting = '晚上好';

    var userInfo = Auth.getUserInfo();
    var name = (userInfo && userInfo.nickname) ? userInfo.nickname : '同学';
    document.getElementById('greetingText').textContent = greeting + ' ' + name + ' 今天也要加油哦';
}

/* === 初始化 === */
document.addEventListener('DOMContentLoaded', async function() {
    updateDateAndGreeting();
    await loadStudyStats();
    await loadTodos();
    await loadPartnerActivity();
    await loadGroupProgress();
});

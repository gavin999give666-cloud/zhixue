/* === 聊天页全局状态 === */
var currentPartnerId = null;
var currentPartnerName = '';
var aiMode = false;
var isSending = false;
var refreshTimer = null;

/* === 空状态管理 === */
// 无会话时：整个聊天区域显示统一引导页（图标+标题+描述+行动按钮）
function showNoConversationEmpty() {
    var empty = document.getElementById('chatEmpty');
    empty.innerHTML =
        '<div class="chat-empty-icon">💬</div>' +
        '<div class="chat-empty-title">还没有任何消息</div>' +
        '<div class="chat-empty-desc">去找到合适的学习搭子，开启你们的互助学习之旅吧</div>' +
        '<a href="/find-partner/" class="btn btn-primary chat-empty-action">去找学习搭子</a>';
    empty.style.display = 'flex';
    document.getElementById('chatContent').style.display = 'none';
}

// 有会话但未选择时：提示从左侧选择
function showSelectConversationEmpty() {
    var empty = document.getElementById('chatEmpty');
    empty.innerHTML =
        '<div class="chat-empty-icon">💬</div>' +
        '<div class="chat-empty-title">开始对话</div>' +
        '<div class="chat-empty-desc">从左侧选择一位学习搭子开始聊天</div>';
    empty.style.display = 'flex';
    document.getElementById('chatContent').style.display = 'none';
}

/* === 加载会话列表 === */
async function loadConversations() {
    try {
        const result = await API.chat.getRecentChats();
        const listEl = document.getElementById('conversationList');

        if (!result.success || !result.recent_chats || result.recent_chats.length === 0) {
            listEl.innerHTML = '<div class="sidebar-empty">暂无会话</div>';
            showNoConversationEmpty();
            return;
        }

        // 有会话时，仅在未选择搭子的情况下显示选择引导，避免刷新时覆盖正在进行的聊天
        if (!currentPartnerId) {
            showSelectConversationEmpty();
        }

        var html = '';
        for (var i = 0; i < result.recent_chats.length; i++) {
            var c = result.recent_chats[i];
            var isActive = c.partner_id == currentPartnerId;
            var avatarHtml = c.avatar
                ? '<img src="' + c.avatar + '" alt="">'
                : c.nickname.charAt(0);
            var unreadHtml = c.unread_count > 0
                ? '<span class="unread-badge">' + c.unread_count + '</span>'
                : '';
            var previewText = escapeHtml(c.last_message || '');
            if (previewText.length > 30) previewText = previewText.substring(0, 30) + '...';

            html += '<div class="conversation-item' + (isActive ? ' active' : '') + '" onclick="selectPartner(' + c.partner_id + ', \'' + escapeHtml(c.nickname) + '\')">' +
                '<div class="conversation-avatar">' + avatarHtml + '</div>' +
                '<div class="conversation-info">' +
                    '<div class="conversation-name">' + escapeHtml(c.nickname) + '</div>' +
                    '<div class="conversation-preview">' + previewText + '</div>' +
                '</div>' +
                '<div class="conversation-meta">' +
                    '<span class="conversation-time">' + formatTime(c.last_message_time) + '</span>' +
                    unreadHtml +
                '</div>' +
            '</div>';
        }
        listEl.innerHTML = html;
    } catch (error) {
        console.error('加载会话列表失败:', error);
    }
}

/* === 选择聊天搭子 === */
async function selectPartner(partnerId, partnerName) {
    currentPartnerId = partnerId;
    currentPartnerName = partnerName;

    // 显示聊天区
    document.getElementById('chatEmpty').style.display = 'none';
    document.getElementById('chatContent').style.display = 'flex';

    // 更新头部
    document.getElementById('chatPartnerName').textContent = partnerName;

    // 加载搭子详情获取头像和状态
    try {
        const detail = await API.partner.getDetail(partnerId);
        if (detail.success && detail.partner) {
            var p = detail.partner;
            var avatarEl = document.getElementById('chatPartnerAvatar');
            if (p.avatar) {
                avatarEl.innerHTML = '<img src="' + p.avatar + '" alt="">';
            } else {
                avatarEl.textContent = (p.nickname || 'U').charAt(0);
            }
            var statusEl = document.getElementById('chatPartnerStatus');
            var statusText = p.status || '在线';
            var isOnline = statusText === '在线' || statusText === '学习中';
            statusEl.innerHTML = '<span class="status-dot" style="background: ' + (isOnline ? 'var(--color-success)' : 'var(--color-text-light)') + '"></span><span>' + statusText + '</span>';
        }
    } catch (e) {
        // 忽略，继续加载消息
    }

    // 加载消息
    await loadMessages();

    // 标记已读
    try {
        await API.chat.markAsRead(partnerId);
        loadConversations(); // 刷新未读数
    } catch (e) {}

    // 高亮选中项
    var items = document.querySelectorAll('.conversation-item');
    for (var i = 0; i < items.length; i++) {
        items[i].classList.remove('active');
    }
    event.currentTarget.classList.add('active');

    // 聚焦输入框
    document.getElementById('chatInput').focus();

    // 启动定时刷新
    startAutoRefresh();
}

/* === 加载消息列表 === */
async function loadMessages() {
    if (!currentPartnerId) return;

    try {
        const result = await API.chat.getMessages(currentPartnerId);
        if (result.success && result.messages) {
            renderMessages(result.messages);
        }
    } catch (error) {
        console.error('加载消息失败:', error);
    }
}

/* === 渲染消息列表 === */
function renderMessages(messages) {
    var container = document.getElementById('chatMessages');
    container.innerHTML = '';

    if (!messages || messages.length === 0) {
        container.innerHTML = '<div class="empty-state" style="margin: auto;"><div class="empty-icon">💬</div><div class="empty-title">还没有消息</div><div class="empty-desc">发送第一条消息开始对话吧</div></div>';
        return;
    }

    var lastDate = '';
    for (var i = 0; i < messages.length; i++) {
        var msg = messages[i];

        // 日期分割线
        var msgDate = msg.created_at.substring(0, 10);
        if (msgDate !== lastDate) {
            lastDate = msgDate;
            var dateLabel = formatDateLabel(msgDate);
            container.innerHTML += '<div class="date-separator"><span>' + dateLabel + '</span></div>';
        }

        // 消息气泡
        var isAi = msg.is_ai || (msg.content && msg.content.startsWith('🤖'));
        var bubbleClass = msg.is_mine ? 'mine' : (isAi ? 'ai' : '');
        var avatarText = msg.is_mine ? '我' : currentPartnerName.charAt(0);
        var content = escapeHtml(msg.content || '');

        // AI消息特殊处理
        if (isAi && !msg.is_mine) {
            content = '<div class="ai-badge">🤖 AI搭子回复</div>' + content;
        }

        container.innerHTML +=
            '<div class="message-row ' + bubbleClass + '">' +
                '<div class="message-avatar">' + avatarText + '</div>' +
                '<div class="message-content">' +
                    '<div class="message-bubble">' + content + '</div>' +
                    '<div class="message-time">' + formatTime(msg.created_at) + '</div>' +
                '</div>' +
            '</div>';
    }

    // 滚动到底部
    container.scrollTop = container.scrollHeight;
}

/* === 发送消息 === */
async function sendMessage() {
    var input = document.getElementById('chatInput');
    var content = input.value.trim();

    if (!content || !currentPartnerId || isSending) return;

    isSending = true;
    document.getElementById('sendBtn').disabled = true;
    input.value = '';
    input.style.height = 'auto';

    // 乐观添加消息
    var container = document.getElementById('chatMessages');
    container.innerHTML +=
        '<div class="message-row mine">' +
            '<div class="message-avatar">我</div>' +
            '<div class="message-content">' +
                '<div class="message-bubble">' + escapeHtml(content) + '</div>' +
                '<div class="message-time">刚刚</div>' +
            '</div>' +
        '</div>';
    container.scrollTop = container.scrollHeight;

    try {
        if (aiMode) {
            // AI模式：显示打字指示器
            showTypingIndicator();
            var result = await API.chat.sendAiMessage(currentPartnerId, content);
            hideTypingIndicator();
            if (result.success && result.messages) {
                renderMessages(result.messages);
            } else {
                showToast(result.message || '发送失败', 'error');
            }
        } else {
            var result = await API.chat.sendMessage(currentPartnerId, content);
            if (!result.success) {
                showToast(result.message || '发送失败', 'error');
            }
        }
    } catch (error) {
        console.error('发送消息失败:', error);
        showToast('发送失败，请重试', 'error');
        hideTypingIndicator();
    } finally {
        isSending = false;
        document.getElementById('sendBtn').disabled = false;
    }
}

/* === 打字指示器 === */
function showTypingIndicator() {
    var container = document.getElementById('chatMessages');
    container.innerHTML +=
        '<div class="message-row" id="typingRow">' +
            '<div class="message-avatar">' + currentPartnerName.charAt(0) + '</div>' +
            '<div class="message-content">' +
                '<div class="typing-indicator">' +
                    '<div class="typing-dot"></div>' +
                    '<div class="typing-dot"></div>' +
                    '<div class="typing-dot"></div>' +
                '</div>' +
            '</div>' +
        '</div>';
    container.scrollTop = container.scrollHeight;
}

function hideTypingIndicator() {
    var typingRow = document.getElementById('typingRow');
    if (typingRow) typingRow.remove();
}

/* === AI模式切换 === */
function toggleAiMode() {
    aiMode = !aiMode;
    var toggle = document.getElementById('aiToggle');
    var text = document.getElementById('aiToggleText');
    if (aiMode) {
        toggle.classList.add('active');
        text.textContent = 'AI已开启';
        showToast('AI自动回复已开启，搭子将由AI代替回复', 'info');
    } else {
        toggle.classList.remove('active');
        text.textContent = 'AI自动回复';
    }
}

/* === 输入框事件 === */
function handleInputKey(event) {
    if (event.key === 'Enter' && !event.shiftKey) {
        event.preventDefault();
        sendMessage();
    }
}

function autoResize(textarea) {
    textarea.style.height = 'auto';
    textarea.style.height = Math.min(textarea.scrollHeight, 120) + 'px';
}

/* === 自动刷新消息 === */
function startAutoRefresh() {
    if (refreshTimer) clearInterval(refreshTimer);
    refreshTimer = setInterval(function() {
        if (currentPartnerId && !isSending) {
            loadMessages();
        }
    }, 10000);
}

/* === 格式化日期标签 === */
function formatDateLabel(dateStr) {
    var date = new Date(dateStr);
    var today = new Date();
    today.setHours(0, 0, 0, 0);
    var diff = (today - date) / 86400000;
    if (diff === 0) return '今天';
    if (diff === 1) return '昨天';
    return dateStr;
}

/* === 举报 === */
function openReportModal() {
    if (!currentPartnerId) return;
    document.getElementById('reportType').value = 'spam';
    document.getElementById('reportDesc').value = '';
    openModal('reportModal');
}

async function submitReport() {
    var reportType = document.getElementById('reportType').value;
    var description = document.getElementById('reportDesc').value.trim();

    if (!description) {
        showToast('请填写举报描述', 'warning');
        return;
    }

    try {
        var result = await API.report.reportUser(currentPartnerId, reportType, description);
        if (result.success) {
            showToast('举报已提交', 'success');
            closeModal('reportModal');
        } else {
            showToast(result.message || '举报失败', 'error');
        }
    } catch (e) {
        showToast('举报失败，请重试', 'error');
    }
}

/* === 从URL参数加载指定搭子 === */
function loadFromUrlParam() {
    var params = new URLSearchParams(window.location.search);
    var partnerId = params.get('partner_id');
    var partnerName = params.get('name') || '学习搭子';
    if (partnerId) {
        selectPartner(parseInt(partnerId), partnerName);
    }
}

/* === 页面初始化 === */
document.addEventListener('DOMContentLoaded', function() {
    loadConversations().then(function() {
        loadFromUrlParam();
    });
});

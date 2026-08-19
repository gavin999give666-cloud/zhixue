/* === 学习小组页面逻辑 === */
    let currentGroupId = null;
    let currentUserId = null;
    let currentGroupDetail = null;
    let messageRefreshTimer = null;  /* 消息轮询定时器（详情弹窗打开期间每10秒刷新） */

    /* --- 工具函数 --- */
    function getAvatarGradClass(name) {
        if (!name) return 'avatar-grad-1';
        let hash = 0;
        for (let i = 0; i < name.length; i++) {
            hash = name.charCodeAt(i) + ((hash << 5) - hash);
        }
        return 'avatar-grad-' + (Math.abs(hash) % 6 + 1);
    }

    function renderAvatar(nickname, avatar, sizeClass) {
        const gradClass = getAvatarGradClass(nickname);
        const initial = (nickname || '?').charAt(0);
        if (avatar) {
            return '<div class="avatar-circle ' + sizeClass + ' ' + gradClass + '">' +
                   '<img src="' + escapeHtml(avatar) + '" alt="头像"></div>';
        }
        return '<div class="avatar-circle ' + sizeClass + ' ' + gradClass + '">' +
               escapeHtml(initial) + '</div>';
    }

    function getRoleBadge(role) {
        if (role === 'owner') return '<span class="badge badge-warning">组长</span>';
        if (role === 'admin') return '<span class="badge badge-primary">管理员</span>';
        return '<span class="badge badge-default">成员</span>';
    }

    /* --- 加载用户信息 --- */
    async function loadUserInfo() {
        try {
            const result = await API.user.getInfo();
            if (result.success) {
                currentUserId = result.user.id;
            }
        } catch (error) {
            console.error('加载用户信息失败:', error);
        }
    }

    /* --- 加载小组列表 --- */
    async function loadMyGroups() {
        const loadingEl = document.getElementById('loadingState');
        const sectionEl = document.getElementById('groupSection');
        const emptyEl = document.getElementById('emptyState');

        loadingEl.style.display = 'block';
        sectionEl.style.display = 'none';
        emptyEl.style.display = 'none';

        try {
            const result = await API.group.getMyGroups();
            loadingEl.style.display = 'none';

            /* 是否存在待审核的申请或待处理的加入请求（即便没有已加入小组也要展示） */
            const hasPending = result.pending_applications && result.pending_applications.length > 0;
            const hasRequests = result.join_requests && result.join_requests.length > 0;

            if (result.success && result.groups && result.groups.length > 0) {
                sectionEl.style.display = 'block';
                emptyEl.style.display = 'none';
                document.getElementById('groupCount').textContent = '共 ' + result.groups.length + ' 个小组';
                renderGroupCards(result.groups);
                renderPendingApplications(result.pending_applications || []);
                renderJoinRequests(result.join_requests || []);
            } else if (result.success && (hasPending || hasRequests)) {
                /* 没有已加入的小组，但有待审核的申请或待处理的加入请求 */
                sectionEl.style.display = 'block';
                emptyEl.style.display = 'none';
                document.getElementById('groupCount').textContent = '0 个小组';
                document.getElementById('groupGrid').innerHTML = '';
                renderPendingApplications(result.pending_applications || []);
                renderJoinRequests(result.join_requests || []);
            } else {
                showEmpty();
            }
        } catch (error) {
            console.error('加载小组列表失败:', error);
            showEmpty();
            showToast('加载小组列表失败', 'error');
        }
    }

    /* --- 渲染小组卡片 --- */
    function renderGroupCards(groups) {
        const grid = document.getElementById('groupGrid');
        grid.innerHTML = groups.map(function(group) {
            const memberCount = group.member_count || 0;
            const maxMembers = group.max_members || 0;
            const progress = group.progress || 0;
            const createdTime = group.created_at ? formatTime(group.created_at) : '-';

            return '' +
                '<div class="card group-card" onclick="showGroupDetail(' + group.id + ')">' +
                    '<div class="flex gap-md items-center">' +
                        '<div class="group-icon">📁</div>' +
                        '<div class="flex-1">' +
                            '<div class="flex items-center gap-sm">' +
                                '<span class="font-semibold text-lg">' + escapeHtml(group.name) + '</span>' +
                                (group.role === 'owner' ? '<span class="badge badge-warning">组长</span>' : '') +
                                (group.role === 'admin' ? '<span class="badge badge-primary">管理</span>' : '') +
                            '</div>' +
                            '<div class="group-desc mt-sm">' + escapeHtml(group.description || '暂无描述') + '</div>' +
                        '</div>' +
                    '</div>' +
                    '<div>' +
                        '<div class="flex items-center justify-between mb-sm">' +
                            '<span class="text-xs text-muted">小组进度</span>' +
                            '<span class="text-sm font-semibold text-primary">' + progress + '%</span>' +
                        '</div>' +
                        '<div class="progress">' +
                            '<div class="progress-bar" style="width:' + progress + '%;"></div>' +
                        '</div>' +
                    '</div>' +
                    '<div class="card-footer" style="margin-top:auto;">' +
                        '<span class="text-sm text-muted">👥 ' + memberCount + '/' + maxMembers + ' 人</span>' +
                        '<span class="text-sm text-muted">' + createdTime + '</span>' +
                    '</div>' +
                '</div>';
        }).join('');
    }

    /* --- 显示空状态 --- */
    function showEmpty() {
        document.getElementById('loadingState').style.display = 'none';
        document.getElementById('groupSection').style.display = 'none';
        document.getElementById('emptyState').style.display = 'block';
    }

    /* --- 渲染待审核申请 --- */
    function renderPendingApplications(pendingList) {
        let existing = document.getElementById('pendingSection');
        if (existing) existing.remove();

        if (!pendingList || pendingList.length === 0) return;

        const section = document.createElement('div');
        section.id = 'pendingSection';
        section.className = 'card mt-lg';
        section.innerHTML =
            '<div class="card-header">' +
                '<div><div class="card-title">待审核申请</div>' +
                '<div class="card-subtitle">等待组长审核的加入申请</div></div>' +
                '<span class="badge badge-warning">' + pendingList.length + ' 个</span>' +
            '</div>' +
            '<div>' + pendingList.map(function(p) {
                return '<div class="member-row">' +
                    '<div class="avatar-circle avatar-md avatar-grad-1">' + escapeHtml((p.name || 'G').charAt(0)) + '</div>' +
                    '<div class="flex-1">' +
                        '<div class="member-name">' + escapeHtml(p.name || '小组') + '</div>' +
                        '<div class="text-xs text-muted">' + (p.member_count || 0) + '/' + (p.max_members || 0) + ' 人 · ' + (p.description || '暂无描述') + '</div>' +
                    '</div>' +
                    '<span class="badge badge-info">审核中</span>' +
                '</div>';
            }).join('') + '</div>';
        document.getElementById('groupSection').appendChild(section);
    }

    /* --- 渲染待处理的加入申请（组长审批用） --- */
    function renderJoinRequests(requestList) {
        let existing = document.getElementById('joinRequestsSection');
        if (existing) existing.remove();

        if (!requestList || requestList.length === 0) return;

        const section = document.createElement('div');
        section.id = 'joinRequestsSection';
        section.className = 'card mt-lg';
        section.innerHTML =
            '<div class="card-header">' +
                '<div><div class="card-title">待处理的加入申请</div>' +
                '<div class="card-subtitle">其他用户申请加入你创建的小组</div></div>' +
                '<span class="badge badge-warning">' + requestList.length + ' 个</span>' +
            '</div>' +
            '<div>' + requestList.map(function(r) {
                return '<div class="member-row">' +
                    renderAvatar(r.nickname, r.avatar, 'avatar-md') +
                    '<div class="flex-1">' +
                        '<div class="member-name">' + escapeHtml(r.nickname || '匿名用户') + '</div>' +
                        '<div class="text-xs text-muted">申请加入 ' + escapeHtml(r.group_name || '小组') +
                        ' · ' + (r.member_count || 0) + '/' + (r.max_members || 0) + ' 人</div>' +
                    '</div>' +
                    '<div class="flex gap-sm">' +
                        '<button class="btn btn-success btn-sm" onclick="handleJoinRequest(' + r.application_id + ', \'accept\')">通过</button>' +
                        '<button class="btn btn-secondary btn-sm" onclick="handleJoinRequest(' + r.application_id + ', \'reject\')">拒绝</button>' +
                    '</div>' +
                '</div>';
            }).join('') + '</div>';
        document.getElementById('groupSection').appendChild(section);
    }

    /* --- 组长审批加入申请 --- */
    async function handleJoinRequest(applicationId, action) {
        const actionText = action === 'accept' ? '通过' : '拒绝';
        if (!confirm('确定' + actionText + '该加入申请吗？')) {
            return;
        }
        try {
            const result = await API.group.handleMember(null, applicationId, action);
            if (result.success) {
                showToast(result.message || '已' + actionText, 'success');
                await loadMyGroups();
            } else {
                showToast(result.message || '操作失败', 'error');
            }
        } catch (error) {
            console.error('审批申请失败:', error);
            showToast('审批申请失败', 'error');
        }
    }

    /* --- 显示小组详情 --- */
    async function showGroupDetail(groupId) {
        currentGroupId = groupId;
        openModal('detailModal');

        /* 先重置 Tab 为成员列表 */
        switchDetailTab('members', document.querySelector('.detail-tab'));

        /* 显示加载提示 */
        document.getElementById('detailGroupName').textContent = '加载中...';
        document.getElementById('detailMembersList').innerHTML = '<div class="loading">加载成员列表...</div>';
        document.getElementById('detailChatMessages').innerHTML = '<div class="loading">加载聊天记录...</div>';

        try {
            const result = await API.group.getDetail(groupId);
            if (!result.success) {
                showToast(result.message || '加载详情失败', 'error');
                return;
            }
            const group = result.group;
            currentGroupDetail = group;

            /* 组长权限兜底：当 loadUserInfo 失败导致 currentUserId 为 null 时，
               从 Auth.getUserInfo() 重新获取用户ID，确保组长功能（邀请码显示、踢人、解散）不会静默失效 */
            if (currentUserId === null) {
                const fallbackUser = Auth.getUserInfo();
                if (fallbackUser && fallbackUser.id) {
                    currentUserId = fallbackUser.id;
                }
            }

            /* 填充基本信息 */
            document.getElementById('detailGroupName').textContent = group.name;
            document.getElementById('detailDesc').textContent = group.description || '暂无描述';
            document.getElementById('detailTopic').textContent = group.discussion_topic || '暂无讨论主题';
            document.getElementById('detailMemberCount').textContent = (group.member_count || 0) + ' / ' + (group.max_members || 0) + ' 人';
            document.getElementById('detailCreatedAt').textContent = group.created_at ? formatTime(group.created_at) : '-';
            document.getElementById('detailProgressText').textContent = (group.progress || 0) + '%';
            document.getElementById('detailProgressBar').style.width = (group.progress || 0) + '%';

            /* 邀请码（仅组长可见） */
            const inviteBox = document.getElementById('detailInviteBox');
            if (group.owner_id === currentUserId) {
                inviteBox.style.display = 'flex';
                document.getElementById('detailInviteCode').textContent = group.invite_code || '-';
                document.getElementById('detailLeaveBtn').textContent = '解散小组';
            } else {
                inviteBox.style.display = 'none';
                document.getElementById('detailLeaveBtn').textContent = '退出小组';
            }

            /* 渲染成员列表 */
            renderMemberList(group.members || []);

            /* 加载聊天消息 */
            await loadGroupMessages(groupId);

            /* 启动消息轮询（每10秒自动刷新） */
            startMessageAutoRefresh();
        } catch (error) {
            console.error('加载小组详情失败:', error);
            showToast('加载小组详情失败', 'error');
        }
    }

    /* --- 渲染成员列表（组长可踢人） --- */
    function renderMemberList(members) {
        const list = document.getElementById('detailMembersList');
        if (!members || members.length === 0) {
            list.innerHTML = '<div class="empty-state" style="padding:var(--space-lg);"><div class="empty-icon">👥</div><div class="empty-desc">暂无成员</div></div>';
            return;
        }
        /* 当前用户是否为该小组组长，决定是否显示"移除"按钮 */
        const isOwner = currentGroupDetail && currentGroupDetail.owner_id === currentUserId;
        list.innerHTML = members.map(function(member) {
            /* 组长不能踢自己，也不能踢其他组长 */
            const canKick = isOwner && member.role !== 'owner' && member.id !== currentUserId;
            return '' +
                '<div class="member-row">' +
                    renderAvatar(member.nickname, member.avatar, 'avatar-md') +
                    '<div class="flex-1">' +
                        '<div class="member-name">' + escapeHtml(member.nickname || '匿名用户') + '</div>' +
                        '<div class="text-xs text-muted">' + (member.major || '暂无专业信息') + '</div>' +
                    '</div>' +
                    '<div class="flex items-center gap-sm">' +
                        getRoleBadge(member.role) +
                        (canKick ? '<button class="btn btn-danger btn-sm" onclick="kickMember(' + member.member_id + ')">移除</button>' : '') +
                    '</div>' +
                '</div>';
        }).join('');
    }

    /* --- 刷新当前小组详情（踢人后局部刷新，避免整弹窗闪烁） --- */
    async function refreshGroupDetail() {
        if (!currentGroupId) return;
        try {
            const result = await API.group.getDetail(currentGroupId);
            if (result.success) {
                currentGroupDetail = result.group;
                renderMemberList(result.group.members || []);
                document.getElementById('detailMemberCount').textContent =
                    (result.group.member_count || 0) + ' / ' + (result.group.max_members || 0) + ' 人';
            }
        } catch (error) {
            console.error('刷新小组详情失败:', error);
        }
    }

    /* --- 组长踢人 --- */
    async function kickMember(memberId) {
        if (!currentGroupId) {
            showToast('请先选择一个小组', 'warning');
            return;
        }
        if (!confirm('确定将该成员移出小组吗？')) {
            return;
        }
        try {
            const result = await API.group.handleMember(currentGroupId, memberId, 'kick');
            if (result.success) {
                showToast(result.message || '已移除成员', 'success');
                await refreshGroupDetail();
            } else {
                showToast(result.message || '操作失败', 'error');
            }
        } catch (error) {
            console.error('移除成员失败:', error);
            showToast('移除成员失败', 'error');
        }
    }

    /* --- Tab 切换 --- */
    function switchDetailTab(tab, el) {
        document.querySelectorAll('.detail-tab').forEach(function(t) { t.classList.remove('active'); });
        document.querySelectorAll('.detail-tab-content').forEach(function(c) { c.classList.remove('active'); });
        el.classList.add('active');
        if (tab === 'members') {
            document.getElementById('detailMembersTab').classList.add('active');
        } else if (tab === 'chat') {
            document.getElementById('detailChatTab').classList.add('active');
            /* 切换到聊天时滚动到底部 */
            const msgBox = document.getElementById('detailChatMessages');
            if (msgBox) msgBox.scrollTop = msgBox.scrollHeight;
        }
    }

    /* --- 加载小组消息 --- */
    async function loadGroupMessages(groupId) {
        try {
            const result = await API.group.getMessages(groupId);
            const container = document.getElementById('detailChatMessages');
            if (result.success && result.messages && result.messages.length > 0) {
                container.innerHTML = result.messages.map(function(msg) {
                    return '' +
                        '<div class="chat-msg ' + (msg.is_mine ? 'mine' : '') + '">' +
                            '<div class="chat-sender">' + escapeHtml(msg.sender_nickname || '匿名') + '</div>' +
                            '<div class="chat-bubble">' + escapeHtml(msg.content) + '</div>' +
                            '<div class="chat-time">' + formatTime(msg.created_at) + '</div>' +
                        '</div>';
                }).join('');
                container.scrollTop = container.scrollHeight;
            } else {
                container.innerHTML = '<div class="empty-state" style="padding:var(--space-lg);"><div class="empty-icon">💬</div><div class="empty-desc">还没有聊天消息，发条消息打个招呼吧</div></div>';
            }
        } catch (error) {
            console.error('加载消息失败:', error);
        }
    }

    /* --- 发送消息 --- */
    async function sendGroupMessage() {
        const input = document.getElementById('detailChatInput');
        const content = input.value.trim();
        if (!content) {
            showToast('请输入消息内容', 'warning');
            return;
        }
        if (!currentGroupId) {
            showToast('请先选择一个小组', 'warning');
            return;
        }
        try {
            const result = await API.group.sendMessage(currentGroupId, content);
            if (result.success) {
                input.value = '';
                input.style.height = '';
                await loadGroupMessages(currentGroupId);
            } else {
                showToast(result.message || '发送失败', 'error');
            }
        } catch (error) {
            console.error('发送消息失败:', error);
            showToast('发送消息失败', 'error');
        }
    }

    function handleChatKeyPress(event) {
        if (event.key === 'Enter' && !event.shiftKey) {
            event.preventDefault();
            sendGroupMessage();
        }
    }

    /* --- 输入框自适应高度（多行输入可见） --- */
    function autoResizeChatInput(textarea) {
        textarea.style.height = 'auto';
        textarea.style.height = Math.min(textarea.scrollHeight, 120) + 'px';
    }

    /* --- 消息自动轮询（参考 chat.html 的 startAutoRefresh） --- */
    function startMessageAutoRefresh() {
        if (messageRefreshTimer) clearInterval(messageRefreshTimer);
        messageRefreshTimer = setInterval(function() {
            if (currentGroupId) {
                loadGroupMessages(currentGroupId);
            }
        }, 10000);
    }

    function stopMessageAutoRefresh() {
        if (messageRefreshTimer) {
            clearInterval(messageRefreshTimer);
            messageRefreshTimer = null;
        }
    }

    /* 关闭详情弹窗时清除消息轮询定时器（兜底所有关闭路径：X、关闭按钮、遮罩点击、解散/退出） */
    const _baseCloseModal = closeModal;
    closeModal = function(modalId) {
        if (modalId === 'detailModal') {
            stopMessageAutoRefresh();
        }
        _baseCloseModal(modalId);
    };

    /* --- 创建小组 --- */
    function openCreateModal() {
        document.getElementById('createName').value = '';
        document.getElementById('createDescription').value = '';
        document.getElementById('createTopic').value = '';
        document.getElementById('createIsPublic').value = 'true';
        document.getElementById('createMaxMembers').value = '10';
        openModal('createModal');
    }

    async function createGroup() {
        const name = document.getElementById('createName').value.trim();
        const description = document.getElementById('createDescription').value.trim();
        const discussion_topic = document.getElementById('createTopic').value.trim();
        const is_public = document.getElementById('createIsPublic').value === 'true';
        const max_members = parseInt(document.getElementById('createMaxMembers').value);

        if (!name) {
            showToast('请输入小组名称', 'warning');
            return;
        }
        try {
            const result = await API.group.create({
                name: name,
                description: description,
                discussion_topic: discussion_topic,
                is_public: is_public,
                max_members: max_members
            });
            if (result.success) {
                showToast('小组创建成功', 'success');
                closeModal('createModal');
                await loadMyGroups();
            } else {
                showToast(result.message || '创建失败', 'error');
            }
        } catch (error) {
            console.error('创建小组失败:', error);
            showToast('创建小组失败', 'error');
        }
    }

    /* --- 加入小组 --- */
    function openJoinModal() {
        document.getElementById('inviteCodeInput').value = '';
        openModal('joinModal');
        setTimeout(function() { document.getElementById('inviteCodeInput').focus(); }, 100);
    }

    async function joinGroup() {
        const inviteCode = document.getElementById('inviteCodeInput').value.trim().toUpperCase();
        if (!inviteCode) {
            showToast('请输入邀请码', 'warning');
            return;
        }
        try {
            const result = await API.group.join(inviteCode);
            if (result.success) {
                showToast(result.message || '加入成功', 'success');
                closeModal('joinModal');
                await loadMyGroups();
            } else {
                showToast(result.message || '加入失败', 'error');
            }
        } catch (error) {
            console.error('加入小组失败:', error);
            showToast('加入小组失败', 'error');
        }
    }

    /* --- 退出/解散小组 --- */
    async function leaveGroup() {
        if (!currentGroupId) {
            showToast('请先选择一个小组', 'warning');
            return;
        }
        const isOwner = currentGroupDetail && currentGroupDetail.owner_id === currentUserId;
        if (isOwner) {
            const confirmText = '确定要解散该小组吗？所有成员将被移除，聊天记录将被清空，此操作不可撤销。';
            if (!confirm(confirmText)) {
                return;
            }
            try {
                const result = await API.group.leave(currentGroupId, 'dissolve');
                if (result.success) {
                    showToast('小组已解散', 'success');
                    closeModal('detailModal');
                    currentGroupId = null;
                    currentGroupDetail = null;
                    await loadMyGroups();
                } else {
                    showToast(result.message || '操作失败', 'error');
                }
            } catch (error) {
                console.error('解散小组失败:', error);
                showToast('解散小组失败', 'error');
            }
        } else {
            if (!confirm('确定要退出该小组吗？')) {
                return;
            }
            try {
                const result = await API.group.leave(currentGroupId);
                if (result.success) {
                    showToast('已退出小组', 'success');
                    closeModal('detailModal');
                    currentGroupId = null;
                    currentGroupDetail = null;
                    await loadMyGroups();
                } else {
                    showToast(result.message || '操作失败', 'error');
                }
            } catch (error) {
                console.error('退出小组失败:', error);
                showToast('退出小组失败', 'error');
            }
        }
    }

    /* --- 复制邀请码 --- */
    function copyInviteCode() {
        const code = document.getElementById('detailInviteCode').textContent;
        if (navigator.clipboard) {
            navigator.clipboard.writeText(code).then(function() {
                showToast('邀请码已复制', 'success');
            }).catch(function() {
                showToast('复制失败', 'error');
            });
        } else {
            showToast('邀请码：' + code, 'info');
        }
    }

    /* --- 页面初始化 --- */
    document.addEventListener('DOMContentLoaded', async function() {
        await loadUserInfo();
        await loadMyGroups();

        /* 点击弹窗外部关闭 */
        document.getElementById('createModal').addEventListener('click', function(e) {
            if (e.target === this) closeModal('createModal');
        });
        document.getElementById('joinModal').addEventListener('click', function(e) {
            if (e.target === this) closeModal('joinModal');
        });
        document.getElementById('detailModal').addEventListener('click', function(e) {
            if (e.target === this) closeModal('detailModal');
        });
    });

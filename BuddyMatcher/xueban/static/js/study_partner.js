/* === 学习搭子页面逻辑 === */
    let allPartners = [];
    let currentDetailPartner = null;
    let currentReportUserId = null;

    const tagColorClasses = ['badge-primary', 'badge-info', 'badge-success', 'badge-warning'];

    /* --- 工具函数 --- */
    function getAvatarGradClass(name) {
        if (!name) return 'avatar-grad-1';
        let hash = 0;
        for (let i = 0; i < name.length; i++) {
            hash = name.charCodeAt(i) + ((hash << 5) - hash);
        }
        return 'avatar-grad-' + (Math.abs(hash) % 6 + 1);
    }

    /* 渲染头像：有图片用图片，否则用首字母+渐变 */
    function renderAvatar(partner, sizeClass) {
        const gradClass = getAvatarGradClass(partner.nickname);
        const initial = (partner.nickname || '?').charAt(0);
        if (partner.avatar) {
            return '<div class="avatar-circle ' + sizeClass + ' ' + gradClass + '">' +
                   '<img src="' + escapeHtml(partner.avatar) + '" alt="头像"></div>';
        }
        return '<div class="avatar-circle ' + sizeClass + ' ' + gradClass + '">' +
               escapeHtml(initial) + '</div>';
    }

    /* 从匹配度推导评分（0-5星） */
    function matchRateToRating(matchRate) {
        return Math.round((matchRate || 0) / 20 * 10) / 10;
    }

    /* 渲染星级评分 */
    function renderStars(rating) {
        const r = parseFloat(rating) || 0;
        const full = Math.floor(r);
        let html = '<div class="rating">';
        for (let i = 1; i <= 5; i++) {
            html += '<span class="star ' + (i <= full ? 'active' : '') + '">\u2605</span>';
        }
        html += '<span class="rating-value">' + r.toFixed(1) + '</span></div>';
        return html;
    }

    /* --- 加载所有数据 --- */
    async function loadAllData() {
        await Promise.all([loadPartners(), loadPendingRequests()]);
    }

    /* --- 加载已有搭子列表 --- */
    async function loadPartners() {
        const loadingEl = document.getElementById('loadingState');
        const sectionEl = document.getElementById('partnerSection');
        const emptyEl = document.getElementById('emptyState');
        loadingEl.style.display = 'block';
        sectionEl.style.display = 'none';
        emptyEl.style.display = 'none';

        try {
            const result = await API.partner.getList();
            if (result.success && result.partners) {
                allPartners = result.partners;
                renderPartners();
            } else {
                allPartners = [];
                showEmpty();
                if (result.message) showToast(result.message, 'warning');
            }
        } catch (error) {
            console.error('加载学习搭子失败:', error);
            allPartners = [];
            showEmpty();
            showToast('加载失败，请重试', 'error');
        }
    }

    /* --- 加载待处理邀请（收到的） --- */
    async function loadPendingRequests() {
        const sectionEl = document.getElementById('pendingSection');
        const listEl = document.getElementById('pendingList');
        const countEl = document.getElementById('pendingCount');
        const badgeEl = document.getElementById('pendingBadge');

        try {
            const result = await API.partner.getPendingRequests();
            if (result.success && result.requests && result.requests.length > 0) {
                sectionEl.style.display = 'block';
                const count = result.requests.length;
                countEl.textContent = count;
                badgeEl.textContent = count;

                listEl.innerHTML = result.requests.map(function(req) {
                    const nickname = req.from_user_nickname || '匿名用户';
                    const major = req.from_user_major || '未设置专业';
                    const college = req.from_user_college || '';
                    const rate = req.match_rate || 0;
                    const partnerData = { nickname: nickname, avatar: null };

                    return '' +
                        '<div class="card pending-card">' +
                            '<div class="flex gap-md items-center">' +
                                renderAvatar(partnerData, 'avatar-md') +
                                '<div class="flex-1">' +
                                    '<div class="flex items-center justify-between">' +
                                        '<span class="font-semibold">' + escapeHtml(nickname) + '</span>' +
                                        '<span class="badge badge-warning">待处理</span>' +
                                    '</div>' +
                                    '<div class="text-sm text-muted">' + escapeHtml(major) +
                                        (college ? ' \u00b7 ' + escapeHtml(college) : '') + '</div>' +
                                    (rate ? '<div class="mt-sm"><span class="badge badge-primary">\u5339\u914d\u5ea6 ' + rate + '%</span></div>' : '') +
                                '</div>' +
                            '</div>' +
                            (req.created_at ?
                                '<div class="text-xs text-muted">\u6536\u5230\u65f6\u95f4\uff1a' + formatTime(req.created_at) + '</div>' : '') +
                            '<div class="flex gap-sm">' +
                                '<button class="btn btn-secondary btn-sm flex-1" onclick="respondRequest(' + req.id + ', \'reject\')">\u62d2\u7edd</button>' +
                                '<button class="btn btn-primary btn-sm flex-1" onclick="respondRequest(' + req.id + ', \'accept\')">\u63a5\u53d7</button>' +
                            '</div>' +
                        '</div>';
                }).join('');
            } else {
                sectionEl.style.display = 'none';
            }
        } catch (error) {
            console.error('加载待处理邀请失败:', error);
            sectionEl.style.display = 'none';
        }
    }

    /* --- 渲染搭子卡片 --- */
    function renderPartners() {
        const grid = document.getElementById('partnerGrid');
        const loadingEl = document.getElementById('loadingState');
        const sectionEl = document.getElementById('partnerSection');
        const emptyEl = document.getElementById('emptyState');

        loadingEl.style.display = 'none';

        if (allPartners.length === 0) {
            showEmpty();
            return;
        }

        sectionEl.style.display = 'block';
        emptyEl.style.display = 'none';
        document.getElementById('partnerCount').textContent = '共 ' + allPartners.length + ' 位搭子';

        grid.innerHTML = allPartners.map(function(p) {
            const rate = p.match_rate || 0;
            const rating = matchRateToRating(rate);
            const activity = p.status || (p.is_online ? '在线学习中' : '暂无动态');

            return '' +
                '<div class="card partner-card" onclick="showPartnerDetail(' + p.id + ')">' +
                    '<div class="flex gap-md items-center">' +
                        renderAvatar(p, 'avatar-lg') +
                        '<div class="flex-1">' +
                            '<div class="font-semibold text-lg">' + escapeHtml(p.nickname || '匿名用户') + '</div>' +
                            '<div class="text-sm text-muted">' + escapeHtml(p.major || '未设置专业') + '</div>' +
                            '<div class="mt-sm">' + renderStars(rating) + '</div>' +
                        '</div>' +
                    '</div>' +
                    '<div class="recent-activity">' +
                        '<span class="activity-dot ' + (p.is_online ? '' : 'offline') + '"></span>' +
                        '<span>' + escapeHtml(activity) + '</span>' +
                    '</div>' +
                    '<div class="card-footer" style="margin-top:auto;">' +
                        '<button class="btn btn-ghost btn-sm" onclick="event.stopPropagation(); openReportModal(' + p.id + ')">举报</button>' +
                        '<button class="btn btn-primary btn-sm" onclick="event.stopPropagation(); startChat(' + p.id + ')">开始聊天</button>' +
                    '</div>' +
                '</div>';
        }).join('');
    }

    /* --- 显示空状态 --- */
    function showEmpty() {
        document.getElementById('loadingState').style.display = 'none';
        document.getElementById('partnerSection').style.display = 'none';
        document.getElementById('emptyState').style.display = 'block';
    }

    /* --- 显示搭子详情 --- */
    async function showPartnerDetail(partnerId) {
        let partner = allPartners.find(function(p) { return p.id === partnerId; });
        if (!partner) return;
        currentDetailPartner = partner;

        /* 先用列表数据渲染，再异步加载详情补充 */
        renderDetailModal(partner);
        openModal('partnerDetailModal');

        try {
            const result = await API.partner.getDetail(partnerId);
            if (result.success && result.partner) {
                partner = Object.assign({}, partner, result.partner);
                currentDetailPartner = partner;
                renderDetailModal(partner);
            }
        } catch (error) {
            console.error('加载搭子详情失败:', error);
        }
    }

    function renderDetailModal(partner) {
        const rate = partner.match_rate || 0;
        const rating = matchRateToRating(rate);
        const major = partner.major || '未设置';
        const college = partner.college || '未设置';
        const weekHours = partner.week_study_hours || 0;
        const checkins = partner.consecutive_checkins || 0;
        const completedTasks = partner.completed_tasks || 0;
        const studyTimeType = partner.study_time_type || '未设置';
        const studyPace = partner.study_pace || '未设置';
        const currentGoal = partner.current_goal || '未设置';
        const mbti = partner.mbti || '未设置';

        document.getElementById('partnerDetailBody').innerHTML = '' +
            '<div class="flex gap-lg items-center mb-lg">' +
                renderAvatar(partner, 'avatar-xl') +
                '<div>' +
                    '<div class="text-xl font-bold">' + escapeHtml(partner.nickname || '匿名用户') + '</div>' +
                    '<div class="text-sm text-muted mt-sm">' + escapeHtml(major) +
                        (partner.college ? ' \u00b7 ' + escapeHtml(college) : '') + '</div>' +
                    '<div class="mt-sm flex items-center gap-md">' +
                        renderStars(rating) +
                        (rate ? '<span class="badge badge-primary">\u5339\u914d\u5ea6 ' + rate + '%</span>' : '') +
                    '</div>' +
                '</div>' +
            '</div>' +
            '<div class="progress mb-lg"><div class="progress-bar" style="width:' + rate + '%"></div></div>' +
            '<div class="detail-row">' +
                '<span class="detail-key">\u5728\u7ebf\u72b6\u6001</span>' +
                '<span class="detail-val">' +
                    (partner.is_online ?
                        '<span class="badge badge-success">\u5728\u7ebf</span>' :
                        '<span class="badge badge-default">\u79bb\u7ebf</span>') +
                '</span>' +
            '</div>' +
            '<div class="detail-row">' +
                '<span class="detail-key">\u4e13\u4e1a</span>' +
                '<span class="detail-val">' + escapeHtml(major) + '</span>' +
            '</div>' +
            '<div class="detail-row">' +
                '<span class="detail-key">\u5b66\u9662</span>' +
                '<span class="detail-val">' + escapeHtml(college) + '</span>' +
            '</div>' +
            '<div class="detail-row">' +
                '<span class="detail-key">\u5b66\u4e60\u65f6\u6bb5</span>' +
                '<span class="detail-val">' + escapeHtml(studyTimeType) + '</span>' +
            '</div>' +
            '<div class="detail-row">' +
                '<span class="detail-key">\u5b66\u4e60\u8282\u594f</span>' +
                '<span class="detail-val">' + escapeHtml(studyPace) + '</span>' +
            '</div>' +
            '<div class="detail-row">' +
                '<span class="detail-key">\u5f53\u524d\u76ee\u6807</span>' +
                '<span class="detail-val">' + escapeHtml(currentGoal) + '</span>' +
            '</div>' +
            '<div class="detail-row">' +
                '<span class="detail-key">MBTI</span>' +
                '<span class="detail-val">' + escapeHtml(mbti) + '</span>' +
            '</div>' +
            '<div class="detail-row">' +
                '<span class="detail-key">\u672c\u5468\u5b66\u4e60\u65f6\u957f</span>' +
                '<span class="detail-val">' + weekHours + ' \u5c0f\u65f6</span>' +
            '</div>' +
            '<div class="detail-row">' +
                '<span class="detail-key">\u8fde\u7eed\u6253\u5361</span>' +
                '<span class="detail-val">' + checkins + ' \u5929</span>' +
            '</div>' +
            '<div class="detail-row">' +
                '<span class="detail-key">\u5b8c\u6210\u4efb\u52a1</span>' +
                '<span class="detail-val">' + completedTasks + ' \u4e2a</span>' +
            '</div>' +
            '<div class="detail-row">' +
                '<span class="detail-key">\u642d\u5b50\u8bc4\u5206</span>' +
                '<span class="detail-val">' + renderStars(rating) + '</span>' +
            '</div>';

        /* 绑定解除搭子按钮 */
        document.getElementById('detailDeleteBtn').onclick = function() {
            closeModal('partnerDetailModal');
            showDeleteConfirm(partner.id);
        };

        /* 绑定聊天按钮 */
        document.getElementById('detailChatBtn').href = '/chat/?partner_id=' + partner.id + '&name=' + encodeURIComponent(partner.nickname || '学习搭子');
    }

    /* --- 解除搭子确认 --- */
    function showDeleteConfirm(partnerId) {
        const partner = allPartners.find(function(p) { return p.id === partnerId; });
        document.getElementById('deletePartnerName').textContent =
            partner ? (partner.nickname || '该搭子') : '该搭子';
        document.getElementById('confirmDeleteBtn').onclick = function() {
            confirmDelete(partnerId);
        };
        openModal('deleteConfirmModal');
    }

    /* --- 确认解除搭子 --- */
    async function confirmDelete(partnerId) {
        try {
            const result = await API.partner.delete(partnerId);
            if (result.success) {
                showToast('已解除搭子关系', 'success');
                closeModal('deleteConfirmModal');
                await loadPartners();
            } else {
                showToast(result.message || '解除失败', 'error');
            }
        } catch (error) {
            console.error('解除搭子失败:', error);
            showToast('解除失败，请重试', 'error');
        }
    }

    /* --- 接受/拒绝邀请 --- */
    async function respondRequest(requestId, action) {
        try {
            const result = await API.partner.respondRequest(requestId, action);
            if (result.success) {
                showToast(action === 'accept' ? '已接受邀请' : '已拒绝邀请', 'success');
                await loadAllData();
            } else {
                showToast(result.message || '操作失败', 'error');
            }
        } catch (error) {
            console.error('处理邀请失败:', error);
            showToast('操作失败，请重试', 'error');
        }
    }

    /* --- 开始聊天 --- */
    function startChat(partnerId) {
        var partner = allPartners.find(function(p) { return p.id === partnerId; });
        var name = partner ? encodeURIComponent(partner.nickname || '学习搭子') : '';
        window.location.href = '/chat/?partner_id=' + partnerId + '&name=' + name;
    }

    /* --- 打开举报弹窗 --- */
    function openReportModal(partnerId) {
        currentReportUserId = partnerId;
        document.getElementById('reportType').value = 'spam';
        document.getElementById('reportDesc').value = '';
        document.getElementById('confirmReportBtn').onclick = function() {
            submitReport(partnerId);
        };
        openModal('reportModal');
    }

    /* --- 提交举报 --- */
    async function submitReport(targetUserId) {
        const reportType = document.getElementById('reportType').value;
        const description = document.getElementById('reportDesc').value.trim();

        if (!description) {
            showToast('请填写举报描述', 'warning');
            return;
        }

        try {
            const result = await API.report.reportUser(targetUserId, reportType, description);
            if (result.success) {
                showToast('举报已提交，我们将尽快处理', 'success');
                closeModal('reportModal');
            } else {
                showToast(result.message || '举报失败', 'error');
            }
        } catch (error) {
            console.error('举报失败:', error);
            showToast('举报失败，请重试', 'error');
        }
    }

    /* --- 礼物功能 --- */
    var currentGiftPartnerId = null;
    var selectedGiftType = null;

    function openGiftModal() {
        if (!currentDetailPartner) return;
        currentGiftPartnerId = currentDetailPartner.id;
        selectedGiftType = null;
        // 清除选中状态
        var options = document.querySelectorAll('.gift-option');
        for (var i = 0; i < options.length; i++) {
            options[i].classList.remove('selected');
        }
        document.getElementById('confirmGiftBtn').disabled = true;
        closeModal('partnerDetailModal');
        openModal('giftModal');
    }

    function selectGift(el, giftType) {
        selectedGiftType = giftType;
        var options = document.querySelectorAll('.gift-option');
        for (var i = 0; i < options.length; i++) {
            options[i].classList.remove('selected');
        }
        el.classList.add('selected');
        document.getElementById('confirmGiftBtn').disabled = false;
    }

    async function sendGift() {
        if (!currentGiftPartnerId || !selectedGiftType) return;
        document.getElementById('confirmGiftBtn').disabled = true;
        try {
            var result = await API.gift.send(currentGiftPartnerId, selectedGiftType);
            if (result.success) {
                showToast(result.message || '礼物已送出', 'success');
                closeModal('giftModal');
            } else {
                showToast(result.message || '发送失败', 'error');
                document.getElementById('confirmGiftBtn').disabled = false;
            }
        } catch (error) {
            showToast('发送失败，请重试', 'error');
            document.getElementById('confirmGiftBtn').disabled = false;
        }
    }

    /* --- 页面初始化 --- */
    document.addEventListener('DOMContentLoaded', function() {
        loadAllData();
    });

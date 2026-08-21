let currentUser = null;
    let learningTags = [];

    /* === 标签页切换 === */
    function switchTab(tabName) {
        document.querySelectorAll('.settings-tab').forEach(function(t) { t.classList.remove('active'); });
        document.querySelectorAll('.settings-panel').forEach(function(p) { p.classList.remove('active'); });
        const tabBtn = document.querySelector('[data-tab="' + tabName + '"]');
        const panel = document.getElementById('panel-' + tabName);
        if (tabBtn) tabBtn.classList.add('active');
        if (panel) panel.classList.add('active');
        if (tabName === 'blocked') loadBlockedList();
    }

    /* === 加载用户信息 === */
    async function loadUserInfo() {
        try {
            const result = await API.user.getInfo();
            if (result.success) {
                currentUser = result.user;
                renderProfile(currentUser);
                renderNotificationSettings(currentUser);
                renderPrivacySettings(currentUser);
                Auth.saveUserInfo(currentUser);
            } else {
                renderErrorState();
            }
        } catch (error) {
            console.error('加载用户信息失败:', error);
            renderErrorState();
        }
    }

    function renderErrorState() {
        const profileAvatarName = document.getElementById('profileAvatarName');
        if (profileAvatarName) profileAvatarName.textContent = '加载失败';
    }

    /* === 渲染个人资料 === */
    function renderProfile(user) {
        learningTags = Array.isArray(user.learning_tags) ? user.learning_tags : [];

        const avatarPreview = document.getElementById('avatarPreview');
        if (user.avatar) {
            avatarPreview.innerHTML = '<img src="' + user.avatar + '" alt="头像">';
        } else {
            avatarPreview.textContent = (user.nickname || 'U').charAt(0);
        }

        document.getElementById('profileAvatarName').textContent = user.nickname || '未设置昵称';
        document.getElementById('nicknameInput').value = user.nickname || '';
        document.getElementById('bioInput').value = user.bio || '';
        document.getElementById('statusSelect').value = user.status || '在线';
        document.getElementById('majorInput').value = user.major || '';
        document.getElementById('gradeSelect').value = user.grade || '';
        renderTags();
    }

    /* === 渲染通知 / 隐私开关状态 === */
    function renderNotificationSettings(user) {
        setToggle('toggleNotifInvite', user.notif_invite !== false);
        setToggle('toggleNotifMessage', user.notif_message !== false);
        setToggle('toggleNotifReply', user.notif_reply !== false);
        setToggle('toggleNotifStudy', user.notif_study !== false);
        // 免打扰开关与时间段回显
        const dndOn = user.dnd_enabled === true;
        setToggle('toggleDnd', dndOn);
        updateDndTimeRowState(dndOn);
        const dndStart = document.getElementById('dndStartTime');
        const dndEnd = document.getElementById('dndEndTime');
        if (dndStart) dndStart.value = user.dnd_start_time || '22:00';
        if (dndEnd) dndEnd.value = user.dnd_end_time || '08:00';
    }

    function renderPrivacySettings(user) {
        setToggle('togglePublicData', user.public_study_data !== false);
        setToggle('toggleAllowRecommend', user.allow_recommend !== false);
        setToggle('toggleShowOnline', user.show_online_status !== false);
        // 资料可见性回显
        const visibilitySelect = document.getElementById('profileVisibilitySelect');
        if (visibilitySelect) visibilitySelect.value = user.profile_visibility || 'everyone';
    }

    function setToggle(id, active) {
        const el = document.getElementById(id);
        if (el) el.classList.toggle('active', !!active);
    }

    /* === 通用开关保存 === */
    async function handleToggle(field, toggleEl) {
        if (!currentUser) return;
        const enabled = toggleEl.classList.toggle('active');
        try {
            const result = await API.user.update({ [field]: enabled });
            if (result.success) {
                currentUser[field] = enabled;
                Auth.saveUserInfo(currentUser);
                showToast('设置已更新', 'success');
            } else {
                toggleEl.classList.toggle('active');
                showToast(result.message || '保存失败，请重试', 'error');
            }
        } catch (error) {
            toggleEl.classList.toggle('active');
            showToast('网络错误，请稍后重试', 'error');
        }
    }

    /* === 免打扰开关切换 === */
    async function handleDndToggle(toggleEl) {
        if (!currentUser) return;
        const enabled = toggleEl.classList.toggle('active');
        try {
            const result = await API.user.update({ dnd_enabled: enabled });
            if (result.success) {
                currentUser.dnd_enabled = enabled;
                Auth.saveUserInfo(currentUser);
                updateDndTimeRowState(enabled);
                showToast(enabled ? '免打扰已开启' : '免打扰已关闭', 'success');
            } else {
                toggleEl.classList.toggle('active');
                showToast(result.message || '保存失败，请重试', 'error');
            }
        } catch (error) {
            toggleEl.classList.toggle('active');
            showToast('网络错误，请稍后重试', 'error');
        }
    }

    /* 根据开关状态启用/禁用时间段选择行 */
    function updateDndTimeRowState(enabled) {
        const row = document.getElementById('dndTimeRow');
        if (row) row.classList.toggle('disabled', !enabled);
    }

    /* === 保存免打扰时间段 === */
    async function saveDndTime() {
        if (!currentUser) return;
        const startTime = document.getElementById('dndStartTime').value;
        const endTime = document.getElementById('dndEndTime').value;
        if (!startTime || !endTime) {
            showToast('请选择完整的时间段', 'warning');
            return;
        }
        try {
            const result = await API.user.update({
                dnd_start_time: startTime,
                dnd_end_time: endTime
            });
            if (result.success) {
                currentUser.dnd_start_time = startTime;
                currentUser.dnd_end_time = endTime;
                Auth.saveUserInfo(currentUser);
                showToast('免打扰时间段已保存', 'success');
            } else {
                showToast(result.message || '保存失败，请重试', 'error');
            }
        } catch (error) {
            showToast('网络错误，请稍后重试', 'error');
        }
    }

    /* === 资料可见性变更 === */
    async function handleVisibilityChange(value) {
        if (!currentUser) return;
        try {
            const result = await API.user.update({ profile_visibility: value });
            if (result.success) {
                currentUser.profile_visibility = value;
                Auth.saveUserInfo(currentUser);
                showToast('隐私设置已更新', 'success');
            } else {
                // 保存失败时回退下拉框到原值
                const select = document.getElementById('profileVisibilitySelect');
                if (select) select.value = currentUser.profile_visibility || 'everyone';
                showToast(result.message || '保存失败，请重试', 'error');
            }
        } catch (error) {
            const select = document.getElementById('profileVisibilitySelect');
            if (select) select.value = currentUser.profile_visibility || 'everyone';
            showToast('网络错误，请稍后重试', 'error');
        }
    }

    /* === 保存个人资料 === */
    async function saveProfile() {
        const nickname = document.getElementById('nicknameInput').value.trim();
        const bio = document.getElementById('bioInput').value.trim();
        const status = document.getElementById('statusSelect').value;
        const major = document.getElementById('majorInput').value.trim();
        const grade = document.getElementById('gradeSelect').value;

        if (!nickname) {
            showToast('请输入昵称', 'warning');
            return;
        }
        try {
            const result = await API.user.update({
                nickname: nickname,
                bio: bio,
                status: status,
                major: major,
                grade: grade,
                learning_tags: learningTags
            });
            if (result.success) {
                currentUser = Object.assign({}, currentUser, {
                    nickname: nickname, bio: bio, status: status,
                    major: major, grade: grade, learning_tags: learningTags
                });
                Auth.saveUserInfo(currentUser);
                document.getElementById('profileAvatarName').textContent = nickname;
                if (typeof loadSidebarUserInfo === 'function') loadSidebarUserInfo();
                showToast('资料保存成功', 'success');
            } else {
                showToast(result.message || '保存失败，请重试', 'error');
            }
        } catch (error) {
            console.error('保存失败:', error);
            showToast('网络错误，请稍后重试', 'error');
        }
    }

    /* === 头像上传 === */
    async function handleAvatarUpload(event) {
        const file = event.target.files[0];
        if (!file) return;
        if (file.size > 2 * 1024 * 1024) {
            showToast('图片大小不能超过 2MB', 'warning');
            return;
        }
        const reader = new FileReader();
        reader.onload = async function(e) {
            const avatarData = e.target.result;
            const preview = document.getElementById('avatarPreview');
            if (preview) preview.innerHTML = '<img src="' + avatarData + '" alt="头像">';
            try {
                const result = await API.user.update({ avatar: avatarData });
                if (result.success && currentUser) {
                    currentUser.avatar = avatarData;
                    Auth.saveUserInfo(currentUser);
                    if (typeof loadSidebarUserInfo === 'function') loadSidebarUserInfo();
                    showToast('头像更新成功', 'success');
                } else {
                    showToast(result.message || '头像上传失败', 'error');
                }
            } catch (error) {
                console.error('头像上传失败:', error);
                showToast('网络错误，请稍后重试', 'error');
            }
        };
        reader.readAsDataURL(file);
    }

    /* === 学习标签管理 === */
    function renderTags() {
        const container = document.getElementById('tagsList');
        container.innerHTML = learningTags.map(function(tag, i) {
            return '<span class="tag-chip">' + escapeHtml(tag) +
                '<span class="tag-remove" onclick="removeTag(' + i + ')">×</span></span>';
        }).join('');
    }

    function addTag() {
        const input = document.getElementById('tagInput');
        const val = input.value.trim();
        if (!val) return;
        if (learningTags.length >= 5) {
            showToast('最多添加 5 个标签', 'warning');
            return;
        }
        if (learningTags.indexOf(val) !== -1) {
            showToast('该标签已存在', 'warning');
            return;
        }
        learningTags.push(val);
        input.value = '';
        renderTags();
    }

    function removeTag(i) {
        learningTags.splice(i, 1);
        renderTags();
    }

    /* === 修改密码 === */
    function togglePasswordVisibility(inputId, btnEl) {
        const input = document.getElementById(inputId);
        if (input.type === 'password') {
            input.type = 'text';
            btnEl.textContent = '🙈';
        } else {
            input.type = 'password';
            btnEl.textContent = '👁️';
        }
    }

    async function handleChangePassword() {
        const oldPassword = document.getElementById('oldPassword').value;
        const newPassword = document.getElementById('newPassword').value;
        const confirmPassword = document.getElementById('confirmPassword').value;

        if (!oldPassword || !newPassword || !confirmPassword) {
            showToast('请填写完整信息', 'warning');
            return;
        }
        if (newPassword.length < 6) {
            showToast('新密码长度不能少于 6 位', 'warning');
            return;
        }
        if (newPassword !== confirmPassword) {
            showToast('两次输入的密码不一致', 'warning');
            return;
        }
        try {
            const result = await API.user.changePassword(oldPassword, newPassword, confirmPassword);
            if (result.success) {
                showToast('密码修改成功', 'success');
                document.getElementById('oldPassword').value = '';
                document.getElementById('newPassword').value = '';
                document.getElementById('confirmPassword').value = '';
            } else {
                showToast(result.message || '密码修改失败，请重试', 'error');
            }
        } catch (error) {
            console.error('密码修改失败:', error);
            showToast('网络错误，请稍后重试', 'error');
        }
    }

    /* === 退出登录 === */
    async function logout() {
        if (!confirm('确定要退出登录吗？')) return;
        try {
            await API.user.logout();
        } catch (error) {
            console.error('退出登录失败:', error);
        }
        Auth.clearUserInfo();
        window.location.href = '/login/';
    }

    /* === 黑名单管理 === */
    async function loadBlockedList() {
        const list = document.getElementById('blockedList');
        list.innerHTML = '<div class="loading">加载中...</div>';
        try {
            const result = await API.report.getBlockedList();
            const users = (result.success && result.blocked_users) ? result.blocked_users : [];
            if (users.length > 0) {
                list.innerHTML = users.map(function(u) {
                    const avatar = u.avatar
                        ? '<img src="' + u.avatar + '" alt="">'
                        : escapeHtml((u.nickname || 'U').charAt(0));
                    const desc = u.major || u.college || '暂无信息';
                    return '<div class="blocked-item">' +
                        '<div class="avatar-circle avatar-md">' + avatar + '</div>' +
                        '<div class="blocked-info">' +
                        '<div class="blocked-name">' + escapeHtml(u.nickname || '未知用户') + '</div>' +
                        '<div class="blocked-desc">' + escapeHtml(desc) + '</div>' +
                        '</div>' +
                        '<button class="btn btn-secondary btn-sm" onclick="unblockUser(' + u.user_id + ')">取消拉黑</button>' +
                        '</div>';
                }).join('');
            } else {
                list.innerHTML = '<div class="empty-state">' +
                    '<div class="empty-icon">👥</div>' +
                    '<div class="empty-title">暂无黑名单</div>' +
                    '<div class="empty-desc">您还没有拉黑任何用户</div>' +
                    '</div>';
            }
        } catch (error) {
            console.error('加载黑名单失败:', error);
            list.innerHTML = '<div class="empty-state">' +
                '<div class="empty-icon">⚠️</div>' +
                '<div class="empty-title">加载失败</div>' +
                '<div class="empty-desc">请稍后重试</div>' +
                '</div>';
        }
    }

    async function unblockUser(userId) {
        try {
            const result = await API.report.blockUser(userId);
            if (result.success) {
                showToast('已取消拉黑', 'success');
                loadBlockedList();
            } else {
                showToast(result.message || '操作失败', 'error');
            }
        } catch (error) {
            console.error('取消拉黑失败:', error);
            showToast('网络错误，请稍后重试', 'error');
        }
    }

    /* === 初始化 === */
    document.addEventListener('DOMContentLoaded', function() {
        loadUserInfo();
    });

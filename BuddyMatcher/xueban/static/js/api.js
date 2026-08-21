const API = {
    baseUrl: '/api',

    async request(endpoint, method = 'GET', data = null) {
        const url = `${this.baseUrl}${endpoint}`;
        const options = {
            method,
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': this.getCSRFToken()
            }
        };

        if (data) {
            options.body = JSON.stringify(data);
        }

        try {
            const response = await fetch(url, options);
            const result = await response.json();
            return result;
        } catch (error) {
            console.error(`API请求失败 (${endpoint}):`, error);
            return { success: false, message: '网络错误，请稍后重试' };
        }
    },

    getCSRFToken() {
        let cookieValue = null;
        if (document.cookie && document.cookie !== '') {
            const cookies = document.cookie.split(';');
            for (let i = 0; i < cookies.length; i++) {
                const cookie = cookies[i].trim();
                if (cookie.substring(0, 10) === 'csrftoken=') {
                    cookieValue = decodeURIComponent(cookie.substring(10));
                    break;
                }
            }
        }
        return cookieValue;
    },

    user: {
        async getInfo() {
            return API.request('/user/info/');
        },

        async update(data) {
            return API.request('/user/update/', 'POST', data);
        },

        async changePassword(oldPassword, newPassword, confirmPassword) {
            return API.request('/user/change-password/', 'POST', { old_password: oldPassword, new_password: newPassword, confirm_password: confirmPassword });
        },

        async login(phone, password) {
            return API.request('/login/', 'POST', { phone, password });
        },

        async register(data) {
            return API.request('/register/', 'POST', data);
        },

        async logout() {
            return API.request('/logout/', 'POST');
        },

        // 找回密码两步：先拿验证码（演示环境验证码直接回显在响应里），再凭码重置
        async sendResetCode(phone) {
            return API.request('/auth/send-reset-code/', 'POST', { phone: phone });
        },

        async resetPassword(phone, code, newPassword, confirmPassword) {
            return API.request('/auth/reset-password/', 'POST', {
                phone: phone,
                code: code,
                new_password: newPassword,
                confirm_password: confirmPassword
            });
        }
    },

    task: {
        async getList() {
            return API.request('/tasks/');
        },

        async add(data) {
            return API.request('/tasks/add/', 'POST', data);
        },

        async update(id, data) {
            return API.request('/tasks/update/', 'POST', { id, ...data });
        },

        async delete(id) {
            return API.request('/tasks/delete/', 'POST', { id });
        }
    },

    partner: {
        // params 可选：{ keyword, major, tag, page, page_size }，GET 请求通过查询字符串透传
        async getRecommended(params = {}) {
            const query = new URLSearchParams();
            Object.keys(params).forEach(function(key) {
                const val = params[key];
                if (val !== '' && val !== null && val !== undefined) {
                    query.append(key, val);
                }
            });
            const qs = query.toString();
            return API.request('/partners/recommended/' + (qs ? '?' + qs : ''));
        },

        async connect(partnerId) {
            return API.request('/partners/connect/', 'POST', { partner_id: partnerId });
        },

        async getList() {
            return API.request('/partners/list/');
        },

        async getDetail(partnerId) {
            return API.request(`/partners/detail/${partnerId}/`);
        },

        async getPendingRequests() {
            return API.request('/partners/pending/');
        },

        async respondRequest(requestId, action) {
            return API.request('/partners/respond/', 'POST', {
                request_id: requestId,
                action: action
            });
        },

        async delete(partnerId) {
            return API.request(`/partners/${partnerId}/delete/`, 'POST');
        }
    },

    stats: {
        async get() {
            return API.request('/study/stats/');
        }
    },

    topic: {
        async getTop() {
            return API.request('/topics/');
        },
        // 话题并进帖子广场后详情和评论走 post 接口，这里只留榜单、发起和审核
        async create(title) {
            return API.request('/topics/create/', 'POST', {
                title: title
            });
        },
        async getPending() {
            return API.request('/topics/pending/');
        },
        async approve(topicId) {
            return API.request('/topics/approve/', 'POST', {
                topic_id: topicId
            });
        },
        async reject(topicId) {
            return API.request('/topics/reject/', 'POST', {
                topic_id: topicId
            });
        }
    },

    chat: {
        async getMessages(partnerId) {
            return API.request(`/chat/messages/${partnerId}/`);
        },

        async sendMessage(receiverId, content) {
            return API.request('/chat/send/', 'POST', {
                receiver_id: receiverId,
                content: content
            });
        },

        async getRecentChats() {
            return API.request('/chat/recent/');
        },

        async markAsRead(partnerId) {
            return API.request('/chat/mark-read/', 'POST', { partner_id: partnerId });
        },

        // @AI 召唤助理：content 以 @AI 开头，后端存完用户消息后让 AI 助理作答
        async sendAiMessage(partnerId, content) {
            return API.request('/chat/ai-send/', 'POST', {
                partner_id: partnerId,
                content: content
            });
        },

        // @AI 按钮显隐用：管理员没配 Key 或关了开关就是不可用
        async getAiStatus() {
            return API.request('/chat/ai-status/');
        }
    },

    study: {
        async getStats() {
            return API.request('/study/stats/');
        },

        async addFocusTime(minutes, subject) {
            const payload = { minutes: minutes };
            if (subject) payload.subject = subject;
            return API.request('/study/add-focus-time/', 'POST', payload);
        }
    },

    notification: {
        async getList(category = 'all') {
            return API.request(`/notifications/?category=${category}`);
        },

        async markRead(notificationId = null) {
            return API.request('/notifications/mark-read/', 'POST', {
                notification_id: notificationId
            });
        },

        async clear() {
            return API.request('/notifications/clear/', 'POST');
        }
    },

    file: {
        async getList() {
            return API.request('/files/list/');
        },

        async getSharedList() {
            return API.request('/files/shared/');
        },

        async upload(formData) {
            const response = await fetch('/api/files/upload/', {
                method: 'POST',
                body: formData,
                headers: {
                    'X-CSRFToken': API.getCSRFToken()
                }
            });
            return response.json();
        },

        async delete(fileId) {
            return API.request(`/files/delete/${fileId}/`, 'DELETE');
        },

        // 更新文件公开状态（公开/私有切换），对应后端 /files/update/<file_id>/
        async updatePublic(fileId, isPublic) {
            return API.request(`/files/update/${fileId}/`, 'POST', { is_public: isPublic });
        }
    },

    gift: {
        async send(partnerId, giftType) {
            return API.request('/gift/send/', 'POST', {
                partner_id: partnerId,
                gift_type: giftType
            });
        }
    },

    group: {
        async getMyGroups() {
            return API.request('/groups/my/');
        },

        async getDetail(groupId) {
            return API.request(`/groups/detail/${groupId}/`);
        },

        async create(data) {
            return API.request('/groups/create/', 'POST', data);
        },

        async join(inviteCode) {
            return API.request('/groups/join/', 'POST', { invite_code: inviteCode });
        },

        async apply(groupId) {
            return API.request('/groups/apply/', 'POST', { group_id: groupId });
        },

        async leave(groupId, action = 'leave') {
            return API.request('/groups/leave/', 'POST', { group_id: groupId, action: action });
        },

        async getMessages(groupId) {
            return API.request(`/groups/${groupId}/messages/`);
        },

        async sendMessage(groupId, content) {
            return API.request('/groups/send/', 'POST', {
                group_id: groupId,
                content: content
            });
        },

        async handleMember(groupId, memberId, action) {
            return API.request('/groups/handle-member/', 'POST', {
                group_id: groupId, member_id: memberId, action: action
            });
        }
    },

    post: {
        async getList(page = 1, pageSize = 10, category = '') {
            let endpoint = `/posts/?page=${page}&page_size=${pageSize}`;
            if (category) endpoint += `&category=${encodeURIComponent(category)}`;
            return API.request(endpoint);
        },

        async create(data) {
            return API.request('/posts/create/', 'POST', data);
        },

        async getDetail(postId) {
            return API.request(`/posts/${postId}/`);
        },

        async addComment(postId, content, parentId = null) {
            return API.request(`/posts/${postId}/comment/`, 'POST', {
                post_id: postId, content: content, parent_id: parentId
            });
        },

        async toggleLike(postId) {
            return API.request(`/posts/${postId}/like/`, 'POST', { post_id: postId });
        },

        async delete(postId) {
            return API.request(`/posts/${postId}/delete/`, 'POST');
        }
    },

    report: {
        async reportUser(targetUserId, reportType, description, evidence = '') {
            return API.request('/users/report/', 'POST', {
                target_user_id: targetUserId,
                report_type: reportType,
                description: description,
                evidence: evidence
            });
        },

        async blockUser(targetUserId) {
            return API.request('/users/block/', 'POST', { target_user_id: targetUserId });
        },

        async getBlockedList() {
            return API.request('/users/blocked/');
        }
    },

    feedback: {
        async submit(data) {
            return API.request('/feedback/submit/', 'POST', data);
        }
    },

    // 管理看板专用：除 overview 等统计外全是写操作，后端有管理员校验，
    // 非管理员调用会拿到 success:false + 无权限提示
    admin: {
        async getOverview() {
            return API.request('/admin/overview/');
        },

        async getRecentUsers() {
            return API.request('/admin/recent-users/');
        },

        async getTodos() {
            return API.request('/admin/todos/');
        },

        async getLibraryStats() {
            return API.request('/admin/library-stats/');
        },

        // 举报处理：action 传 resolved（查实）或 dismissed（驳回）
        async processReport(reportId, action) {
            return API.request('/admin/process-report/', 'POST', {
                report_id: reportId,
                action: action
            });
        },

        async getUsers(keyword = '') {
            const qs = keyword ? `?keyword=${encodeURIComponent(keyword)}` : '';
            return API.request(`/admin/users/${qs}`);
        },

        async resetUserPassword(userId, newPassword) {
            return API.request('/admin/reset-user-password/', 'POST', {
                user_id: userId,
                new_password: newPassword
            });
        },

        async toggleUserDisabled(userId) {
            return API.request('/admin/toggle-user-disabled/', 'POST', { user_id: userId });
        },

        async getPosts() {
            return API.request('/admin/posts/');
        },

        async deletePost(postId) {
            return API.request('/admin/delete-post/', 'POST', { post_id: postId });
        },

        async togglePostPinned(postId) {
            return API.request('/admin/toggle-post-pinned/', 'POST', { post_id: postId });
        },

        // AI助理接口配置：读取（Key 打码）与保存
        async getAiConfig() {
            return API.request('/admin/ai-config/');
        },

        async saveAiConfig(data) {
            return API.request('/admin/ai-config/save/', 'POST', data);
        }
    }
};

if (typeof module !== 'undefined' && module.exports) {
    module.exports = API;
}
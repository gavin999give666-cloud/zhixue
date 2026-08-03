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
        async getRecommended() {
            return API.request('/partners/recommended/');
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
        async getDetail(topicId) {
            return API.request(`/topics/detail/${topicId}/`);
        },
        async addComment(topicId, content) {
            return API.request(`/topics/${topicId}/comment/`, 'POST', {
                content: content
            });
        },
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

        async sendAiMessage(partnerId, content) {
            return API.request('/chat/ai-send/', 'POST', {
                partner_id: partnerId,
                content: content
            });
        }
    },

    study: {
        async getStats() {
            return API.request('/study/stats/');
        },

        async addFocusTime(minutes) {
            return API.request('/study/add-focus-time/', 'POST', { minutes: minutes });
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

        async leave(groupId) {
            return API.request('/groups/leave/', 'POST', { group_id: groupId });
        },

        async getMessages(groupId) {
            return API.request(`/groups/${groupId}/messages/`);
        },

        async sendMessage(groupId, content) {
            return API.request('/groups/send/', 'POST', {
                group_id: groupId,
                content: content
            });
        }
    }
};

if (typeof module !== 'undefined' && module.exports) {
    module.exports = API;
}
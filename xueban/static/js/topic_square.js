/* 话题广场：榜单加载、详情弹窗、发评论、发起话题。
   拆成对象命名空间是为了避免和帖子广场的同名函数打架。 */
const TopicSquare = {
    topics: [],
    currentTopicId: null,

    /* 加载榜单：取前五个已审核话题，第一名渲染成榜首大卡 */
    async loadBoard() {
        const list = document.getElementById('rankList');
        try {
            const result = await API.topic.getTop();
            if (!result.success) {
                list.innerHTML = '<div class="empty-state" style="padding:var(--space-lg);"><div class="empty-icon">🌫️</div><div class="empty-title">榜单还在打捞中</div><div class="empty-desc">' + escapeHtml(result.message || '加载失败，请稍后重试') + '</div></div>';
                return;
            }
            this.topics = result.topics || [];
            this.renderBoard();
        } catch (err) {
            console.error('加载话题榜单失败:', err);
            list.innerHTML = '<div class="empty-state" style="padding:var(--space-lg);"><div class="empty-icon">⚠️</div><div class="empty-title">加载失败</div><div class="empty-desc">请刷新页面重试</div></div>';
        }
    },

    renderBoard() {
        const list = document.getElementById('rankList');
        const championCard = document.getElementById('championCard');

        if (this.topics.length === 0) {
            championCard.style.display = 'none';
            list.innerHTML = '<div class="empty-state" style="padding:var(--space-lg);"><div class="empty-icon">🕊️</div><div class="empty-title">还没有上榜话题</div><div class="empty-desc">点右上角"发起话题"，做第一个上榜的人</div></div>';
            return;
        }

        // 第一名进大卡
        const top = this.topics[0];
        document.getElementById('championTitle').textContent = top.title;
        document.getElementById('championCount').textContent = top.participant_count;
        document.getElementById('championRank').textContent = '第 ' + (top.rank || 1) + ' 名';
        championCard.style.display = '';
        championCard.onclick = () => this.openDetail(top.id);

        // 二到五名排右侧榜单
        let html = '';
        this.topics.forEach(function(t, idx) {
            if (idx === 0) return;
            const medal = idx === 1 ? '<div class="rank-medal m2">2</div>'
                        : idx === 2 ? '<div class="rank-medal m3">3</div>'
                        : '<div class="rank-medal m' + (idx + 1) + '">' + (idx + 1) + '</div>';
            html += '<div class="rank-row" data-id="' + t.id + '">' +
                medal +
                '<div class="rank-title">' + escapeHtml(t.title) + '</div>' +
                '<div class="rank-count"><b>' + t.participant_count + '</b> 人参与</div>' +
                '</div>';
        });
        // 只有一条时榜单区给个占位说明
        if (!html) {
            html = '<div class="text-sm text-muted" style="padding:var(--space-md) 0;">目前只有榜首一个话题，发起更多话题就能把榜单填满。</div>';
        }
        list.innerHTML = html;

        // 名次行点击进详情
        list.querySelectorAll('.rank-row').forEach(row => {
            row.addEventListener('click', () => this.openDetail(parseInt(row.dataset.id, 10)));
        });
    },

    /* 详情弹窗：话题标题 + 讨论区 + 评论输入框 */
    async openDetail(topicId) {
        // topicId 为空时默认打开榜首
        if (topicId === null || typeof topicId === 'undefined') {
            if (this.topics.length === 0) return;
            topicId = this.topics[0].id;
        }
        this.currentTopicId = topicId;
        openModal('topicDetailModal');
        const wrap = document.getElementById('topicDetailContent');
        wrap.innerHTML = '<div class="loading"><div class="loading-spinner"></div></div>';

        try {
            const result = await API.topic.getDetail(topicId);
            if (!result.success) {
                wrap.innerHTML = '<div class="empty-state" style="padding:var(--space-lg);"><div class="empty-icon">🔍</div><div class="empty-title">' + escapeHtml(result.message || '话题不存在') + '</div></div>';
                return;
            }
            this.renderDetail(result.topic, result.comments || []);
        } catch (err) {
            console.error('加载话题详情失败:', err);
            wrap.innerHTML = '<div class="empty-state" style="padding:var(--space-lg);"><div class="empty-icon">⚠️</div><div class="empty-title">加载失败</div></div>';
        }
    },

    renderDetail(topic, comments) {
        const wrap = document.getElementById('topicDetailContent');
        let commentHtml = '';
        if (comments.length === 0) {
            commentHtml = '<div class="text-sm text-muted" style="padding:var(--space-md) 0;">还没有人发言，坐个沙发？</div>';
        } else {
            comments.forEach(function(c) {
                const avatar = c.user_avatar
                    ? '<img src="' + c.user_avatar + '" alt="头像" style="width:32px;height:32px;border-radius:50%;object-fit:cover;">'
                    : '<div class="avatar avatar-sm">' + escapeHtml((c.user_nickname || 'U').charAt(0)) + '</div>';
                commentHtml += '<div class="comment-item">' +
                    avatar +
                    '<div class="comment-bubble">' +
                        '<div class="comment-meta"><b>' + escapeHtml(c.user_nickname) + '</b><span>' + formatTime(c.created_at) + '</span></div>' +
                        '<div class="comment-text">' + escapeHtml(c.content) + '</div>' +
                    '</div></div>';
            });
        }

        wrap.innerHTML =
            '<h3 class="modal-title" style="margin-bottom:4px;">' + escapeHtml(topic.title) + '</h3>' +
            '<div class="text-sm text-muted" style="margin-bottom:var(--space-md);">💬 ' + topic.participant_count + ' 人参与 · 创建于 ' + (topic.created_at || '') + '</div>' +
            '<div style="max-height:320px;overflow-y:auto;padding-right:4px;" id="commentScroll">' + commentHtml + '</div>' +
            '<div class="form-group" style="margin-top:var(--space-md);margin-bottom:0;">' +
                '<label class="form-label" for="commentInput">参与讨论（每次 +2 积分）</label>' +
                '<div style="display:flex;gap:8px;">' +
                    '<input type="text" class="form-input" id="commentInput" placeholder="说点什么…" maxlength="200" onkeydown="if(event.key===\'Enter\')TopicSquare.submitComment()">' +
                    '<button class="btn btn-primary" id="submitCommentBtn" onclick="TopicSquare.submitComment()">发送</button>' +
                '</div>' +
            '</div>';
    },

    async submitComment() {
        const input = document.getElementById('commentInput');
        const content = (input.value || '').trim();
        if (!content) { showToast('先写点什么再发送吧', 'warning'); return; }
        if (!Auth.isLoggedIn()) { showToast('登录后才能参与讨论', 'warning'); return; }

        const btn = document.getElementById('submitCommentBtn');
        btn.disabled = true;
        try {
            const result = await API.topic.addComment(this.currentTopicId, content);
            if (result.success) {
                showToast(result.message || '评论成功', 'success');
                // 刷新详情和榜单（参与人数变了排名可能也要变）
                await this.openDetail(this.currentTopicId);
                this.loadBoard();
            } else {
                showToast(result.message || '评论失败', 'error');
            }
        } catch (err) {
            showToast('网络错误，请稍后重试', 'error');
        } finally {
            btn.disabled = false;
        }
    },

    /* 发起话题 */
    openCreateModal() {
        if (!Auth.isLoggedIn()) {
            window.location.href = '/login/?next=/topic-square/';
            return;
        }
        document.getElementById('topicTitleInput').value = '';
        this.updateCount();
        openModal('createTopicModal');
    },

    updateCount() {
        const len = document.getElementById('topicTitleInput').value.length;
        const counter = document.getElementById('topicTitleCount');
        counter.textContent = len;
        counter.parentElement.classList.toggle('over', len >= 15);
    },

    async submitTopic() {
        const input = document.getElementById('topicTitleInput');
        const title = input.value.trim();
        if (!title) { showToast('话题标题不能为空', 'warning'); return; }

        const btn = document.getElementById('submitTopicBtn');
        btn.disabled = true;
        try {
            const result = await API.topic.create(title);
            if (result.success) {
                closeModal('createTopicModal');
                showToast(result.message || '已提交，等待管理员审核', 'success');
            } else {
                showToast(result.message || '提交失败', 'error');
            }
        } catch (err) {
            showToast('网络错误，请稍后重试', 'error');
        } finally {
            btn.disabled = false;
        }
    }
};

document.addEventListener('DOMContentLoaded', function() {
    TopicSquare.loadBoard();
});

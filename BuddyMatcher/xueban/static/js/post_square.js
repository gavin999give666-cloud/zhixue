(function () {
    'use strict';

    /* ===== 状态 ===== */
    var state = {
        page: 1,
        pageSize: 10,
        category: '',
        posts: [],
        total: 0,
        loading: false,
        hasMore: true,
        likedSet: {},            // { postId: boolean } 本地点赞状态
        currentDetail: null,     // { post, comments }
        commentMap: {},          // { commentId: comment }
        replyParentId: null,
        reportTargetUserId: null
    };

    /* ===== 分类配置（不同颜色 badge 区分） ===== */
    var CATEGORY_MAP = {
        '分享': { badge: 'badge-info', icon: '💬' },
        '提问': { badge: 'badge-warning', icon: '❓' },
        '求助': { badge: 'badge-danger', icon: '🆘' },
        '公告': { badge: 'badge-primary', icon: '📢' },
        '话题': { badge: 'badge-success', icon: '🔥' }
    };

    function categoryBadge(cat) {
        var c = CATEGORY_MAP[cat] || { badge: 'badge-default', icon: '📌' };
        return '<span class="badge ' + c.badge + '">' + c.icon + ' ' + escapeHtml(cat || '其他') + '</span>';
    }

    /* ===== 头像（无头像时用首字母占位） ===== */
    function avatarHtml(avatar, nickname, size) {
        size = size || 'avatar-sm';
        var initial = (nickname || 'U').charAt(0).toUpperCase();
        if (avatar) {
            return '<div class="avatar-circle ' + size + '"><img src="' + escapeHtml(avatar) + '" alt="头像"></div>';
        }
        return '<div class="avatar-circle ' + size + '">' + escapeHtml(initial) + '</div>';
    }

    /* ===== 统计 & 摘要 ===== */
    function renderStats() {
        var likes = 0, comments = 0, views = 0;
        state.posts.forEach(function (p) {
            likes += p.likes_count || 0;
            comments += p.comments_count || 0;
            views += p.views_count || 0;
        });
        document.getElementById('statTotal').textContent = state.total;
        document.getElementById('statLikes').textContent = likes;
        document.getElementById('statComments').textContent = comments;
        document.getElementById('statViews').textContent = views;

        var summary = document.getElementById('listSummary');
        if (summary) {
            summary.textContent = '共 ' + state.total + ' 个帖子 · 已加载 ' + state.posts.length;
        }
    }

    /* ===== 骨架屏 ===== */
    function renderSkeleton(n) {
        var html = '';
        for (var i = 0; i < n; i++) {
            html +=
                '<div class="card skeleton-card">' +
                  '<div class="flex items-center gap-md mb-md">' +
                    '<div class="skeleton" style="width:40px;height:40px;border-radius:50%;"></div>' +
                    '<div class="flex-1">' +
                      '<div class="skeleton" style="width:120px;height:14px;margin-bottom:8px;"></div>' +
                      '<div class="skeleton" style="width:80px;height:12px;"></div>' +
                    '</div>' +
                  '</div>' +
                  '<div class="skeleton" style="width:80%;height:18px;margin-bottom:12px;"></div>' +
                  '<div class="skeleton" style="width:100%;height:14px;margin-bottom:6px;"></div>' +
                  '<div class="skeleton" style="width:60%;height:14px;"></div>' +
                '</div>';
        }
        document.getElementById('postsList').innerHTML = html;
    }

    /* ===== 空状态 ===== */
    function renderEmpty() {
        document.getElementById('postsList').innerHTML =
            '<div class="empty-state">' +
              '<div class="empty-icon">📭</div>' +
              '<div class="empty-title">暂无帖子</div>' +
              '<div class="empty-desc">' + (state.category ? '该分类下还没有帖子，换个分类看看吧' : '广场还没有帖子，快来发布第一条吧') + '</div>' +
              '<button class="btn btn-primary" onclick="PostSquare.openCreatePostModal()">立即发帖</button>' +
            '</div>';
    }

    /* ===== 错误状态 ===== */
    function renderError(msg) {
        document.getElementById('postsList').innerHTML =
            '<div class="empty-state">' +
              '<div class="empty-icon">⚠️</div>' +
              '<div class="empty-title">加载失败</div>' +
              '<div class="empty-desc">' + escapeHtml(msg || '请稍后重试') + '</div>' +
              '<button class="btn btn-secondary" onclick="PostSquare.loadPosts(true)">重新加载</button>' +
            '</div>';
    }

    /* ===== 未登录引导（替代不友好的"加载失败"） ===== */
    function isAuthError(msg) {
        if (!msg) return false;
        msg = String(msg);
        return /登录|未登|请先登|login|unauthorized|未授权/i.test(msg);
    }

    function renderNotLoggedIn() {
        document.getElementById('postsList').innerHTML =
            '<div class="empty-state">' +
              '<div class="empty-icon">🔐</div>' +
              '<div class="empty-title">登录后查看帖子广场</div>' +
              '<div class="empty-desc">登录账号即可浏览帖子、发帖交流、点赞与评论，和同学们一起分享学习心得</div>' +
              '<div class="flex items-center gap-md" style="justify-content:center;flex-wrap:wrap;">' +
                '<a class="btn btn-primary" href="/login/">立即登录</a>' +
                '<a class="btn btn-secondary" href="/register/step1/">注册新账号</a>' +
              '</div>' +
            '</div>';
        var wrap = document.getElementById('loadMoreWrap');
        var endHint = document.getElementById('endHint');
        if (wrap) wrap.style.display = 'none';
        if (endHint) endHint.style.display = 'none';
        var summary = document.getElementById('listSummary');
        if (summary) summary.textContent = '请先登录后查看';
    }

    /* ===== 渲染帖子列表 ===== */
    function renderPosts() {
        if (state.posts.length === 0) {
            renderEmpty();
            return;
        }
        var html = '';
        state.posts.forEach(function (p) {
            var liked = state.likedSet[p.id] === true;
            var excerpt = (p.content || '').replace(/\n/g, ' ');
            // 话题只有标题，靠 CSS 隐藏摘要，列表里多展示一项参与人数
            var isTopic = p.post_type === 'topic';
            var joinStat = isTopic
                ? '<span class="post-stat">👥 ' + (p.participants || 0) + '人参与</span>'
                : '';
            html +=
                '<article class="card post-card ' + (isTopic ? 'post-card-topic' : '') + '" onclick="PostSquare.openDetail(' + p.id + ')">' +
                  '<div class="flex items-center justify-between mb-md">' +
                    '<div class="flex items-center gap-md">' +
                      avatarHtml(p.author_avatar, p.author_nickname, 'avatar-sm') +
                      '<div class="flex flex-col">' +
                        '<span class="post-author">' + escapeHtml(p.author_nickname || '匿名用户') + '</span>' +
                        '<span class="text-xs text-muted">' + formatTime(p.created_at) + '</span>' +
                      '</div>' +
                    '</div>' +
                    (p.is_pinned ? '<span class="badge badge-success">📌 置顶</span> ' : '') + categoryBadge(p.category) +
                  '</div>' +
                  '<h3 class="post-card-title">' + escapeHtml(p.title) + '</h3>' +
                  '<p class="post-card-excerpt">' + escapeHtml(excerpt) + '</p>' +
                  '<div class="post-card-footer flex items-center justify-between">' +
                    '<div class="flex items-center gap-lg text-sm text-muted">' +
                      '<span class="post-stat ' + (liked ? 'liked' : '') + '" id="likeStat_' + p.id + '" onclick="event.stopPropagation();PostSquare.toggleLike(' + p.id + ')">' +
                        (liked ? '❤️ ' : '🤍 ') + (p.likes_count || 0) +
                      '</span>' +
                      '<span class="post-stat">💬 ' + (p.comments_count || 0) + '</span>' +
                      '<span class="post-stat">👁 ' + (p.views_count || 0) + '</span>' +
                      joinStat +
                    '</div>' +
                    '<span class="text-xs text-primary font-medium">查看详情 →</span>' +
                  '</div>' +
                '</article>';
        });
        document.getElementById('postsList').innerHTML = html;
    }

    /* ===== 列表点赞按钮局部更新（避免整列表重渲染） ===== */
    function updateListLikeUI(postId) {
        var p = null;
        for (var i = 0; i < state.posts.length; i++) {
            if (state.posts[i].id === postId) { p = state.posts[i]; break; }
        }
        if (!p) return;
        var el = document.getElementById('likeStat_' + postId);
        if (!el) return;
        var liked = state.likedSet[postId] === true;
        el.className = 'post-stat ' + (liked ? 'liked' : '');
        el.innerHTML = (liked ? '❤️ ' : '🤍 ') + (p.likes_count || 0);
    }

    /* ===== 加载帖子 ===== */
    async function loadPosts(reset) {
        if (state.loading) return;
        // 未登录时直接展示登录引导，避免出现"加载失败"的不友好提示
        if (!Auth.isLoggedIn()) {
            state.posts = [];
            state.total = 0;
            state.hasMore = false;
            renderNotLoggedIn();
            return;
        }
        if (reset) {
            state.page = 1;
            state.posts = [];
            state.hasMore = true;
            renderSkeleton(3);
            updateLoadMore();
        }
        state.loading = true;
        var btn = document.getElementById('loadMoreBtn');
        if (btn && !reset) { btn.disabled = true; btn.textContent = '加载中...'; }
        try {
            var res = await API.post.getList(state.page, state.pageSize, state.category);
            if (res.success) {
                var list = res.posts || [];
                state.total = res.total || 0;
                if (reset) state.posts = list;
                else state.posts = state.posts.concat(list);
                state.hasMore = state.posts.length < state.total && list.length > 0;
                renderPosts();
            } else {
                if (isAuthError(res.message)) {
                    // 会话失效：清除本地登录态并引导登录
                    Auth.clearUserInfo();
                    state.posts = [];
                    state.total = 0;
                    state.hasMore = false;
                    renderNotLoggedIn();
                } else if (reset) {
                    renderError(res.message);
                } else {
                    showToast(res.message || '加载失败', 'error');
                }
            }
        } catch (e) {
            if (reset) renderError('网络错误，请检查网络连接');
            else showToast('网络错误', 'error');
        } finally {
            state.loading = false;
            renderStats();
            updateLoadMore();
        }
    }

    function updateLoadMore() {
        var wrap = document.getElementById('loadMoreWrap');
        var endHint = document.getElementById('endHint');
        var btn = document.getElementById('loadMoreBtn');
        if (state.posts.length === 0) {
            wrap.style.display = 'none';
            endHint.style.display = 'none';
            return;
        }
        if (state.hasMore) {
            wrap.style.display = 'block';
            endHint.style.display = 'none';
            if (btn) {
                btn.disabled = state.loading;
                btn.textContent = state.loading ? '加载中...' : '加载更多 (' + state.posts.length + '/' + state.total + ')';
            }
        } else {
            wrap.style.display = 'none';
            endHint.style.display = 'block';
        }
    }

    /* ===== 分类筛选 ===== */
    function setActiveTab(cat) {
        var tabs = document.querySelectorAll('.filter-tab');
        for (var i = 0; i < tabs.length; i++) {
            tabs[i].classList.toggle('active', tabs[i].getAttribute('data-cat') === cat);
        }
    }

    function filterByCategory(cat) {
        if (state.category === cat) return;
        state.category = cat;
        setActiveTab(cat);
        loadPosts(true);
    }

    function loadMore() {
        if (!state.hasMore || state.loading) return;
        state.page++;
        loadPosts(false);
    }

    /* ===== 发帖 ===== */
    function openCreatePostModal() {
        if (!Auth.isLoggedIn()) {
            showToast('请先登录后再发帖', 'warning');
            setTimeout(function () { window.location.href = '/login/'; }, 800);
            return;
        }
        document.getElementById('postTitle').value = '';
        document.getElementById('postCategory').value = '分享';
        document.getElementById('postContent').value = '';
        openModal('createPostModal');
        setTimeout(function () { document.getElementById('postTitle').focus(); }, 80);
    }

    async function submitPost() {
        var title = document.getElementById('postTitle').value.trim();
        var content = document.getElementById('postContent').value.trim();
        var category = document.getElementById('postCategory').value;
        if (!title) { showToast('请输入标题', 'warning'); return; }
        if (!content) { showToast('请输入内容', 'warning'); return; }
        var btn = document.getElementById('submitPostBtn');
        btn.disabled = true;
        btn.textContent = '发布中...';
        try {
            var res = await API.post.create({ title: title, content: content, category: category });
            if (res.success) {
                showToast('发布成功', 'success');
                closeModal('createPostModal');
                // 发布后回到「全部」并刷新
                state.category = '';
                setActiveTab('');
                loadPosts(true);
            } else {
                showToast(res.message || '发布失败', 'error');
            }
        } catch (e) {
            showToast('网络错误，请重试', 'error');
        } finally {
            btn.disabled = false;
            btn.textContent = '发布';
        }
    }

    /* ===== 帖子详情 ===== */
    async function openDetail(postId) {
        state.currentDetail = null;
        state.replyParentId = null;
        document.getElementById('postDetailContent').innerHTML =
            '<div class="loading"><div class="loading-spinner"></div></div>';
        openModal('postDetailModal');
        try {
            var res = await API.post.getDetail(postId);
            if (res.success) {
                state.likedSet[postId] = !!res.post.has_liked;
                state.currentDetail = { post: res.post, comments: res.comments || [] };
                renderDetail();
            } else {
                document.getElementById('postDetailContent').innerHTML =
                    '<div class="empty-state"><div class="empty-icon">⚠️</div><div class="empty-title">加载失败</div><div class="empty-desc">' + escapeHtml(res.message || '') + '</div></div>';
            }
        } catch (e) {
            document.getElementById('postDetailContent').innerHTML =
                '<div class="empty-state"><div class="empty-icon">⚠️</div><div class="empty-title">网络错误</div><div class="empty-desc">请关闭后重试</div></div>';
        }
    }

    function renderDetail() {
        if (!state.currentDetail) return;
        var post = state.currentDetail.post;
        var comments = state.currentDetail.comments;
        state.commentMap = {};
        comments.forEach(function (c) { state.commentMap[c.id] = c; });

        var liked = state.likedSet[post.id] === true;
        var html =
            '<div class="post-detail">' +
              '<div class="flex items-center justify-between mb-md">' +
                categoryBadge(post.category) +
                '<span class="text-xs text-muted">' + formatTime(post.created_at) + '</span>' +
              '</div>' +
              '<h2 class="post-detail-title">' + escapeHtml(post.title) + '</h2>' +
              '<div class="flex items-center gap-md mb-lg">' +
                avatarHtml(post.author_avatar, post.author_nickname, 'avatar-md') +
                '<div class="flex-1">' +
                  '<div class="font-semibold">' + escapeHtml(post.author_nickname || '匿名用户') + '</div>' +
                  '<div class="flex items-center gap-md text-xs text-muted mt-sm">' +
                    '<span>👍 ' + (post.likes_count || 0) + '</span>' +
                    '<span>💬 ' + (post.comments_count || 0) + '</span>' +
                    '<span>👁 ' + (post.views_count || 0) + '</span>' +
                  '</div>' +
                '</div>' +
                '<div class="flex items-center gap-sm">' +
                  '<button class="btn btn-ghost btn-sm" onclick="PostSquare.openReport(' + post.author_id + ')">举报</button>' +
                  '<button class="btn btn-ghost btn-sm" onclick="PostSquare.blockAuthor(' + post.author_id + ')">拉黑</button>' +
                '</div>' +
              '</div>' +
              '<div class="divider"></div>' +
              (post.post_type === 'topic'
                ? '<div class="topic-join-hint">🔥 已有 <b>' + (post.participants || 0) + '</b> 位同学参与讨论，在下方留言即可加入话题，首次参与可得 2 积分</div>'
                : '<div class="post-detail-content">' + escapeHtml(post.content) + '</div>') +
              '<div class="flex items-center gap-md mt-lg mb-lg">' +
                '<button class="btn ' + (liked ? 'btn-danger' : 'btn-secondary') + ' btn-sm" id="detailLikeBtn" onclick="PostSquare.toggleLikeDetail(' + post.id + ')">' +
                  (liked ? '❤️ 已点赞 ' : '🤍 点赞 ') + '<span id="detailLikeCount">' + (post.likes_count || 0) + '</span>' +
                '</button>' +
                '<span class="text-sm text-muted">👁 ' + (post.views_count || 0) + ' 浏览</span>' +
              '</div>' +
              '<div class="divider"></div>' +
              '<div class="comment-section">' +
                '<h4 class="font-semibold mb-md" id="commentSectionTitle">评论 (' + (post.comments_count || 0) + ')</h4>' +
                '<div class="comment-input-wrap mb-lg">' +
                  '<textarea class="form-textarea comment-input" id="commentInput" placeholder="写下你的评论..." rows="1" ' +
                    'onkeydown="PostSquare.onCommentKey(event,' + post.id + ')" ' +
                    'onkeyup="if(event.key===\'Escape\')PostSquare.cancelReply()"></textarea>' +
                  '<button class="btn btn-primary" onclick="PostSquare.submitComment(' + post.id + ')">发送</button>' +
                '</div>' +
                '<div id="commentList">' + buildCommentsHtml(comments, post.author_id) + '</div>' +
              '</div>' +
            '</div>';
        document.getElementById('postDetailContent').innerHTML = html;
    }

    function buildCommentsHtml(comments, postAuthorId) {
        var topLevel = [];
        var repliesMap = {};
        comments.forEach(function (c) {
            if (c.parent_id) {
                if (!repliesMap[c.parent_id]) repliesMap[c.parent_id] = [];
                repliesMap[c.parent_id].push(c);
            } else {
                topLevel.push(c);
            }
        });
        if (topLevel.length === 0) {
            return '<div class="empty-state" style="padding:var(--space-lg);"><div class="empty-icon">💭</div><div class="empty-desc">还没有评论，来说点什么吧</div></div>';
        }
        var html = '';
        topLevel.forEach(function (c) {
            html += renderCommentItem(c, repliesMap, postAuthorId, false);
        });
        return html;
    }

    function renderCommentItem(c, repliesMap, postAuthorId, isReply) {
        var replies = repliesMap[c.id] || [];
        var html =
            '<div class="comment-item flex gap-md ' + (isReply ? 'comment-reply' : '') + '">' +
              avatarHtml(c.author_avatar, c.author_nickname, 'avatar-sm') +
              '<div class="flex-1">' +
                '<div class="flex items-center gap-sm">' +
                  '<span class="font-medium text-sm">' + escapeHtml(c.author_nickname || '匿名') + '</span>' +
                  (c.author_id === postAuthorId ? '<span class="badge badge-primary">作者</span>' : '') +
                  '<span class="text-xs text-muted">' + formatTime(c.created_at) + '</span>' +
                '</div>' +
                '<div class="comment-text">' + escapeHtml(c.content) + '</div>' +
                '<button class="btn btn-ghost btn-sm mt-sm" onclick="PostSquare.replyTo(' + c.id + ')">回复</button>' +
              '</div>' +
            '</div>';
        replies.forEach(function (r) {
            html += renderCommentItem(r, repliesMap, postAuthorId, true);
        });
        return html;
    }

    function renderCommentSection() {
        if (!state.currentDetail) return;
        var post = state.currentDetail.post;
        var comments = state.currentDetail.comments;
        var titleEl = document.getElementById('commentSectionTitle');
        if (titleEl) titleEl.textContent = '评论 (' + (post.comments_count || 0) + ')';
        var listEl = document.getElementById('commentList');
        if (listEl) listEl.innerHTML = buildCommentsHtml(comments, post.author_id);
    }

    /* ===== 评论 ===== */
    function onCommentKey(event, postId) {
        if (event.key === 'Enter' && !event.shiftKey) {
            event.preventDefault();
            submitComment(postId);
        }
    }

    function replyTo(commentId) {
        var c = state.commentMap[commentId];
        state.replyParentId = commentId;
        var input = document.getElementById('commentInput');
        if (input) {
            input.placeholder = '回复 @' + (c ? (c.author_nickname || '匿名') : '匿名') + '：（Esc 取消）';
            input.focus();
        }
    }

    function cancelReply() {
        state.replyParentId = null;
        var input = document.getElementById('commentInput');
        if (input) input.placeholder = '写下你的评论...';
    }

    async function submitComment(postId) {
        var input = document.getElementById('commentInput');
        if (!input) return;
        var content = input.value.trim();
        if (!content) { showToast('请输入评论内容', 'warning'); return; }
        var parentId = state.replyParentId || null;
        input.disabled = true;
        try {
            var res = await API.post.addComment(postId, content, parentId);
            if (res.success) {
                var user = Auth.getUserInfo() || {};
                var newComment = {
                    id: res.comment.id,
                    author_id: res.comment.author_id,
                    author_nickname: user.nickname || '我',
                    author_avatar: user.avatar || '',
                    content: res.comment.content,
                    parent_id: res.comment.parent_id,
                    created_at: res.comment.created_at
                };
                state.currentDetail.comments.push(newComment);
                state.commentMap[newComment.id] = newComment;
                state.currentDetail.post.comments_count = (state.currentDetail.post.comments_count || 0) + 1;
                // 同步列表卡片评论数
                for (var i = 0; i < state.posts.length; i++) {
                    if (state.posts[i].id === postId) {
                        state.posts[i].comments_count = (state.posts[i].comments_count || 0) + 1;
                        break;
                    }
                }
                state.replyParentId = null;
                input.value = '';
                input.placeholder = '写下你的评论...';
                renderCommentSection();
                renderPosts();
                renderStats();
                showToast('评论成功', 'success');
            } else {
                showToast(res.message || '评论失败', 'error');
            }
        } catch (e) {
            showToast('网络错误，请重试', 'error');
        } finally {
            input.disabled = false;
            input.focus();
        }
    }

    /* ===== 点赞（列表卡片，乐观更新） ===== */
    async function toggleLike(postId) {
        var p = null;
        for (var i = 0; i < state.posts.length; i++) {
            if (state.posts[i].id === postId) { p = state.posts[i]; break; }
        }
        if (!p) return;
        var wasLiked = state.likedSet[postId] === true;
        // 乐观更新
        state.likedSet[postId] = !wasLiked;
        p.likes_count = Math.max(0, (p.likes_count || 0) + (wasLiked ? -1 : 1));
        updateListLikeUI(postId);
        renderStats();
        try {
            var res = await API.post.toggleLike(postId);
            if (res.success) {
                state.likedSet[postId] = res.liked;
                p.likes_count = res.likes_count;
                if (state.currentDetail && state.currentDetail.post.id === postId) {
                    state.currentDetail.post.likes_count = res.likes_count;
                    updateDetailLikeUI(postId);
                }
            } else {
                // 回滚
                state.likedSet[postId] = wasLiked;
                p.likes_count = Math.max(0, (p.likes_count || 0) + (wasLiked ? 1 : -1));
                showToast(res.message || '操作失败', 'error');
            }
            updateListLikeUI(postId);
            renderStats();
        } catch (e) {
            state.likedSet[postId] = wasLiked;
            p.likes_count = Math.max(0, (p.likes_count || 0) + (wasLiked ? 1 : -1));
            updateListLikeUI(postId);
            renderStats();
            showToast('网络错误', 'error');
        }
    }

    /* ===== 点赞（详情，局部更新以保留评论草稿） ===== */
    function updateDetailLikeUI(postId) {
        if (!state.currentDetail || state.currentDetail.post.id !== postId) return;
        var post = state.currentDetail.post;
        var liked = state.likedSet[postId] === true;
        var btn = document.getElementById('detailLikeBtn');
        if (btn) {
            btn.className = 'btn ' + (liked ? 'btn-danger' : 'btn-secondary') + ' btn-sm';
            btn.innerHTML = (liked ? '❤️ 已点赞 ' : '🤍 点赞 ') + '<span id="detailLikeCount">' + (post.likes_count || 0) + '</span>';
        }
    }

    async function toggleLikeDetail(postId) {
        var btn = document.getElementById('detailLikeBtn');
        if (btn) btn.disabled = true;
        try {
            var res = await API.post.toggleLike(postId);
            if (res.success) {
                state.likedSet[postId] = res.liked;
                if (state.currentDetail && state.currentDetail.post.id === postId) {
                    state.currentDetail.post.likes_count = res.likes_count;
                }
                // 同步列表卡片
                for (var i = 0; i < state.posts.length; i++) {
                    if (state.posts[i].id === postId) {
                        state.posts[i].likes_count = res.likes_count;
                        updateListLikeUI(postId);
                        break;
                    }
                }
                updateDetailLikeUI(postId);
                renderStats();
                showToast(res.liked ? '点赞成功' : '已取消点赞', res.liked ? 'success' : 'info');
            } else {
                showToast(res.message || '操作失败', 'error');
            }
        } catch (e) {
            showToast('网络错误', 'error');
        } finally {
            if (btn) btn.disabled = false;
        }
    }

    /* ===== 举报 / 拉黑 ===== */
    function openReport(targetUserId) {
        state.reportTargetUserId = targetUserId;
        document.getElementById('reportType').value = 'spam';
        document.getElementById('reportDesc').value = '';
        openModal('reportModal');
        setTimeout(function () { document.getElementById('reportDesc').focus(); }, 80);
    }

    async function submitReport() {
        if (!state.reportTargetUserId) return;
        var type = document.getElementById('reportType').value;
        var desc = document.getElementById('reportDesc').value.trim();
        if (!desc) { showToast('请填写举报描述', 'warning'); return; }
        var btn = document.getElementById('submitReportBtn');
        btn.disabled = true;
        btn.textContent = '提交中...';
        try {
            var res = await API.report.reportUser(state.reportTargetUserId, type, desc);
            if (res.success) {
                showToast('举报已提交，我们会尽快处理', 'success');
                closeModal('reportModal');
                state.reportTargetUserId = null;
            } else {
                showToast(res.message || '举报失败', 'error');
            }
        } catch (e) {
            showToast('网络错误，请重试', 'error');
        } finally {
            btn.disabled = false;
            btn.textContent = '提交举报';
        }
    }

    async function blockAuthor(userId) {
        var nick = '该用户';
        if (state.currentDetail && state.currentDetail.post.author_id === userId) {
            nick = state.currentDetail.post.author_nickname || '该用户';
        }
        if (!confirm('确定拉黑 ' + nick + ' 吗？拉黑后将不再看到该用户的帖子。')) return;
        try {
            var res = await API.report.blockUser(userId);
            if (res.success) {
                showToast('已拉黑', 'success');
                closeModal('postDetailModal');
                loadPosts(true);
            } else {
                showToast(res.message || '操作失败', 'error');
            }
        } catch (e) {
            showToast('网络错误', 'error');
        }
    }

    /* ===== 热门话题榜 ===== */
    async function loadTopicBoard() {
        var board = document.getElementById('topicBoard');
        if (!Auth.isLoggedIn()) return;
        try {
            var res = await API.topic.getTop();
            if (!res.success) return;
            var list = res.topics || [];
            if (list.length === 0) {
                board.innerHTML = '<div class="text-sm text-muted">还没有话题，输入标题发起第一个吧</div>';
                return;
            }
            var html = '';
            list.forEach(function (t) {
                html +=
                    '<span class="topic-chip' + (t.rank === 1 ? ' top1' : '') + '" onclick="PostSquare.openDetail(' + t.id + ')">' +
                      '<span class="rank">#' + t.rank + '</span>' +
                      '<span>' + escapeHtml(t.title) + '</span>' +
                      '<span class="pc">' + (t.participant_count || 0) + '人参与</span>' +
                    '</span>';
            });
            board.innerHTML = html;
        } catch (e) {
            board.innerHTML = '<div class="text-sm text-muted">话题榜加载失败，刷新页面重试</div>';
        }
    }

    async function submitTopic() {
        if (!Auth.isLoggedIn()) {
            showToast('请先登录后再发起话题', 'warning');
            setTimeout(function () { window.location.href = '/login/'; }, 800);
            return;
        }
        var input = document.getElementById('topicTitleInput');
        var btn = document.getElementById('submitTopicBtn');
        var title = input.value.trim();
        if (!title) { showToast('请输入话题标题', 'warning'); input.focus(); return; }
        if (title.length > 15) { showToast('话题标题不能超过15个字', 'warning'); return; }
        btn.disabled = true;
        btn.textContent = '提交中...';
        try {
            var res = await API.topic.create(title);
            if (res.success) {
                showToast(res.message || '话题已提交，等待管理员审核', 'success');
                input.value = '';
            } else {
                showToast(res.message || '发起失败', 'error');
            }
        } catch (e) {
            showToast('网络错误，请重试', 'error');
        } finally {
            btn.disabled = false;
            btn.textContent = '发起';
        }
    }

    /* ===== 暴露接口（供 inline onclick 调用） ===== */
    window.PostSquare = {
        loadPosts: loadPosts,
        filterByCategory: filterByCategory,
        loadMore: loadMore,
        openCreatePostModal: openCreatePostModal,
        submitPost: submitPost,
        openDetail: openDetail,
        toggleLike: toggleLike,
        toggleLikeDetail: toggleLikeDetail,
        onCommentKey: onCommentKey,
        submitComment: submitComment,
        replyTo: replyTo,
        cancelReply: cancelReply,
        openReport: openReport,
        submitReport: submitReport,
        blockAuthor: blockAuthor,
        loadTopicBoard: loadTopicBoard,
        submitTopic: submitTopic
    };

    /* ===== 初始化 ===== */
    function init() {
        loadPosts(true);
        loadTopicBoard();
    }
    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', init);
    } else {
        init();
    }
})();

/* === 找搭子页面逻辑 === */
    /* 推荐、搜索、筛选、分页全部走服务端参数，前端只负责渲染与交互 */

    let allPartners = [];        // 已加载的搭子（跨页累积）
    let currentPage = 1;         // 当前页码
    let hasMore = false;         // 是否还有更多
    let totalCount = 0;          // 命中总数
    let isLoadingMore = false;   // 加载更多锁，防止重复请求
    let requestSeq = 0;          // 推荐请求序号，用于丢弃过期响应
    let currentDetailPartner = null;
    let filterOptions = { majors: [], tags: [] };  // 筛选下拉选项（由后端返回）

    const tagColorClasses = ['badge-primary', 'badge-info', 'badge-success', 'badge-warning'];
    const PAGE_SIZE = 8;         // 每页加载数量

    /* --- 工具函数 --- */
    // 根据昵称哈希生成稳定的头像渐变色
    function getAvatarGradClass(name) {
        if (!name) return 'avatar-grad-1';
        let hash = 0;
        for (let i = 0; i < name.length; i++) {
            hash = name.charCodeAt(i) + ((hash << 5) - hash);
        }
        return 'avatar-grad-' + (Math.abs(hash) % 6 + 1);
    }

    // 根据匹配度返回对应的徽章颜色
    function getMatchBadgeClass(rate) {
        if (rate >= 90) return 'badge-primary';
        if (rate >= 70) return 'badge-info';
        if (rate >= 50) return 'badge-warning';
        return 'badge-default';
    }

    // 兼容旧数据：从 bio 文本中提取专业
    function extractMajor(bio) {
        if (!bio) return '';
        const parts = bio.split('，');
        if (parts.length > 0) {
            return parts[0].replace(/专业$/, '').trim();
        }
        return '';
    }

    // 优先用后端返回的 major 字段，缺失时回退到 bio 解析
    function getPartnerMajor(p) {
        return p.major || extractMajor(p.bio) || '未设置专业';
    }

    /* --- 收集当前筛选条件 --- */
    function collectFilterParams(page) {
        return {
            keyword: document.getElementById('searchInput').value.trim(),
            major: document.getElementById('majorFilter').value,
            tag: document.getElementById('tagFilter').value,
            page: page,
            page_size: PAGE_SIZE
        };
    }

    /* --- 初始化筛选下拉选项 --- */
    function initFilterOptions() {
        const majorFilter = document.getElementById('majorFilter');
        const tagFilter = document.getElementById('tagFilter');
        // 记录当前选中值，重建选项后恢复，避免选中状态丢失
        const currentMajor = majorFilter.value;
        const currentTag = tagFilter.value;

        majorFilter.innerHTML = '<option value="">全部专业</option>' +
            filterOptions.majors.map(function(m) {
                return '<option value="' + escapeHtml(m) + '">' + escapeHtml(m) + '</option>';
            }).join('');

        // 标签选项兼容字符串和 {value,label} 对象两种格式
        tagFilter.innerHTML = '<option value="">全部标签</option>' +
            filterOptions.tags.map(function(t) {
                const val = (typeof t === 'object') ? t.value : t;
                const label = (typeof t === 'object') ? t.label : t;
                return '<option value="' + escapeHtml(val) + '">' + escapeHtml(label) + '</option>';
            }).join('');

        if (currentMajor) majorFilter.value = currentMajor;
        if (currentTag) tagFilter.value = currentTag;
    }

    /* --- 加载推荐搭子（始终从第 1 页开始） --- */
    async function loadRecommendedPartners() {
        // 每次发起请求递增序号，过期响应会被丢弃，保证快速连击时只展示最新结果
        const seq = ++requestSeq;
        currentPage = 1;
        showLoading();

        try {
            const result = await API.partner.getRecommended(collectFilterParams(1));
            if (seq !== requestSeq) return;  // 已有更新的请求，丢弃过期响应
            if (result.success) {
                allPartners = result.partners || [];
                totalCount = result.total || 0;
                hasMore = !!result.has_more;
                if (result.majors) filterOptions.majors = result.majors;
                if (result.tags) filterOptions.tags = result.tags;
                initFilterOptions();
                renderPartners();
            } else {
                allPartners = [];
                totalCount = 0;
                hasMore = false;
                showEmpty();
                if (result.message) showToast(result.message, 'warning');
            }
        } catch (error) {
            if (seq !== requestSeq) return;
            console.error('加载推荐搭子失败:', error);
            allPartners = [];
            showEmpty();
            showToast('加载失败，请重试', 'error');
        }
    }

    /* --- 加载更多（追加下一页） --- */
    async function loadMorePartners() {
        if (isLoadingMore || !hasMore) return;
        isLoadingMore = true;
        const btn = document.getElementById('loadMoreBtn');
        const loading = document.getElementById('loadMoreLoading');
        if (btn) btn.style.display = 'none';
        if (loading) loading.style.display = 'block';

        try {
            const result = await API.partner.getRecommended(collectFilterParams(currentPage + 1));
            if (result.success) {
                allPartners = allPartners.concat(result.partners || []);
                currentPage += 1;
                hasMore = !!result.has_more;
                totalCount = result.total || totalCount;
                renderPartners();
            } else {
                showToast(result.message || '加载更多失败', 'error');
            }
        } catch (error) {
            console.error('加载更多失败:', error);
            showToast('加载更多失败，请重试', 'error');
        } finally {
            if (loading) loading.style.display = 'none';
            isLoadingMore = false;
            renderLoadMore();
        }
    }

    /* --- 搜索输入防抖 --- */
    function handleSearchInput() {
        clearTimeout(window._searchTimer);
        window._searchTimer = setTimeout(applyFilters, 300);
    }

    /* --- 应用筛选（等价于重新加载第 1 页） --- */
    function applyFilters() {
        loadRecommendedPartners();
    }

    /* --- 渲染搭子卡片列表 --- */
    function renderPartners() {
        const grid = document.getElementById('partnerGrid');
        hideLoading();

        if (allPartners.length === 0) {
            showEmpty();
            return;
        }

        document.getElementById('partnerSection').style.display = 'block';
        document.getElementById('emptyState').style.display = 'none';

        // 结果计数：总数 + 已加载数量提示
        const countText = hasMore
            ? '共 ' + totalCount + ' 位搭子 · 已加载 ' + allPartners.length
            : '共 ' + totalCount + ' 位搭子';
        document.getElementById('resultCount').textContent = countText;

        grid.innerHTML = allPartners.map(renderPartnerCard).join('');
        renderLoadMore();
    }

    /* --- 渲染单张搭子卡片 --- */
    function renderPartnerCard(p) {
        const rate = p.match_rate || 0;
        const gradClass = getAvatarGradClass(p.nickname);
        const badgeClass = getMatchBadgeClass(rate);
        const initial = (p.nickname || '?').charAt(0);
        const major = getPartnerMajor(p);
        const tagsHtml = (p.tags || []).filter(Boolean).map(function(t, i) {
            return '<span class="badge ' + tagColorClasses[i % tagColorClasses.length] + '">' +
                   escapeHtml(t) + '</span>';
        }).join('');
        // 真实图书馆画像标签（如"共同借阅N本""泡馆达人"），命中真实数据时展示
        const libraryTagsHtml = (p.library_tags || []).filter(Boolean).map(function(t) {
            return '<span class="badge badge-info" style="background:var(--color-primary-bg);color:var(--color-primary);border:1px solid var(--color-primary-soft);">' +
                   escapeHtml(t) + '</span>';
        }).join('');

        return '' +
            '<div class="card partner-card" onclick="showPartnerDetail(' + p.id + ')">' +
                '<div class="flex gap-md items-center">' +
                    '<div class="avatar-circle avatar-lg ' + gradClass + '">' + escapeHtml(initial) + '</div>' +
                    '<div class="flex-1">' +
                        '<div class="font-semibold text-lg">' + escapeHtml(p.nickname || '匿名用户') + '</div>' +
                        '<div class="text-sm text-muted">' + escapeHtml(major) + '</div>' +
                        '<div class="mt-sm">' +
                            '<span class="badge ' + badgeClass + '">匹配度 ' + rate + '%</span>' +
                        '</div>' +
                    '</div>' +
                '</div>' +
                '<div class="match-bar-wrap">' +
                    '<div class="flex items-center justify-between">' +
                        '<span class="text-xs text-muted">匹配度</span>' +
                        '<span class="text-xs font-semibold text-primary">' + rate + '%</span>' +
                    '</div>' +
                    '<div class="progress"><div class="progress-bar" style="width:' + rate + '%"></div></div>' +
                '</div>' +
                (tagsHtml ? '<div class="tags-row">' + tagsHtml + '</div>' : '') +
                (libraryTagsHtml ? '<div class="tags-row" style="margin-top:var(--space-xs);">' + libraryTagsHtml + '</div>' : '') +
                '<div class="card-footer" style="margin-top:auto;">' +
                    '<button class="btn btn-ghost btn-sm" onclick="event.stopPropagation(); showPartnerDetail(' + p.id + ')">查看详情</button>' +
                    '<button class="btn btn-primary btn-sm" onclick="event.stopPropagation(); sendInvitation(' + p.id + ')">邀请搭子</button>' +
                '</div>' +
            '</div>';
    }

    /* --- 渲染加载更多区域 --- */
    function renderLoadMore() {
        const wrap = document.getElementById('loadMoreWrap');
        if (!wrap) return;
        if (hasMore && allPartners.length > 0) {
            wrap.style.display = 'block';
            const btn = document.getElementById('loadMoreBtn');
            const loading = document.getElementById('loadMoreLoading');
            if (btn) btn.style.display = isLoadingMore ? 'none' : 'inline-flex';
            if (loading) loading.style.display = isLoadingMore ? 'block' : 'none';
        } else {
            wrap.style.display = 'none';
        }
    }

    /* --- 状态切换 --- */
    function showLoading() {
        document.getElementById('loadingState').style.display = 'block';
        document.getElementById('partnerSection').style.display = 'none';
        document.getElementById('emptyState').style.display = 'none';
    }

    function hideLoading() {
        document.getElementById('loadingState').style.display = 'none';
    }

    function showEmpty() {
        hideLoading();
        document.getElementById('partnerSection').style.display = 'none';
        document.getElementById('emptyState').style.display = 'block';
    }

    /* --- 重置筛选 --- */
    function resetFilters() {
        document.getElementById('searchInput').value = '';
        document.getElementById('majorFilter').value = '';
        document.getElementById('tagFilter').value = '';
        applyFilters();
    }

    /* --- 显示搭子详情 --- */
    function showPartnerDetail(partnerId) {
        const partner = allPartners.find(function(p) { return p.id === partnerId; });
        if (!partner) return;
        currentDetailPartner = partner;

        const rate = partner.match_rate || 0;
        const gradClass = getAvatarGradClass(partner.nickname);
        const initial = (partner.nickname || '?').charAt(0);
        const major = partner.major || extractMajor(partner.bio) || '未设置';
        const college = partner.college || '未设置';
        const goalLabel = partner.current_goal_label || '未设置';
        const tagsHtml = (partner.tags || []).filter(Boolean).map(function(t, i) {
            return '<span class="badge ' + tagColorClasses[i % tagColorClasses.length] + '">' +
                   escapeHtml(t) + '</span>';
        }).join('');
        // 真实图书馆画像匹配明细（命中真实数据时展示）
        const md = partner.match_detail;
        const matchDetailHtml = (md && md.has_data) ?
            '<div class="mt-md" style="background:var(--color-primary-bg);border:1px solid var(--color-primary-soft);border-radius:var(--radius-sm);padding:var(--space-md);">' +
                '<div class="text-sm font-semibold text-primary mb-sm">📚 真实学习行为匹配</div>' +
                '<div class="detail-row" style="padding:6px 0;">' +
                    '<span class="detail-key">共同借阅书籍</span>' +
                    '<span class="detail-val">' + (md.common_books || 0) + ' 本</span>' +
                '</div>' +
                '<div class="detail-row" style="padding:6px 0;">' +
                    '<span class="detail-key">借阅偏好相似</span>' +
                    '<span class="detail-val">' + Math.round((md.book_sim || 0) * 100) + '%</span>' +
                '</div>' +
                '<div class="detail-row" style="padding:6px 0;">' +
                    '<span class="detail-key">入馆时段契合</span>' +
                    '<span class="detail-val">' + Math.round((md.time_sim || 0) * 100) + '%</span>' +
                '</div>' +
                '<div class="detail-row" style="padding:6px 0;">' +
                    '<span class="detail-key">空间偏好相似</span>' +
                    '<span class="detail-val">' + Math.round((md.space_sim || 0) * 100) + '%</span>' +
                '</div>' +
            '</div>' : '';

        document.getElementById('partnerDetailBody').innerHTML = '' +
            '<div class="flex gap-lg items-center mb-lg">' +
                '<div class="avatar-circle avatar-xl ' + gradClass + '">' + escapeHtml(initial) + '</div>' +
                '<div>' +
                    '<div class="text-xl font-bold">' + escapeHtml(partner.nickname || '匿名用户') + '</div>' +
                    '<div class="text-sm text-muted mt-sm">' + escapeHtml(partner.bio || '暂无简介') + '</div>' +
                    '<div class="mt-sm"><span class="badge ' + getMatchBadgeClass(rate) + '">匹配度 ' + rate + '%</span></div>' +
                '</div>' +
            '</div>' +
            '<div class="progress mb-lg"><div class="progress-bar" style="width:' + rate + '%"></div></div>' +
            '<div class="detail-row">' +
                '<span class="detail-key">专业</span>' +
                '<span class="detail-val">' + escapeHtml(major) + '</span>' +
            '</div>' +
            '<div class="detail-row">' +
                '<span class="detail-key">学院</span>' +
                '<span class="detail-val">' + escapeHtml(college) + '</span>' +
            '</div>' +
            '<div class="detail-row">' +
                '<span class="detail-key">学习目标</span>' +
                '<span class="detail-val">' + escapeHtml(goalLabel) + '</span>' +
            '</div>' +
            '<div class="detail-row">' +
                '<span class="detail-key">匹配度</span>' +
                '<span class="detail-val">' + rate + '%</span>' +
            '</div>' +
            '<div class="detail-row">' +
                '<span class="detail-key">个人简介</span>' +
                '<span class="detail-val">' + escapeHtml(partner.bio || '暂无') + '</span>' +
            '</div>' +
            (tagsHtml ?
                '<div class="mt-md">' +
                    '<span class="text-sm text-muted">学习标签</span>' +
                    '<div class="detail-tags">' + tagsHtml + '</div>' +
                '</div>' : '') +
            matchDetailHtml;

        document.getElementById('detailInviteBtn').onclick = function() {
            sendInvitation(partnerId);
        };
        openModal('partnerDetailModal');
    }

    /* --- 发送搭子邀请 --- */
    async function sendInvitation(partnerId) {
        try {
            const result = await API.partner.connect(partnerId);
            if (result.success) {
                showToast('邀请已发送，等待对方确认', 'success');
                closeModal('partnerDetailModal');
                // 从列表中移除已邀请的搭子，并同步计数
                allPartners = allPartners.filter(function(p) { return p.id !== partnerId; });
                if (totalCount > 0) totalCount -= 1;
                if (allPartners.length === 0) {
                    // 当前页清空且仍有更多时，加载下一页补位；否则展示空状态
                    if (hasMore) {
                        loadMorePartners();
                    } else {
                        showEmpty();
                    }
                } else {
                    renderPartners();
                }
            } else {
                showToast(result.message || '邀请发送失败', 'error');
            }
        } catch (error) {
            console.error('发送邀请失败:', error);
            showToast('邀请发送失败，请重试', 'error');
        }
    }

    /* --- 页面初始化 --- */
    document.addEventListener('DOMContentLoaded', function() {
        loadRecommendedPartners();
    });

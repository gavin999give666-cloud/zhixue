let allResources = [];
let currentCategory = 'all';

const fileTypeMap = {
    pdf: { icon: '📕', cat: 'doc', label: 'PDF' },
    doc: { icon: '📘', cat: 'doc', label: 'Word' },
    docx: { icon: '📘', cat: 'doc', label: 'Word' },
    xls: { icon: '📗', cat: 'doc', label: 'Excel' },
    xlsx: { icon: '📗', cat: 'doc', label: 'Excel' },
    ppt: { icon: '📙', cat: 'doc', label: 'PPT' },
    pptx: { icon: '📙', cat: 'doc', label: 'PPT' },
    txt: { icon: '📄', cat: 'doc', label: '文本' },
    md: { icon: '📄', cat: 'doc', label: 'Markdown' },
    png: { icon: '🖼️', cat: 'image', label: '图片' },
    jpg: { icon: '🖼️', cat: 'image', label: '图片' },
    jpeg: { icon: '🖼️', cat: 'image', label: '图片' },
    gif: { icon: '🖼️', cat: 'image', label: '图片' },
    webp: { icon: '🖼️', cat: 'image', label: '图片' },
    svg: { icon: '🖼️', cat: 'image', label: '图片' },
    mp4: { icon: '🎬', cat: 'video', label: '视频' },
    avi: { icon: '🎬', cat: 'video', label: '视频' },
    mov: { icon: '🎬', cat: 'video', label: '视频' },
    mkv: { icon: '🎬', cat: 'video', label: '视频' },
    zip: { icon: '📦', cat: 'archive', label: '压缩包' },
    rar: { icon: '📦', cat: 'archive', label: '压缩包' },
    '7z': { icon: '📦', cat: 'archive', label: '压缩包' },
    tar: { icon: '📦', cat: 'archive', label: '压缩包' },
    gz: { icon: '📦', cat: 'archive', label: '压缩包' }
};

function getFileType(filename) {
    const ext = (filename.split('.').pop() || '').toLowerCase();
    return fileTypeMap[ext] || { icon: '📎', cat: 'other', label: ext ? ext.toUpperCase() : '文件' };
}

function formatFileSize(bytes) {
    if (bytes < 1024) return bytes + ' B';
    if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB';
    return (bytes / (1024 * 1024)).toFixed(2) + ' MB';
}

function isAuthError(msg) {
    if (!msg) return false;
    msg = String(msg);
    return /登录|未登|请先登|login|unauthorized|未授权/i.test(msg);
}

function renderNotLoggedIn() {
    document.getElementById('resourceContainer').innerHTML =
        '<div class="empty-state">' +
          '<div class="empty-icon">🔐</div>' +
          '<div class="empty-title">登录后浏览公开学习资源</div>' +
          '<div class="empty-desc">登录账号即可查看和下载大家分享的学习资料</div>' +
          '<div class="flex items-center gap-md" style="justify-content:center;flex-wrap:wrap;">' +
            '<a class="btn btn-primary" href="/login/">立即登录</a>' +
            '<a class="btn btn-secondary" href="/register/step1/">注册新账号</a>' +
          '</div>' +
        '</div>';
}

async function loadResources() {
    const container = document.getElementById('resourceContainer');

    // 未登录时直接展示登录引导
    if (!Auth.isLoggedIn()) {
        allResources = [];
        renderNotLoggedIn();
        return;
    }

    container.innerHTML = '<div class="loading">正在加载公开资源...</div>';
    try {
        const result = await API.file.getSharedList();
        if (result.success) {
            allResources = result.files || [];
            updateStats();
            renderResources();
        } else {
            if (isAuthError(result.message)) {
                Auth.clearUserInfo();
                renderNotLoggedIn();
            } else {
                container.innerHTML = '<div class="empty-state"><div class="empty-icon">⚠️</div><div class="empty-title">加载失败</div><div class="empty-desc">' + escapeHtml(result.message || '请刷新页面重试') + '</div><button class="btn btn-secondary" onclick="loadResources()">重新加载</button></div>';
            }
        }
    } catch (error) {
        container.innerHTML = '<div class="empty-state"><div class="empty-icon">⚠️</div><div class="empty-title">网络错误</div><div class="empty-desc">请检查网络连接后重试</div><button class="btn btn-secondary" onclick="loadResources()">重新加载</button></div>';
    }
}

function updateStats() {
    document.getElementById('totalResources').textContent = allResources.length;
    const contributors = new Set(allResources.map(f => f.uploader_nickname));
    document.getElementById('totalContributors').textContent = contributors.size;
}

function setCategory(cat, btn) {
    currentCategory = cat;
    document.querySelectorAll('.re-filter').forEach(function(b) { b.classList.remove('active'); });
    btn.classList.add('active');
    renderResources();
}

function renderResources() {
    const container = document.getElementById('resourceContainer');
    const searchTerm = document.getElementById('resourceSearch').value.toLowerCase().trim();

    const filtered = allResources.filter(function(f) {
        const ft = getFileType(f.filename);
        if (currentCategory !== 'all' && ft.cat !== currentCategory) return false;
        if (searchTerm && !f.filename.toLowerCase().includes(searchTerm)) return false;
        return true;
    });

    if (filtered.length === 0) {
        if (allResources.length === 0) {
            container.innerHTML = `
                <div class="empty-state">
                    <div class="empty-icon">🌐</div>
                    <div class="empty-title">还没有公开资源</div>
                    <div class="empty-desc">成为第一个贡献者，分享你的学习资料吧</div>
                    <a href="/resource-station/" class="btn btn-primary">前往资源站上传</a>
                </div>`;
        } else {
            container.innerHTML = `
                <div class="empty-state">
                    <div class="empty-icon">🔍</div>
                    <div class="empty-title">没有找到匹配的资源</div>
                    <div class="empty-desc">换个分类或关键词试试</div>
                </div>`;
        }
        return;
    }

    const cards = filtered.map(function(f) {
        const ft = getFileType(f.filename);
        const desc = f.description ? escapeHtml(f.description) : '暂无描述';
        return `
        <div class="re-card" onclick="downloadResource(${f.id})">
            <div class="re-card-banner ${ft.cat}">
                ${ft.icon}
                <span class="badge badge-default re-card-badge">${ft.label}</span>
            </div>
            <div class="re-card-body">
                <div class="re-card-title">${escapeHtml(f.filename)}</div>
                <div class="re-card-desc">${desc}</div>
                <div class="re-card-meta">
                    <div class="meta-uploader">
                        <div class="avatar-circle avatar-sm">${escapeHtml((f.uploader_nickname || '匿').charAt(0))}</div>
                        <span>${escapeHtml(f.uploader_nickname || '匿名用户')}</span>
                    </div>
                    <span>${formatTime(f.uploaded_at)}</span>
                </div>
            </div>
            <div class="re-card-footer">
                <span class="file-size">${formatFileSize(f.file_size)}</span>
                <button class="btn btn-primary btn-sm" onclick="event.stopPropagation(); downloadResource(${f.id})">⬇️ 下载</button>
            </div>
        </div>`;
    }).join('');

    container.innerHTML = '<div class="re-grid">' + cards + '</div>';
}

function downloadResource(fileId) {
    window.location.href = '/api/files/download/' + fileId + '/';
}

document.addEventListener('DOMContentLoaded', function() {
    loadResources();
});

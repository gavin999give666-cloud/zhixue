let allFiles = [];
let pendingDeleteId = null;
let selectedFile = null;
// 单个文件大小上限：50MB（与拖拽区提示及后端一致）
const MAX_FILE_SIZE = 50 * 1024 * 1024;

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
    return fileTypeMap[ext] || { icon: '📄', cat: 'other', label: ext ? ext.toUpperCase() : '文件' };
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
    document.getElementById('fileListContainer').innerHTML =
        '<div class="empty-state">' +
          '<div class="empty-icon">🔐</div>' +
          '<div class="empty-title">登录后管理你的学习资料</div>' +
          '<div class="empty-desc">登录账号即可上传、下载和管理学习文件</div>' +
          '<div class="flex items-center gap-md" style="justify-content:center;flex-wrap:wrap;">' +
            '<a class="btn btn-primary" href="/login/">立即登录</a>' +
            '<a class="btn btn-secondary" href="/register/step1/">注册新账号</a>' +
          '</div>' +
        '</div>';
}

async function loadFiles() {
    const container = document.getElementById('fileListContainer');

    // 未登录时直接展示登录引导
    if (!Auth.isLoggedIn()) {
        allFiles = [];
        renderNotLoggedIn();
        return;
    }

    container.innerHTML = '<div class="loading">正在加载文件列表...</div>';
    try {
        const result = await API.file.getList();
        if (result.success) {
            allFiles = result.files || [];
            renderFiles();
            updateStorage();
        } else {
            if (isAuthError(result.message)) {
                Auth.clearUserInfo();
                renderNotLoggedIn();
            } else {
                container.innerHTML = '<div class="empty-state"><div class="empty-icon">⚠️</div><div class="empty-title">加载失败</div><div class="empty-desc">' + escapeHtml(result.message || '请刷新页面重试') + '</div><button class="btn btn-secondary" onclick="loadFiles()">重新加载</button></div>';
            }
        }
    } catch (error) {
        container.innerHTML = '<div class="empty-state"><div class="empty-icon">⚠️</div><div class="empty-title">网络错误</div><div class="empty-desc">请检查网络连接后重试</div><button class="btn btn-secondary" onclick="loadFiles()">重新加载</button></div>';
    }
}

function renderFiles() {
    const container = document.getElementById('fileListContainer');
    const searchTerm = document.getElementById('fileSearch').value.toLowerCase().trim();
    const filtered = allFiles.filter(f => f.filename.toLowerCase().includes(searchTerm));
    document.getElementById('fileCountBadge').textContent = allFiles.length + ' 个文件';

    if (filtered.length === 0) {
        if (allFiles.length === 0) {
            container.innerHTML = `
                <div class="empty-state">
                    <div class="empty-icon">📁</div>
                    <div class="empty-title">还没有上传任何文件</div>
                    <div class="empty-desc">上传你的学习资料，随时随地查看和下载</div>
                    <button class="btn btn-primary" onclick="openUploadModal()"><span>+</span> 上传第一个文件</button>
                </div>`;
        } else {
            container.innerHTML = `
                <div class="empty-state">
                    <div class="empty-icon">🔍</div>
                    <div class="empty-title">没有找到匹配的文件</div>
                    <div class="empty-desc">试试其他关键词</div>
                </div>`;
        }
        return;
    }

    const rows = filtered.map(f => {
        const ft = getFileType(f.filename);
        const descHtml = f.description ? '<div class="file-desc">' + escapeHtml(f.description) + '</div>' : '';
        return `
        <tr>
            <td>
                <div class="file-name-cell">
                    <div class="file-icon-box ${ft.cat}">${ft.icon}</div>
                    <div>
                        <div class="file-name-text">${escapeHtml(f.filename)}</div>
                        ${descHtml}
                    </div>
                </div>
            </td>
            <td><span class="badge badge-default">${ft.label}</span></td>
            <td class="text-muted">${formatFileSize(f.file_size)}</td>
            <td class="text-muted">${formatTime(f.uploaded_at)}</td>
            <td>
                <div class="flex gap-sm" style="flex-wrap:wrap;">
                    <button class="btn btn-secondary btn-sm" onclick="downloadFile(${f.id})">⬇️ 下载</button>
                    <button class="btn ${f.is_public ? 'btn-success' : 'btn-secondary'} btn-sm" onclick="toggleFilePublic(${f.id})" title="切换公开状态">${f.is_public ? '🌐 公开' : '🔒 私有'}</button>
                    <button class="btn btn-ghost btn-sm" style="color:var(--color-danger);" onclick="requestDelete(${f.id})">🗑️ 删除</button>
                </div>
            </td>
        </tr>`;
    }).join('');

    container.innerHTML = `
        <table>
            <thead>
                <tr>
                    <th>文件名</th>
                    <th>类型</th>
                    <th>大小</th>
                    <th>上传时间</th>
                    <th>操作</th>
                </tr>
            </thead>
            <tbody>${rows}</tbody>
        </table>`;
}

function filterFiles() {
    renderFiles();
}

function updateStorage() {
    const total = allFiles.reduce((sum, f) => sum + f.file_size, 0);
    const max = 500 * 1024 * 1024;
    const percent = Math.min((total / max) * 100, 100);
    const fill = document.getElementById('storageFill');
    document.getElementById('storageUsed').textContent = formatFileSize(total);
    fill.style.width = percent + '%';
    fill.classList.remove('warn', 'danger');
    if (percent > 90) fill.classList.add('danger');
    else if (percent > 70) fill.classList.add('warn');
}

function downloadFile(fileId) {
    window.location.href = '/api/files/download/' + fileId + '/';
}

// 切换文件公开状态：公开 <-> 私有（后端 is_public 字段已支持，前端先实现 UI）
async function toggleFilePublic(fileId) {
    const file = allFiles.find(f => f.id === fileId);
    if (!file) return;
    const newState = !file.is_public;
    try {
        const result = await API.file.updatePublic(fileId, newState);
        if (result.success) {
            showToast(newState ? '文件已公开到资源广场' : '文件已设为私有', 'success');
            await loadFiles();
        } else {
            showToast(result.message || '操作失败', 'error');
        }
    } catch (error) {
        showToast('操作失败，请重试', 'error');
    }
}

function requestDelete(fileId) {
    const file = allFiles.find(f => f.id === fileId);
    if (!file) return;
    pendingDeleteId = fileId;
    document.getElementById('deleteFileName').textContent = file.filename;
    openModal('deleteModal');
}

async function confirmDelete() {
    if (pendingDeleteId === null) return;
    const btn = document.getElementById('confirmDeleteBtn');
    btn.disabled = true;
    btn.textContent = '删除中...';
    try {
        const result = await API.file.delete(pendingDeleteId);
        if (result.success) {
            showToast('文件已删除', 'success');
            closeModal('deleteModal');
            await loadFiles();
        } else {
            showToast(result.message || '删除失败', 'error');
        }
    } catch (error) {
        showToast('删除失败，请重试', 'error');
    } finally {
        btn.disabled = false;
        btn.textContent = '删除';
        pendingDeleteId = null;
    }
}

function openUploadModal() {
    resetUploadForm();
    openModal('uploadModal');
}

function handleFileSelect(event) {
    const file = event.target.files[0];
    if (!file) return;
    if (!isFileSizeValid(file)) return;
    selectedFile = file;
    showFilePreview(file);
}

// 50MB 客户端文件大小校验，超出直接拦截，避免无效上传
function isFileSizeValid(file) {
    if (file.size > MAX_FILE_SIZE) {
        showToast('文件大小超过 50MB 限制（当前 ' + formatFileSize(file.size) + '），请压缩或选择更小的文件', 'warning');
        document.getElementById('fileInput').value = '';
        return false;
    }
    return true;
}

// 同步显示“是否公开”开关当前状态文案
function updatePublicLabel() {
    const checked = document.getElementById('isPublicToggle').checked;
    document.getElementById('isPublicLabel').textContent = checked ? '公开：分享到资源广场' : '私有：仅自己可见';
}

function showFilePreview(file) {
    const ft = getFileType(file.name);
    const preview = document.getElementById('filePreview');
    preview.style.display = 'block';
    preview.innerHTML = `
        <div class="upload-file-preview">
            <div class="file-icon-box ${ft.cat}">${ft.icon}</div>
            <div class="preview-name">${escapeHtml(file.name)}</div>
            <div class="preview-size">${formatFileSize(file.size)}</div>
        </div>`;
    document.getElementById('uploadSubmitBtn').disabled = false;
}

const dropzone = document.getElementById('dropzone');
['dragenter', 'dragover'].forEach(function(evt) {
    dropzone.addEventListener(evt, function(e) { e.preventDefault(); dropzone.classList.add('dragover'); });
});
['dragleave', 'drop'].forEach(function(evt) {
    dropzone.addEventListener(evt, function(e) { e.preventDefault(); dropzone.classList.remove('dragover'); });
});
dropzone.addEventListener('drop', function(e) {
    const file = e.dataTransfer.files[0];
    if (file) {
        if (!isFileSizeValid(file)) return;
        selectedFile = file;
        showFilePreview(file);
    }
});

async function submitUpload() {
    if (!selectedFile) {
        showToast('请先选择文件', 'warning');
        return;
    }
    const btn = document.getElementById('uploadSubmitBtn');
    btn.disabled = true;
    btn.textContent = '上传中...';
    try {
        const formData = new FormData();
        formData.append('file', selectedFile);
        formData.append('description', document.getElementById('fileDescription').value.trim());
        formData.append('is_public', document.getElementById('isPublicToggle').checked ? 'true' : 'false');
        const result = await API.file.upload(formData);
        if (result.success) {
            showToast('文件上传成功', 'success');
            closeModal('uploadModal');
            await loadFiles();
        } else {
            showToast(result.message || '上传失败', 'error');
        }
    } catch (error) {
        showToast('上传失败，请重试', 'error');
    } finally {
        btn.disabled = false;
        btn.textContent = '上传';
    }
}

function resetUploadForm() {
    selectedFile = null;
    document.getElementById('fileInput').value = '';
    document.getElementById('fileDescription').value = '';
    document.getElementById('isPublicToggle').checked = false;
    updatePublicLabel();
    const preview = document.getElementById('filePreview');
    preview.style.display = 'none';
    preview.innerHTML = '';
    document.getElementById('uploadSubmitBtn').disabled = true;
}

document.getElementById('uploadModal').addEventListener('click', function(e) {
    if (e.target === this) closeModal('uploadModal');
});
document.getElementById('deleteModal').addEventListener('click', function(e) {
    if (e.target === this) closeModal('deleteModal');
});

document.addEventListener('DOMContentLoaded', function() {
    loadFiles();
});

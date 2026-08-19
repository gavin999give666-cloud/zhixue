/* === 全局工具函数 === */

        // Toast 通知
        function showToast(message, type = 'info') {
            const container = document.getElementById('toastContainer');
            const toast = document.createElement('div');
            toast.className = 'toast toast-' + type;
            const icons = { success: '✓', error: '✗', warning: '⚠', info: 'ℹ' };
            toast.innerHTML = '<span>' + (icons[type] || 'ℹ') + '</span><span>' + message + '</span>';
            container.appendChild(toast);
            setTimeout(function() {
                toast.classList.add('hide');
                setTimeout(function() { toast.remove(); }, 300);
            }, 3000);
        }

        // 模态框工具
        function openModal(modalId) {
            const modal = document.getElementById(modalId);
            if (modal) modal.style.display = 'flex';
        }

        function closeModal(modalId) {
            const modal = document.getElementById(modalId);
            if (modal) modal.style.display = 'none';
        }

        // 时间格式化
        function formatTime(timeStr) {
            if (!timeStr) return '';
            const date = new Date(timeStr);
            const now = new Date();
            const diff = (now - date) / 1000;
            if (diff < 60) return '刚刚';
            if (diff < 3600) return Math.floor(diff / 60) + '分钟前';
            if (diff < 86400) return Math.floor(diff / 3600) + '小时前';
            if (diff < 2592000) return Math.floor(diff / 86400) + '天前';
            return timeStr.substring(0, 10);
        }

        // HTML 转义
        function escapeHtml(text) {
            const div = document.createElement('div');
            div.textContent = text;
            return div.innerHTML;
        }

        /* === 访客模式 === */
        // 未登录时隐藏需登录的导航与功能，显示登录/注册引导；
        // 帮助类页面（使用指南/FAQ/反馈）内容公开，访客可正常浏览。
        function setupGuestMode() {
            const loggedIn = Auth.isLoggedIn();

            const personalSec = document.getElementById('navSecPersonal');
            const adminSec = document.getElementById('navSecAdmin');
            const notifWrapper = document.getElementById('notificationIcon') ?
                document.getElementById('notificationIcon').closest('.notification-wrapper') : null;
            const userEntry = document.getElementById('sidebarUserEntry');
            const guestActions = document.getElementById('guestActions');

            if (loggedIn) {
                if (personalSec) personalSec.style.display = '';
                if (adminSec) adminSec.style.display = '';
                if (notifWrapper) notifWrapper.style.display = '';
                if (userEntry) userEntry.style.display = '';
                if (guestActions) guestActions.style.display = 'none';
                return;
            }

            // 访客直接访问需登录的页面：整页引导登录（帮助类页面已声明 guest-ok，不在此列）
            const isGuestPage = document.body.classList.contains('guest-ok');
            if (!isGuestPage) {
                window.location.href = '/login/?next=' + encodeURIComponent(window.location.pathname + window.location.search);
                return;
            }

            // 访客：隐藏"个人""管理"分组与通知铃铛
            if (personalSec) personalSec.style.display = 'none';
            if (adminSec) adminSec.style.display = 'none';
            if (notifWrapper) notifWrapper.style.display = 'none';
            // 用户信息区替换为登录/注册引导
            if (userEntry) userEntry.style.display = 'none';
            if (guestActions) guestActions.style.display = 'block';

            // 拦截非帮助类导航：未登录点击时跳转登录页，登录后回跳目标页
            document.querySelectorAll('.sidebar-nav .nav-item').forEach(function(a) {
                const href = a.getAttribute('href') || '';
                if (href.indexOf('/help/') === 0) return; // 帮助类页面访客可访问
                a.addEventListener('click', function(e) {
                    e.preventDefault();
                    window.location.href = '/login/?next=' + encodeURIComponent(href);
                });
            });

            // 访客点击 Logo（跳仪表盘）同样引导登录
            const sidebarLogo = document.querySelector('.sidebar-logo');
            if (sidebarLogo) {
                const logoHref = sidebarLogo.getAttribute('href') || '/dashboard/';
                sidebarLogo.addEventListener('click', function(e) {
                    e.preventDefault();
                    window.location.href = '/login/?next=' + encodeURIComponent(logoHref);
                });
            }
        }

        /* === 通知系统 === */
        async function loadNotifCount() {
            // 访客无需加载通知
            if (!Auth.isLoggedIn()) return;
            try {
                const result = await API.notification.getList('all');
                if (result.success && result.notifications) {
                    let unread = 0;
                    for (const n of result.notifications) {
                        if (!n.is_read) unread++;
                    }
                    const dot = document.getElementById('notifDot');
                    const badge = document.getElementById('navChatBadge');
                    if (dot) dot.style.display = unread > 0 ? 'block' : 'none';
                    // 同时更新消息未读badge
                    if (badge) {
                        const chatResult = await API.chat.getRecentChats();
                        if (chatResult.success && chatResult.recent_chats) {
                            let chatUnread = 0;
                            for (const c of chatResult.recent_chats) {
                                chatUnread += (c.unread_count || 0);
                            }
                            if (chatUnread > 0) {
                                badge.textContent = chatUnread;
                                badge.style.display = 'inline-flex';
                            } else {
                                badge.style.display = 'none';
                            }
                        }
                    }
                }
            } catch (e) {
                console.error('加载通知数失败:', e);
            }
        }

        async function loadNotifications() {
            const body = document.getElementById('notifDropdownBody');
            if (!body) return;
            body.innerHTML = '<div class="loading">加载中</div>';
            try {
                const result = await API.notification.getList('all');
                if (!result.success || !result.notifications || result.notifications.length === 0) {
                    body.innerHTML = '<div class="empty-state" style="padding: var(--space-xl);"><div class="empty-icon">📭</div><div class="empty-title">暂无通知</div></div>';
                    return;
                }
                let html = '';
                for (const n of result.notifications.slice(0, 20)) {
                    const icon = n.icon || '🔔';
                    const time = formatTime(n.created_at);
                    const readClass = n.is_read ? '' : 'unread';
                    html += '<div class="notif-item ' + readClass + '" onclick="markNotifRead(' + n.id + ')">' +
                        '<div class="notif-icon">' + icon + '</div>' +
                        '<div class="notif-body">' +
                            '<div class="notif-title">' + escapeHtml(n.title) + '</div>' +
                            '<div class="notif-content">' + escapeHtml(n.content || '') + '</div>' +
                            '<div class="notif-time">' + time + '</div>' +
                        '</div>' +
                    '</div>';
                }
                body.innerHTML = html;
            } catch (e) {
                body.innerHTML = '<div class="empty-state" style="padding: var(--space-xl);"><div class="empty-desc">加载失败</div></div>';
            }
        }

        async function markNotifRead(notifId) {
            try {
                await API.notification.markRead(notifId);
                loadNotifications();
                loadNotifCount();
            } catch (e) {}
        }

        async function markAllNotifRead() {
            try {
                await API.notification.markRead(null);
                loadNotifications();
                loadNotifCount();
                showToast('全部已标记为已读', 'success');
            } catch (e) {
                showToast('操作失败', 'error');
            }
        }

        async function clearAllNotif() {
            if (!confirm('确定清空所有通知？')) return;
            try {
                await API.notification.clear();
                loadNotifications();
                loadNotifCount();
                showToast('已清空', 'success');
            } catch (e) {
                showToast('操作失败', 'error');
            }
        }

        /* === 侧边栏用户信息加载 === */
        async function loadSidebarUserInfo() {
            const nameEl = document.getElementById('sidebarUserName');
            const statusEl = document.getElementById('sidebarUserStatus');
            const avatarEl = document.getElementById('sidebarAvatar');

            // 本地无登录态：直接进入访客模式，不再请求服务器
            if (!Auth.isLoggedIn()) {
                setupGuestMode();
                return;
            }

            // 先从 localStorage 加载缓存
            const cached = Auth.getUserInfo();
            if (cached && cached.nickname) {
                if (nameEl) nameEl.textContent = cached.nickname;
                if (avatarEl && !cached.avatar) avatarEl.textContent = cached.nickname.charAt(0);
            }

            // 从服务器加载最新信息（权威校验：会话失效则降级访客模式）
            try {
                const result = await API.user.getInfo();
                if (result.success) {
                    const user = result.user;
                    if (nameEl) nameEl.textContent = user.nickname || '用户';
                    if (statusEl) statusEl.textContent = user.status || '在线';
                    if (avatarEl) {
                        if (user.avatar) {
                            avatarEl.innerHTML = '<img src="' + user.avatar + '" alt="头像">';
                        } else {
                            avatarEl.textContent = (user.nickname || 'U').charAt(0);
                        }
                    }
                    Auth.saveUserInfo(user);
                    // 管理看板入口只给管理员看，普通用户见不到这一项，
                    // 后端接口还有第二道校验，这里纯粹是导航体验问题
                    const adminSec = document.getElementById('navSecAdmin');
                    if (adminSec) {
                        adminSec.style.display = (user.role === 'admin') ? '' : 'none';
                    }
                } else {
                    // 会话已失效：清除本地登录态并切换访客模式
                    Auth.clearUserInfo();
                    setupGuestMode();
                }
            } catch (error) {
                console.error('加载用户信息失败:', error);
            }
        }

        /* === 侧边栏交互 === */
        document.addEventListener('DOMContentLoaded', function() {
            // 移动端侧边栏切换
            const sidebar = document.getElementById('sidebar');
            const toggle = document.getElementById('sidebarToggle');
            const overlay = document.getElementById('sidebarOverlay');

            if (toggle) {
                toggle.addEventListener('click', function() {
                    sidebar.classList.toggle('open');
                    if (overlay) overlay.classList.toggle('show');
                });
            }
            if (overlay) {
                overlay.addEventListener('click', function() {
                    sidebar.classList.remove('open');
                    overlay.classList.remove('show');
                });
            }

            // 点击侧边栏用户区域跳转设置
            const userEntry = document.getElementById('sidebarUserEntry');
            if (userEntry) {
                userEntry.addEventListener('click', function() {
                    window.location.href = '/settings/';
                });
            }

            // 通知图标 — 切换下拉面板
            const notifIcon = document.getElementById('notificationIcon');
            const notifDropdown = document.getElementById('notificationDropdown');
            if (notifIcon) {
                notifIcon.addEventListener('click', function(e) {
                    e.stopPropagation();
                    notifDropdown.classList.toggle('show');
                    if (notifDropdown.classList.contains('show')) {
                        loadNotifications();
                    }
                });
                document.addEventListener('click', function(e) {
                    if (!notifDropdown.contains(e.target) && !notifIcon.contains(e.target)) {
                        notifDropdown.classList.remove('show');
                    }
                });
            }

            // 初始化访客/登录模式
            setupGuestMode();

            // 加载未读通知数
            loadNotifCount();

            // 加载用户信息
            loadSidebarUserInfo();
        });

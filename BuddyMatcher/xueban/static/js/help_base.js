/* === 帮助页工具函数 === */
        function showToast(message, type) {
            type = type || 'info';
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

        function escapeHtml(text) {
            const div = document.createElement('div');
            div.textContent = text;
            return div.innerHTML;
        }

        /* === 顶部导航用户区：按登录态渲染 === */
        function renderHelpNavUser() {
            const actions = document.getElementById('helpNavActions');
            if (!actions) return;

            // 先从本地缓存判断，未登录直接显示登录/注册
            if (!Auth.isLoggedIn()) {
                actions.innerHTML =
                    '<a href="/login/" class="btn btn-ghost btn-sm">登录</a>' +
                    '<a href="/register/step1/" class="btn btn-primary btn-sm">免费注册</a>';
                return;
            }

            // 已登录：尝试从服务器拉最新信息，失败则回退本地缓存
            const cached = Auth.getUserInfo();
            const renderLoggedIn = function(user) {
                const initial = (user.nickname || 'U').charAt(0);
                const avatarHtml = user.avatar
                    ? '<img src="' + user.avatar + '" alt="头像">'
                    : escapeHtml(initial);
                actions.innerHTML =
                    '<a href="/dashboard/" class="help-user-chip">' +
                        '<div class="avatar avatar-sm">' + avatarHtml + '</div>' +
                        '<span class="chip-name">' + escapeHtml(user.nickname || '用户') + '</span>' +
                    '</a>';
            };

            if (cached && cached.nickname) {
                renderLoggedIn(cached);
            }
            API.user.getInfo().then(function(result) {
                if (result.success) {
                    Auth.saveUserInfo(result.user);
                    renderLoggedIn(result.user);
                } else {
                    Auth.clearUserInfo();
                    actions.innerHTML =
                        '<a href="/login/" class="btn btn-ghost btn-sm">登录</a>' +
                        '<a href="/register/step1/" class="btn btn-primary btn-sm">免费注册</a>';
                }
            }).catch(function() {
                /* 网络异常时保持缓存展示或登录按钮 */
            });
        }

        document.addEventListener('DOMContentLoaded', function() {
            renderHelpNavUser();
        });

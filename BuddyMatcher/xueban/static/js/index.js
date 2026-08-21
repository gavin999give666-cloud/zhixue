/* === 导航栏滚动效果 === */
        window.addEventListener('scroll', function() {
            const nav = document.getElementById('landingNav');
            if (window.scrollY > 20) {
                nav.classList.add('scrolled');
            } else {
                nav.classList.remove('scrolled');
            }
        });

        /* === 数字滚动动画 === */
        function animateNumber(el, target, duration) {
            const start = 0;
            const startTime = performance.now();
            function update(now) {
                const elapsed = now - startTime;
                const progress = Math.min(elapsed / duration, 1);
                const eased = 1 - Math.pow(1 - progress, 3);
                const current = Math.floor(start + (target - start) * eased);
                el.textContent = current >= 1000 ? (current / 1000).toFixed(1).replace('.0', '') + 'k+' : current + '+';
                if (progress < 1) {
                    requestAnimationFrame(update);
                } else {
                    el.textContent = target >= 1000 ? (target / 1000).toFixed(1).replace('.0', '') + 'k+' : target + '+';
                }
            }
            requestAnimationFrame(update);
        }

        /* === IntersectionObserver 触发数字动画 === */
        const statObserver = new IntersectionObserver(function(entries) {
            entries.forEach(function(entry) {
                if (entry.isIntersecting) {
                    const el = entry.target;
                    const target = parseInt(el.getAttribute('data-target'));
                    animateNumber(el, target, 2000);
                    statObserver.unobserve(el);
                }
            });
        }, { threshold: 0.5 });

        document.querySelectorAll('.stat-number').forEach(function(el) {
            statObserver.observe(el);
        });

        /* === 检查登录状态 === */
        async function checkLoginStatus() {
            try {
                const result = await API.user.getInfo();
                if (result.success) {
                    const user = result.user;
                    const navActions = document.getElementById('navActions');
                    const initial = (user.nickname || 'U').charAt(0);
                    const avatarHtml = user.avatar
                        ? '<img src="' + user.avatar + '" alt="头像">'
                        : initial;
                    navActions.innerHTML =
                        '<a href="/dashboard/" class="nav-user-chip">' +
                            '<div class="avatar">' + avatarHtml + '</div>' +
                            '<span class="chip-name">' + escapeHtml(user.nickname || '用户') + '</span>' +
                        '</a>';
                }
            } catch (error) {
                /* 未登录，保持默认登录/注册按钮 */
            }
        }

        function escapeHtml(text) {
            const div = document.createElement('div');
            div.textContent = text;
            return div.innerHTML;
        }

        /* === 平滑滚动 === */
        document.querySelectorAll('a[href^="#"]').forEach(function(anchor) {
            anchor.addEventListener('click', function(e) {
                const href = this.getAttribute('href');
                if (href === '#') return;
                const target = document.querySelector(href);
                if (target) {
                    e.preventDefault();
                    const offset = 70;
                    const top = target.getBoundingClientRect().top + window.pageYOffset - offset;
                    window.scrollTo({ top: top, behavior: 'smooth' });
                }
            });
        });

        /* === 初始化 === */
        document.addEventListener('DOMContentLoaded', function() {
            checkLoginStatus();
        });

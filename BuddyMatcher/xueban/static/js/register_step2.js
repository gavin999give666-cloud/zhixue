/* ===== Toast 通知 ===== */
        function showToast(message, type) {
            type = type || 'info';
            var container = document.querySelector('.toast-container');
            if (!container) {
                container = document.createElement('div');
                container.className = 'toast-container';
                document.body.appendChild(container);
            }
            var toast = document.createElement('div');
            toast.className = 'toast toast-' + type;
            var icons = { success: '✓', error: '✕', warning: '⚠', info: 'ℹ' };
            toast.innerHTML = '<span style="font-weight:700;">' + (icons[type] || icons.info) + '</span><span>' + message + '</span>';
            container.appendChild(toast);
            setTimeout(function() {
                toast.classList.add('hide');
                setTimeout(function() { toast.remove(); }, 300);
            }, 3000);
        }

        /* ===== 协议弹窗 ===== */
        function showAgreement() {
            showToast('挚学用户协议：请提供真实信息，遵守平台规则，文明交流', 'info');
        }
        function showPrivacy() {
            showToast('隐私政策：我们严格保护您的个人信息，不会泄露给第三方', 'info');
        }

        /* ===== 错误处理 ===== */
        function showError(field, msg) {
            var el = document.getElementById(field + 'Error');
            el.textContent = msg;
            el.style.display = 'block';
        }
        function clearErrors() {
            ['nicknameError', 'passwordError', 'confirmPasswordError', 'majorError', 'gradeError'].forEach(function(id) {
                document.getElementById(id).style.display = 'none';
            });
        }

        /* ===== 密码显示/隐藏切换 ===== */
        function togglePassword() {
            var input = document.getElementById('password');
            var btn = document.getElementById('togglePwd');
            if (input.type === 'password') {
                input.type = 'text';
                btn.textContent = '🙈';
            } else {
                input.type = 'password';
                btn.textContent = '👁️';
            }
        }
        function toggleConfirmPassword() {
            var input = document.getElementById('confirmPassword');
            var btn = document.getElementById('togglePwd2');
            if (input.type === 'password') {
                input.type = 'text';
                btn.textContent = '🙈';
            } else {
                input.type = 'password';
                btn.textContent = '👁️';
            }
        }

        /* ===== 密码强度检测 ===== */
        function checkStrength(pwd) {
            var score = 0;
            if (pwd.length >= 6) score++;
            if (pwd.length >= 10) score++;
            if (/[a-z]/.test(pwd) && /[A-Z]/.test(pwd)) score++;
            if (/\d/.test(pwd)) score++;
            if (/[^A-Za-z0-9]/.test(pwd)) score++;
            if (score <= 2) return { level: 'weak', text: '弱' };
            if (score <= 3) return { level: 'medium', text: '中' };
            return { level: 'strong', text: '强' };
        }

        document.getElementById('password').addEventListener('input', function() {
            var pwd = this.value;
            var meter = document.getElementById('strengthMeter');
            if (!pwd) {
                meter.style.display = 'none';
                return;
            }
            meter.style.display = 'flex';
            var result = checkStrength(pwd);
            var bars = ['bar1', 'bar2', 'bar3'];
            var activeCount = result.level === 'weak' ? 1 : (result.level === 'medium' ? 2 : 3);
            bars.forEach(function(id, i) {
                var bar = document.getElementById(id);
                bar.className = 'strength-bar';
                if (i < activeCount) {
                    bar.classList.add('active', result.level);
                }
            });
            var textEl = document.getElementById('strengthText');
            textEl.className = 'strength-text ' + result.level;
            textEl.textContent = result.text;
        });

        /* ===== 上一步 ===== */
        function goBack() {
            saveCurrentData();
            window.location.href = '/register/step1/';
        }

        /* ===== 保存当前步骤数据 ===== */
        function saveCurrentData() {
            var data = {
                nickname: document.getElementById('nickname').value.trim(),
                password: document.getElementById('password').value,
                confirmPassword: document.getElementById('confirmPassword').value,
                major: document.getElementById('major').value,
                grade: document.getElementById('grade').value
            };
            sessionStorage.setItem('register_step2', JSON.stringify(data));
        }

        /* ===== 下一步 ===== */
        function nextStep() {
            clearErrors();
            var nickname = document.getElementById('nickname').value.trim();
            var password = document.getElementById('password').value;
            var confirmPassword = document.getElementById('confirmPassword').value;
            var major = document.getElementById('major').value;
            var grade = document.getElementById('grade').value;
            var hasError = false;

            if (!nickname) {
                showError('nickname', '请输入昵称');
                hasError = true;
            }
            if (!password) {
                showError('password', '请输入密码');
                hasError = true;
            } else if (!Auth.isValidPassword(password)) {
                showError('password', '密码至少6位');
                hasError = true;
            }
            if (!confirmPassword) {
                showError('confirmPassword', '请再次输入密码');
                hasError = true;
            } else if (password !== confirmPassword) {
                showError('confirmPassword', '两次输入的密码不一致');
                hasError = true;
            }
            if (!major) {
                showError('major', '请选择专业');
                hasError = true;
            }
            if (!grade) {
                showError('grade', '请选择年级');
                hasError = true;
            }
            if (hasError) return;

            // 保存步骤2数据
            saveCurrentData();

            // 跳转到步骤3
            window.location.href = '/register/step3/';
        }

        /* ===== 恢复已保存的数据 ===== */
        var savedData = sessionStorage.getItem('register_step2');
        if (savedData) {
            try {
                var data = JSON.parse(savedData);
                if (data.nickname) document.getElementById('nickname').value = data.nickname;
                if (data.password) {
                    document.getElementById('password').value = data.password;
                    document.getElementById('password').dispatchEvent(new Event('input'));
                }
                if (data.confirmPassword) document.getElementById('confirmPassword').value = data.confirmPassword;
                if (data.major) document.getElementById('major').value = data.major;
                if (data.grade) document.getElementById('grade').value = data.grade;
            } catch (e) {}
        }

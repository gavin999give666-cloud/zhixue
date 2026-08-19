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
            document.getElementById('phoneError').style.display = 'none';
            document.getElementById('codeError').style.display = 'none';
        }

        /* ===== 获取验证码 + 60秒倒计时 ===== */
        var countdown = 0;
        var countdownTimer = null;

        function sendCode() {
            clearErrors();
            var phone = document.getElementById('phone').value.trim();
            if (!phone) {
                showError('phone', '请输入手机号');
                return;
            }
            if (!Auth.isValidPhone(phone)) {
                showError('phone', '请输入正确的11位手机号');
                return;
            }

            // 模拟发送验证码
            showToast('验证码已发送至 ' + phone, 'success');

            var btn = document.getElementById('codeBtn');
            btn.disabled = true;
            countdown = 60;
            btn.textContent = countdown + 's 后重发';

            countdownTimer = setInterval(function() {
                countdown--;
                if (countdown <= 0) {
                    clearInterval(countdownTimer);
                    btn.disabled = false;
                    btn.textContent = '获取验证码';
                } else {
                    btn.textContent = countdown + 's 后重发';
                }
            }, 1000);
        }

        /* ===== 下一步 ===== */
        function nextStep() {
            clearErrors();
            var phone = document.getElementById('phone').value.trim();
            var code = document.getElementById('code').value.trim();
            var hasError = false;

            if (!phone) {
                showError('phone', '请输入手机号');
                hasError = true;
            } else if (!Auth.isValidPhone(phone)) {
                showError('phone', '请输入正确的11位手机号');
                hasError = true;
            }
            if (!code) {
                showError('code', '请输入验证码');
                hasError = true;
            } else if (code.length < 4 || !/^\d{4,6}$/.test(code)) {
                showError('code', '验证码为4-6位数字');
                hasError = true;
            }
            if (hasError) return;

            // 保存步骤1数据到 sessionStorage
            var step1Data = {
                phone: phone,
                code: code
            };
            sessionStorage.setItem('register_step1', JSON.stringify(step1Data));

            // 跳转到步骤2
            window.location.href = '/register/step2/';
        }

        /* ===== 恢复已保存的数据 ===== */
        var savedData = sessionStorage.getItem('register_step1');
        if (savedData) {
            try {
                var data = JSON.parse(savedData);
                if (data.phone) document.getElementById('phone').value = data.phone;
            } catch (e) {}
        }

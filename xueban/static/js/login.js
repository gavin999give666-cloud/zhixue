/* ===== Toast 通知（页面内定义，不依赖 base.html） ===== */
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

        /* ===== 忘记密码：两步自助重置 ===== */
        var resetPhoneVerified = null; // 已通过验证的手机号，第二步提交时带上
        var resendTimer = null;

        function forgotPassword() {
            document.getElementById('resetOverlay').classList.add('show');
        }

        function closeResetModal() {
            document.getElementById('resetOverlay').classList.remove('show');
            // 关窗即复位，下次进来从头开始
            backToStep1();
            document.getElementById('resetPhone').value = '';
            document.getElementById('resetCode').value = '';
            document.getElementById('resetNewPwd').value = '';
            document.getElementById('resetConfirmPwd').value = '';
            document.getElementById('demoCodeTip').classList.remove('show');
            resetPhoneVerified = null;
            stopResendCountdown();
        }

        function backToStep1() {
            document.getElementById('resetStep1').style.display = '';
            document.getElementById('resetStep2').style.display = 'none';
            document.getElementById('resetStep1Chip').classList.add('on');
            document.getElementById('resetStep2Chip').classList.remove('on');
        }

        async function sendResetCode() {
            var phone = document.getElementById('resetPhone').value.trim();
            if (phone.length !== 11 || !/^\d{11}$/.test(phone)) {
                showToast('请先输入正确的11位手机号', 'warning');
                return;
            }
            var btn = document.getElementById('sendCodeBtn');
            btn.disabled = true;
            btn.textContent = '发送中...';
            try {
                var result = await API.user.sendResetCode(phone);
                if (result.success) {
                    showToast(result.message || '验证码已发送', 'success');
                    // 演示环境后端把验证码带回来，直接展示省得测试时翻日志
                    if (result.demo_code) {
                        document.getElementById('demoCodeText').textContent = result.demo_code;
                        document.getElementById('demoCodeTip').classList.add('show');
                    }
                    startResendCountdown(60);
                } else {
                    showToast(result.message || '验证码发送失败', 'error');
                    btn.disabled = false;
                    btn.textContent = '重新获取';
                }
            } catch (err) {
                showToast('网络错误，请稍后重试', 'error');
                btn.disabled = false;
                btn.textContent = '重新获取';
            }
        }

        function startResendCountdown(seconds) {
            var btn = document.getElementById('sendCodeBtn');
            stopResendCountdown();
            var left = seconds;
            btn.disabled = true;
            btn.textContent = left + 's 后重发';
            resendTimer = setInterval(function() {
                left--;
                if (left <= 0) {
                    stopResendCountdown();
                    btn.textContent = '重新获取';
                } else {
                    btn.textContent = left + 's 后重发';
                }
            }, 1000);
        }

        function stopResendCountdown() {
            if (resendTimer) {
                clearInterval(resendTimer);
                resendTimer = null;
            }
        }

        async function verifyResetCode() {
            var phone = document.getElementById('resetPhone').value.trim();
            var code = document.getElementById('resetCode').value.trim();
            if (!/^\d{11}$/.test(phone)) {
                showToast('请先输入正确的11位手机号', 'warning');
                return;
            }
            if (!/^\d{6}$/.test(code)) {
                showToast('请输入6位数字验证码', 'warning');
                return;
            }
            // 验证码真实性由第二步提交时后端一并校验，这里只挡格式
            resetPhoneVerified = phone;
            document.getElementById('resetStep1').style.display = 'none';
            document.getElementById('resetStep2').style.display = '';
            document.getElementById('resetStep1Chip').classList.remove('on');
            document.getElementById('resetStep2Chip').classList.add('on');
            document.getElementById('resetNewPwd').focus();
        }

        async function submitNewPassword() {
            var phone = resetPhoneVerified || document.getElementById('resetPhone').value.trim();
            var code = document.getElementById('resetCode').value.trim();
            var newPwd = document.getElementById('resetNewPwd').value;
            var confirmPwd = document.getElementById('resetConfirmPwd').value;

            if (!newPwd || newPwd.length < 6) {
                showToast('新密码至少 6 位', 'warning');
                return;
            }
            if (newPwd !== confirmPwd) {
                showToast('两次输入的密码不一致', 'warning');
                return;
            }
            var btn = document.getElementById('resetPwdBtn');
            btn.disabled = true;
            btn.textContent = '提交中...';
            try {
                var result = await API.user.resetPassword(phone, code, newPwd, confirmPwd);
                if (result.success) {
                    showToast('密码已重置，请用新密码登录', 'success');
                    setTimeout(function() {
                        closeResetModal();
                        // 顺手把手机号填进登录框，用户少敲一次
                        document.getElementById('phone').value = phone;
                        document.getElementById('password').focus();
                    }, 900);
                } else {
                    showToast(result.message || '重置失败，请稍后重试', 'error');
                    // 验证码不对就退回第一步重拿
                    if (result.message && result.message.indexOf('验证码') > -1) {
                        backToStep1();
                    }
                }
            } catch (err) {
                showToast('网络错误，请稍后重试', 'error');
            } finally {
                btn.disabled = false;
                btn.textContent = '重置密码';
            }
        }

        /* ===== 表单错误处理 ===== */
        function showError(field, msg) {
            var el = document.getElementById(field + 'Error');
            el.textContent = msg;
            el.style.display = 'block';
        }
        function clearErrors() {
            document.getElementById('phoneError').style.display = 'none';
            document.getElementById('passwordError').style.display = 'none';
            document.getElementById('errorBanner').classList.remove('show');
        }

        /* ===== 登录提交 ===== */
        document.getElementById('loginForm').addEventListener('submit', async function(e) {
            e.preventDefault();
            clearErrors();

            var phone = document.getElementById('phone').value.trim();
            var password = document.getElementById('password').value;
            var hasError = false;

            if (!phone) {
                showError('phone', '请输入手机号');
                hasError = true;
            } else if (!Auth.isValidPhone(phone)) {
                showError('phone', '请输入正确的11位手机号');
                hasError = true;
            }
            if (!password) {
                showError('password', '请输入密码');
                hasError = true;
            } else if (!Auth.isValidPassword(password)) {
                showError('password', '密码至少6位');
                hasError = true;
            }
            if (hasError) return;

            // 加载状态
            var btn = document.getElementById('loginBtn');
            var btnText = document.getElementById('btnText');
            btn.disabled = true;
            btnText.innerHTML = '<span class="btn-spinner"></span> 登录中...';

            try {
                var result = await Auth.login(phone, password);
                if (result.success) {
                    // 记住手机号
                    var remember = document.getElementById('remember').checked;
                    if (remember) {
                        localStorage.setItem('rememberedPhone', phone);
                    } else {
                        localStorage.removeItem('rememberedPhone');
                    }
                    showToast('登录成功，正在跳转...', 'success');
                    setTimeout(function() {
                        // 支持 next 参数回跳：访客点击需登录功能后登录，返回原目标页
                        var params = new URLSearchParams(window.location.search);
                        var next = params.get('next');
                        if (next && next.indexOf('/') === 0 && next.indexOf('//') !== 0) {
                            window.location.href = next;
                        } else {
                            window.location.href = '/dashboard/';
                        }
                    }, 800);
                } else {
                    var banner = document.getElementById('errorBanner');
                    banner.textContent = result.message || '登录失败，请检查手机号和密码';
                    banner.classList.add('show');
                    btn.disabled = false;
                    btnText.textContent = '登 录';
                }
            } catch (err) {
                showToast('网络错误，请稍后重试', 'error');
                btn.disabled = false;
                btnText.textContent = '登 录';
            }
        });

        /* ===== 恢复记住的手机号 ===== */
        var rememberedPhone = localStorage.getItem('rememberedPhone');
        if (rememberedPhone) {
            document.getElementById('phone').value = rememberedPhone;
        }

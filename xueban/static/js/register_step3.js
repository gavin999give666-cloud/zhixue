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
            if (el) {
                el.textContent = msg;
                el.style.display = 'block';
            }
        }
        function clearErrors() {
            ['tagsError', 'agreementError'].forEach(function(id) {
                var el = document.getElementById(id);
                if (el) el.style.display = 'none';
            });
        }

        /* ===== 字数统计 ===== */
        function updateCharCount() {
            var count = document.getElementById('goal').value.length;
            document.getElementById('charCount').textContent = count;
        }

        /* ===== 学习标签多选 ===== */
        var selectedTags = [];

        function updateSelectedCount() {
            document.getElementById('selectedCount').textContent = '已选择 ' + selectedTags.length + ' 个标签';
        }

        document.querySelectorAll('.tag-chip').forEach(function(chip) {
            chip.addEventListener('click', function() {
                var value = this.dataset.value;
                var idx = selectedTags.indexOf(value);
                if (idx > -1) {
                    selectedTags.splice(idx, 1);
                    this.classList.remove('selected');
                } else {
                    selectedTags.push(value);
                    this.classList.add('selected');
                }
                updateSelectedCount();
            });
        });

        /* ===== 每日学习时长滑块 ===== */
        function updateSliderValue() {
            var slider = document.getElementById('studyTime');
            var val = parseInt(slider.value);
            var text = val >= 10 ? '10 小时+' : val + ' 小时';
            document.getElementById('studyTimeValue').textContent = text;
        }

        /* ===== 上一步 ===== */
        function goBack() {
            saveCurrentData();
            window.location.href = '/register/step2/';
        }

        /* ===== 保存当前步骤数据 ===== */
        function saveCurrentData() {
            var data = {
                studyTags: selectedTags,
                studyGoal: document.getElementById('goal').value.trim(),
                dailyStudyTime: document.getElementById('studyTime').value
            };
            sessionStorage.setItem('register_step3', JSON.stringify(data));
        }

        /* ===== 完成注册 ===== */
        async function submitRegistration() {
            clearErrors();

            // 检查协议
            var agreement = document.getElementById('agreement').checked;
            if (!agreement) {
                showError('agreement', '请先同意用户协议和隐私政策');
                return;
            }

            // 检查标签
            if (selectedTags.length === 0) {
                showError('tags', '请至少选择 1 个学习标签');
                return;
            }

            // 收集所有步骤数据
            var step1Data = {};
            var step2Data = {};
            try { step1Data = JSON.parse(sessionStorage.getItem('register_step1') || '{}'); } catch(e) {}
            try { step2Data = JSON.parse(sessionStorage.getItem('register_step2') || '{}'); } catch(e) {}

            var registrationData = Object.assign({}, step1Data, step2Data, {
                studyTags: selectedTags,
                studyGoal: document.getElementById('goal').value.trim(),
                dailyStudyTime: document.getElementById('studyTime').value
            });

            // 加载状态
            var btn = document.getElementById('submitBtn');
            var btnText = document.getElementById('submitText');
            btn.disabled = true;
            btnText.innerHTML = '<span class="btn-spinner"></span> 注册中...';

            try {
                var result = await Auth.register(registrationData);
                if (result.success) {
                    showToast('注册成功！即将跳转到登录页', 'success');
                    // 清除 sessionStorage
                    sessionStorage.removeItem('register_step1');
                    sessionStorage.removeItem('register_step2');
                    sessionStorage.removeItem('register_step3');
                    setTimeout(function() {
                        window.location.href = '/login/';
                    }, 1500);
                } else {
                    showToast(result.message || '注册失败，请重试', 'error');
                    btn.disabled = false;
                    btnText.textContent = '完成注册';
                }
            } catch (err) {
                showToast('网络错误，请稍后重试', 'error');
                btn.disabled = false;
                btnText.textContent = '完成注册';
            }
        }

        /* ===== 恢复已保存的数据 ===== */
        var savedData = sessionStorage.getItem('register_step3');
        if (savedData) {
            try {
                var data = JSON.parse(savedData);
                // 恢复标签
                if (data.studyTags && data.studyTags.length > 0) {
                    selectedTags = data.studyTags;
                    data.studyTags.forEach(function(tag) {
                        var chip = document.querySelector('.tag-chip[data-value="' + tag + '"]');
                        if (chip) chip.classList.add('selected');
                    });
                    updateSelectedCount();
                }
                // 恢复目标
                if (data.studyGoal) {
                    document.getElementById('goal').value = data.studyGoal;
                    updateCharCount();
                }
                // 恢复时长
                if (data.dailyStudyTime) {
                    document.getElementById('studyTime').value = data.dailyStudyTime;
                    updateSliderValue();
                }
            } catch (e) {}
        }

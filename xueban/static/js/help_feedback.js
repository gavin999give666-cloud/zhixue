let selectedType = '功能建议';

function selectType(el) {
    document.querySelectorAll('.fb-type').forEach(function(t) { t.classList.remove('active'); });
    el.classList.add('active');
    selectedType = el.getAttribute('data-type');
}

function updateCharCount() {
    const count = document.getElementById('feedbackContent').value.length;
    document.getElementById('charCount').textContent = count;
}

async function submitFeedback() {
    // 反馈需要登录后提交：访客点击提交时引导登录（登录后回跳本页）
    if (!Auth.isLoggedIn()) {
        showToast('请先登录后再提交反馈', 'warning');
        setTimeout(function() {
            window.location.href = '/login/?next=' + encodeURIComponent('/help/feedback/');
        }, 800);
        return;
    }

    const content = document.getElementById('feedbackContent').value.trim();
    const contact = document.getElementById('feedbackContact').value.trim();

    if (!content) {
        showToast('请填写反馈内容', 'warning');
        document.getElementById('feedbackContent').focus();
        return;
    }
    if (content.length < 10) {
        showToast('反馈内容请至少填写 10 个字', 'warning');
        return;
    }

    const btn = document.getElementById('submitBtn');
    btn.disabled = true;
    btn.textContent = '提交中...';

    try {
        const result = await API.feedback.submit({
            type: selectedType,
            content: content,
            contact: contact
        });
        if (result.success) {
            document.getElementById('feedbackFormArea').style.display = 'none';
            document.getElementById('feedbackSuccess').style.display = 'block';
            showToast('反馈提交成功', 'success');
        } else {
            showToast(result.message || '提交失败，请重试', 'error');
        }
    } catch (error) {
        showToast('网络错误，请稍后重试', 'error');
    } finally {
        btn.disabled = false;
        btn.textContent = '提交反馈';
    }
}

function resetForm() {
    document.getElementById('feedbackContent').value = '';
    document.getElementById('feedbackContact').value = '';
    updateCharCount();
    selectedType = '功能建议';
    document.querySelectorAll('.fb-type').forEach(function(t) { t.classList.remove('active'); });
    document.querySelector('.fb-type[data-type="功能建议"]').classList.add('active');
    document.getElementById('feedbackFormArea').style.display = 'block';
    document.getElementById('feedbackSuccess').style.display = 'none';
}

document.addEventListener('DOMContentLoaded', function() {});

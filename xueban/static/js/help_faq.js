let currentCat = 'all';

const catMeta = {
    account: { icon: '🔐', label: '账号相关' },
    partner: { icon: '🤝', label: '搭子相关' },
    group: { icon: '👥', label: '小组相关' },
    resource: { icon: '📚', label: '资源相关' },
    other: { icon: '📎', label: '其他问题' }
};

const faqData = [
    {
        cat: 'account',
        q: '为什么无法登录系统？',
        a: '<p>请检查以下几点：</p><p>1. 确认手机号和密码输入正确</p><p>2. 检查网络连接是否正常</p><p>3. 如果忘记密码，点击"忘记密码"进行重置</p><p>4. 若仍无法登录，请联系客服协助处理</p>'
    },
    {
        cat: 'account',
        q: '如何修改密码？',
        a: '<p>登录后进入"设置"页面，找到"修改密码"选项，输入旧密码和新密码即可完成修改。新密码需至少 6 位字符。</p>'
    },
    {
        cat: 'account',
        q: '如何修改个人资料？',
        a: '<p>进入"设置"页面，可以修改昵称、头像、学习状态、学院专业等信息。修改后点击保存即可生效。</p>'
    },
    {
        cat: 'partner',
        q: '学习伙伴匹配是如何计算的？',
        a: '<p>系统综合考虑以下因素进行智能匹配：</p><p>• 专业和课程相似度</p><p>• 学习目标和计划</p><p>• 学习时间和节奏偏好</p><p>• 过往学习记录和习惯</p><p>匹配度越高，表示两位用户的学习需求越契合。</p>'
    },
    {
        cat: 'partner',
        q: '如何取消搭子邀请？',
        a: '<p>在"学习搭子"页面找到待确认的邀请，点击取消按钮即可撤回邀请。一旦对方接受邀请，需要双方协商解除关系。</p>'
    },
    {
        cat: 'partner',
        q: '搭子关系可以解除吗？',
        a: '<p>可以。在"学习搭子"页面找到对应的搭子，点击"解除关系"即可。解除后双方将不再互为搭子，但历史聊天记录会保留。</p>'
    },
    {
        cat: 'group',
        q: '如何创建学习小组？',
        a: '<p>在"学习小组"页面点击"创建小组"，填写小组名称、简介和目标，然后邀请好友加入即可。小组人数上限为 10 人。</p>'
    },
    {
        cat: 'group',
        q: '如何加入已有小组？',
        a: '<p>方式一：向小组长索取邀请码，在"学习小组"页面输入邀请码加入。方式二：浏览公开小组列表，申请加入感兴趣的小组，等待组长审核。</p>'
    },
    {
        cat: 'group',
        q: '小组人数有上限吗？',
        a: '<p>每个小组人数上限为 10 人。如果需要更多成员，建议创建多个小组或联系管理员申请扩容。</p>'
    },
    {
        cat: 'resource',
        q: '资源下载失败怎么办？',
        a: '<p>请尝试以下方法：</p><p>1. 检查网络连接</p><p>2. 刷新页面重新尝试</p><p>3. 若仍失败，可能是资源文件问题，请联系管理员</p>'
    },
    {
        cat: 'resource',
        q: '如何将文件分享到资源广场？',
        a: '<p>在"资源站"页面，上传文件时开启"是否公开到资源广场"开关，或上传后在文件列表点击"公开"按钮即可将文件分享到资源广场，供其他同学查看和下载。点击"私有"按钮可随时撤下分享。</p>'
    },
    {
        cat: 'resource',
        q: '个人存储空间有多大？',
        a: '<p>每位用户的个人存储空间为 500MB，仅统计私有文件。将文件设为公开分享到资源广场后不占用个人空间额度。</p>'
    },
    {
        cat: 'resource',
        q: '上传的文件支持哪些格式？',
        a: '<p>支持文档（PDF、Word、Excel、PPT、TXT、Markdown）、图片（PNG、JPG、GIF、WebP、SVG）、视频（MP4、AVI、MOV、MKV）、压缩包（ZIP、RAR、7Z、TAR、GZ）等常见格式，单个文件不超过 50MB。</p>'
    },
    {
        cat: 'other',
        q: '积分会过期吗？',
        a: '<p>积分不会过期，可以长期累积使用。但请注意，部分活动奖励可能有使用期限，具体以活动说明为准。</p>'
    },
    {
        cat: 'other',
        q: '学习数据会被泄露吗？',
        a: '<p>我们非常重视用户隐私保护：</p><p>• 所有数据均加密存储</p><p>• 严格控制数据访问权限</p><p>• 不会向第三方分享个人数据</p><p>• 您可以随时删除自己的数据</p>'
    },
    {
        cat: 'other',
        q: '专注学习时可以离开页面吗？',
        a: '<p>可以离开，但建议保持页面在前台以获得更好的专注体验。如果离开时间过长（超过 5 分钟），系统可能会暂停计时。</p>'
    },
    {
        cat: 'other',
        q: '如何获取积分？',
        a: '<p>以下方式均可获得积分：</p><p>• 完成专注学习</p><p>• 完成每日任务并打卡</p><p>• 参与话题讨论</p><p>• 邀请好友注册</p><p>积分可兑换学习资源、解锁高级功能等。</p>'
    }
];

function setCat(cat, btn) {
    currentCat = cat;
    document.querySelectorAll('.faq-cat').forEach(function(b) { b.classList.remove('active'); });
    btn.classList.add('active');
    renderFaq();
}

function renderFaq() {
    const container = document.getElementById('faqContainer');
    const searchTerm = document.getElementById('faqSearch').value.toLowerCase().trim();

    const filtered = faqData.filter(function(item) {
        if (currentCat !== 'all' && item.cat !== currentCat) return false;
        if (searchTerm && !item.q.toLowerCase().includes(searchTerm) && !item.a.toLowerCase().includes(searchTerm)) return false;
        return true;
    });

    // 更新分类计数
    document.querySelectorAll('.faq-cat').forEach(function(btn) {
        const cat = btn.getAttribute('data-cat');
        let count;
        if (cat === 'all') {
            count = faqData.length;
        } else {
            count = faqData.filter(function(i) { return i.cat === cat; }).length;
        }
        let span = btn.querySelector('.cat-count');
        if (!span) {
            span = document.createElement('span');
            span.className = 'cat-count';
            btn.appendChild(span);
        }
        span.textContent = count;
    });

    if (filtered.length === 0) {
        container.innerHTML = `
            <div class="empty-state">
                <div class="empty-icon">🔍</div>
                <div class="empty-title">没有找到相关问题</div>
                <div class="empty-desc">试试其他关键词，或直接提交反馈</div>
            </div>`;
        return;
    }

    // 按分类分组
    const groups = {};
    filtered.forEach(function(item) {
        if (!groups[item.cat]) groups[item.cat] = [];
        groups[item.cat].push(item);
    });

    const catOrder = ['account', 'partner', 'group', 'resource', 'other'];
    let html = '';
    catOrder.forEach(function(cat) {
        if (!groups[cat]) return;
        const meta = catMeta[cat];
        const items = groups[cat].map(function(item, idx) {
            return `
            <div class="faq-item" id="faq-${cat}-${idx}">
                <div class="faq-q" onclick="toggleFaq('faq-${cat}-${idx}')">
                    <span>${escapeHtml(item.q)}</span>
                    <span class="faq-arrow">▼</span>
                </div>
                <div class="faq-a">
                    <div class="faq-a-inner">${item.a}</div>
                </div>
            </div>`;
        }).join('');
        html += `
            <div class="faq-group">
                <div class="faq-group-title">
                    <span class="group-icon">${meta.icon}</span>
                    ${meta.label}
                </div>
                ${items}
            </div>`;
    });
    container.innerHTML = html;
}

function toggleFaq(itemId) {
    const item = document.getElementById(itemId);
    if (!item) return;
    const isOpen = item.classList.contains('open');
    const answer = item.querySelector('.faq-a');
    if (isOpen) {
        answer.style.maxHeight = '0';
        item.classList.remove('open');
    } else {
        item.classList.add('open');
        answer.style.maxHeight = answer.scrollHeight + 'px';
    }
}

document.addEventListener('DOMContentLoaded', function() {
    renderFaq();
});

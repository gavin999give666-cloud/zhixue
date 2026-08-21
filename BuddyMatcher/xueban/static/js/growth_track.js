/* === 成长轨迹页面逻辑 === */
    let growthStats = null;

    /* 默认里程碑数据（后端无对应API时使用） */
    const defaultMilestones = [
        {
            date: '2024.06',
            title: '全国大学生数学竞赛奖项',
            desc: '在2024年全国竞赛中荣获二等奖，展现了扎实的数学功底与逻辑分析能力。',
            icon: '🏆',
            color: 'warning',
            tags: ['数学', '竞赛']
        },
        {
            date: '2024.03',
            title: '前端开发中级认证',
            desc: '深入学习 Vue 3 及 React 框架，独立完成了一个基于 TypeScript 的电商项目。',
            icon: '🎨',
            color: 'primary',
            tags: ['前端', '认证']
        },
        {
            date: '2023.12',
            title: '通过英语六级考试',
            desc: '高分通过 CET-6，具备了阅读英文技术文档和日常口语交流的能力。',
            icon: '🌐',
            color: 'success',
            tags: ['英语', '证书']
        },
        {
            date: '2023.09',
            title: '完成 Python 基础课程',
            desc: '掌握了基础语法、函数式编程及常用数据结构，能独立编写简单的爬虫脚本。',
            icon: '📖',
            color: 'info',
            tags: ['Python', '入门']
        }
    ];

    /* 默认专注记录数据 */
    const defaultFocusRecords = [
        { time: '今天 14:30', duration: 45, status: '已完成' },
        { time: '今天 10:00', duration: 30, status: '已完成' },
        { time: '昨天 20:15', duration: 50, status: '已完成' },
        { time: '昨天 15:00', duration: 25, status: '已完成' },
        { time: '前天 19:30', duration: 45, status: '已完成' }
    ];

    /* --- 加载成长数据 --- */
    async function loadGrowthData() {
        const loadingEl = document.getElementById('loadingState');
        const contentEl = document.getElementById('growthContent');
        const emptyEl = document.getElementById('emptyState');

        loadingEl.style.display = 'block';
        contentEl.style.display = 'none';
        emptyEl.style.display = 'none';

        try {
            const result = await API.study.getStats();
            loadingEl.style.display = 'none';

            if (result.success && result.stats) {
                growthStats = result.stats;
                renderGrowthPage(growthStats);
                contentEl.style.display = 'block';
            } else {
                /* 即使后端返回失败，也用默认数据渲染页面 */
                growthStats = {};
                renderGrowthPage(growthStats);
                contentEl.style.display = 'block';
            }
        } catch (error) {
            console.error('加载成长数据失败:', error);
            loadingEl.style.display = 'none';
            /* 使用默认数据渲染 */
            growthStats = {};
            renderGrowthPage(growthStats);
            contentEl.style.display = 'block';
        }
    }

    /* --- 渲染整个页面 --- */
    function renderGrowthPage(stats) {
        renderStatCards(stats);
        renderTrendChart(stats);
        renderHeatmap(stats);
        renderBadges(stats);
        renderRadar(stats);
        renderSubjectPie(stats);
        renderCalendar(stats);
        renderMilestones(stats);
        renderFocusRecords(stats);
    }

    /* --- 渲染统计卡片 --- */
    function renderStatCards(stats) {
        const totalHours = stats.total_study_hours || stats.total_focus_hours || 0;
        const checkins = stats.consecutive_checkins || 0;
        const weekHours = stats.week_study_hours || 0;

        /* 搭子评分从用户信息获取 */
        let partnerScore = '-';
        const userInfo = JSON.parse(localStorage.getItem('userInfo') || '{}');
        if (userInfo.partner_score !== undefined && userInfo.partner_score !== null && userInfo.partner_score > 0) {
            partnerScore = parseFloat(userInfo.partner_score).toFixed(1);
        } else if (stats.partner_score) {
            partnerScore = parseFloat(stats.partner_score).toFixed(1);
        }

        document.getElementById('statTotalHours').textContent = parseFloat(totalHours).toFixed(1) + 'h';
        document.getElementById('statCheckins').textContent = checkins + '天';
        document.getElementById('statScore').textContent = partnerScore;
        document.getElementById('statWeekHours').textContent = parseFloat(weekHours).toFixed(1) + 'h';
    }

    /* --- 渲染趋势图 --- */
    function renderTrendChart(stats) {
        /* 获取一周数据，如果后端没有则使用默认值 */
        let weekData = stats.week_trend || stats.weekly_data;
        const weekdays = ['周一', '周二', '周三', '周四', '周五', '周六', '周日'];

        if (!weekData || !Array.isArray(weekData) || weekData.length === 0) {
            /* 默认一周数据 */
            weekData = [2.5, 3.0, 1.5, 4.0, 3.5, 2.0, 4.5];
        }

        /* 确保数据是数字 */
        const data = weekData.map(function(d) {
            if (typeof d === 'number') return d;
            if (typeof d === 'object' && d.hours !== undefined) return parseFloat(d.hours) || 0;
            return parseFloat(d) || 0;
        });

        const maxVal = Math.max.apply(null, data.concat([5]));
        const width = 700;
        const height = 180;
        const padding = { top: 20, right: 20, bottom: 20, left: 40 };
        const chartWidth = width - padding.left - padding.right;
        const chartHeight = height - padding.top - padding.bottom;
        const stepX = chartWidth / (data.length - 1);

        /* 计算坐标点 */
        const points = data.map(function(val, i) {
            const x = padding.left + i * stepX;
            const y = padding.top + chartHeight - (val / maxVal) * chartHeight;
            return { x: x, y: y, val: val };
        });

        /* 生成路径 */
        const linePath = points.map(function(p, i) {
            return (i === 0 ? 'M' : 'L') + p.x + ',' + p.y;
        }).join(' ');

        const areaPath = linePath + ' L' + points[points.length - 1].x + ',' + (padding.top + chartHeight) +
                        ' L' + points[0].x + ',' + (padding.top + chartHeight) + ' Z';

        /* Y轴刻度线 */
        const yLines = [];
        for (let i = 0; i <= 4; i++) {
            const y = padding.top + (chartHeight / 4) * i;
            const val = maxVal - (maxVal / 4) * i;
            yLines.push('<line x1="' + padding.left + '" y1="' + y + '" x2="' + (width - padding.right) + '" y2="' + y + '" stroke="#f0f1f5" stroke-width="1" stroke-dasharray="4,4"/>');
            yLines.push('<text x="' + (padding.left - 8) + '" y="' + (y + 4) + '" text-anchor="end" font-size="10" fill="#9ca3af">' + val.toFixed(1) + '</text>');
        }

        /* 数据点 */
        const dots = points.map(function(p) {
            return '<circle cx="' + p.x + '" cy="' + p.y + '" r="4" fill="#ffffff" stroke="#FF7A2E" stroke-width="2"/>' +
                   '<text x="' + p.x + '" y="' + (p.y - 10) + '" text-anchor="middle" font-size="10" fill="#FF7A2E" font-weight="600">' + p.val.toFixed(1) + 'h</text>';
        }).join('');

        const svg = '' +
            '<svg viewBox="0 0 ' + width + ' ' + height + '">' +
                '<defs>' +
                    '<linearGradient id="trendGradient" x1="0" y1="0" x2="0" y2="1">' +
                        '<stop offset="0%" stop-color="#FF7A2E" stop-opacity="0.2"/>' +
                        '<stop offset="100%" stop-color="#FF7A2E" stop-opacity="0"/>' +
                    '</linearGradient>' +
                '</defs>' +
                yLines.join('') +
                '<path d="' + areaPath + '" fill="url(#trendGradient)"/>' +
                '<path d="' + linePath + '" fill="none" stroke="#FF7A2E" stroke-width="2.5" stroke-linejoin="round" stroke-linecap="round"/>' +
                dots +
            '</svg>';

        document.getElementById('trendChart').innerHTML = svg;
        document.getElementById('trendLabels').innerHTML = weekdays.map(function(d) {
            return '<span>' + d + '</span>';
        }).join('');
    }

    /* --- 渲染学习热力图（12 周 × 7 天，GitHub 贡献图风格） --- */
    const HEAT_COLORS = ['#f1f2f6', '#ffdcc2', '#ffb88a', '#ff9a5e', '#ff7a2e'];

    function heatLevel(minutes) {
        if (minutes <= 0) return 0;
        if (minutes <= 30) return 1;
        if (minutes <= 60) return 2;
        if (minutes <= 120) return 3;
        return 4;
    }

    function renderHeatmap(stats) {
        const container = document.getElementById('heatmapGrid');
        const legendEl = document.getElementById('heatmapLegend');
        let days = stats.heatmap || [];

        /* 后端没数据时补 84 个零格子，网格照样画出来 */
        if (!Array.isArray(days) || days.length === 0) {
            days = [];
            for (let i = 83; i >= 0; i--) {
                const d = new Date();
                d.setDate(d.getDate() - i);
                days.push({ date: d.toISOString().slice(0, 10), minutes: 0 });
            }
        }

        const cell = 14, gap = 3, labelLeft = 28, labelBottom = 18;
        const weeks = 12;
        const width = labelLeft + weeks * (cell + gap);
        const height = 7 * (cell + gap) + labelBottom;

        let rects = '';
        days.forEach(function(day, idx) {
            const week = Math.floor(idx / 7);
            const weekday = idx % 7; /* 0=周一 */
            const x = labelLeft + week * (cell + gap);
            const y = weekday * (cell + gap);
            const level = heatLevel(day.minutes || 0);
            rects += '<rect x="' + x + '" y="' + y + '" width="' + cell + '" height="' + cell +
                '" rx="3" fill="' + HEAT_COLORS[level] + '">' +
                '<title>' + day.date + ' · 学习 ' + (day.minutes || 0) + ' 分钟</title></rect>';
        });

        /* 左侧星期标签：只标一三五，全标太挤 */
        let rowLabels = '';
        ['一', '三', '五'].forEach(function(t, i) {
            const y = (i * 2) * (cell + gap) + cell - 3;
            rowLabels += '<text x="' + (labelLeft - 8) + '" y="' + y + '" text-anchor="end" font-size="10" fill="#9ca3af">周' + t + '</text>';
        });

        /* 底部月份标签：每月第一周标一次 */
        let monthLabels = '';
        let lastMonth = '';
        days.forEach(function(day, idx) {
            if (idx % 7 !== 0) return;
            const m = day.date.slice(5, 7);
            if (m !== lastMonth) {
                lastMonth = m;
                const x = labelLeft + Math.floor(idx / 7) * (cell + gap);
                monthLabels += '<text x="' + x + '" y="' + (height - 5) + '" font-size="10" fill="#9ca3af">' + parseInt(m) + '月</text>';
            }
        });

        container.innerHTML = '<svg class="heatmap-svg" viewBox="0 0 ' + width + ' ' + height + '" style="min-width:' + width + 'px">' +
            rects + rowLabels + monthLabels + '</svg>';

        legendEl.innerHTML = '少 <i style="background:' + HEAT_COLORS[0] + '"></i>' +
            '<i style="background:' + HEAT_COLORS[1] + '"></i>' +
            '<i style="background:' + HEAT_COLORS[2] + '"></i>' +
            '<i style="background:' + HEAT_COLORS[3] + '"></i>' +
            '<i style="background:' + HEAT_COLORS[4] + '"></i> 多';
    }

    /* --- 渲染徽章墙 --- */
    function renderBadges(stats) {
        const wall = document.getElementById('badgeWall');
        const badges = stats.badges || [];

        if (!badges.length) {
            wall.innerHTML = '<div class="empty-state" style="grid-column:1/-1;padding:var(--space-lg);"><div class="empty-icon">🏅</div><div class="empty-desc">暂无徽章数据</div></div>';
            return;
        }

        wall.innerHTML = badges.map(function(b) {
            const lit = b.lit ? ' lit' : '';
            return '<div class="badge-cell' + lit + '" title="' + escapeHtml(b.desc || '') + '">' +
                '<div class="badge-emoji">' + escapeHtml(b.icon || '🏅') + '</div>' +
                '<div class="badge-name">' + escapeHtml(b.name || '') + '</div>' +
                '<div class="badge-progress">' + escapeHtml(b.progress || '') + '</div>' +
                '</div>';
        }).join('');

        const litCount = badges.filter(function(b) { return b.lit; }).length;
        document.getElementById('badgeLitCount').textContent = litCount + '/' + badges.length;
    }

    /* --- 渲染学科占比饼图（纯 SVG 弧计算，不引第三方库） --- */
    const PIE_PALETTE = ['#FF7A2E', '#3B82F6', '#10B981', '#8B5CF6', '#F59E0B', '#9CA3AF'];

    function polarPoint(cx, cy, r, angleDeg) {
        /* 角度转弧度：12 点方向为 0°，顺时针增大 */
        const rad = (angleDeg - 90) * Math.PI / 180;
        return { x: cx + r * Math.cos(rad), y: cy + r * Math.sin(rad) };
    }

    function renderSubjectPie(stats) {
        const pieEl = document.getElementById('subjectPie');
        const legendEl = document.getElementById('pieLegend');
        let dist = stats.subject_dist || [];

        if (!dist.length) {
            pieEl.innerHTML = '<div class="empty-state" style="padding:var(--space-lg);"><div class="empty-icon">🥧</div><div class="empty-desc">还没有学科数据，去专注计时里选个学科开始学习吧</div></div>';
            legendEl.innerHTML = '';
            return;
        }

        const cx = 100, cy = 100, r = 78;
        let paths = '';
        let angle = 0;

        dist.forEach(function(seg, i) {
            const color = PIE_PALETTE[i % PIE_PALETTE.length];
            const sweep = seg.percent / 100 * 360;
            const start = angle;
            const end = angle + sweep;
            angle = end;

            if (seg.percent >= 100) {
                /* 只有一个学科时画整圆，path 弧画不了 360° */
                paths += '<circle cx="' + cx + '" cy="' + cy + '" r="' + r + '" fill="' + color + '"/>';
            } else {
                const p1 = polarPoint(cx, cy, r, start);
                const p2 = polarPoint(cx, cy, r, end);
                const largeArc = sweep > 180 ? 1 : 0;
                paths += '<path d="M' + cx + ',' + cy + ' L' + p1.x.toFixed(2) + ',' + p1.y.toFixed(2) +
                    ' A' + r + ',' + r + ' 0 ' + largeArc + ' 1 ' + p2.x.toFixed(2) + ',' + p2.y.toFixed(2) +
                    ' Z" fill="' + color + '" stroke="#fff" stroke-width="1.5"/>';
            }
        });

        pieEl.innerHTML = '<svg viewBox="0 0 200 200" width="200" height="200">' + paths + '</svg>';

        const totalMinutes = dist.reduce(function(sum, d) { return sum + d.minutes; }, 0);
        legendEl.innerHTML = dist.map(function(seg, i) {
            const color = PIE_PALETTE[i % PIE_PALETTE.length];
            const hours = (seg.minutes / 60).toFixed(1);
            return '<div class="pie-legend-item">' +
                '<span class="pie-legend-dot" style="background:' + color + '"></span>' +
                '<span class="pie-legend-label">' + escapeHtml(seg.label) + '</span>' +
                '<span class="pie-legend-value">' + hours + ' 小时 · <b>' + seg.percent + '%</b></span>' +
                '</div>';
        }).join('') + '<div class="pie-legend-item" style="margin-top:4px;color:var(--color-text-muted);font-size:var(--text-xs);">合计 ' + (totalMinutes / 60).toFixed(1) + ' 小时</div>';
    }

    /* --- 渲染能力雷达图（五边形同心网格 + 数据多边形） --- */
    function renderRadar(stats) {
        const chartEl = document.getElementById('radarChart');
        const valuesEl = document.getElementById('radarValues');
        let radar = stats.radar || [];

        if (!radar.length) {
            chartEl.innerHTML = '<div class="empty-state" style="padding:var(--space-lg);"><div class="empty-icon">📡</div><div class="empty-desc">暂无评估数据</div></div>';
            valuesEl.innerHTML = '';
            return;
        }

        const cx = 130, cy = 115, maxR = 85, n = radar.length;
        const stepDeg = 360 / n;

        function vertex(i, ratio) {
            const deg = i * stepDeg;
            const rad = (deg - 90) * Math.PI / 180;
            return { x: cx + maxR * ratio * Math.cos(rad), y: cy + maxR * ratio * Math.sin(rad) };
        }

        /* 同心网格：4 层，由内到外 25% 递增 */
        let grid = '';
        for (let ring = 1; ring <= 4; ring++) {
            const ratio = ring / 4;
            const pts = [];
            for (let i = 0; i < n; i++) {
                const v = vertex(i, ratio);
                pts.push(v.x.toFixed(1) + ',' + v.y.toFixed(1));
            }
            grid += '<polygon points="' + pts.join(' ') + '" fill="none" stroke="#e5e7eb" stroke-width="1"/>';
        }

        /* 轴线 */
        let axes = '';
        for (let i = 0; i < n; i++) {
            const v = vertex(i, 1);
            axes += '<line x1="' + cx + '" y1="' + cy + '" x2="' + v.x.toFixed(1) + '" y2="' + v.y.toFixed(1) + '" stroke="#e5e7eb" stroke-width="1"/>';
        }

        /* 数据多边形与顶点 */
        let dataPts = [];
        let dots = '';
        radar.forEach(function(dim, i) {
            const ratio = Math.max(0.02, (dim.value || 0) / 100);
            const v = vertex(i, ratio);
            dataPts.push(v.x.toFixed(1) + ',' + v.y.toFixed(1));
            dots += '<circle cx="' + v.x.toFixed(1) + '" cy="' + v.y.toFixed(1) + '" r="3.5" fill="#FF7A2E" stroke="#fff" stroke-width="1.5"/>';
        });

        /* 维度标签：顶点外侧偏移一点，防止贴边截断 */
        let labels = '';
        radar.forEach(function(dim, i) {
            const v = vertex(i, 1.18);
            labels += '<text x="' + v.x.toFixed(1) + '" y="' + (v.y + 4).toFixed(1) + '" text-anchor="middle" font-size="11" fill="#4b5563" font-weight="600">' + escapeHtml(dim.label) + '</text>';
        });

        chartEl.innerHTML = '<svg viewBox="0 0 260 230" width="260" height="230">' +
            grid + axes +
            '<polygon points="' + dataPts.join(' ') + '" fill="rgba(255,122,46,0.25)" stroke="#FF7A2E" stroke-width="2"/>' +
            dots + labels + '</svg>';

        valuesEl.innerHTML = radar.map(function(dim) {
            return '<div class="radar-value-row">' +
                '<span class="rv-label">' + escapeHtml(dim.label) + '</span>' +
                '<div class="rv-bar-bg"><div class="rv-bar" style="width:' + (dim.value || 0) + '%"></div></div>' +
                '<span class="rv-num">' + (dim.value || 0) + '</span>' +
                '</div>';
        }).join('');
    }

    /* --- 渲染打卡日历 --- */
    function renderCalendar(stats) {
        const now = new Date();
        const year = now.getFullYear();
        const month = now.getMonth();
        const today = now.getDate();

        /* 获取打卡日期 */
        let checkedDays = [];
        if (stats.checkin_dates && Array.isArray(stats.checkin_dates)) {
            checkedDays = stats.checkin_dates.map(function(d) {
                return parseInt(d);
            });
        } else if (stats.checkin_days) {
            checkedDays = stats.checkin_days;
        } else {
            /* 默认模拟数据：本月已打卡的日期 */
            const dayCount = Math.min(today, 15);
            for (let i = 0; i < dayCount; i++) {
                checkedDays.push(today - i);
            }
        }

        /* 月份标题 */
        const monthNames = ['1月', '2月', '3月', '4月', '5月', '6月', '7月', '8月', '9月', '10月', '11月', '12月'];
        document.getElementById('calendarMonth').textContent = year + '年' + monthNames[month] + '打卡记录';
        document.getElementById('checkinCount').textContent = checkedDays.length + '天';

        /* 生成日历 */
        const firstDay = new Date(year, month, 1).getDay(); /* 0=周日 */
        const daysInMonth = new Date(year, month + 1, 0).getDate();
        const weekHeaders = ['日', '一', '二', '三', '四', '五', '六'];

        let html = '';

        /* 星期头 */
        weekHeaders.forEach(function(d) {
            html += '<div class="calendar-header">' + d + '</div>';
        });

        /* 空白填充 */
        for (let i = 0; i < firstDay; i++) {
            html += '<div class="calendar-day empty"></div>';
        }

        /* 日期 */
        for (let d = 1; d <= daysInMonth; d++) {
            const isChecked = checkedDays.indexOf(d) !== -1;
            const isToday = d === today;
            let classes = 'calendar-day';
            if (isChecked) classes += ' checked';
            if (isToday) classes += ' today';
            html += '<div class="' + classes + '">' + d + '</div>';
        }

        document.getElementById('calendarGrid').innerHTML = html;
    }

    /* --- 渲染里程碑 --- */
    function renderMilestones(stats) {
        let milestones = stats.milestones || defaultMilestones;
        const list = document.getElementById('milestoneList');

        if (!milestones || milestones.length === 0) {
            list.innerHTML = '<div class="empty-state" style="padding:var(--space-lg);"><div class="empty-icon">🎯</div><div class="empty-desc">暂无里程碑，继续努力吧</div></div>';
            return;
        }

        list.innerHTML = '<div class="milestone-timeline">' + milestones.map(function(m) {
            const color = m.color || 'primary';
            const icon = m.icon || '🎯';
            const tags = (m.tags || []).map(function(t) {
                return '<span class="tag">' + escapeHtml(t) + '</span>';
            }).join('');

            return '' +
                '<div class="milestone-item">' +
                    '<div class="milestone-dot ' + color + '">' + escapeHtml(icon) + '</div>' +
                    '<div class="milestone-card">' +
                        '<div class="milestone-date">' + escapeHtml(m.date || '') + '</div>' +
                        '<div class="milestone-title">' + escapeHtml(m.title || '') + '</div>' +
                        '<div class="milestone-desc">' + escapeHtml(m.desc || m.description || '') + '</div>' +
                        (tags ? '<div class="milestone-tags">' + tags + '</div>' : '') +
                    '</div>' +
                '</div>';
        }).join('') + '</div>';
    }

    /* --- 渲染专注记录 --- */
    function renderFocusRecords(stats) {
        let records = stats.focus_records || defaultFocusRecords;
        const container = document.getElementById('focusRecords');

        if (!records || records.length === 0) {
            container.innerHTML = '<div class="empty-state" style="padding:var(--space-lg);"><div class="empty-icon">⏱️</div><div class="empty-desc">暂无专注记录，开始你的第一次专注吧</div></div>';
            return;
        }

        container.innerHTML = records.map(function(r) {
            const duration = r.duration || r.minutes || 0;
            const status = r.status || '已完成';
            const time = r.time || (r.created_at ? formatTime(r.created_at) : '-');
            const subject = r.subject || '';
            const statusBadge = status === '已完成' ?
                '<span class="badge badge-success">已完成</span>' :
                '<span class="badge badge-warning">' + escapeHtml(status) + '</span>';
            const subjectTag = subject
                ? '<span class="badge badge-primary" style="margin-right:6px;">' + escapeHtml(subject) + '</span>'
                : '';

            return '' +
                '<div class="focus-record">' +
                    '<div class="focus-icon">⏱️</div>' +
                    '<div class="focus-info">' +
                        '<div class="focus-time">' + escapeHtml(time) + '</div>' +
                        '<div class="focus-meta">专注时长 ' + duration + ' 分钟</div>' +
                    '</div>' +
                    subjectTag + statusBadge +
                '</div>';
        }).join('');
    }

    /* --- 页面初始化 --- */
    document.addEventListener('DOMContentLoaded', function() {
        loadGrowthData();
    });

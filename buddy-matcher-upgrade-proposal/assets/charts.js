// charts.js — BuddyMatcher 升级方案书图表
(function() {
  var style = getComputedStyle(document.documentElement);
  var accent = '#6366f1';
  var accent2 = '#ec4899';
  var ink = '#1a1a2e';
  var muted = '#6b7280';
  var danger = '#ef4444';
  var warning = '#f59e0b';
  var success = '#10b981';

  // ============================================================
  // Chart 1: Issue severity distribution (pie)
  // ============================================================
  var severityChart = echarts.init(document.getElementById('chart-severity'));
  severityChart.setOption({
    tooltip: {
      trigger: 'item',
      formatter: '{b}: {c} 项 ({d}%)'
    },
    legend: {
      bottom: 10,
      left: 'center',
      textStyle: { color: muted, fontSize: 13 },
      itemGap: 24
    },
    color: [danger, warning, '#3b82f6', '#10b981'],
    series: [{
      type: 'pie',
      radius: ['38%', '65%'],
      center: ['50%', '42%'],
      avoidLabelOverlap: true,
      itemStyle: {
        borderRadius: 8,
        borderColor: '#fff',
        borderWidth: 3
      },
      label: {
        show: true,
        formatter: '{b}\n{c} 项',
        color: ink,
        fontSize: 13,
        fontWeight: 600
      },
      labelLine: { length: 12, length2: 12 },
      data: [
        { value: 6, name: 'P0 安全漏洞' },
        { value: 6, name: 'P1 代码质量' },
        { value: 5, name: 'P2 前端/架构' },
        { value: 4, name: 'P3 功能/性能' }
      ]
    }]
  });

  // ============================================================
  // Chart 2: Issue count by category (horizontal bar)
  // ============================================================
  var categoryChart = echarts.init(document.getElementById('chart-category'));
  categoryChart.setOption({
    tooltip: {
      trigger: 'axis',
      axisPointer: { type: 'shadow' },
      formatter: '{b}: {c} 项问题'
    },
    grid: { left: '18%', right: '8%', top: '8%', bottom: '8%' },
    xAxis: {
      type: 'value',
      max: 12,
      splitLine: { lineStyle: { color: 'rgba(99,102,241,0.08)' } },
      axisLabel: { color: muted, fontSize: 12 }
    },
    yAxis: {
      type: 'category',
      data: ['安全漏洞', '代码质量', '前端问题', '架构缺陷', '功能缺失', '性能问题'],
      axisLine: { show: false },
      axisTick: { show: false },
      axisLabel: { color: ink, fontSize: 13, fontWeight: 600 }
    },
    series: [{
      type: 'bar',
      barWidth: '50%',
      itemStyle: {
        borderRadius: [0, 8, 8, 0],
        color: function(params) {
          var colors = [danger, warning, '#3b82f6', '#8b5cf6', '#10b981', '#f59e0b'];
          return colors[params.dataIndex];
        }
      },
      label: {
        show: true,
        position: 'right',
        color: ink,
        fontSize: 13,
        fontWeight: 700,
        formatter: '{c}'
      },
      data: [6, 6, 2, 3, 3, 2]
    }]
  });

  // ============================================================
  // Chart 3: Phase timeline (Gantt)
  // ============================================================
  var timelineChart = echarts.init(document.getElementById('chart-timeline'));

  // Data: [phase, start_day, duration_days]
  var phases = [
    { name: 'P1 安全加固', start: 0, duration: 3, color: danger },
    { name: 'P2 代码质量', start: 3, duration: 4, color: warning },
    { name: 'P3 前端现代化', start: 3, duration: 5, color: '#3b82f6' },
    { name: 'P4 DRF 迁移', start: 8, duration: 4, color: '#8b5cf6' },
    { name: 'P7 性能优化', start: 8, duration: 3, color: '#f59e0b' },
    { name: 'P5 架构升级', start: 12, duration: 5, color: success },
    { name: 'P6 功能补全', start: 12, duration: 5, color: '#10b981' }
  ];

  timelineChart.setOption({
    tooltip: {
      formatter: function(params) {
        var d = params.data;
        return d.name + '<br/>开始: 第 ' + (d.value[1] + 1) + ' 天<br/>持续: ' + d.value[2] + ' 天<br/>结束: 第 ' + (d.value[1] + d.value[2]) + ' 天';
      }
    },
    grid: { left: '20%', right: '10%', top: '8%', bottom: '12%' },
    xAxis: {
      type: 'value',
      name: '天数',
      nameLocation: 'middle',
      nameGap: 30,
      nameTextStyle: { color: muted, fontSize: 12 },
      max: 18,
      splitLine: { lineStyle: { color: 'rgba(99,102,241,0.06)' } },
      axisLabel: { color: muted, fontSize: 12, formatter: '第{value}天' }
    },
    yAxis: {
      type: 'category',
      data: phases.map(function(p) { return p.name; }),
      axisLine: { show: false },
      axisTick: { show: false },
      axisLabel: { color: ink, fontSize: 12, fontWeight: 600 }
    },
    series: [{
      type: 'custom',
      renderItem: function(params, api) {
        var categoryIdx = api.value(0);
        var start = api.coord([api.value(1), categoryIdx]);
        var end = api.coord([api.value(1) + api.value(2), categoryIdx]);
        var height = api.size([0, 1])[1] * 0.5;

        var rectShape = echarts.graphic.clipRectByRect({
          x: start[0],
          y: start[1] - height / 2,
          width: end[0] - start[0],
          height: height
        }, {
          x: params.coordSys.x,
          y: params.coordSys.y,
          width: params.coordSys.width,
          height: params.coordSys.height
        });

        return rectShape && {
          type: 'rect',
          transition: ['shape'],
          shape: rectShape,
          style: {
            fill: phases[categoryIdx].color,
            opacity: 0.85
          }
        };
      },
      encode: { x: [1, 2], y: 0 },
      data: phases.map(function(p, i) {
        return {
          name: p.name,
          value: [i, p.start, p.duration]
        };
      })
    }]
  });

  // Responsive resize
  window.addEventListener('resize', function() {
    severityChart.resize();
    categoryChart.resize();
    timelineChart.resize();
  });

  // Initialize Mermaid
  if (typeof mermaid !== 'undefined') {
    mermaid.initialize({
      startOnLoad: true,
      theme: 'default',
      themeVariables: {
        primaryColor: '#eef2ff',
        primaryTextColor: '#1a1a2e',
        primaryBorderColor: '#6366f1',
        lineColor: '#6366f1',
        secondaryColor: '#fdf2f8',
        tertiaryColor: '#f0fdf4',
        fontFamily: 'InstrumentSans, sans-serif'
      },
      flowchart: { curve: 'basis', padding: 20 }
    });
  }
})();

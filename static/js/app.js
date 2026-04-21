// --- 1. 获取 DOM 元素 (修改) ---
const sidebarNav = document.getElementById('sidebar-nav'); const navLinks = sidebarNav.querySelectorAll('a');
const pages = document.querySelectorAll('.page-content'); const connStatus = document.getElementById('conn-status');
const connStatusText = document.getElementById('conn-status-text'); const lastUpdate = document.getElementById('last-update');
const statusBanner = document.getElementById('status-banner'); const statusText = document.getElementById('status-text');
const statusConfidence = document.getElementById('status-confidence'); const alarmCountCard = document.getElementById('alarm-count-card');
const alarmCountIcon = document.getElementById('alarm-count-icon'); const alarmCountText = document.getElementById('alarm-count-text');
const alarmCard = document.getElementById('alarm-card'); const alarmMessage = document.getElementById('alarm-message');
const healthyCard = document.getElementById('healthy-card'); const diagnosisList = document.getElementById('diagnosis-list');
const diagnosisPlaceholder = document.getElementById('diagnosis-placeholder'); const rulValue = document.getElementById('rul-value');
const healthBar = document.getElementById('health-bar');
const healthPercent = document.getElementById('health-percent');
const rulStatusText = document.getElementById('rul-status-text'); // <-- 【【【新增这行】】】
const logPanel = document.getElementById('log-panel'); const logPauseBtn = document.getElementById('log-pause');
let myRmsChart, myKurtosisChart, myTempChart, myVoltageChart; const MAX_CHART_POINTS = 30;
let chartLabels = Array(MAX_CHART_POINTS).fill(''); let rmsData = Array(MAX_CHART_POINTS).fill(null);
let kurtosisData = Array(MAX_CHART_POINTS).fill(null); let tempData = Array(MAX_CHART_POINTS).fill(null);
let voltageData = Array(MAX_CHART_POINTS).fill(null); const configForm = document.getElementById('config-form');
const rmsInput = document.getElementById('rms-threshold'); const kurtosisInput = document.getElementById('kurtosis-threshold');
const tempInput = document.getElementById('temp-threshold'); const notificationToggleBtn = document.getElementById('notification-toggle-btn');
const notificationToggleSpan = notificationToggleBtn.querySelector('span'); const saveConfigBtn = document.getElementById('save-config-btn');
const historyTableBody = document.getElementById('history-table-body'); const reportModal = document.getElementById('report-modal');
const modalBody = document.getElementById('modal-body'); const closeModalBtn = document.getElementById('close-modal-btn');

// 【【【新增：获取新的数据卡片和值元素】】】
const cardRms = document.getElementById('card-rms');
const cardKurtosis = document.getElementById('card-kurtosis');
const cardTemp = document.getElementById('card-temp');
const cardVoltage = document.getElementById('card-voltage');
const valueRms = document.getElementById('value-rms');
const valueKurtosis = document.getElementById('value-kurtosis');
const valueTemp = document.getElementById('value-temp');
const valueVoltage = document.getElementById('value-voltage');

// 【【【新增：历史查询相关元素】】】
const startTimeInput = document.getElementById('start-time');
const endTimeInput = document.getElementById('end-time');
const queryHistoryBtn = document.getElementById('query-history-btn');
const returnRealtimeBtn = document.getElementById('return-realtime-btn');


// --- 2. 全局状态变量 (修改) ---
// 【【【多设备支持：改为可变设备ID】】】
// 【【【多设备支持：改为可变设备ID】】】
// Check URL for device parameter
const urlParams = new URLSearchParams(window.location.search);
let currentDeviceID = urlParams.get('device') || 'DLS-001';  // 当前选择的设备ID
let deviceList = [];  // 设备列表
let deviceDataCache = {};  // 设备数据缓存 {device_id: {data, rul}}
let todayAlarmCount = 0; let historyReports = {}; let reportCounter = 0; let socket;
// 【【【移除：仪表盘变量】】】
// let gaugeRms, gaugeKurtosis, gaugeTemp, gaugeVoltage; 
let isLogPaused = false; let lastUpdateTime = null;
const MAX_LOG_LINES = 10;
let isInRealtimeMode = true; // 【【【新增：用于控制实时/历史模式】】】
// 【【【【【新增：AI 助手上下文】】】】】
let globalAppContext = {
    timeRange: null // e.g., { start: '2025-10-30T14:00', end: '2025-10-30T16:00' }
};
// 【【【【【新增结束】】】】】
let vizChartsInitialized = false; // 【【【新增：可视化图表是否已初始化的标志】】】
let historyPageInitialized = false; // 【【【新增】】】
let currentHistoryPage = 1;         // 【【【新增】】】
let totalHistoryPages = 1;          // 【【【新增】】】
let currentHistoryLimit = 20;       // 【【【新增】】】
// --- 3. UI 更新函数 ---

// 【【【【【新增：核心动画函数】】】】】
/**
 * 平滑地将元素的文本内容从当前值动画到新值 (数字滚动效果)
 * @param {HTMLElement} element - 要更新的 DOM 元素
 * @param {number} newValue - 新的目标数值
 * @param {number} decimals - 要保留的小数位数
 * @param {string} [suffix=''] - 可选的后缀 (如 ' %')
 */
function animateTextValue(element, newValue, decimals, suffix = '') {
    if (element.animationFrameId) {
        cancelAnimationFrame(element.animationFrameId);
    }

    const endValue = parseFloat(newValue);
    if (isNaN(endValue)) {
        element.innerText = '---'; // 处理无效的新值
        return;
    }

    let startValue = parseFloat(element.innerText);
    if (isNaN(startValue)) {
        startValue = 0; // 如果之前是 '---'
    }

    // 如果值相同，则不执行动画
    if (startValue === endValue) {
        element.innerText = endValue.toFixed(decimals) + suffix;
        return;
    }

    const duration = 500; // 动画持续时间 (ms)
    const startTime = performance.now();

    function step(currentTime) {
        const elapsedTime = currentTime - startTime;
        const progress = Math.min(elapsedTime / duration, 1); // 进度 0 到 1

        // 使用 ease-out 缓动函数 (末尾减速，效果更自然)
        const easedProgress = 1 - Math.pow(1 - progress, 3); // cubic ease-out

        const currentValue = startValue + (endValue - startValue) * easedProgress;
        element.innerText = currentValue.toFixed(decimals) + suffix;

        if (progress < 1) {
            element.animationFrameId = requestAnimationFrame(step);
        } else {
            // 确保最终值精确
            element.innerText = endValue.toFixed(decimals) + suffix;
            element.animationFrameId = null;
        }
    }

    element.animationFrameId = requestAnimationFrame(step);
}
// 【【【【【新增完毕】】】】】


function addLog(message, type = 'info') {
    const entry = document.createElement('div');
    const timestamp = new Date().toLocaleTimeString('zh-CN', { hour12: false });
    let colorClass = 'text-gray-200';
    if (type === 'warn') colorClass = 'text-yellow-300';
    if (type === 'error') colorClass = 'text-red-300 font-bold';
    if (type === 'success') colorClass = 'text-green-300';
    entry.className = `mb-1 ${colorClass}`;
    entry.innerHTML = `<span class="text-gray-400">[${timestamp}]</span> ${message}`;

    const currentLines = logPanel.children.length;
    if (currentLines >= MAX_LOG_LINES) {
        logPanel.removeChild(logPanel.firstElementChild);
    }
    logPanel.appendChild(entry);
    if (!isLogPaused) {
        logPanel.scrollTop = logPanel.scrollHeight;
    }
}

function updateAlarmCount(isAlarming) {
    alarmCountText.innerText = todayAlarmCount;
    if (isAlarming) {
        alarmCountCard.classList.add('ring-2', 'ring-red-500', 'shadow-lg', 'shadow-red-500/30');
        alarmCountIcon.classList.remove('text-gray-500');
        alarmCountIcon.classList.add('text-red-500');
    } else {
        alarmCountCard.classList.remove('ring-2', 'ring-red-500', 'shadow-lg', 'shadow-red-500/30');
        alarmCountIcon.classList.remove('text-red-500');
        alarmCountIcon.classList.add('text-gray-500');
    }
}

function updateStatusBanner(prediction, score, is_alarm, fault_code) {
    statusBanner.classList.remove(
        'bg-green-900/50', 'border-green-600', 'text-green-200',
        'bg-red-900/50', 'border-red-600', 'text-red-200',
        'bg-slate-700', 'border-slate-600', 'text-gray-200'
    );
    statusBanner.classList.add('border');

    // --- 【【【【【新增：清除文本颜色】】】】】 ---
    // 在添加新颜色之前，移除所有可能的旧颜色类
    statusText.classList.remove('text-green-200', 'text-red-200', 'text-gray-200');
    statusConfidence.classList.remove('text-green-300', 'text-red-300', 'text-gray-300');
    // --- 【【【【【新增结束】】】】】 ---

    if (is_alarm) {
        statusBanner.classList.add('bg-red-900/50', 'border-red-600');
        statusText.classList.add('text-red-200');
        statusText.innerText = `!!! 警报: ${prediction} [${fault_code}] !!!`;
        statusConfidence.classList.add('text-red-300');
        statusConfidence.innerText = `置信度: ${(score * 100).toFixed(2)}%`;
    } else if (prediction === 'Healthy') {
        statusBanner.classList.add('bg-green-900/50', 'border-green-600');
        statusText.classList.add('text-green-200');
        statusText.innerText = '设备状态: 健康';
        statusConfidence.classList.add('text-green-300');
        statusConfidence.innerText = `置信度: ${(score * 100).toFixed(2)}%`;
    } else {
        statusBanner.classList.add('bg-slate-600', 'border-slate-500');
        statusText.classList.add('text-gray-200');
        statusText.innerText = `设备状态: ${prediction} (低置信度)`;
        statusConfidence.classList.add('text-gray-300');
        statusConfidence.innerText = `置信度: ${(score * 100).toFixed(2)}%`;
    }
}

// 【【【修改：重写仪表盘高亮 -> 数据卡片高亮】】】
function resetFeatureHighlights() {
    const cards = [cardRms, cardKurtosis, cardTemp, cardVoltage];
    cards.forEach(card => {
        if (card) {
            card.classList.remove('ring-2', 'ring-red-500', 'shadow-red-500/30');
            card.classList.add('border-slate-600');
        }
    });
}

function highlightFeatures(triggered_by = []) {
    resetFeatureHighlights();
    triggered_by.forEach(feature => {
        let cardToHighlight;
        if (feature === 'RMS') cardToHighlight = cardRms;
        else if (feature === 'Kurtosis') cardToHighlight = cardKurtosis;
        else if (feature === 'Temperature') cardToHighlight = cardTemp;
        else if (feature === 'Voltage') cardToHighlight = cardVoltage;

        if (cardToHighlight) {
            cardToHighlight.classList.add('ring-2', 'ring-red-500', 'shadow-red-500/30');
            cardToHighlight.classList.remove('border-slate-600');
        }
    });
}

function updateDiagnosisPanel(features, prediction, score, suggestions = [], is_alarm, fault_code) {
    // 【【【多设备支持：更新诊断面板显示】】】
    // 更新警报卡片和健康卡片
    if (is_alarm) {
        // 显示警报卡片，隐藏健康卡片
        alarmCard.classList.remove('hidden');
        healthyCard.classList.add('hidden');

        // 更新警报消息
        if (alarmMessage) {
            alarmMessage.innerText = `${prediction} (${fault_code}) - 置信度: ${(score * 100).toFixed(2)}%`;
        }
    } else if (prediction === 'Healthy') {
        // 显示健康卡片，隐藏警报卡片
        alarmCard.classList.add('hidden');
        healthyCard.classList.remove('hidden');
    } else {
        // 低置信度状态，显示健康卡片但可能需要不同的样式
        alarmCard.classList.add('hidden');
        healthyCard.classList.remove('hidden');
    }

    // 更新诊断建议列表
    if (diagnosisList) {
        diagnosisList.innerHTML = ''; // 清空现有内容

        if (suggestions && suggestions.length > 0) {
            suggestions.forEach((suggestion, index) => {
                const li = document.createElement('li');
                li.className = 'text-gray-200';
                // 移除HTML标签，只显示文本
                const text = suggestion.replace(/<[^>]+>/g, '').replace(/\n/g, ' ');
                li.textContent = `${index + 1}. ${text}`;
                diagnosisList.appendChild(li);
            });
            // 隐藏占位符
            if (diagnosisPlaceholder) {
                diagnosisPlaceholder.classList.add('hidden');
            }
        } else {
            // 没有建议，显示占位符
            if (diagnosisPlaceholder) {
                diagnosisPlaceholder.classList.remove('hidden');
                diagnosisPlaceholder.textContent = '暂无诊断建议。';
            }
        }
    }
}

function addHistoryRow(time, device, status, details, fullData) {
    // 【【【修改：使用后端的 'timestamp' 作为唯一的 reportId】】】
    // fullData 只有在是告警/手动日志时才存在
    const reportId = fullData ? fullData.timestamp : null;
    // 【【【修改：使用 timestamp 作为 key 存储】】】
    if (reportId) {
        historyReports[reportId] = fullData;
    }
    // 【【【【【修改：仅在第一页时预加载】】】】】
    // 如果用户正在查看第 2 页或更高页，则不自动添加新的实时日志，
    // 以免扰乱他们的分页视图。
    if (currentHistoryPage > 1) {
        console.log("新日志已在后台接收，但当前不在第一页，未在 UI 上 prepend。");
        return; // 不在 UI 上添加
    }
    // 【【【【【修改结束】】】】】
    const row = document.createElement('tr');
    row.className = 'hover:bg-slate-600/50';
    // 【【【新增：将 reportId 附加到 <tr> 元素上】】】
    if (reportId) {
        row.setAttribute('data-report-id', reportId);
    }
    // 状态颜色 (不变)
    let statusColorClass = 'text-gray-300';
    if (status.includes('故障')) {
        statusColorClass = 'text-red-400 font-bold';
    } else if (status === '提示') {
        statusColorClass = 'text-yellow-400';
    } else if (status === '启动') {
        statusColorClass = 'text-blue-400';
    }
    // --- 【【【新增：构建确认状态 (Ack Status) 单元格】】】 ---
    // --- 【【【新增：构建确认状态 (Ack Status) 单元格】】】 ---
    let ackStatusHTML = '<span class="text-gray-500">N/A</span>'; // 默认 (例如 "系统启动" 日志)
    if (fullData && fullData.ack_info) {
        if (fullData.ack_info.status === '已确认') {
            ackStatusHTML = `<span class="text-green-400 font-semibold">已确认</span>`;
        } else if (fullData.ack_info.status === 'Pending') {
            ackStatusHTML = `<span class="text-yellow-400">待确认</span>`;
        }
    }

    // --- 【【【新增：构建操作 (Actions) 单元格】】】 ---
    let actionsHTML = '<span class="text-gray-500">N/A</span>';
    // 只有在有 fullData (即有 reportId) 时才能查看报告
    const viewReportBtn = fullData ? `<button onclick="showReportModal('${reportId}')" class="text-blue-400 hover:text-blue-300 mr-3">查看报告</button>` : '';

    let ackButtonHTML = '';
    // 只有当它是 "待确认" 状态时，才显示 "确认" 按钮
    if (fullData && fullData.ack_info && fullData.ack_info.status === 'Pending') {
        // 注意：第二个参数 'this' 会将按钮元素本身传递给函数
        ackButtonHTML = `<button onclick="ackAlarm('${reportId}', this)" class="text-yellow-400 hover:text-yellow-300">确认</button>`;
    }

    // 合并按钮
    if (viewReportBtn || ackButtonHTML) {
        actionsHTML = viewReportBtn + ackButtonHTML;
    }

    // --- 【【【【【修复：使用正确的 innerHTML 模板】】】】】 ---
    row.innerHTML = `
                <td class="px-6 py-3 whitespace-nowrap text-sm text-gray-400">${time}</td>
                <td class="px-6 py-3 whitespace-nowrap text-sm text-gray-300">${device}</td>
                <td class="px-6 py-3 whitespace-nowrap text-sm ${statusColorClass}">${status}</td>
                
                <td class="px-6 py-3 whitespace-nowrap text-sm ack-status-cell">${ackStatusHTML}</td>
                
                <td class="px-6 py-3 whitespace-nowrap text-sm text-gray-300 truncate max-w-xs">${details}</td>
                
                <td class="px-6 py-3 whitespace-nowrap text-sm actions-cell">${actionsHTML}</td>
            `;
    // --- 【【【【【修复完毕】】】】】 ---
    historyTableBody.prepend(row);
}

function updateCharts(label, rms, kurtosis, temp, voltage) {
    // 【【【修改：在历史模式下暂停实时更新】】】
    if (!isInRealtimeMode) return;

    chartLabels.push(label);
    rmsData.push(rms);
    kurtosisData.push(kurtosis);
    tempData.push(temp);
    voltageData.push(voltage);

    if (chartLabels.length > MAX_CHART_POINTS) {
        chartLabels.shift();
        rmsData.shift();
        kurtosisData.shift();
        tempData.shift();
        voltageData.shift();
    }

    if (myRmsChart) {
        myRmsChart.data.labels = chartLabels;
        myRmsChart.data.datasets[0].data = rmsData;
        myRmsChart.update('none');
    }
    if (myKurtosisChart) {
        myKurtosisChart.data.labels = chartLabels;
        myKurtosisChart.data.datasets[0].data = kurtosisData;
        myKurtosisChart.update('none');
    }
    if (myTempChart) {
        myTempChart.data.labels = chartLabels;
        myTempChart.data.datasets[0].data = tempData;
        myTempChart.update('none');
    }
    if (myVoltageChart) {
        myVoltageChart.data.labels = chartLabels;
        myVoltageChart.data.datasets[0].data = voltageData;
        myVoltageChart.update('none');
    }
}

// 【【【新增：用于清空和加载历史数据的函数】】】
/**
 * 用批量数据（历史数据）彻底替换图表内容
 */
function updateChartsWithHistory(data) {
    // 存储新数据
    chartLabels = data.labels || [];
    rmsData = data.rms || [];
    kurtosisData = data.kurtosis || [];
    tempData = data.temp || [];
    voltageData = data.voltage || [];

    // 更新所有图表
    if (myRmsChart) {
        myRmsChart.data.labels = chartLabels;
        myRmsChart.data.datasets[0].data = rmsData;
        myRmsChart.update('none'); // 'none' 避免大型数据集的动画
    }
    if (myKurtosisChart) {
        myKurtosisChart.data.labels = chartLabels;
        myKurtosisChart.data.datasets[0].data = kurtosisData;
        myKurtosisChart.update('none');
    }
    if (myTempChart) {
        myTempChart.data.labels = chartLabels;
        myTempChart.data.datasets[0].data = tempData;
        myTempChart.update('none');
    }
    if (myVoltageChart) {
        myVoltageChart.data.labels = chartLabels;
        myVoltageChart.data.datasets[0].data = voltageData;
        myVoltageChart.update('none');
    }
}

/**
 * 清空图表数据，返回到实时模式的初始状态
 */
function clearChartData() {
    const emptyLabels = Array(MAX_CHART_POINTS).fill('');
    const emptyData = Array(MAX_CHART_POINTS).fill(null);

    updateChartsWithHistory({
        labels: emptyLabels,
        rms: emptyData,
        kurtosis: emptyData,
        temp: emptyData,
        voltage: emptyData
    });

    // 确保全局数组也被清空
    chartLabels = [...emptyLabels]; // 创建新数组副本
    rmsData = [...emptyData];
    kurtosisData = [...emptyData];
    tempData = [...emptyData];
    voltageData = [...emptyData];
}
// 【【【新增函数完毕】】】


// --- 4. WebSocket 监听器 (修改) ---
function setupWebSocket() {
    socket = io();

    // 【【【多设备支持：设置设备选择器】】】
    setupDeviceSelector();

    socket.on('connect', () => {
        addLog('--- 成功连接到实时监控服务器 ---', 'success'); statusText.innerText = '等待数据...';
        connStatus.classList.remove('text-gray-500', 'text-red-500'); connStatus.classList.add('text-green-500', 'animate-pulse-green');
        connStatusText.innerText = '已连接'; lastUpdateTime = null;

        // 【【【新增：启用历史查询表单】】】
        startTimeInput.disabled = false;
        endTimeInput.disabled = false;
        queryHistoryBtn.disabled = false;

        // 【【【多设备支持：连接后获取设备列表】】】
        socket.emit('get_device_list');

        // 【【【多设备支持：启动定期刷新设备列表】】】
        if (!window.deviceListRefreshStarted) {
            startDeviceListRefresh();
            window.deviceListRefreshStarted = true;
        }
    });

    // 【【【多设备支持：监听设备列表更新】】】
    socket.on('device_list', (data) => {
        if (data.error) {
            console.error('获取设备列表失败:', data.error);
            return;
        }
        deviceList = data.devices || [];
        console.log('收到设备列表:', deviceList);
        updateDeviceSelector();

        // 如果当前设备不在列表中，选择第一个设备
        if (deviceList.length > 0) {
            const deviceIds = deviceList.map(d => d.device_id);
            // 【【【修复：允许离线设备保持选中】】】
            const manualOfflineDevices = ['DLS-004', 'DLS-005', 'DLS-006', 'DLS-007', 'DLS-008'];
            const allowedDevices = [...deviceIds, ...manualOfflineDevices];

            if (!allowedDevices.includes(currentDeviceID)) {
                currentDeviceID = deviceIds[0];
                switchDevice(currentDeviceID);
            }
        }
    });
    socket.on('disconnect', () => {
        addLog('!! 与服务器断开连接 !!', 'error'); statusText.innerText = '已断开连接';
        connStatus.classList.remove('text-gray-500', 'text-green-500', 'animate-pulse-green'); connStatus.classList.add('text-red-500');
        connStatusText.innerText = '已断开'; lastUpdate.innerText = 'N/A'; lastUpdate.classList.add('text-red-500'); lastUpdateTime = null;
        // 【【【新增：断开连接时重置数据】】】
        if (valueRms) valueRms.innerText = '---';
        if (valueKurtosis) valueKurtosis.innerText = '---';
        if (valueTemp) valueTemp.innerText = '---';
        if (valueVoltage) valueVoltage.innerText = '---';

        // 【【【新增：禁用历史查询并重置状态】】】
        startTimeInput.disabled = true;
        endTimeInput.disabled = true;
        queryHistoryBtn.disabled = true;
        queryHistoryBtn.innerHTML = '<i class="fas fa-search mr-1"></i> 查询历史';
        returnRealtimeBtn.classList.add('hidden'); // 隐藏“返回实时”
        queryHistoryBtn.classList.remove('hidden'); // 显示“查询历史”

        if (!isInRealtimeMode) {
            clearChartData(); // 如果在历史模式下断开，清空图表
            isInRealtimeMode = true;
        }
    });
    socket.on('matlab_data', (data) => {
        try {
            const dataDeviceID = data.deviceID || 'DLS-001';

            // 【【【多设备支持：缓存所有设备数据】】】
            if (!deviceDataCache[dataDeviceID]) {
                deviceDataCache[dataDeviceID] = {};
            }
            deviceDataCache[dataDeviceID].data = data;

            // 【【【多设备支持：更新设备在线状态并刷新设备列表】】】
            // 检查设备是否在列表中，如果不在则请求更新列表
            const deviceExists = deviceList.some(d => d.device_id === dataDeviceID);
            if (!deviceExists && socket && socket.connected) {
                // 新设备，请求更新设备列表
                socket.emit('get_device_list');
            } else if (deviceExists) {
                // 更新设备在线状态
                updateDeviceOnlineStatus(dataDeviceID, true);
            }

            // 【【【多设备支持：只显示当前选择设备的数据】】】
            if (dataDeviceID !== currentDeviceID) {
                // 不是当前选择的设备，不更新UI
                return;
            }

            // 【【【修改：调用新的高亮重置】】】
            resetFeatureHighlights();
            lastUpdateTime = Date.now();
            const features = data.features; const prediction = data.prediction; const score = data.score;
            const suggestions = data.suggestions || []; const fault_code = data.fault_code; const is_alarm = data.is_alarm;
            const triggered_by = data.triggered_by || []; const step = data.step; const currentTime = new Date().toLocaleTimeString('zh-CN');

            if (!document.getElementById('page-monitoring').classList.contains('hidden')) {
                addLog(`----------------------------------------`); addLog(`收到第 ${step} 组数据 (设备: ${data.deviceID})`);
                addLog(`  - 均方根值 (RMS)  : ${features.RMS.toFixed(4)}`); addLog(`  - 峭度 (Kurtosis) : ${features.Kurtosis.toFixed(4)}`);
                addLog(`  - 温度 (Temp)     : ${features.Temperature.toFixed(2)} °C`); addLog(`  - 电压 (Voltage)  : ${features.Voltage.toFixed(2)} V`);
                if (prediction === 'Healthy') { addLog(`预测结果: ${prediction} (置信度: ${(score * 100).toFixed(2)}%)`, 'success'); }
                else if (is_alarm) { addLog(`预测结果: ${prediction} [${fault_code}] (置信度: ${(score * 100).toFixed(2)}%)`, 'error'); }
                else { addLog(`预测结果: ${prediction} (置信度: ${(score * 100).toFixed(2)}%, 未达警报阈值)`, 'warn'); }
            }

            if (is_alarm) {
                if (!document.getElementById('page-monitoring').classList.contains('hidden')) {
                    const alarmLog = `!!! 警报: ${fault_code} - ${prediction} (设备号：${data.deviceID})`; addLog(alarmLog, 'error');
                    if (suggestions.length > 0) {
                        addLog(`--- 智能诊断分析 (设备: ${data.deviceID}) ---`, 'warn');
                        suggestions.forEach((diag, k) => addLog(`${k + 1}. ${diag.replace(/<[^>]+>/g, '').replace(/\n/g, ' ')}`, 'warn'));
                    }
                }
                todayAlarmCount++; updateAlarmCount(true);
                // 【【【修改：调用新的高亮函数】】】
                highlightFeatures(triggered_by);
                const details = suggestions.length > 0 ? suggestions[0].split(/<br>|。|\n/)[0].replace(/<[^>]+>/g, '') : `${fault_code} 故障`;
                addHistoryRow(currentTime, data.deviceID, `${fault_code} 故障`, details, data);
            } else if (prediction === 'Healthy') {
                if (!document.getElementById('page-monitoring').classList.contains('hidden')) { addLog('设备状态正常。', 'success'); }
                updateAlarmCount(false);
            } else {
                if (!document.getElementById('page-monitoring').classList.contains('hidden')) { addLog(`设备状态: ${prediction} (置信度不足，未触发警报)。`, 'warn'); }
                updateAlarmCount(false); const details = `低置信度: ${prediction}`; addHistoryRow(currentTime, data.deviceID, '提示', details, data);
            }

            // 【【【【【修改：使用动画函数更新特征值卡片】】】】】
            if (valueRms) animateTextValue(valueRms, features.RMS, 4);
            if (valueKurtosis) animateTextValue(valueKurtosis, features.Kurtosis, 4);
            if (valueTemp) animateTextValue(valueTemp, features.Temperature, 2);
            if (valueVoltage) animateTextValue(valueVoltage, features.Voltage, 2);

            updateStatusBanner(prediction, score, is_alarm, fault_code);
            updateDiagnosisPanel(features, prediction, score, suggestions, is_alarm, fault_code);
            updateCharts(currentTime, features.RMS, features.Kurtosis, features.Temperature, features.Voltage);
        } catch (e) { addLog(`处理数据时发生错误: ${e.message}`, 'error'); console.error(e, data); }
    });

    // 【【【【【新增：监听分页数据返回】】】】】
    socket.on('history_logs_page', (data) => {
        if (data.error) {
            alert(`加载历史记录失败: ${data.error}`);
            document.getElementById('history-table-body').innerHTML = `<tr><td colspan="6" class="text-center p-8 text-red-400">
                <i class="fas fa-exclamation-triangle text-2xl"></i>
                <p class="mt-2">加载失败: ${data.error}</p>
            </td></tr>`;
            return;
        }

        // 渲染日志
        renderHistoryPage(data.logs);

        // 更新分页控件
        updatePaginationControls(data.current_page, data.total_pages, data.total_items);
    });
    // 【【【【【新增结束】】】】】

    socket.on('settings_updated_ack', (settings) => {
        // 更新本地配置显示
        rmsInput.value = settings.rms_threshold;
        kurtosisInput.value = settings.kurtosis_threshold;
        tempInput.value = settings.temp_threshold;

        const isEnabled = settings.notifications_enabled;
        notificationToggleBtn.setAttribute('aria-checked', isEnabled);
        if (isEnabled) {
            notificationToggleBtn.classList.replace('bg-slate-600', 'bg-blue-600');
            notificationToggleSpan.classList.replace('translate-x-1', 'translate-x-6');
        } else {
            notificationToggleBtn.classList.replace('bg-blue-600', 'bg-slate-600');
            notificationToggleSpan.classList.replace('translate-x-6', 'translate-x-1');
        }

        saveConfigBtn.innerText = '保存成功!';
        saveConfigBtn.disabled = false;
        setTimeout(() => { saveConfigBtn.innerText = '保存设置'; }, 2000);
    });

    // 【【【修改：监听 'rul_prediction' 事件并更新 UI】】】
    socket.on('rul_prediction', (data) => {
        // 【【【多设备支持：缓存RUL数据并按设备ID过滤】】】
        const rulDeviceID = data.device_id || currentDeviceID;

        if (!deviceDataCache[rulDeviceID]) {
            deviceDataCache[rulDeviceID] = {};
        }
        deviceDataCache[rulDeviceID].rul = data;

        // 只显示当前选择设备的RUL
        if (rulDeviceID !== currentDeviceID) {
            return;
        }
        // console.log('RUL data received:', data); // 调试时可以取消注释

        const { rul, status } = data;

        // 假设一个用于计算健康度的 RUL 最大值（例如 150 周期）
        // 您可以根据模型的训练数据调整这个值
        const MAX_RUL_FOR_HEALTH_BAR = 150;

        if (rul !== null && rul !== undefined) {
            // 1. 【【【修改】】】 更新 RUL 数值 (使用动画)
            const rulFormatted = Math.max(0, rul).toFixed(0);
            animateTextValue(rulValue, rulFormatted, 0);

            // 2. 计算并更新健康度百分比
            let healthPct = (rul / MAX_RUL_FOR_HEALTH_BAR) * 100;
            healthPct = Math.max(0, Math.min(100, healthPct)); // 限制在 0-100%

            // 【【【修改】】】 更新健康度百分比 (使用动画)
            animateTextValue(healthPercent, healthPct, 1, '%');

            // 进度条会因为 CSS transition 自动产生动画
            healthBar.style.width = `${healthPct.toFixed(1)}%`;


            // 3. 根据健康度改变进度条颜色
            healthBar.classList.remove('bg-blue-500', 'bg-yellow-500', 'bg-red-500');
            if (healthPct > 50) {
                healthBar.classList.add('bg-blue-500');
            } else if (healthPct > 20) {
                healthBar.classList.add('bg-yellow-500');
            } else {
                healthBar.classList.add('bg-red-500');
            }
        } else {
            // 如果没有 RUL 值 (例如正在缓冲)
            rulValue.innerText = '---';
            healthBar.style.width = '0%';
            healthPercent.innerText = 'N/A';
        }

        // 4. 更新 RUL 状态文本
        if (rulStatusText) {
            rulStatusText.innerText = `状态: ${status || '未知'}`;
            rulStatusText.classList.remove('text-gray-500', 'text-yellow-400', 'text-red-400', 'text-green-400');

            if (status && status.includes('错误')) {
                rulStatusText.classList.add('text-red-400');
            } else if (status && status.includes('缓冲')) {
                rulStatusText.classList.add('text-yellow-400');
            } else if (status && status.includes('预测完成')) {
                rulStatusText.classList.add('text-green-400');
            } else {
                rulStatusText.classList.add('text-gray-500');
            }
        }
    });

    // 【【【新增：监听历史数据返回】】】
    socket.on('history_data', (data) => {
        // 恢复按钮状态
        queryHistoryBtn.disabled = false;
        queryHistoryBtn.innerHTML = '<i class="fas fa-search mr-1"></i> 查询历史';

        if (data.error) {
            alert(`查询失败: ${data.error}`);
            isInRealtimeMode = true; // 查询失败，返回实时模式
            returnRealtimeBtn.classList.add('hidden');
            queryHistoryBtn.classList.remove('hidden');
            return;
        }

        // 切换按钮可见性
        returnRealtimeBtn.classList.remove('hidden');
        queryHistoryBtn.classList.add('hidden');

        // 使用历史数据更新图表
        updateChartsWithHistory(data);
        addLog(`--- 成功加载 ${data.labels.length} 条历史数据 ---`, 'success');
    });
    // 【【【新增监听器完毕】】】

    // 【【【新增：监听由后端广播的手动日志】】】
    socket.on('new_manual_log', (data) => {
        if (data) {
            // 调用现有的函数在“历史记录”页面添加一行
            addHistoryRow(data.time, data.device, data.status, data.details, data.fullData);

            // 也在“设备监测”页面的日志面板中添加一个通知
            addLog(`[手动日志] ${data.status}: ${data.details}`, 'warn');
        }
    });

    // 【【【修改：监听来自后端的告警更新确认 (V2 - 包含反馈图标)】】】
    socket.on('alarm_updated', (data) => {
        const { report_id, ack_info } = data;
        if (!report_id) return;

        console.log(`收到告警更新: ${report_id}, 状态: ${ack_info.status}`);

        // 1. 查找对应的表格行
        const row = document.querySelector(`tr[data-report-id="${report_id}"]`);
        if (!row) {
            console.warn(`未能在历史记录表中找到 report_id 为 ${report_id} 的行。`);
            return;
        }

        // 2. 更新“确认状态”单元格
        const statusCell = row.querySelector('.ack-status-cell');
        if (statusCell) {
            if (ack_info.status === '已确认') {
                let feedbackIcon = '';
                // 【【【新增：根据反馈显示不同图标】】】
                if (ack_info.feedback === 'misreport') {
                    feedbackIcon = `<i class="fas fa-edit text-yellow-400 ml-2" title="AI 误报 (已修正: ${ack_info.corrected_fault_code || 'N/A'})"></i>`;
                } else if (ack_info.feedback === 'accurate') {
                    feedbackIcon = `<i class="fas fa-check-double text-green-400 ml-2" title="AI 准确"></i>`;
                }
                statusCell.innerHTML = `<span class="text-green-400 font-semibold">已确认</span>` + feedbackIcon;
            } else {
                statusCell.innerHTML = `<span class="text-gray-400">${ack_info.status}</span>`;
            }
        }

        // 3. 更新“操作”单元格 (移除 "确认" 按钮)
        const actionsCell = row.querySelector('.actions-cell');
        if (actionsCell) {
            const ackButton = actionsCell.querySelector('button[onclick*="ackAlarm"]');
            if (ackButton) {
                ackButton.remove(); // 移除 "确认" 按钮
            }
        }
    });
    // --- 【【【修改结束】】】 ---

    // 【【【【【新增：监听 AI 助手回答】】】】】
    // (注意：这个监听器已在 setupAiChat 函数中定义，这里不再重复)
    // (确保 setupAiChat 函数在 setupWebSocket 之后被调用，或者 socket 实例在 setupAiChat 中可访问)
    // (我们选择在 DOMContentLoaded 中确保 socket 变量在 setupAiChat 之前被赋值)
    // 【【【【【新增完毕】】】】】

    socket.on('traceability_report_data', (data) => {
        console.log("收到溯源报告:", data);

        // 恢复按钮状态
        const button = document.getElementById('trace-query-btn');
        if (button) {
            button.disabled = false;
            button.innerHTML = '<i class="fas fa-search mr-2"></i> 查询';
        }

        const productionResults = document.getElementById('trace-production-results');
        const deviceLogsResults = document.getElementById('trace-device-logs-results');
        const placeholder = document.getElementById('trace-placeholder');
        const resultsContainer = document.getElementById('trace-results-container');

        if (data.error) {
            alert(`查询失败: ${data.error}`);
            // 重置 UI
            if (productionResults) productionResults.innerHTML = `<p class="text-red-400">查询失败: ${data.error}</p>`;
            if (deviceLogsResults) deviceLogsResults.innerHTML = '';
            if (resultsContainer) resultsContainer.classList.add('hidden');
            if (placeholder) placeholder.classList.remove('hidden');
            return;
        }

        // 成功，渲染数据
        renderProductionInfo(data.production_info);
        renderDevicePdmLogs(data.device_pdm_logs);

        // 显示结果
        if (placeholder) placeholder.classList.add('hidden');
        if (resultsContainer) resultsContainer.classList.remove('hidden');
    });
    // 【【【【【新增结束】】】】】

}

// --- 6. 页面导航逻辑 (不变) ---
function setupNavigation() {
    navLinks.forEach(link => {
        link.addEventListener('click', (e) => {
            const targetPage = link.dataset.page;

            // If the link does not have a data-page attribute, it's a normal link.
            // Allow default behavior (navigation).
            if (!targetPage) {
                return;
            }

            e.preventDefault();

            // --- 【【【【【新增：切换到“设备监测”时清空上下文】】】】】 ---
            if (targetPage === 'monitoring') {
                globalAppContext.timeRange = null;
                console.log("AI Context cleared (switched to monitoring)");
            }
            // --- 【【【【【新增结束】】】】】 ---

            // --- 【【【【【修改：历史页面按需加载】】】】】 ---
            if (targetPage === 'history' && !historyPageInitialized) {
                // 仅在首次点击时加载
                setupHistoryPageControls(); // 【【【新增调用】】】
                fetchHistoryLogs(1);        // 【【【新增调用：加载第一页】】】
                historyPageInitialized = true;
            }
            // --- 【【【【【修改结束】】】】】 ---

            // --- 【【【【【新增：可视化页面按需加载】】】】】 ---
            if (targetPage === 'visualization' && !vizChartsInitialized) {
                // 仅在首次点击时加载
                loadVisualizationCharts(); // 调用新的加载函数
                vizChartsInitialized = true; // 设置标志，防止重复加载
            }
            // --- 【【【【【新增结束】】】】】 ---

            pages.forEach(page => {
                if (page.id === `page-${targetPage}`) {
                    page.classList.remove('hidden');
                } else {
                    page.classList.add('hidden');
                }
            });

            navLinks.forEach(nav => {
                nav.classList.remove('bg-blue-600', 'text-white', 'shadow-lg', 'shadow-blue-500/30');
                nav.classList.add('hover:bg-slate-600');
            });
            link.classList.add('bg-blue-600', 'text-white', 'shadow-lg', 'shadow-blue-500/30');
            link.classList.remove('hover:bg-slate-600');
        });
    });
}

// --- 7. 图表初始化 (不变) ---
function setupCharts() {
    const darkChartOptions = {
        maintainAspectRatio: false,
        responsive: true,
        animation: false,
        scales: {
            x: {
                ticks: { color: '#94a3b8' },
                grid: { color: '#334155' }
            },
            y: {
                ticks: { color: '#94a3b8' },
                grid: { color: '#334155' },
                beginAtZero: true
            }
        },
        plugins: {
            legend: {
                labels: { color: '#e2e8f0' }
            }
        }
    };

    myRmsChart = new Chart(document.getElementById('rmsChart'), {
        type: 'line',
        data: {
            labels: chartLabels,
            datasets: [{
                label: 'RMS', data: rmsData,
                borderColor: '#38bdf8',
                backgroundColor: 'rgba(56, 189, 248, 0.1)',
                borderWidth: 2, tension: 0.3, pointRadius: 0
            }]
        },
        options: darkChartOptions
    });

    myKurtosisChart = new Chart(document.getElementById('kurtosisChart'), {
        type: 'line',
        data: {
            labels: chartLabels,
            datasets: [{
                label: 'Kurtosis', data: kurtosisData,
                borderColor: '#facc15',
                backgroundColor: 'rgba(250, 204, 21, 0.1)',
                borderWidth: 2, tension: 0.3, pointRadius: 0
            }]
        },
        options: darkChartOptions
    });

    myTempChart = new Chart(document.getElementById('tempChart'), {
        type: 'line',
        data: {
            labels: chartLabels,
            datasets: [{
                label: 'Temperature', data: tempData,
                borderColor: '#f87171',
                backgroundColor: 'rgba(248, 113, 113, 0.1)',
                borderWidth: 2, tension: 0.3, pointRadius: 0
            }]
        },
        options: darkChartOptions
    });

    myVoltageChart = new Chart(document.getElementById('voltageChart'), {
        type: 'line',
        data: {
            labels: chartLabels,
            datasets: [{
                label: 'Voltage', data: voltageData,
                borderColor: '#4ade80',
                backgroundColor: 'rgba(74, 222, 128, 0.1)',
                borderWidth: 2, tension: 0.3, pointRadius: 0
            }]
        },
        options: darkChartOptions
    });
}

// --- 7b. 仪表盘初始化 ---
// 【【【修改：删除所有内容】】】
function setupGauges() {
    // 此函数已废弃，仪表盘被数据卡片替换
}

// --- 8. 配置页面交互 (不变) ---
function setupConfigControls() {
    configForm.addEventListener('submit', (e) => {
        e.preventDefault();
        const settings = {
            rms_threshold: parseFloat(rmsInput.value),
            kurtosis_threshold: parseFloat(kurtosisInput.value),
            temp_threshold: parseFloat(tempInput.value),
            notifications_enabled: notificationToggleBtn.getAttribute('aria-checked') === 'true'
        };
        if (socket && socket.connected) {
            socket.emit('update_settings', settings);
            saveConfigBtn.innerText = '正在保存...';
            saveConfigBtn.disabled = true;
        } else {
            addLog('无法保存设置：未连接到服务器。', 'error');
        }
    });

    notificationToggleBtn.addEventListener('click', () => {
        const isChecked = notificationToggleBtn.getAttribute('aria-checked') === 'true';
        if (isChecked) {
            notificationToggleBtn.setAttribute('aria-checked', 'false');
            notificationToggleBtn.classList.replace('bg-blue-600', 'bg-slate-600');
            notificationToggleSpan.classList.replace('translate-x-6', 'translate-x-1');
        } else {
            notificationToggleBtn.setAttribute('aria-checked', 'true');
            notificationToggleBtn.classList.replace('bg-slate-600', 'bg-blue-600');
            notificationToggleSpan.classList.replace('translate-x-1', 'translate-x-6');
        }
    });
}

// 【【【新增：历史查询按钮的交互逻辑】】】
function setupHistoryQueryControls() {
    queryHistoryBtn.addEventListener('click', () => {
        const startTime = startTimeInput.value;
        const endTime = endTimeInput.value;

        if (!startTime || !endTime) {
            alert('请输入开始时间和结束时间。');
            return;
        }

        if (new Date(startTime) >= new Date(endTime)) {
            alert('开始时间必须早于结束时间。');
            return;
        }


        // 【【【【【新增：设置 AI 上下文】】】】】
        globalAppContext.timeRange = {
            start: startTime,
            end: endTime
        };
        console.log("AI Context set to time range:", globalAppContext.timeRange);
        // 【【【【【新增结束】】】】】

        if (socket && socket.connected) {
            // 1. 发送查询事件
            socket.emit('query_history', {
                start_time: startTime,
                end_time: endTime,
                device_id: currentDeviceID  // 【【【多设备支持：包含设备ID】】】
            });

            // 2. 更新UI为加载状态
            queryHistoryBtn.disabled = true;
            queryHistoryBtn.innerHTML = '<i class="fas fa-spinner fa-spin mr-1"></i> 正在查询...';

            // 3. 暂停实时更新
            isInRealtimeMode = false;
            addLog(`正在查询历史数据: ${startTime} 至 ${endTime}`, 'info');

        } else {
            alert('未连接到服务器，无法查询。');
        }
    });

    returnRealtimeBtn.addEventListener('click', () => {
        // 1. 恢复实时模式
        isInRealtimeMode = true;

        // 【【【【【新增：清空 AI 上下文】】】】】
        globalAppContext.timeRange = null;
        console.log("AI Context cleared (returned to realtime)");
        // 【【【【【新增结束】】】】】


        // 2. 清空图表（等待下一次实时数据进入）
        clearChartData();

        // 3. 切换按钮可见性
        returnRealtimeBtn.classList.add('hidden');
        queryHistoryBtn.classList.remove('hidden');
        queryHistoryBtn.disabled = false; // 确保查询按钮可用

        addLog('--- 已返回实时监控模式 ---', 'info');
    });
}
// 【【【新增函数完毕】】】

// --- 【【【新增：历史记录页面交互】】】 ---

/**
 * 1. 设置历史记录页面的筛选和分页控件
 */
function setupHistoryPageControls() {
    // 获取筛选元素
    const filterStartDate = document.getElementById('filter-start-date');
    const filterEndDate = document.getElementById('filter-end-date');
    const filterFaultCode = document.getElementById('filter-fault-code');
    const filterAlarmOnly = document.getElementById('filter-alarm-only');
    const applyBtn = document.getElementById('apply-history-filter-btn');
    const clearBtn = document.getElementById('clear-history-filter-btn');

    // 获取分页元素
    const prevBtn = document.getElementById('history-prev-btn');
    const nextBtn = document.getElementById('history-next-btn');

    // 动态填充故障代码下拉框
    // (从 "手动提报" 表单复制 <option> 元素)
    const manualSelect = document.getElementById('manual-fault-code');
    if (manualSelect && filterFaultCode) {
        // 跳过第一个 "-- 请选择 --"
        for (let i = 1; i < manualSelect.options.length; i++) {
            const option = manualSelect.options[i].cloneNode(true);
            filterFaultCode.appendChild(option);
        }
    }

    // "应用筛选" 按钮
    applyBtn.addEventListener('click', () => {
        // 筛选时总是返回第一页
        fetchHistoryLogs(1);
    });

    // "重置" 按钮
    clearBtn.addEventListener('click', () => {
        filterStartDate.value = '';
        filterEndDate.value = '';
        filterFaultCode.value = '';
        filterAlarmOnly.checked = false;
        fetchHistoryLogs(1); // 重置并加载第一页
    });

    // "上一页" 按钮
    prevBtn.addEventListener('click', () => {
        if (currentHistoryPage > 1) {
            fetchHistoryLogs(currentHistoryPage - 1);
        }
    });

    // "下一页" 按钮
    nextBtn.addEventListener('click', () => {
        if (currentHistoryPage < totalHistoryPages) {
            fetchHistoryLogs(currentHistoryPage + 1);
        }
    });
}

/**
 * 2. 向后端请求特定页面的日志
 */
function fetchHistoryLogs(page) {
    if (!socket || !socket.connected) {
        alert("未连接到服务器，无法加载历史记录。");
        return;
    }

    // 收集筛选条件
    const filters = {
        start_date: document.getElementById('filter-start-date').value || null,
        end_date: document.getElementById('filter-end-date').value || null,
        fault_code: document.getElementById('filter-fault-code').value || null,
        alarm_only: document.getElementById('filter-alarm-only').checked
    };

    // 更新 UI (显示加载状态)
    const tableBody = document.getElementById('history-table-body');
    tableBody.innerHTML = `<tr><td colspan="6" class="text-center p-8 text-gray-500">
        <i class="fas fa-spinner fa-spin text-2xl"></i>
        <p class="mt-2">正在加载第 ${page} 页...</p>
    </td></tr>`;

    document.getElementById('history-prev-btn').disabled = true;
    document.getElementById('history-next-btn').disabled = true;

    // 【【【多设备支持：在filters中添加设备ID】】】
    if (!filters.device_id) {
        filters.device_id = currentDeviceID;
    }

    // 发送请求
    socket.emit('get_history_logs', {
        page: page,
        limit: currentHistoryLimit,
        filters: filters
    });
}

/**
 * 3. 渲染从后端收到的日志页面
 */
function renderHistoryPage(logs) {
    const tableBody = document.getElementById('history-table-body');
    tableBody.innerHTML = ''; // 清空加载指示器

    if (logs.length === 0) {
        tableBody.innerHTML = `<tr><td colspan="6" class="text-center p-8 text-gray-400">
            <i class="fas fa-box-open text-2xl"></i>
            <p class="mt-2">未找到符合条件的日志。</p>
        </td></tr>`;
        return;
    }

    // 循环并 *追加* (append) 日志
    logs.forEach(log => {
        const { time, device, status, details, fullData } = log;

        // 确保 'fullData' 和 'reportId' 被存储，以便 "查看报告" 模态框工作
        const reportId = fullData ? fullData.timestamp : null;
        if (reportId) {
            historyReports[reportId] = fullData;
        }

        const row = document.createElement('tr');
        row.className = 'hover:bg-slate-600/50';
        if (reportId) {
            row.setAttribute('data-report-id', reportId);
        }

        // --- (这部分逻辑与 addHistoryRow 完全相同) ---
        let statusColorClass = 'text-gray-300';
        if (status.includes('故障') || status.includes('(手动)')) {
            statusColorClass = 'text-red-400 font-bold';
        } else if (status === '提示') {
            statusColorClass = 'text-yellow-400';
        }

        let ackStatusHTML = '<span class="text-gray-500">N/A</span>';
        if (fullData && fullData.ack_info) {
            if (fullData.ack_info.status === '已确认') {
                ackStatusHTML = `<span class="text-green-400 font-semibold">已确认</span>`;
            } else if (fullData.ack_info.status === 'Pending') {
                ackStatusHTML = `<span class="text-yellow-400">待确认</span>`;
            }
        }

        let actionsHTML = '<span class="text-gray-500">N/A</span>';
        const viewReportBtn = fullData ? `<button onclick="showReportModal('${reportId}')" class="text-blue-400 hover:text-blue-300 mr-3">查看报告</button>` : '';
        let ackButtonHTML = '';
        if (fullData && fullData.ack_info && fullData.ack_info.status === 'Pending') {
            ackButtonHTML = `<button onclick="ackAlarm('${reportId}', this)" class="text-yellow-400 hover:text-yellow-300">确认</button>`;
        }
        if (viewReportBtn || ackButtonHTML) {
            actionsHTML = viewReportBtn + ackButtonHTML;
        }
        // --- (逻辑复制结束) ---

        row.innerHTML = `
            <td class="px-6 py-3 whitespace-nowrap text-sm text-gray-400">${time}</td>
            <td class="px-6 py-3 whitespace-nowrap text-sm text-gray-300">${device}</td>
            <td class="px-6 py-3 whitespace-nowrap text-sm ${statusColorClass}">${status}</td>
            <td class="px-6 py-3 whitespace-nowrap text-sm ack-status-cell">${ackStatusHTML}</td>
            <td class="px-6 py-3 whitespace-nowrap text-sm text-gray-300 truncate max-w-xs">${details}</td>
            <td class="px-6 py-3 whitespace-nowrap text-sm actions-cell">${actionsHTML}</td>
        `;

        tableBody.appendChild(row); // 【【【关键：使用 appendChild】】】
    });
}

/**
 * 4. 更新分页控件（按钮和文本）的状态
 */
function updatePaginationControls(page, totalPages, totalItems) {
    currentHistoryPage = page;
    totalHistoryPages = totalPages;

    const pageInfo = document.getElementById('history-page-info');
    const prevBtn = document.getElementById('history-prev-btn');
    const nextBtn = document.getElementById('history-next-btn');

    pageInfo.innerText = `第 ${page} 页 / 共 ${totalPages} 页 (${totalItems} 条记录)`;

    prevBtn.disabled = (page <= 1);
    nextBtn.disabled = (page >= totalPages);
}
// --- 【【【新增函数结束】】】 ---

// --- 9. 报告模态框交互 (不变) ---
function setupModalControls() {
    closeModalBtn.addEventListener('click', () => {
        reportModal.classList.add('hidden');
    });
    reportModal.addEventListener('click', (e) => {
        if (e.target === reportModal) {
            reportModal.classList.add('hidden');
        }
    });
}

// --- 10. 显示报告模态框 (不变) ---
function showReportModal(reportId) {
    const data = historyReports[reportId];
    if (!data) {
        modalBody.innerHTML = '<p class="text-red-400">错误：未找到报告数据。</p>';
        reportModal.classList.remove('hidden');
        return;
    }

    let suggestionsHTML = '';
    if (data.suggestions && data.suggestions.length > 0) {
        suggestionsHTML = data.suggestions.map(s => `<li class="list-disc list-inside text-gray-300">${s.replace(/<strong class_?2?="[^"]+">/g, '<strong class="text-yellow-300">').replace(/<[^>]+>/g, (match) => match.includes('strong') ? match : '')}</li>`).join('');
    } else {
        suggestionsHTML = '<li class="text-gray-400">暂无具体建议。</li>';
    }

    modalBody.innerHTML = `
                <div class="space-y-4">
                    <div>
                        <h4 class="text-lg font-semibold text-white">故障诊断: ${data.prediction} [${data.fault_code}]</h4>
                        <p class="text-sm text-gray-400">时间: ${new Date(data.timestamp * 1000).toLocaleString('zh-CN')} | 设备: ${data.deviceID}</p>
                    </div>
                    <div class="p-3 bg-slate-600/50 rounded-lg">
                        <p class="font-semibold text-yellow-300">置信度: ${(data.score * 100).toFixed(2)}%</p>
                        <p class="text-sm text-gray-400">触发阈值: ${data.is_alarm ? '是' : '否'} (由 ${data.triggered_by.join(', ') || 'N/A'} 触发)</p>
                    </div>
                    <div>
                        <h5 class="font-semibold text-white mb-2">特征快照:</h5>
                        <ul class="text-sm text-gray-300 space-y-1 font-mono">
                            <li>RMS       : ${data.features.RMS.toFixed(5)}</li>
                            <li>Kurtosis  : ${data.features.Kurtosis.toFixed(5)}</li>
                            <li>Temperature: ${data.features.Temperature.toFixed(2)} °C</li>
                            <li>Voltage   : ${data.features.Voltage.toFixed(2)} V</li>
                        </ul>
                    </div>
                    <div>
                        <h5 class="font-semibold text-white mb-2">诊断建议:</h5>
                        <ul class="space-y-2">${suggestionsHTML}</ul>
                    </div>
                </div>
            `;
    reportModal.classList.remove('hidden');
}
// --- 【【【修改：告警确认函数 V2 - 打开模态框】】】 ---
function ackAlarm(reportId, buttonElement) {
    if (!socket || !socket.connected) {
        alert('未连接到服务器，无法确认。');
        return;
    }

    // 1. 获取模态框
    const modal = document.getElementById('ack-feedback-modal');
    if (!modal) {
        alert('错误：找不到反馈模态框 (ack-feedback-modal)！');
        return;
    }

    // 2. 存储 reportId 到模态框的隐藏字段中
    document.getElementById('ack-modal-report-id').value = reportId;

    // 3. 重置表单状态 (防止上次提交后残留)
    document.getElementById('ack-feedback-form').reset();
    document.getElementById('ack-correction-details').classList.add('hidden'); // 隐藏修正区
    document.getElementById('feedback-accurate').checked = true; // 默认选中"准确"

    // 4. 恢复提交按钮状态
    const submitBtn = document.getElementById('submit-ack-feedback-btn');
    submitBtn.disabled = false;
    submitBtn.innerText = '提交确认';

    // 5. 显示模态框
    modal.classList.remove('hidden');

    // (原来的 prompt 和 socket.emit 逻辑已移除, 转移到模态框的提交按钮)
}
// --- 【【【修改结束】】】 ---

// --- 11. 日志控件 (不变) ---
function setupLogControls() {
    logPauseBtn.addEventListener('click', () => {
        isLogPaused = !isLogPaused;
        if (isLogPaused) {
            logPauseBtn.innerHTML = '<i class="fas fa-play mr-1"></i> 继续滚动';
            logPauseBtn.classList.replace('bg-slate-600', 'bg-green-600');
        } else {
            logPauseBtn.innerHTML = '<i class="fas fa-pause mr-1"></i> 暂停滚动';
            logPauseBtn.classList.replace('bg-green-600', 'bg-slate-600');
            logPanel.scrollTop = logPanel.scrollHeight;
        }
    });
}

// --- 12. “最后更新时间” 自动检查 (不变) ---
function setupUpdateTimer() {
    setInterval(() => {
        if (lastUpdateTime === null && connStatusText.innerText === '已连接') {
            lastUpdate.innerText = '正在等待数据...';
            lastUpdate.classList.add('text-yellow-400');
        } else if (lastUpdateTime !== null) {
            const diffSeconds = Math.floor((Date.now() - lastUpdateTime) / 1000);
            lastUpdate.innerText = `${diffSeconds} 秒前`;
            if (diffSeconds > 10) {
                lastUpdate.classList.add('text-red-400');
                lastUpdate.classList.remove('text-yellow-400');
                connStatusText.innerText = '连接超时?';
                connStatus.classList.replace('text-green-500', 'text-yellow-500');
                connStatus.classList.remove('animate-pulse-green');
            } else {
                lastUpdate.classList.remove('text-red-400', 'text-yellow-400');
                connStatus.classList.replace('text-yellow-500', 'text-green-500');
                connStatus.classList.add('animate-pulse-green');
                connStatusText.innerText = '已连接';
            }
        }
    }, 1000);
}

// --- 【【【新增：AI 聊天室逻辑】】】 ---
function setupAiChat() {
    const chatForm = document.getElementById('ai-chat-form');
    const chatInput = document.getElementById('ai-chat-input');
    const chatHistory = document.getElementById('ai-chat-history');
    const sendBtn = document.getElementById('ai-chat-send-btn');

    // 3. 辅助函数：将消息添加到聊天记录
    // 【【【新增：Showdown Markdown 转换器实例】】】
    const markdownConverter = new showdown.Converter({
        simpleLineBreaks: true, // 将 \n 转换为 <br>
        ghCompatibleHeaderId: true
    });
    markdownConverter.setFlavor('github');

    function appendChatMessage(message, role, isThinking = false) {
        const messageWrapper = document.createElement('div');
        let messageHTML = '';

        if (role === 'user') {
            messageWrapper.className = 'chat-message-user';
            // 对用户输入进行简单的 HTML 转义，防止 XSS
            const safeMessage = message.replace(/</g, "&lt;").replace(/>/g, "&gt;");
            messageHTML = `
                        <div class="flex items-start justify-end space-x-3">
                            <div class="bg-blue-600 p-3 rounded-lg rounded-br-none shadow">
                                <p class="text-sm text-white">${safeMessage}</p>
                            </div>
                            <span class="flex-shrink-0 w-10 h-10 rounded-full bg-slate-600 flex items-center justify-center">
                                <i class="fas fa-user text-gray-300"></i>
                            </span>
                        </div>
                    `;
        } else {
            messageWrapper.className = 'chat-message-ai';
            if (isThinking) {
                messageWrapper.classList.add('thinking'); // 添加 'thinking' 类以便后续移除
            }

            // 【【【修改：使用 Showdown 转换 Markdown】】】
            // 1. 转换 Markdown 为 HTML
            const messageHtmlContent = markdownConverter.makeHtml(message);

            // 2. 移除 Showdown 默认添加的 <p> 标签，如果它只包含 ... (for "thinking")
            let finalMessageContent = messageHtmlContent;
            if (isThinking && finalMessageContent === '<p>...</p>') {
                finalMessageContent = '...';
            }

            messageHTML = `
                        <div class="flex items-start space-x-3">
                            <span class="flex-shrink-0 w-10 h-10 rounded-full bg-blue-600 flex items-center justify-center">
                                <i class="fas fa-magic text-white"></i>
                            </span>
                            <div class="bg-slate-600 p-3 rounded-lg rounded-tl-none shadow">
                                <div class="text-sm text-gray-200 prose-like">
                                    ${finalMessageContent}
                                </div>
                            </div>
                        </div>
                    `;
        }

        messageWrapper.innerHTML = messageHTML;
        chatHistory.appendChild(messageWrapper);

        // 自动滚动到底部
        chatHistory.scrollTop = chatHistory.scrollHeight;
    }

    // 1. 监听表单提交
    chatForm.addEventListener('submit', (e) => {
        e.preventDefault();
        const question = chatInput.value.trim();
        if (!question) return; // 不发送空消息

        if (socket && socket.connected) {
            // 【【【多设备支持：在context中添加设备ID】】】
            const contextWithDevice = {
                ...globalAppContext,
                device_id: currentDeviceID
            };

            // a. 发送问题和当前上下文到后端
            socket.emit('ask_ai_assistant', { question: question, context: contextWithDevice });

            // b. 将用户的问题显示在聊天窗口
            appendChatMessage(question, 'user');

            // c. 清空输入框并显示加载状态
            chatInput.value = '';
            chatInput.disabled = true;
            sendBtn.disabled = true;
            sendBtn.innerHTML = '<i class="fas fa-spinner fa-spin"></i>';

            // d. 添加一个“AI 正在思考”的占位符
            appendChatMessage('...', 'ai', true);

        } else {
            appendChatMessage('错误：未连接到服务器。', 'ai');
        }
    });

    // 2. 监听来自后端的 AI 回答
    if (socket) {
        socket.on('ai_assistant_response', (data) => {
            const answer = data.answer || '抱歉，AI 未能返回有效的回答。';

            // 移除“正在思考”的占位符
            const thinkingPlaceholder = chatHistory.querySelector('.thinking');
            if (thinkingPlaceholder) {
                thinkingPlaceholder.remove();
            }

            // 将 AI 的正式回答显示在窗口
            appendChatMessage(answer, 'ai');

            // 恢复输入框
            chatInput.disabled = false;
            sendBtn.disabled = false;
            sendBtn.innerHTML = '<i class="fas fa-paper-plane"></i>';
            chatInput.focus(); // 让用户可以继续输入
        });
    } else {
        console.error("Socket.IO 尚未初始化，AI 助手无法监听回答。");
    }
}

// --- 【【【新增结束】】】 ---

// --- 【【【新增：动态故障库逻辑】】】 ---

let globalFaultData = null; // 用于缓存故障库数据

/**
 * 1. 初始化故障库功能
 */
function setupFaultLibrary() {
    // 监听 "故障库" 导航链接的点击事件
    const faultLibraryLink = document.querySelector('a[data-page="fault-library"]');
    if (faultLibraryLink) {
        faultLibraryLink.addEventListener('click', () => {
            // 仅在首次加载时或数据为空时
            if (!globalFaultData) {
                loadFaultLibraryData();
            }
        });
    }

    // 监听来自后端的更新广播
    if (socket) {
        socket.on('fault_library_updated', (updatedData) => {
            console.log("收到故障库更新广播");
            globalFaultData = updatedData; // 更新本地缓存
            // 只有当故障库页面当前可见时，才重新渲染
            if (!document.getElementById('page-fault-library').classList.contains('hidden')) {
                renderFaultLibrary(globalFaultData);
            }

            // (可选) 显示一个提示
            showToast("故障库已更新", "success");
        });
    }
}

/**
 * 2. 从 API 获取故障库数据
 */
async function loadFaultLibraryData() {
    const container = document.getElementById('fault-library-container');
    const loadingIndicator = document.getElementById('fault-library-loading');

    try {
        const response = await fetch('/api/fault_library');
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }
        const data = await response.json();
        globalFaultData = data; // 缓存数据

        renderFaultLibrary(data);

    } catch (error) {
        console.error("加载故障库失败:", error);
        if (loadingIndicator) {
            loadingIndicator.innerHTML = `<p class="text-red-400">加载失败: ${error.message}</p>`;
        }
    }
}

/**
 * 3. 将 JSON 数据渲染为 HTML 卡片
 */
function renderFaultLibrary(data) {
    const container = document.getElementById('fault-library-container');
    if (!container) return;

    container.innerHTML = ''; // 清空 (包括加载指示器)

    // data 是一个对象 (e.g., {"Bearing_Damage": {...}, ...})
    // 我们按 code (F001, F002) 排序
    const sortedKeys = Object.keys(data).sort((a, b) => {
        return data[a].code.localeCompare(data[b].code);
    });

    let delay = 0;
    for (const key of sortedKeys) {
        const fault = data[key];
        const cardHTML = createFaultCardHTML(key, fault, delay);
        container.innerHTML += cardHTML;
        delay += 0.05;
    }
}

/**
 * 4. 辅助函数：创建单个卡片的 HTML 字符串
 */
function createFaultCardHTML(faultKey, fault, delay) {
    // (这是从您 logo.html 硬编码中提取并模板化的)

    // 动态决定图标 (F001 -> cogs, F002 -> cog, etc. - 这里简化处理)
    const iconMap = {
        'F001': 'fas fa-cogs text-red-500',
        'F002': 'fas fa-cog text-blue-500',
        'F003': 'fas fa-sync-alt text-yellow-500',
        'F004': 'fas fa-fire text-orange-500',
        'F005': 'fas fa-arrows-alt-h text-purple-500',
        'F006': 'fas fa-bolt text-yellow-600',
        'F007': 'fas fa-anchor text-gray-500',
        'F008': 'fas fa-oil-can text-green-600'
    };
    const iconClass = iconMap[fault.code] || 'fas fa-question-circle text-gray-400';

    // 动态生成建议列表
    const suggestionsHTML = fault.suggestions
        .map(s => `<li class="list-decimal list-inside">${s}</li>`) // 's' 已经包含了 <strong>
        .join('\n');

    return `
            <div class="fault-card bg-slate-700/60 ... flex flex-col ... hover:shadow-2xl hover:shadow-blue-500/20 hover:translate-y-1" 
                 style="animation-delay: ${delay}s;">
                 
                <header class="p-4 border-b border-slate-600 bg-slate-600/50 flex items-center">
                    <i class="${iconClass} text-2xl"></i>
                    <span class="ml-3 px-3 py-1 bg-gray-200 text-gray-800 text-sm font-bold rounded-full">${fault.code}</span>
                    <h4 class="text-xl font-semibold text-white ml-3">${fault.name}</h4>
                    
                    <button 
                        onclick="openEditFaultModal('${faultKey}')"
                        class="ml-auto text-gray-400 hover:text-white transition-colors"
                        title="编辑此故障">
                        <i class="fas fa-pencil-alt"></i>
                    </button>
                </header>
                
                <main class="p-6 flex-1">
                    <p class="text-gray-300">${fault.description}</p> <h5 class="font-semibold text-white mt-4">建议：</h5>
                    <ol class="mt-2 space-y-2 text-gray-300">
                        ${suggestionsHTML}
                    </ol>
                </main>
            </div>
            `;
}

// --- 【【【新增结束】】】 ---

/**
 * 5. 打开并填充编辑模态框
 */
function openEditFaultModal(faultKey) {
    if (!globalFaultData || !globalFaultData[faultKey]) {
        alert("错误：未找到故障数据。");
        return;
    }

    const fault = globalFaultData[faultKey];

    // 填充表单
    document.getElementById('edit-fault-key').value = faultKey;
    document.getElementById('edit-fault-code').value = fault.code;
    document.getElementById('edit-fault-name').value = fault.name;
    document.getElementById('edit-fault-description').value = fault.description;

    // 将建议数组 (Array) 转换回文本 (String)
    document.getElementById('edit-fault-suggestions').value = fault.suggestions.join('\n');

    // 显示模态框
    document.getElementById('fault-edit-modal').classList.remove('hidden');
}

// --- 【【【新增：编辑模态框的控制】】】 ---
const editModal = document.getElementById('fault-edit-modal');
const closeBtn = document.getElementById('close-edit-modal-btn');
const cancelBtn = document.getElementById('cancel-edit-btn');
const saveBtn = document.getElementById('save-edit-btn');

const closeModal = () => editModal.classList.add('hidden');

closeBtn.addEventListener('click', closeModal);
cancelBtn.addEventListener('click', closeModal);

saveBtn.addEventListener('click', async () => {
    // 1. 收集数据
    const payload = {
        faultKey: document.getElementById('edit-fault-key').value,
        name: document.getElementById('edit-fault-name').value,
        description: document.getElementById('edit-fault-description').value,
        suggestions_text: document.getElementById('edit-fault-suggestions').value,
    };

    // 2. 按钮状态
    saveBtn.disabled = true;
    saveBtn.innerText = '正在保存...';

    try {
        // 3. 发送 POST 请求
        const response = await fetch('/api/fault_library/update', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify(payload),
        });

        const result = await response.json();

        if (!response.ok) {
            throw new Error(result.message || '保存失败');
        }

        // 4. 成功
        closeModal();
        // (我们不需要手动刷新页面，因为后端的 socket.emit('fault_library_updated', ...)
        // 会自动触发前端的 setupFaultLibrary() 重新渲染)
        // showToast("保存成功", "success"); // (如果您有 showToast 函数)
        alert("保存成功！");

    } catch (error) {
        alert(`保存失败: ${error.message}`);
    } finally {
        // 5. 恢复按钮
        saveBtn.disabled = false;
        saveBtn.innerText = '保存更改';
    }
});
// --- 【【【新增结束】】】 ---


// --- 【【【新增：手动日志提报逻辑】】】 ---
function setupManualLogForm() {
    const form = document.getElementById('manual-log-form');
    // 如果表单不存在 (例如在其他页面加载时)，则不执行
    if (!form) return;

    const codeSelect = document.getElementById('manual-fault-code');
    const descriptionInput = document.getElementById('manual-fault-description');
    const submitBtn = document.getElementById('manual-log-submit-btn');

    form.addEventListener('submit', (e) => {
        e.preventDefault();

        const faultCode = codeSelect.value;
        const description = descriptionInput.value.trim();

        if (!faultCode) {
            alert('请选择一个故障类型编号。');
            return;
        }
        if (!description) {
            alert('请输入故障描述。');
            return;
        }

        if (socket && socket.connected) {
            // 发送到后端
            socket.emit('submit_manual_log', {
                code: faultCode,
                description: description
            });

            // 提交后反馈
            submitBtn.disabled = true;
            submitBtn.innerText = '正在提交...';

            // 清空表单
            descriptionInput.value = '';
            codeSelect.value = '';

            // 2秒后恢复按钮
            setTimeout(() => {
                submitBtn.disabled = false;
                submitBtn.innerText = '提交手动日志';
            }, 2000);

        } else {
            alert('未连接到服务器，无法提交。');
        }
    });
}
// --- 【【【新增结束】】】 ---

// --- 5. 启动 (修改) ---
document.addEventListener('DOMContentLoaded', () => {
    setupNavigation(); setupCharts();
    // 【【【移除：setupGauges() 调用】】】
    setupConfigControls();
    setupModalControls(); setupLogControls(); setupUpdateTimer();
    setupHistoryQueryControls(); // 【【【新增调用】】】

    // 【【【多设备支持：初始化设备ID显示】】】
    updateCurrentDeviceDisplay();

    // 【【【修改：确保 setupWebSocket 在 setupAiChat 之前被调用】】】
    setupWebSocket(); // 这会创建全局的 'socket' 实例
    setupAiChat(); // 【【【新增调用】】】
    setupManualLogForm(); // 【【【【【【在此处新增调用】】】】】】

    setupLogExport(); // 【【【【【【新增：日志导出功能】】】】】】
    setupFaultLibrary(); // 【【【新增调用】】】
    setupAckFeedbackModal();
    setupTraceabilityControls(); // 激活溯源页面的 JS

    addLog('--- 启动实时监控系统 (V4.3 - 得鹿山AI 助手) ---');
    addLog('正在连接到监控服务器 (127.0.0.1:5000)...');
    //historyTableBody.innerHTML = '';
    //addHistoryRow(new Date().toLocaleTimeString('zh-CN'), '系统', '启动', '监控系统已启动，等待数据...', null);
});

// --- 【【【新增：日志导出逻辑】】】 ---
function setupLogExport() {
    const startDateInput = document.getElementById('export-start-date');
    const endDateInput = document.getElementById('export-end-date');
    const exportBtn = document.getElementById('export-logs-btn');

    if (!startDateInput || !endDateInput || !exportBtn) {
        console.warn("未找到日志导出相关元素。");
        return;
    }

    // 设置默认日期为今天
    try {
        const today = new Date().toISOString().split('T')[0];
        startDateInput.value = today;
        endDateInput.value = today;
    } catch (e) {
        console.error("设置默认日期失败", e);
    }

    exportBtn.addEventListener('click', () => {
        const startDate = startDateInput.value;
        const endDate = endDateInput.value;

        if (!startDate || !endDate) {
            alert('请选择开始日期和结束日期。');
            return;
        }
        if (new Date(startDate) > new Date(endDate)) {
            alert('开始日期不能晚于结束日期。');
            return;
        }

        // 禁用按钮，防止重复点击
        exportBtn.disabled = true;
        exportBtn.innerHTML = '<i class="fas fa-spinner fa-spin mr-2"></i>正在生成...';

        // 构建 URL
        // 我们使用 window.location.href 来触发浏览器的原生下载功能
        // 而不是使用 fetch/SocketIO，这对于文件下载更简单直接
        const exportUrl = `/download_report?start_date=${startDate}&end_date=${endDate}`;

        window.location.href = exportUrl;

        // 由于我们无法精确知道下载何时开始/完成（因为使用了 href），
        // 我们在短时间后恢复按钮，允许用户再次导出。
        setTimeout(() => {
            exportBtn.disabled = false;
            exportBtn.innerHTML = '<i class="fas fa-file-excel mr-2"></i>导出 Excel';
        }, 3000); // 3秒后自动恢复按钮
    });
}
// --- 【【【新增结束】】】 ---

// --- 【【【新增：设置新模态框的交互逻辑】】】 ---
function setupAckFeedbackModal() {
    const modal = document.getElementById('ack-feedback-modal');
    if (!modal) return; // 如果模态框不存在，则跳过

    const closeBtn = document.getElementById('close-ack-modal-btn');
    const cancelBtn = document.getElementById('cancel-ack-feedback-btn');
    const submitBtn = document.getElementById('submit-ack-feedback-btn');
    const correctionDetails = document.getElementById('ack-correction-details');
    const correctedFaultSelect = document.getElementById('ack-corrected-fault-code');

    // 1. 关闭/取消按钮
    const closeModal = () => modal.classList.add('hidden');
    closeBtn.addEventListener('click', closeModal);
    cancelBtn.addEventListener('click', closeModal);

    // 2. 动态填充 "修正故障" 下拉框
    // (复用 "手动提报" 表单的选项)
    const manualSelect = document.getElementById('manual-fault-code');
    if (manualSelect && correctedFaultSelect) {
        // 跳过第一个 "-- 请选择 --"
        for (let i = 1; i < manualSelect.options.length; i++) {
            const option = manualSelect.options[i].cloneNode(true);
            correctedFaultSelect.appendChild(option);
        }
    } else {
        console.warn("无法填充修正故障下拉框，未找到源或目标。");
    }

    // 3. 监听 "AI 误报" 单选按钮
    document.querySelectorAll('input[name="feedback-type"]').forEach(radio => {
        radio.addEventListener('change', (e) => {
            if (e.target.value === 'misreport') {
                correctionDetails.classList.remove('hidden');
            } else {
                correctionDetails.classList.add('hidden');
            }
        });
    });

    // 4. 提交按钮 - 核心逻辑
    submitBtn.addEventListener('click', () => {
        // a. 收集数据
        const userName = document.getElementById('ack-user-name').value;
        const feedbackType = document.querySelector('input[name="feedback-type"]:checked').value;
        const reportId = document.getElementById('ack-modal-report-id').value;

        // b. 校验
        if (!userName || userName.trim() === "") {
            alert("请输入您的工号或姓名！");
            return;
        }

        // c. 准备 payload
        const payload = {
            report_id: reportId,
            user: userName.trim(),
            feedback: feedbackType
        };

        // d. 如果是误报，添加额外信息
        if (feedbackType === 'misreport') {
            const correctedCode = correctedFaultSelect.value;
            if (!correctedCode) {
                alert("您选择了'AI 误报'，请选择正确的故障类型。");
                return;
            }
            payload.corrected_fault_code = correctedCode;
            payload.corrected_description = document.getElementById('ack-corrected-description').value.trim();
        } else {
            payload.corrected_fault_code = null;
            payload.corrected_description = null;
        }

        // e. 禁用按钮，显示加载
        submitBtn.disabled = true;
        submitBtn.innerText = '正在提交...';

        // f. 发送到后端
        if (socket && socket.connected) {
            console.log("正在发送告警确认 (V2):", payload);
            socket.emit('ack_alarm', payload);

            // 成功后关闭模态框
            // (注意：后端广播 'alarm_updated' 后，UI 会自动更新)
            closeModal();
        } else {
            alert("未连接到服务器，无法提交。");
            // 恢复按钮
            submitBtn.disabled = false;
            submitBtn.innerText = '提交确认';
        }
    });
}
// --- 【【【新增函数结束】】】 ---

// --- 【【【【【新增：动态可视化图表加载和绘制函数】】】】】 ---

// 1. 主加载函数 (由 setupNavigation 调用)
async function loadVisualizationCharts() {
    // 在图表容器中显示加载指示器
    const chartCanvases = [
        document.getElementById('confusionMatrixChart'),
        document.getElementById('trainingLossChart'),
        document.getElementById('rulFitChart'),
        document.getElementById('rulScatterChart')
    ];

    const loadingHTML = '<div class="flex items-center justify-center h-full"><i class="fas fa-spinner fa-spin text-3xl text-blue-400"></i><span class="ml-3">正在加载图表数据...</span></div>';

    // 找到 <canvas> 的父级 .p-4 容器
    const containers = chartCanvases.map(c => c.parentElement);
    containers.forEach(container => {
        container.innerHTML = loadingHTML;
    });

    try {
        // 并行获取所有图表数据
        const [matrixRes, lossRes, fitRes, scatterRes] = await Promise.all([
            fetch('/api/visualization/confusion_matrix.json'),
            fetch('/api/visualization/training_loss.json'),
            fetch('/api/visualization/rul_fit.json'),
            fetch('/api/visualization/rul_scatter.json')
        ]);

        // 检查所有响应是否成功
        if (!matrixRes.ok || !lossRes.ok || !fitRes.ok || !scatterRes.ok) {
            throw new Error('一个或多个图表数据文件加载失败。请检查 /static/data/ 目录。');
        }

        // 解析 JSON
        const matrixData = await matrixRes.json();
        const lossData = await lossRes.json();
        const fitData = await fitRes.json();
        const scatterData = await scatterRes.json();

        // 渲染图表 (替换加载指示器)
        initConfusionMatrixChart(containers[0], chartCanvases[0], matrixData);
        initTrainingLossChart(containers[1], chartCanvases[1], lossData);
        initRulFitChart(containers[2], chartCanvases[2], fitData);
        initRulScatterChart(containers[3], chartCanvases[3], scatterData);

    } catch (error) {
        console.error("加载可视化图表失败:", error);
        containers.forEach(container => {
            container.innerHTML = `<div class="flex items-center justify-center h-full text-red-400"><i class="fas fa-exclamation-triangle mr-3"></i><span>加载失败: ${error.message}</span></div>`;
        });
    }
}

// 辅助函数：清空容器并重新添加 canvas
function resetCanvasContainer(container, canvasElement) {
    container.innerHTML = '';
    container.appendChild(canvasElement);
}

// 2. 混淆矩阵 (需要 chartjs-chart-matrix 插件)
function initConfusionMatrixChart(container, canvas, data) {
    resetCanvasContainer(container, canvas);

    new Chart(canvas, {
        type: 'matrix',
        data: {
            datasets: [{
                label: '混淆矩阵',
                data: data.points, // e.g., {x: 'F001', y: 'F001', v: 500}
                backgroundColor: (ctx) => {
                    if (ctx.raw == null) return 'rgba(100, 100, 100, 0.1)';
                    const value = ctx.raw.v;
                    const max = data.max_value || 500;
                    // 热力图颜色: 值越高越蓝
                    const alpha = (value / max) * 0.9 + 0.1; // 0.1 到 1.0
                    return `rgba(59, 130, 246, ${alpha})`;
                },
                borderColor: 'rgba(255, 255, 255, 0.1)',
                borderWidth: 1,

                // --- 【【【【【修改开始】】】】】 ---
                // 增加对 chart.chartArea 的保护性检查
                width: ({ chart }) => {
                    const area = chart.chartArea;
                    if (!area) {
                        // 如果图表区域尚未定义 (例如在隐藏的选项卡中)
                        return 10; // 返回一个临时的默认值
                    }
                    return area.width / data.labels.length - 1;
                },
                height: ({ chart }) => {
                    const area = chart.chartArea;
                    if (!area) {
                        return 10; // 返回一个临时的默认值
                    }
                    return area.height / data.labels.length - 1;
                }
            }]
        },
        options: {
            maintainAspectRatio: false,
            plugins: {
                legend: { display: false },
                tooltip: {
                    callbacks: {
                        title: () => '',
                        label: (ctx) => [
                            `真实 (Y): ${ctx.raw.y}`,
                            `预测 (X): ${ctx.raw.x}`,
                            `数量: ${ctx.raw.v}`
                        ]
                    }
                }
            },
            scales: {
                x: {
                    type: 'category',
                    labels: data.labels,
                    ticks: { color: '#94a3b8' },
                    grid: { display: false }
                },
                y: {
                    type: 'category',
                    labels: data.labels,
                    offset: true,
                    ticks: { color: '#94a3b8' },
                    grid: { display: false }
                }
            }
        }
    });
}

// 3. 训练损失 (标准折线图)
function initTrainingLossChart(container, canvas, data) {
    resetCanvasContainer(container, canvas);

    new Chart(canvas, {
        type: 'line',
        data: {
            labels: data.epochs, // [1, 2, 3...]
            datasets: [
                {
                    label: '训练损失 (Training Loss)',
                    data: data.train_loss, // [0.5, 0.4...]
                    borderColor: '#38bdf8', // Blue
                    backgroundColor: 'rgba(56, 189, 248, 0.1)',
                    tension: 0.1,
                    pointRadius: 0
                },
                {
                    label: '验证损失 (Validation Loss)',
                    data: data.val_loss, // [0.6, 0.45...]
                    borderColor: '#facc15', // Yellow
                    backgroundColor: 'rgba(250, 204, 21, 0.1)',
                    tension: 0.1,
                    pointRadius: 0
                }
            ]
        },
        options: {
            maintainAspectRatio: false,
            scales: { x: { ticks: { color: '#94a3b8' }, grid: { color: '#334155' } }, y: { ticks: { color: '#94a3b8' }, grid: { color: '#334155' } } },
            plugins: { legend: { labels: { color: '#e2e8f0' } } }
        }
    });
}

// 4. RUL 拟合 (标准折线图)
function initRulFitChart(container, canvas, data) {
    resetCanvasContainer(container, canvas);

    new Chart(canvas, {
        type: 'line',
        data: {
            labels: data.cycles, // [1, 2, 3...]
            datasets: [
                {
                    label: '真实 RUL (True RUL)',
                    data: data.true_rul, // [150, 149...]
                    borderColor: '#38bdf8', // Blue
                    borderWidth: 2,
                    pointRadius: 0,
                    tension: 0.1
                },
                {
                    label: '预测 RUL (Forecast RUL)',
                    data: data.forecast_rul, // [148, 147...]
                    borderColor: '#f87171', // Red
                    borderDash: [5, 5],
                    borderWidth: 2,
                    pointRadius: 0,
                    tension: 0.1
                }
            ]
        },
        options: {
            maintainAspectRatio: false,
            scales: { x: { ticks: { color: '#94a3b8' }, grid: { color: '#334155' } }, y: { ticks: { color: '#94a3b8' }, grid: { color: '#334155' } } },
            plugins: { legend: { labels: { color: '#e2e8f0' } } }
        }
    });
}

// 5. RUL 散点图 (标准散点图)
function initRulScatterChart(container, canvas, data) {
    resetCanvasContainer(container, canvas);

    // 自动生成 y=x 参考线
    const maxVal = data.max_value || 150;
    const idealLine = [{ x: 0, y: 0 }, { x: maxVal, y: maxVal }];

    new Chart(canvas, {
        type: 'scatter',
        data: {
            datasets: [
                {
                    label: '预测 vs 真实',
                    data: data.points, // [{x: 150, y: 148}, ...]
                    backgroundColor: 'rgba(56, 189, 248, 0.5)',
                },
                { // (新增 y=x 参考线)
                    label: '理想情况 (y=x)',
                    data: idealLine,
                    type: 'line',
                    borderColor: '#f87171',
                    borderWidth: 2,
                    pointRadius: 0,
                    borderDash: [5, 5]
                }
            ]
        },
        options: {
            maintainAspectRatio: false,
            scales: {
                x: { type: 'linear', position: 'bottom', title: { display: true, text: 'True RUL', color: '#e2e8f0' }, ticks: { color: '#94a3b8' }, grid: { color: '#334155' } },
                y: { title: { display: true, text: 'Forecast RUL', color: '#e2e8f0' }, ticks: { color: '#94a3b8' }, grid: { color: '#334155' } }
            },
            plugins: { legend: { labels: { color: '#e2e8f0' } } }
        }
    });
}
// --- 【【【【【新增函数完毕】】】】】 ---

function setupTraceabilityControls() {
    const form = document.getElementById('trace-form');
    // 检查页面元素是否存在
    if (!form) return;

    const input = document.getElementById('trace-batch-id-input');
    const button = document.getElementById('trace-query-btn');
    const resultsContainer = document.getElementById('trace-results-container');
    const placeholder = document.getElementById('trace-placeholder');
    const productionResults = document.getElementById('trace-production-results');
    const deviceLogsResults = document.getElementById('trace-device-logs-results');

    form.addEventListener('submit', (e) => {
        e.preventDefault();
        const batchId = input.value.trim();
        if (!batchId) {
            alert('请选择一个批次号！');
            return;
        }

        if (!socket || !socket.connected) {
            alert('错误：未连接到服务器。');
            return;
        }

        // 1. 设置加载状态
        button.disabled = true;
        button.innerHTML = '<i class="fas fa-spinner fa-spin"></i>';
        if (placeholder) placeholder.classList.add('hidden');
        if (resultsContainer) resultsContainer.classList.add('hidden'); // 隐藏旧结果

        // 2. 显示带加载文本的结果区
        if (productionResults) productionResults.innerHTML = '<p class="text-gray-400">正在查询生产记录 (MES)...</p>';
        if (deviceLogsResults) deviceLogsResults.innerHTML = '<p class="text-gray-400">正在查询设备日志 (PdM)...</p>';
        if (resultsContainer) resultsContainer.classList.remove('hidden');

        // 3. 发送事件到后端
        socket.emit('get_traceability_report', { batch_id: batchId });
    });
}
// 【【【【【新增：渲染生产工序表格】】】】】
function renderProductionInfo(productionInfo) {
    const container = document.getElementById('trace-production-results');
    if (!productionInfo || productionInfo.length === 0) {
        container.innerHTML = '<p class="text-gray-400">未找到此批次的生产工序记录。</p>';
        return;
    }

    // 使用与历史记录页面相同的表格样式
    let tableHTML = `
            <table class="min-w-full divide-y divide-slate-600">
                <thead class="bg-slate-600/50">
                    <tr>
                        <th class="px-4 py-2 text-left text-xs font-medium text-gray-300 uppercase">工序名称</th>
                        
                        <th class="px-4 py-2 text-left text-xs font-medium text-gray-300 uppercase">产品名称 (来料)</th>
                        
                        <th class="px-4 py-2 text-left text-xs font-medium text-gray-300 uppercase">操作人员</th>
                        
                        <th class="px-4 py-2 text-left text-xs font-medium text-gray-300 uppercase">设备ID (MES)</th>
                        <th class="px-4 py-2 text-left text-xs font-medium text-gray-300 uppercase">开始时间</th>
                        <th class="px-4 py-2 text-left text-xs font-medium text-gray-300 uppercase">结束时间</th>
                    </tr>
                </thead>
                <tbody class="divide-y divide-slate-600">
        `;

    // 辅助函数：格式化后端传来的 ISO 8601 日期时间
    const formatISODate = (isoStr) => isoStr ? new Date(isoStr).toLocaleString('zh-CN', { hour12: false }) : 'N/A';

    for (const step of productionInfo) {
        tableHTML += `
                <tr class="hover:bg-slate-600/50">
                    <td class="px-4 py-2 whitespace-nowrap text-sm text-white">${step.process_name || 'N/A'}</td>
                    
                    <td class="px-4 py-2 whitespace-nowrap text-sm text-gray-300">${step.item_name || 'N/A'}</td>
                    
                    <td class="px-4 py-2 whitespace-nowrap text-sm text-gray-300">${step.operator_name || 'N/A'}</td>
                    
                    <td class="px-4 py-2 whitespace-nowrap text-sm text-gray-300">${step.equipment_id || 'N/A'}</td>
                    <td class="px-4 py-2 whitespace-nowrap text-sm text-gray-400">${formatISODate(step.start_time)}</td>
                    <td class="px-4 py-2 whitespace-nowrap text-sm text-gray-400">${formatISODate(step.end_time)}</td>
                </tr>
            `;
    }

    tableHTML += `</tbody></table>`;
    container.innerHTML = tableHTML;
}

// 【【【【【新增：渲染设备日志表格】】】】】
function renderDevicePdmLogs(deviceLogs) {
    const container = document.getElementById('trace-device-logs-results');
    if (!deviceLogs || deviceLogs.length === 0) {
        container.innerHTML = '<p class="text-gray-400">在工序执行期间，未记录到相关设备的 PdM 日志。</p>';
        return;
    }

    let tableHTML = `
            <table class="min-w-full divide-y divide-slate-600">
                <thead class="bg-slate-600/50">
                    <tr>
                        <th class="px-4 py-2 text-left text-xs font-medium text-gray-300 uppercase">时间</th>
                        <th class="px-4 py-2 text-left text-xs font-medium text-gray-300 uppercase">状态</th>
                        <th class="px-4 py-2 text-left text-xs font-medium text-gray-300 uppercase">故障代码</th>
                        <th class="px-4 py-2 text-left text-xs font-medium text-gray-300 uppercase">RMS</th>
                        <th class="px-4 py-2 text-left text-xs font-medium text-gray-300 uppercase">峭度</th>
                        <th class="px-4 py-2 text-left text-xs font-medium text-gray-300 uppercase">温度</th>
                    </tr>
                </thead>
                <tbody class="divide-y divide-slate-600">
        `;

    // 辅助函数：格式化后端传来的 Unix 时间戳
    const formatTimestamp = (ts) => ts ? new Date(ts * 1000).toLocaleString('zh-CN', { hour12: false }) : 'N/A';

    for (const log of deviceLogs) {
        const features = log.features || {}; // 后端传来的 features 已经是字典
        let statusClass = "text-gray-300";
        if (log.is_alarm) statusClass = "text-red-400 font-bold";
        else if (log.fault_code === 'LOW_CONF') statusClass = "text-yellow-400";

        tableHTML += `
                <tr class="hover:bg-slate-600/50">
                    <td class="px-4 py-2 whitespace-nowrap text-sm text-gray-400">${formatTimestamp(log.timestamp)}</td>
                    <td class="px-4 py-2 whitespace-nowrap text-sm ${statusClass}">${log.prediction || 'N/A'}</td>
                    <td class="px-4 py-2 whitespace-nowrap text-sm ${statusClass}">${log.fault_code || 'N/A'}</td>
                    <td class="px-4 py-2 whitespace-nowrap text-sm text-gray-300">${features.RMS ? (typeof features.RMS === 'number' ? features.RMS.toFixed(4) : features.RMS) : 'N/A'}</td>
                    <td class="px-4 py-2 whitespace-nowrap text-sm text-gray-300">${features.Kurtosis ? (typeof features.Kurtosis === 'number' ? features.Kurtosis.toFixed(4) : features.Kurtosis) : 'N/A'}</td>
                    <td class="px-4 py-2 whitespace-nowrap text-sm text-gray-300">${features.Temperature ? (typeof features.Temperature === 'number' ? features.Temperature.toFixed(2) + ' °C' : features.Temperature) : 'N/A'}</td>
                </tr>
            `;
    }

    tableHTML += `</tbody></table>`;
    container.innerHTML = tableHTML;
}
// 【【【【【新增函数结束】】】】】

// --- 【【【多设备支持：设备管理函数】】】 ---
/**
 * 更新设备选择器下拉菜单
 */
function updateDeviceSelector() {
    const selector = document.getElementById('device-selector');
    if (!selector) {
        console.error('设备选择器元素未找到');
        return;
    }

    // 保存当前选中的设备ID
    const currentSelected = currentDeviceID; // 【【【修复：优先使用 currentDeviceID (如来自URL)，而不是 DOM 的默认值】】】

    // 清空选项
    selector.innerHTML = '';

    // 添加设备选项
    if (deviceList.length > 0) {
        deviceList.forEach(device => {
            const option = document.createElement('option');
            option.value = device.device_id;
            const statusText = device.is_online ? '在线' : '离线';
            const statusIcon = device.is_online ? '🟢' : '🔴';
            option.textContent = `${device.device_id} ${statusIcon} ${statusText}`;
            selector.appendChild(option);
        });

        // 【【【强制添加：离线设备 DLS-004 ~ DLS-008】】】
        // 为了防止后端未重启导致列表不全，这里前端强制补充
        const manualOfflineDevices = ['DLS-004', 'DLS-005', 'DLS-006', 'DLS-007', 'DLS-008'];
        manualOfflineDevices.forEach(mDevId => {
            // 如果列表里已经有了，就不重复添加
            if (!deviceList.find(d => d.device_id === mDevId)) {
                const option = document.createElement('option');
                option.value = mDevId;
                option.textContent = `${mDevId} 🔴 (离线)`;
                selector.appendChild(option);
            }
        });
    } else {
        // 如果设备列表为空，至少添加当前设备（作为默认选项）
        const option = document.createElement('option');
        option.value = currentDeviceID;
        option.textContent = `${currentDeviceID} (等待设备列表...)`;
        selector.appendChild(option);
    }

    // 恢复选中的设备，如果不存在则选择第一个
    if (selector.querySelector(`option[value="${currentSelected}"]`)) {
        selector.value = currentSelected;
        if (currentSelected !== currentDeviceID) {
            currentDeviceID = currentSelected;
        }
    } else if (selector.options.length > 0) {
        // 如果当前选中的设备不在列表中，选择第一个
        selector.value = selector.options[0].value;
        const newDeviceID = selector.options[0].value;
        if (newDeviceID !== currentDeviceID) {
            currentDeviceID = newDeviceID;
            // 如果切换了设备，加载新设备的数据
            loadDeviceDataFromCache(currentDeviceID);
        }
    }

    // 更新当前设备ID显示
    updateCurrentDeviceDisplay();

    console.log('设备选择器已更新，当前设备:', currentDeviceID, '设备列表:', deviceList.map(d => d.device_id));
}

/**
 * 更新当前设备ID显示
 */
function updateCurrentDeviceDisplay() {
    // 更新顶部设备ID显示
    const deviceIdElement = document.getElementById('current-device-id');
    if (deviceIdElement) {
        deviceIdElement.textContent = currentDeviceID;
    }

    // 【【【多设备支持：更新实时特征值标题中的设备ID】】】
    const deviceFeaturesIdElement = document.getElementById('device-features-id');
    if (deviceFeaturesIdElement) {
        deviceFeaturesIdElement.textContent = currentDeviceID;
    }

    // 【【【多设备支持：更新AI助手中的设备ID】】】
    const aiDeviceIdElement = document.getElementById('ai-device-id');
    if (aiDeviceIdElement) {
        aiDeviceIdElement.textContent = currentDeviceID;
    }
}

/**
 * 切换设备
 */
function switchDevice(newDeviceID) {
    if (newDeviceID === currentDeviceID) return;

    currentDeviceID = newDeviceID;
    updateCurrentDeviceDisplay();

    // 从缓存中加载设备数据
    loadDeviceDataFromCache(newDeviceID);

    // 更新所有相关API调用中的设备ID
    refreshDeviceData();
}

/**
 * 从缓存加载设备数据
 */
function loadDeviceDataFromCache(deviceID) {
    console.log('加载设备数据从缓存:', deviceID, deviceDataCache[deviceID]);

    const cached = deviceDataCache[deviceID];
    if (!cached || (!cached.data && !cached.rul)) {
        // 没有缓存数据，清空显示
        if (valueRms) valueRms.innerText = '---';
        if (valueKurtosis) valueKurtosis.innerText = '---';
        if (valueTemp) valueTemp.innerText = '---';
        if (valueVoltage) valueVoltage.innerText = '---';

        // 清空状态横幅
        if (statusText) statusText.innerText = '等待数据...';
        if (statusConfidence) statusConfidence.innerText = '';

        // 清空诊断面板
        if (diagnosisList) {
            diagnosisList.innerHTML = '';
            if (diagnosisPlaceholder) {
                diagnosisPlaceholder.classList.remove('hidden');
                diagnosisPlaceholder.textContent = '暂无数据。';
            }
        }

        // 隐藏警报和健康卡片
        if (alarmCard) alarmCard.classList.add('hidden');
        if (healthyCard) healthyCard.classList.remove('hidden');

        // 清空RUL显示
        if (rulValue) rulValue.innerText = '---';
        if (healthPercent) healthPercent.innerText = 'N/A';
        if (healthBar) healthBar.style.width = '0%';
        if (rulStatusText) rulStatusText.textContent = '注：RUL预测模块等待数据接入。';

        return;
    }

    // 加载SVM诊断数据
    if (cached.data) {
        const data = cached.data;
        const features = data.features || {};

        // 更新特征值
        if (valueRms && features.RMS !== undefined) animateTextValue(valueRms, features.RMS, 4);
        if (valueKurtosis && features.Kurtosis !== undefined) animateTextValue(valueKurtosis, features.Kurtosis, 4);
        if (valueTemp && features.Temperature !== undefined) animateTextValue(valueTemp, features.Temperature, 2);
        if (valueVoltage && features.Voltage !== undefined) animateTextValue(valueVoltage, features.Voltage, 2);

        // 更新状态横幅
        updateStatusBanner(data.prediction, data.score, data.is_alarm, data.fault_code);

        // 更新诊断面板
        updateDiagnosisPanel(
            features,
            data.prediction,
            data.score,
            data.suggestions || [],
            data.is_alarm,
            data.fault_code
        );
    }

    // 加载RUL数据
    if (cached.rul) {
        const rulData = cached.rul;
        const { rul, status } = rulData;

        // 使用与rul_prediction事件相同的逻辑更新RUL显示
        const MAX_RUL_FOR_HEALTH_BAR = 150;

        if (rul !== null && rul !== undefined) {
            // 更新 RUL 数值
            const rulFormatted = Math.max(0, rul).toFixed(0);
            if (rulValue) animateTextValue(rulValue, rulFormatted, 0);

            // 计算并更新健康度百分比
            let healthPct = (rul / MAX_RUL_FOR_HEALTH_BAR) * 100;
            healthPct = Math.max(0, Math.min(100, healthPct));

            if (healthPercent) animateTextValue(healthPercent, healthPct, 1, '%');
            if (healthBar) {
                healthBar.style.width = `${healthPct.toFixed(1)}%`;

                // 根据健康度改变进度条颜色
                healthBar.classList.remove('bg-blue-500', 'bg-yellow-500', 'bg-red-500');
                if (healthPct >= 60) {
                    healthBar.classList.add('bg-blue-500');
                } else if (healthPct >= 30) {
                    healthBar.classList.add('bg-yellow-500');
                } else {
                    healthBar.classList.add('bg-red-500');
                }
            }

            if (rulStatusText) rulStatusText.textContent = `状态: ${status || '预测完成'}`;
        } else {
            if (rulValue) rulValue.innerText = '---';
            if (healthPercent) healthPercent.innerText = 'N/A';
            if (healthBar) healthBar.style.width = '0%';
            if (rulStatusText) rulStatusText.textContent = `状态: ${status || '等待数据'}`;
        }
    }
}

/**
 * 刷新设备数据（重新请求）
 */
function refreshDeviceData() {
    // 可以在这里触发数据刷新，例如重新请求历史数据等
    // 实时数据会自动通过WebSocket更新

    // 刷新设备列表
    if (socket && socket.connected) {
        socket.emit('get_device_list');
    }
}

/**
 * 更新设备在线状态（用于实时更新设备选择器显示）
 */
function updateDeviceOnlineStatus(deviceID, isOnline) {
    const device = deviceList.find(d => d.device_id === deviceID);
    if (device) {
        device.is_online = isOnline;
        device.last_update = Date.now() / 1000;
        // 更新设备选择器显示
        updateDeviceSelector();
    }
}

/**
 * 定期刷新设备列表（每30秒）
 */
function startDeviceListRefresh() {
    setInterval(() => {
        if (socket && socket.connected) {
            socket.emit('get_device_list');
        }
    }, 30000); // 30秒刷新一次
}

/**
 * 设置设备选择器事件监听
 */
function setupDeviceSelector() {
    const selector = document.getElementById('device-selector');
    if (!selector) {
        console.error('设备选择器元素未找到');
        return;
    }

    // 添加change事件监听器
    selector.addEventListener('change', (e) => {
        const newDeviceID = e.target.value;
        console.log('切换设备:', newDeviceID);
        switchDevice(newDeviceID);
    });

    // 注意：设备列表的获取应该在socket连接后，所以在这里不调用
    // 设备列表获取在 socket.on('connect') 中处理
}
// --- 【【【多设备支持函数结束】】】 ---
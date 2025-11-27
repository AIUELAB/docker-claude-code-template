/**
 * YouTube API Quota Dashboard - フロントエンドロジック
 */

// グローバル変数
let charts = {};
let eventSource = null;

// =============================================================================
// 初期化
// =============================================================================

document.addEventListener('DOMContentLoaded', () => {
    console.log('📊 Dashboard初期化中...');

    // 初回データ読み込み
    loadAllData();

    // リアルタイム更新開始
    startRealtimeUpdates();

    // 更新ボタンイベント
    document.getElementById('refreshBtn').addEventListener('click', () => {
        loadAllData();
    });

    console.log('✅ Dashboard初期化完了');
});

// =============================================================================
// データ読み込み
// =============================================================================

async function loadAllData() {
    console.log('🔄 データ読み込み中...');

    try {
        // 並列リクエスト
        const [statistics, predictions, performance, anomalies, channelRoi] = await Promise.all([
            fetch('/api/statistics').then(r => r.json()),
            fetch('/api/predictions').then(r => r.json()),
            fetch('/api/performance').then(r => r.json()),
            fetch('/api/anomalies').then(r => r.json()),
            fetch('/api/channels/roi').then(r => r.json()).catch(e => {
                console.warn('チャンネルROIデータの取得に失敗しました:', e);
                return { roi: {} };
            }),
        ]);

        // データ更新
        updateStatCards(statistics, predictions, anomalies);
        updateCharts(statistics, performance, predictions, channelRoi);
        updateRecommendations(predictions);
        updateAnomalyDetails(anomalies);

        // 最終更新時刻
        document.getElementById('lastUpdated').textContent = new Date().toLocaleString('ja-JP');

        console.log('✅ データ読み込み完了');
    } catch (error) {
        console.error('❌ データ読み込みエラー:', error);
    }
}

// =============================================================================
// 統計カード更新
// =============================================================================

function updateStatCards(statistics, predictions, anomalies) {
    const currentStats = statistics.current_stats || {};
    const dailyPrediction = predictions.daily_prediction || {};
    const anomalySummary = anomalies.rate_limit_risks || {};

    // Quota使用率
    const usagePercentage = currentStats.usage_percentage || 0;
    document.getElementById('usagePercentage').textContent = `${usagePercentage.toFixed(1)}%`;
    document.getElementById('usageDetail').textContent =
        `${currentStats.quota_used || 0} / ${currentStats.quota_limit || 10000} units`;

    // カード色変更
    const quotaCard = document.getElementById('quotaCard');
    if (usagePercentage >= 95) {
        quotaCard.className = 'danger-card';
    } else if (usagePercentage >= 85) {
        quotaCard.className = 'warning-card';
    } else {
        quotaCard.className = 'stat-card';
    }

    // 本日の操作回数
    document.getElementById('operationsToday').textContent = currentStats.operations_today || 0;

    // 予測使用量
    const predictedUsage = dailyPrediction.predicted_daily_usage || 0;
    document.getElementById('predictedUsage').textContent = predictedUsage.toLocaleString();
    document.getElementById('predictionDetail').textContent =
        `${dailyPrediction.predicted_usage_percentage || 0}% 予測`;

    // 予測カード色変更
    const predictionCard = document.getElementById('predictionCard');
    if (dailyPrediction.will_exceed_limit) {
        predictionCard.className = 'danger-card';
    } else if (dailyPrediction.predicted_usage_percentage >= 85) {
        predictionCard.className = 'warning-card';
    } else {
        predictionCard.className = 'stat-card';
    }

    // 異常検出
    const totalAnomalies = (anomalies.usage_spikes?.length || 0) +
                          (anomalies.unusual_operations?.length || 0) +
                          (anomalies.failed_operations?.length || 0) +
                          (anomalies.quota_waste?.length || 0);

    document.getElementById('anomalyCount').textContent = totalAnomalies;

    // 異常カード色変更
    const anomalyCard = document.getElementById('anomalyCard');
    const riskLevel = anomalySummary.risk_level || 'low';
    if (riskLevel === 'critical' || totalAnomalies > 10) {
        anomalyCard.className = 'danger-card';
    } else if (riskLevel === 'high' || totalAnomalies > 5) {
        anomalyCard.className = 'warning-card';
    } else {
        anomalyCard.className = 'success-card';
    }
}

// =============================================================================
// チャート更新
// =============================================================================

function updateCharts(statistics, performance, predictions, channelRoi) {
    // 1. Quota使用トレンド
    updateUsageTrendChart(statistics.trend_analysis || {});

    // 2. 操作別内訳
    updateOperationBreakdownChart(statistics.operation_breakdown || {});

    // 3. チャンネル別ROI - 専用エンドポイントを優先
    updateChannelRoiChart((channelRoi && channelRoi.roi) || performance.channel_roi || {});

    // 4. 時間帯別使用量
    updateHourlyUsageChart(statistics.hourly_usage || {});
}

function updateUsageTrendChart(trendData) {
    const ctx = document.getElementById('usageTrendChart');

    if (charts.usageTrend) {
        charts.usageTrend.destroy();
    }

    charts.usageTrend = new Chart(ctx, {
        type: 'line',
        data: {
            labels: ['現在', '6h後', '12h後', '18h後', '24h後'],
            datasets: [{
                label: 'Quota使用量 (予測)',
                data: [
                    trendData.quota_used_in_period || 0,
                    (trendData.avg_quota_per_hour || 0) * 6,
                    (trendData.avg_quota_per_hour || 0) * 12,
                    (trendData.avg_quota_per_hour || 0) * 18,
                    trendData.projected_daily_usage || 0,
                ],
                borderColor: 'rgb(59, 130, 246)',
                backgroundColor: 'rgba(59, 130, 246, 0.1)',
                tension: 0.3,
            }, {
                label: 'Quota上限',
                data: [10000, 10000, 10000, 10000, 10000],
                borderColor: 'rgb(239, 68, 68)',
                borderDash: [5, 5],
                fill: false,
            }],
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: { display: true },
            },
            scales: {
                y: { beginAtZero: true },
            },
        },
    });
}

function updateOperationBreakdownChart(operationBreakdown) {
    const ctx = document.getElementById('operationBreakdownChart');

    if (charts.operationBreakdown) {
        charts.operationBreakdown.destroy();
    }

    const operations = Object.keys(operationBreakdown);
    const costs = operations.map(op => operationBreakdown[op].total_cost);
    const counts = operations.map(op => operationBreakdown[op].count);

    charts.operationBreakdown = new Chart(ctx, {
        type: 'doughnut',
        data: {
            labels: operations,
            datasets: [{
                label: 'コスト (units)',
                data: costs,
                backgroundColor: [
                    'rgba(59, 130, 246, 0.8)',
                    'rgba(16, 185, 129, 0.8)',
                    'rgba(245, 158, 11, 0.8)',
                    'rgba(239, 68, 68, 0.8)',
                    'rgba(139, 92, 246, 0.8)',
                ],
            }],
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: { position: 'bottom' },
                tooltip: {
                    callbacks: {
                        label: (context) => {
                            const index = context.dataIndex;
                            return `${context.label}: ${costs[index]} units (${counts[index]}回)`;
                        },
                    },
                },
            },
        },
    });
}

function updateChannelRoiChart(channelRoi) {
    const ctx = document.getElementById('channelRoiChart');

    if (charts.channelRoi) {
        charts.channelRoi.destroy();
    }

    const channels = Object.keys(channelRoi).slice(0, 10); // 上位10件
    const roiScores = channels.map(ch => channelRoi[ch].roi_score);
    const colors = roiScores.map(score => {
        if (score >= 5) return 'rgba(16, 185, 129, 0.8)';
        if (score >= 2) return 'rgba(245, 158, 11, 0.8)';
        return 'rgba(239, 68, 68, 0.8)';
    });

    charts.channelRoi = new Chart(ctx, {
        type: 'bar',
        data: {
            labels: channels.map(ch => ch.length > 20 ? ch.substring(0, 20) + '...' : ch),
            datasets: [{
                label: 'ROIスコア',
                data: roiScores,
                backgroundColor: colors,
            }],
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            indexAxis: 'y',
            plugins: {
                legend: { display: false },
            },
            scales: {
                x: { beginAtZero: true },
            },
        },
    });
}

function updateHourlyUsageChart(hourlyUsage) {
    const ctx = document.getElementById('hourlyUsageChart');

    if (charts.hourlyUsage) {
        charts.hourlyUsage.destroy();
    }

    const hours = Array.from({ length: 24 }, (_, i) => i);
    const usage = hours.map(h => hourlyUsage[h] || 0);

    charts.hourlyUsage = new Chart(ctx, {
        type: 'bar',
        data: {
            labels: hours.map(h => `${h}:00`),
            datasets: [{
                label: 'Quota使用量 (units)',
                data: usage,
                backgroundColor: 'rgba(59, 130, 246, 0.8)',
            }],
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: { display: false },
            },
            scales: {
                y: { beginAtZero: true },
            },
        },
    });
}

// =============================================================================
// 推奨事項更新
// =============================================================================

function updateRecommendations(predictions) {
    const recommendations = predictions.recommendations || [];
    const container = document.getElementById('recommendationsList');

    if (recommendations.length === 0) {
        container.innerHTML = '<p class="text-gray-500">推奨事項はありません</p>';
        return;
    }

    const html = recommendations.map(rec => {
        const levelColors = {
            'critical': 'bg-red-100 text-red-800 border-red-300',
            'warning': 'bg-yellow-100 text-yellow-800 border-yellow-300',
            'info': 'bg-blue-100 text-blue-800 border-blue-300',
            'success': 'bg-green-100 text-green-800 border-green-300',
        };
        const colorClass = levelColors[rec.level] || levelColors['info'];

        return `
            <div class="border-l-4 p-4 ${colorClass}">
                <p class="font-bold">${rec.message}</p>
                <p class="text-sm mt-1">→ ${rec.action}</p>
            </div>
        `;
    }).join('');

    container.innerHTML = html;
}

// =============================================================================
// 異常検出詳細更新
// =============================================================================

function updateAnomalyDetails(anomalies) {
    const container = document.getElementById('anomalyDetailsList');
    const riskData = anomalies.rate_limit_risks || {};

    let html = `
        <div class="border-l-4 p-4 ${getRiskColorClass(riskData.risk_level)}">
            <p class="font-bold">レート制限リスク: ${riskData.risk_level?.toUpperCase() || 'UNKNOWN'}</p>
            <p class="text-sm mt-1">${riskData.message || 'データなし'}</p>
            <p class="text-sm mt-1">残り: ${riskData.quota_remaining || 0} units (${riskData.usage_percentage || 0}% 使用中)</p>
        </div>
    `;

    // 使用量急増
    const spikes = anomalies.usage_spikes || [];
    if (spikes.length > 0) {
        html += `
            <div class="border-l-4 p-4 bg-orange-100 text-orange-800 border-orange-300">
                <p class="font-bold">⚡ 使用量急増: ${spikes.length}件検出</p>
                <ul class="text-sm mt-1 list-disc list-inside">
                    ${spikes.slice(0, 3).map(s => `
                        <li>${s.hour}:00 - ${s.usage} units (平均の${s.spike_ratio}倍)</li>
                    `).join('')}
                </ul>
            </div>
        `;
    }

    // Quota無駄遣い
    const waste = anomalies.quota_waste || [];
    if (waste.length > 0) {
        html += `
            <div class="border-l-4 p-4 bg-yellow-100 text-yellow-800 border-yellow-300">
                <p class="font-bold">💸 Quota無駄遣い: ${waste.length}件検出</p>
                <ul class="text-sm mt-1 list-disc list-inside">
                    ${waste.slice(0, 3).map(w => `
                        <li>${w.channel}: ${w.total_cost} units (${w.search_count}回検索)</li>
                    `).join('')}
                </ul>
            </div>
        `;
    }

    // 異常なし
    if (spikes.length === 0 && waste.length === 0 && riskData.risk_level === 'low') {
        html += `
            <div class="border-l-4 p-4 bg-green-100 text-green-800 border-green-300">
                <p class="font-bold">✅ 異常は検出されていません</p>
                <p class="text-sm mt-1">すべてのシステムが正常に動作しています。</p>
            </div>
        `;
    }

    container.innerHTML = html;
}

function getRiskColorClass(riskLevel) {
    const colorMap = {
        'critical': 'bg-red-100 text-red-800 border-red-300',
        'high': 'bg-orange-100 text-orange-800 border-orange-300',
        'medium': 'bg-yellow-100 text-yellow-800 border-yellow-300',
        'low': 'bg-green-100 text-green-800 border-green-300',
    };
    return colorMap[riskLevel] || colorMap['low'];
}

// =============================================================================
// リアルタイム更新 (Server-Sent Events)
// =============================================================================

function startRealtimeUpdates() {
    // 既存の接続を閉じる
    if (eventSource) {
        eventSource.close();
    }

    // SSE接続
    eventSource = new EventSource('/api/stream');

    eventSource.onmessage = (event) => {
        try {
            const data = JSON.parse(event.data);
            console.log('📡 リアルタイム更新受信:', data);

            // データ更新（部分更新）
            if (data.current_stats) {
                // 統計カードのみ更新
                updateStatCards(
                    { current_stats: data.current_stats },
                    { daily_prediction: data.daily_prediction || {} },
                    data.anomaly_summary || {}
                );
            }

            // 最終更新時刻
            document.getElementById('lastUpdated').textContent =
                new Date(data.timestamp).toLocaleString('ja-JP');

        } catch (error) {
            console.error('❌ SSEデータ解析エラー:', error);
        }
    };

    eventSource.onerror = (error) => {
        console.error('❌ SSE接続エラー:', error);
        eventSource.close();

        // 60秒後に再接続
        setTimeout(() => {
            console.log('🔄 SSE再接続中...');
            startRealtimeUpdates();
        }, 60000);
    };

    console.log('✅ リアルタイム更新開始');
}

// =============================================================================
// クリーンアップ
// =============================================================================

window.addEventListener('beforeunload', () => {
    if (eventSource) {
        eventSource.close();
    }
});

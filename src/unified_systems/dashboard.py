#!/usr/bin/env python3
"""
Web Dashboard for UnifiedFailureDatabase

Interactive web dashboard providing:
- Real-time failure monitoring
- Search and filtering interface
- Time-series visualizations
- Statistics and charts
- ML cluster visualization
- Export capabilities
"""

import logging
from datetime import datetime, timedelta

from fastapi import FastAPI
from fastapi.responses import HTMLResponse

from .failure_database import (
    FailureSeverity,
    ResolutionStatus,
    SourceSystem,
    UnifiedFailureDatabase,
    get_database,
)
from .ml_classifier import FailurePatternClassifier
from .search_engine import SearchQuery, UnifiedSearchEngine

logger = logging.getLogger(__name__)

# FastAPI app
app = FastAPI(
    title="UnifiedFailureDatabase Dashboard",
    description="Interactive dashboard for failure tracking and analysis",
    version="1.0.0",
)

# Global instances
_database: UnifiedFailureDatabase | None = None
_search_engine: UnifiedSearchEngine | None = None
_classifier: FailurePatternClassifier | None = None


def get_db() -> UnifiedFailureDatabase:
    """Get database instance"""
    global _database
    if _database is None:
        _database = get_database()
    return _database


def get_search() -> UnifiedSearchEngine:
    """Get search engine instance"""
    global _search_engine
    if _search_engine is None:
        _search_engine = UnifiedSearchEngine(get_db())
    return _search_engine


def get_classifier() -> FailurePatternClassifier:
    """Get classifier instance"""
    global _classifier
    if _classifier is None:
        _classifier = FailurePatternClassifier(get_db())
    return _classifier


# ============================================
# Dashboard Endpoints
# ============================================


@app.get("/", response_class=HTMLResponse)
async def dashboard_home():
    """Dashboard home page"""
    html_content = """
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>UnifiedFailureDatabase Dashboard</title>
        <script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.0/dist/chart.umd.min.js"></script>
        <style>
            * {
                margin: 0;
                padding: 0;
                box-sizing: border-box;
            }

            body {
                font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
                background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                min-height: 100vh;
                padding: 20px;
            }

            .container {
                max-width: 1400px;
                margin: 0 auto;
            }

            .header {
                background: white;
                padding: 30px;
                border-radius: 10px;
                box-shadow: 0 10px 30px rgba(0,0,0,0.1);
                margin-bottom: 30px;
            }

            h1 {
                color: #667eea;
                margin-bottom: 10px;
                font-size: 2.5em;
            }

            .subtitle {
                color: #666;
                font-size: 1.1em;
            }

            .stats-grid {
                display: grid;
                grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
                gap: 20px;
                margin-bottom: 30px;
            }

            .stat-card {
                background: white;
                padding: 25px;
                border-radius: 10px;
                box-shadow: 0 5px 15px rgba(0,0,0,0.1);
                transition: transform 0.3s;
            }

            .stat-card:hover {
                transform: translateY(-5px);
            }

            .stat-label {
                color: #999;
                font-size: 0.9em;
                text-transform: uppercase;
                letter-spacing: 1px;
                margin-bottom: 10px;
            }

            .stat-value {
                font-size: 2.5em;
                font-weight: bold;
                color: #667eea;
            }

            .content-grid {
                display: grid;
                grid-template-columns: 2fr 1fr;
                gap: 20px;
                margin-bottom: 30px;
            }

            .card {
                background: white;
                padding: 25px;
                border-radius: 10px;
                box-shadow: 0 5px 15px rgba(0,0,0,0.1);
            }

            .card h2 {
                color: #333;
                margin-bottom: 20px;
                padding-bottom: 10px;
                border-bottom: 2px solid #667eea;
            }

            .search-box {
                width: 100%;
                padding: 15px;
                border: 2px solid #ddd;
                border-radius: 5px;
                font-size: 1em;
                margin-bottom: 15px;
            }

            .search-box:focus {
                outline: none;
                border-color: #667eea;
            }

            .filter-group {
                display: flex;
                gap: 10px;
                flex-wrap: wrap;
                margin-bottom: 15px;
            }

            .filter-group select {
                padding: 10px;
                border: 2px solid #ddd;
                border-radius: 5px;
                background: white;
            }

            .btn {
                padding: 12px 24px;
                border: none;
                border-radius: 5px;
                font-size: 1em;
                cursor: pointer;
                transition: all 0.3s;
            }

            .btn-primary {
                background: #667eea;
                color: white;
            }

            .btn-primary:hover {
                background: #5568d3;
            }

            .btn-secondary {
                background: #f3f4f6;
                color: #333;
            }

            .btn-secondary:hover {
                background: #e5e7eb;
            }

            .failure-list {
                list-style: none;
                max-height: 500px;
                overflow-y: auto;
            }

            .failure-item {
                padding: 15px;
                border: 1px solid #eee;
                border-radius: 5px;
                margin-bottom: 10px;
                transition: all 0.3s;
            }

            .failure-item:hover {
                border-color: #667eea;
                box-shadow: 0 2px 10px rgba(102,126,234,0.1);
            }

            .failure-header {
                display: flex;
                justify-content: space-between;
                align-items: center;
                margin-bottom: 10px;
            }

            .failure-type {
                font-weight: bold;
                color: #333;
            }

            .badge {
                padding: 5px 10px;
                border-radius: 3px;
                font-size: 0.8em;
                font-weight: bold;
                text-transform: uppercase;
            }

            .badge-critical { background: #ef4444; color: white; }
            .badge-high { background: #f97316; color: white; }
            .badge-medium { background: #eab308; color: white; }
            .badge-low { background: #22c55e; color: white; }
            .badge-info { background: #3b82f6; color: white; }

            .failure-description {
                color: #666;
                font-size: 0.9em;
                margin-bottom: 5px;
            }

            .failure-meta {
                display: flex;
                gap: 15px;
                font-size: 0.8em;
                color: #999;
            }

            .chart-container {
                height: 300px;
                position: relative;
            }

            .chart-container canvas {
                max-height: 300px;
            }

            .loading {
                text-align: center;
                padding: 40px;
                color: #999;
            }

            .empty-state {
                text-align: center;
                padding: 40px;
                color: #999;
            }

            @keyframes spin {
                0% { transform: rotate(0deg); }
                100% { transform: rotate(360deg); }
            }

            .spinner {
                border: 4px solid #f3f3f3;
                border-top: 4px solid #667eea;
                border-radius: 50%;
                width: 40px;
                height: 40px;
                animation: spin 1s linear infinite;
                margin: 20px auto;
            }

            /* WebSocket Status Indicator */
            .ws-status {
                position: fixed;
                top: 20px;
                right: 20px;
                background: white;
                padding: 10px 20px;
                border-radius: 20px;
                box-shadow: 0 5px 15px rgba(0,0,0,0.1);
                display: flex;
                align-items: center;
                gap: 10px;
                font-size: 0.9em;
                z-index: 1000;
            }

            .ws-indicator {
                width: 10px;
                height: 10px;
                border-radius: 50%;
                animation: pulse 2s infinite;
            }

            .ws-indicator.connected { background: #22c55e; }
            .ws-indicator.disconnected { background: #ef4444; animation: none; }
            .ws-indicator.connecting { background: #eab308; }

            @keyframes pulse {
                0%, 100% { opacity: 1; }
                50% { opacity: 0.5; }
            }

            /* New Failure Notification */
            .notification {
                position: fixed;
                top: 80px;
                right: 20px;
                background: white;
                padding: 15px 20px;
                border-radius: 5px;
                box-shadow: 0 5px 20px rgba(0,0,0,0.2);
                max-width: 400px;
                z-index: 1000;
                animation: slideIn 0.3s ease-out;
                border-left: 4px solid #667eea;
            }

            @keyframes slideIn {
                from { transform: translateX(100%); opacity: 0; }
                to { transform: translateX(0); opacity: 1; }
            }

            .notification-header {
                font-weight: bold;
                margin-bottom: 5px;
                color: #667eea;
            }

            .notification-body {
                font-size: 0.9em;
                color: #666;
            }
        </style>
    </head>
    <body>
        <div class="container">
            <!-- WebSocket Status Indicator -->
            <div class="ws-status">
                <div class="ws-indicator disconnected" id="wsIndicator"></div>
                <span id="wsStatus">Connecting...</span>
            </div>

            <div class="header">
                <h1>🔍 UnifiedFailureDatabase Dashboard</h1>
                <p class="subtitle">Unified failure tracking across KAIROS, RCA-Kaizen, and PDCA Guardian</p>
            </div>

            <div class="stats-grid" id="statsGrid">
                <div class="stat-card">
                    <div class="stat-label">Total Failures</div>
                    <div class="stat-value" id="totalFailures">-</div>
                </div>
                <div class="stat-card">
                    <div class="stat-label">Unresolved</div>
                    <div class="stat-value" id="unresolvedFailures">-</div>
                </div>
                <div class="stat-card">
                    <div class="stat-label">Recent (24h)</div>
                    <div class="stat-value" id="recentFailures">-</div>
                </div>
                <div class="stat-card">
                    <div class="stat-label">Critical</div>
                    <div class="stat-value" id="criticalFailures">-</div>
                </div>
            </div>

            <div class="content-grid">
                <div class="card">
                    <h2>Search & Filter</h2>
                    <input type="text" class="search-box" id="searchBox" placeholder="Search failures...">

                    <div class="filter-group">
                        <select id="sourceFilter">
                            <option value="">All Sources</option>
                            <option value="kairos">KAIROS</option>
                            <option value="rca_kaizen">RCA-Kaizen</option>
                            <option value="pdca_guardian">PDCA Guardian</option>
                        </select>

                        <select id="severityFilter">
                            <option value="">All Severities</option>
                            <option value="critical">Critical</option>
                            <option value="high">High</option>
                            <option value="medium">Medium</option>
                            <option value="low">Low</option>
                        </select>

                        <select id="statusFilter">
                            <option value="">All Statuses</option>
                            <option value="pending">Pending</option>
                            <option value="investigating">Investigating</option>
                            <option value="resolved">Resolved</option>
                            <option value="ignored">Ignored</option>
                        </select>

                        <button class="btn btn-primary" onclick="searchFailures()">Search</button>
                        <button class="btn btn-secondary" onclick="resetFilters()">Reset</button>
                    </div>

                    <div id="searchResults">
                        <div class="loading">
                            <div class="spinner"></div>
                            <p>Loading failures...</p>
                        </div>
                    </div>
                </div>

                <div class="card">
                    <h2>System Overview</h2>
                    <div class="chart-container">
                        <canvas id="systemChart"></canvas>
                    </div>
                </div>
            </div>

            <div class="content-grid">
                <div class="card">
                    <h2>Severity Distribution</h2>
                    <div class="chart-container">
                        <canvas id="severityChart"></canvas>
                    </div>
                </div>

                <div class="card">
                    <h2>Top Failure Types</h2>
                    <div class="chart-container">
                        <canvas id="topTypesChart"></canvas>
                    </div>
                </div>
            </div>
        </div>

        <script>
            let allFailures = [];
            let statistics = {};
            let charts = {};
            let ws = null;
            let wsReconnectInterval = null;
            let wsConnected = false;

            // ============================================
            // WebSocket Management
            // ============================================

            function connectWebSocket() {
                try {
                    // Connect to API server WebSocket
                    ws = new WebSocket('ws://localhost:8100/ws');

                    ws.onopen = () => {
                        console.log('✅ WebSocket connected');
                        wsConnected = true;
                        updateWSStatus('connected', 'Connected');

                        // Clear reconnect interval if exists
                        if (wsReconnectInterval) {
                            clearInterval(wsReconnectInterval);
                            wsReconnectInterval = null;
                        }

                        // Subscribe to updates
                        ws.send(JSON.stringify({ type: 'subscribe' }));
                    };

                    ws.onmessage = (event) => {
                        try {
                            const data = JSON.parse(event.data);
                            handleWebSocketMessage(data);
                        } catch (error) {
                            console.error('Error parsing WebSocket message:', error);
                        }
                    };

                    ws.onerror = (error) => {
                        console.error('❌ WebSocket error:', error);
                        updateWSStatus('disconnected', 'Error');
                    };

                    ws.onclose = () => {
                        console.log('🔌 WebSocket disconnected');
                        wsConnected = false;
                        updateWSStatus('disconnected', 'Disconnected');

                        // Attempt to reconnect every 5 seconds
                        if (!wsReconnectInterval) {
                            wsReconnectInterval = setInterval(() => {
                                console.log('🔄 Attempting to reconnect...');
                                updateWSStatus('connecting', 'Reconnecting...');
                                connectWebSocket();
                            }, 5000);
                        }
                    };

                } catch (error) {
                    console.error('Failed to create WebSocket:', error);
                    updateWSStatus('disconnected', 'Connection Failed');
                }
            }

            function updateWSStatus(status, text) {
                const indicator = document.getElementById('wsIndicator');
                const statusText = document.getElementById('wsStatus');

                indicator.className = `ws-indicator ${status}`;
                statusText.textContent = text;
            }

            function handleWebSocketMessage(data) {
                console.log('📨 WebSocket message:', data.type);

                switch (data.type) {
                    case 'connection_established':
                        console.log('Connection established:', data.client_id);
                        break;

                    case 'new_failure':
                        handleNewFailure(data.failure);
                        break;

                    case 'statistics_update':
                        handleStatisticsUpdate(data.statistics);
                        break;

                    case 'failure_resolved':
                        handleFailureResolved(data.failure_id, data.resolved_at);
                        break;

                    case 'heartbeat':
                        // Heartbeat received, connection is alive
                        break;

                    case 'subscription_confirmed':
                        console.log('✓ Subscription confirmed');
                        break;

                    default:
                        console.warn('Unknown message type:', data.type);
                }
            }

            function handleNewFailure(failure) {
                console.log('🆕 New failure:', failure.id);

                // Add to allFailures at the beginning
                allFailures.unshift({
                    id: failure.id,
                    source: failure.source,
                    failure_type: failure.failure_type,
                    description: failure.description,
                    severity: failure.severity,
                    resolution_status: 'pending',
                    timestamp: failure.timestamp,
                    tags: failure.tags,
                });

                // Keep only last 50 failures in memory
                if (allFailures.length > 50) {
                    allFailures.pop();
                }

                // Refresh display
                displayFailures(allFailures);

                // Show notification
                showNotification(
                    'New Failure Detected',
                    `${failure.failure_type}: ${failure.description.substring(0, 80)}...`,
                    failure.severity
                );

                // Reload statistics after short delay
                setTimeout(() => loadStatistics(), 500);
            }

            function handleStatisticsUpdate(stats) {
                console.log('📊 Statistics updated');
                statistics = {
                    total_failures: stats.total_failures,
                    by_source: stats.by_source,
                    by_severity: stats.by_severity,
                    by_resolution_status: stats.by_status,
                    by_failure_type: stats.top_failure_types,
                    recent_failures: stats.recent_failures || 0,
                };
                updateStatistics();
                updateCharts();
            }

            function handleFailureResolved(failureId, resolvedAt) {
                console.log('✅ Failure resolved:', failureId);

                // Update in allFailures
                const failure = allFailures.find(f => f.id === failureId);
                if (failure) {
                    failure.resolution_status = 'resolved';
                    displayFailures(allFailures);

                    showNotification(
                        'Failure Resolved',
                        `Failure ${failure.failure_type} has been resolved`,
                        'info'
                    );
                }

                // Reload statistics
                setTimeout(() => loadStatistics(), 500);
            }

            function showNotification(title, message, severity = 'info') {
                // Create notification element
                const notification = document.createElement('div');
                notification.className = 'notification';
                notification.innerHTML = `
                    <div class="notification-header">${title}</div>
                    <div class="notification-body">${message}</div>
                `;

                // Add border color based on severity
                const colors = {
                    critical: '#ef4444',
                    high: '#f97316',
                    medium: '#eab308',
                    low: '#22c55e',
                    info: '#667eea',
                };
                notification.style.borderLeftColor = colors[severity] || colors.info;

                document.body.appendChild(notification);

                // Remove after 5 seconds
                setTimeout(() => {
                    notification.style.animation = 'slideIn 0.3s ease-out reverse';
                    setTimeout(() => notification.remove(), 300);
                }, 5000);
            }

            // ============================================
            // Data Loading
            // ============================================

            // Load initial data
            async function loadData() {
                try {
                    await loadStatistics();
                    await loadFailures();
                } catch (error) {
                    console.error('Error loading data:', error);
                    document.getElementById('searchResults').innerHTML =
                        '<div class="empty-state">Error loading data. Please check API server.</div>';
                }
            }

            async function loadStatistics() {
                try {
                    const statsResponse = await fetch('/api/statistics');
                    statistics = await statsResponse.json();
                    updateStatistics();
                    updateCharts();
                } catch (error) {
                    console.error('Error loading statistics:', error);
                }
            }

            async function loadFailures() {
                try {
                    const failuresResponse = await fetch('/api/failures?limit=50');
                    allFailures = await failuresResponse.json();
                    displayFailures(allFailures);
                } catch (error) {
                    console.error('Error loading failures:', error);
                }
            }

            function updateStatistics() {
                document.getElementById('totalFailures').textContent = statistics.total_failures || 0;
                document.getElementById('unresolvedFailures').textContent =
                    (statistics.by_resolution_status?.pending || 0) +
                    (statistics.by_resolution_status?.investigating || 0);
                document.getElementById('recentFailures').textContent = statistics.recent_failures || 0;
                document.getElementById('criticalFailures').textContent =
                    statistics.by_severity?.critical || 0;
            }

            function updateCharts() {
                // System Overview - Doughnut Chart
                if (charts.systemChart) charts.systemChart.destroy();
                const systemCtx = document.getElementById('systemChart').getContext('2d');
                charts.systemChart = new Chart(systemCtx, {
                    type: 'doughnut',
                    data: {
                        labels: Object.keys(statistics.by_source || {}).map(k => k.toUpperCase()),
                        datasets: [{
                            data: Object.values(statistics.by_source || {}),
                            backgroundColor: [
                                'rgba(102, 126, 234, 0.8)',
                                'rgba(118, 75, 162, 0.8)',
                                'rgba(237, 100, 166, 0.8)',
                            ],
                            borderWidth: 2,
                            borderColor: '#fff'
                        }]
                    },
                    options: {
                        responsive: true,
                        maintainAspectRatio: false,
                        plugins: {
                            legend: {
                                position: 'bottom',
                            },
                            title: {
                                display: false
                            }
                        }
                    }
                });

                // Severity Distribution - Bar Chart
                if (charts.severityChart) charts.severityChart.destroy();
                const severityCtx = document.getElementById('severityChart').getContext('2d');
                charts.severityChart = new Chart(severityCtx, {
                    type: 'bar',
                    data: {
                        labels: Object.keys(statistics.by_severity || {}).map(k => k.toUpperCase()),
                        datasets: [{
                            label: 'Failures by Severity',
                            data: Object.values(statistics.by_severity || {}),
                            backgroundColor: [
                                'rgba(34, 197, 94, 0.8)',   // low - green
                                'rgba(234, 179, 8, 0.8)',   // medium - yellow
                                'rgba(249, 115, 22, 0.8)',  // high - orange
                                'rgba(239, 68, 68, 0.8)',   // critical - red
                            ],
                            borderWidth: 0
                        }]
                    },
                    options: {
                        responsive: true,
                        maintainAspectRatio: false,
                        plugins: {
                            legend: {
                                display: false
                            }
                        },
                        scales: {
                            y: {
                                beginAtZero: true,
                                ticks: {
                                    stepSize: 1
                                }
                            }
                        }
                    }
                });

                // Top Failure Types - Horizontal Bar Chart
                if (charts.topTypesChart) charts.topTypesChart.destroy();
                const topTypesCtx = document.getElementById('topTypesChart').getContext('2d');
                const topTypes = statistics.by_failure_type || {};
                const topTypesLabels = Object.keys(topTypes).slice(0, 5);
                const topTypesData = Object.values(topTypes).slice(0, 5);

                charts.topTypesChart = new Chart(topTypesCtx, {
                    type: 'bar',
                    data: {
                        labels: topTypesLabels,
                        datasets: [{
                            label: 'Count',
                            data: topTypesData,
                            backgroundColor: 'rgba(102, 126, 234, 0.8)',
                            borderWidth: 0
                        }]
                    },
                    options: {
                        indexAxis: 'y',
                        responsive: true,
                        maintainAspectRatio: false,
                        plugins: {
                            legend: {
                                display: false
                            }
                        },
                        scales: {
                            x: {
                                beginAtZero: true,
                                ticks: {
                                    stepSize: 1
                                }
                            }
                        }
                    }
                });
            }

            function displayFailures(failures) {
                const resultsDiv = document.getElementById('searchResults');

                if (failures.length === 0) {
                    resultsDiv.innerHTML = '<div class="empty-state">No failures found</div>';
                    return;
                }

                const html = '<ul class="failure-list">' + failures.map(failure => `
                    <li class="failure-item">
                        <div class="failure-header">
                            <span class="failure-type">${failure.failure_type}</span>
                            <span class="badge badge-${failure.severity}">${failure.severity}</span>
                        </div>
                        <div class="failure-description">${failure.description}</div>
                        <div class="failure-meta">
                            <span>Source: ${failure.source}</span>
                            <span>Status: ${failure.resolution_status}</span>
                            <span>Time: ${new Date(failure.timestamp).toLocaleString()}</span>
                        </div>
                    </li>
                `).join('') + '</ul>';

                resultsDiv.innerHTML = html;
            }

            async function searchFailures() {
                const text = document.getElementById('searchBox').value;
                const source = document.getElementById('sourceFilter').value;
                const severity = document.getElementById('severityFilter').value;
                const status = document.getElementById('statusFilter').value;

                const resultsDiv = document.getElementById('searchResults');
                resultsDiv.innerHTML = '<div class="loading"><div class="spinner"></div><p>Searching...</p></div>';

                try {
                    // Build query parameters
                    const params = new URLSearchParams();
                    if (source) params.append('source', source.toUpperCase());
                    if (severity) params.append('severity', severity.toUpperCase());
                    if (status) params.append('resolution_status', status.toUpperCase());
                    params.append('limit', '50');

                    let failures;

                    if (text) {
                        // Use search endpoint for text search
                        const response = await fetch('/api/search', {
                            method: 'POST',
                            headers: {'Content-Type': 'application/json'},
                            body: JSON.stringify({
                                text: text,
                                source: source ? source.toUpperCase() : null,
                                severity: severity ? severity.toUpperCase() : null,
                                resolution_status: status ? status.toUpperCase() : null,
                                limit: 50
                            })
                        });
                        const results = await response.json();
                        failures = results.map(r => r.entry);
                    } else {
                        // Use list endpoint for filtering only
                        const response = await fetch('/api/failures?' + params);
                        failures = await response.json();
                    }

                    displayFailures(failures);

                } catch (error) {
                    console.error('Error searching:', error);
                    resultsDiv.innerHTML = '<div class="empty-state">Error searching. Please try again.</div>';
                }
            }

            function resetFilters() {
                document.getElementById('searchBox').value = '';
                document.getElementById('sourceFilter').value = '';
                document.getElementById('severityFilter').value = '';
                document.getElementById('statusFilter').value = '';
                displayFailures(allFailures);
            }

            // ============================================
            // Initialization
            // ============================================

            // Initialize on page load
            window.addEventListener('DOMContentLoaded', () => {
                console.log('🚀 Initializing dashboard...');

                // Connect WebSocket for real-time updates
                connectWebSocket();

                // Load initial data
                loadData();

                // Fallback: Refresh data every 60 seconds (in case WebSocket is down)
                setInterval(() => {
                    if (!wsConnected) {
                        console.log('⏱️ Fallback refresh (WebSocket disconnected)');
                        loadData();
                    }
                }, 60000);
            });

            // Cleanup on page unload
            window.addEventListener('beforeunload', () => {
                if (ws && ws.readyState === WebSocket.OPEN) {
                    ws.close();
                }
                if (wsReconnectInterval) {
                    clearInterval(wsReconnectInterval);
                }
            });
        </script>
    </body>
    </html>
    """
    return HTMLResponse(content=html_content)


@app.get("/api/statistics")
async def get_statistics():
    """Get statistics (proxy to API server)"""
    db = get_db()
    stats = db.get_statistics()

    # Recent failures (last 24 hours)
    now = datetime.now()
    recent_start = now - timedelta(days=1)
    recent_failures = db.query_failures(start_time=recent_start)

    return {
        "total_failures": stats["total_failures"],
        "by_source": stats["by_source"],
        "by_severity": stats["by_severity"],
        "by_resolution_status": stats["by_status"],
        "by_failure_type": stats["top_failure_types"],
        "recent_failures": len(recent_failures),
    }


@app.get("/api/failures")
async def list_failures(
    source: str | None = None,
    severity: str | None = None,
    resolution_status: str | None = None,
    limit: int = 50,
):
    """List failures (proxy to API server)"""
    db = get_db()

    source_enum = SourceSystem[source] if source else None
    severity_enum = FailureSeverity[severity] if severity else None
    status_enum = ResolutionStatus[resolution_status] if resolution_status else None

    entries = db.query_failures(
        source=source_enum,
        severity=severity_enum,
        resolution_status=status_enum,
        limit=limit,
    )

    return [
        {
            "id": entry.id,
            "source": entry.source.value,
            "failure_type": entry.failure_type,
            "description": entry.description,
            "severity": entry.severity.value,
            "resolution_status": entry.resolution_status.value,
            "timestamp": entry.timestamp,
            "tags": entry.tags,
        }
        for entry in entries
    ]


@app.post("/api/search")
async def search_failures(request: dict):
    """Search failures (proxy to API server)"""
    search = get_search()

    source = SourceSystem[request.get("source")] if request.get("source") else None
    severity = FailureSeverity[request.get("severity")] if request.get("severity") else None
    status = (
        ResolutionStatus[request.get("resolution_status")]
        if request.get("resolution_status")
        else None
    )

    query = SearchQuery(
        text=request.get("text"),
        source=source,
        severity=severity,
        resolution_status=status,
        operator=request.get("operator", "AND"),
    )

    results = search.search(query, limit=request.get("limit", 50))

    return [
        {
            "entry": {
                "id": result.entry.id,
                "source": result.entry.source.value,
                "failure_type": result.entry.failure_type,
                "description": result.entry.description,
                "severity": result.entry.severity.value,
                "resolution_status": result.entry.resolution_status.value,
                "timestamp": result.entry.timestamp,
                "tags": result.entry.tags,
            },
            "score": result.score,
        }
        for result in results
    ]


# ============================================
# Main
# ============================================

if __name__ == "__main__":
    import os

    import uvicorn

    # 環境変数からホストを取得（デフォルトはローカルのみ）
    host = os.getenv("UNIFIED_SYSTEMS_DASHBOARD_HOST", "127.0.0.1")
    uvicorn.run(
        "dashboard:app",
        host=host,
        port=8101,
        reload=True,
    )

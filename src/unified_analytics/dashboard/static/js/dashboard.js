/**
 * ML Predictions Dashboard JavaScript
 * Common utilities and helpers
 */

// ============================================
// Utility Functions
// ============================================

/**
 * Format number with commas
 */
function formatNumber(num, decimals = 2) {
    return num.toLocaleString('en-US', {
        minimumFractionDigits: decimals,
        maximumFractionDigits: decimals
    });
}

/**
 * Format date to readable string
 */
function formatDate(dateString) {
    const date = new Date(dateString);
    return date.toLocaleDateString('en-US', {
        year: 'numeric',
        month: 'short',
        day: 'numeric',
        hour: '2-digit',
        minute: '2-digit'
    });
}

/**
 * Show notification (toast)
 */
function showNotification(message, type = 'info') {
    const notification = document.createElement('div');
    notification.className = `notification notification-${type}`;
    notification.textContent = message;

    // Add to body
    document.body.appendChild(notification);

    // Auto-remove after 3 seconds
    setTimeout(() => {
        notification.classList.add('fade-out');
        setTimeout(() => notification.remove(), 300);
    }, 3000);
}

/**
 * Show loading spinner
 */
function showLoading(elementId) {
    const element = document.getElementById(elementId);
    if (element) {
        element.innerHTML = '<div class="loading-spinner"></div>';
    }
}

/**
 * Hide loading spinner
 */
function hideLoading(elementId) {
    const element = document.getElementById(elementId);
    if (element) {
        element.querySelector('.loading-spinner')?.remove();
    }
}

// ============================================
// API Helper Functions
// ============================================

/**
 * Generic fetch with error handling
 */
async function apiRequest(url, options = {}) {
    try {
        const response = await fetch(url, {
            headers: {
                'Content-Type': 'application/json',
                ...options.headers
            },
            ...options
        });

        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }

        return await response.json();
    } catch (error) {
        console.error('API request failed:', error);
        showNotification('Failed to fetch data', 'error');
        throw error;
    }
}

/**
 * Get failure predictions
 */
async function getFailurePredictions(steps = 7, projectRoot = '.') {
    return apiRequest(`/api/predictions/failures?steps=${steps}&project_root=${projectRoot}`);
}

/**
 * Get cost predictions
 */
async function getCostPredictions(steps = 14, projectRoot = '.') {
    return apiRequest(`/api/predictions/costs?steps=${steps}&project_root=${projectRoot}`);
}

/**
 * Get risk assessment
 */
async function getRiskPredictions(steps = 5, projectRoot = '.', fileCount = 10, dirCount = 3) {
    return apiRequest(`/api/predictions/risks?steps=${steps}&project_root=${projectRoot}&file_count=${fileCount}&dir_count=${dirCount}`);
}

/**
 * Get anomaly detections
 */
async function getAnomalies(method = 'iqr', topN = 5, projectRoot = '.') {
    return apiRequest(`/api/predictions/anomalies?method=${method}&top_n=${topN}&project_root=${projectRoot}`);
}

/**
 * Get monitoring health
 */
async function getMonitoringHealth(predictorName = 'failure_predictor', projectRoot = '.') {
    return apiRequest(`/api/monitoring/health?predictor_name=${predictorName}&project_root=${projectRoot}`);
}

/**
 * Get monitoring summary
 */
async function getMonitoringSummary(predictorName = 'failure_predictor', projectRoot = '.') {
    return apiRequest(`/api/monitoring/summary?predictor_name=${predictorName}&project_root=${projectRoot}`);
}

/**
 * Get alerts summary
 */
async function getAlertsSummary(hours = 24, projectRoot = '.') {
    return apiRequest(`/api/alerts/summary?hours=${hours}&project_root=${projectRoot}`);
}

/**
 * Generate report
 */
async function generateReport(format = 'html', projectRoot = '.') {
    return apiRequest(`/api/reports/generate?format=${format}&project_root=${projectRoot}`);
}

// ============================================
// WebSocket Helper
// ============================================

class DashboardWebSocket {
    constructor(url) {
        this.url = url;
        this.ws = null;
        this.reconnectInterval = 5000;
        this.callbacks = [];
    }

    connect() {
        try {
            this.ws = new WebSocket(this.url);

            this.ws.onopen = () => {
                console.log('WebSocket connected');
                showNotification('Real-time updates enabled', 'success');
            };

            this.ws.onmessage = (event) => {
                const data = JSON.parse(event.data);
                this.callbacks.forEach(callback => callback(data));
            };

            this.ws.onerror = (error) => {
                console.error('WebSocket error:', error);
            };

            this.ws.onclose = () => {
                console.log('WebSocket disconnected');
                setTimeout(() => this.connect(), this.reconnectInterval);
            };
        } catch (error) {
            console.error('Failed to connect WebSocket:', error);
        }
    }

    onMessage(callback) {
        this.callbacks.push(callback);
    }

    send(data) {
        if (this.ws && this.ws.readyState === WebSocket.OPEN) {
            this.ws.send(JSON.stringify(data));
        }
    }

    disconnect() {
        if (this.ws) {
            this.ws.close();
        }
    }
}

// ============================================
// Chart Helpers
// ============================================

/**
 * Create time series chart
 */
function createTimeSeriesChart(ctx, data, label, color) {
    return new Chart(ctx, {
        type: 'line',
        data: {
            labels: data.labels,
            datasets: [{
                label: label,
                data: data.values,
                borderColor: color,
                backgroundColor: color.replace('rgb', 'rgba').replace(')', ', 0.1)'),
                fill: true,
                tension: 0.4
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    display: true,
                    position: 'top'
                }
            },
            scales: {
                y: {
                    beginAtZero: true
                }
            }
        }
    });
}

/**
 * Create bar chart
 */
function createBarChart(ctx, data, label, color) {
    return new Chart(ctx, {
        type: 'bar',
        data: {
            labels: data.labels,
            datasets: [{
                label: label,
                data: data.values,
                backgroundColor: color.replace('rgb', 'rgba').replace(')', ', 0.6)'),
                borderColor: color,
                borderWidth: 1
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    display: true,
                    position: 'top'
                }
            },
            scales: {
                y: {
                    beginAtZero: true
                }
            }
        }
    });
}

/**
 * Create doughnut chart
 */
function createDoughnutChart(ctx, data, labels, colors) {
    return new Chart(ctx, {
        type: 'doughnut',
        data: {
            labels: labels,
            datasets: [{
                data: data,
                backgroundColor: colors
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    position: 'bottom'
                }
            }
        }
    });
}

// ============================================
// Export Utilities
// ============================================

/**
 * Export chart as image
 */
function exportChartAsImage(chartId, filename = 'chart.png') {
    const canvas = document.getElementById(chartId);
    if (canvas) {
        const url = canvas.toDataURL('image/png');
        const link = document.createElement('a');
        link.download = filename;
        link.href = url;
        link.click();
    }
}

/**
 * Export data as CSV
 */
function exportDataAsCSV(data, filename = 'data.csv') {
    const csvContent = convertToCSV(data);
    const blob = new Blob([csvContent], { type: 'text/csv' });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.download = filename;
    link.href = url;
    link.click();
    URL.revokeObjectURL(url);
}

/**
 * Convert array of objects to CSV
 */
function convertToCSV(data) {
    if (!data || data.length === 0) return '';

    const headers = Object.keys(data[0]);
    const rows = data.map(obj =>
        headers.map(header => JSON.stringify(obj[header] || '')).join(',')
    );

    return [headers.join(','), ...rows].join('\n');
}

// ============================================
// Theme Toggle (Optional)
// ============================================

/**
 * Toggle dark/light theme
 */
function toggleTheme() {
    const body = document.body;
    body.classList.toggle('dark-theme');

    const isDark = body.classList.contains('dark-theme');
    localStorage.setItem('theme', isDark ? 'dark' : 'light');
}

/**
 * Load theme from localStorage
 */
function loadTheme() {
    const theme = localStorage.getItem('theme');
    if (theme === 'dark') {
        document.body.classList.add('dark-theme');
    }
}

// ============================================
// Initialization
// ============================================

// Load theme on page load
document.addEventListener('DOMContentLoaded', () => {
    loadTheme();
});

// ============================================
// Global Error Handler
// ============================================

window.addEventListener('error', (event) => {
    console.error('Global error:', event.error);
    showNotification('An error occurred', 'error');
});

window.addEventListener('unhandledrejection', (event) => {
    console.error('Unhandled promise rejection:', event.reason);
    showNotification('An error occurred', 'error');
});

// ============================================
// Export Functions
// ============================================

// Make functions globally available
window.DashboardAPI = {
    formatNumber,
    formatDate,
    showNotification,
    showLoading,
    hideLoading,
    apiRequest,
    getFailurePredictions,
    getCostPredictions,
    getRiskPredictions,
    getAnomalies,
    getMonitoringHealth,
    getMonitoringSummary,
    getAlertsSummary,
    generateReport,
    createTimeSeriesChart,
    createBarChart,
    createDoughnutChart,
    exportChartAsImage,
    exportDataAsCSV,
    toggleTheme,
    DashboardWebSocket
};

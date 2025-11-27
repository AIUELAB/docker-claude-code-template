#!/bin/bash
###############################################################################
# ML Predictions Health Check Script
#
# Usage:
#   ./scripts/ml_health_check.sh
#   ./scripts/ml_health_check.sh --predictor failure_predictor --baseline-mae 3.0
#
# Exit Codes:
#   0 - All checks passed
#   1 - Some checks failed
#   2 - Critical errors
###############################################################################

set -e

# カラー定義
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# デフォルト設定
PROJECT_ROOT=${PROJECT_ROOT:-"."}
PYTHON_BIN=${PYTHON_BIN:-"python3"}
LOG_FILE="${PROJECT_ROOT}/logs/health_check.log"

# ログ関数
log() {
    echo "[$(date +'%Y-%m-%d %H:%M:%S')] $1" | tee -a "$LOG_FILE"
}

log_success() {
    echo -e "${GREEN}✓${NC} $1" | tee -a "$LOG_FILE"
}

log_warning() {
    echo -e "${YELLOW}⚠${NC} $1" | tee -a "$LOG_FILE"
}

log_error() {
    echo -e "${RED}✗${NC} $1" | tee -a "$LOG_FILE"
}

# ヘルスチェック開始
log "========================================"
log "ML Predictions Health Check Started"
log "========================================"

FAILED_CHECKS=0

# Check 1: Pythonバージョン
log ""
log "Check 1: Python Version"
PYTHON_VERSION=$($PYTHON_BIN --version 2>&1 | awk '{print $2}')
if [[ $(echo "$PYTHON_VERSION" | cut -d. -f1) -ge 3 ]] && [[ $(echo "$PYTHON_VERSION" | cut -d. -f2) -ge 11 ]]; then
    log_success "Python version: $PYTHON_VERSION"
else
    log_error "Python version $PYTHON_VERSION < 3.11"
    ((FAILED_CHECKS++))
fi

# Check 2: 必須ディレクトリ
log ""
log "Check 2: Required Directories"
REQUIRED_DIRS=("src/unified_analytics/ml" "bin" "logs" ".ml_models" ".ml_scheduler" ".ml_monitor")
for dir in "${REQUIRED_DIRS[@]}"; do
    if [ -d "$PROJECT_ROOT/$dir" ]; then
        log_success "Directory exists: $dir"
    else
        log_warning "Directory missing: $dir (creating...)"
        mkdir -p "$PROJECT_ROOT/$dir"
    fi
done

# Check 3: 必須ファイル
log ""
log "Check 3: Required Files"
REQUIRED_FILES=(
    "bin/ml-predict"
    "src/unified_analytics/ml/predictor.py"
    "src/unified_analytics/ml/failure_predictor.py"
    "src/unified_analytics/ml/cost_predictor.py"
    "src/unified_analytics/ml/risk_predictor.py"
    "src/unified_analytics/ml/anomaly_detector.py"
    "src/unified_analytics/ml/scheduler.py"
    "src/unified_analytics/ml/monitor.py"
)
for file in "${REQUIRED_FILES[@]}"; do
    if [ -f "$PROJECT_ROOT/$file" ]; then
        log_success "File exists: $file"
    else
        log_error "File missing: $file"
        ((FAILED_CHECKS++))
    fi
done

# Check 4: CLIツール実行権限
log ""
log "Check 4: CLI Tool Permissions"
if [ -x "$PROJECT_ROOT/bin/ml-predict" ]; then
    log_success "CLI tool is executable"
else
    log_warning "CLI tool not executable (fixing...)"
    chmod +x "$PROJECT_ROOT/bin/ml-predict"
fi

# Check 5: Pythonモジュールインポート
log ""
log "Check 5: Python Module Imports"
$PYTHON_BIN -c "
import sys
sys.path.insert(0, '$PROJECT_ROOT')
try:
    from src.unified_analytics.ml import FailurePredictor, CostPredictor, RiskPredictor, AnomalyDetector
    print('✓ All ML modules imported successfully')
except Exception as e:
    print(f'✗ Import error: {e}')
    sys.exit(1)
" 2>&1 | tee -a "$LOG_FILE"

if [ ${PIPESTATUS[0]} -ne 0 ]; then
    ((FAILED_CHECKS++))
fi

# Check 6: 学習済みモデル確認
log ""
log "Check 6: Trained Models"
MODEL_DIR="$PROJECT_ROOT/.ml_models"
if [ -d "$MODEL_DIR" ]; then
    MODEL_COUNT=$(find "$MODEL_DIR" -name "*.pkl" -o -name "*.joblib" | wc -l)
    if [ "$MODEL_COUNT" -gt 0 ]; then
        log_success "Found $MODEL_COUNT trained models"
    else
        log_warning "No trained models found (run initial training)"
    fi
else
    log_warning "Model directory not found"
fi

# Check 7: スケジューラープロセス
log ""
log "Check 7: Scheduler Process"
if pgrep -f "ml_scheduler" > /dev/null; then
    log_success "Scheduler process is running"
else
    log_warning "Scheduler process not running"
fi

# Check 8: 監視システムプロセス
log ""
log "Check 8: Monitoring Process"
if pgrep -f "ml.*monitor" > /dev/null; then
    log_success "Monitoring process is running"
else
    log_warning "Monitoring process not running"
fi

# Check 9: ディスク空き容量
log ""
log "Check 9: Disk Space"
DISK_USAGE=$(df -h "$PROJECT_ROOT" | awk 'NR==2 {print $5}' | sed 's/%//')
if [ "$DISK_USAGE" -lt 90 ]; then
    log_success "Disk usage: ${DISK_USAGE}%"
else
    log_error "Disk usage: ${DISK_USAGE}% (threshold: 90%)"
    ((FAILED_CHECKS++))
fi

# Check 10: メモリ使用量
log ""
log "Check 10: Memory Usage"
if command -v free &> /dev/null; then
    MEM_USAGE=$(free | grep Mem | awk '{printf("%.0f", $3/$2 * 100)}')
    if [ "$MEM_USAGE" -lt 90 ]; then
        log_success "Memory usage: ${MEM_USAGE}%"
    else
        log_warning "Memory usage: ${MEM_USAGE}% (high)"
    fi
fi

# Check 11: CLI予測実行テスト
log ""
log "Check 11: CLI Prediction Test"
if [ -x "$PROJECT_ROOT/bin/ml-predict" ]; then
    # 簡易テスト（--helpコマンド）
    if "$PROJECT_ROOT/bin/ml-predict" --help > /dev/null 2>&1; then
        log_success "CLI tool execution test passed"
    else
        log_error "CLI tool execution test failed"
        ((FAILED_CHECKS++))
    fi
fi

# Check 12: ログファイル確認
log ""
log "Check 12: Log Files"
LOG_FILES=(
    "logs/ml_scheduler.log"
    "logs/health_check.log"
)
for logfile in "${LOG_FILES[@]}"; do
    if [ -f "$PROJECT_ROOT/$logfile" ]; then
        LOG_SIZE=$(du -h "$PROJECT_ROOT/$logfile" | awk '{print $1}')
        log_success "Log file exists: $logfile (${LOG_SIZE})"
    else
        log_warning "Log file not found: $logfile"
    fi
done

# 総合結果
log ""
log "========================================"
if [ $FAILED_CHECKS -eq 0 ]; then
    log_success "All health checks passed! ✓"
    log "========================================"
    exit 0
else
    log_error "$FAILED_CHECKS checks failed"
    log "========================================"
    exit 1
fi

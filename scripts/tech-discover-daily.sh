#!/bin/bash
# Tech Auto-Adopter 毎日実行スクリプト
# cronジョブ: 0 9 * * * /path/to/tech-discover-daily.sh

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DEFAULT_PROJECT_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
PROJECT_ROOT="${PROJECT_ROOT:-$DEFAULT_PROJECT_ROOT}"
VENV_PATH="${VENV_PATH:-$PROJECT_ROOT/.venv}"
PYTHON_BIN="${PYTHON_BIN:-python3}"
API_BASE_URL="${API_BASE_URL:-http://localhost:8002}"
LOG_DIR="$PROJECT_ROOT/logs"
LOG_FILE="$LOG_DIR/tech-discover-$(date +%Y%m%d).log"
ACTIVATE_PATH="$VENV_PATH/bin/activate"

mkdir -p "$LOG_DIR"

echo "[$(date '+%Y-%m-%d %H:%M:%S')] === Tech Discovery Daily Run Started ===" >> "$LOG_FILE"

if [[ -f "$ACTIVATE_PATH" ]]; then
  # shellcheck disable=SC1090
  source "$ACTIVATE_PATH"
else
  echo "Warning: virtual environment not found at $ACTIVATE_PATH. Falling back to system Python." >> "$LOG_FILE"
fi

cd "$PROJECT_ROOT"

echo "[$(date '+%Y-%m-%d %H:%M:%S')] Running tech discovery..." >> "$LOG_FILE"
"$PYTHON_BIN" src/tech_auto_adopter/cli/discover.py --mode daily >> "$LOG_FILE" 2>&1

echo "[$(date '+%Y-%m-%d %H:%M:%S')] Fetching stats..." >> "$LOG_FILE"
curl -s "${API_BASE_URL%/}/api/stats" | "$PYTHON_BIN" -m json.tool >> "$LOG_FILE" 2>&1 || \
  echo "[$(date '+%Y-%m-%d %H:%M:%S')] Failed to fetch stats from ${API_BASE_URL%/}/api/stats" >> "$LOG_FILE"

echo "[$(date '+%Y-%m-%d %H:%M:%S')] === Tech Discovery Daily Run Completed ===" >> "$LOG_FILE"

find "$LOG_DIR" -name "tech-discover-*.log" -mtime +30 -delete

exit 0

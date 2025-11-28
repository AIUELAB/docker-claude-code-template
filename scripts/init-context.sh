#!/bin/bash
# -----------------------------------------------------------
# コンテキスト初期化スクリプト V2
# -----------------------------------------------------------
#
# 【目的】
# Claude Codeが即座にプロジェクトを理解できるよう、
# 最適化されたコンテキスト情報を生成・表示します。
#
# 【設定ファイル】
# .claude/context_config.json から指針を読み込みます。
#
# 【機能】
# 1. プロジェクトサマリーの生成と表示
# 2. セッションディレクトリの初期化
# 3. コンテキストキャッシュの更新
#
# 【使い方】
#   ./scripts/init-context.sh          # 通常実行
#   ./scripts/init-context.sh --quiet  # サマリーのみ表示
#   ./scripts/init-context.sh --json   # JSON形式で出力
# -----------------------------------------------------------

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"

cd "$PROJECT_ROOT"

# ========================================
# 設定ファイルのパス
# ========================================
CONFIG_FILE="$PROJECT_ROOT/.claude/context_config.json"

# ========================================
# オプション解析
# ========================================
QUIET_MODE=false
JSON_MODE=false

for arg in "$@"; do
    case $arg in
        --quiet) QUIET_MODE=true ;;
        --json)  JSON_MODE=true ;;
    esac
done

# ========================================
# JSON設定読み込み関数
# ========================================
# 【説明】
# jqがあればjqを使用、なければPythonでパース

get_config() {
    local key="$1"
    local default="${2:-}"

    if [[ ! -f "$CONFIG_FILE" ]]; then
        echo "$default"
        return
    fi

    # jqが利用可能ならjqを使用
    if command -v jq &> /dev/null; then
        local value
        value=$(jq -r "$key // empty" "$CONFIG_FILE" 2>/dev/null)
        if [[ -n "$value" && "$value" != "null" ]]; then
            echo "$value"
        else
            echo "$default"
        fi
    else
        # jqがない場合はPythonを使用
        python3 -c "
import json
import sys
try:
    with open('$CONFIG_FILE') as f:
        config = json.load(f)
    keys = '$key'.strip('.').split('.')
    value = config
    for k in keys:
        if k.startswith('[') and k.endswith(']'):
            # 配列アクセス
            value = value
        elif k:
            value = value.get(k, {})
    if value and value != {}:
        if isinstance(value, list):
            print(' '.join(value))
        else:
            print(value)
    else:
        print('$default')
except:
    print('$default')
" 2>/dev/null || echo "$default"
    fi
}

# 配列を取得する関数
get_config_array() {
    local key="$1"

    if [[ ! -f "$CONFIG_FILE" ]]; then
        echo ""
        return
    fi

    if command -v jq &> /dev/null; then
        jq -r "$key | .[]?" "$CONFIG_FILE" 2>/dev/null | tr '\n' ' '
    else
        python3 -c "
import json
try:
    with open('$CONFIG_FILE') as f:
        config = json.load(f)
    keys = '$key'.strip('.').split('.')
    value = config
    for k in keys:
        if k:
            value = value.get(k, [])
    if isinstance(value, list):
        print(' '.join(value))
except:
    pass
" 2>/dev/null
    fi
}

# ========================================
# ユーティリティ関数
# ========================================

# pyproject.tomlからプロジェクト情報を抽出
get_project_info() {
    local key="$1"
    if [[ -f "pyproject.toml" ]]; then
        grep "^$key" pyproject.toml 2>/dev/null | head -1 | sed 's/.*= *"\([^"]*\)".*/\1/' || echo ""
    fi
}

# パッケージ数をカウント
count_packages() {
    if [[ -f "venv/bin/pip" ]]; then
        venv/bin/pip list 2>/dev/null | tail -n +3 | wc -l | tr -d ' '
    elif [[ -f "requirements.txt" ]]; then
        grep -v "^#" requirements.txt | grep -v "^$" | wc -l | tr -d ' '
    else
        echo "0"
    fi
}

# ディレクトリ存在チェック
dir_exists() {
    [[ -d "$1" ]] && echo "✅" || echo "❌"
}

# ファイル存在チェック
file_exists() {
    [[ -f "$1" ]] && echo "✅" || echo "❌"
}

# ========================================
# 設定の読み込み
# ========================================

# 表示設定
SHOW_PROJECT_INFO=$(get_config ".display.show_project_info" "true")
SHOW_PYTHON_VERSION=$(get_config ".display.show_python_version" "true")
SHOW_PACKAGE_COUNT=$(get_config ".display.show_package_count" "true")
SHOW_TEST_STATUS=$(get_config ".display.show_test_status" "true")
SHOW_DIRECTORY_STRUCTURE=$(get_config ".display.show_directory_structure" "true")
SHOW_CONFIG_FILES=$(get_config ".display.show_config_files" "true")
SHOW_PROJECT_SUMMARY=$(get_config ".display.show_project_summary" "true")

# プロジェクトコンテキスト
PROJECT_SUMMARY=$(get_config ".project_context.summary" "")
PROJECT_TYPE=$(get_config ".project_context.type" "")
PROJECT_DOMAIN=$(get_config ".project_context.domain" "")

# ディレクトリ設定
IMPORTANT_DIRS=$(get_config_array ".directories.important")
if [[ -z "$IMPORTANT_DIRS" ]]; then
    IMPORTANT_DIRS="src tests scripts docs"
fi

# 設定ファイル
IMPORTANT_CONFIG_FILES=$(get_config_array ".config_files.important")
if [[ -z "$IMPORTANT_CONFIG_FILES" ]]; then
    IMPORTANT_CONFIG_FILES="pyproject.toml CLAUDE.md"
fi

# セッション設定
AUTO_INIT_SESSION=$(get_config ".session.auto_init_session_dir" "true")
SESSION_DIR=$(get_config ".session.session_dir" ".session")

# キャッシュ設定
CACHE_ENABLED=$(get_config ".cache.enabled" "true")
CACHE_FILE=$(get_config ".cache.cache_file" ".claude/context_cache.json")
INCLUDE_MCP_STATUS=$(get_config ".cache.include_mcp_status" "true")

# MCPサーバー設定
MCP_SERVERS=$(get_config_array ".mcp_servers.monitor")
if [[ -z "$MCP_SERVERS" ]]; then
    MCP_SERVERS="serena codex"
fi
MCP_PID_DIR=$(get_config ".mcp_servers.pid_dir" ".mcp_pids")

# ========================================
# プロジェクト情報の収集
# ========================================

PROJECT_NAME=$(get_project_info "name")
PROJECT_VERSION=$(get_project_info "version")
PYTHON_VERSION=$(cat .python-version 2>/dev/null || echo "3.11")
PACKAGE_COUNT=$(count_packages)

# 主要ディレクトリの確認（設定ファイルから読み込み）
DIRS_STATUS=""
for dir in $IMPORTANT_DIRS; do
    if [[ -d "$dir" ]]; then
        DIRS_STATUS="$DIRS_STATUS $dir/"
    fi
done

# テスト状態の確認（簡易）
TESTS_STATUS="⏸️"
if [[ -d "tests" ]] && [[ -f "venv/bin/pytest" ]]; then
    TESTS_STATUS="✅"
fi

# ========================================
# セッションディレクトリの初期化
# ========================================

init_session_dir() {
    local session_dir="$PROJECT_ROOT/$SESSION_DIR"

    if [[ "$AUTO_INIT_SESSION" != "true" ]]; then
        return 1
    fi

    if [[ ! -d "$session_dir" ]]; then
        mkdir -p "$session_dir"
        mkdir -p "$session_dir/recovery"
        mkdir -p "$session_dir/snapshots"

        # 初期STATUS.mdを作成
        cat > "$session_dir/STATUS.md" << 'STATUSEOF'
# Session Status

## Current State
- **Status**: Initialized
- **Last Updated**: $(date '+%Y-%m-%d %H:%M:%S')

## Systems
- [ ] MCP Servers
- [ ] PDCA Guardian
- [ ] Session Recording

## Notes
New project initialized from template.
STATUSEOF

        # 初期SESSION_LOG.mdを作成
        cat > "$session_dir/SESSION_LOG.md" << LOGEOF
# Session Log

## $(date '+%Y-%m-%d')

### $(date '+%H:%M:%S') - Session Started
- Project initialized from template
- Context optimization completed
LOGEOF

        return 0  # 新規作成
    fi
    return 1  # 既存
}

# ========================================
# コンテキストキャッシュの生成
# ========================================

generate_context_cache() {
    if [[ "$CACHE_ENABLED" != "true" ]]; then
        return
    fi

    local cache_file="$PROJECT_ROOT/$CACHE_FILE"
    local cache_dir="$(dirname "$cache_file")"

    mkdir -p "$cache_dir"

    # MCP サーバー状態の収集
    local mcp_json="{"
    local first=true
    for server in $MCP_SERVERS; do
        if [[ "$first" != true ]]; then
            mcp_json="$mcp_json,"
        fi
        local status="false"
        if [[ -f "$MCP_PID_DIR/${server}.json" ]]; then
            status="true"
        fi
        mcp_json="$mcp_json\"$server\": $status"
        first=false
    done
    mcp_json="$mcp_json}"

    # 重要ディレクトリの状態
    local dirs_json="{"
    first=true
    for dir in $IMPORTANT_DIRS; do
        if [[ "$first" != true ]]; then
            dirs_json="$dirs_json,"
        fi
        local status="false"
        if [[ -d "$dir" ]]; then
            status="true"
        fi
        dirs_json="$dirs_json\"has_$dir\": $status"
        first=false
    done
    dirs_json="$dirs_json}"

    # 設定ファイルの状態
    local config_json="{"
    first=true
    for file in $IMPORTANT_CONFIG_FILES; do
        if [[ "$first" != true ]]; then
            config_json="$config_json,"
        fi
        local key=$(echo "$file" | tr '.' '_' | tr '-' '_')
        local status="false"
        if [[ -f "$file" ]]; then
            status="true"
        fi
        config_json="$config_json\"$key\": $status"
        first=false
    done
    config_json="$config_json}"

    # JSON形式でキャッシュを生成
    cat > "$cache_file" << EOF
{
  "generated_at": "$(date -u '+%Y-%m-%dT%H:%M:%SZ')",
  "config_file": "$CONFIG_FILE",
  "project": {
    "name": "${PROJECT_NAME:-unknown}",
    "version": "${PROJECT_VERSION:-0.0.0}",
    "python_version": "${PYTHON_VERSION}",
    "package_count": ${PACKAGE_COUNT:-0}
  },
  "project_context": {
    "type": "${PROJECT_TYPE:-}",
    "domain": "${PROJECT_DOMAIN:-}",
    "summary": "${PROJECT_SUMMARY:-}"
  },
  "structure": $dirs_json,
  "config_files": $config_json,
  "mcp_servers": $mcp_json
}
EOF
}

# ========================================
# 出力
# ========================================

if [[ "$JSON_MODE" == true ]]; then
    # JSON形式で出力
    generate_context_cache
    cat "$PROJECT_ROOT/$CACHE_FILE"
    exit 0
fi

# セッション初期化
SESSION_INITIALIZED=false
if init_session_dir; then
    SESSION_INITIALIZED=true
fi

# コンテキストキャッシュ生成
generate_context_cache

# サマリー表示
if [[ "$QUIET_MODE" != true ]]; then
    echo ""
fi

# コンパクトなプロジェクトサマリー
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

if [[ "$SHOW_PROJECT_INFO" == "true" ]]; then
    # プロジェクトタイプがあれば表示
    if [[ -n "$PROJECT_TYPE" ]]; then
        echo -e "\033[1;36m📋 ${PROJECT_NAME:-Project} v${PROJECT_VERSION:-0.0.0}\033[0m [\033[0;33m${PROJECT_TYPE}\033[0m]"
    else
        echo -e "\033[1;36m📋 ${PROJECT_NAME:-Project} v${PROJECT_VERSION:-0.0.0}\033[0m"
    fi
fi

# プロジェクトサマリー表示
if [[ "$SHOW_PROJECT_SUMMARY" == "true" ]] && [[ -n "$PROJECT_SUMMARY" ]]; then
    echo -e "\033[0;37m   ${PROJECT_SUMMARY}\033[0m"
fi

echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

# 情報行の構築
INFO_LINE=""
if [[ "$SHOW_PYTHON_VERSION" == "true" ]]; then
    INFO_LINE="🐍 Python ${PYTHON_VERSION}"
fi
if [[ "$SHOW_PACKAGE_COUNT" == "true" ]]; then
    INFO_LINE="$INFO_LINE | 📦 ${PACKAGE_COUNT} packages"
fi
if [[ "$SHOW_TEST_STATUS" == "true" ]]; then
    INFO_LINE="$INFO_LINE | 🧪 Tests: ${TESTS_STATUS}"
fi
echo -e "$INFO_LINE"

if [[ "$SHOW_DIRECTORY_STRUCTURE" == "true" ]]; then
    echo -e "📁${DIRS_STATUS}"
fi

if [[ "$SHOW_CONFIG_FILES" == "true" ]]; then
    CONFIG_LINE="🔧"
    for file in $IMPORTANT_CONFIG_FILES; do
        CONFIG_LINE="$CONFIG_LINE $(file_exists "$file") $file |"
    done
    # 最後の | を削除
    CONFIG_LINE="${CONFIG_LINE%|}"
    echo -e "$CONFIG_LINE"
fi

echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

if [[ "$SESSION_INITIALIZED" == true ]]; then
    echo -e "\033[1;33m📝 セッションディレクトリを初期化しました\033[0m"
fi

if [[ "$QUIET_MODE" != true ]]; then
    echo ""
fi

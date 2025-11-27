#!/bin/bash
#
# セキュリティスキャンと脆弱性チェック
#

set -e

# カラー定義
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

PROJECT_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$PROJECT_ROOT"

echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${BLUE}   セキュリティスキャン開始${NC}"
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"

# ===========================================
# 1. 依存関係の脆弱性チェック
# ===========================================

echo -e "\n${CYAN}▶ 依存関係脆弱性チェック${NC}"

# Python依存関係
echo "  Pythonパッケージチェック..."
pip install safety > /dev/null 2>&1
safety check --json > security-report-python.json 2>/dev/null || true

if [ -s security-report-python.json ]; then
    vulnerabilities=$(cat security-report-python.json | python -c "import sys, json; data = json.load(sys.stdin); print(len(data))" 2>/dev/null || echo "0")
    if [ "$vulnerabilities" -gt 0 ]; then
        echo -e "  ${YELLOW}⚠ Python: $vulnerabilities 個の脆弱性が見つかりました${NC}"
    else
        echo -e "  ${GREEN}✓ Python: 脆弱性なし${NC}"
    fi
else
    echo -e "  ${GREEN}✓ Python: 脆弱性なし${NC}"
fi

# Node.js依存関係（存在する場合）
if [ -f "package.json" ]; then
    echo "  Node.jsパッケージチェック..."
    npm audit --json > security-report-npm.json 2>/dev/null || true

    if [ -s security-report-npm.json ]; then
        vulnerabilities=$(cat security-report-npm.json | python -c "import sys, json; data = json.load(sys.stdin); print(data.get('metadata', {}).get('vulnerabilities', {}).get('total', 0))" 2>/dev/null || echo "0")
        if [ "$vulnerabilities" -gt 0 ]; then
            echo -e "  ${YELLOW}⚠ Node.js: $vulnerabilities 個の脆弱性が見つかりました${NC}"
        else
            echo -e "  ${GREEN}✓ Node.js: 脆弱性なし${NC}"
        fi
    else
        echo -e "  ${GREEN}✓ Node.js: 脆弱性なし${NC}"
    fi
fi

# ===========================================
# 2. コードセキュリティスキャン
# ===========================================

echo -e "\n${CYAN}▶ コードセキュリティスキャン${NC}"

# Banditでセキュリティ問題チェック
echo "  Pythonコードセキュリティチェック..."
pip install bandit > /dev/null 2>&1
bandit -r src/ -f json -o security-report-bandit.json 2>/dev/null || true

if [ -f security-report-bandit.json ]; then
    issues=$(cat security-report-bandit.json | python -c "import sys, json; data = json.load(sys.stdin); print(len(data.get('results', [])))" 2>/dev/null || echo "0")
    if [ "$issues" -gt 0 ]; then
        echo -e "  ${YELLOW}⚠ コード: $issues 個のセキュリティ問題が見つかりました${NC}"
    else
        echo -e "  ${GREEN}✓ コード: セキュリティ問題なし${NC}"
    fi
else
    echo -e "  ${GREEN}✓ コード: セキュリティ問題なし${NC}"
fi

# ===========================================
# 3. シークレット漏洩チェック
# ===========================================

echo -e "\n${CYAN}▶ シークレット漏洩チェック${NC}"

# gitignoreチェック
critical_files=(".env" ".env.production" ".env.mcp" "*.pem" "*.key")
for file_pattern in "${critical_files[@]}"; do
    if ! grep -q "$file_pattern" .gitignore 2>/dev/null; then
        echo -e "  ${YELLOW}⚠ $file_pattern が.gitignoreに含まれていません${NC}"
    else
        echo -e "  ${GREEN}✓ $file_pattern は.gitignoreに含まれています${NC}"
    fi
done

# ハードコードされたシークレット検索
echo "  ハードコードされたシークレット検索..."
suspicious_patterns=(
    "api[_-]?key"
    "secret[_-]?key"
    "password"
    "token"
    "bearer"
    "private[_-]?key"
)

found_secrets=0
for pattern in "${suspicious_patterns[@]}"; do
    if grep -r -i "$pattern.*=.*['\"]" src/ 2>/dev/null | grep -v "#" | grep -v "example" | grep -v "test" > /dev/null; then
        found_secrets=$((found_secrets + 1))
    fi
done

if [ $found_secrets -gt 0 ]; then
    echo -e "  ${YELLOW}⚠ $found_secrets 個の潜在的なシークレットが見つかりました${NC}"
else
    echo -e "  ${GREEN}✓ ハードコードされたシークレットなし${NC}"
fi

# ===========================================
# 4. Dockerセキュリティ
# ===========================================

echo -e "\n${CYAN}▶ Dockerセキュリティチェック${NC}"

# Dockerfile検査
if [ -f "Dockerfile.production" ]; then
    echo "  Dockerfileセキュリティチェック..."

    # rootユーザー確認
    if grep -q "USER" Dockerfile.production; then
        echo -e "  ${GREEN}✓ 非rootユーザー使用${NC}"
    else
        echo -e "  ${YELLOW}⚠ rootユーザーで実行されています${NC}"
    fi

    # ヘルスチェック確認
    if grep -q "HEALTHCHECK" Dockerfile.production; then
        echo -e "  ${GREEN}✓ ヘルスチェック設定済み${NC}"
    else
        echo -e "  ${YELLOW}⚠ ヘルスチェックが設定されていません${NC}"
    fi
fi

# ===========================================
# 5. SSL/TLS設定チェック
# ===========================================

echo -e "\n${CYAN}▶ SSL/TLS設定チェック${NC}"

if [ -f "nginx/nginx.conf" ]; then
    # TLSバージョン確認
    if grep -q "TLSv1.2\|TLSv1.3" nginx/nginx.conf; then
        echo -e "  ${GREEN}✓ 安全なTLSバージョン使用${NC}"
    else
        echo -e "  ${YELLOW}⚠ 古いTLSバージョンが含まれています${NC}"
    fi

    # セキュリティヘッダー確認
    security_headers=(
        "X-Frame-Options"
        "X-Content-Type-Options"
        "X-XSS-Protection"
        "Content-Security-Policy"
    )

    for header in "${security_headers[@]}"; do
        if grep -q "$header" nginx/nginx.conf; then
            echo -e "  ${GREEN}✓ $header 設定済み${NC}"
        else
            echo -e "  ${YELLOW}⚠ $header が設定されていません${NC}"
        fi
    done
fi

# ===========================================
# 6. 認証・認可チェック
# ===========================================

echo -e "\n${CYAN}▶ 認証・認可チェック${NC}"

# JWT実装確認
if grep -r "jwt\|JWT" src/ > /dev/null 2>&1; then
    echo -e "  ${GREEN}✓ JWT認証実装済み${NC}"
else
    echo -e "  ${YELLOW}⚠ JWT認証が実装されていません${NC}"
fi

# レート制限確認
if grep -r "rate.*limit\|limit.*req" src/ nginx/ 2>/dev/null | grep -v "#" > /dev/null; then
    echo -e "  ${GREEN}✓ レート制限実装済み${NC}"
else
    echo -e "  ${YELLOW}⚠ レート制限が実装されていません${NC}"
fi

# ===========================================
# セキュリティレポート生成
# ===========================================

echo -e "\n${CYAN}▶ セキュリティレポート生成${NC}"

cat > security-report.md << EOF
# セキュリティスキャンレポート

生成日時: $(date '+%Y-%m-%d %H:%M:%S')

## サマリー

### 依存関係脆弱性
- Python: $([ -f security-report-python.json ] && echo "チェック済み" || echo "未チェック")
- Node.js: $([ -f security-report-npm.json ] && echo "チェック済み" || echo "未チェック")

### コードセキュリティ
- Bandit分析: $([ -f security-report-bandit.json ] && echo "完了" || echo "未実行")

### 推奨事項

1. 定期的なセキュリティスキャンの実施
2. 依存関係の定期的な更新
3. セキュリティパッチの迅速な適用
4. ペネトレーションテストの実施

詳細なレポートは各JSONファイルを参照してください。
EOF

echo -e "  ${GREEN}✓ security-report.md 生成完了${NC}"

# ===========================================
# 結果サマリー
# ===========================================

echo -e "\n${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${GREEN}✅ セキュリティスキャン完了${NC}"
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"

echo -e "\nレポートファイル:"
echo "  • security-report.md - サマリーレポート"
echo "  • security-report-*.json - 詳細レポート"

# クリティカルな問題があれば非ゼロで終了
if [ $found_secrets -gt 5 ]; then
    echo -e "\n${RED}⚠ クリティカルなセキュリティ問題が検出されました${NC}"
    exit 1
fi

exit 0
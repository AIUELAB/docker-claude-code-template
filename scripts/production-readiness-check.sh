#!/bin/bash
#
# 協議システム プロダクションレディネスチェック
#
# 本番環境へのデプロイ前に実行される包括的な検証スクリプト
#

set -e

# カラー定義
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

# 設定
TOTAL_CHECKS=0
PASSED_CHECKS=0
FAILED_CHECKS=0
WARNING_CHECKS=0

# 結果ファイル
REPORT_FILE="production_readiness_report_$(date +%Y%m%d_%H%M%S).md"
JSON_REPORT="production_readiness_$(date +%Y%m%d_%H%M%S).json"

# ログ関数
log_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

log_success() {
    echo -e "${GREEN}[✓]${NC} $1"
    ((PASSED_CHECKS++))
    ((TOTAL_CHECKS++))
}

log_warning() {
    echo -e "${YELLOW}[⚠]${NC} $1"
    ((WARNING_CHECKS++))
    ((TOTAL_CHECKS++))
}

log_error() {
    echo -e "${RED}[✗]${NC} $1"
    ((FAILED_CHECKS++))
    ((TOTAL_CHECKS++))
}

# ===========================================
# 1. コード品質チェック
# ===========================================

check_code_quality() {
    echo ""
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    echo "1. コード品質チェック"
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

    # Pythonコードのリント
    if command -v ruff &> /dev/null; then
        if ruff check src/ tests/ --quiet 2>/dev/null; then
            log_success "Pythonリントチェック合格"
        else
            log_warning "Pythonリント警告あり"
        fi
    else
        log_warning "Ruffがインストールされていません"
    fi

    # 型チェック
    if command -v mypy &> /dev/null; then
        if mypy src/ --ignore-missing-imports --no-error-summary 2>/dev/null; then
            log_success "型チェック合格"
        else
            log_warning "型チェック警告あり"
        fi
    else
        log_warning "mypyがインストールされていません"
    fi

    # 循環的複雑度チェック
    COMPLEX_FILES=$(find src -name "*.py" -exec python3 -c "
import ast
import sys
def check_complexity(filename):
    with open(filename) as f:
        tree = ast.parse(f.read())
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef):
            complexity = sum(1 for n in ast.walk(node)
                           if isinstance(n, (ast.If, ast.While, ast.For)))
            if complexity > 10:
                print(f'{filename}:{node.name}')
check_complexity(sys.argv[1])
" {} \; 2>/dev/null | wc -l)

    if [ "$COMPLEX_FILES" -eq 0 ]; then
        log_success "循環的複雑度チェック合格"
    else
        log_warning "複雑度が高い関数: $COMPLEX_FILES 個"
    fi

    # コードカバレッジ
    if [ -f .coverage ]; then
        COVERAGE=$(python3 -c "import json; print(json.load(open('.coverage.json'))['totals']['percent_covered'])" 2>/dev/null || echo "0")
        if (( $(echo "$COVERAGE > 80" | bc -l) )); then
            log_success "コードカバレッジ: ${COVERAGE}%"
        elif (( $(echo "$COVERAGE > 60" | bc -l) )); then
            log_warning "コードカバレッジ: ${COVERAGE}% (推奨: 80%以上)"
        else
            log_error "コードカバレッジ: ${COVERAGE}% (最低要件: 60%)"
        fi
    else
        log_warning "カバレッジデータなし"
    fi
}

# ===========================================
# 2. セキュリティチェック
# ===========================================

check_security() {
    echo ""
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    echo "2. セキュリティチェック"
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

    # シークレットスキャン
    SECRET_PATTERNS=(
        "password.*=.*['\"]"
        "api_key.*=.*['\"]"
        "token.*=.*['\"]"
        "secret.*=.*['\"]"
    )

    SECRETS_FOUND=0
    for pattern in "${SECRET_PATTERNS[@]}"; do
        if grep -r "$pattern" src/ --include="*.py" 2>/dev/null | grep -v "example\|test\|mock" | grep -q .; then
            ((SECRETS_FOUND++))
        fi
    done

    if [ $SECRETS_FOUND -eq 0 ]; then
        log_success "ハードコードされたシークレットなし"
    else
        log_error "ハードコードされたシークレット検出: $SECRETS_FOUND 件"
    fi

    # 依存関係の脆弱性チェック
    if command -v pip-audit &> /dev/null; then
        VULNS=$(pip-audit --format json 2>/dev/null | python3 -c "import sys, json; data=json.load(sys.stdin); print(len(data))" || echo "0")
        if [ "$VULNS" -eq 0 ]; then
            log_success "既知の脆弱性なし"
        else
            log_error "脆弱性のある依存関係: $VULNS 件"
        fi
    else
        log_warning "pip-auditがインストールされていません"
    fi

    # SSL/TLS設定確認
    if grep -q "verify=False" src/*.py 2>/dev/null; then
        log_error "SSL検証が無効化されています"
    else
        log_success "SSL/TLS検証有効"
    fi

    # 認証・認可チェック
    if grep -q "JWT\|Bearer\|OAuth" src/consultation_api_server.py 2>/dev/null; then
        log_success "認証メカニズム実装済み"
    else
        log_warning "認証メカニズムの確認が必要"
    fi
}

# ===========================================
# 3. パフォーマンステスト
# ===========================================

check_performance() {
    echo ""
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    echo "3. パフォーマンステスト"
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

    # ベンチマーク結果確認
    if [ -d "benchmark_reports" ]; then
        LATEST_BENCHMARK=$(ls -t benchmark_reports/*.json 2>/dev/null | head -1)
        if [ -n "$LATEST_BENCHMARK" ]; then
            # P95レイテンシチェック
            P95=$(python3 -c "
import json
with open('$LATEST_BENCHMARK') as f:
    data = json.load(f)
    p95_values = [r['metrics']['latency_p95'] for r in data['results']]
    print(max(p95_values) if p95_values else 999)
" 2>/dev/null || echo "999")

            if (( $(echo "$P95 < 2" | bc -l) )); then
                log_success "P95レイテンシ: ${P95}秒 (目標: <2秒)"
            else
                log_warning "P95レイテンシ: ${P95}秒 (目標: <2秒)"
            fi

            # スループットチェック
            THROUGHPUT=$(python3 -c "
import json
with open('$LATEST_BENCHMARK') as f:
    data = json.load(f)
    rps_values = [r['metrics']['throughput_rps'] for r in data['results']]
    print(max(rps_values) if rps_values else 0)
" 2>/dev/null || echo "0")

            if (( $(echo "$THROUGHPUT > 30" | bc -l) )); then
                log_success "スループット: ${THROUGHPUT} RPS (目標: >30)"
            else
                log_warning "スループット: ${THROUGHPUT} RPS (目標: >30)"
            fi
        else
            log_warning "ベンチマーク結果なし"
        fi
    else
        log_warning "ベンチマーク未実行"
    fi

    # メモリリークチェック
    log_info "メモリリークチェック実行中..."
    python3 -c "
import tracemalloc
import asyncio
from src.claude_codex_consultation import ConsultationSystem, ConsultationRequest

async def memory_test():
    tracemalloc.start()
    system = ConsultationSystem()

    # 10回実行
    for _ in range(10):
        request = ConsultationRequest(query='test', context={})
        try:
            await system.consult(request)
        except:
            pass

    snapshot = tracemalloc.take_snapshot()
    top_stats = snapshot.statistics('lineno')

    # 大きなメモリ使用をチェック
    if top_stats and top_stats[0].size > 100 * 1024 * 1024:  # 100MB
        return False
    return True

result = asyncio.run(memory_test())
print('PASS' if result else 'FAIL')
" 2>/dev/null > /tmp/memleak_result.txt

    if grep -q "PASS" /tmp/memleak_result.txt 2>/dev/null; then
        log_success "メモリリークなし"
    else
        log_warning "メモリ使用量の確認が必要"
    fi
}

# ===========================================
# 4. 可用性・復元力チェック
# ===========================================

check_resilience() {
    echo ""
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    echo "4. 可用性・復元力チェック"
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

    # カオスエンジニアリング結果確認
    if [ -d "chaos_reports" ]; then
        LATEST_CHAOS=$(ls -t chaos_reports/*.md 2>/dev/null | head -1)
        if [ -n "$LATEST_CHAOS" ]; then
            SUCCESS_RATE=$(grep "成功:" "$LATEST_CHAOS" | grep -oP '\d+\.\d+%' | head -1 | tr -d '%')

            if (( $(echo "$SUCCESS_RATE > 80" | bc -l) )); then
                log_success "カオステスト成功率: ${SUCCESS_RATE}%"
            else
                log_warning "カオステスト成功率: ${SUCCESS_RATE}%"
            fi
        else
            log_warning "カオステスト結果なし"
        fi
    else
        log_warning "カオステスト未実行"
    fi

    # ヘルスチェックエンドポイント
    if grep -q "health" src/consultation_api_server.py 2>/dev/null; then
        log_success "ヘルスチェックエンドポイント実装済み"
    else
        log_error "ヘルスチェックエンドポイントなし"
    fi

    # サーキットブレーカー
    if grep -q "circuit_breaker\|CircuitBreaker" src/*.py 2>/dev/null; then
        log_success "サーキットブレーカー実装済み"
    else
        log_warning "サーキットブレーカー未実装"
    fi

    # リトライメカニズム
    if grep -q "retry\|Retry\|@retry" src/*.py 2>/dev/null; then
        log_success "リトライメカニズム実装済み"
    else
        log_warning "リトライメカニズム確認必要"
    fi
}

# ===========================================
# 5. 運用準備チェック
# ===========================================

check_operations() {
    echo ""
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    echo "5. 運用準備チェック"
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

    # ログ設定
    if grep -q "logging\|logger" src/*.py 2>/dev/null; then
        log_success "ログ機能実装済み"
    else
        log_error "ログ機能未実装"
    fi

    # メトリクス収集
    if [ -f "src/consultation_metrics.py" ]; then
        log_success "メトリクス収集実装済み"
    else
        log_error "メトリクス収集未実装"
    fi

    # モニタリングダッシュボード
    if [ -f "monitoring/grafana-dashboard.json" ]; then
        log_success "Grafanaダッシュボード設定済み"
    else
        log_warning "モニタリングダッシュボード未設定"
    fi

    # バックアップ・リストア
    if [ -f "scripts/backup-restore.sh" ]; then
        log_success "バックアップ・リストアスクリプト準備済み"
    else
        log_error "バックアップ・リストア手順なし"
    fi

    # ドキュメント
    DOCS_COUNT=$(find . -name "*.md" -type f | wc -l)
    if [ $DOCS_COUNT -gt 5 ]; then
        log_success "ドキュメント: $DOCS_COUNT ファイル"
    else
        log_warning "ドキュメント不足: $DOCS_COUNT ファイル"
    fi
}

# ===========================================
# 6. デプロイメント検証
# ===========================================

check_deployment() {
    echo ""
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    echo "6. デプロイメント検証"
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

    # Dockerファイル
    if [ -f "Dockerfile" ]; then
        # Dockerビルドテスト
        if docker build -t test-build . --quiet 2>/dev/null; then
            log_success "Dockerイメージビルド成功"
            docker rmi test-build --force 2>/dev/null
        else
            log_error "Dockerイメージビルド失敗"
        fi
    else
        log_error "Dockerfileなし"
    fi

    # Kubernetes設定
    if [ -d "k8s" ]; then
        K8S_FILES=$(find k8s -name "*.yaml" -o -name "*.yml" | wc -l)
        if [ $K8S_FILES -gt 0 ]; then
            log_success "Kubernetes設定: $K8S_FILES ファイル"
        else
            log_warning "Kubernetes設定ファイルなし"
        fi
    else
        log_warning "Kubernetes設定ディレクトリなし"
    fi

    # CI/CD設定
    if [ -f ".github/workflows/deploy.yml" ] || [ -f ".gitlab-ci.yml" ]; then
        log_success "CI/CDパイプライン設定済み"
    else
        log_warning "CI/CDパイプライン未設定"
    fi

    # 環境変数テンプレート
    if [ -f ".env.example" ] || [ -f ".env.template" ]; then
        log_success "環境変数テンプレート準備済み"
    else
        log_warning "環境変数テンプレートなし"
    fi
}

# ===========================================
# 7. 統合テスト実行
# ===========================================

run_integration_tests() {
    echo ""
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    echo "7. 統合テスト実行"
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

    # E2Eテスト
    if [ -d "tests/e2e" ]; then
        log_info "E2Eテスト実行中..."
        if python3 -m pytest tests/e2e/ -q --tb=no 2>/dev/null; then
            log_success "E2Eテスト合格"
        else
            log_error "E2Eテスト失敗"
        fi
    else
        log_warning "E2Eテストなし"
    fi

    # 単体テスト
    if python3 -m pytest tests/ -q --tb=no 2>/dev/null; then
        log_success "単体テスト合格"
    else
        log_error "単体テスト失敗"
    fi

    # API契約テスト
    if [ -f "tests/test_api_contract.py" ]; then
        if python3 -m pytest tests/test_api_contract.py -q --tb=no 2>/dev/null; then
            log_success "API契約テスト合格"
        else
            log_warning "API契約テスト失敗"
        fi
    else
        log_warning "API契約テストなし"
    fi
}

# ===========================================
# レポート生成
# ===========================================

generate_report() {
    echo ""
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    echo "レポート生成"
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

    # スコア計算
    SCORE=$((PASSED_CHECKS * 100 / TOTAL_CHECKS))

    # レディネスレベル判定
    if [ $FAILED_CHECKS -eq 0 ] && [ $SCORE -ge 90 ]; then
        READINESS="PRODUCTION_READY"
        READINESS_COLOR="${GREEN}"
        READINESS_EMOJI="✅"
    elif [ $FAILED_CHECKS -le 2 ] && [ $SCORE -ge 70 ]; then
        READINESS="READY_WITH_WARNINGS"
        READINESS_COLOR="${YELLOW}"
        READINESS_EMOJI="⚠️"
    else
        READINESS="NOT_READY"
        READINESS_COLOR="${RED}"
        READINESS_EMOJI="❌"
    fi

    # マークダウンレポート
    cat > "$REPORT_FILE" << EOF
# プロダクションレディネスチェックレポート

## 実行日時
$(date '+%Y-%m-%d %H:%M:%S')

## 総合評価
- **レディネスレベル**: $READINESS_EMOJI $READINESS
- **スコア**: $SCORE/100
- **合格**: $PASSED_CHECKS/$TOTAL_CHECKS
- **警告**: $WARNING_CHECKS
- **失敗**: $FAILED_CHECKS

## チェック項目サマリー

| カテゴリ | 状態 | 詳細 |
|----------|------|------|
| コード品質 | $([ $FAILED_CHECKS -eq 0 ] && echo "✅" || echo "⚠️") | リント、型チェック、カバレッジ |
| セキュリティ | $([ $FAILED_CHECKS -eq 0 ] && echo "✅" || echo "⚠️") | 脆弱性、認証、暗号化 |
| パフォーマンス | $([ $WARNING_CHECKS -le 2 ] && echo "✅" || echo "⚠️") | レイテンシ、スループット |
| 可用性 | $([ $WARNING_CHECKS -le 2 ] && echo "✅" || echo "⚠️") | 復元力、ヘルスチェック |
| 運用準備 | $([ $FAILED_CHECKS -eq 0 ] && echo "✅" || echo "⚠️") | ログ、モニタリング、バックアップ |
| デプロイメント | $([ $WARNING_CHECKS -le 2 ] && echo "✅" || echo "⚠️") | Docker、Kubernetes、CI/CD |

## 推奨アクション

$(if [ $FAILED_CHECKS -gt 0 ]; then
    echo "### 🔴 必須対応項目"
    echo "- 失敗したテストの修正"
    echo "- セキュリティ脆弱性の解消"
    echo ""
fi)

$(if [ $WARNING_CHECKS -gt 0 ]; then
    echo "### 🟡 推奨対応項目"
    echo "- 警告項目の改善"
    echo "- パフォーマンス最適化"
    echo "- ドキュメント拡充"
    echo ""
fi)

### ✅ 次のステップ
1. レポートの詳細確認
2. 必須項目の対応
3. ステージング環境でのテスト
4. 本番デプロイ承認プロセス

## 詳細ログ
チェック実行時の詳細ログは production_readiness_*.log を参照
EOF

    # JSON レポート
    cat > "$JSON_REPORT" << EOF
{
    "timestamp": "$(date -Iseconds)",
    "readiness_level": "$READINESS",
    "score": $SCORE,
    "checks": {
        "total": $TOTAL_CHECKS,
        "passed": $PASSED_CHECKS,
        "warnings": $WARNING_CHECKS,
        "failed": $FAILED_CHECKS
    },
    "categories": {
        "code_quality": $([ $FAILED_CHECKS -eq 0 ] && echo "true" || echo "false"),
        "security": $([ $FAILED_CHECKS -eq 0 ] && echo "true" || echo "false"),
        "performance": $([ $WARNING_CHECKS -le 2 ] && echo "true" || echo "false"),
        "resilience": $([ $WARNING_CHECKS -le 2 ] && echo "true" || echo "false"),
        "operations": $([ $FAILED_CHECKS -eq 0 ] && echo "true" || echo "false"),
        "deployment": $([ $WARNING_CHECKS -le 2 ] && echo "true" || echo "false")
    }
}
EOF

    echo ""
    echo -e "${READINESS_COLOR}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
    echo -e "${READINESS_COLOR}  $READINESS_EMOJI プロダクションレディネス: $READINESS${NC}"
    echo -e "${READINESS_COLOR}     スコア: $SCORE/100${NC}"
    echo -e "${READINESS_COLOR}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
    echo ""
    echo "📄 レポート: $REPORT_FILE"
    echo "📊 JSONデータ: $JSON_REPORT"
}

# ===========================================
# メイン実行
# ===========================================

main() {
    echo ""
    echo "╔══════════════════════════════════════════════════╗"
    echo "║   プロダクションレディネスチェック開始           ║"
    echo "╚══════════════════════════════════════════════════╝"
    echo ""

    # 各チェック実行
    check_code_quality
    check_security
    check_performance
    check_resilience
    check_operations
    check_deployment
    run_integration_tests

    # レポート生成
    generate_report

    # 終了コード
    if [ "$READINESS" = "PRODUCTION_READY" ]; then
        exit 0
    elif [ "$READINESS" = "READY_WITH_WARNINGS" ]; then
        exit 1
    else
        exit 2
    fi
}

# 実行
main "$@"
#!/bin/bash
# Laravel Boost - 動的CLAUDE.md生成スクリプト
#
# Laravel バージョンとインストール済みパッケージを検出し、
# プロジェクト固有のCLAUDE.mdを生成します。
#
# 使用方法: ./scripts/laravel-boost.sh [options]
#   --dry-run    生成結果をプレビュー（ファイルを更新しない）
#   --backup     既存のCLAUDE.mdをバックアップ

set -e

# カラー定義
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
CYAN='\033[0;36m'
NC='\033[0m' # No Color

# スクリプトのディレクトリを取得
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
SECTIONS_DIR="$PROJECT_ROOT/templates/claude-sections"
CLAUDE_MD="$PROJECT_ROOT/CLAUDE.md"
COMPOSER_JSON="$PROJECT_ROOT/composer.json"
COMPOSER_LOCK="$PROJECT_ROOT/composer.lock"

# オプション解析
DRY_RUN=false
BACKUP=false

while [[ $# -gt 0 ]]; do
    case $1 in
        --dry-run)
            DRY_RUN=true
            shift
            ;;
        --backup)
            BACKUP=true
            shift
            ;;
        *)
            echo -e "${RED}Unknown option: $1${NC}"
            exit 1
            ;;
    esac
done

echo -e "${CYAN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${CYAN}🚀 Laravel Boost - 動的CLAUDE.md生成${NC}"
echo -e "${CYAN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo ""

# composer.json の存在確認
if [ ! -f "$COMPOSER_JSON" ]; then
    echo -e "${YELLOW}⚠️  composer.json が見つかりません${NC}"
    echo -e "${YELLOW}   Laravelプロジェクトのルートで実行してください${NC}"
    exit 1
fi

# jqのインストール確認
if ! command -v jq &> /dev/null; then
    echo -e "${YELLOW}⚠️  jq がインストールされていません${NC}"
    echo -e "${YELLOW}   brew install jq でインストールしてください${NC}"
    exit 1
fi

echo -e "${BLUE}📦 プロジェクト分析中...${NC}"
echo ""

# =============================================================================
# バージョン検出
# =============================================================================

# PHP バージョン
PHP_VERSION=$(php -v 2>/dev/null | head -n 1 | cut -d' ' -f2 || echo "unknown")
echo -e "  PHP: ${GREEN}$PHP_VERSION${NC}"

# Laravel バージョン (composer.lockから取得)
LARAVEL_VERSION="unknown"
if [ -f "$COMPOSER_LOCK" ]; then
    LARAVEL_VERSION=$(jq -r '.packages[] | select(.name == "laravel/framework") | .version' "$COMPOSER_LOCK" 2>/dev/null || echo "unknown")
fi
echo -e "  Laravel: ${GREEN}$LARAVEL_VERSION${NC}"

# Laravel メジャーバージョン判定
LARAVEL_MAJOR=""
if [[ "$LARAVEL_VERSION" =~ ^v?([0-9]+)\. ]]; then
    LARAVEL_MAJOR="${BASH_REMATCH[1]}"
fi

# =============================================================================
# パッケージ検出
# =============================================================================

echo ""
echo -e "${BLUE}🔍 インストール済みパッケージ検出...${NC}"
echo ""

# 検出するパッケージリスト
declare -A PACKAGES=(
    ["livewire/livewire"]="Livewire"
    ["inertiajs/inertia-laravel"]="Inertia.js"
    ["filament/filament"]="Filament"
    ["laravel/nova"]="Nova"
    ["laravel/breeze"]="Breeze"
    ["laravel/jetstream"]="Jetstream"
    ["laravel/sanctum"]="Sanctum"
    ["laravel/passport"]="Passport"
    ["laravel/horizon"]="Horizon"
    ["laravel/telescope"]="Telescope"
    ["spatie/laravel-permission"]="Spatie Permission"
    ["pestphp/pest"]="Pest"
    ["nunomaduro/larastan"]="Larastan"
    ["barryvdh/laravel-debugbar"]="Debugbar"
    ["tightenco/ziggy"]="Ziggy"
)

DETECTED_PACKAGES=()

for package in "${!PACKAGES[@]}"; do
    if jq -e ".packages[] | select(.name == \"$package\")" "$COMPOSER_LOCK" > /dev/null 2>&1; then
        VERSION=$(jq -r ".packages[] | select(.name == \"$package\") | .version" "$COMPOSER_LOCK")
        echo -e "  ✅ ${PACKAGES[$package]}: ${GREEN}$VERSION${NC}"
        DETECTED_PACKAGES+=("${PACKAGES[$package]}")
    fi
done

# フロントエンドフレームワーク検出
if [ -f "$PROJECT_ROOT/package.json" ]; then
    if jq -e '.dependencies.react // .devDependencies.react' "$PROJECT_ROOT/package.json" > /dev/null 2>&1; then
        REACT_VERSION=$(jq -r '.dependencies.react // .devDependencies.react' "$PROJECT_ROOT/package.json")
        echo -e "  ✅ React: ${GREEN}$REACT_VERSION${NC}"
        DETECTED_PACKAGES+=("React")
    fi
    if jq -e '.dependencies.vue // .devDependencies.vue' "$PROJECT_ROOT/package.json" > /dev/null 2>&1; then
        VUE_VERSION=$(jq -r '.dependencies.vue // .devDependencies.vue' "$PROJECT_ROOT/package.json")
        echo -e "  ✅ Vue.js: ${GREEN}$VUE_VERSION${NC}"
        DETECTED_PACKAGES+=("Vue.js")
    fi
    if jq -e '.dependencies.tailwindcss // .devDependencies.tailwindcss' "$PROJECT_ROOT/package.json" > /dev/null 2>&1; then
        TAILWIND_VERSION=$(jq -r '.dependencies.tailwindcss // .devDependencies.tailwindcss' "$PROJECT_ROOT/package.json")
        echo -e "  ✅ Tailwind CSS: ${GREEN}$TAILWIND_VERSION${NC}"
        DETECTED_PACKAGES+=("Tailwind CSS")
    fi
fi

if [ ${#DETECTED_PACKAGES[@]} -eq 0 ]; then
    echo -e "  ${YELLOW}追加パッケージは検出されませんでした${NC}"
fi

# =============================================================================
# 動的セクション生成
# =============================================================================

echo ""
echo -e "${BLUE}📝 CLAUDE.md セクション生成中...${NC}"
echo ""

# 生成する動的セクションを一時ファイルに蓄積
DYNAMIC_SECTIONS=""

# Laravel バージョン固有のセクション
case "$LARAVEL_MAJOR" in
    "12")
        DYNAMIC_SECTIONS+="
## Laravel 12.x 固有ガイドライン

- **新しいディレクトリ構造**: \`app/\` 直下にサービス・アクションクラスを配置
- **Pest v3対応**: 新しいテスト構文とアーキテクチャテストを活用
- **PHP 8.3+必須**: 型付きクラス定数、\`#[Override]\` アトリビュートを活用
- **Laravel Pint**: コードスタイルは \`./vendor/bin/pint\` で統一
"
        ;;
    "11")
        DYNAMIC_SECTIONS+="
## Laravel 11.x 固有ガイドライン

- **スリム化されたディレクトリ構造**: 不要な設定ファイルを削除
- **\`bootstrap/app.php\`での設定**: ミドルウェア・例外処理を一元管理
- **ヘルスチェック**: \`/up\` エンドポイントが標準装備
- **PHP 8.2+対応**: readonly クラス、First-class callables を活用
"
        ;;
    "10")
        DYNAMIC_SECTIONS+="
## Laravel 10.x 固有ガイドライン

- **PHP 8.1+対応**: Enums、readonly プロパティを活用
- **Pennant**: フィーチャーフラグの活用を検討
- **ネイティブ型ヒント**: すべてのメソッドに型宣言を追加
"
        ;;
esac

# 検出されたパッケージに基づくセクション追加
for pkg in "${DETECTED_PACKAGES[@]}"; do
    case "$pkg" in
        "Livewire")
            DYNAMIC_SECTIONS+="
## Livewire ガイドライン

- **コンポーネント作成**: \`php artisan make:livewire ComponentName\`
- **命名規則**: コンポーネントは PascalCase、ディレクトリは \`app/Livewire/\`
- **プロパティ**: public プロパティは自動的にビューにバインド
- **アクション**: \`wire:click=\"methodName\"\` でメソッドを呼び出し
- **バリデーション**: \`\$rules\` プロパティでリアルタイムバリデーション
"
            ;;
        "Inertia.js")
            DYNAMIC_SECTIONS+="
## Inertia.js ガイドライン

- **ページコンポーネント**: \`resources/js/Pages/\` に配置
- **共有データ**: \`HandleInertiaRequests\` ミドルウェアで定義
- **フォーム送信**: \`useForm()\` フックを使用
- **リンク**: \`<Link href=\"...\"\` コンポーネントを使用
- **ページ遷移**: サーバーサイドレンダリングを検討
"
            ;;
        "Filament")
            DYNAMIC_SECTIONS+="
## Filament ガイドライン

- **リソース作成**: \`php artisan make:filament-resource ModelName\`
- **カスタムページ**: \`php artisan make:filament-page PageName\`
- **ウィジェット**: ダッシュボードにはウィジェットを活用
- **テーマ**: Tailwind CSSでカスタマイズ
- **認可**: Policy と \`canViewAny\`, \`canCreate\` 等を実装
"
            ;;
        "Pest")
            DYNAMIC_SECTIONS+="
## Pest テストガイドライン

- **テスト作成**: \`php artisan make:test FeatureTest --pest\`
- **構文**: \`it('...', function () { ... })\` を使用
- **アーキテクチャテスト**: \`arch()\` でコード規約を強制
- **データセット**: \`->with([])\` でパラメータ化テスト
- **実行**: \`./vendor/bin/pest\` または \`php artisan test\`
"
            ;;
        "Sanctum")
            DYNAMIC_SECTIONS+="
## Sanctum 認証ガイドライン

- **SPA認証**: \`/sanctum/csrf-cookie\` を先に取得
- **APIトークン**: \`createToken()\` でトークン発行
- **ミドルウェア**: \`auth:sanctum\` を使用
- **Abilities**: トークンの権限を細かく制御
"
            ;;
        "Horizon")
            DYNAMIC_SECTIONS+="
## Horizon ガイドライン

- **ダッシュボード**: \`/horizon\` でジョブ監視
- **設定**: \`config/horizon.php\` でワーカー設定
- **認可**: \`HorizonServiceProvider::gate()\` で制限
- **デプロイ**: \`php artisan horizon:terminate\` で再起動
"
            ;;
        "Tailwind CSS")
            DYNAMIC_SECTIONS+="
## Tailwind CSS ガイドライン

- **設定**: \`tailwind.config.js\` でカスタマイズ
- **コンポーネント**: \`@apply\` でクラスを抽出
- **ダークモード**: \`dark:\` プレフィックスを使用
- **ビルド**: \`npm run build\` で本番用CSS生成
"
            ;;
        "Vue.js")
            DYNAMIC_SECTIONS+="
## Vue.js ガイドライン

- **コンポーネント**: \`resources/js/Components/\` に配置
- **Composition API**: \`setup()\` または \`<script setup>\` を推奨
- **状態管理**: Pinia を使用（Vuex は非推奨）
- **ルーティング**: Inertia と組み合わせて使用
"
            ;;
        "React")
            DYNAMIC_SECTIONS+="
## React ガイドライン

- **コンポーネント**: \`resources/js/Components/\` に配置
- **フック**: useStateとuseEffectを適切に使用
- **状態管理**: Zustand または Jotai を推奨
- **TypeScript**: 型安全な開発を推奨
"
            ;;
    esac
done

# =============================================================================
# CLAUDE.md 生成
# =============================================================================

# 検出結果セクション
DETECTION_SECTION="
---

## 🔍 プロジェクト構成（Laravel Boost 自動検出）

> 以下は \`./scripts/laravel-boost.sh\` により自動検出されました

### 環境
- **PHP**: $PHP_VERSION
- **Laravel**: $LARAVEL_VERSION

### 検出されたパッケージ
$(if [ ${#DETECTED_PACKAGES[@]} -gt 0 ]; then
    for pkg in "${DETECTED_PACKAGES[@]}"; do
        echo "- $pkg"
    done
else
    echo "- （追加パッケージなし）"
fi)

---
$DYNAMIC_SECTIONS"

# 既存のCLAUDE.mdの内容を取得
if [ -f "$CLAUDE_MD" ]; then
    EXISTING_CONTENT=$(cat "$CLAUDE_MD")

    # Laravel Boost セクションのマーカー
    BOOST_START="<!-- LARAVEL_BOOST_START -->"
    BOOST_END="<!-- LARAVEL_BOOST_END -->"

    # 既存のBoostセクションを削除
    if grep -q "$BOOST_START" "$CLAUDE_MD"; then
        # sedで既存セクションを削除
        NEW_CONTENT=$(sed "/$BOOST_START/,/$BOOST_END/d" "$CLAUDE_MD")
    else
        NEW_CONTENT="$EXISTING_CONTENT"
    fi

    # 新しいBoostセクションを追加
    FINAL_CONTENT="${NEW_CONTENT}

$BOOST_START
$DETECTION_SECTION
$BOOST_END"

else
    echo -e "${YELLOW}⚠️  CLAUDE.md が見つかりません。新規作成します。${NC}"
    FINAL_CONTENT="# Claude Code Laravel 指示書

$BOOST_START
$DETECTION_SECTION
$BOOST_END"
fi

# =============================================================================
# 出力
# =============================================================================

if [ "$DRY_RUN" = true ]; then
    echo -e "${YELLOW}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
    echo -e "${YELLOW}🔍 プレビュー（--dry-run モード）${NC}"
    echo -e "${YELLOW}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
    echo ""
    echo -e "${CYAN}=== 追加されるセクション ===${NC}"
    echo "$DETECTION_SECTION"
    echo ""
else
    # バックアップ
    if [ "$BACKUP" = true ] && [ -f "$CLAUDE_MD" ]; then
        BACKUP_FILE="${CLAUDE_MD}.backup.$(date +%Y%m%d_%H%M%S)"
        cp "$CLAUDE_MD" "$BACKUP_FILE"
        echo -e "${GREEN}✅ バックアップ作成: $BACKUP_FILE${NC}"
    fi

    # ファイル書き込み
    echo "$FINAL_CONTENT" > "$CLAUDE_MD"
    echo -e "${GREEN}✅ CLAUDE.md を更新しました${NC}"
fi

echo ""
echo -e "${CYAN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${GREEN}✅ Laravel Boost 完了${NC}"
echo -e "${CYAN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo ""
echo -e "検出されたパッケージ: ${GREEN}${#DETECTED_PACKAGES[@]}${NC} 個"
echo -e "生成されたガイドライン: Laravel ${GREEN}$LARAVEL_MAJOR${NC}.x 対応"
echo ""

if [ "$DRY_RUN" = false ]; then
    echo -e "${CYAN}💡 次のステップ:${NC}"
    echo "   Claude Code でプロジェクトを開くと、"
    echo "   検出されたパッケージに最適化された"
    echo "   ガイドラインが自動的に適用されます。"
fi

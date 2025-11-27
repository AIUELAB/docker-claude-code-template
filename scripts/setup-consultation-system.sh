#!/bin/bash
#
# Claude Code + Codex MCP 協議システムのセットアップ
#
# このスクリプトは協議システムの環境をセットアップし、
# Codex MCPサーバーが利用可能か確認します。

set -e

echo "=================================="
echo "🤝 Claude Code + Codex MCP 協議システム セットアップ"
echo "=================================="

# カラー出力の定義
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# プロジェクトルートディレクトリ
PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$PROJECT_ROOT"

# 1. Python環境の確認
echo -e "\n${BLUE}📦 Python環境を確認中...${NC}"
if [ -d "venv" ]; then
    echo -e "${GREEN}✓ 仮想環境が見つかりました${NC}"
    source venv/bin/activate
else
    echo -e "${YELLOW}! 仮想環境が見つかりません。作成します...${NC}"
    python3 -m venv venv
    source venv/bin/activate
    pip install --upgrade pip
fi

# 2. 必要なPythonパッケージの確認
echo -e "\n${BLUE}📦 必要なパッケージを確認中...${NC}"
REQUIRED_PACKAGES="asyncio dataclasses logging subprocess pathlib"
for package in $REQUIRED_PACKAGES; do
    python -c "import $package" 2>/dev/null && echo -e "${GREEN}✓ $package${NC}" || echo -e "${YELLOW}! $package は標準ライブラリです${NC}"
done

# 3. Codexコマンドの確認
echo -e "\n${BLUE}🔍 Codex MCPサーバーを確認中...${NC}"

# Codexの場所を探す
CODEX_FOUND=false
CODEX_PATH=""

# 可能なパスをチェック
POSSIBLE_PATHS=(
    "$(which codex 2>/dev/null || true)"
    "$HOME/.local/bin/codex"
    "/usr/local/bin/codex"
    "./mcp-servers/codex/codex"
)

for path in "${POSSIBLE_PATHS[@]}"; do
    if [ -n "$path" ] && [ -x "$path" ]; then
        CODEX_PATH="$path"
        CODEX_FOUND=true
        echo -e "${GREEN}✓ Codexが見つかりました: $CODEX_PATH${NC}"
        break
    fi
done

if [ "$CODEX_FOUND" = false ]; then
    echo -e "${YELLOW}⚠️  Codexコマンドが見つかりません${NC}"
    echo -e "${YELLOW}   Codexのインストールが必要です:${NC}"
    echo -e "${YELLOW}   npm install -g @openai/codex または${NC}"
    echo -e "${YELLOW}   ./scripts/setup-codex-mcp.sh を実行してください${NC}"
else
    # バージョン確認
    echo -e "\n${BLUE}📋 Codexバージョン情報:${NC}"
    $CODEX_PATH --version 2>/dev/null || echo -e "${YELLOW}バージョン情報を取得できません${NC}"
fi

# 4. OpenAI APIキーの確認
echo -e "\n${BLUE}🔑 APIキーを確認中...${NC}"

API_KEY_FOUND=false

# .envファイルをチェック
if [ -f ".env" ]; then
    if grep -q "OPENAI_API_KEY" .env; then
        echo -e "${GREEN}✓ .envにOPENAI_API_KEYが設定されています${NC}"
        API_KEY_FOUND=true
    fi
fi

# .env.mcpファイルをチェック
if [ -f ".env.mcp" ]; then
    if grep -q "OPENAI_API_KEY" .env.mcp; then
        echo -e "${GREEN}✓ .env.mcpにOPENAI_API_KEYが設定されています${NC}"
        API_KEY_FOUND=true
    fi
fi

# 環境変数をチェック
if [ -n "$OPENAI_API_KEY" ]; then
    echo -e "${GREEN}✓ 環境変数OPENAI_API_KEYが設定されています${NC}"
    API_KEY_FOUND=true
fi

if [ "$API_KEY_FOUND" = false ]; then
    echo -e "${YELLOW}⚠️  OPENAI_API_KEYが設定されていません${NC}"
    echo -e "${YELLOW}   .envまたは.env.mcpファイルに設定してください${NC}"
fi

# 5. 協議システムのテスト
echo -e "\n${BLUE}🧪 協議システムのテストを実行中...${NC}"

# テストスクリプトの作成
cat > /tmp/test_consultation.py << 'EOF'
#!/usr/bin/env python3
import asyncio
import sys
from pathlib import Path

# プロジェクトのsrcディレクトリをパスに追加
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root / "src"))

try:
    from claude_codex_consultation import (
        ClaudeCodexConsultation,
        ConsultationRequest,
        AnalysisMode
    )

    async def test_basic():
        """基本的なテスト"""
        consultation = ClaudeCodexConsultation(codex_profile="safe")
        request = ConsultationRequest(
            query="Hello World プログラムを作成",
            mode=AnalysisMode.SIMPLE
        )

        result = await consultation.consult(request)
        print(f"✓ 協議システムが動作しています")
        print(f"  信頼度: {result.confidence:.2%}")
        return True

    # テスト実行
    success = asyncio.run(test_basic())
    sys.exit(0 if success else 1)

except ImportError as e:
    print(f"✗ モジュールのインポートに失敗: {e}")
    sys.exit(1)
except Exception as e:
    print(f"✗ テスト中にエラーが発生: {e}")
    sys.exit(1)
EOF

# テストを実行
if python /tmp/test_consultation.py 2>/dev/null; then
    echo -e "${GREEN}✓ 協議システムのテストが成功しました${NC}"
else
    echo -e "${YELLOW}⚠️ 協議システムのテストで問題が発生しました${NC}"
    echo -e "${YELLOW}   詳細は examples/claude_codex_consultation_examples.py を確認してください${NC}"
fi

# 6. 使用方法の表示
echo -e "\n${BLUE}📖 使用方法${NC}"
echo "=================================="
echo ""
echo "1. Pythonから直接使用:"
echo "   python src/claude_codex_consultation.py"
echo ""
echo "2. 実践例を実行:"
echo "   python examples/claude_codex_consultation_examples.py"
echo ""
echo "3. Pythonコード内で使用:"
cat << 'EOF'
   from claude_codex_consultation import (
       ClaudeCodexConsultation,
       ConsultationRequest,
       AnalysisMode
   )

   consultation = ClaudeCodexConsultation()
   request = ConsultationRequest(
       query="複雑な問題をここに記述",
       mode=AnalysisMode.STEP_BY_STEP
   )
   result = await consultation.consult(request)
EOF

echo ""
echo "=================================="

# 7. ステータスサマリー
echo -e "\n${BLUE}📊 セットアップステータス${NC}"
echo "=================================="

if [ "$CODEX_FOUND" = true ] && [ "$API_KEY_FOUND" = true ]; then
    echo -e "${GREEN}✅ 協議システムは使用可能です！${NC}"
    echo -e "${GREEN}   Claude CodeとCodex MCPが連携して最適解を提供します。${NC}"
else
    echo -e "${YELLOW}⚠️ セットアップが不完全です${NC}"
    [ "$CODEX_FOUND" = false ] && echo -e "${RED}   ✗ Codexのインストールが必要です${NC}"
    [ "$API_KEY_FOUND" = false ] && echo -e "${RED}   ✗ OpenAI APIキーの設定が必要です${NC}"
fi

echo ""
echo "=================================="
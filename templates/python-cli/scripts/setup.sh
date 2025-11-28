#!/bin/bash
# -----------------------------------------------------------
# Python CLI プロジェクト セットアップスクリプト
# -----------------------------------------------------------
#
# 【使い方】
#   ./scripts/setup.sh          # 基本セットアップ
#   ./scripts/setup.sh --dev    # 開発用ツールも含める
#

set -e

info()    { echo -e "\033[1;34m[INFO]\033[0m $1"; }
success() { echo -e "\033[1;32m[OK]\033[0m $1"; }
warn()    { echo -e "\033[1;33m[WARN]\033[0m $1"; }
error()   { echo -e "\033[1;31m[ERROR]\033[0m $1"; exit 1; }

INSTALL_DEV=false
[[ "$1" == "--dev" ]] && INSTALL_DEV=true

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "  Python CLI プロジェクト セットアップ"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

# uvの確認
info "パッケージマネージャを確認中..."
if command -v uv &> /dev/null; then
    PM="uv"
    success "uv を使用します"
else
    PM="pip"
    warn "uvが見つかりません。pipを使用します"
fi

# venv作成
info "仮想環境を作成中..."
if [[ ! -d "venv" ]]; then
    python3 -m venv venv
fi
source venv/bin/activate
success "仮想環境を有効化しました"

# 依存関係インストール
info "依存関係をインストール中..."
if [[ "$PM" == "uv" ]]; then
    uv pip install -e .
    [[ "$INSTALL_DEV" == true ]] && uv pip install -e ".[dev]"
else
    pip install -e .
    [[ "$INSTALL_DEV" == true ]] && pip install -e ".[dev]"
fi

# 完了
echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
success "セットアップ完了！"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""
echo "【次のステップ】"
echo "  source venv/bin/activate  # 仮想環境を有効化"
echo "  my-cli --help            # CLIを実行"
echo "  my-cli hello             # サンプルコマンド"
echo ""

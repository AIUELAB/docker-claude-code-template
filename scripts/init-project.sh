#!/bin/bash
# -----------------------------------------------------------
# 新規プロジェクト初期化スクリプト（uv版）
# -----------------------------------------------------------
#
# 【このスクリプトの目的】
# テンプレートを複製した後、最初に一度だけ実行してください。
# Python仮想環境(venv)を作成し、必要なパッケージをインストールします。
#
# 【使い方】
#   ./scripts/init-project.sh          # 基本インストール
#   ./scripts/init-project.sh --dev    # 開発用ツールも含める
#   ./scripts/init-project.sh --all    # すべてのオプション機能を含める
#   ./scripts/init-project.sh --help   # ヘルプを表示
#
# 【uvとは？】
# Rust製の超高速Pythonパッケージマネージャです。
# 従来のpipより10〜100倍高速にパッケージをインストールできます。
# -----------------------------------------------------------

set -e  # エラーが発生したら即座に停止

# ========================================
# 色付きメッセージ用の関数
# ========================================
# 【初心者向け説明】
# これらの関数は、ターミナルに色付きのメッセージを表示するためのものです。
# \033[...m はANSIエスケープコードと呼ばれ、文字の色を変更します。

info()    { echo -e "\033[1;34m[INFO]\033[0m $1"; }      # 青色：情報
success() { echo -e "\033[1;32m[OK]\033[0m $1"; }        # 緑色：成功
warn()    { echo -e "\033[1;33m[WARN]\033[0m $1"; }      # 黄色：警告
error()   { echo -e "\033[1;31m[ERROR]\033[0m $1"; exit 1; }  # 赤色：エラー（終了）

# ========================================
# ヘルプ表示
# ========================================
show_help() {
    echo "使い方: ./scripts/init-project.sh [オプション]"
    echo ""
    echo "オプション:"
    echo "  --dev     開発用ツール（テスト、リンター等）もインストール"
    echo "  --all     すべてのオプション機能をインストール"
    echo "  --clean   既存のvenvを削除して再作成"
    echo "  --help    このヘルプを表示"
    echo ""
    echo "例:"
    echo "  ./scripts/init-project.sh --dev    # 開発環境をセットアップ"
    echo "  ./scripts/init-project.sh --clean  # venvを作り直す"
    exit 0
}

# ========================================
# コマンドライン引数の解析
# ========================================
INSTALL_DEV=false
INSTALL_ALL=false
CLEAN_VENV=false

for arg in "$@"; do
    case $arg in
        --dev)    INSTALL_DEV=true ;;
        --all)    INSTALL_ALL=true ;;
        --clean)  CLEAN_VENV=true ;;
        --help)   show_help ;;
        *)        warn "不明なオプション: $arg" ;;
    esac
done

# ========================================
# メイン処理開始
# ========================================
echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "  プロジェクト初期化を開始します"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

# ========================================
# ステップ1: uvのインストール確認
# ========================================
# 【初心者向け説明】
# command -v は、指定したコマンドが使えるかどうかを確認します。
# &> /dev/null は出力を捨てる（画面に表示しない）という意味です。

info "ステップ1/5: パッケージマネージャ(uv)を確認中..."

if ! command -v uv &> /dev/null; then
    warn "uvがインストールされていません。インストールします..."

    # uvのインストール（公式のインストールスクリプトを使用）
    curl -LsSf https://astral.sh/uv/install.sh | sh

    # パスを通す（現在のシェルセッションでuvを使えるようにする）
    export PATH="$HOME/.local/bin:$PATH"

    # インストール確認
    if ! command -v uv &> /dev/null; then
        error "uvのインストールに失敗しました。手動でインストールしてください。"
    fi
fi

success "uv $(uv --version) を使用します"

# ========================================
# ステップ2: Pythonバージョンの確認
# ========================================
info "ステップ2/5: Pythonバージョンを確認中..."

# .python-versionファイルから要求バージョンを読み取る
# 【初心者向け説明】
# ${VAR:-default} は、変数VARが空なら"default"を使う、という意味です。
REQUIRED_VERSION="3.11"
if [[ -f ".python-version" ]]; then
    REQUIRED_VERSION=$(cat .python-version | tr -d '[:space:]')
fi

info "必要なPythonバージョン: $REQUIRED_VERSION"

# ========================================
# ステップ3: 仮想環境(venv)の作成
# ========================================
info "ステップ3/5: 仮想環境(venv)を作成中..."

# 【初心者向け説明】
# venv（仮想環境）とは、プロジェクトごとにPythonパッケージを
# 分離して管理するための仕組みです。
# これにより、プロジェクトAとBで異なるバージョンの
# パッケージを使い分けることができます。

VENV_DIR="venv"

# 既存のvenvが存在する場合の処理
if [[ -d "$VENV_DIR" ]]; then
    if [[ "$CLEAN_VENV" == true ]]; then
        info "既存のvenvを削除します..."
        rm -rf "$VENV_DIR"
    else
        warn "既存のvenvが見つかりました。"
        echo "    - 既存のvenvを使用する場合はこのまま続行します"
        echo "    - 作り直す場合は --clean オプションを使用してください"
        echo ""
        read -p "続行しますか？ (Y/n): " response
        if [[ "$response" =~ ^[Nn]$ ]]; then
            info "中断しました。"
            exit 0
        fi
    fi
fi

# venvが存在しない場合は作成
if [[ ! -d "$VENV_DIR" ]]; then
    # uvを使ってvenvを作成
    # --python オプションで使用するPythonバージョンを指定
    uv venv "$VENV_DIR" --python "$REQUIRED_VERSION"
    success "venv ディレクトリを作成しました"
else
    info "既存のvenvを使用します"
fi

# ========================================
# ステップ4: 依存関係のインストール
# ========================================
info "ステップ4/5: 依存関係をインストール中..."

# venvを有効化
# 【初心者向け説明】
# source コマンドは、スクリプトを現在のシェルで実行します。
# これによりvenvが有効化され、pythonやpipがvenv内のものを使うようになります。
source "$VENV_DIR/bin/activate"

# 基本依存関係のインストール
info "本番用パッケージをインストール中..."

# 【初心者向け説明】
# uv pip install -r requirements.txt は、
# requirements.txtに書かれたパッケージを一括インストールします。
# uvのキャッシュ機能により、2回目以降は数秒で完了します。
uv pip install -r requirements.txt

# 開発用ツールのインストール（オプション）
if [[ "$INSTALL_DEV" == true ]] || [[ "$INSTALL_ALL" == true ]]; then
    info "開発用ツールをインストール中..."
    uv pip install -r requirements-dev.txt
fi

# すべてのオプション機能をインストール（オプション）
if [[ "$INSTALL_ALL" == true ]]; then
    info "すべてのオプション機能をインストール中..."
    # pyproject.tomlの[project.optional-dependencies]からインストール
    uv pip install -e ".[all]" 2>/dev/null || warn "オプション依存関係の一部がスキップされました"
fi

success "依存関係のインストールが完了しました"

# ========================================
# ステップ5: 環境変数と追加設定
# ========================================
info "ステップ5/5: 追加設定を確認中..."

# .envファイルの作成（存在しない場合）
if [[ ! -f ".env" ]] && [[ -f ".env.example" ]]; then
    cp .env.example .env
    warn ".env ファイルを作成しました。APIキーを設定してください。"
fi

# pre-commitフックのインストール（開発モードの場合）
if [[ "$INSTALL_DEV" == true ]] || [[ "$INSTALL_ALL" == true ]]; then
    if [[ -f ".pre-commit-config.yaml" ]]; then
        if command -v pre-commit &> /dev/null; then
            info "Git pre-commit フックをインストール中..."
            pre-commit install 2>/dev/null || warn "pre-commitフックのインストールをスキップしました"
        fi
    fi
fi

# ========================================
# 完了メッセージ
# ========================================
echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
success "セットアップが完了しました！"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""
echo "【インストールされた内容】"
echo "  - Python仮想環境: $VENV_DIR/"
echo "  - 本番用パッケージ: $(pip list 2>/dev/null | wc -l | tr -d ' ') 個"
if [[ "$INSTALL_DEV" == true ]] || [[ "$INSTALL_ALL" == true ]]; then
    echo "  - 開発用ツール: pytest, ruff, pyright など"
fi
echo ""
echo "【次のステップ】"
echo "  1. 仮想環境を有効化:"
echo "     source venv/bin/activate"
echo ""
echo "  2. APIキーを設定（必要な場合）:"
echo "     nano .env"
echo ""
echo "  3. 動作確認:"
echo "     python --version"
echo "     pip list"
echo ""
echo "  4. 仮想環境を終了するときは:"
echo "     deactivate"
echo ""

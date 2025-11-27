#!/bin/bash
# プロジェクトID初期化スクリプト
# 目的: 全AIUELABプロジェクトにプロジェクトIDを付与

# エラーが発生しても続行（個別プロジェクトの失敗を許容）
set +e

echo "=================================================================="
echo "プロジェクトID初期化 (Project ID Initialization)"
echo "=================================================================="
echo ""

# AIUELABプロジェクトディレクトリ
AIUELAB_ROOT="$HOME/Documents/AIUELAB"

if [ ! -d "$AIUELAB_ROOT" ]; then
    echo "❌ AIUELABディレクトリが見つかりません: $AIUELAB_ROOT"
    exit 1
fi

# Python仮想環境の確認
if [ ! -z "$VIRTUAL_ENV" ]; then
    echo "✅ Python仮想環境: $VIRTUAL_ENV"
else
    echo "⚠️  仮想環境が有効化されていません（オプション）"
fi

echo ""
echo "📁 プロジェクトスキャン中..."
echo ""

# プロジェクトカウンター
total=0
success=0
skip=0

for proj in "$AIUELAB_ROOT"/*; do
    if [ -d "$proj" ] && [ ! -L "$proj" ]; then
        # ディレクトリ名に問題がないかチェック
        proj_name=$(basename "$proj")

        # スキップ条件: 末尾スペース、隠しディレクトリ
        if [[ "$proj_name" =~ [[:space:]]$ ]] || [[ "$proj_name" == .* ]]; then
            echo "⏭️  スキップ: 無効なディレクトリ名 ($proj_name)"
            continue
        fi

        total=$((total + 1))

        echo "---"
        echo "📂 プロジェクト: $proj_name"

        # プロジェクトIDがすでに存在するかチェック
        if [ -f "$proj/.project_id" ]; then
            existing_id=$(cat "$proj/.project_id")
            echo "⏭️  スキップ: すでにプロジェクトID存在 ($existing_id)"
            skip=$((skip + 1))
            continue
        fi

        # プロジェクトID生成
        cd "$proj"

        # project_identity.pyの場所を探す
        if [ -f "src/project_identity.py" ]; then
            python3 src/project_identity.py "$proj"
            if [ $? -eq 0 ]; then
                success=$((success + 1))
                echo "✅ プロジェクトID生成成功"
            else
                echo "❌ プロジェクトID生成失敗"
            fi
        else
            echo "⚠️  project_identity.pyが見つかりません"
            # フォールバック: 004プロジェクトのスクリプトを使用
            python3 "$HOME/Documents/AIUELAB/004-aiuelab-project-grow-up/src/project_identity.py" "$proj"
            if [ $? -eq 0 ]; then
                success=$((success + 1))
                echo "✅ プロジェクトID生成成功（フォールバック）"
            else
                echo "❌ プロジェクトID生成失敗"
            fi
        fi
    fi
done

echo ""
echo "=================================================================="
echo "📊 初期化結果"
echo "=================================================================="
echo "合計プロジェクト: $total"
echo "新規生成: $success"
echo "スキップ: $skip"
echo ""

if [ $success -gt 0 ]; then
    echo "✅ プロジェクトID初期化完了"
    echo ""
    echo "次のステップ:"
    echo "1. 各プロジェクトの .project_id と .project_config.json を確認"
    echo "2. UnifiedMCPManagerを再起動してプロジェクト分離を有効化"
    echo ""
    echo "確認コマンド:"
    echo "  cd ~/Documents/AIUELAB/004-aiuelab-project-grow-up"
    echo "  cat .project_id"
    echo "  cat .project_config.json"
else
    echo "⚠️  新規生成されたプロジェクトIDはありません"
fi

echo "=================================================================="

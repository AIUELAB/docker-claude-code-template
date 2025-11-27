#!/bin/bash
# グローバルフック動的検出のテストスクリプト

set -e

echo "=================================================================="
echo "グローバルフック動的検出テスト"
echo "=================================================================="
echo ""

# テスト1: 004プロジェクトから実行
echo "🧪 テスト1: 004プロジェクトから実行"
cd ~/Documents/AIUELAB/004-aiuelab-project-grow-up

# ログファイルをクリア
> ~/.claude/hooks.log

# フックを実行
bash ~/.claude/hooks/user-prompt-submit-hook

# 結果を確認（2秒待機）
sleep 2
echo "📋 検出結果:"
tail -5 ~/.claude/hooks.log | grep -E "(Detected project|Session recorder)" || echo "ログ記録なし"
echo ""

# テスト2: 001プロジェクトから実行
echo "🧪 テスト2: 001プロジェクトから実行"
cd ~/Documents/AIUELAB/001-final-hourglass 2>/dev/null || echo "⏭️  001プロジェクトが存在しません、スキップ"

if [ -d ~/Documents/AIUELAB/001-final-hourglass ]; then
    cd ~/Documents/AIUELAB/001-final-hourglass

    # ログファイルをクリア
    > ~/.claude/hooks.log

    # フックを実行
    bash ~/.claude/hooks/user-prompt-submit-hook

    # 結果を確認（2秒待機）
    sleep 2
    echo "📋 検出結果:"
    tail -5 ~/.claude/hooks.log | grep -E "(Detected project|Session recorder)" || echo "ログ記録なし"
    echo ""
fi

# テスト3: 000プロジェクトから実行
echo "🧪 テスト3: 000プロジェクトから実行"
cd ~/Documents/AIUELAB/000-claude-code-template-mcp 2>/dev/null || echo "⏭️  000プロジェクトが存在しません、スキップ"

if [ -d ~/Documents/AIUELAB/000-claude-code-template-mcp ]; then
    cd ~/Documents/AIUELAB/000-claude-code-template-mcp

    # ログファイルをクリア
    > ~/.claude/hooks.log

    # フックを実行
    bash ~/.claude/hooks/user-prompt-submit-hook

    # 結果を確認（2秒待機）
    sleep 2
    echo "📋 検出結果:"
    tail -5 ~/.claude/hooks.log | grep -E "(Detected project|Session recorder)" || echo "ログ記録なし"
    echo ""
fi

echo "=================================================================="
echo "✅ テスト完了"
echo ""
echo "期待される結果:"
echo "- 各プロジェクトで正しいプロジェクトルートが検出される"
echo "- 004: /Users/admin/Documents/AIUELAB/004-aiuelab-project-grow-up"
echo "- 001: /Users/admin/Documents/AIUELAB/001-final-hourglass"
echo "- 000: /Users/admin/Documents/AIUELAB/000-claude-code-template-mcp"
echo ""
echo "フックログ全体を確認:"
echo "  cat ~/.claude/hooks.log"
echo "=================================================================="

# 元のディレクトリに戻る
cd ~/Documents/AIUELAB/004-aiuelab-project-grow-up

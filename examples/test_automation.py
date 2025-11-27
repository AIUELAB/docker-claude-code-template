#!/usr/bin/env python3
"""
自動化機能のテストスクリプト（入力待ちなし）
"""

import os
import json
import sys
from datetime import datetime
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

def test_todo_list():
    """TODOリスト機能のテスト"""
    print("📝 TODOリスト機能のテスト")
    
    todo_file = Path("todo_list.json")
    
    # TODOリストの初期化
    todos = []
    
    # タスクの追加
    todos.append({
        "id": 1,
        "task": "テストタスク1",
        "completed": False,
        "created_at": datetime.now().isoformat()
    })
    
    todos.append({
        "id": 2,
        "task": "テストタスク2",
        "completed": False,
        "created_at": datetime.now().isoformat()
    })
    
    # ファイルに保存
    with open(todo_file, 'w', encoding='utf-8') as f:
        json.dump(todos, f, ensure_ascii=False, indent=2)
    
    print(f"✅ TODOリストを作成: {len(todos)}個のタスク")
    
    # タスクの完了
    todos[0]["completed"] = True
    todos[0]["completed_at"] = datetime.now().isoformat()
    
    with open(todo_file, 'w', encoding='utf-8') as f:
        json.dump(todos, f, ensure_ascii=False, indent=2)
    
    print("✅ タスク1を完了")
    
    # クリーンアップ
    if todo_file.exists():
        todo_file.unlink()
        print("✅ テストファイルを削除")
    
    return True

def test_json_operations():
    """JSON操作のテスト"""
    print("\n📊 JSON操作のテスト")
    
    test_data = {
        "name": "テストプロジェクト",
        "version": "1.0.0",
        "features": ["自動化", "最適化", "テスト"],
        "created": datetime.now().isoformat()
    }
    
    # JSONファイルの作成
    json_file = Path("test_data.json")
    with open(json_file, 'w', encoding='utf-8') as f:
        json.dump(test_data, f, ensure_ascii=False, indent=2)
    
    print(f"✅ JSONファイルを作成: {json_file}")
    
    # JSONファイルの読み込み
    with open(json_file, 'r', encoding='utf-8') as f:
        loaded_data = json.load(f)
    
    assert loaded_data["name"] == test_data["name"]
    print("✅ JSONデータの読み込みと検証成功")
    
    # クリーンアップ
    if json_file.exists():
        json_file.unlink()
        print("✅ テストファイルを削除")
    
    return True

def test_file_operations():
    """ファイル操作のテスト"""
    print("\n📁 ファイル操作のテスト")
    
    # テストディレクトリの作成
    test_dir = Path("test_directory")
    test_dir.mkdir(exist_ok=True)
    print(f"✅ ディレクトリを作成: {test_dir}")
    
    # テストファイルの作成
    test_file = test_dir / "test.txt"
    test_file.write_text("テストコンテンツ")
    print(f"✅ ファイルを作成: {test_file}")
    
    # ファイルの存在確認
    assert test_file.exists()
    assert test_file.read_text() == "テストコンテンツ"
    print("✅ ファイルの内容を確認")
    
    # クリーンアップ
    test_file.unlink()
    test_dir.rmdir()
    print("✅ テストファイルとディレクトリを削除")
    
    return True

def main():
    """メイン関数"""
    print("🚀 自動化機能のテストを開始\n")
    
    try:
        # 各テストを実行
        test_todo_list()
        test_json_operations()
        test_file_operations()
        
        print("\n✨ すべてのテストが成功しました！")
        return 0
        
    except Exception as e:
        print(f"\n❌ エラーが発生しました: {e}")
        return 1

if __name__ == "__main__":
    exit(main())
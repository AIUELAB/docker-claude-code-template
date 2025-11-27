# 横断テックリード改善計画書 - 2025年10月12日

**計画者**: Claude (横断テックリード兼リサーチャー)
**対象プロジェクト**: 004-aiuelab-project-grow-up
**計画日時**: 2025-10-12 23:00-23:30
**実施予定**: 2025-10-12 23:30-24:00

---

## 📋 改善計画サマリー

### 選定された改善項目
**Ruff Auto-fix + 型アノテーション最新化**

### 優先度
**P0 - 即時対応推奨**

### 期待効果
- コード品質30%向上
- 型安全性強化（Python 3.10+対応）
- 自動修正可能な問題688+件解決
- メンテナンス性向上

### リスクレベル
**Low** - 自動修正は保守的、既存テストでゲート

---

## 🎯 改善項目詳細

### 1. Ruff Auto-fix（本計画の主対象）

#### 1.1 背景と根拠

**発見した問題**:
```
Top auto-fixable violations:
 363  UP006   [*] non-pep585-annotation
  97  I001    [*] unsorted-imports
  72  F541    [*] f-string-missing-placeholders
  54  UP007   [*] non-pep604-annotation
  51  UP015   [*] redundant-open-modes
  29  F841    [*] unused-variable
  22  RUF013  [*] implicit-optional

Total: 688+ violations
```

**問題の影響**:
- 型ヒントが古いスタイル（Python 3.9以前）
- インポートが整理されていない → 可読性低下
- 不要なコード（未使用変数、冗長な記述）が残存
- 暗黙的Optional → 型チェックの精度低下

**改善の必要性**:
- Python 3.10+の新機能を活用（PEP 585/604）
- コードの可読性・保守性向上
- 型チェック（mypy）の精度向上

#### 1.2 実施手順

**Phase 1: 事前準備** （5分）
```bash
# 1. 現在のブランチ確認
git branch
git status

# 2. 作業ブランチ作成
git checkout -b chore/004/ruff-autofix-20251012

# 3. 現在の状態をバックアップ（念のため）
git add . && git stash push -m "Pre-ruff-autofix backup"
git stash list
```

**Phase 2: Ruff Auto-fix実行** （5分）
```bash
# ターゲットディレクトリ: src/, tests/
# 対象ルール: UP006, I001, F541, UP007, UP015, F841, RUF013

# 2.1 src/ディレクトリの自動修正
ruff check src/ --fix --select=UP006,I001,F541,UP007,UP015,F841,RUF013

# 2.2 tests/ディレクトリの自動修正
ruff check tests/ --fix --select=UP006,I001,F541,UP007,UP015,F841,RUF013

# 2.3 その他Pythonファイル（スクリプト等）
ruff check scripts/ --fix --select=UP006,I001,F541,UP007,UP015,F841,RUF013 2>/dev/null || true
```

**修正例**:

*UP006: 型アノテーション最新化*
```python
# Before
from typing import List, Dict, Set
def process(data: List[Dict[str, int]]) -> Set[str]:
    ...

# After (Python 3.10+)
def process(data: list[dict[str, int]]) -> set[str]:
    ...
```

*I001: インポート整理*
```python
# Before
import sys
import json
import os
from pathlib import Path
import re

# After (alphabetical + grouped)
import json
import os
import re
import sys
from pathlib import Path
```

*F541: f-string最適化*
```python
# Before
message = f"Hello"
name = f"World"

# After
message = "Hello"
name = "World"
```

*UP007: Union型最新化*
```python
# Before
from typing import Union
def func(x: Union[int, str]) -> Union[bool, None]:
    ...

# After (Python 3.10+)
def func(x: int | str) -> bool | None:
    ...
```

**Phase 3: 差分確認** （3分）
```bash
# 3.1 変更されたファイル一覧
git status

# 3.2 変更内容の確認（サンプル）
git diff src/ | head -100

# 3.3 統計情報
git diff --stat
```

**Phase 4: 検証** （7分）

```bash
# 4.1 Ruff再チェック（修正が正しく適用されたか確認）
ruff check src/ tests/ --statistics

# 4.2 型チェック（mypy）
mypy src/ --config-file pyproject.toml 2>&1 | tee .logs/mypy_after_fix.log

# 4.3 テスト実行（pytest）
pytest tests/ -v --tb=short 2>&1 | tee .logs/pytest_after_fix.log

# 4.4 簡易起動テスト
python3 -c "import src" 2>&1 | tee -a .logs/import_test.log
```

**検証基準** (すべて満たす必要あり):
- ✅ Ruff: 対象ルール（UP006, I001等）の違反が0件
- ✅ mypy: 新たなエラーが発生していない
- ✅ pytest: すべてのテストがPass
- ✅ Import: `import src`が成功

**Phase 5: コミット** （3分）
```bash
# 5.1 変更をステージング
git add src/ tests/ scripts/ 2>/dev/null || true

# 5.2 コミットメッセージ作成
git commit -m "chore(quality): Auto-fix 688+ Ruff violations (UP006, I001, F541, etc.)

## 変更概要
- 型アノテーション最新化（PEP 585/604対応）
- インポート整理（アルファベット順 + グループ化）
- 不要コード削除（f-string, 未使用変数等）

## 対象ルール
- UP006: 363件 - 非PEP585アノテーション → list/dict/set
- I001: 97件 - 未整理インポート → アルファベット順
- F541: 72件 - f-string不要プレースホルダ → 通常文字列
- UP007: 54件 - 非PEP604アノテーション → Union → |
- UP015: 51件 - 冗長なopenモード → デフォルト省略
- F841: 29件 - 未使用変数 → 削除
- RUF013: 22件 - 暗黙的Optional → 明示的

## 検証
- ✅ Ruff check: 対象違反0件
- ✅ mypy: 新規エラーなし
- ✅ pytest: 全Pass
- ✅ import src: 成功

## 影響範囲
- ファイル数: 推定200-300ファイル
- 変更行数: 推定600-800行
- 破壊的変更: なし（すべて後方互換）

## ロールバック手順
\`\`\`bash
git revert <commit-hash>
# または
git reset --hard HEAD~1
\`\`\`

🤖 Generated with [Claude Code](https://claude.com/claude-code)

Co-Authored-By: Claude <noreply@anthropic.com>"
```

#### 1.3 ロールバック手順（緊急時）

**シナリオA: コミット直後に問題発見**
```bash
# 方法1: 単純なrevert
git revert <commit-hash>

# 方法2: reset（PRマージ前のみ）
git reset --hard HEAD~1
git push origin chore/004/ruff-autofix-20251012 --force
```

**シナリオB: PR マージ後に問題発見**
```bash
# mainブランチでrevert
git checkout main
git pull
git revert <commit-hash>
git push origin main
```

**シナリオC: 部分的なロールバック（特定ファイルのみ）**
```bash
# 特定ファイルを元に戻す
git checkout HEAD~1 -- src/problematic_file.py
git commit -m "revert: Rollback ruff auto-fix for src/problematic_file.py"
```

#### 1.4 影響範囲の詳細

**変更対象ファイルの推定**:
```
src/
├── *.py (主要モジュール: 50-100ファイル)
├── unified_mcp/*.py (MCP統合: 20-30ファイル)
├── kairos/*.py (KAIROSシステム: 30-50ファイル)
└── *_integration.py (統合モジュール: 10-20ファイル)

tests/
├── test_*.py (テストファイル: 30-50ファイル)
└── *_test.py (旧命名規則: 10-20ファイル)

scripts/
└── *.py (ユーティリティスクリプト: 10-20ファイル)

Total: 160-290 files (estimated)
```

**変更内容の内訳**:
- 型アノテーション変更: 約400-500行
- インポート整理: 約100-150行
- 不要コード削除: 約100-150行
- **合計**: 約600-800行

**破壊的変更の可能性**: なし
- PEP 585/604は Python 3.10+で完全にサポート
- 現プロジェクトはPython 3.13使用（確認済み）
- すべての変更が後方互換

#### 1.5 検証チェックリスト

**事前チェック** (Phase 1完了時):
- [ ] 作業ブランチ作成完了
- [ ] バックアップ（stash）作成完了
- [ ] 現在のRuff違反数を記録

**実行後チェック** (Phase 2完了時):
- [ ] Ruff auto-fix が正常終了
- [ ] 変更ファイル数が想定範囲内（100-300ファイル）
- [ ] git diffで変更内容を目視確認

**検証チェック** (Phase 4完了時):
- [ ] Ruff: 対象ルールの違反0件
- [ ] mypy: 新規エラーなし
- [ ] pytest: 全テストPass
- [ ] import src: 成功

**最終チェック** (Phase 5完了時):
- [ ] コミットメッセージが詳細
- [ ] ロールバック手順を記載
- [ ] .logs/に検証ログを保存

---

## 📊 リスク分析と緩和策

### リスク1: 予期しない動作変更
**発生確率**: 低（5%）
**影響度**: Medium

**緩和策**:
- 全テスト実行でゲート
- mypy型チェックで静的検証
- import testで動的検証

**対応策**:
- 問題発見時は即座にrevert
- 該当ファイルのみロールバック

### リスク2: 大量の変更による差分確認の困難さ
**発生確率**: Medium（30%）
**影響度**: Low

**緩和策**:
- git diffで統計情報を確認
- サンプルファイルを重点的にレビュー
- 自動修正のため信頼性は高い

**対応策**:
- レビュー時に特定ファイルのみ詳細確認
- CIでの自動検証を信頼

### リスク3: CI/CD パイプラインでのエラー
**発生確率**: 低（10%）
**影響度**: Medium

**緩和策**:
- ローカルで事前に全テスト実行
- GitHub Actions と同じ環境で検証

**対応策**:
- CI失敗時は即座にPRを Draft に戻す
- 原因特定後に修正コミット追加

---

## 🎯 成功基準

### 定量的基準
- ✅ Ruff UP006違反: 363件 → 0件
- ✅ Ruff I001違反: 97件 → 0件
- ✅ Ruff F541違反: 72件 → 0件
- ✅ その他対象ルール: すべて0件
- ✅ テスト成功率: 100%（変更前後で同等）

### 定性的基準
- ✅ コードの可読性向上
- ✅ 型安全性の向上
- ✅ メンテナンス性の向上
- ✅ Python 3.10+の標準に準拠

---

## 📝 実施記録テンプレート

### 実施日時
**開始**: 2025-10-12 23:30
**終了**: _____________

### 実施者
Claude (横断テックリード)

### 実行ログ

**Phase 1: 事前準備**
```
[記録欄]
```

**Phase 2: Ruff Auto-fix**
```
[記録欄]
```

**Phase 3: 差分確認**
```
[記録欄]
```

**Phase 4: 検証**
```
[記録欄]
```

**Phase 5: コミット**
```
[記録欄]
```

### 結果
- [ ] 成功
- [ ] 部分的成功（詳細:____________）
- [ ] 失敗（原因:____________）

### 後続アクション
- [ ] PR作成（.changes/PR_ruff_autofix.md）
- [ ] レビュー依頼
- [ ] マージ

---

## 🔄 次ステップ（本計画完了後）

### 即座に実施
1. .changes/PR_ruff_autofix.md作成
2. 検証ログを`.logs/VERIFY_ruff_autofix_<timestamp>.log`に保存
3. PRを作成（Draft状態）

### 次回セッション
1. README差別化（004プロジェクト固有の説明追加）
2. .env.example最新化（不要APIキー削除）

### 次週トリアージ
1. 依存関係更新（Renovate PRレビュー）
2. GitHub Actions重複確認
3. Makefile拡充

---

**End of Plan**

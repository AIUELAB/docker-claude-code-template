# RCA-Kaizen Loop トラブルシューティングガイド

**Version**: 2.0.0
**最終更新**: 2025-10-08

## 📋 目次

1. [インストール関連](#インストール関連)
2. [ML機能関連](#ml機能関連)
3. [統合システム関連](#統合システム関連)
4. [ダッシュボード関連](#ダッシュボード関連)
5. [パフォーマンス問題](#パフォーマンス問題)
6. [データ関連](#データ関連)

---

## インストール関連

### 問題1: ML依存関係のインストールが失敗する

**症状**:
```bash
$ pip install -e '.[rca-ml]'
ERROR: Could not find a version that satisfies the requirement torch>=2.3.0
```

**原因**: システムにPython 3.11+が必要、またはtorchのプラットフォーム非対応

**解決策**:

```bash
# Python バージョン確認
python --version  # 3.11以上が必要

# CPU版torchをインストール
pip install torch --index-url https://download.pytorch.org/whl/cpu

# その後 rca-ml をインストール
pip install -e '.[rca-ml]'
```

### 問題2: NetworkXのインストールが失敗する

**症状**:
```bash
ERROR: Failed building wheel for networkx
```

**原因**: ビルドツールの不足

**解決策**:

```bash
# macOS
brew install gcc

# Ubuntu/Debian
sudo apt-get install build-essential

# その後再試行
pip install -e '.[rca-ml]'
```

### 問題3: 依存関係の競合

**症状**:
```bash
ERROR: pip's dependency resolver does not currently take into account all the packages that are installed.
```

**原因**: 既存パッケージとの競合

**解決策**:

```bash
# クリーンな仮想環境を作成
python3 -m venv venv_clean
source venv_clean/bin/activate

# 再インストール
pip install --upgrade pip
pip install -e '.[rca-ml]'
```

---

## ML機能関連

### 問題4: ML_AVAILABLEがFalse

**症状**:
```python
>>> from src.rca_kaizen import ML_AVAILABLE
>>> print(ML_AVAILABLE)
False
```

**診断**:
```python
# どの依存関係が欠けているか確認
try:
    import sentence_transformers
    print("✅ sentence_transformers OK")
except ImportError as e:
    print(f"❌ sentence_transformers: {e}")

try:
    import sklearn
    print("✅ scikit-learn OK")
except ImportError as e:
    print(f"❌ scikit-learn: {e}")
```

**解決策**:
```bash
# 個別にインストール
pip install sentence-transformers scikit-learn scipy
```

### 問題5: モデルのダウンロードが遅い/失敗する

**症状**:
```python
from src.rca_kaizen import create_ml_analyzer
ml_analyzer = create_ml_analyzer()
# タイムアウトまたは非常に遅い
```

**原因**: Sentence Transformersモデル（all-MiniLM-L6-v2）のダウンロード

**解決策**:

```bash
# 手動で事前ダウンロード
python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('all-MiniLM-L6-v2')"

# またはキャッシュディレクトリを指定
export SENTENCE_TRANSFORMERS_HOME=/path/to/cache
```

### 問題6: メモリ不足エラー

**症状**:
```
MemoryError: Unable to allocate array with shape...
```

**原因**: ML処理で大量のメモリを消費

**解決策**:

```python
# バッチサイズを減らす（ml_analyzer.py内部）
# または軽量モデルを使用

from sentence_transformers import SentenceTransformer

# より軽量なモデルに変更
model = SentenceTransformer('paraphrase-MiniLM-L3-v2')  # デフォルトより小さい
```

---

## 統合システム関連

### 問題7: Codex MCPに接続できない

**症状**:
```python
>>> codex.enabled
False
```

**診断**:
```bash
# ヘルスチェック
curl http://localhost:8765/health

# エラーの場合: curl: (7) Failed to connect to localhost port 8765
```

**解決策**:

```bash
# Codex MCPサーバー起動
python3 scripts/start_codex_server.py

# または UnifiedMCPManager経由
python3 scripts/mcp-unified-manager.py start codex

# ステータス確認
python3 scripts/mcp-unified-manager.py status
```

### 問題8: Serena MCPが応答しない

**症状**:
```python
>>> serena.enabled
False
```

**診断**:
```bash
# ヘルスチェック
curl http://localhost:8000/health

# ログ確認
python3 scripts/mcp-unified-manager.py logs serena
```

**解決策**:

```bash
# Serena再起動
python3 scripts/mcp-unified-manager.py restart serena

# ポート競合確認
lsof -i :8000

# 別のプロセスが使用している場合
kill -9 <PID>
python3 scripts/mcp-unified-manager.py start serena
```

### 問題9: PDCAガーディアンが無効

**症状**:
```python
>>> pdca.enabled
False
```

**診断**:
```bash
# 設定ファイル確認
cat pdca_config.json
```

**解決策**:

```bash
# 設定ファイルが存在しない場合は作成
cat > pdca_config.json << 'EOF'
{
  "enabled": true,
  "strict_mode": false,
  "auto_fix": true
}
EOF

# 設定を有効化
jq '.enabled = true' pdca_config.json > pdca_config_tmp.json
mv pdca_config_tmp.json pdca_config.json
```

### 問題10: 協議がタイムアウトする

**症状**:
```python
TimeoutError: Codex consultation timed out
```

**原因**: Codex MCPサーバーの応答が遅い

**解決策**:

```python
# タイムアウトを延長
from src.rca_kaizen.integrations import CodexIntegration

codex = CodexIntegration(
    project_root=Path.cwd(),
    codex_api_url="http://localhost:8765"
)

# consult_on_failure内部のhttpx.AsyncClient(timeout=30.0)を60.0に変更
# または環境変数で設定
import os
os.environ['CODEX_TIMEOUT'] = '60'
```

---

## ダッシュボード関連

### 問題11: ダッシュボードが起動しない

**症状**:
```bash
$ ./bin/rca-dashboard
❌ Streamlitがインストールされていません。
```

**解決策**:
```bash
pip install -e '.[rca-ml]'
```

### 問題12: ダッシュボードにデータが表示されない

**症状**: グラフが空、「データがありません」メッセージ

**診断**:
```bash
# detection_log.jsonlが存在するか確認
ls -lh .rca_kaizen/detection_log.jsonl

# ログの内容確認
head .rca_kaizen/detection_log.jsonl
```

**解決策**:

```python
# サンプルデータを生成
from src.rca_kaizen import create_detector, FailureEvent, FailureCategory, FailureSeverity

detector = create_detector()

# サンプル失敗イベントを登録
event = FailureEvent(
    title="Sample error",
    description="This is a test",
    category=FailureCategory.CODE_ERROR,
    severity=FailureSeverity.P2_MEDIUM,
    stack_trace="",
    affected_modules=["test"],
)

# 検出ログに書き込み（内部で自動的に保存される）
detector.detect_from_logs("ERROR: Sample error occurred")
```

### 問題13: ポート8501が既に使用中

**症状**:
```bash
OSError: [Errno 48] Address already in use
```

**解決策**:

```bash
# 別のポートで起動
streamlit run src/rca_kaizen/dashboard.py --server.port=8080

# または既存プロセスを停止
lsof -ti:8501 | xargs kill -9
./bin/rca-dashboard
```

### 問題14: グラフが更新されない

**症状**: 自動更新が機能しない

**解決策**:

1. サイドバーの「自動更新」チェックボックスを確認
2. ブラウザのキャッシュをクリア（Cmd+Shift+R / Ctrl+F5）
3. Streamlitを再起動

---

## パフォーマンス問題

### 問題15: ML分析が遅い

**症状**: `ml_analyzer.analyze_failure()`が30秒以上かかる

**診断**:
```python
import time

start = time.time()
insight = ml_analyzer.analyze_failure(event)
print(f"処理時間: {time.time() - start:.2f}秒")
```

**解決策**:

```python
# 1. 類似検索の上限を減らす
# ml_analyzer.py内部で top_k を調整

# 2. エンベディングをキャッシュ
# すでに実装済み（self.embeddings_cache）

# 3. 軽量モデルに変更
# 'all-MiniLM-L6-v2' → 'paraphrase-MiniLM-L3-v2'
```

### 問題16: 知識グラフ操作が遅い

**症状**: `kg.detect_patterns()`が長時間実行される

**原因**: グラフサイズが大きい（1000+ ノード）

**解決策**:

```python
# パターン検出をスキップ
patterns = []  # 空リストを返す

# またはノード数で条件分岐
if kg.graph.number_of_nodes() > 500:
    print("⚠️ グラフが大きすぎるためパターン検出をスキップ")
else:
    patterns = kg.detect_patterns()
```

### 問題17: プロアクティブ監視でCPU使用率が高い

**症状**: `monitor.start_monitoring()`実行中にCPU 100%

**解決策**:

```python
# 監視間隔を長くする
await monitor.start_monitoring(interval_seconds=300)  # 5分

# またはメトリクス数を減らす
# 必要なメトリクスのみ記録
```

---

## データ関連

### 問題18: detection_log.jsonlが破損

**症状**:
```python
JSONDecodeError: Expecting value: line 1 column 1 (char 0)
```

**診断**:
```bash
# ファイルの整合性確認
jq empty .rca_kaizen/detection_log.jsonl

# エラー行を特定
python -c "
import json
with open('.rca_kaizen/detection_log.jsonl') as f:
    for i, line in enumerate(f, 1):
        try:
            json.loads(line)
        except json.JSONDecodeError as e:
            print(f'Line {i}: {e}')
"
```

**解決策**:

```bash
# バックアップ作成
cp .rca_kaizen/detection_log.jsonl .rca_kaizen/detection_log.jsonl.backup

# 破損行を削除（有効なJSON行のみ抽出）
python << 'EOF'
import json

valid_lines = []
with open('.rca_kaizen/detection_log.jsonl') as f:
    for line in f:
        try:
            json.loads(line)
            valid_lines.append(line)
        except json.JSONDecodeError:
            pass

with open('.rca_kaizen/detection_log.jsonl', 'w') as f:
    f.writelines(valid_lines)
EOF
```

### 問題19: 知識グラフが読み込めない

**症状**:
```python
FileNotFoundError: .rca_kaizen/knowledge_graph.json
```

**解決策**:

```python
# 新規作成
from src.rca_kaizen.knowledge_graph import create_knowledge_graph

kg = create_knowledge_graph()
# 初回保存で空のグラフが作成される
```

### 問題20: Serenaメモリが保存されない

**症状**: `save_failure_pattern()`が成功するが検索で見つからない

**診断**:
```python
# Serena APIを直接確認
import httpx

async def check_serena():
    async with httpx.AsyncClient() as client:
        response = await client.post(
            "http://localhost:8000/memory/query",
            json={"namespace": "rca_kaizen"}
        )
        print(response.json())

import asyncio
asyncio.run(check_serena())
```

**解決策**:

```python
# namespaceが正しいか確認
result = await serena.save_failure_pattern(event, insight)

# 保存されたkeyで検索
search_results = await serena.search_similar_failures(
    query=event.title,
    limit=1
)

if not search_results:
    print("⚠️ 保存されましたが検索結果に反映されていません")
    print("Serenaのインデックス更新を待ってください（数秒～数分）")
```

---

## よくある質問（FAQ）

### Q1: すべての機能を使うために必要な最小システム要件は？

**A**:
- Python 3.11+
- RAM: 4GB以上（ML機能使用時は8GB推奨）
- ディスク: 2GB以上（モデルキャッシュ含む）
- CPU: 2コア以上

### Q2: Docker環境で動作しますか？

**A**: はい。ただしDockerfileの調整が必要です。

```dockerfile
# requirements-rca-ml.txtを追加
COPY requirements-rca-ml.txt .
RUN pip install -r requirements-rca-ml.txt
```

### Q3: オフライン環境で使用できますか？

**A**: ML機能は初回起動時にモデルをダウンロードするため、事前に以下を実行：

```bash
# モデルを事前ダウンロード
python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('all-MiniLM-L6-v2')"

# キャッシュディレクトリをオフライン環境にコピー
cp -r ~/.cache/torch/sentence_transformers /path/to/offline/cache
```

### Q4: 本番環境で使用する際の注意点は？

**A**:
1. ログレベルを`INFO`に設定
2. メトリクス監視を有効化
3. 定期的なバックアップ（`.rca_kaizen/`ディレクトリ）
4. リソース制限（CPU/メモリ）を設定

---

## デバッグモード

### ログレベルの変更

```python
import logging

# RCA-Kaizenのログレベルを DEBUG に
logging.basicConfig(level=logging.DEBUG)

# または特定モジュールのみ
logging.getLogger('src.rca_kaizen.ml_analyzer').setLevel(logging.DEBUG)
```

### 詳細トレースの有効化

```python
import sys

# すべての例外でトレースバックを表示
sys.excepthook = lambda *args: sys.__excepthook__(*args)

# 非同期処理のデバッグ
import asyncio
asyncio.get_event_loop().set_debug(True)
```

---

## サポート

### 問題が解決しない場合

1. **ログを確認**:
   ```bash
   cat .rca_kaizen/*.log
   ```

2. **システム状態を確認**:
   ```python
   from src.rca_kaizen import print_status
   print_status()
   ```

3. **統合システム状態を確認**:
   ```bash
   python3 scripts/mcp-unified-manager.py status
   python3 scripts/mcp-unified-manager.py health
   ```

4. **Issueを作成**:
   - GitHub Issues: https://github.com/your-org/000-claude-code-template-mcp/issues
   - バグ報告テンプレートを使用
   - 環境情報とログを添付

---

**作成者**: Claude Code RCA-Kaizen Team
**最終更新**: 2025-10-08

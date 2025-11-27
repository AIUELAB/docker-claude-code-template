# Tech Auto-Adopter 実装計画書（要件確定版）

## 📋 確定要件サマリー

### 基本方針
- **自動化レベル**: 半自動（PR自動作成 → 人間承認 → マージ）
- **優先カテゴリ**: 全カテゴリ対応（MCP、Python、ツール、ベストプラクティス、チュートリアル）
- **品質重視**: 全テスト実施 + 完全ドキュメント自動生成

### 実行モデル
- **定時実行**: 毎日朝9時（cronジョブ）
- **リアルタイム**: RSS/Webhook監視（即座に発見・評価）
- **通知**: Webダッシュボード（リアルタイム更新）

---

## 🏗️ システムアーキテクチャ（確定版）

```
┌─────────────────────────────────────────────────────────────────┐
│                    Tech Auto-Adopter System                      │
├─────────────────────────────────────────────────────────────────┤
│                                                                   │
│  ┌──────────────┐    ┌──────────────┐    ┌──────────────┐     │
│  │  情報収集    │ →  │  評価・AI    │ →  │  自動導入    │     │
│  │  (定時+RT)   │    │  (Claude+Codex)│   │  (PR作成)    │     │
│  └──────────────┘    └──────────────┘    └──────────────┘     │
│         ↓                    ↓                    ↓             │
│  ┌──────────────────────────────────────────────────────┐     │
│  │              Webダッシュボード (FastAPI)               │     │
│  │  - リアルタイム監視                                    │     │
│  │  - 導入候補一覧                                        │     │
│  │  - PR承認インターフェース                              │     │
│  └──────────────────────────────────────────────────────┘     │
│         ↓                                                        │
│  ┌──────────────────────────────────────────────────────┐     │
│  │          統合レイヤー（最適なものを選択）              │     │
│  │  - UnifiedMCPManager (MCPサーバー自動登録)             │     │
│  │  - RCA-Kaizen (失敗パターン学習)                       │     │
│  │  - Serena MCP (ナレッジ永続化)                         │     │
│  │  - PDCAガーディアン (品質監視)                         │     │
│  └──────────────────────────────────────────────────────┘     │
└─────────────────────────────────────────────────────────────────┘
```

---

## 📅 実装スケジュール

### Week 1: Phase 3-A（自動導入基盤）✅ 準備中
- [x] 要件確定・ヒアリング完了
- [ ] テストスイート実装
  - [ ] サンドボックステスト（Docker環境）
  - [ ] ユニットテスト実行
  - [ ] パフォーマンステスト
  - [ ] 互換性チェック
- [ ] PR自動作成機能
- [ ] ドキュメント自動生成エンジン

### Week 2: Phase 3-B（Webダッシュボード）
- [ ] FastAPI ダッシュボード実装
- [ ] リアルタイム更新機能（WebSocket）
- [ ] PR承認インターフェース
- [ ] 統計・グラフ表示

### Week 3: Phase 3-C（定期実行・リアルタイム監視）
- [ ] cronジョブ設定（毎日9時実行）
- [ ] RSS/Webhook監視システム
- [ ] リアルタイム評価パイプライン
- [ ] RCA-Kaizen統合

### Week 4: Phase 3-D（統合・最適化）
- [ ] 既存システムとの統合
  - [ ] UnifiedMCPManager連携
  - [ ] Serena MCP統合
  - [ ] PDCAガーディアン連携（最適化）
- [ ] 学習システム実装
- [ ] エンドツーエンドテスト

---

## 🧪 テストスイート詳細設計

### 1. サンドボックステスト（Docker環境）

```python
# src/tech_auto_adopter/tests/sandbox.py

class SandboxTester:
    """Docker環境でのサンドボックステスト"""

    async def test_installation(self, package_info: PackageInfo) -> TestResult:
        """
        パッケージインストールテスト

        手順:
        1. Docker環境起動（Python 3.11 + プロジェクト依存関係）
        2. パッケージインストール実行
        3. import テスト
        4. 基本動作確認
        5. 環境破棄

        Returns:
            成功/失敗、エラーメッセージ、実行時間
        """
        pass

    async def test_compatibility(self, package_info: PackageInfo) -> TestResult:
        """
        既存依存関係との互換性チェック

        手順:
        1. 現在のrequirements.txtを読み込み
        2. 新規パッケージ追加
        3. pip-compile実行（依存関係解決）
        4. 競合検出
        """
        pass
```

### 2. ユニットテスト実行

```python
class UnitTestRunner:
    """既存テストスイートの実行"""

    async def run_existing_tests(self, before_install: bool = True) -> TestResult:
        """
        導入前後でテスト実行

        手順:
        1. 導入前: pytest実行 → ベースライン取得
        2. 導入後: pytest実行 → 比較
        3. 破損テスト検出
        """
        pass
```

### 3. パフォーマンステスト

```python
class PerformanceTester:
    """パフォーマンス影響測定"""

    async def measure_impact(self, package_info: PackageInfo) -> PerformanceMetrics:
        """
        パフォーマンス影響を測定

        測定項目:
        - インポート時間
        - メモリ使用量
        - 起動時間
        - 既存機能の速度変化
        """
        pass
```

### 4. 統合テスト判定

```python
class AdoptionDecision:
    """導入可否の最終判定"""

    def should_proceed(
        self,
        sandbox_result: TestResult,
        unit_result: TestResult,
        perf_result: PerformanceMetrics,
        compat_result: TestResult,
    ) -> bool:
        """
        全テスト結果から導入可否を判定

        判定基準:
        - サンドボックス: 成功必須
        - ユニットテスト: 破損ゼロ
        - パフォーマンス: インポート時間 < 1秒、メモリ増加 < 50MB
        - 互換性: 競合なし
        """
        return (
            sandbox_result.success
            and unit_result.broken_tests == 0
            and perf_result.import_time < 1.0
            and perf_result.memory_increase < 50
            and compat_result.conflicts == 0
        )
```

---

## 🤖 PR自動作成機能

### PR生成フロー

```
評価完了（スコア >= 70）
    ↓
全テスト実行
    ↓ (全て成功)
ドキュメント自動生成
    ↓
ブランチ作成
    ↓
変更コミット
    ↓
PR作成（GitHub API）
    ↓
人間承認待ち
```

### PR生成コード

```python
# src/tech_auto_adopter/pr_creator.py

class PRCreator:
    """PR自動作成エンジン"""

    async def create_adoption_pr(
        self,
        evaluation: TechEvaluation,
        test_results: TestResults,
        docs: GeneratedDocs,
    ) -> PullRequest:
        """
        導入PRを自動作成

        生成内容:
        - ブランチ名: feat/tech-adopt-{package-name}-{timestamp}
        - コミットメッセージ: テンプレートベース
        - PR本文:
          - 評価スコア詳細
          - テスト結果サマリー
          - 使用例
          - 変更内容チェックリスト
        - ラベル: tech-adoption, auto-generated
        - レビュワー: @owner
        """
        pass
```

### PR本文テンプレート

```markdown
# 🚀 Tech Auto-Adopter: {技術名} 導入提案

## 📊 評価結果

| 項目 | スコア |
|------|--------|
| 人気度 | {popularity_score}/100 |
| 品質 | {quality_score}/100 |
| セキュリティ | {security_score}/100 |
| 適合性 | {compatibility_score}/100 |
| **総合** | **{total_score}/100** ✅ |

## 🔍 発見情報

- **ソース**: {source} ({url})
- **カテゴリ**: {category}
- **発見日時**: {discovered_at}
- **GitHubスター**: {github_stars} ⭐

## 🧪 テスト結果

### サンドボックステスト
✅ インストール成功
✅ インポート成功
✅ 基本動作確認済み

### ユニットテスト
✅ 既存テスト: 全て成功 (245 passed)
✅ 破損テスト: なし

### パフォーマンステスト
✅ インポート時間: 0.15秒
✅ メモリ増加: 12MB
✅ 起動時間影響: なし

### 互換性チェック
✅ 依存関係競合: なし
✅ Python互換性: 3.11+ ✅

## 📚 変更内容

### 依存関係
```diff
+ {package_name}=={version}
```

### 設定ファイル
- [x] requirements.txt 更新
- [x] mcp_unified_config.yaml 追加（MCPサーバーの場合）
- [x] README.md 更新

### ドキュメント
- [x] 使用例作成
- [x] CHANGELOG更新
- [x] API仕様追加（該当する場合）

## 💡 使用例

```python
{usage_example}
```

## 🔗 参考情報

- 記事: {article_url}
- GitHub: {github_url}
- ドキュメント: {docs_url}

## ✅ レビューチェックリスト

- [ ] 評価スコアを確認
- [ ] テスト結果を確認
- [ ] セキュリティリスクを評価
- [ ] ライセンス互換性を確認
- [ ] 使用例を確認

---

🤖 Generated by Tech Auto-Adopter
📊 総合評価: {total_score}/100 点
🕐 生成日時: {generated_at}
```

---

## 📄 ドキュメント自動生成エンジン

### 生成対象

#### 1. README.md更新

```python
class ReadmeUpdater:
    """README自動更新"""

    def add_installation_section(self, package_info: PackageInfo):
        """インストール手順を追加"""
        pass

    def add_usage_example(self, package_info: PackageInfo):
        """使用例を追加"""
        pass
```

#### 2. 使用例生成（AI活用）

```python
class ExampleGenerator:
    """使用例自動生成（Claude使用）"""

    async def generate_examples(self, package_info: PackageInfo) -> str:
        """
        パッケージの使用例をClaude APIで生成

        生成内容:
        - 基本的な使い方
        - よくあるユースケース
        - AIUELABプロジェクトへの統合例
        """
        prompt = f"""
        以下のパッケージの使用例を生成してください：

        パッケージ名: {package_info.name}
        説明: {package_info.description}
        カテゴリ: {package_info.category}

        要件:
        1. 基本的な使い方
        2. AIUELABプロジェクトへの統合例
        3. エラーハンドリング
        4. ベストプラクティス

        Pythonコードで提供してください。
        """
        return await self.call_claude(prompt)
```

#### 3. CHANGELOGエントリ

```python
class ChangelogGenerator:
    """CHANGELOG自動更新"""

    def generate_entry(self, package_info: PackageInfo, version: str) -> str:
        """
        CHANGELOGエントリを生成

        フォーマット:
        ## [Unreleased]

        ### Added
        - **{package_name}**: {description}
          - スコア: {total_score}/100
          - ソース: {source}
          - 発見日: {date}
        """
        pass
```

#### 4. API仕様生成

```python
class APIDocGenerator:
    """API仕様自動生成"""

    async def generate_api_docs(self, package_info: PackageInfo) -> str:
        """
        型定義・docstringを自動生成

        内容:
        - 関数シグネチャ
        - 引数・戻り値の型
        - docstring
        - 使用例
        """
        pass
```

#### 5. 設定ファイル例

```python
class ConfigExampleGenerator:
    """設定ファイル例生成"""

    def generate_config_example(self, package_info: PackageInfo) -> str:
        """
        コメント付き設定例を生成

        例:
        # {package_name} 設定例
        {package_name}:
          enabled: true
          # 説明
          option1: value1
        """
        pass
```

---

## 🌐 Webダッシュボード設計

### エンドポイント構成

```python
# src/tech_auto_adopter/dashboard/app.py

from fastapi import FastAPI, WebSocket

app = FastAPI(title="Tech Auto-Adopter Dashboard")

@app.get("/api/discoveries")
async def get_discoveries(
    limit: int = 50,
    category: str | None = None,
    min_score: float = 0.0,
):
    """発見技術一覧"""
    pass

@app.get("/api/candidates")
async def get_adoption_candidates():
    """導入候補一覧（スコア >= 70）"""
    pass

@app.get("/api/pull-requests")
async def get_pending_prs():
    """承認待ちPR一覧"""
    pass

@app.post("/api/approve/{pr_id}")
async def approve_pr(pr_id: int):
    """PR承認"""
    pass

@app.websocket("/ws/realtime")
async def realtime_updates(websocket: WebSocket):
    """リアルタイム更新（WebSocket）"""
    pass

@app.get("/api/stats")
async def get_statistics():
    """統計情報"""
    pass
```

### フロントエンド構成

```typescript
// frontend/src/TechDashboard.tsx

interface Discovery {
  id: string;
  title: string;
  url: string;
  source: string;
  category: string;
  scores: {
    total: number;
    popularity: number;
    quality: number;
    security: number;
    compatibility: number;
  };
  discovered_at: string;
  status: "discovered" | "evaluating" | "testing" | "pr_created" | "approved" | "integrated";
}

export const TechDashboard = () => {
  return (
    <div>
      <h1>Tech Auto-Adopter Dashboard</h1>

      {/* リアルタイム統計 */}
      <StatisticsPanel />

      {/* 最近の発見 */}
      <RecentDiscoveries />

      {/* 導入候補 */}
      <AdoptionCandidates />

      {/* 承認待ちPR */}
      <PendingPullRequests />

      {/* 導入履歴 */}
      <AdoptionHistory />
    </div>
  );
};
```

---

## ⏰ 定期実行 + リアルタイム監視

### 1. cronジョブ設定（毎日9時）

```bash
# crontab設定
0 9 * * * cd /Users/admin/Documents/AIUELAB/004-aiuelab-project-grow-up && python3 scripts/tech-discover.py discover --mode=daily >> /tmp/tech-adopter-daily.log 2>&1
```

### 2. リアルタイムRSS/Webhook監視

```python
# src/tech_auto_adopter/realtime_monitor.py

class RealtimeMonitor:
    """リアルタイム監視システム"""

    def __init__(self):
        self.feeds = [
            "https://zenn.dev/feed",
            "https://qiita.com/popular-items/feed",
            "https://github.com/trending.atom",
        ]

    async def monitor_feeds(self):
        """RSS フィード監視（5分間隔）"""
        while True:
            for feed_url in self.feeds:
                new_articles = await self.check_feed(feed_url)
                for article in new_articles:
                    # 即座に評価パイプラインへ
                    await self.evaluate_and_notify(article)

            await asyncio.sleep(300)  # 5分待機

    async def setup_webhooks(self):
        """Webhook受信設定"""
        # GitHub Webhook
        # Zenn Webhook (将来対応)
        pass
```

---

## 🔗 既存システム統合（最適化版）

### 統合優先順位

1. **UnifiedMCPManager** - 🔥 必須
   - MCPサーバーの自動登録
   - 起動/停止/ヘルスチェック

2. **RCA-Kaizen** - 🔥 必須
   - 失敗パターン学習
   - 改善提案

3. **Serena MCP** - ⚡ 推奨
   - ナレッジ永続化
   - セマンティック検索

4. **PDCAガーディアン** - 💡 オプション
   - 品質ルール監視（必要に応じて）

### 統合コード例

```python
# src/tech_auto_adopter/integrations.py

class SystemIntegrations:
    """既存システムとの統合レイヤー"""

    def __init__(self):
        self.unified_mcp = self._init_unified_mcp()
        self.rca_kaizen = self._init_rca_kaizen()
        self.serena = self._init_serena()

    async def register_mcp_server(self, package_info: PackageInfo):
        """UnifiedMCPManagerへMCPサーバー登録"""
        if package_info.category == TechCategory.MCP_SERVER:
            await self.unified_mcp.add_server(
                name=package_info.name,
                type="custom",
                auto_discovered=True,
                source="tech_auto_adopter",
            )

    async def record_failure(self, package_info: PackageInfo, error: str):
        """RCA-Kaizenへ失敗記録"""
        await self.rca_kaizen.record_failure(
            task_description=f"Tech adoption: {package_info.name}",
            error_type="adoption_failed",
            error_details=error,
            context={"package": package_info.name, "score": package_info.total_score},
        )

    async def save_knowledge(self, package_info: PackageInfo, evaluation: TechEvaluation):
        """Serena MCPへナレッジ保存"""
        if self.serena:
            await self.serena.save_tech_knowledge(
                tech_id=package_info.name,
                article_url=package_info.url,
                evaluation_score=evaluation.total_score,
                adoption_status="discovered",
            )
```

---

## 📈 学習・改善システム

### 1. 導入成功率追跡

```python
class AdoptionTracker:
    """導入結果追跡"""

    def track_adoption(self, package_info: PackageInfo, result: AdoptionResult):
        """
        導入結果を記録

        追跡指標:
        - 使用頻度（import回数）
        - エラー発生率
        - パフォーマンス影響
        - 開発者満足度（GitHub reactions）
        """
        pass

    def calculate_success_rate(self, category: TechCategory) -> float:
        """カテゴリ別成功率を算出"""
        pass
```

### 2. 評価アルゴリズム改善

```python
class EvaluationLearner:
    """評価アルゴリズム学習"""

    def learn_from_outcomes(self, adoptions: list[AdoptionResult]):
        """
        導入結果から学習

        改善項目:
        - スコア重み調整
        - カテゴリ別閾値
        - ソース信頼度
        """
        # 成功したパッケージの特徴抽出
        successful = [a for a in adoptions if a.status == "integrated"]

        # 失敗したパッケージの特徴抽出
        failed = [a for a in adoptions if a.status == "failed"]

        # 特徴比較 → 重み調整
        self.adjust_weights(successful, failed)
```

### 3. コミュニティフィードバック共有

```python
class CommunitySharing:
    """AIUELABプロジェクト間での知見共有"""

    async def share_adoption_knowledge(self, adoption: AdoptionResult):
        """
        導入知見を共有

        共有内容:
        - 成功/失敗パターン
        - ベストプラクティス
        - ハマりポイント
        - 推奨設定
        """
        pass
```

---

## 🚀 次のステップ

### 実装優先順位

1. **Week 1（最優先）**:
   - テストスイート実装
   - PR自動作成機能
   - ドキュメント自動生成

2. **Week 2（高優先）**:
   - Webダッシュボード
   - リアルタイム更新

3. **Week 3（中優先）**:
   - 定期実行設定
   - リアルタイム監視

4. **Week 4（統合）**:
   - 既存システム統合
   - 学習機能

### 技術スタック

- **バックエンド**: FastAPI, Pydantic, httpx, aiofiles
- **テスト**: pytest, Docker, pytest-docker
- **フロントエンド**: React, TypeScript, Tailwind CSS
- **リアルタイム**: WebSocket, SSE
- **スケジューラ**: APScheduler, cron

---

## 📚 参考資料

- 設計書: `docs/implementations/tech_auto_adopter_design.md`
- 使用ガイド: `docs/TECH_AUTO_ADOPTER.md`
- 実装: `src/tech_auto_adopter/`

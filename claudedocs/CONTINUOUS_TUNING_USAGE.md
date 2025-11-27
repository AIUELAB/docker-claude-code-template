# 継続的チューニング手法 - 使用ガイド

**Phase 4 Task 3d実装成果物**
**完成日**: 2025年10月20日
**バージョン**: 1.0.0

## 📊 概要

継続的チューニングシステムは、MCP拡張機能の評価基準を**フィードバックデータに基づいて自動的に調整**し、評価の精度を継続的に向上させるメカニズムです。

### 主要機能

1. **動的重み付け調整** - フィードバック数に応じてメタデータと実戦フィードバックの重みを自動調整
2. **フィードバック蓄積閾値管理** - 統計的有意性を確保するサンプル数管理
3. **定期レポート生成** - 月次・四半期・年次の分析レポート自動作成
4. **設定永続化** - JSON形式での設定管理とマイグレーション対応

---

## 🎯 動的重み付けシステム

### フィードバック閾値

| 閾値レベル | サンプル数 | 説明 |
|-----------|-----------|------|
| **最小** (minimum) | 3件 | 信頼性確保の最低ライン |
| **推奨** (recommended) | 5件 | 高信頼性を実現 |
| **理想** (ideal) | 10件 | 統計的有意性を確保 |
| **最適** (optimal) | 20件以上 | 最高精度を達成 |

### 動的重み付けテーブル

| フィードバック数 | メタデータ重み | フィードバック重み | 信頼度レベル |
|-----------------|---------------|-------------------|--------------|
| 0-2件 | 90% | 10% | low |
| 3-4件 | 80% | 20% | medium |
| 5-9件 | 70% | 30% | high |
| 10-19件 | 60% | 40% | very_high |
| 20件以上 | 50% | 50% | very_high |

**設計思想**:
- フィードバック数が少ない間はメタデータ（インストール数、評価等）を重視
- フィードバックが蓄積されるにつれて実戦データの重みを増加
- 最終的には両者を均等に評価（50:50）

---

## 🚀 使用方法

### 1. 有効性分析レポート生成

現在の評価基準の効果を分析します。

```bash
# 標準出力に結果を表示
python3 scripts/continuous_tuning_methodology.py --mode effectiveness --print

# JSONファイルに保存
python3 scripts/continuous_tuning_methodology.py --mode effectiveness
```

**出力例**:
```json
{
  "report_type": "effectiveness_analysis",
  "timestamp": "2025-10-20T05:59:45",
  "extensions_analyzed": 5,
  "total_feedback": 8,
  "confidence_distribution": {
    "low": 5,
    "medium": 0,
    "high": 0,
    "very_high": 0
  },
  "recommendations": [
    {
      "priority": "high",
      "category": "data_collection",
      "title": "フィードバック収集の強化",
      "action": "全拡張機能で最低3件のフィードバック収集"
    }
  ]
}
```

### 2. 月次分析レポート生成

月ごとの評価基準の効果を分析します。

```bash
# 標準出力に結果を表示
python3 scripts/continuous_tuning_methodology.py --mode monthly --print

# JSONファイルに保存（デフォルト）
python3 scripts/continuous_tuning_methodology.py --mode monthly
```

**出力内容**:
- 月次統計（新規フィードバック数、平均評価等）
- フィードバック蓄積状況
- 信頼度分布の変化
- 優先度付き推奨アクション

### 3. 四半期レビューレポート生成

四半期ごとの長期トレンドを分析します。

```bash
# 標準出力に結果を表示
python3 scripts/continuous_tuning_methodology.py --mode quarterly --print

# JSONファイルに保存
python3 scripts/continuous_tuning_methodology.py --mode quarterly
```

**出力内容**:
- 四半期統計サマリー
- 長期トレンド分析
- 重み付けパラメータ最適化提案
- 戦略的推奨事項

---

## 📈 レポート種別と実行タイミング

| レポート種別 | 実行タイミング | 目的 | コマンド |
|-------------|---------------|------|----------|
| **有効性分析** | 随時 | 現状把握・改善ポイント特定 | `--mode effectiveness` |
| **月次分析** | 毎月1日 | 短期トレンド確認・即座の改善 | `--mode monthly` |
| **四半期レビュー** | 四半期末 | 長期戦略・パラメータ最適化 | `--mode quarterly` |

---

## 🔧 設定管理

### 設定ファイル

- **パス**: `.sre/discovery/cache/tuning_config.json`
- **フォーマット**: JSON
- **自動生成**: 初回実行時に作成

### 設定項目

```json
{
  "feedback_thresholds": {
    "minimum": 3,
    "recommended": 5,
    "ideal": 10,
    "optimal": 20
  },
  "dynamic_weight_table": [
    {
      "min_feedback_count": 0,
      "max_feedback_count": 2,
      "metadata_weight": 0.9,
      "feedback_weight": 0.1,
      "confidence_level": "low"
    }
    // ... 他の重み設定
  ],
  "version": "1.0.0",
  "last_updated": "2025-10-20T05:59:45"
}
```

### 設定のカスタマイズ

1. `.sre/discovery/cache/tuning_config.json` を編集
2. 変更内容を保存
3. 次回実行時に自動的に反映

---

## 📊 実戦例：フィードバック収集キャンペーン

### シナリオ
8件のサンプルフィードバックが収集された後、継続的チューニングを実行

### 実行コマンド

```bash
# 1. 有効性分析で現状確認
python3 scripts/continuous_tuning_methodology.py --mode effectiveness --print

# 2. スコア調整を実行
python3 scripts/tune_evaluation_criteria.py

# 3. 全候補を新基準で再評価
python3 scripts/re_evaluate_all_candidates.py

# 4. 月次レポートで結果確認
python3 scripts/continuous_tuning_methodology.py --mode monthly --print
```

### 期待される結果

1. **有効性分析**:
   - 全5拡張機能が「信頼度: low」
   - 推奨アクション: フィードバック収集の強化

2. **スコア調整**:
   - Azure MCP Server: Quality 82→85 (+3), Security 95→96.5 (+1.5)

3. **再評価**:
   - 全145候補が新基準で再スコアリング

4. **月次レポート**:
   - フィードバック蓄積率の改善を確認
   - 次月のアクションプラン提示

---

## 🎯 ベストプラクティス

### 1. フィードバック収集

```bash
# 拡張機能使用者からフィードバック収集
python3 scripts/collect_feedback.py

# サンプルデータ生成（テスト用）
python3 scripts/generate_sample_feedback.py --force
```

### 2. 定期的な分析実行

```bash
# cron設定例（毎月1日 9:00 AM）
0 9 1 * * cd /path/to/project && python3 scripts/continuous_tuning_methodology.py --mode monthly
```

### 3. 四半期ごとの戦略見直し

- 四半期レビューレポートを基に重み付けパラメータを調整
- A/Bテストによる最適重み探索
- フィードバック収集プロセスの改善

---

## 🔍 トラブルシューティング

### 問題: フィードバックデータベースが見つからない

**症状**: `FileNotFoundError: feedback.db`

**解決策**:
```bash
# サンプルフィードバック生成
python3 scripts/generate_sample_feedback.py

# または実際のフィードバック収集
python3 scripts/collect_feedback.py
```

### 問題: 信頼度が全て「low」のまま

**原因**: フィードバック数が不足（<3件）

**解決策**:
```bash
# フィードバック収集キャンペーン実施
# 目標: 各拡張機能で最低3件、理想的には10件以上
```

### 問題: 設定ファイルが読み込めない

**症状**: `JSONDecodeError`

**解決策**:
```bash
# 設定ファイルを削除して再生成
rm .sre/discovery/cache/tuning_config.json
python3 scripts/continuous_tuning_methodology.py --mode effectiveness
```

---

## 📚 関連ドキュメント

- [Phase 4 Task 3 完了レポート](PHASE_4_TASK_3_COMPLETION_REPORT.md)
- [チューニングアルゴリズム詳細](tune_evaluation_criteria.py)
- [フィードバック収集ガイド](collect_feedback.py)
- [MCP候補評価レポート](MCP_CANDIDATES_EVALUATION_REPORT.md)

---

## 🎉 まとめ

継続的チューニングシステムにより、以下が実現されました：

✅ **自動化された評価基準改善** - フィードバックに基づく動的調整
✅ **統計的信頼性の確保** - サンプル数に応じた重み付け
✅ **定期的なモニタリング** - 月次・四半期レポート
✅ **透明性の高い意思決定** - データ駆動型の基準調整

---

**Phase 4 Task 3d完了 - 継続的チューニング手法の確立** ✅

**次のステップ**: Phase 4完了レポートの作成と全体レビュー

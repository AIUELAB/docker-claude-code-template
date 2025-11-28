# {{TITLE}}

**発生日時**: {{DATE}}
**検知日時**: {{DETECTED_DATE}}
**影響度**: {{PRIORITY}} (P0: Critical / P1: High / P2: Medium / P3: Low)
**セッションID**: {{SESSION_ID}}
**担当者**: {{OWNER}}

---

## 📋 事象要約（Summary）

{{SUMMARY}}

---

## 🔄 再現手順（Reproduction Steps）

```bash
# 最小再現ステップ
{{REPRODUCTION_STEPS}}
```

**期待結果**:
```
{{EXPECTED}}
```

**実際の結果**:
```
{{ACTUAL}}
```

---

## 🎯 影響範囲（Impact Scope）

- **影響モジュール**: {{MODULES}}
- **ユーザー影響**: {{USER_IMPACT}}
- **システム影響**: {{SYSTEM_IMPACT}}
- **データ影響**: {{DATA_IMPACT}}

---

## 🔍 証跡（Evidence）

### ログ
```
{{LOGS}}
```

### 設定差分
```diff
{{CONFIG_DIFF}}
```

### 関連コミット
- {{COMMIT_1}}
- {{COMMIT_2}}

---

## 🧪 根本原因分析（Root Cause Analysis）

### 5 Whys
1. **なぜ発生したか？**: {{WHY_1}}
2. **なぜそうなったか？**: {{WHY_2}}
3. **なぜそれが起きたか？**: {{WHY_3}}
4. **なぜその状態だったか？**: {{WHY_4}}
5. **なぜ防げなかったか？**: {{WHY_5}}

### 根本原因（Root Causes）

#### 技術要因
- **コード**: {{CODE_CAUSE}}
- **設定**: {{CONFIG_CAUSE}}
- **データ**: {{DATA_CAUSE}}
- **アーキテクチャ**: {{ARCH_CAUSE}}

#### 運用要因
- **手順**: {{PROCESS_CAUSE}}
- **レビュー**: {{REVIEW_CAUSE}}
- **監視**: {{MONITORING_CAUSE}}
- **ガードレール**: {{GUARDRAIL_CAUSE}}

### 再発メカニズム
{{RECURRENCE_MECHANISM}}

---

## 🛠️ 恒久対策（Permanent Countermeasures）

### 短期対策（応急処置）
- [ ] {{SHORT_TERM_1}}
- [ ] {{SHORT_TERM_2}}

### 中期対策（改善）
- [ ] {{MEDIUM_TERM_1}}
- [ ] {{MEDIUM_TERM_2}}

### 恒久対策（根本解決）
- [ ] {{LONG_TERM_1}}
- [ ] {{LONG_TERM_2}}

### 実装詳細

#### コード変更
```diff
{{CODE_CHANGES}}
```

#### 設定変更
```yaml
{{CONFIG_CHANGES}}
```

#### プロンプト/ルール追加
```markdown
{{PROMPT_UPDATES}}
```

---

## ✅ 検証結果（Validation Results）

### テスト結果

#### ユニットテスト
- **実行数**: {{UNIT_TESTS}}
- **成功率**: {{UNIT_SUCCESS_RATE}}%

#### 回帰テスト
- **実行数**: {{REGRESSION_TESTS}}
- **成功率**: {{REGRESSION_SUCCESS_RATE}}%

#### 統合テスト
- **実行数**: {{INTEGRATION_TESTS}}
- **成功率**: {{INTEGRATION_SUCCESS_RATE}}%

### メトリクス
- **正確性**: {{ACCURACY}}%
- **一貫性**: {{CONSISTENCY}}%
- **決定性**: {{DETERMINISM}}%
- **安全性スコア**: {{SAFETY_SCORE}}/10
- **速度**: {{SPEED}}ms
- **コスト**: {{COST}}

### 受け入れチェックリスト
- [ ] 再現手順で再発しない
- [ ] 回帰テストが赤→緑化し、CIで常時監視化
- [ ] 副作用が許容範囲（記載あり）
- [ ] ドキュメント更新済（ユーザー影響・移行手順あり）
- [ ] リリースノート草案作成済

---

## 📚 知識化（Knowledge Base）

### 失敗パターン
**症状**: {{SYMPTOM}}
**原因**: {{CAUSE_SUMMARY}}
**対策**: {{COUNTERMEASURE_SUMMARY}}
**検知ルール**: {{DETECTION_RULE}}

### 事例カード（docs/cases/）
作成済: `docs/cases/{{CASE_ID}}.md`

### プロンプト更新
- `prompts/system.md`: {{SYSTEM_PROMPT_UPDATE}}
- `prompts/policies.md`: {{POLICIES_UPDATE}}

---

## 🚀 リリース（Release）

### バージョン
- **RC**: {{RC_VERSION}}
- **安定版**: {{STABLE_VERSION}}

### CHANGELOG
```markdown
{{CHANGELOG_ENTRY}}
```

### 監視アラート
```yaml
{{MONITORING_RULES}}
```

---

## 📅 フォローアップ（Follow-up）

### クールダウンレビュー
- **72時間レビュー**: {{72H_REVIEW_DATE}} - {{72H_REVIEW_STATUS}}
- **30日追跡レビュー**: {{30D_REVIEW_DATE}} - {{30D_REVIEW_STATUS}}

### 残課題
- [ ] {{REMAINING_TASK_1}}
- [ ] {{REMAINING_TASK_2}}

### 担当者
- **実装**: {{IMPLEMENTATION_OWNER}}
- **レビュー**: {{REVIEW_OWNER}}
- **監視**: {{MONITORING_OWNER}}

---

## 🔗 関連リソース

- **Issue**: {{ISSUE_LINK}}
- **PR**: {{PR_LINK}}
- **回帰テスト**: `tests/regressions/{{ISSUE_ID}}_*`
- **関連Postmortem**: {{RELATED_POSTMORTEMS}}

---

**最終更新**: {{LAST_UPDATED}}
**ステータス**: {{STATUS}} (Draft / In Progress / Resolved / Archived)

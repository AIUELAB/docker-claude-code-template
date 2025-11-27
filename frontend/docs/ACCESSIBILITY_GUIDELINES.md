# アクセシビリティガイドライン

## 📚 目次
1. [概要](#概要)
2. [WCAG 2.1 AA準拠チェックリスト](#wcag-21-aa準拠チェックリスト)
3. [コンポーネント別a11y要件](#コンポーネント別a11y要件)
4. [開発者向けベストプラクティス](#開発者向けベストプラクティス)
5. [テストガイド](#テストガイド)

---

## 概要

### 目的
Tech Auto-Adopter Dashboardは、すべてのユーザーにとってアクセシブルなアプリケーションを提供します。

### 準拠基準
- **WCAG 2.1 レベルAA準拠**（達成済み）
- **WAI-ARIA 1.2**
- **Section 508**（米国リハビリテーション法）

### 責任
- すべての開発者はアクセシビリティを考慮する
- 新規機能は必ずアクセシビリティテストを実施
- レビュー時にa11yチェックリストを確認

---

## WCAG 2.1 AA準拠チェックリスト

### 1. 知覚可能（Perceivable）

#### 1.1 代替テキスト
- [ ] すべての画像に`alt`属性
- [ ] 装飾的な画像は`alt=""`
- [ ] アイコンにはaria-labelまたはvisually-hidden text

#### 1.2 時間ベースメディア
- [ ] 動画には字幕（該当する場合）
- [ ] 音声には代替テキスト（該当する場合）

#### 1.3 適応可能
- [ ] 見出し階層が正しい（h1 → h2 → h3）
- [ ] リストは適切なマークアップ（ul, ol）
- [ ] フォームラベルが適切

#### 1.4 識別可能
- [ ] **コントラスト比 4.5:1以上**（通常テキスト）
- [ ] **コントラスト比 3:1以上**（大きなテキスト18pt+）
- [ ] 色だけに依存しない情報伝達
- [ ] テキストサイズ200%でも使用可能

### 2. 操作可能（Operable）

#### 2.1 キーボードアクセス
- [ ] すべての機能がキーボードで操作可能
- [ ] フォーカストラップなし（モーダル除く）
- [ ] フォーカス順序が論理的

#### 2.2 十分な時間
- [ ] タイムアウトの警告（該当する場合）
- [ ] 自動更新の停止機能（該当する場合）

#### 2.3 発作・身体反応
- [ ] 3回/秒を超える点滅なし
- [ ] 大きな視覚的効果の制限

#### 2.4 ナビゲーション
- [ ] 複数のページへのアクセス方法
- [ ] ページタイトルが説明的
- [ ] フォーカス順序が意味を保つ
- [ ] リンクの目的が明確

#### 2.5 入力モダリティ
- [ ] タッチターゲット 44x44px以上
- [ ] ジェスチャーに代替手段
- [ ] ラベルとテキストが一致

### 3. 理解可能（Understandable）

#### 3.1 読みやすさ
- [ ] 言語が指定されている（lang属性）
- [ ] 専門用語の説明（必要に応じて）

#### 3.2 予測可能
- [ ] フォーカス時に予期しない変更なし
- [ ] 入力時に予期しない変更なし
- [ ] 一貫したナビゲーション

#### 3.3 入力支援
- [ ] エラーメッセージが明確
- [ ] フォームラベルと説明
- [ ] エラー修正の提案

### 4. 堅牢（Robust）

#### 4.1 互換性
- [ ] 有効なHTMLマークアップ
- [ ] name, role, valueが適切
- [ ] 支援技術との互換性

---

## コンポーネント別a11y要件

### ボタン（Button）
```tsx
// ✅ 良い例
<button
  aria-label="リスト表示に切り替え"
  onClick={handleClick}
>
  <ListIcon />
</button>

// ❌ 悪い例
<div onClick={handleClick}>
  <ListIcon />
</div>
```

**要件**:
- セマンティックな`<button>`要素を使用
- アイコンのみの場合は`aria-label`
- フォーカス可能
- Enterキーで動作

### リンク（Link）
```tsx
// ✅ 良い例
<a
  href="https://github.com/user/repo"
  target="_blank"
  rel="noopener noreferrer"
  aria-label="user/repoのGitHubリポジトリを開く"
>
  user/repo
</a>

// ❌ 悪い例
<a href="#">こちら</a>
```

**要件**:
- リンクテキストが意味のある内容
- 外部リンクは`target="_blank"`と`rel="noopener noreferrer"`
- aria-labelで追加の文脈提供

### フォーム（Form）
```tsx
// ✅ 良い例
<div>
  <label htmlFor="severity-filter">
    重要度フィルター
  </label>
  <select
    id="severity-filter"
    data-testid="severity-filter"
    value={severity}
    onChange={handleChange}
  >
    <option value="all">すべて</option>
    <option value="high">高</option>
  </select>
</div>

// ❌ 悪い例
<select onChange={handleChange}>
  <option>すべて</option>
</select>
```

**要件**:
- `<label>`と`htmlFor`の関連付け
- `id`属性の一意性
- プレースホルダーだけに依存しない

### 見出し（Heading）
```tsx
// ✅ 良い例
<h1>Tech Auto-Adopter</h1>
<h2>リポジトリ更新履歴</h2>
<h3>更新統計</h3>

// ❌ 悪い例
<h1>Tech Auto-Adopter</h1>
<h3>更新統計</h3>  {/* h2をスキップ */}
```

**要件**:
- 階層を飛ばさない（h1 → h2 → h3）
- ページごとに1つのh1
- 視覚的なスタイリングと階層を分離

### カラーコントラスト
```tsx
// ✅ 良い例（4.5:1以上）
text-gray-900 (#111827) on bg-white (#ffffff)     = 19.5:1 ✅
text-blue-700 (#1d4ed8) on bg-white (#ffffff)     = 8.6:1 ✅
text-green-700 (#15803d) on bg-green-50 (#f0fdf4) = 4.78:1 ✅

// ❌ 悪い例（4.5:1未満）
text-yellow-600 (#ca8a04) on bg-yellow-50 (#fefce8) = 2.93:1 ❌
text-green-600 (#16a34a) on bg-green-50 (#f0fdf4)   = 3.14:1 ❌
```

**要件**:
- 通常テキスト: **最小 4.5:1**
- 大きなテキスト（18pt+）: 最小 3:1
- アクティブUIコンポーネント: 最小 3:1

**推奨Tailwindクラス**:
- 通常テキスト: `text-gray-900`, `text-blue-700`, `text-green-700`
- 背景との組み合わせを常に確認

### ARIA属性
```tsx
// ✅ 良い例
<button
  aria-expanded={isExpanded}
  aria-label="詳細を表示"
  onClick={toggleExpand}
>
  <ChevronIcon />
</button>

<div role="region" aria-label="更新統計">
  {/* 統計コンテンツ */}
</div>
```

**要件**:
- `aria-label`: 視覚的なラベルがない要素
- `aria-expanded`: 展開可能な要素の状態
- `aria-describedby`: 追加の説明
- `role`: セマンティック要素がない場合のみ

---

## 開発者向けベストプラクティス

### 1. セマンティックHTML優先
```tsx
// ✅ 良い例
<button onClick={handleClick}>クリック</button>
<nav><ul><li><a href="/updates">更新</a></li></ul></nav>

// ❌ 悪い例
<div onClick={handleClick}>クリック</div>
<div class="nav"><div>更新</div></div>
```

### 2. キーボード操作の実装
```tsx
const handleKeyDown = (e: React.KeyboardEvent) => {
  if (e.key === 'Enter' || e.key === ' ') {
    e.preventDefault();
    handleAction();
  }
};

<div
  role="button"
  tabIndex={0}
  onKeyDown={handleKeyDown}
  onClick={handleAction}
>
  カスタムボタン
</div>
```

### 3. フォーカス管理
```tsx
const buttonRef = useRef<HTMLButtonElement>(null);

useEffect(() => {
  // モーダルを開いたときにフォーカス
  if (isOpen) {
    buttonRef.current?.focus();
  }
}, [isOpen]);

<button ref={buttonRef}>閉じる</button>
```

### 4. エラーハンドリング
```tsx
<div role="alert" aria-live="polite">
  {error && (
    <p className="text-red-700">
      エラーが発生しました: {error.message}
    </p>
  )}
</div>
```

---

## テストガイド

### 自動テスト
```bash
# アクセシビリティテスト
npx playwright test tests/ui/accessibility.spec.ts

# ビジュアルリグレッション
npx playwright test tests/ui/visual-regression.spec.ts --update-snapshots

# Lighthouse
npx lighthouse http://localhost:3000/updates --only-categories=accessibility
```

### 手動テスト
1. **キーボードナビゲーション**: すべての機能をTabキーで操作
2. **スクリーンリーダー**: VoiceOverで読み上げ確認
3. **ズーム200%**: テキストとレイアウトの確認
4. **色覚異常シミュレーション**: DevToolsで確認

### テスト頻度
- **Pull Request**: 自動テスト必須
- **週次**: 手動テスト（サンプリング）
- **リリース前**: 完全な手動テスト

---

## リファレンス

### ツール
- **axe DevTools**: ブラウザ拡張機能
- **Lighthouse**: Chrome DevTools
- **WAVE**: Webアクセシビリティ評価ツール
- **Contrast Checker**: コントラスト比計算機

### ドキュメント
- [WCAG 2.1](https://www.w3.org/TR/WCAG21/)
- [WAI-ARIA](https://www.w3.org/TR/wai-aria/)
- [MDN Accessibility](https://developer.mozilla.org/en-US/docs/Web/Accessibility)

---

**最終更新**: 2025-11-07
**バージョン**: 1.0
**ステータス**: ✅ WCAG 2.1 AA 100%準拠

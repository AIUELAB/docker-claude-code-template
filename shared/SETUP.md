# プロジェクトセットアップガイド

このドキュメントは、テンプレートから新しいプロジェクトを作成する際のセットアップ手順を説明します。

## クイックスタート

```bash
# 1. セットアップスクリプトを実行
make init

# 2. .envファイルを編集（CHANGE_MEを変更）
# 3. 開発を開始
make run
```

## 詳細セットアップ

### ステップ 1: 環境変数の設定

#### 自動セットアップ（推奨）

```bash
make init
```

対話式ウィザードが以下を行います：
1. プロジェクト名の設定
2. `.env`ファイルの生成
3. 共通APIキーの自動読み込み（`~/Documents/key/`から）
4. Python仮想環境のセットアップ
5. 環境変数の検証

#### 手動セットアップ

```bash
# .envファイルをコピー
cp .env.example .env

# .envを編集してCHANGE_MEを変更
vim .env  # または好みのエディタ

# 環境変数を検証
make validate
```

### ステップ 2: 依存関係のインストール

#### Python プロジェクトの場合

```bash
# 標準（pip使用）
make setup

# 高速（uv使用）- uvがインストールされている場合
make setup-fast
```

#### Node.js プロジェクトの場合

```bash
npm install
# または
pnpm install
```

#### Docker プロジェクトの場合

```bash
docker compose up -d
```

### ステップ 3: 検証

```bash
# 環境変数の検証
make validate

# 厳密モード（警告もエラーとして扱う）
make validate-strict
```

---

## セットアップチェックリスト

### 必須項目

- [ ] `.env`ファイルを作成した
- [ ] `PROJECT_NAME`を設定した
- [ ] すべての`CHANGE_ME`を実際の値に変更した
- [ ] `make validate`がエラーなしで通過した

### 外部サービス（使用する場合）

- [ ] **Supabase**: 新しいプロジェクトを作成し、URLとキーを設定
  - ⚠️ テンプレートのキーを流用しないこと！
- [ ] **GitHub**: Personal Access Tokenを設定
- [ ] **AI API**: Anthropic/OpenAI のAPIキーを設定

### MCP連携（Claude Code使用時）

- [ ] `.env.mcp`ファイルを設定
- [ ] MCP設定が正しいか確認

---

## トラブルシューティング

### よくある問題

#### 1. `CHANGE_ME`が残っている

```
❌ PROJECT_NAME がプレースホルダーのままです（値: CHANGE_ME_project_name）
```

**解決策**: `.env`ファイルを開いて、すべての`CHANGE_ME`を実際の値に変更してください。

#### 2. APIキーの形式エラー

```
⚠️ ANTHROPIC_API_KEY: Anthropic APIキーは "sk-ant-" で始まる必要があります
```

**解決策**: APIキーが正しい形式か確認してください。

#### 3. 仮想環境が見つからない

```bash
# 仮想環境を作成
make setup

# または uvを使用
make setup-fast
```

#### 4. uvがインストールされていない

```bash
# uvをインストール
pip install uv

# その後
make setup-fast
```

---

## 利用可能なコマンド

```bash
make help         # コマンド一覧を表示
make init         # 初回セットアップ（対話式）
make setup        # Python仮想環境セットアップ（pip）
make setup-fast   # Python仮想環境セットアップ（uv・高速）
make validate     # 環境変数を検証
make test         # テストを実行
make lint         # リントを実行
make format       # コードフォーマット
make run          # 開発サーバーを起動
make clean        # 一時ファイルを削除
make clean-all    # 仮想環境も含めて完全削除
make info         # プロジェクト情報を表示
```

---

## セキュリティ注意事項

### 絶対にコミットしないファイル

- `.env` - 本番環境の認証情報を含む
- `.env.mcp` - MCP APIキーを含む
- `*.pem`, `*.key` - 秘密鍵
- `credentials.json` - サービスアカウント認証情報

### Supabaseキーの取り扱い

⚠️ **重要**: 各プロジェクトで新しいSupabaseプロジェクトを必ず作成してください。

テンプレートのSupabaseキーを流用すると：
- データの混在が発生
- 他プロジェクトのデータにアクセス可能になる
- セキュリティリスクが増大

**正しい手順**:
1. [Supabase Dashboard](https://supabase.com/dashboard)にアクセス
2. 「New Project」をクリック
3. プロジェクト名を入力（このプロジェクト用）
4. 生成されたURLとキーを`.env`に設定

---

## 次のステップ

セットアップが完了したら：

1. **CLAUDE.md**を確認 - プロジェクト固有の開発ガイドライン
2. **README.md**を確認 - プロジェクトの概要と機能
3. `make run`で開発サーバーを起動
4. Claude Codeで開発を開始！

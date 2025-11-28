# Laravel Boost - 動的CLAUDE.md生成

プロジェクトのLaravelバージョンとインストール済みパッケージを検出し、
最適化されたCLAUDE.mdガイドラインを自動生成します。

## 実行手順

### 1. プロジェクト分析

まず、現在のプロジェクト構成を分析します：

```bash
./scripts/laravel-boost.sh --dry-run
```

### 2. 検出結果の確認

ユーザーに検出結果を報告してください：

```
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🚀 Laravel Boost - プロジェクト分析結果
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

以下のパッケージが検出されました：
[検出されたパッケージ一覧]

これらに基づいて、CLAUDE.md にガイドラインを追加します。
```

### 3. CLAUDE.md の更新

ユーザーの確認後、CLAUDE.md を更新します：

```bash
./scripts/laravel-boost.sh --backup
```

### 4. 完了報告

```
✅ CLAUDE.md を更新しました！

追加されたガイドライン：
- Laravel X.x 固有ガイドライン
- [検出されたパッケージ] ガイドライン
- ...

💡 これらのガイドラインは、あなたのプロジェクト構成に
   最適化されています。開発中に自動的に適用されます。
```

## オプション

| オプション | 説明 |
|-----------|------|
| `--dry-run` | プレビューのみ（ファイルを更新しない） |
| `--backup` | 更新前に既存のCLAUDE.mdをバックアップ |

## 検出対象パッケージ

- **認証**: Breeze, Jetstream, Sanctum, Passport
- **フロントエンド**: Livewire, Inertia.js, Vue.js, React
- **管理画面**: Filament, Nova
- **開発ツール**: Pest, Larastan, Debugbar, Horizon, Telescope
- **その他**: Spatie Permission, Ziggy, Tailwind CSS

## 再実行

パッケージを追加・削除した後は、再度 `/boost` を実行してください。
CLAUDE.md が最新のプロジェクト構成に更新されます。

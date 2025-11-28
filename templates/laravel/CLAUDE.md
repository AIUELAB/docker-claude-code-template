# Claude Code Laravel開発 指示書

## 🌐 言語設定
**重要**: すべての応答は**日本語**で行ってください。

---

## 🚀 初回起動ガイド（重要）

### このプロジェクトを初めて開いた時

**Claude Codeは以下の手順でユーザーを対話的にガイドしてください：**

#### ステップ1: 歓迎メッセージ
```
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🚀 Laravel プロジェクトへようこそ！
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

PHPの人気フレームワーク「Laravel」で、
Webアプリケーションを作りましょう！

初心者の方でも大丈夫。一緒に一歩ずつ進めていきます。
```

#### ステップ2: プロジェクト情報の収集（AskUserQuestionツールを使用）

1. **プロジェクト名**
   - 「プロジェクトの名前を教えてください」
   - 例: `my-blog`, `task-manager`

2. **何を作りたい？**
   - 「どんなアプリを作りたいですか？」
   - 例: ブログ、タスク管理、ECサイト、API

3. **PHP/Laravel経験**
   - 「PHP/Laravelの経験はどのくらいですか？」
   - 選択肢: 初心者 / 少し経験あり / 経験豊富

4. **データベース**
   - 「使用するデータベースは？」
   - 選択肢: MySQL / PostgreSQL / SQLite（開発用）

#### ステップ3: 環境セットアップ

```bash
# 1. Dockerコンテナを起動
docker compose up -d

# 2. 依存関係をインストール
docker compose exec app composer install

# 3. 環境設定ファイルをコピー
cp .env.example .env

# 4. アプリケーションキーを生成
docker compose exec app php artisan key:generate

# 5. データベースをセットアップ
docker compose exec app php artisan migrate
```

**初心者向け説明：**
- 「Docker」= 開発環境をまるごとパッケージ化したもの
- 「Composer」= PHPのパッケージ管理ツール
- 「migrate」= データベースのテーブルを作成するコマンド

#### ステップ4: 動作確認

```bash
# ブラウザで開く
open http://localhost:8080
```

#### ステップ5: 完了メッセージ

```
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
✅ セットアップ完了！
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

🌐 アプリURL: http://localhost:8080

🎯 次にやること：
1. routes/web.php でルートを追加
2. php artisan make:controller で新しいコントローラを作成
3. 困ったらいつでも聞いてください！

💡 よく使うコマンド：
- /artisan        # Artisanコマンド実行
- /make-feature   # 新機能を一括作成
- /migrate        # マイグレーション実行
- /test           # テスト実行
- /boost          # 🆕 プロジェクト構成を検出してガイドライン生成
```

---

## 📁 プロジェクト構造

```
app/
├── Http/
│   ├── Controllers/      # コントローラ（リクエスト処理）
│   ├── Requests/         # バリデーションルール
│   └── Resources/        # APIレスポンス整形
├── Models/               # Eloquentモデル（DB操作）
├── Services/             # ビジネスロジック
└── Repositories/         # データアクセス抽象化

routes/
├── web.php               # Webルート（HTMLを返す）
└── api.php               # APIルート（JSONを返す）

resources/
├── views/                # Bladeテンプレート
└── css/js/               # フロントエンドアセット

database/
├── migrations/           # テーブル定義
└── seeders/              # 初期データ
```

### 各フォルダの役割（初心者向け）

| フォルダ | 役割 | 編集頻度 |
|----------|------|----------|
| `Controllers/` | URLにアクセスした時の処理 | よく編集 |
| `Models/` | データベースとのやり取り | よく編集 |
| `views/` | HTMLの見た目 | よく編集 |
| `migrations/` | テーブル構造の定義 | 機能追加時 |
| `routes/` | URLの定義 | 機能追加時 |

---

## 🛠️ 開発コマンド

### 基本コマンド（コピペでOK）

```bash
# 🚀 サーバー起動（Docker使用時）
docker compose up -d

# 🔧 Artisanコマンド実行
docker compose exec app php artisan [コマンド]

# 📦 新しいコントローラを作成
docker compose exec app php artisan make:controller UserController

# 📦 新しいモデルを作成（マイグレーション付き）
docker compose exec app php artisan make:model Post -m

# 🗄️ マイグレーション実行
docker compose exec app php artisan migrate

# 🧪 テスト実行
docker compose exec app php artisan test

# 🔄 キャッシュクリア
docker compose exec app php artisan optimize:clear
```

### よく使うArtisanコマンド

| コマンド | 説明 |
|----------|------|
| `make:controller` | コントローラ作成 |
| `make:model -m` | モデル＋マイグレーション作成 |
| `make:migration` | マイグレーションのみ作成 |
| `make:request` | バリデーションルール作成 |
| `migrate` | マイグレーション実行 |
| `migrate:rollback` | 最後のマイグレーションを戻す |

---

## 📝 コーディング規約

### コントローラの書き方

```php
<?php
// ✅ 良い例：シンプルなコントローラ

namespace App\Http\Controllers;

use App\Models\Post;
use Illuminate\Http\Request;

class PostController extends Controller
{
    // 一覧表示
    public function index()
    {
        $posts = Post::latest()->paginate(10);
        return view('posts.index', compact('posts'));
    }

    // 新規作成
    public function store(Request $request)
    {
        // バリデーション
        $validated = $request->validate([
            'title' => 'required|max:255',
            'content' => 'required',
        ]);

        // 保存
        Post::create($validated);

        return redirect()->route('posts.index')
            ->with('success', '投稿を作成しました');
    }
}
```

### モデルの書き方

```php
<?php
// ✅ 良い例：Eloquentモデル

namespace App\Models;

use Illuminate\Database\Eloquent\Model;

class Post extends Model
{
    // 一括代入を許可するカラム
    protected $fillable = [
        'title',
        'content',
        'user_id',
    ];

    // リレーション（投稿は1人のユーザーに属する）
    public function user()
    {
        return $this->belongsTo(User::class);
    }
}
```

---

## ❓ よくある質問

### Q: Artisanって何？
Laravelのコマンドラインツール。`php artisan`の後にコマンドを入力して、様々な操作ができます。

```bash
# 利用可能なコマンド一覧
php artisan list
```

### Q: マイグレーションって何？
データベースのテーブル構造をコードで管理する仕組み。バージョン管理のように、変更履歴を追跡できます。

### Q: Eloquentって何？
LaravelのORM（Object-Relational Mapping）。SQLを書かずにPHPのコードでデータベース操作ができます。

```php
// SQLを書かなくてもOK
$users = User::where('active', true)->get();
```

### Q: Bladeって何？
Laravelのテンプレートエンジン。HTMLの中にPHPを簡単に書けます。

```blade
{{-- こんな感じで書ける --}}
@foreach ($posts as $post)
    <h2>{{ $post->title }}</h2>
@endforeach
```

---

## 🚀 Laravel Boost（動的ガイドライン生成）

パッケージをインストールしたら `/boost` コマンドを実行してください。
プロジェクトの構成を自動検出し、最適化されたガイドラインをこのファイルに追加します。

### 検出対象
- **Laravelバージョン**: 10.x / 11.x / 12.x
- **認証**: Breeze, Jetstream, Sanctum, Passport
- **フロントエンド**: Livewire, Inertia.js, Vue.js, React
- **管理画面**: Filament, Nova
- **開発ツール**: Pest, Larastan, Debugbar, Horizon, Telescope

### 使い方
```bash
# プレビュー（変更なし）
./scripts/laravel-boost.sh --dry-run

# 実行（バックアップ付き）
./scripts/laravel-boost.sh --backup
```

パッケージを追加・削除したら、再度 `/boost` を実行して最新の状態に更新してください。

---

## 🆘 困ったら

いつでも以下のように聞いてください：
- 「新しいページを追加したい」
- 「データベースにテーブルを追加したい」
- 「ログイン機能を作りたい」
- 「このエラーの意味を教えて」

**初心者の質問大歓迎です！**

---

## 📚 参考リンク

- [Laravel公式ドキュメント](https://laravel.com/docs)
- [Laravel日本語ドキュメント](https://readouble.com/laravel/)
- [PHP The Right Way](https://phptherightway.com/)

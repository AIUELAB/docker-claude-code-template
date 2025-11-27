# アーキテクチャガイド

## 概要

このテンプレートは **MVVM + Repository パターン**を採用しています。

## なぜ MVVM + Repository か

### 他のアーキテクチャとの比較

| アーキテクチャ | 学習コスト | 複雑度 | 適したプロジェクト規模 |
|--------------|----------|-------|---------------------|
| **MVC** | 低 | 低 | 小規模（3画面以下） |
| **MVVM** | 中 | 中 | 小〜中規模（推奨） |
| **TCA** | 高 | 高 | 中〜大規模、状態管理重視 |
| **VIPER** | 高 | 高 | 大規模、チーム開発 |

**MVVM を選んだ理由**:
1. SwiftUI との親和性が高い
2. Apple 公式サンプルでも採用されている
3. 学習コストと複雑度のバランスが良い
4. Repository パターンと組み合わせることでテスタビリティを確保

## レイヤー構成

```
┌─────────────────────────────────────────┐
│              View (SwiftUI)              │
│  - UI のみ、ビジネスロジックなし          │
└────────────────┬────────────────────────┘
                 │ @State / @Binding
┌────────────────▼────────────────────────┐
│            ViewModel (@Observable)       │
│  - 状態管理                              │
│  - ビジネスロジック                       │
│  - Repository の呼び出し                  │
└────────────────┬────────────────────────┘
                 │ async/await
┌────────────────▼────────────────────────┐
│        Repository (Protocol)             │
│  - データアクセスの抽象化                  │
│  - Local / Remote の切り替えが容易        │
└────────────────┬────────────────────────┘
                 │
┌────────────────▼────────────────────────┐
│      DataSource (API / CoreData)         │
│  - 実際のデータ取得・保存                  │
└─────────────────────────────────────────┘
```

## 各レイヤーの責務

### View

```swift
struct HomeView: View {
    @State private var viewModel = HomeViewModel()

    var body: some View {
        // ✅ UI のみ
        List(viewModel.items) { item in
            Text(item.title)
        }
        .task {
            // ✅ ViewModel のメソッドを呼ぶ
            await viewModel.loadItems()
        }
    }
}
```

**View の責務**:
- UI の描画
- ユーザー入力の受け取り
- ViewModel へのデリゲート

**View でやってはいけないこと**:
- ビジネスロジック
- 直接の API 呼び出し
- 複雑な条件分岐

### ViewModel

```swift
@Observable
final class HomeViewModel {
    // 状態
    var items: [Item] = []
    var isLoading = false
    var errorMessage: String?

    // 依存関係
    private let repository: ItemRepositoryProtocol

    // DI
    init(repository: ItemRepositoryProtocol = ItemRepository()) {
        self.repository = repository
    }

    // アクション
    func loadItems() async {
        isLoading = true
        defer { isLoading = false }

        do {
            items = try await repository.fetchItems()
        } catch {
            errorMessage = error.localizedDescription
        }
    }
}
```

**ViewModel の責務**:
- View の状態管理
- ビジネスロジック
- Repository の呼び出し
- エラーハンドリング

**ポイント**:
- `@Observable` マクロを使用（iOS 17+）
- Repository は Protocol で DI できるように
- async/await で非同期処理

### Repository

```swift
// プロトコル定義
protocol ItemRepositoryProtocol {
    func fetchItems() async throws -> [Item]
    func saveItem(_ item: Item) async throws
    func deleteItem(_ id: String) async throws
}

// 本番実装
final class ItemRepository: ItemRepositoryProtocol {
    func fetchItems() async throws -> [Item] {
        // API 呼び出しまたはローカルデータ取得
    }
}

// テスト用モック
final class MockItemRepository: ItemRepositoryProtocol {
    var items: [Item] = []
    var shouldFail = false

    func fetchItems() async throws -> [Item] {
        if shouldFail { throw MockError.fetchFailed }
        return items
    }
}
```

**Repository の責務**:
- データアクセスの抽象化
- Local / Remote の実装詳細を隠蔽
- キャッシュ戦略（必要に応じて）

**メリット**:
- バックエンドの切り替えが容易（Local → Supabase など）
- テストが書きやすい（モックを DI できる）

## ディレクトリ構成

```
App/Sources/
├── App/
│   ├── AppMain.swift          # @main エントリーポイント
│   └── ContentView.swift      # ルートビュー（TabView など）
│
├── Features/                   # 機能別モジュール
│   ├── Home/
│   │   ├── HomeView.swift
│   │   └── HomeViewModel.swift
│   ├── Settings/
│   │   ├── SettingsView.swift
│   │   └── SettingsViewModel.swift
│   └── [FeatureName]/
│       ├── [FeatureName]View.swift
│       └── [FeatureName]ViewModel.swift
│
└── Core/                       # 共通コンポーネント
    ├── Models/                 # データモデル
    │   └── Item.swift
    ├── Services/               # 外部サービス連携
    │   └── APIService.swift
    ├── Repositories/           # データアクセス層
    │   └── ItemRepository.swift
    └── Extensions/             # Swift 拡張
        └── View+Extensions.swift
```

## テスト戦略

### ユニットテスト

```swift
final class HomeViewModelTests: XCTestCase {
    var sut: HomeViewModel!
    var mockRepository: MockItemRepository!

    override func setUp() {
        mockRepository = MockItemRepository()
        sut = HomeViewModel(repository: mockRepository)
    }

    func testLoadItemsSuccess() async {
        // Given
        mockRepository.items = [Item(title: "Test")]

        // When
        await sut.loadItems()

        // Then
        XCTAssertEqual(sut.items.count, 1)
        XCTAssertFalse(sut.isLoading)
    }

    func testLoadItemsFailure() async {
        // Given
        mockRepository.shouldFail = true

        // When
        await sut.loadItems()

        // Then
        XCTAssertNotNil(sut.errorMessage)
    }
}
```

**テストのポイント**:
- ViewModel に Mock Repository を DI
- Given-When-Then パターンで構造化
- 成功ケースと失敗ケースの両方をテスト

## バックエンド連携

### Repository パターンの拡張

```swift
// プロトコルは変更なし
protocol ItemRepositoryProtocol {
    func fetchItems() async throws -> [Item]
}

// Supabase 実装
final class SupabaseItemRepository: ItemRepositoryProtocol {
    private let client: SupabaseClient

    func fetchItems() async throws -> [Item] {
        try await client
            .from("items")
            .select()
            .execute()
            .value
    }
}

// ViewModel は変更なし
let viewModel = HomeViewModel(
    repository: SupabaseItemRepository()  // DI で切り替え
)
```

**バックエンド切り替えの手順**:
1. 新しい Repository 実装を作成
2. ViewModel の DI を変更
3. ビルド・テスト

View と ViewModel のコードは一切変更不要です。

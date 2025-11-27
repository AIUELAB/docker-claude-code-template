# Claude Code iOS Development Instructions

## Language

**CRITICAL**: Respond in **Japanese (日本語)** unless explicitly asked otherwise.

## Project Overview

This is an iOS app project using Swift and SwiftUI with MVVM + Repository pattern architecture.

**Tech Stack**:
- Swift 5.9+
- SwiftUI (iOS 17+)
- MVVM + Repository Pattern
- Backend: Supabase/Firebase (optional)
- CI/CD: GitHub Actions

## Architecture

### MVVM + Repository Pattern

```
View (SwiftUI)
    ↓ binds to
ViewModel (@Observable)
    ↓ calls
Repository (Protocol)
    ↓ implements
LocalRepository / RemoteRepository
```

**Layer Responsibilities**:
- **View**: UI only, no business logic
- **ViewModel**: State management, business logic
- **Repository**: Data access abstraction
- **Service**: External API calls, SDK integrations

### Directory Structure

```
App/Sources/
├── App/                    # Entry point (AppMain.swift)
├── Features/               # Feature modules (MVVM per feature)
│   ├── Home/
│   │   ├── HomeView.swift
│   │   └── HomeViewModel.swift
│   └── Settings/
├── Core/
│   ├── Models/            # Data models
│   ├── Services/          # API, SDK integrations
│   ├── Repositories/      # Data access layer
│   └── Extensions/        # Swift extensions
└── Resources/             # Assets, Localization
```

## MCP Server Strategy (Context Optimization)

### Default Enabled (Essential)

| MCP | Purpose | When to Use |
|-----|---------|-------------|
| **XcodeBuildMCP** | Build, test, simulator control | Always |
| **GitHub** | Version control, CI/CD | Always |

### Optional (Enable When Needed)

| MCP | Purpose | Enable Command |
|-----|---------|----------------|
| **Context7** | SwiftUI/UIKit docs | `./scripts/switch-mcp-profile.sh standard` |
| **Supabase** | Backend integration | `./scripts/switch-mcp-profile.sh full` |

### Disabled by Default

- **Serena** - XcodeBuildMCP handles Swift projects better
- **brave-search** - Use only when searching docs
- **fetch** - Use only when fetching web content

**Total Token Usage**: ~2,600 tokens (40% reduction from full config)

## Coding Standards

### Swift Style

```swift
// MARK: - Good Example
@Observable
final class HomeViewModel {
    private let repository: HomeRepositoryProtocol

    var items: [Item] = []
    var isLoading = false
    var errorMessage: String?

    init(repository: HomeRepositoryProtocol = HomeRepository()) {
        self.repository = repository
    }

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

### Naming Conventions

- **Views**: `HomeView`, `SettingsView` (suffix: View)
- **ViewModels**: `HomeViewModel` (suffix: ViewModel)
- **Repositories**: `HomeRepository`, `HomeRepositoryProtocol`
- **Services**: `AuthService`, `APIService`

### SwiftUI Best Practices

1. **Extract subviews** when a view exceeds 100 lines
2. **Use @Observable** (iOS 17+) instead of ObservableObject
3. **Prefer value types** (struct) over reference types (class)
4. **Use async/await** for asynchronous code

## Slash Commands

Available commands in `.claude/commands/`:

- `/add-screen` - Add a new screen (View + ViewModel)
- `/add-feature` - Add a new feature module
- `/run-tests` - Run unit tests
- `/build` - Build the project
- `/lint` - Run SwiftLint

## Common Workflows

### Adding a New Screen

1. Create View file in `Features/[FeatureName]/`
2. Create ViewModel file
3. Add to navigation
4. Write tests

### API Integration

1. Define model in `Core/Models/`
2. Create service in `Core/Services/`
3. Create repository protocol and implementation
4. Inject into ViewModel

### Running Tests

```bash
# Via XcodeBuildMCP
"Run all unit tests for the App target"

# Via command line
xcodebuild test -scheme App -destination 'platform=iOS Simulator,name=iPhone 15'
```

## LLM Usage Guidelines

### When to Use Claude Code

1. **Code Generation**: New features, views, models
2. **Refactoring**: Extract methods, apply patterns
3. **Debugging**: Analyze errors, suggest fixes
4. **Documentation**: Generate inline comments, README updates

### Effective Prompts

```
# Feature Addition
"Add a new Settings screen with the following options:
- Dark mode toggle
- Notification preferences
- Account management
Follow MVVM pattern and add corresponding tests."

# Refactoring
"Refactor HomeViewModel to use Repository pattern.
Current implementation directly calls APIService.
Extract to HomeRepository protocol."

# Debugging
"This SwiftUI view is not updating when the data changes.
Here's the code: [paste code]
Analyze and suggest fixes."
```

## Safety Rules

### Critical (Never Skip)

1. **Never** commit API keys or secrets
2. **Always** use environment variables for sensitive data
3. **Test** before pushing to main branch

### Supabase Configuration Security

⚠️ **重要**: Supabaseキーは**セキュリティのため自動読み込みされません**。

**理由**:
- このテンプレートは複製して別プロジェクトで使用することが前提
- 異なるプロジェクト間でDBキーを共有すると**データ汚染**のリスク
- 誤って他プロジェクトのDBに接続する事故を防止

**設定方法**:
```bash
# 1. .env.mcp を開く
# 2. Supabaseセクションのコメントを解除
# 3. あなたのプロジェクト固有の値を設定

SUPABASE_URL=https://your-project.supabase.co
SUPABASE_ANON_KEY=your_anon_key
SUPABASE_SERVICE_ROLE_KEY=your_service_role_key
```

**チェックリスト**:
- [ ] 新しいSupabaseプロジェクトを作成したか？
- [ ] `.env.mcp`に正しいURLとキーを設定したか？
- [ ] `.env.mcp`は`.gitignore`に含まれているか？

### Important

1. Follow existing code patterns
2. Write tests for new features
3. Use Swift Package Manager for dependencies

## Troubleshooting

### Build Failures

```bash
# Clean build folder
xcodebuild clean -scheme App

# Delete derived data
rm -rf ~/Library/Developer/Xcode/DerivedData
```

### Simulator Issues

```bash
# Reset simulator
xcrun simctl erase all

# List available simulators
xcrun simctl list devices
```

## References

- [Swift API Design Guidelines](https://swift.org/documentation/api-design-guidelines/)
- [SwiftUI Documentation](https://developer.apple.com/documentation/swiftui)
- [Human Interface Guidelines](https://developer.apple.com/design/human-interface-guidelines/)

# Add New Feature Module

Create a complete feature module with all MVVM layers.

## Input
- Feature name: $ARGUMENTS (e.g., "Authentication", "Shopping")

## Steps

1. Create directory structure:
```
App/Sources/Features/{FeatureName}/
├── {FeatureName}View.swift
├── {FeatureName}ViewModel.swift
├── Models/
├── Repositories/
└── Services/
```

2. Create View (`{FeatureName}View.swift`):

```swift
import SwiftUI

struct {FeatureName}View: View {
    @State private var viewModel: {FeatureName}ViewModel

    init(viewModel: {FeatureName}ViewModel = .init()) {
        self._viewModel = State(initialValue: viewModel)
    }

    var body: some View {
        NavigationStack {
            contentView
                .navigationTitle("{FeatureName}")
                .toolbar { toolbarContent }
        }
        .task { await viewModel.onAppear() }
        .alert("Error", isPresented: .constant(viewModel.errorMessage != nil)) {
            Button("OK") { viewModel.errorMessage = nil }
        } message: {
            Text(viewModel.errorMessage ?? "")
        }
    }

    @ViewBuilder
    private var contentView: some View {
        if viewModel.isLoading {
            ProgressView()
        } else {
            // TODO: Main content
            Text("{FeatureName} Content")
        }
    }

    @ToolbarContentBuilder
    private var toolbarContent: some ToolbarContent {
        ToolbarItem(placement: .primaryAction) {
            Button("Action") {
                // TODO: Action
            }
        }
    }
}

#Preview {
    {FeatureName}View()
}
```

3. Create ViewModel (`{FeatureName}ViewModel.swift`):

```swift
import Foundation

@Observable
final class {FeatureName}ViewModel {
    // MARK: - State
    var isLoading = false
    var errorMessage: String?

    // MARK: - Dependencies
    private let repository: {FeatureName}RepositoryProtocol

    // MARK: - Initialization
    init(repository: {FeatureName}RepositoryProtocol = {FeatureName}Repository()) {
        self.repository = repository
    }

    // MARK: - Actions
    func onAppear() async {
        await loadData()
    }

    private func loadData() async {
        isLoading = true
        defer { isLoading = false }

        do {
            // TODO: Load data from repository
        } catch {
            errorMessage = error.localizedDescription
        }
    }
}
```

4. Create Repository Protocol (`Repositories/{FeatureName}RepositoryProtocol.swift`):

```swift
import Foundation

protocol {FeatureName}RepositoryProtocol {
    // Define repository methods
    // func fetchItems() async throws -> [Item]
}
```

5. Create Repository Implementation (`Repositories/{FeatureName}Repository.swift`):

```swift
import Foundation

final class {FeatureName}Repository: {FeatureName}RepositoryProtocol {
    // MARK: - Dependencies
    // private let apiService: APIServiceProtocol

    // MARK: - Initialization
    init() {
        // Inject dependencies
    }

    // MARK: - {FeatureName}RepositoryProtocol
    // func fetchItems() async throws -> [Item] { ... }
}
```

6. Create Mock Repository for testing (`Repositories/Mock{FeatureName}Repository.swift`):

```swift
import Foundation

final class Mock{FeatureName}Repository: {FeatureName}RepositoryProtocol {
    var shouldFail = false

    // func fetchItems() async throws -> [Item] {
    //     if shouldFail { throw NSError(domain: "Mock", code: 0) }
    //     return []
    // }
}
```

7. Create unit tests

8. Report created files and integration instructions

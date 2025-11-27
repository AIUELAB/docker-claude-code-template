# Add New Screen

Create a new screen following MVVM pattern.

## Input
- Screen name: $ARGUMENTS (e.g., "Profile", "Detail")

## Steps

1. Create View file at `App/Sources/Features/{ScreenName}/{ScreenName}View.swift`:

```swift
import SwiftUI

struct {ScreenName}View: View {
    @State private var viewModel = {ScreenName}ViewModel()

    var body: some View {
        NavigationStack {
            VStack {
                // TODO: Add UI components
                Text("{ScreenName}")
            }
            .navigationTitle("{ScreenName}")
        }
        .task {
            await viewModel.onAppear()
        }
    }
}

#Preview {
    {ScreenName}View()
}
```

2. Create ViewModel file at `App/Sources/Features/{ScreenName}/{ScreenName}ViewModel.swift`:

```swift
import Foundation

@Observable
final class {ScreenName}ViewModel {
    // MARK: - State
    var isLoading = false
    var errorMessage: String?

    // MARK: - Dependencies
    // private let repository: {ScreenName}RepositoryProtocol

    // MARK: - Initialization
    init() {
        // Inject dependencies if needed
    }

    // MARK: - Actions
    func onAppear() async {
        // Load initial data
    }
}
```

3. Create test file at `App/Tests/{ScreenName}ViewModelTests.swift`:

```swift
import XCTest
@testable import App

final class {ScreenName}ViewModelTests: XCTestCase {
    var sut: {ScreenName}ViewModel!

    override func setUp() {
        super.setUp()
        sut = {ScreenName}ViewModel()
    }

    override func tearDown() {
        sut = nil
        super.tearDown()
    }

    func testInitialState() {
        XCTAssertFalse(sut.isLoading)
        XCTAssertNil(sut.errorMessage)
    }
}
```

4. Report created files and next steps

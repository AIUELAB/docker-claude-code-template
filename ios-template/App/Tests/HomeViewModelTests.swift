import XCTest
@testable import MyApp

final class HomeViewModelTests: XCTestCase {
    var sut: HomeViewModel!
    var mockRepository: MockItemRepository!

    override func setUp() {
        super.setUp()
        mockRepository = MockItemRepository()
        sut = HomeViewModel(repository: mockRepository)
    }

    override func tearDown() {
        sut = nil
        mockRepository = nil
        super.tearDown()
    }

    // MARK: - Initial State

    func testInitialState() {
        XCTAssertTrue(sut.items.isEmpty)
        XCTAssertFalse(sut.isLoading)
        XCTAssertNil(sut.errorMessage)
    }

    // MARK: - Load Items

    func testLoadItemsSuccess() async {
        // Given
        let expectedItems = Item.mockItems
        mockRepository.items = expectedItems

        // When
        await sut.loadItems()

        // Then
        XCTAssertEqual(sut.items.count, expectedItems.count)
        XCTAssertFalse(sut.isLoading)
        XCTAssertNil(sut.errorMessage)
    }

    func testLoadItemsFailure() async {
        // Given
        mockRepository.shouldFail = true

        // When
        await sut.loadItems()

        // Then
        XCTAssertTrue(sut.items.isEmpty)
        XCTAssertFalse(sut.isLoading)
        XCTAssertNotNil(sut.errorMessage)
    }

    func testLoadItemsSetsLoadingState() async {
        // Given
        mockRepository.delay = 100_000_000 // 0.1 seconds

        // When
        let loadTask = Task {
            await sut.loadItems()
        }

        // Give time for loading to start
        try? await Task.sleep(nanoseconds: 10_000_000)

        // Then - should be loading
        XCTAssertTrue(sut.isLoading)

        await loadTask.value

        // Then - should not be loading after completion
        XCTAssertFalse(sut.isLoading)
    }

    // MARK: - Add Item

    func testAddItem() {
        // Given
        XCTAssertTrue(sut.items.isEmpty)

        // When
        sut.addItem()

        // Then
        XCTAssertEqual(sut.items.count, 1)
        XCTAssertEqual(sut.items.first?.title, "Item 1")
    }

    func testAddMultipleItems() {
        // When
        sut.addItem()
        sut.addItem()
        sut.addItem()

        // Then
        XCTAssertEqual(sut.items.count, 3)
        XCTAssertEqual(sut.items[0].title, "Item 3") // Most recent first
        XCTAssertEqual(sut.items[1].title, "Item 2")
        XCTAssertEqual(sut.items[2].title, "Item 1")
    }

    // MARK: - Delete Items

    func testDeleteItems() async {
        // Given
        mockRepository.items = Item.mockItems
        await sut.loadItems()
        let initialCount = sut.items.count

        // When
        sut.deleteItems(at: IndexSet(integer: 0))

        // Then
        XCTAssertEqual(sut.items.count, initialCount - 1)
    }

    func testDeleteMultipleItems() async {
        // Given
        mockRepository.items = Item.mockItems
        await sut.loadItems()

        // When
        sut.deleteItems(at: IndexSet([0, 1]))

        // Then
        XCTAssertEqual(sut.items.count, 1)
    }
}

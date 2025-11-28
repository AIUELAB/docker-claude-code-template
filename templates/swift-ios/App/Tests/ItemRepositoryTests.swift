import XCTest
@testable import MyApp

final class ItemRepositoryTests: XCTestCase {
    var mockRepository: MockItemRepository!

    override func setUp() {
        super.setUp()
        mockRepository = MockItemRepository()
    }

    override func tearDown() {
        mockRepository = nil
        super.tearDown()
    }

    // MARK: - Fetch Items

    func testFetchItems() async throws {
        // Given
        let expectedItems = Item.mockItems
        mockRepository.items = expectedItems

        // When
        let items = try await mockRepository.fetchItems()

        // Then
        XCTAssertEqual(items.count, expectedItems.count)
    }

    func testFetchItemsFailure() async {
        // Given
        mockRepository.shouldFail = true

        // When/Then
        do {
            _ = try await mockRepository.fetchItems()
            XCTFail("Expected error to be thrown")
        } catch {
            XCTAssertNotNil(error)
        }
    }

    // MARK: - Save Item

    func testSaveNewItem() async throws {
        // Given
        let newItem = Item(title: "New Item", subtitle: "Test")
        let initialCount = mockRepository.items.count

        // When
        try await mockRepository.saveItem(newItem)

        // Then
        XCTAssertEqual(mockRepository.items.count, initialCount + 1)
        XCTAssertEqual(mockRepository.items.first?.id, newItem.id)
    }

    func testSaveExistingItem() async throws {
        // Given
        let existingItem = mockRepository.items.first!
        var updatedItem = existingItem
        updatedItem.title = "Updated Title"

        // When
        try await mockRepository.saveItem(updatedItem)

        // Then
        let savedItem = mockRepository.items.first { $0.id == existingItem.id }
        XCTAssertEqual(savedItem?.title, "Updated Title")
    }

    // MARK: - Delete Item

    func testDeleteItem() async throws {
        // Given
        let itemToDelete = mockRepository.items.first!
        let initialCount = mockRepository.items.count

        // When
        try await mockRepository.deleteItem(itemToDelete.id)

        // Then
        XCTAssertEqual(mockRepository.items.count, initialCount - 1)
        XCTAssertFalse(mockRepository.items.contains { $0.id == itemToDelete.id })
    }

    func testDeleteNonExistentItem() async throws {
        // Given
        let initialCount = mockRepository.items.count

        // When
        try await mockRepository.deleteItem("non-existent-id")

        // Then
        XCTAssertEqual(mockRepository.items.count, initialCount)
    }
}

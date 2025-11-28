import Foundation

// MARK: - Protocol

/// Protocol for item data access.
/// Allows for easy swapping between local and remote implementations.
protocol ItemRepositoryProtocol {
    func fetchItems() async throws -> [Item]
    func saveItem(_ item: Item) async throws
    func deleteItem(_ id: String) async throws
}

// MARK: - Local Implementation

/// Local implementation using UserDefaults.
/// Replace with CoreData, Supabase, or Firebase as needed.
final class ItemRepository: ItemRepositoryProtocol {
    private let defaults = UserDefaults.standard
    private let key = "stored.items"

    func fetchItems() async throws -> [Item] {
        // Simulate network delay for demo
        try await Task.sleep(nanoseconds: 500_000_000)

        guard let data = defaults.data(forKey: key) else {
            return Item.mockItems
        }

        return try JSONDecoder().decode([Item].self, from: data)
    }

    func saveItem(_ item: Item) async throws {
        var items = try await fetchItems()
        if let index = items.firstIndex(where: { $0.id == item.id }) {
            items[index] = item
        } else {
            items.insert(item, at: 0)
        }

        let data = try JSONEncoder().encode(items)
        defaults.set(data, forKey: key)
    }

    func deleteItem(_ id: String) async throws {
        var items = try await fetchItems()
        items.removeAll { $0.id == id }

        let data = try JSONEncoder().encode(items)
        defaults.set(data, forKey: key)
    }
}

// MARK: - Mock Implementation

/// Mock implementation for testing and previews.
final class MockItemRepository: ItemRepositoryProtocol {
    var items: [Item] = Item.mockItems
    var shouldFail = false
    var delay: UInt64 = 0

    func fetchItems() async throws -> [Item] {
        if delay > 0 {
            try await Task.sleep(nanoseconds: delay)
        }
        if shouldFail {
            throw NSError(domain: "MockError", code: 0, userInfo: [NSLocalizedDescriptionKey: "Mock fetch failed"])
        }
        return items
    }

    func saveItem(_ item: Item) async throws {
        if shouldFail {
            throw NSError(domain: "MockError", code: 0, userInfo: [NSLocalizedDescriptionKey: "Mock save failed"])
        }
        if let index = items.firstIndex(where: { $0.id == item.id }) {
            items[index] = item
        } else {
            items.insert(item, at: 0)
        }
    }

    func deleteItem(_ id: String) async throws {
        if shouldFail {
            throw NSError(domain: "MockError", code: 0, userInfo: [NSLocalizedDescriptionKey: "Mock delete failed"])
        }
        items.removeAll { $0.id == id }
    }
}

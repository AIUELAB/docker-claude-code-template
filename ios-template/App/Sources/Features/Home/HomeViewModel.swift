import Foundation

@Observable
final class HomeViewModel {
    // MARK: - State

    var items: [Item] = []
    var isLoading = false
    var errorMessage: String?

    // MARK: - Dependencies

    private let repository: ItemRepositoryProtocol

    // MARK: - Initialization

    init(repository: ItemRepositoryProtocol = ItemRepository()) {
        self.repository = repository
    }

    // MARK: - Actions

    func loadItems() async {
        isLoading = true
        defer { isLoading = false }

        do {
            items = try await repository.fetchItems()
        } catch {
            errorMessage = error.localizedDescription
        }
    }

    func addItem() {
        let newItem = Item(
            id: UUID().uuidString,
            title: "Item \(items.count + 1)",
            subtitle: "Created at \(Date().formatted())"
        )
        items.insert(newItem, at: 0)

        Task {
            try? await repository.saveItem(newItem)
        }
    }

    func deleteItems(at offsets: IndexSet) {
        let itemsToDelete = offsets.map { items[$0] }
        items.remove(atOffsets: offsets)

        Task {
            for item in itemsToDelete {
                try? await repository.deleteItem(item.id)
            }
        }
    }
}

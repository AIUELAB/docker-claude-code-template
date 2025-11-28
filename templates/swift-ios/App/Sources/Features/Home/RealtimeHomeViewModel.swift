import Foundation

/// ViewModel for Home screen with Supabase Realtime support.
///
/// ## Usage
/// ```swift
/// struct HomeView: View {
///     @State private var viewModel = RealtimeHomeViewModel()
///
///     var body: some View {
///         List(viewModel.items) { item in
///             Text(item.title)
///         }
///         .task {
///             await viewModel.startRealtime()
///         }
///         .onDisappear {
///             Task { await viewModel.stopRealtime() }
///         }
///     }
/// }
/// ```
@MainActor
@Observable
final class RealtimeHomeViewModel {
    // MARK: - State

    var items: [Item] = []
    var isLoading = false
    var isConnected = false
    var errorMessage: String?

    // MARK: - Dependencies

    private let repository: RealtimeItemRepository

    // MARK: - Initialization

    init(repository: RealtimeItemRepository = RealtimeItemRepository()) {
        self.repository = repository
    }

    // MARK: - Realtime Management

    /// Start realtime connection and load initial data.
    func startRealtime() async {
        await loadItems()
        await startListening()
    }

    /// Stop realtime connection.
    func stopRealtime() async {
        await repository.stopListening()
        isConnected = false
    }

    // MARK: - Data Loading

    func loadItems() async {
        isLoading = true
        defer { isLoading = false }

        do {
            items = try await repository.fetchItems()
        } catch {
            errorMessage = error.localizedDescription
        }
    }

    // MARK: - CRUD Operations

    func addItem() {
        let newItem = Item(
            id: UUID().uuidString,
            title: "Item \(items.count + 1)",
            subtitle: "Created at \(Date().formatted())"
        )

        // Optimistic update
        items.insert(newItem, at: 0)

        Task {
            do {
                try await repository.saveItem(newItem)
            } catch {
                // Rollback on failure
                items.removeAll { $0.id == newItem.id }
                errorMessage = error.localizedDescription
            }
        }
    }

    func updateItem(_ item: Item) {
        // Find and update locally
        if let index = items.firstIndex(where: { $0.id == item.id }) {
            let oldItem = items[index]
            items[index] = item

            Task {
                do {
                    try await repository.saveItem(item)
                } catch {
                    // Rollback on failure
                    items[index] = oldItem
                    errorMessage = error.localizedDescription
                }
            }
        }
    }

    func deleteItems(at offsets: IndexSet) {
        let itemsToDelete = offsets.map { items[$0] }

        // Optimistic delete
        items.remove(atOffsets: offsets)

        Task {
            for item in itemsToDelete {
                do {
                    try await repository.deleteItem(item.id)
                } catch {
                    // Rollback on failure - re-add the item
                    items.insert(item, at: 0)
                    errorMessage = error.localizedDescription
                }
            }
        }
    }

    func deleteItem(_ item: Item) {
        if let index = items.firstIndex(where: { $0.id == item.id }) {
            deleteItems(at: IndexSet(integer: index))
        }
    }

    // MARK: - Private Methods

    private func startListening() async {
        await repository.startListening { [weak self] event in
            Task { @MainActor in
                self?.handleRealtimeEvent(event)
            }
        }
        isConnected = repository.isListening
    }

    private func handleRealtimeEvent(_ event: RealtimeItemRepository.Event) {
        switch event {
        case .itemAdded(let item):
            // Only add if not already present (avoid duplicates from our own inserts)
            if !items.contains(where: { $0.id == item.id }) {
                items.insert(item, at: 0)
            }

        case .itemUpdated(let item):
            if let index = items.firstIndex(where: { $0.id == item.id }) {
                items[index] = item
            }

        case .itemDeleted(let id):
            items.removeAll { $0.id == id }

        case .error(let error):
            errorMessage = error.localizedDescription
            isConnected = false
        }
    }

    // MARK: - Connection Status

    /// Reconnect if disconnected.
    func reconnect() async {
        if !isConnected {
            await startListening()
        }
    }
}

// MARK: - Connection Status View Helper

extension RealtimeHomeViewModel {
    /// Status indicator text for UI
    var connectionStatusText: String {
        if isConnected {
            return "Connected"
        } else if SupabaseService.shared.isConfigured {
            return "Disconnected"
        } else {
            return "Not Configured"
        }
    }

    /// Status indicator color for UI
    var connectionStatusColor: String {
        isConnected ? "green" : "red"
    }
}

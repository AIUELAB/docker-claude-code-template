import Foundation
import Supabase

/// Item repository with Supabase Realtime support.
///
/// ## Features
/// - Full CRUD operations via Supabase
/// - Real-time updates when data changes
/// - Automatic subscription management
///
/// ## Usage
/// ```swift
/// let repository = RealtimeItemRepository()
///
/// // Start listening for changes
/// await repository.startListening { event in
///     switch event {
///     case .itemAdded(let item):
///         print("New item: \(item.title)")
///     case .itemUpdated(let item):
///         print("Updated: \(item.title)")
///     case .itemDeleted(let id):
///         print("Deleted: \(id)")
///     }
/// }
///
/// // Stop listening when done
/// await repository.stopListening()
/// ```
final class RealtimeItemRepository: ItemRepositoryProtocol {
    // MARK: - Types

    /// Events emitted by the repository
    enum Event {
        case itemAdded(Item)
        case itemUpdated(Item)
        case itemDeleted(id: String)
        case error(Error)
    }

    // MARK: - Constants

    private enum TableName {
        static let items = "items"
    }

    private enum ColumnName {
        static let id = "id"
        static let title = "title"
        static let subtitle = "subtitle"
        static let createdAt = "created_at"
    }

    // MARK: - Properties

    private var subscription: RealtimeService.Subscription?
    private var eventHandler: ((Event) -> Void)?

    private var client: SupabaseClient? {
        SupabaseService.shared.client
    }

    // MARK: - ItemRepositoryProtocol

    func fetchItems() async throws -> [Item] {
        let client = try SupabaseService.shared.requireClient()

        let response: [SupabaseItem] = try await client
            .from(TableName.items)
            .select()
            .order(ColumnName.createdAt, ascending: false)
            .execute()
            .value

        return response.map { $0.toItem() }
    }

    func saveItem(_ item: Item) async throws {
        let client = try SupabaseService.shared.requireClient()
        let supabaseItem = SupabaseItem(from: item)

        try await client
            .from(TableName.items)
            .upsert(supabaseItem)
            .execute()
    }

    func deleteItem(_ id: String) async throws {
        let client = try SupabaseService.shared.requireClient()

        try await client
            .from(TableName.items)
            .delete()
            .eq(ColumnName.id, value: id)
            .execute()
    }

    // MARK: - Realtime Methods

    /// Start listening for realtime changes.
    ///
    /// - Parameter handler: Callback for receiving events
    func startListening(handler: @escaping (Event) -> Void) async {
        self.eventHandler = handler

        do {
            subscription = try await RealtimeService.shared.subscribeToTable(
                TableName.items,
                as: SupabaseItem.self
            ) { [weak self] change in
                self?.handleChange(change)
            }
        } catch {
            handler(.error(error))
        }
    }

    /// Stop listening for realtime changes.
    func stopListening() async {
        if let subscription = subscription {
            await RealtimeService.shared.unsubscribe(subscription)
            self.subscription = nil
        }
        eventHandler = nil
    }

    /// Check if currently listening for changes.
    var isListening: Bool {
        subscription != nil
    }

    // MARK: - Private Helpers

    private func handleChange(_ change: RealtimeService.Change<SupabaseItem>) {
        switch change {
        case .insert(let record):
            eventHandler?(.itemAdded(record.toItem()))

        case .update(let record):
            eventHandler?(.itemUpdated(record.toItem()))

        case .delete(let oldRecord):
            if let idValue = oldRecord["id"],
               let id = idValue.stringValue {
                eventHandler?(.itemDeleted(id: id))
            }
        }
    }
}

// MARK: - Supabase Data Transfer Object

/// Internal DTO for Supabase table mapping.
private struct SupabaseItem: Codable {
    let id: String
    let title: String
    let subtitle: String
    let created_at: Date

    init(from item: Item) {
        self.id = item.id
        self.title = item.title
        self.subtitle = item.subtitle
        self.created_at = item.createdAt
    }

    func toItem() -> Item {
        Item(
            id: id,
            title: title,
            subtitle: subtitle,
            createdAt: created_at
        )
    }
}

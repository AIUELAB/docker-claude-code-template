import Foundation
import Supabase

/// Service for managing Supabase Realtime subscriptions.
///
/// ## Setup
/// Ensure Supabase is configured before using Realtime features.
///
/// ## Usage
/// ```swift
/// // Subscribe to a table
/// let subscription = try await RealtimeService.shared.subscribeToTable("items") { change in
///     switch change {
///     case .insert(let record):
///         print("New item: \(record)")
///     case .update(let record):
///         print("Updated: \(record)")
///     case .delete(let oldRecord):
///         print("Deleted: \(oldRecord)")
///     }
/// }
///
/// // Unsubscribe when done
/// await RealtimeService.shared.unsubscribe(subscription)
/// ```
@MainActor
final class RealtimeService {
    // MARK: - Singleton

    static let shared = RealtimeService()

    // MARK: - Types

    /// Represents a change event from Realtime
    enum Change<T: Decodable> {
        case insert(T)
        case update(T)
        case delete(old: [String: AnyJSON])
    }

    /// Subscription handle for managing active subscriptions
    struct Subscription: Hashable {
        let id: UUID
        let table: String
        fileprivate let channel: RealtimeChannelV2

        static func == (lhs: Subscription, rhs: Subscription) -> Bool {
            lhs.id == rhs.id
        }

        func hash(into hasher: inout Hasher) {
            hasher.combine(id)
        }
    }

    // MARK: - Properties

    private var activeSubscriptions: [UUID: Subscription] = [:]

    // MARK: - Initialization

    private init() {}

    // MARK: - Subscribe Methods

    /// Subscribe to all changes on a table.
    ///
    /// - Parameters:
    ///   - table: The table name to subscribe to
    ///   - schema: The schema name (default: "public")
    ///   - handler: Callback for receiving changes
    /// - Returns: A subscription handle for managing the subscription
    func subscribeToTable<T: Decodable>(
        _ table: String,
        schema: String = "public",
        as type: T.Type,
        handler: @escaping (Change<T>) -> Void
    ) async throws -> Subscription {
        let client = try SupabaseService.shared.requireClient()

        let channel = client.realtimeV2.channel("public:\(table)")

        let changes = channel.postgresChange(
            AnyAction.self,
            schema: schema,
            table: table
        )

        let subscriptionId = UUID()

        Task {
            for await change in changes {
                await MainActor.run {
                    self.handleChange(change, type: type, handler: handler)
                }
            }
        }

        await channel.subscribe()

        let subscription = Subscription(
            id: subscriptionId,
            table: table,
            channel: channel
        )

        activeSubscriptions[subscriptionId] = subscription

        return subscription
    }

    /// Subscribe to INSERT events only.
    func subscribeToInserts<T: Decodable>(
        _ table: String,
        schema: String = "public",
        as type: T.Type,
        handler: @escaping (T) -> Void
    ) async throws -> Subscription {
        try await subscribeToTable(table, schema: schema, as: type) { change in
            if case .insert(let record) = change {
                handler(record)
            }
        }
    }

    /// Subscribe to UPDATE events only.
    func subscribeToUpdates<T: Decodable>(
        _ table: String,
        schema: String = "public",
        as type: T.Type,
        handler: @escaping (T) -> Void
    ) async throws -> Subscription {
        try await subscribeToTable(table, schema: schema, as: type) { change in
            if case .update(let record) = change {
                handler(record)
            }
        }
    }

    /// Subscribe to DELETE events only.
    func subscribeToDeletes(
        _ table: String,
        schema: String = "public",
        handler: @escaping ([String: AnyJSON]) -> Void
    ) async throws -> Subscription {
        try await subscribeToTable(table, schema: schema, as: EmptyDecodable.self) { change in
            if case .delete(let oldRecord) = change {
                handler(oldRecord)
            }
        }
    }

    // MARK: - Unsubscribe

    /// Unsubscribe from a specific subscription.
    func unsubscribe(_ subscription: Subscription) async {
        await subscription.channel.unsubscribe()
        activeSubscriptions.removeValue(forKey: subscription.id)
    }

    /// Unsubscribe from all subscriptions for a table.
    func unsubscribeFromTable(_ table: String) async {
        let subscriptions = activeSubscriptions.values.filter { $0.table == table }
        for subscription in subscriptions {
            await unsubscribe(subscription)
        }
    }

    /// Unsubscribe from all active subscriptions.
    func unsubscribeAll() async {
        for subscription in activeSubscriptions.values {
            await subscription.channel.unsubscribe()
        }
        activeSubscriptions.removeAll()
    }

    // MARK: - Private Helpers

    private func handleChange<T: Decodable>(
        _ change: AnyAction,
        type: T.Type,
        handler: (Change<T>) -> Void
    ) {
        let decoder = JSONDecoder()
        decoder.dateDecodingStrategy = .iso8601

        switch change {
        case .insert(let action):
            if let record = try? action.decodeRecord(as: type, decoder: decoder) {
                handler(.insert(record))
            }
        case .update(let action):
            if let record = try? action.decodeRecord(as: type, decoder: decoder) {
                handler(.update(record))
            }
        case .delete(let action):
            handler(.delete(old: action.oldRecord))
        default:
            break
        }
    }
}

// MARK: - Helper Types

/// Empty decodable for delete-only subscriptions
private struct EmptyDecodable: Decodable {}

// MARK: - Realtime Errors

enum RealtimeError: LocalizedError {
    case notConfigured
    case subscriptionFailed(Error)
    case decodingFailed

    var errorDescription: String? {
        switch self {
        case .notConfigured:
            return "Supabase Realtime is not configured."
        case .subscriptionFailed(let error):
            return "Subscription failed: \(error.localizedDescription)"
        case .decodingFailed:
            return "Failed to decode realtime data."
        }
    }
}

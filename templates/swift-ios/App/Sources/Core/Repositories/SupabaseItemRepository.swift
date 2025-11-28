import Foundation
import Supabase

/// Supabase implementation of ItemRepositoryProtocol.
///
/// ## Setup
/// Before using this repository:
/// 1. Configure SupabaseService with your credentials
/// 2. Create the "items" table in Supabase with the following schema:
///
/// ```sql
/// CREATE TABLE items (
///     id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
///     title TEXT NOT NULL,
///     subtitle TEXT NOT NULL,
///     created_at TIMESTAMPTZ DEFAULT NOW()
/// );
///
/// -- Enable Row Level Security
/// ALTER TABLE items ENABLE ROW LEVEL SECURITY;
///
/// -- Create policy for authenticated users (optional)
/// CREATE POLICY "Users can manage their items" ON items
///     FOR ALL USING (auth.uid() IS NOT NULL);
/// ```
///
/// ## Usage
/// ```swift
/// let repository = SupabaseItemRepository()
/// let items = try await repository.fetchItems()
/// ```
final class SupabaseItemRepository: ItemRepositoryProtocol {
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
}

// MARK: - Supabase Data Transfer Object

/// Internal DTO for Supabase table mapping.
/// Uses snake_case to match Supabase column naming convention.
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

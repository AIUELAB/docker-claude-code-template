import Foundation

/// A simple item model for demonstration.
struct Item: Identifiable, Codable, Equatable {
    let id: String
    var title: String
    var subtitle: String
    var createdAt: Date

    init(
        id: String = UUID().uuidString,
        title: String,
        subtitle: String,
        createdAt: Date = Date()
    ) {
        self.id = id
        self.title = title
        self.subtitle = subtitle
        self.createdAt = createdAt
    }
}

// MARK: - Mock Data

extension Item {
    static let mockItems: [Item] = [
        Item(title: "First Item", subtitle: "This is the first item"),
        Item(title: "Second Item", subtitle: "This is the second item"),
        Item(title: "Third Item", subtitle: "This is the third item")
    ]
}

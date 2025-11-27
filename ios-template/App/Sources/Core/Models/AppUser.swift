import Foundation
import Supabase

/// Application user model mapped from Supabase Auth user.
struct AppUser: Identifiable, Equatable {
    let id: String
    let email: String?
    let createdAt: Date
    let lastSignInAt: Date?

    /// User metadata from Supabase
    var displayName: String?
    var avatarURL: URL?

    init(
        id: String,
        email: String?,
        createdAt: Date = Date(),
        lastSignInAt: Date? = nil,
        displayName: String? = nil,
        avatarURL: URL? = nil
    ) {
        self.id = id
        self.email = email
        self.createdAt = createdAt
        self.lastSignInAt = lastSignInAt
        self.displayName = displayName
        self.avatarURL = avatarURL
    }

    /// Initialize from Supabase User object.
    init(from supabaseUser: User) {
        self.id = supabaseUser.id.uuidString
        self.email = supabaseUser.email
        self.createdAt = supabaseUser.createdAt
        self.lastSignInAt = supabaseUser.lastSignInAt

        // Extract metadata if available
        let metadata = supabaseUser.userMetadata
        self.displayName = metadata["display_name"]?.stringValue
        if let avatarString = metadata["avatar_url"]?.stringValue {
            self.avatarURL = URL(string: avatarString)
        }
    }
}

// MARK: - Convenience Properties

extension AppUser {
    /// Display name or email prefix for UI.
    var displayText: String {
        if let name = displayName, !name.isEmpty {
            return name
        }
        if let email = email {
            return email.components(separatedBy: "@").first ?? email
        }
        return "User"
    }

    /// First letter of display text for avatar placeholder.
    var avatarInitial: String {
        String(displayText.prefix(1)).uppercased()
    }
}

// MARK: - Mock Data

extension AppUser {
    static let mock = AppUser(
        id: "mock-user-id",
        email: "user@example.com",
        createdAt: Date(),
        lastSignInAt: Date(),
        displayName: "Test User"
    )
}

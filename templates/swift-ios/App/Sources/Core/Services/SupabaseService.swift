import Foundation
import Supabase

/// Supabase client singleton for database and authentication operations.
///
/// ## Setup
/// Before using this service, configure your Supabase credentials in `.env.mcp`:
/// ```
/// SUPABASE_URL=https://your-project.supabase.co
/// SUPABASE_ANON_KEY=your_anon_key
/// ```
///
/// ## Usage
/// ```swift
/// // Fetch data
/// let items: [Item] = try await SupabaseService.shared.client
///     .from("items")
///     .select()
///     .execute()
///     .value
///
/// // Insert data
/// try await SupabaseService.shared.client
///     .from("items")
///     .insert(newItem)
///     .execute()
/// ```
final class SupabaseService {
    // MARK: - Singleton

    static let shared = SupabaseService()

    // MARK: - Properties

    /// The Supabase client instance.
    /// Returns nil if credentials are not configured.
    private(set) var client: SupabaseClient?

    /// Whether Supabase is properly configured and ready to use.
    var isConfigured: Bool {
        client != nil
    }

    // MARK: - Configuration Keys

    private enum ConfigKeys {
        static let supabaseURL = "SUPABASE_URL"
        static let supabaseAnonKey = "SUPABASE_ANON_KEY"
    }

    // MARK: - Initialization

    private init() {
        configureClient()
    }

    // MARK: - Configuration

    /// Configure the Supabase client from environment variables.
    ///
    /// This method reads credentials from:
    /// 1. Environment variables (for CI/CD and local development)
    /// 2. Info.plist (for production builds)
    private func configureClient() {
        guard let urlString = getConfigValue(for: ConfigKeys.supabaseURL),
              let url = URL(string: urlString),
              let anonKey = getConfigValue(for: ConfigKeys.supabaseAnonKey)
        else {
            print("⚠️ Supabase not configured. Set SUPABASE_URL and SUPABASE_ANON_KEY.")
            return
        }

        client = SupabaseClient(
            supabaseURL: url,
            supabaseKey: anonKey
        )

        print("✅ Supabase configured: \(url.host ?? "unknown")")
    }

    /// Get configuration value from environment or Info.plist
    private func getConfigValue(for key: String) -> String? {
        // First try environment variable
        if let envValue = ProcessInfo.processInfo.environment[key], !envValue.isEmpty {
            return envValue
        }

        // Then try Info.plist
        if let plistValue = Bundle.main.infoDictionary?[key] as? String, !plistValue.isEmpty {
            return plistValue
        }

        return nil
    }

    // MARK: - Reconfiguration

    /// Reconfigure the client with new credentials.
    /// Useful for testing or dynamic configuration changes.
    func configure(url: URL, anonKey: String) {
        client = SupabaseClient(
            supabaseURL: url,
            supabaseKey: anonKey
        )
    }

    /// Reset the client (useful for logout scenarios)
    func reset() {
        client = nil
    }
}

// MARK: - Convenience Extensions

extension SupabaseService {
    /// Safely get the client, throwing an error if not configured
    func requireClient() throws -> SupabaseClient {
        guard let client = client else {
            throw SupabaseError.notConfigured
        }
        return client
    }
}

// MARK: - Error Types

enum SupabaseError: LocalizedError {
    case notConfigured
    case invalidResponse
    case networkError(Error)

    var errorDescription: String? {
        switch self {
        case .notConfigured:
            return "Supabase is not configured. Please set SUPABASE_URL and SUPABASE_ANON_KEY."
        case .invalidResponse:
            return "Invalid response from Supabase."
        case .networkError(let error):
            return "Network error: \(error.localizedDescription)"
        }
    }
}

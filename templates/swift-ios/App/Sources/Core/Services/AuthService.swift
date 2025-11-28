import Foundation
import Supabase

/// Authentication service using Supabase Auth.
///
/// ## Setup
/// Configure Supabase credentials in `.env.mcp` or Info.plist before using.
///
/// ## Usage
/// ```swift
/// // Sign up
/// try await AuthService.shared.signUp(email: "user@example.com", password: "password")
///
/// // Sign in
/// try await AuthService.shared.signIn(email: "user@example.com", password: "password")
///
/// // Sign out
/// try await AuthService.shared.signOut()
///
/// // Get current user
/// let user = AuthService.shared.currentUser
/// ```
@MainActor
final class AuthService: ObservableObject, AuthServiceProtocol {
    // MARK: - Singleton

    static let shared = AuthService()

    // MARK: - Published Properties

    @Published private(set) var currentUser: AppUser?
    @Published private(set) var isAuthenticated = false
    @Published private(set) var isLoading = false

    // MARK: - Private Properties

    private var authStateTask: Task<Void, Never>?

    // MARK: - Initialization

    private init() {
        setupAuthStateListener()
    }

    deinit {
        authStateTask?.cancel()
    }

    // MARK: - Auth State Listener

    private func setupAuthStateListener() {
        guard SupabaseService.shared.isConfigured else { return }

        authStateTask = Task {
            guard let client = SupabaseService.shared.client else { return }

            for await (event, session) in client.auth.authStateChanges {
                await handleAuthStateChange(event: event, session: session)
            }
        }
    }

    private func handleAuthStateChange(event: AuthChangeEvent, session: Session?) async {
        switch event {
        case .signedIn, .tokenRefreshed:
            if let user = session?.user {
                currentUser = AppUser(from: user)
                isAuthenticated = true
            }
        case .signedOut:
            currentUser = nil
            isAuthenticated = false
        default:
            break
        }
    }

    // MARK: - Sign Up

    /// Create a new user account with email and password.
    ///
    /// - Parameters:
    ///   - email: User's email address
    ///   - password: Password (minimum 6 characters)
    /// - Throws: `AuthError` if sign up fails
    func signUp(email: String, password: String) async throws {
        let client = try SupabaseService.shared.requireClient()

        isLoading = true
        defer { isLoading = false }

        let response = try await client.auth.signUp(
            email: email,
            password: password
        )

        if let user = response.session?.user {
            currentUser = AppUser(from: user)
            isAuthenticated = true
        }
    }

    // MARK: - Sign In

    /// Sign in with email and password.
    ///
    /// - Parameters:
    ///   - email: User's email address
    ///   - password: User's password
    /// - Throws: `AuthError` if sign in fails
    func signIn(email: String, password: String) async throws {
        let client = try SupabaseService.shared.requireClient()

        isLoading = true
        defer { isLoading = false }

        let session = try await client.auth.signIn(
            email: email,
            password: password
        )

        currentUser = AppUser(from: session.user)
        isAuthenticated = true
    }

    // MARK: - Sign Out

    /// Sign out the current user.
    func signOut() async throws {
        let client = try SupabaseService.shared.requireClient()

        isLoading = true
        defer { isLoading = false }

        try await client.auth.signOut()

        currentUser = nil
        isAuthenticated = false
    }

    // MARK: - Password Reset

    /// Send password reset email.
    ///
    /// - Parameter email: User's email address
    func resetPassword(email: String) async throws {
        let client = try SupabaseService.shared.requireClient()

        isLoading = true
        defer { isLoading = false }

        try await client.auth.resetPasswordForEmail(email)
    }

    // MARK: - Session Management

    /// Check if there's an active session and restore it.
    func restoreSession() async {
        guard let client = SupabaseService.shared.client else { return }

        isLoading = true
        defer { isLoading = false }

        do {
            let session = try await client.auth.session
            currentUser = AppUser(from: session.user)
            isAuthenticated = true
        } catch {
            currentUser = nil
            isAuthenticated = false
        }
    }

    /// Refresh the current session token.
    func refreshSession() async throws {
        let client = try SupabaseService.shared.requireClient()

        let session = try await client.auth.refreshSession()
        currentUser = AppUser(from: session.user)
    }
}

// MARK: - Auth Errors

enum AuthError: LocalizedError {
    case invalidCredentials
    case userNotFound
    case emailNotConfirmed
    case weakPassword
    case networkError(Error)
    case unknown(Error)

    var errorDescription: String? {
        switch self {
        case .invalidCredentials:
            return "Invalid email or password."
        case .userNotFound:
            return "No user found with this email."
        case .emailNotConfirmed:
            return "Please confirm your email address."
        case .weakPassword:
            return "Password must be at least 6 characters."
        case .networkError(let error):
            return "Network error: \(error.localizedDescription)"
        case .unknown(let error):
            return "An error occurred: \(error.localizedDescription)"
        }
    }
}

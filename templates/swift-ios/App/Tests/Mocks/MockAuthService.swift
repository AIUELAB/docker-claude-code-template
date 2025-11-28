import Foundation
@testable import MyApp

/// Mock implementation of AuthService for testing.
@MainActor
final class MockAuthService: ObservableObject, AuthServiceProtocol {
    // MARK: - Published Properties

    @Published var currentUser: AppUser?
    @Published var isAuthenticated = false
    @Published var isLoading = false

    // MARK: - Mock Control Properties

    var shouldFailSignIn = false
    var shouldFailSignUp = false
    var shouldFailSignOut = false
    var shouldFailResetPassword = false
    var delay: UInt64 = 0

    var signInCallCount = 0
    var signUpCallCount = 0
    var signOutCallCount = 0
    var resetPasswordCallCount = 0

    var lastSignInEmail: String?
    var lastSignInPassword: String?
    var lastSignUpEmail: String?
    var lastSignUpPassword: String?
    var lastResetPasswordEmail: String?

    // MARK: - Mock User

    static let mockUser = AppUser(
        id: "mock-user-id",
        email: "test@example.com",
        createdAt: Date(),
        lastSignInAt: Date(),
        displayName: "Test User"
    )

    // MARK: - Mock Methods

    func signIn(email: String, password: String) async throws {
        signInCallCount += 1
        lastSignInEmail = email
        lastSignInPassword = password

        isLoading = true
        defer { isLoading = false }

        if delay > 0 {
            try await Task.sleep(nanoseconds: delay)
        }

        if shouldFailSignIn {
            throw MockAuthError.signInFailed
        }

        currentUser = MockAuthService.mockUser
        isAuthenticated = true
    }

    func signUp(email: String, password: String) async throws {
        signUpCallCount += 1
        lastSignUpEmail = email
        lastSignUpPassword = password

        isLoading = true
        defer { isLoading = false }

        if delay > 0 {
            try await Task.sleep(nanoseconds: delay)
        }

        if shouldFailSignUp {
            throw MockAuthError.signUpFailed
        }

        currentUser = MockAuthService.mockUser
        isAuthenticated = true
    }

    func signOut() async throws {
        signOutCallCount += 1

        isLoading = true
        defer { isLoading = false }

        if shouldFailSignOut {
            throw MockAuthError.signOutFailed
        }

        currentUser = nil
        isAuthenticated = false
    }

    func resetPassword(email: String) async throws {
        resetPasswordCallCount += 1
        lastResetPasswordEmail = email

        isLoading = true
        defer { isLoading = false }

        if shouldFailResetPassword {
            throw MockAuthError.resetPasswordFailed
        }
    }

    func restoreSession() async {
        // No-op for testing
    }

    func refreshSession() async throws {
        // No-op for testing
    }

    // MARK: - Reset

    func reset() {
        currentUser = nil
        isAuthenticated = false
        isLoading = false

        shouldFailSignIn = false
        shouldFailSignUp = false
        shouldFailSignOut = false
        shouldFailResetPassword = false
        delay = 0

        signInCallCount = 0
        signUpCallCount = 0
        signOutCallCount = 0
        resetPasswordCallCount = 0

        lastSignInEmail = nil
        lastSignInPassword = nil
        lastSignUpEmail = nil
        lastSignUpPassword = nil
        lastResetPasswordEmail = nil
    }
}

// MARK: - Mock Errors

enum MockAuthError: LocalizedError {
    case signInFailed
    case signUpFailed
    case signOutFailed
    case resetPasswordFailed

    var errorDescription: String? {
        switch self {
        case .signInFailed:
            return "Mock sign in failed"
        case .signUpFailed:
            return "Mock sign up failed"
        case .signOutFailed:
            return "Mock sign out failed"
        case .resetPasswordFailed:
            return "Mock reset password failed"
        }
    }
}

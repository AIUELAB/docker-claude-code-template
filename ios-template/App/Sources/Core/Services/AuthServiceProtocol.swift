import Foundation

/// Protocol for authentication operations.
/// Allows for dependency injection and testing.
@MainActor
protocol AuthServiceProtocol: AnyObject {
    var currentUser: AppUser? { get }
    var isAuthenticated: Bool { get }
    var isLoading: Bool { get }

    func signIn(email: String, password: String) async throws
    func signUp(email: String, password: String) async throws
    func signOut() async throws
    func resetPassword(email: String) async throws
    func restoreSession() async
    func refreshSession() async throws
}

import AuthenticationServices
import Foundation
import Supabase

/// Service for handling social authentication (Apple, Google).
///
/// ## Setup
/// 1. Enable Apple/Google providers in Supabase Dashboard → Authentication → Providers
/// 2. Add Sign in with Apple capability in Xcode
/// 3. For Google: Configure OAuth credentials in Google Cloud Console
///
/// ## Usage
/// ```swift
/// // Sign in with Apple
/// try await SocialAuthService.shared.signInWithApple()
///
/// // Sign in with Google
/// try await SocialAuthService.shared.signInWithGoogle()
/// ```
@MainActor
final class SocialAuthService: NSObject, ObservableObject {
    // MARK: - Singleton

    static let shared = SocialAuthService()

    // MARK: - Properties

    @Published private(set) var isLoading = false

    private var appleSignInContinuation: CheckedContinuation<ASAuthorization, Error>?

    // MARK: - Initialization

    private override init() {
        super.init()
    }

    // MARK: - Sign in with Apple

    /// Initiate Sign in with Apple flow.
    ///
    /// - Throws: `SocialAuthError` if sign in fails
    func signInWithApple() async throws {
        let client = try SupabaseService.shared.requireClient()

        isLoading = true
        defer { isLoading = false }

        // Create Apple ID request
        let request = ASAuthorizationAppleIDProvider().createRequest()
        request.requestedScopes = [.email, .fullName]

        // Get the authorization
        let authorization = try await performAppleSignIn(request: request)

        guard let appleIDCredential = authorization.credential as? ASAuthorizationAppleIDCredential,
              let identityToken = appleIDCredential.identityToken,
              let tokenString = String(data: identityToken, encoding: .utf8)
        else {
            throw SocialAuthError.invalidCredentials
        }

        // Sign in to Supabase with Apple token
        try await client.auth.signInWithIdToken(
            credentials: .init(
                provider: .apple,
                idToken: tokenString
            )
        )

        // Update user metadata with name if available
        if let fullName = appleIDCredential.fullName {
            let displayName = [fullName.givenName, fullName.familyName]
                .compactMap { $0 }
                .joined(separator: " ")

            if !displayName.isEmpty {
                try? await client.auth.update(user: UserAttributes(
                    data: ["display_name": .string(displayName)]
                ))
            }
        }

        // Update AuthService state
        await AuthService.shared.restoreSession()
    }

    private func performAppleSignIn(request: ASAuthorizationAppleIDRequest) async throws -> ASAuthorization {
        try await withCheckedThrowingContinuation { continuation in
            self.appleSignInContinuation = continuation

            let controller = ASAuthorizationController(authorizationRequests: [request])
            controller.delegate = self
            controller.performRequests()
        }
    }

    // MARK: - Sign in with Google

    /// Initiate Sign in with Google flow.
    ///
    /// - Note: Requires GoogleSignIn SDK. This implementation uses Supabase OAuth.
    /// - Throws: `SocialAuthError` if sign in fails
    func signInWithGoogle() async throws {
        let client = try SupabaseService.shared.requireClient()

        isLoading = true
        defer { isLoading = false }

        // Use Supabase OAuth flow for Google
        // This opens a browser for Google authentication
        let url = try await client.auth.getOAuthSignInURL(
            provider: .google,
            redirectTo: URL(string: "myapp://auth/callback")
        )

        // Open URL in browser
        await MainActor.run {
            #if os(iOS)
            UIApplication.shared.open(url)
            #endif
        }

        // Note: The app needs to handle the callback URL in AppDelegate/SceneDelegate
        // or using onOpenURL in SwiftUI to complete the authentication
    }

    /// Handle OAuth callback URL.
    ///
    /// Call this from your app's URL handler when receiving the OAuth callback.
    /// - Parameter url: The callback URL from OAuth provider
    func handleOAuthCallback(_ url: URL) async throws {
        let client = try SupabaseService.shared.requireClient()

        isLoading = true
        defer { isLoading = false }

        try await client.auth.session(from: url)

        // Update AuthService state
        await AuthService.shared.restoreSession()
    }

    // MARK: - Check Apple Sign In Status

    /// Check if user's Apple ID credential is still valid.
    func checkAppleCredentialState(userID: String) async -> ASAuthorizationAppleIDProvider.CredentialState {
        await withCheckedContinuation { continuation in
            ASAuthorizationAppleIDProvider().getCredentialState(forUserID: userID) { state, _ in
                continuation.resume(returning: state)
            }
        }
    }
}

// MARK: - ASAuthorizationControllerDelegate

extension SocialAuthService: ASAuthorizationControllerDelegate {
    nonisolated func authorizationController(
        controller: ASAuthorizationController,
        didCompleteWithAuthorization authorization: ASAuthorization
    ) {
        Task { @MainActor in
            appleSignInContinuation?.resume(returning: authorization)
            appleSignInContinuation = nil
        }
    }

    nonisolated func authorizationController(
        controller: ASAuthorizationController,
        didCompleteWithError error: Error
    ) {
        Task { @MainActor in
            appleSignInContinuation?.resume(throwing: error)
            appleSignInContinuation = nil
        }
    }
}

// MARK: - Social Auth Errors

enum SocialAuthError: LocalizedError {
    case invalidCredentials
    case providerNotConfigured
    case cancelled
    case networkError(Error)
    case unknown(Error)

    var errorDescription: String? {
        switch self {
        case .invalidCredentials:
            return "Invalid credentials from provider."
        case .providerNotConfigured:
            return "Authentication provider is not configured."
        case .cancelled:
            return "Sign in was cancelled."
        case .networkError(let error):
            return "Network error: \(error.localizedDescription)"
        case .unknown(let error):
            return "An error occurred: \(error.localizedDescription)"
        }
    }
}

import Foundation

/// ViewModel for authentication screens.
@MainActor
@Observable
final class AuthViewModel {
    // MARK: - Properties

    var email = ""
    var password = ""
    var confirmPassword = ""

    private(set) var isLoading = false
    private(set) var errorMessage: String?
    private(set) var successMessage: String?

    /// Validation state
    var isEmailValid: Bool {
        email.contains("@") && email.contains(".")
    }

    var isPasswordValid: Bool {
        password.count >= 6
    }

    var doPasswordsMatch: Bool {
        password == confirmPassword
    }

    var canSignIn: Bool {
        isEmailValid && isPasswordValid
    }

    var canSignUp: Bool {
        isEmailValid && isPasswordValid && doPasswordsMatch
    }

    // MARK: - Dependencies

    private let authService: any AuthServiceProtocol

    // MARK: - Initialization

    init(authService: any AuthServiceProtocol = AuthService.shared) {
        self.authService = authService
    }

    // MARK: - Actions

    /// Sign in with current email and password.
    func signIn() async {
        guard canSignIn else {
            errorMessage = "Please enter a valid email and password."
            return
        }

        isLoading = true
        errorMessage = nil

        do {
            try await authService.signIn(email: email, password: password)
            clearFields()
        } catch {
            errorMessage = error.localizedDescription
        }

        isLoading = false
    }

    /// Sign up with current email and password.
    func signUp() async {
        guard canSignUp else {
            if !doPasswordsMatch {
                errorMessage = "Passwords do not match."
            } else {
                errorMessage = "Please enter a valid email and password (min 6 characters)."
            }
            return
        }

        isLoading = true
        errorMessage = nil

        do {
            try await authService.signUp(email: email, password: password)
            successMessage = "Account created! Please check your email to confirm."
            clearFields()
        } catch {
            errorMessage = error.localizedDescription
        }

        isLoading = false
    }

    /// Send password reset email.
    func resetPassword() async {
        guard isEmailValid else {
            errorMessage = "Please enter a valid email address."
            return
        }

        isLoading = true
        errorMessage = nil

        do {
            try await authService.resetPassword(email: email)
            successMessage = "Password reset email sent. Please check your inbox."
        } catch {
            errorMessage = error.localizedDescription
        }

        isLoading = false
    }

    /// Clear all input fields.
    func clearFields() {
        email = ""
        password = ""
        confirmPassword = ""
    }

    /// Clear error and success messages.
    func clearMessages() {
        errorMessage = nil
        successMessage = nil
    }
}

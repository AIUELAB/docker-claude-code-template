import AuthenticationServices
import SwiftUI

/// Social authentication buttons for Apple and Google sign in.
struct SocialAuthButtons: View {
    @StateObject private var socialAuthService = SocialAuthService.shared
    @State private var errorMessage: String?
    @State private var showError = false

    var body: some View {
        VStack(spacing: 12) {
            signInWithAppleButton
            signInWithGoogleButton

            if socialAuthService.isLoading {
                ProgressView()
                    .padding(.top, 8)
            }
        }
        .alert("Sign In Error", isPresented: $showError) {
            Button("OK") {
                errorMessage = nil
            }
        } message: {
            Text(errorMessage ?? "An error occurred")
        }
    }

    // MARK: - Sign in with Apple Button

    private var signInWithAppleButton: some View {
        SignInWithAppleButton(.signIn) { request in
            request.requestedScopes = [.email, .fullName]
        } onCompletion: { _ in
            // Completion is handled by SocialAuthService
        }
        .signInWithAppleButtonStyle(.black)
        .frame(height: 50)
        .cornerRadius(8)
        .onTapGesture {
            Task {
                await signInWithApple()
            }
        }
    }

    // MARK: - Sign in with Google Button

    private var signInWithGoogleButton: some View {
        Button {
            Task {
                await signInWithGoogle()
            }
        } label: {
            HStack(spacing: 8) {
                Image(systemName: "g.circle.fill")
                    .font(.title2)
                Text("Sign in with Google")
                    .fontWeight(.medium)
            }
            .frame(maxWidth: .infinity)
            .frame(height: 50)
            .background(Color(.systemBackground))
            .foregroundColor(.primary)
            .cornerRadius(8)
            .overlay(
                RoundedRectangle(cornerRadius: 8)
                    .stroke(Color.gray.opacity(0.3), lineWidth: 1)
            )
        }
        .disabled(socialAuthService.isLoading)
    }

    // MARK: - Actions

    private func signInWithApple() async {
        do {
            try await socialAuthService.signInWithApple()
        } catch let error as ASAuthorizationError where error.code == .canceled {
            // User cancelled, don't show error
        } catch {
            errorMessage = error.localizedDescription
            showError = true
        }
    }

    private func signInWithGoogle() async {
        do {
            try await socialAuthService.signInWithGoogle()
        } catch {
            errorMessage = error.localizedDescription
            showError = true
        }
    }
}

// MARK: - Divider with Text

struct DividerWithText: View {
    let text: String

    var body: some View {
        HStack {
            line
            Text(text)
                .font(.caption)
                .foregroundColor(.secondary)
            line
        }
    }

    private var line: some View {
        Rectangle()
            .fill(Color.gray.opacity(0.3))
            .frame(height: 1)
    }
}

// MARK: - Preview

#Preview {
    VStack {
        SocialAuthButtons()
        DividerWithText(text: "or")
    }
    .padding()
}

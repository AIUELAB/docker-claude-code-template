import SwiftUI

/// Authentication view with login and sign up modes.
struct AuthView: View {
    @State private var viewModel = AuthViewModel()
    @State private var isSignUpMode = false
    @State private var showResetPassword = false

    var body: some View {
        NavigationStack {
            ScrollView {
                VStack(spacing: 32) {
                    headerSection
                    socialAuthSection
                    formSection
                    actionButtons
                    footerSection
                }
                .padding()
            }
            .navigationTitle(isSignUpMode ? "Create Account" : "Sign In")
            .alert("Reset Password", isPresented: $showResetPassword) {
                resetPasswordAlert
            }
            .onChange(of: isSignUpMode) {
                viewModel.clearMessages()
            }
        }
    }

    // MARK: - Header Section

    private var headerSection: some View {
        VStack(spacing: 8) {
            Image(systemName: "person.circle.fill")
                .font(.system(size: 80))
                .foregroundStyle(.blue)

            Text(isSignUpMode ? "Join Us" : "Welcome Back")
                .font(.title2)
                .fontWeight(.semibold)
        }
        .padding(.top, 20)
    }

    // MARK: - Social Auth Section

    private var socialAuthSection: some View {
        VStack(spacing: 16) {
            SocialAuthButtons()

            DividerWithText(text: "or continue with email")
        }
    }

    // MARK: - Form Section

    private var formSection: some View {
        VStack(spacing: 16) {
            // Email field
            TextField("Email", text: $viewModel.email)
                .textFieldStyle(.roundedBorder)
                .textContentType(.emailAddress)
                .keyboardType(.emailAddress)
                .autocapitalization(.none)

            // Password field
            SecureField("Password", text: $viewModel.password)
                .textFieldStyle(.roundedBorder)
                .textContentType(isSignUpMode ? .newPassword : .password)

            // Confirm password (sign up only)
            if isSignUpMode {
                SecureField("Confirm Password", text: $viewModel.confirmPassword)
                    .textFieldStyle(.roundedBorder)
                    .textContentType(.newPassword)
            }

            // Messages
            if let error = viewModel.errorMessage {
                Text(error)
                    .font(.caption)
                    .foregroundStyle(.red)
                    .multilineTextAlignment(.center)
            }

            if let success = viewModel.successMessage {
                Text(success)
                    .font(.caption)
                    .foregroundStyle(.green)
                    .multilineTextAlignment(.center)
            }
        }
    }

    // MARK: - Action Buttons

    private var actionButtons: some View {
        VStack(spacing: 12) {
            // Primary action button
            Button {
                Task {
                    if isSignUpMode {
                        await viewModel.signUp()
                    } else {
                        await viewModel.signIn()
                    }
                }
            } label: {
                if viewModel.isLoading {
                    ProgressView()
                        .frame(maxWidth: .infinity)
                } else {
                    Text(isSignUpMode ? "Create Account" : "Sign In")
                        .frame(maxWidth: .infinity)
                }
            }
            .buttonStyle(.borderedProminent)
            .disabled(viewModel.isLoading || (isSignUpMode ? !viewModel.canSignUp : !viewModel.canSignIn))

            // Forgot password (sign in only)
            if !isSignUpMode {
                Button("Forgot Password?") {
                    showResetPassword = true
                }
                .font(.caption)
            }
        }
    }

    // MARK: - Footer Section

    private var footerSection: some View {
        VStack(spacing: 8) {
            Divider()

            HStack {
                Text(isSignUpMode ? "Already have an account?" : "Don't have an account?")
                    .foregroundStyle(.secondary)

                Button(isSignUpMode ? "Sign In" : "Sign Up") {
                    withAnimation {
                        isSignUpMode.toggle()
                        viewModel.clearFields()
                    }
                }
            }
            .font(.subheadline)
        }
        .padding(.top, 16)
    }

    // MARK: - Reset Password Alert

    private var resetPasswordAlert: some View {
        Group {
            TextField("Email", text: $viewModel.email)
            Button("Cancel", role: .cancel) {}
            Button("Send Reset Email") {
                Task {
                    await viewModel.resetPassword()
                }
            }
        }
    }
}

// MARK: - Preview

#Preview {
    AuthView()
}

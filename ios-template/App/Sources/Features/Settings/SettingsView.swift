import SwiftUI

struct SettingsView: View {
    @State private var viewModel = SettingsViewModel()
    @StateObject private var authService = AuthService.shared
    @State private var showLogoutConfirmation = false

    var body: some View {
        NavigationStack {
            Form {
                accountSection
                appearanceSection
                notificationsSection
                aboutSection
            }
            .navigationTitle("Settings")
            .confirmationDialog(
                "Sign Out",
                isPresented: $showLogoutConfirmation,
                titleVisibility: .visible
            ) {
                Button("Sign Out", role: .destructive) {
                    Task {
                        try? await authService.signOut()
                    }
                }
                Button("Cancel", role: .cancel) {}
            } message: {
                Text("Are you sure you want to sign out?")
            }
        }
    }

    private var accountSection: some View {
        Section("Account") {
            if let user = authService.currentUser {
                HStack {
                    // Avatar placeholder
                    ZStack {
                        Circle()
                            .fill(.blue.opacity(0.2))
                            .frame(width: 50, height: 50)
                        Text(user.avatarInitial)
                            .font(.title2)
                            .fontWeight(.semibold)
                            .foregroundStyle(.blue)
                    }

                    VStack(alignment: .leading, spacing: 4) {
                        Text(user.displayText)
                            .font(.headline)
                        if let email = user.email {
                            Text(email)
                                .font(.caption)
                                .foregroundStyle(.secondary)
                        }
                    }
                }
                .padding(.vertical, 4)

                Button("Sign Out", role: .destructive) {
                    showLogoutConfirmation = true
                }
            } else {
                Text("Not signed in")
                    .foregroundStyle(.secondary)
            }
        }
    }

    private var appearanceSection: some View {
        Section("Appearance") {
            Toggle("Dark Mode", isOn: $viewModel.isDarkModeEnabled)

            Picker("Theme Color", selection: $viewModel.selectedTheme) {
                ForEach(Theme.allCases) { theme in
                    Text(theme.displayName)
                        .tag(theme)
                }
            }
        }
    }

    private var notificationsSection: some View {
        Section("Notifications") {
            Toggle("Push Notifications", isOn: $viewModel.isPushEnabled)
            Toggle("Email Notifications", isOn: $viewModel.isEmailEnabled)
        }
    }

    private var aboutSection: some View {
        Section("About") {
            LabeledContent("Version", value: viewModel.appVersion)
            LabeledContent("Build", value: viewModel.buildNumber)

            Link(destination: URL(string: "https://example.com/privacy")!) {
                Text("Privacy Policy")
            }

            Link(destination: URL(string: "https://example.com/terms")!) {
                Text("Terms of Service")
            }
        }
    }
}

#Preview {
    SettingsView()
}

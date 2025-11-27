import SwiftUI

/// Root view that manages navigation based on authentication state.
struct RootView: View {
    @StateObject private var authService = AuthService.shared
    @State private var isCheckingAuth = true

    var body: some View {
        Group {
            if isCheckingAuth {
                loadingView
            } else if authService.isAuthenticated {
                ContentView()
            } else {
                AuthView()
            }
        }
        .task {
            await checkAuthState()
        }
    }

    // MARK: - Loading View

    private var loadingView: some View {
        VStack(spacing: 16) {
            ProgressView()
            Text("Loading...")
                .foregroundStyle(.secondary)
        }
    }

    // MARK: - Auth Check

    private func checkAuthState() async {
        // Small delay to show loading state
        try? await Task.sleep(nanoseconds: 500_000_000)

        await authService.restoreSession()
        isCheckingAuth = false
    }
}

#Preview("Authenticated") {
    RootView()
}

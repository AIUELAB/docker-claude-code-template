import SwiftUI

@main
struct MyApp: App {
    var body: some Scene {
        WindowGroup {
            RootView()
                .onOpenURL { url in
                    handleOAuthCallback(url)
                }
        }
    }

    private func handleOAuthCallback(_ url: URL) {
        // Handle OAuth callback from social providers
        guard url.scheme == "myapp",
              url.host == "auth" else {
            return
        }

        Task {
            try? await SocialAuthService.shared.handleOAuthCallback(url)
        }
    }
}

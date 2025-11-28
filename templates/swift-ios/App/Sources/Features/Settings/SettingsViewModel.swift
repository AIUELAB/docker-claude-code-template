import Foundation
import SwiftUI

@Observable
final class SettingsViewModel {
    // MARK: - Appearance

    var isDarkModeEnabled: Bool {
        didSet {
            UserDefaults.standard.set(isDarkModeEnabled, forKey: Keys.darkMode)
        }
    }

    var selectedTheme: Theme {
        didSet {
            UserDefaults.standard.set(selectedTheme.rawValue, forKey: Keys.theme)
        }
    }

    // MARK: - Notifications

    var isPushEnabled: Bool {
        didSet {
            UserDefaults.standard.set(isPushEnabled, forKey: Keys.pushNotifications)
        }
    }

    var isEmailEnabled: Bool {
        didSet {
            UserDefaults.standard.set(isEmailEnabled, forKey: Keys.emailNotifications)
        }
    }

    // MARK: - App Info

    var appVersion: String {
        Bundle.main.infoDictionary?["CFBundleShortVersionString"] as? String ?? "1.0.0"
    }

    var buildNumber: String {
        Bundle.main.infoDictionary?["CFBundleVersion"] as? String ?? "1"
    }

    // MARK: - Initialization

    init() {
        let defaults = UserDefaults.standard
        self.isDarkModeEnabled = defaults.bool(forKey: Keys.darkMode)
        self.isPushEnabled = defaults.bool(forKey: Keys.pushNotifications)
        self.isEmailEnabled = defaults.bool(forKey: Keys.emailNotifications)

        if let themeRaw = defaults.string(forKey: Keys.theme),
           let theme = Theme(rawValue: themeRaw) {
            self.selectedTheme = theme
        } else {
            self.selectedTheme = .system
        }
    }
}

// MARK: - Keys

private extension SettingsViewModel {
    enum Keys {
        static let darkMode = "settings.darkMode"
        static let theme = "settings.theme"
        static let pushNotifications = "settings.pushNotifications"
        static let emailNotifications = "settings.emailNotifications"
    }
}

// MARK: - Theme

enum Theme: String, CaseIterable, Identifiable {
    case system
    case light
    case dark

    var id: String { rawValue }

    var displayName: String {
        switch self {
        case .system: return "System"
        case .light: return "Light"
        case .dark: return "Dark"
        }
    }

    var colorScheme: ColorScheme? {
        switch self {
        case .system: return nil
        case .light: return .light
        case .dark: return .dark
        }
    }
}

import SwiftUI

// MARK: - Loading

extension View {
    /// Adds a loading overlay to the view.
    @ViewBuilder
    func loading(_ isLoading: Bool) -> some View {
        overlay {
            if isLoading {
                ProgressView()
                    .frame(maxWidth: .infinity, maxHeight: .infinity)
                    .background(.ultraThinMaterial)
            }
        }
    }
}

// MARK: - Error Handling

extension View {
    /// Shows an error alert when errorMessage is not nil.
    func errorAlert(
        _ errorMessage: Binding<String?>,
        title: String = "Error"
    ) -> some View {
        alert(title, isPresented: .constant(errorMessage.wrappedValue != nil)) {
            Button("OK") {
                errorMessage.wrappedValue = nil
            }
        } message: {
            Text(errorMessage.wrappedValue ?? "")
        }
    }
}

// MARK: - Conditional Modifier

extension View {
    /// Applies the given transform if the condition is true.
    @ViewBuilder
    func `if`<Content: View>(
        _ condition: Bool,
        transform: (Self) -> Content
    ) -> some View {
        if condition {
            transform(self)
        } else {
            self
        }
    }
}

// MARK: - Hide Keyboard

extension View {
    /// Hides the keyboard when tapping outside of text fields.
    func hideKeyboardOnTap() -> some View {
        onTapGesture {
            UIApplication.shared.sendAction(
                #selector(UIResponder.resignFirstResponder),
                to: nil,
                from: nil,
                for: nil
            )
        }
    }
}

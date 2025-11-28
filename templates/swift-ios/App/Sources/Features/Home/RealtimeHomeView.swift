import SwiftUI

/// Home view with Supabase Realtime support.
///
/// Shows a connection indicator and automatically syncs data
/// across all connected clients.
struct RealtimeHomeView: View {
    @State private var viewModel = RealtimeHomeViewModel()

    var body: some View {
        NavigationStack {
            VStack(spacing: 0) {
                connectionStatusBar
                itemList
            }
            .navigationTitle("Items")
            .toolbar {
                ToolbarItem(placement: .topBarLeading) {
                    refreshButton
                }
                ToolbarItem(placement: .topBarTrailing) {
                    addButton
                }
            }
            .task {
                await viewModel.startRealtime()
            }
            .onDisappear {
                Task {
                    await viewModel.stopRealtime()
                }
            }
            .alert("Error", isPresented: .constant(viewModel.errorMessage != nil)) {
                Button("OK") {
                    viewModel.errorMessage = nil
                }
            } message: {
                Text(viewModel.errorMessage ?? "")
            }
        }
    }

    // MARK: - Connection Status Bar

    private var connectionStatusBar: some View {
        HStack {
            Circle()
                .fill(viewModel.isConnected ? Color.green : Color.red)
                .frame(width: 8, height: 8)

            Text(viewModel.connectionStatusText)
                .font(.caption)
                .foregroundStyle(.secondary)

            Spacer()

            if !viewModel.isConnected && SupabaseService.shared.isConfigured {
                Button("Reconnect") {
                    Task {
                        await viewModel.reconnect()
                    }
                }
                .font(.caption)
            }
        }
        .padding(.horizontal)
        .padding(.vertical, 8)
        .background(Color(.systemGray6))
    }

    // MARK: - Item List

    private var itemList: some View {
        Group {
            if viewModel.isLoading && viewModel.items.isEmpty {
                ProgressView("Loading...")
                    .frame(maxWidth: .infinity, maxHeight: .infinity)
            } else if viewModel.items.isEmpty {
                ContentUnavailableView(
                    "No Items",
                    systemImage: "tray",
                    description: Text("Tap + to add your first item")
                )
            } else {
                List {
                    ForEach(viewModel.items) { item in
                        ItemRow(item: item)
                    }
                    .onDelete(perform: viewModel.deleteItems)
                }
                .refreshable {
                    await viewModel.loadItems()
                }
            }
        }
    }

    // MARK: - Toolbar Items

    private var refreshButton: some View {
        Button {
            Task {
                await viewModel.loadItems()
            }
        } label: {
            Image(systemName: "arrow.clockwise")
        }
        .disabled(viewModel.isLoading)
    }

    private var addButton: some View {
        Button {
            viewModel.addItem()
        } label: {
            Image(systemName: "plus")
        }
    }
}

// MARK: - Item Row

private struct ItemRow: View {
    let item: Item

    var body: some View {
        VStack(alignment: .leading, spacing: 4) {
            Text(item.title)
                .font(.headline)

            Text(item.subtitle)
                .font(.subheadline)
                .foregroundStyle(.secondary)

            Text(item.createdAt.formatted(date: .abbreviated, time: .shortened))
                .font(.caption2)
                .foregroundStyle(.tertiary)
        }
        .padding(.vertical, 4)
    }
}

// MARK: - Preview

#Preview {
    RealtimeHomeView()
}

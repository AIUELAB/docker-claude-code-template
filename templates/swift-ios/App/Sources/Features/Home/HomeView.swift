import SwiftUI

struct HomeView: View {
    @State private var viewModel = HomeViewModel()

    var body: some View {
        NavigationStack {
            contentView
                .navigationTitle("Home")
                .toolbar { toolbarContent }
        }
        .task {
            await viewModel.loadItems()
        }
        .refreshable {
            await viewModel.loadItems()
        }
    }

    @ViewBuilder
    private var contentView: some View {
        if viewModel.isLoading && viewModel.items.isEmpty {
            ProgressView("Loading...")
        } else if viewModel.items.isEmpty {
            ContentUnavailableView(
                "No Items",
                systemImage: "tray",
                description: Text("Add your first item to get started.")
            )
        } else {
            itemListView
        }
    }

    private var itemListView: some View {
        List {
            ForEach(viewModel.items) { item in
                ItemRow(item: item)
            }
            .onDelete { indexSet in
                viewModel.deleteItems(at: indexSet)
            }
        }
        .listStyle(.insetGrouped)
    }

    @ToolbarContentBuilder
    private var toolbarContent: some ToolbarContent {
        ToolbarItem(placement: .primaryAction) {
            Button {
                viewModel.addItem()
            } label: {
                Image(systemName: "plus")
            }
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
        }
        .padding(.vertical, 4)
    }
}

#Preview {
    HomeView()
}

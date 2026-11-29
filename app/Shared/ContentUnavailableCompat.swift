import SwiftUI

/// Stand-in for `ContentUnavailableCompat`, which is iOS 17. The empty states this app draws
/// are all the same few pieces (an icon, a title, sometimes a line of explanation and a
/// button), so the plain stack below is what the system shows on 16.4.
struct ContentUnavailableCompat<Label: View, Description: View, Actions: View>: View {
    private let label: Label
    private let description: Description
    private let actions: Actions

    init(@ViewBuilder label: () -> Label,
         @ViewBuilder description: () -> Description = { EmptyView() },
         @ViewBuilder actions: () -> Actions = { EmptyView() }) {
        self.label = label()
        self.description = description()
        self.actions = actions()
    }

    init(_ title: String, systemImage: String) where Label == SwiftUI.Label<Text, Image>,
                                                   Description == EmptyView, Actions == EmptyView {
        self.init(label: { SwiftUI.Label(title, systemImage: systemImage) })
    }

    init(_ title: String, systemImage: String, description: Text) where Label == SwiftUI.Label<Text, Image>,
                                                                          Description == Text, Actions == EmptyView {
        self.init(label: { SwiftUI.Label(title, systemImage: systemImage) }, description: { description })
    }

    var body: some View {
        VStack(spacing: 12) {
            label
                .font(.title2)
                .foregroundStyle(.secondary)
            description
                .font(.subheadline)
                .foregroundStyle(.secondary)
                .multilineTextAlignment(.center)
            actions
                .padding(.top, 4)
        }
        .padding(24)
        .frame(maxWidth: .infinity, maxHeight: .infinity)
    }
}

extension ContentUnavailableCompat where Label == SwiftUI.Label<Text, Image>,
                                         Description == Text, Actions == EmptyView {
    /// The system's "no results for …" screen (`ContentUnavailableCompat.search(text:)`).
    static func search(text: String) -> Self {
        Self(label: { SwiftUI.Label("No Results", systemImage: "magnifyingglass") },
             description: { Text("No results for \"\(text)\"") })
    }
}

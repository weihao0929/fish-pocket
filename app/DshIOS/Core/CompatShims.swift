import SwiftUI
import WebKit

// iOS 17 APIs this app leans on, spelled so they also run on 16.4.

extension View {
    /// `.scrollClipDisabled()` is iOS 17. Before it, content a horizontal scroller
    /// runs past its frame is simply clipped — the older look, not a broken one.
    @ViewBuilder
    func scrollClipDisabledCompat() -> some View {
        if #available(iOS 17.0, *) {
            self.scrollClipDisabled()
        } else {
            self
        }
    }
}

/// `WKWebsiteDataStore(forIdentifier:)` gives each Mini App a store of its own, so a
/// site signed in to in one does not reach another. It is iOS 17: on 16.4 the apps
/// share the default store, which keeps logins working but not separated.
enum MiniAppDataStores {
    static func make(_ id: UUID) -> WKWebsiteDataStore {
        if #available(iOS 17.0, *) {
            return WKWebsiteDataStore(forIdentifier: id)
        }
        return .default()
    }

    /// Nothing is kept per app before iOS 17, so there is nothing to drop.
    static func remove(_ id: UUID) async {
        if #available(iOS 17.0, *) {
            try? await WKWebsiteDataStore.remove(forIdentifier: id)
        }
    }
}

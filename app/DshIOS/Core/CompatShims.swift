import AVFAudio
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

extension View {
    /// `.defaultScrollAnchor(.bottom)` is iOS 17. Before it a log opens at the top and the
    /// reader scrolls down; the content is all there, it just does not start at the end.
    @ViewBuilder
    func defaultScrollAnchorCompat(_ anchor: UnitPoint) -> some View {
        if #available(iOS 17.0, *) {
            self.defaultScrollAnchor(anchor)
        } else {
            self
        }
    }

    /// `.symbolEffect(.variableColor...)` is iOS 17. Before it the speaker glyph stays still;
    /// it dims while the reading is paused, which is the part that carries meaning.
    @ViewBuilder
    func variableColorEffect(isActive: Bool) -> some View {
        if #available(iOS 17.0, *) {
            self.symbolEffect(.variableColor.iterative, isActive: isActive)
        } else {
            self.opacity(isActive ? 1 : 0.45)
        }
    }
}

extension Path {
    /// `Path.union` is iOS 17. These glyphs join shapes that barely overlap, and they are
    /// filled with the nonzero rule, so appending the subpath draws the same outline.
    func joined(_ other: Path) -> Path {
        var copy = self
        copy.addPath(other)
        return copy
    }
}

extension View {
    /// `.contentTransition(.symbolEffect(.replace))` is iOS 17. Before it the glyph simply swaps.
    @ViewBuilder
    func symbolReplaceTransition() -> some View {
        if #available(iOS 17.0, *) {
            self.contentTransition(.symbolEffect(.replace))
        } else {
            self
        }
    }

    /// `.searchable(text:isPresented:...)` is iOS 17. Before it the field can only be pulled
    /// down by hand, not opened from code (⌘F): the bar is in the drawer either way.
    @ViewBuilder
    func searchableCompat(text: Binding<String>,
                          isPresented: Binding<Bool>,
                          placement: SearchFieldPlacement = .automatic,
                          prompt: LocalizedStringKey) -> some View {
        if #available(iOS 17.0, *) {
            self.searchable(text: text, isPresented: isPresented, placement: placement, prompt: prompt)
        } else {
            self.searchable(text: text, placement: placement, prompt: prompt)
        }
    }
}

/// `AVAudioApplication` is iOS 17; the session has answered the same question since iOS 8.
enum MicrophonePermission {
    static var isGranted: Bool {
        if #available(iOS 17.0, *) {
            return AVAudioApplication.shared.recordPermission == .granted
        }
        return AVAudioSession.sharedInstance().recordPermission == .granted
    }
}

extension View {
    /// `.symbolEffect(.bounce, value:)` is iOS 17. Before it the glyph just sits there.
    @ViewBuilder
    func bounceEffectCompat<V: Equatable>(value: V) -> some View {
        if #available(iOS 17.0, *) {
            self.symbolEffect(.bounce, value: value)
        } else {
            self
        }
    }
}

extension MicrophonePermission {
    enum RecordState { case granted, denied, undecided }

    static var state: RecordState {
        if #available(iOS 17.0, *) {
            switch AVAudioApplication.shared.recordPermission {
            case .granted: return .granted
            case .denied: return .denied
            default: return .undecided
            }
        }
        switch AVAudioSession.sharedInstance().recordPermission {
        case .granted: return .granted
        case .denied: return .denied
        default: return .undecided
        }
    }

    static func request() async -> Bool {
        if #available(iOS 17.0, *) {
            return await AVAudioApplication.requestRecordPermission()
        }
        return await withCheckedContinuation { continuation in
            AVAudioSession.sharedInstance().requestRecordPermission { continuation.resume(returning: $0) }
        }
    }
}

extension View {
    /// `.containerRelativeFrame(.vertical)` is iOS 17. Before it the mark simply takes no room,
    /// which leaves the rows at their own height in the scroll view either way.
    @ViewBuilder
    func containerRelativeFrameVerticalCompat() -> some View {
        if #available(iOS 17.0, *) {
            self.containerRelativeFrame(.vertical)
        } else {
            self
        }
    }

    /// `.scrollIndicatorsFlash(onAppear:)` is iOS 17. Before it the bar simply does not flash.
    @ViewBuilder
    func scrollIndicatorsFlashCompat(onAppear: Bool) -> some View {
        if #available(iOS 17.0, *) {
            self.scrollIndicatorsFlash(onAppear: onAppear)
        } else {
            self
        }
    }
}

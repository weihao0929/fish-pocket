import SwiftUI

/// `@EnvironmentObject` traps when nothing was injected, but these views are
/// shown both inside and outside a window that hands one down. They read the
/// object through a key that may simply be empty.
///
/// (Replaces `@Environment(T.self) var x: T?`, which iOS 17 offers and
/// ObservableObject cannot express.)
struct OptionalObjectKey<Object: ObservableObject>: EnvironmentKey {
    static var defaultValue: Object? { nil }
}

extension EnvironmentValues {
    /// The app model, where the window in front injected one.
    var optionalApp: AppModel? {
        get { self[OptionalObjectKey<AppModel>.self] }
        set { self[OptionalObjectKey<AppModel>.self] = newValue }
    }

    /// The window's bottom docks, where the page in front is in a window that has them.
    var optionalDocks: BottomDocks? {
        get { self[OptionalObjectKey<BottomDocks>.self] }
        set { self[OptionalObjectKey<BottomDocks>.self] = newValue }
    }
}

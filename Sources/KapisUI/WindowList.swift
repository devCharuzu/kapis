import AppKit
import KapisCore
import WindowGlance

/// Reads the system's public list of windows. It needs no special permission,
/// as kapis never asks for window titles or contents.
///
/// All knowledge of how macOS reports windows stays in this file.
@MainActor
enum WindowList {
    /// Every window on screen, front to back.
    static func read() -> [WindowInfo] {
        let options: CGWindowListOption = [.optionOnScreenOnly, .excludeDesktopElements]
        guard let list = CGWindowListCopyWindowInfo(options, kCGNullWindowID) as? [NSDictionary] else { return [] }
        return list.compactMap { entry in
            guard let id = entry[kCGWindowNumber] as? NSNumber,
                  let owner = entry[kCGWindowOwnerPID] as? NSNumber,
                  let layer = entry[kCGWindowLayer] as? NSNumber,
                  let box = entry[kCGWindowBounds] as? NSDictionary,
                  let bounds = CGRect(dictionaryRepresentation: box) else { return nil }
            return WindowInfo(
                id: id.uint32Value, processID: owner.int32Value, layer: layer.intValue,
                alpha: (entry[kCGWindowAlpha] as? NSNumber)?.doubleValue ?? 1, bounds: bounds)
        }
    }

    /// Just enough to tell whether anything has changed: which windows are on screen, in order,
    /// and the place and visibility of a few of them. This costs far less than `read()`.
    struct Glance: Equatable {
        let order: [UInt32]
        let places: [CGRect]
        /// Windows fade in and out, as when leaving full screen, without moving at all.
        let areVisible: [Bool]
    }

    static func glance(at watched: [UInt32]) -> Glance {
        var order = [UInt32](repeating: 0, count: 512)
        let count = WindowGlanceOrder(&order, order.count)
        var places = [WindowGlancePlace](repeating: .init(bounds: .null, alpha: 0), count: watched.count)
        WindowGlancePlaces(watched, watched.count, &places)
        return Glance(order: Array(order.prefix(count)), places: places.map(\.bounds),
                      areVisible: places.map { $0.alpha > WindowPicker.minimumAlpha })
    }

    /// The program's own name, which is the same in every language.
    static func processName(_ id: Int32) -> String? {
        var name = [CChar](repeating: 0, count: 256)
        return proc_name(id, &name, UInt32(name.count)) > 0 ? String(cString: name) : nil
    }

    /// Displays in the window list's coordinates: y goes down from the top of the main screen.
    static var screens: [CGRect] { NSScreen.screens.map { flip($0.frame) } }

    /// Converts between AppKit's coordinates (y goes up) and the window list's. The same sum works both ways.
    static func flip(_ rect: CGRect) -> CGRect {
        let mainHeight = NSScreen.screens.first?.frame.height ?? 0
        return CGRect(x: rect.minX, y: mainHeight - rect.maxY, width: rect.width, height: rect.height)
    }
}

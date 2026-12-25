import AppKit
import KapisCore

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

    /// Displays in the window list's coordinates: y goes down from the top of the main screen.
    static var screens: [CGRect] { NSScreen.screens.map { flip($0.frame) } }

    /// Converts between AppKit's coordinates (y goes up) and the window list's. The same sum works both ways.
    static func flip(_ rect: CGRect) -> CGRect {
        let mainHeight = NSScreen.screens.first?.frame.height ?? 0
        return CGRect(x: rect.minX, y: mainHeight - rect.maxY, width: rect.width, height: rect.height)
    }
}

import Foundation
#if canImport(CoreGraphics)
import CoreGraphics
#endif

/// One entry from the system's list of windows. Bounds use the system's own
/// coordinates: (0, 0) is the main screen's top left corner and y goes down.
public struct WindowInfo: Equatable, Sendable {
    public let id: UInt32
    public let processID: Int32
    public let layer: Int
    public let alpha: Double
    public let bounds: CGRect

    public init(id: UInt32, processID: Int32, layer: Int, alpha: Double, bounds: CGRect) {
        self.id = id
        self.processID = processID
        self.layer = layer
        self.alpha = alpha
        self.bounds = bounds
    }
}

public struct TargetWindow: Equatable, Sendable {
    public let id: UInt32
    public let bounds: CGRect
    public init(id: UInt32, bounds: CGRect) {
        self.id = id
        self.bounds = bounds
    }
}

public enum WindowPicker {
    /// Anything fainter counts as hidden.
    public static let minimumAlpha = 0.05

    /// Chooses the window to frame, or nil when no window should have one.
    /// - Parameters:
    ///   - windows: every window on screen, front to back.
    ///   - screens: every display, in the same coordinates as the windows.
    public static func target(in windows: [WindowInfo], activeProcess: Int32, screens: [CGRect]) -> TargetWindow? {
        // Layer 0 leaves out menus, tooltips, palettes and picture-in-picture video.
        let candidates = windows.filter {
            $0.processID == activeProcess && $0.layer == 0 && $0.alpha > minimumAlpha
                && $0.bounds.width >= FrameLayout.minimumWindow.width
                && $0.bounds.height >= FrameLayout.minimumWindow.height
        }
        func fillsScreen(_ window: WindowInfo) -> Bool { screens.contains { fills(window.bounds, screen: $0) } }
        // After full screen, an app can keep an empty window the size of the screen in front. Look past it.
        guard let front = candidates.firstIndex(where: { !fillsScreen($0) }) else { return nil }
        var chosen = candidates[front]
        // A sheet is its own window, centred in front of its parent. Frame the parent.
        for behind in candidates[(front + 1)...] where isSheet(chosen.bounds, of: behind.bounds) {
            chosen = behind
        }
        guard !fillsScreen(chosen) else { return nil }
        return TargetWindow(id: chosen.id, bounds: chosen.bounds)
    }

    /// While Mission Control is open, a system process covers each screen with an extra window on one of these layers.
    /// Up to macOS 26 it is the Dock, on layer 18. On macOS 27 it is WindowManager, on layer 19.
    static let missionControlLayers = 18...19
    public static let missionControlProcesses: Set<String> = ["Dock", "WindowManager"]

    /// Windows shrink and move about in Mission Control, so no frame could stay with them.
    /// - Parameter processName: looks up a process. Called only when a window looks right, as it takes a moment.
    public static func isMissionControlOpen(
        in windows: [WindowInfo], screens: [CGRect], processName: (Int32) -> String?
    ) -> Bool {
        windows.contains { window in
            missionControlLayers.contains(window.layer) && window.alpha > minimumAlpha
                && screens.contains { window.bounds.insetBy(dx: -1, dy: -1).contains($0) }
                && processName(window.processID).map(missionControlProcesses.contains) == true
        }
    }

    /// True when a frame is in front of its window, with at most the window's own sheets in between.
    /// macOS always puts a frame above a sheet, and the sheet shows through its clear middle.
    public static func isInPlace(frame: UInt32, over target: TargetWindow, in windows: [WindowInfo]) -> Bool {
        let normal = windows.filter { $0.layer == 0 }
        guard let ours = normal.firstIndex(where: { $0.id == frame }),
              let theirs = normal.firstIndex(where: { $0.id == target.id }), ours < theirs else { return false }
        return normal[(ours + 1)..<theirs].allSatisfy { $0.processID == normal[theirs].processID }
    }

    private static func isSheet(_ sheet: CGRect, of parent: CGRect) -> Bool {
        abs(sheet.midX - parent.midX) <= 1.5
            && sheet.width < parent.width && sheet.height < parent.height
            && parent.insetBy(dx: -1, dy: -1).contains(sheet)
    }

    /// True for full screen and split view, and for a window with no room for a frame around it.
    private static func fills(_ window: CGRect, screen: CGRect) -> Bool {
        guard window.intersects(screen), window.maxY >= screen.maxY - 1 else { return false }
        let fullHeight = window.minY <= screen.minY + 1
        let fullWidth = window.minX <= screen.minX + 1 && window.maxX >= screen.maxX - 1
        // The menu bar, or a camera notch, can take up to 44 points above a window with nothing else around it.
        return fullHeight || (fullWidth && window.minY <= screen.minY + 44)
    }
}

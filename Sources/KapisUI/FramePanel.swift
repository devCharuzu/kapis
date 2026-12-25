import AppKit
import KapisCore

/// A clear window that draws the frame. It ignores the mouse and never becomes active.
@MainActor
final class FramePanel: NSPanel {
    private struct Look: Equatable {
        let pack: FramePack
        let dark: Bool
        let size: CGSize
        let scale: CGFloat
        let pixelsPerPoint: CGFloat
    }

    private static let cornerRadius =
        WindowCorners.radius(macOS: ProcessInfo.processInfo.operatingSystemVersion.majorVersion)
    private static let fadeTime = 0.18

    private let art = FrameLayers()
    private var look: Look?
    private var layout: FrameLayout?

    init() {
        super.init(contentRect: CGRect(x: 0, y: 0, width: 10, height: 10),
                   styleMask: [.borderless, .nonactivatingPanel], backing: .buffered, defer: false)
        isOpaque = false
        backgroundColor = .clear
        hasShadow = false
        ignoresMouseEvents = true
        hidesOnDeactivate = false
        isReleasedWhenClosed = false
        animationBehavior = .none
        level = .normal
        // Transient windows are put away by Mission Control. The rest keeps us out of full screen and ⌘`.
        collectionBehavior = [.moveToActiveSpace, .transient, .ignoresCycle, .fullScreenNone]
        setAccessibilityElement(false)

        let view = NSView()
        view.layer = art.root
        view.wantsLayer = true
        contentView = view
    }

    override var canBecomeKey: Bool { false }
    override var canBecomeMain: Bool { false }
    /// macOS would push the panel below the menu bar, and off the window it belongs to.
    override func constrainFrameRect(_ frameRect: NSRect, to screen: NSScreen?) -> NSRect { frameRect }

    var hidesFromScreenshots = false {
        didSet { if hidesFromScreenshots != oldValue { sharingType = hidesFromScreenshots ? .none : .readOnly } }
    }

    /// Draw again next time, even if nothing seems to have changed.
    func forgetLayout() { look = nil }

    func show(_ pack: FramePack, around target: TargetWindow, scale: CGFloat, dark: Bool,
              windows: [WindowInfo], fades: Bool) {
        CATransaction.begin()
        CATransaction.setDisableActions(true)

        let place = WindowList.flip(target.bounds)
        let screen = NSScreen.screens.max { a, b in
            a.frame.intersection(place).area < b.frame.intersection(place).area
        }
        let look = Look(pack: pack, dark: dark, size: target.bounds.size, scale: scale,
                        pixelsPerPoint: screen?.backingScaleFactor ?? 2)
        if look != self.look || layout == nil {
            let layout = FrameLayout(pack: pack, dark: dark, windowSize: look.size, cornerRadius: Self.cornerRadius,
                                     scale: scale, pixelsPerPoint: look.pixelsPerPoint)
            art.draw(layout, style: pack.style, pixelsPerPoint: look.pixelsPerPoint)
            self.look = look
            self.layout = layout
        }
        if let layout {
            let wanted = CGRect(x: place.minX - layout.left, y: place.minY - layout.bottom,
                                width: layout.size.width, height: layout.size.height)
            if frame != wanted { setFrame(wanted, display: false) }
        }
        CATransaction.commit()

        if !isVisible || !isOnActiveSpace {
            if isVisible { orderOut(nil) }
            order(.above, relativeTo: Int(target.id))
        } else if !isDirectlyAbove(target, in: windows) {
            order(.above, relativeTo: Int(target.id))
        }
        setOpacity(1, fades: fades)
    }

    func hide(fades: Bool) {
        guard isVisible else { return }
        if fades {
            // Stay open while clear, as the end of the drag needs us again.
            setOpacity(0, fades: true)
        } else {
            setOpacity(0, fades: false)
            orderOut(nil)
        }
    }

    /// True when no other normal window sits between the frame and its window.
    private func isDirectlyAbove(_ target: TargetWindow, in windows: [WindowInfo]) -> Bool {
        let normal = windows.filter { $0.layer == 0 }
        guard let ours = normal.firstIndex(where: { Int($0.id) == windowNumber }),
              let theirs = normal.firstIndex(where: { $0.id == target.id }) else { return false }
        return ours == theirs - 1
    }

    private func setOpacity(_ opacity: Float, fades: Bool) {
        let layer = art.root
        guard layer.opacity != opacity else { return }
        let start = layer.presentation()?.opacity ?? layer.opacity
        CATransaction.begin()
        CATransaction.setDisableActions(true)
        layer.removeAnimation(forKey: "fade")
        layer.opacity = opacity
        if fades, !NSWorkspace.shared.accessibilityDisplayShouldReduceMotion {
            let fade = CABasicAnimation(keyPath: "opacity")
            fade.fromValue = start
            fade.toValue = opacity
            fade.duration = Self.fadeTime
            layer.add(fade, forKey: "fade")
        }
        CATransaction.commit()
    }
}

private extension CGRect {
    var area: CGFloat { isNull ? 0 : width * height }
}

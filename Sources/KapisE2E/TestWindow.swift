import AppKit

/// A window in its own process, so that kapis sees it as any other app.
@MainActor
enum TestWindow {
    private static var window: NSWindow!
    private static var sheet: NSWindow?
    private static var second: NSWindow?

    static func run() {
        let app = NSApplication.shared
        app.setActivationPolicy(.regular)
        window = make(CGRect(x: 300, y: 260, width: 640, height: 420), .white)
        window.collectionBehavior = [.fullScreenPrimary]
        window.contentView = ClickView()
        window.makeKeyAndOrderFront(nil)
        app.activate(ignoringOtherApps: true)
        FileHandle.standardInput.readabilityHandler = { handle in
            let data = handle.availableData
            guard !data.isEmpty else { exit(0) }
            for line in String(decoding: data, as: UTF8.self).split(separator: "\n") {
                DispatchQueue.main.async { MainActor.assumeIsolated { perform(line.split(separator: " ").map(String.init)) } }
            }
        }
        app.run()
    }

    private static func make(_ frame: CGRect, _ color: NSColor) -> NSWindow {
        let window = NSWindow(contentRect: frame, styleMask: [.titled, .closable, .resizable, .miniaturizable],
                              backing: .buffered, defer: false)
        window.isReleasedWhenClosed = false
        window.backgroundColor = color
        window.minSize = NSSize(width: 60, height: 40)
        window.animationBehavior = .none
        return window
    }

    private static func perform(_ words: [String]) {
        switch words[0] {
        case "place":
            let n = words.dropFirst().compactMap(Double.init)
            window.setFrame(CGRect(x: n[0], y: n[1], width: n[2], height: n[3]), display: true)
        case "activate":
            NSApp.activate(ignoringOtherApps: true)
            window.makeKeyAndOrderFront(nil)
        case "fullscreen":
            window.toggleFullScreen(nil)
        case "sheet":
            sheet = make(CGRect(x: 0, y: 0, width: 300, height: 200), .lightGray)
            window.beginSheet(sheet!)
        case "endsheet":
            sheet.map(window.endSheet)
        case "second":
            second = make(CGRect(x: 420, y: 200, width: 500, height: 360), .systemTeal)
            second?.makeKeyAndOrderFront(nil)
        case "closesecond":
            second?.close()
            window.makeKeyAndOrderFront(nil)
        case "hide":
            window.orderOut(nil)
        default:
            break
        }
    }

    private final class ClickView: NSView {
        override func acceptsFirstMouse(for event: NSEvent?) -> Bool { true }
        override func mouseDown(with event: NSEvent) {
            print("click")
            fflush(stdout)
        }
    }
}

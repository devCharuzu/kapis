import AppKit
import SwiftUI

/// Colours and drawings from the kapis brand board.
enum Brand {
    static let lagoon = Color(red: 0x12 / 255, green: 0x40 / 255, blue: 0x3E / 255)
    /// The board's lighter lagoon, used for controls.
    static let tide = Color(red: 0x0F / 255, green: 0x5A / 255, blue: 0x56 / 255)
    static let seaMist = Color(red: 0xDD / 255, green: 0xEF / 255, blue: 0xE9 / 255)
    /// Marks the one that is in use now, like the glowing pane in the icon.
    static let lamp = Color(red: 0xFF / 255, green: 0xC2 / 255, blue: 0x4B / 255)

    static let website = URL(string: "https://github.com/devCharuzu/kapis")!
    static let frameGuide = URL(string: "https://github.com/devCharuzu/kapis/blob/main/docs/make-your-own-frame.md")!

    static var version: String {
        Bundle.main.object(forInfoDictionaryKey: "CFBundleShortVersionString") as? String ?? "dev"
    }

    /// The four-pane window. The pane is lit only while frames are on.
    static func menuBarIcon(isOn: Bool) -> NSImage {
        let image = NSImage(size: NSSize(width: 18, height: 18), flipped: true) { bounds in
            let scale = bounds.width / 24
            let transform = NSAffineTransform()
            transform.scale(by: scale)
            transform.concat()
            NSColor.black.set()
            let window = NSBezierPath(roundedRect: NSRect(x: 3, y: 3, width: 18, height: 18), xRadius: 5, yRadius: 5)
            window.move(to: NSPoint(x: 12, y: 3))
            window.line(to: NSPoint(x: 12, y: 21))
            window.move(to: NSPoint(x: 3, y: 12))
            window.line(to: NSPoint(x: 21, y: 12))
            window.lineWidth = 2
            window.stroke()
            if isOn {
                NSGraphicsContext.current?.saveGraphicsState()
                NSBezierPath(rect: NSRect(x: 12, y: 12, width: 9, height: 9)).addClip()
                NSBezierPath(roundedRect: NSRect(x: 3, y: 3, width: 18, height: 18), xRadius: 5, yRadius: 5).fill()
                NSGraphicsContext.current?.restoreGraphicsState()
            }
            return true
        }
        image.isTemplate = true
        image.accessibilityDescription = isOn ? "kapis, on" : "kapis, off"
        return image
    }

    /// The wordmark takes the colour of the text around it, so it works in light and dark mode.
    static let wordmark: NSImage? = {
        guard let image = Bundle.main.image(forResource: "wordmark") else { return nil }
        image.size = NSSize(width: 24 * image.size.width / image.size.height, height: 24)
        image.isTemplate = true
        return image
    }()
}

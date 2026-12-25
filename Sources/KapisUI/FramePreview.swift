import AppKit
import KapisCore
import SwiftUI

/// Draws a frame around a small pretend window. It uses the same layout as the real frame.
@MainActor
enum FramePreview {
    static func image(of pack: FramePack, dark: Bool, size: CGSize, zoom: CGFloat = 0.36) -> NSImage {
        // Reach is measured first, so that every preview is the same size, whatever the frame's thickness.
        let probe = layout(pack, dark, CGSize(width: 300, height: 200))
        let window = CGSize(
            width: max((size.width / zoom - probe.left - probe.right).rounded(.down), FrameLayout.minimumWindow.width),
            height: max((size.height / zoom - probe.top - probe.bottom).rounded(.down), FrameLayout.minimumWindow.height))
        let final = layout(pack, dark, window)
        return NSImage(size: size, flipped: false) { bounds in
            guard let context = NSGraphicsContext.current?.cgContext else { return false }
            let fit = min(bounds.width / final.size.width, bounds.height / final.size.height)
            context.translateBy(x: (bounds.width - final.size.width * fit) / 2, y: (bounds.height - final.size.height * fit) / 2)
            context.scaleBy(x: fit, y: fit)
            context.interpolationQuality = .high
            drawWindow(in: context, layout: final, dark: dark)
            draw(final, in: context)
            return true
        }
    }

    private static func layout(_ pack: FramePack, _ dark: Bool, _ window: CGSize) -> FrameLayout {
        FrameLayout(pack: pack, dark: dark, windowSize: window, cornerRadius: 20, pixelsPerPoint: 2)
    }

    static func draw(_ layout: FrameLayout, in context: CGContext) {
        let height = layout.size.height
        func flip(_ rect: CGRect) -> CGRect {
            CGRect(x: rect.minX, y: height - rect.maxY, width: rect.width, height: rect.height)
        }
        let store = PictureStore.shared
        let window = flip(layout.window)

        context.saveGState()
        context.addRect(CGRect(origin: .zero, size: layout.size))
        context.addPath(CGPath(roundedRect: window, cornerWidth: layout.cornerRadius, cornerHeight: layout.cornerRadius, transform: nil))
        context.clip(using: .evenOdd)
        for corner in layout.corners {
            if let picture = store.picture(for: corner.image) { context.draw(picture, in: flip(corner.rect)) }
        }
        context.restoreGState()
        for side in FrameSide.allCases {
            for piece in layout.edges[side] ?? [] {
                let picture = piece.fillsJoin ? store.joinStrip(for: piece.image, side: side) : store.picture(for: piece.image)
                if let picture { context.draw(picture, in: flip(piece.rect)) }
            }
        }
        if let lining = layout.lining {
            for piece in LiningPaths(window: window, radius: layout.cornerRadius, width: lining.width).pieces {
                context.addPath(piece.path)
                context.setStrokeColor(lining.color.cgColor)
                context.setLineWidth(lining.width)
                context.strokePath()
                guard let stitch = lining.stitch else { continue }
                context.saveGState()
                context.addPath(piece.path)
                context.setStrokeColor(stitch.cgColor)
                context.setLineWidth(1.5)
                context.setLineDash(phase: 0, lengths: piece.stitches.map { CGFloat($0.doubleValue) })
                context.strokePath()
                context.restoreGState()
            }
        }
        for overlay in layout.overlays {
            if let picture = store.picture(for: overlay.image) { context.draw(picture, in: flip(overlay.rect)) }
        }
    }

    private static func drawWindow(in context: CGContext, layout: FrameLayout, dark: Bool) {
        let box = CGRect(x: layout.window.minX, y: layout.size.height - layout.window.maxY,
                         width: layout.window.width, height: layout.window.height)
        context.saveGState()
        context.addPath(CGPath(roundedRect: box, cornerWidth: layout.cornerRadius, cornerHeight: layout.cornerRadius, transform: nil))
        context.clip()
        context.setFillColor(gray: dark ? 0.16 : 1, alpha: 1)
        context.fill(box)
        context.setFillColor(gray: dark ? 0.24 : 0.93, alpha: 1)
        context.fill(CGRect(x: box.minX, y: box.maxY - 40, width: box.width, height: 40))
        context.setFillColor(gray: dark ? 0.45 : 0.75, alpha: 1)
        for index in 0..<3 {
            context.fillEllipse(in: CGRect(x: box.minX + 20 + CGFloat(index) * 20, y: box.maxY - 26, width: 12, height: 12))
        }
        context.restoreGState()
    }
}

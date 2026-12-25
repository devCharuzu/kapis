import AppKit
import KapisCore
import SwiftUI

/// Draws a frame around a small pretend window. It uses the same layout as the real frame.
@MainActor
enum FramePreview {
    private struct Key: Hashable {
        let id: String
        let dark: Bool
        let width, height: CGFloat
    }
    private static var finished: [Key: NSImage] = [:]

    /// Frames were added, removed or edited.
    static func forget() { finished = [:] }

    static func image(of pack: FramePack, dark: Bool, size: CGSize, zoom: CGFloat = 0.28) -> NSImage {
        let key = Key(id: pack.id, dark: dark, width: size.width, height: size.height)
        if let known = finished[key] { return known }

        // The window's size makes up for the frame's thickness, so that every preview comes out the same size.
        let probe = layout(pack, dark, CGSize(width: 300, height: 200))
        let window = CGSize(
            width: max((size.width / zoom - probe.left - probe.right).rounded(.down), FrameLayout.minimumWindow.width),
            height: max((size.height / zoom - probe.top - probe.bottom).rounded(.down), FrameLayout.minimumWindow.height))
        let final = layout(pack, dark, window)

        // Draw at full size, then shrink once. Shrinking tile by tile would leave faint lines between them.
        let canvas = bitmap(final.size)
        drawWindow(in: canvas, layout: final, dark: dark)
        // Previews use their own pictures, so that looking through the menu does not keep every frame in memory.
        draw(final, in: canvas, store: PictureStore())
        let small = bitmap(size)
        let fit = min(size.width / final.size.width, size.height / final.size.height)
        let shown = CGSize(width: final.size.width * fit, height: final.size.height * fit)
        small.interpolationQuality = .high
        if let picture = canvas.makeImage() {
            small.draw(picture, in: CGRect(x: (size.width - shown.width) / 2, y: (size.height - shown.height) / 2,
                                           width: shown.width, height: shown.height))
        }
        let image = NSImage(size: size)
        if let picture = small.makeImage() {
            // Two pixels for each point, whatever screen kapis started on.
            let sharp = NSBitmapImageRep(cgImage: picture)
            sharp.size = size
            image.addRepresentation(sharp)
        }
        finished[key] = image
        return image
    }

    /// A clear Retina canvas, measured in points.
    private static func bitmap(_ size: CGSize) -> CGContext {
        let context = CGContext(
            data: nil, width: Int((size.width * 2).rounded(.up)), height: Int((size.height * 2).rounded(.up)),
            bitsPerComponent: 8, bytesPerRow: 0, space: CGColorSpace(name: CGColorSpace.sRGB)!,
            bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue)!
        context.scaleBy(x: 2, y: 2)
        return context
    }

    private static func layout(_ pack: FramePack, _ dark: Bool, _ window: CGSize) -> FrameLayout {
        FrameLayout(pack: pack, dark: dark, windowSize: window, cornerRadius: 20, pixelsPerPoint: 2)
    }

    static func draw(_ layout: FrameLayout, in context: CGContext, store: PictureStore) {
        let height = layout.size.height
        func flip(_ rect: CGRect) -> CGRect {
            CGRect(x: rect.minX, y: height - rect.maxY, width: rect.width, height: rect.height)
        }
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

    /// A plain pane. Anything more would compete with the frame.
    private static func drawWindow(in context: CGContext, layout: FrameLayout, dark: Bool) {
        let box = CGRect(x: layout.window.minX, y: layout.size.height - layout.window.maxY,
                         width: layout.window.width, height: layout.window.height)
        context.addPath(CGPath(roundedRect: box, cornerWidth: layout.cornerRadius, cornerHeight: layout.cornerRadius, transform: nil))
        context.setFillColor(gray: dark ? 0.2 : 1, alpha: 1)
        context.fillPath()
    }
}

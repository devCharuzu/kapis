import AppKit
import KapisCore

/// Draws a `FrameLayout` with small Core Animation layers.
///
/// Each layer is only as large as its picture. One large drawing the size of the window
/// would use far more memory, and would be too slow to redraw while resizing.
@MainActor
final class FrameLayers {
    let root = CALayer()
    private let art = CALayer()
    private let lining = CALayer()
    private let overlays = CALayer()

    init() {
        [art, lining, overlays].forEach(root.addSublayer)
    }

    func draw(_ layout: FrameLayout, style: FrameStyle, pixelsPerPoint: CGFloat) {
        let height = layout.size.height
        /// The layout's y goes down. A layer's goes up.
        func flip(_ rect: CGRect) -> CGRect {
            CGRect(x: rect.minX, y: height - rect.maxY, width: rect.width, height: rect.height)
        }
        let store = PictureStore.shared
        let filter: CALayerContentsFilter = style == .pixel ? .nearest : .linear

        func place(_ layer: CALayer, _ picture: CGImage?, _ rect: CGRect) {
            layer.frame = flip(rect)
            layer.contents = picture
            layer.contentsGravity = .resize
            layer.magnificationFilter = filter
            layer.minificationFilter = filter
        }

        let pieces = FrameSide.allCases.flatMap { side in (layout.edges[side] ?? []).map { (side, $0) } }
        let layers = art.reuseLayers(count: 4 + pieces.count)
        let window = flip(layout.window)
        let radius = min(layout.cornerRadius, window.width / 2, window.height / 2)

        for (layer, corner) in zip(layers, layout.corners) {
            place(layer, store.picture(for: corner.image), corner.rect)
            // Cut away the window's own shape, so the corner fills right up to its curve.
            let mask = layer.mask as? CAShapeLayer ?? CAShapeLayer()
            let hole = window.offsetBy(dx: -layer.frame.minX, dy: -layer.frame.minY)
            let path = CGMutablePath()
            path.addRect(layer.bounds)
            path.addRoundedRect(in: hole, cornerWidth: radius, cornerHeight: radius)
            mask.frame = layer.bounds
            mask.contentsScale = pixelsPerPoint
            mask.fillRule = .evenOdd
            mask.path = path
            layer.mask = mask
        }
        for (layer, (side, piece)) in zip(layers.dropFirst(4), pieces) {
            layer.mask = nil
            place(layer, piece.fillsJoin ? store.joinStrip(for: piece.image, side: side) : store.picture(for: piece.image),
                  piece.rect)
        }

        drawLining(layout.lining, around: window, radius: radius, pixelsPerPoint: pixelsPerPoint)

        for (layer, overlay) in zip(overlays.reuseLayers(count: layout.overlays.count), layout.overlays) {
            place(layer, store.picture(for: overlay.image), overlay.rect)
        }
    }

    /// Follows the window's edge in eight pieces, so that no layer is as large as the window.
    private func drawLining(_ style: FrameLining?, around window: CGRect, radius: CGFloat, pixelsPerPoint: CGFloat) {
        guard let style else {
            lining.sublayers = nil
            return
        }
        let line = LiningPaths(window: window, radius: radius, width: style.width)
        let strokes: [(HexColor, CGFloat, Bool)] =
            [(style.color, style.width, false)] + (style.stitch.map { [($0, min(1.5, style.width), true)] } ?? [])
        let layers = lining.reuseShapeLayers(count: strokes.count * 8)

        for (index, stroke) in strokes.enumerated() {
            for (layer, piece) in zip(layers[(index * 8)..<(index * 8 + 8)], line.pieces) {
                let box = piece.path.boundingBoxOfPath.insetBy(dx: -style.width, dy: -style.width)
                var shift = CGAffineTransform(translationX: -box.minX, y: -box.minY)
                layer.frame = box
                layer.contentsScale = pixelsPerPoint
                layer.fillColor = nil
                layer.strokeColor = stroke.0.cgColor
                layer.lineWidth = stroke.1
                layer.path = piece.path.copy(using: &shift)
                layer.lineDashPattern = stroke.2 ? piece.stitches : nil
                layer.lineDashPhase = 0
            }
        }
    }
}

/// The middle of the lining, as four sides and four quarter circles.
struct LiningPaths {
    struct Piece {
        let path: CGPath
        let length: CGFloat
        /// Whole stitches only, so pieces meet neatly.
        var stitches: [NSNumber] {
            let count = max((length / 9).rounded(), 1)
            let step = length / count
            return [NSNumber(value: step * 5 / 9), NSNumber(value: step * 4 / 9)]
        }
    }
    let pieces: [Piece]

    init(window: CGRect, radius: CGFloat, width: CGFloat) {
        let box = window.insetBy(dx: -width / 2, dy: -width / 2)
        let r = radius + width / 2
        func side(_ from: CGPoint, _ to: CGPoint) -> Piece {
            let path = CGMutablePath()
            path.move(to: from)
            path.addLine(to: to)
            return Piece(path: path, length: abs(to.x - from.x) + abs(to.y - from.y))
        }
        func turn(_ x: CGFloat, _ y: CGFloat, _ start: CGFloat) -> Piece {
            let path = CGMutablePath()
            path.addArc(center: CGPoint(x: x, y: y), radius: r, startAngle: start, endAngle: start + .pi / 2, clockwise: false)
            return Piece(path: path, length: r * .pi / 2)
        }
        pieces = [
            side(CGPoint(x: box.minX + r, y: box.maxY), CGPoint(x: box.maxX - r, y: box.maxY)),
            side(CGPoint(x: box.minX + r, y: box.minY), CGPoint(x: box.maxX - r, y: box.minY)),
            side(CGPoint(x: box.minX, y: box.minY + r), CGPoint(x: box.minX, y: box.maxY - r)),
            side(CGPoint(x: box.maxX, y: box.minY + r), CGPoint(x: box.maxX, y: box.maxY - r)),
            turn(box.maxX - r, box.maxY - r, 0),
            turn(box.minX + r, box.maxY - r, .pi / 2),
            turn(box.minX + r, box.minY + r, .pi),
            turn(box.maxX - r, box.minY + r, .pi * 3 / 2),
        ]
    }
}

extension HexColor {
    var cgColor: CGColor { CGColor(srgbRed: red, green: green, blue: blue, alpha: 1) }
}

private extension CALayer {
    /// Reuses layers between redraws, adding or removing only the difference.
    func reuseLayers(count: Int) -> [CALayer] { reuse(count) { CALayer() } }

    func reuseShapeLayers(count: Int) -> [CAShapeLayer] { reuse(count) { CAShapeLayer() }.compactMap { $0 as? CAShapeLayer } }

    private func reuse(_ count: Int, _ make: () -> CALayer) -> [CALayer] {
        var layers = sublayers ?? []
        while layers.count > count { layers.removeLast().removeFromSuperlayer() }
        while layers.count < count {
            let layer = make()
            addSublayer(layer)
            layers.append(layer)
        }
        return layers
    }
}

import Foundation
#if canImport(CoreGraphics)
import CoreGraphics
#endif

/// Where every piece of a frame goes for one window size.
///
/// Coordinates are points inside the overlay panel: (0, 0) is its top left corner and y goes down.
/// Every piece lands on whole screen pixels, so neighbours meet without a seam.
public struct FrameLayout: Equatable, Sendable {
    public struct Piece: Equatable, Sendable {
        public let image: FrameImage
        public let rect: CGRect
        /// Draw only the last row or column of the picture, to lengthen a join in pixel art.
        public let fillsJoin: Bool
    }

    /// How far the panel reaches past each side of the window.
    public let top, left, bottom, right: CGFloat
    /// The window inside the panel. The app keeps this area clear.
    public let window: CGRect
    public let cornerRadius: CGFloat
    /// Top left, top right, bottom right, bottom left. They reach under the window, and are cut to its shape.
    public let corners: [Piece]
    public let edges: [FrameSide: [Piece]]
    public let lining: FrameLining?
    /// Drawn on top of everything, and not cut.
    public let overlays: [Piece]

    public var size: CGSize { CGSize(width: left + window.width + right, height: top + window.height + bottom) }

    /// Room kept free for the close, minimise and zoom buttons, from the window's top left corner.
    static let buttonArea = CGRect(x: 0, y: 0, width: 84, height: 40)
    /// Smaller windows get no frame. Below this, two corners could overlap.
    public static let minimumWindow = CGSize(width: 160, height: 120)

    /// - Parameters:
    ///   - scale: 1 for the normal size, `thinScale` for the thin size.
    ///   - pixelsPerPoint: 2 on Retina screens, 1 on others.
    public init(
        pack: FramePack, dark: Bool, windowSize: CGSize,
        cornerRadius: CGFloat, scale: CGFloat = 1, pixelsPerPoint: CGFloat
    ) {
        let grid = PixelGrid(pixelsPerPoint)
        let art = pack.art(dark: dark)
        let windowSize = CGSize(width: grid.snap(windowSize.width), height: grid.snap(windowSize.height))
        let thickness = grid.snap(pack.thickness * scale)

        // Overlays first: they can reach further out than the frame, which makes the panel larger.
        let overlayRects = art.overlays.compactMap { overlay -> (FrameImage, CGRect)? in
            let rect = grid.snap(overlay.rect(in: windowSize, scale: scale))
            let reach = WindowReach(of: rect, in: windowSize)
            guard !reach.coversButtons,
                  reach.overlap.width <= windowSize.width * 0.45,
                  reach.overlap.height <= windowSize.height * 0.45 else { return nil }
            return (overlay.image, rect)
        }
        let rects = overlayRects.map(\.1)
        let top = max(thickness, -(rects.map(\.minY).min() ?? 0))
        let left = max(thickness, -(rects.map(\.minX).min() ?? 0))
        let bottom = max(thickness, (rects.map(\.maxY).max() ?? 0) - windowSize.height)
        let right = max(thickness, (rects.map(\.maxX).max() ?? 0) - windowSize.width)
        let window = CGRect(origin: CGPoint(x: left, y: top), size: windowSize)
        let outer = window.insetBy(dx: -thickness, dy: -thickness)

        let cornerSizes = art.corners.map {
            CGSize(width: grid.snap($0.size.width * scale), height: grid.snap($0.size.height * scale))
        }
        let cornerOrigins = [
            CGPoint(x: outer.minX, y: outer.minY),
            CGPoint(x: outer.maxX - cornerSizes[1].width, y: outer.minY),
            CGPoint(x: outer.maxX - cornerSizes[2].width, y: outer.maxY - cornerSizes[2].height),
            CGPoint(x: outer.minX, y: outer.maxY - cornerSizes[3].height),
        ]
        corners = (0..<4).map {
            Piece(image: art.corners[$0], rect: CGRect(origin: cornerOrigins[$0], size: cornerSizes[$0]), fillsJoin: false)
        }

        var edges: [FrameSide: [Piece]] = [:]
        for side in FrameSide.allCases {
            let (start, end): (CGFloat, CGFloat)
            switch side {
            case .top: (start, end) = (corners[0].rect.maxX, corners[1].rect.minX)
            case .right: (start, end) = (corners[1].rect.maxY, corners[2].rect.minY)
            case .bottom: (start, end) = (corners[3].rect.maxX, corners[2].rect.minX)
            case .left: (start, end) = (corners[0].rect.maxY, corners[3].rect.minY)
            }
            edges[side] = Self.tiles(
                art.edges[side] ?? [], side: side, from: start, to: end,
                style: pack.style, fit: pack.edgeFit, scale: scale, grid: grid
            ).map { image, from, to, fillsJoin in
                let rect: CGRect
                switch side {
                case .top: rect = CGRect(x: from, y: outer.minY, width: to - from, height: thickness)
                case .bottom: rect = CGRect(x: from, y: window.maxY, width: to - from, height: thickness)
                case .left: rect = CGRect(x: outer.minX, y: from, width: thickness, height: to - from)
                case .right: rect = CGRect(x: window.maxX, y: from, width: thickness, height: to - from)
                }
                return Piece(image: image, rect: rect, fillsJoin: fillsJoin)
            }
        }

        self.top = top
        self.left = left
        self.bottom = bottom
        self.right = right
        self.window = window
        self.cornerRadius = cornerRadius
        self.edges = edges
        lining = art.lining.map { FrameLining(color: $0.color, width: max($0.width * scale, 1), stitch: $0.stitch) }
        overlays = overlayRects.map {
            Piece(image: $0.0, rect: $0.1.offsetBy(dx: window.minX, dy: window.minY), fillsJoin: false)
        }
    }

    public static let thinScale: CGFloat = 0.6

    // MARK: Tiles

    private typealias Tile = (image: FrameImage, from: CGFloat, to: CGFloat, fillsJoin: Bool)

    private static func tiles(
        _ images: [FrameImage], side: FrameSide, from start: CGFloat, to end: CGFloat,
        style: FrameStyle, fit: EdgeFit, scale: CGFloat, grid: PixelGrid
    ) -> [Tile] {
        let length = end - start
        guard length > 0, let first = images.first else { return [] }
        if fit == .stretch { return [(first, start, end, false)] }

        let lengths = images.map { (side.isHorizontal ? $0.size.width : $0.size.height) * scale }
        var count = 0
        var natural: CGFloat = 0
        while natural + lengths[count % images.count] <= length {
            natural += lengths[count % images.count]
            count += 1
        }

        if style == .pixel, count > 0 {
            // Keep every tile at its true size, and share what is left between the joins.
            var spare = grid.pixels(length - natural)
            var position = start
            var result: [Tile] = []
            for index in 0..<count {
                let image = images[index % images.count]
                let next = grid.snap(position + lengths[index % images.count])
                result.append((image, position, next, false))
                position = next
                let share = index == count - 1 ? grid.pixels(end - position) : spare / (count - index)
                spare -= share
                if share > 0 {
                    let after = index == count - 1 ? end : position + grid.points(share)
                    result.append((image, position, after, true))
                    position = after
                }
            }
            return result
        }

        // Use whichever whole number of tiles is closest, then stretch them all by the same small amount.
        let extra = lengths[count % images.count]
        if count == 0 || natural + extra - length < length - natural {
            natural += extra
            count += 1
        }
        let stretch = length / natural
        var travelled: CGFloat = 0
        var position = start
        return (0..<count).map { index in
            travelled += lengths[index % images.count]
            let next = index == count - 1 ? end : grid.snap(start + travelled * stretch)
            defer { position = next }
            return (images[index % images.count], position, next, false)
        }
    }
}

/// Rounds to whole screen pixels.
struct PixelGrid {
    let pixelsPerPoint: CGFloat
    init(_ pixelsPerPoint: CGFloat) { self.pixelsPerPoint = max(pixelsPerPoint, 1) }

    func snap(_ value: CGFloat) -> CGFloat { (value * pixelsPerPoint).rounded() / pixelsPerPoint }
    func pixels(_ value: CGFloat) -> Int { Int((value * pixelsPerPoint).rounded()) }
    func points(_ pixels: Int) -> CGFloat { CGFloat(pixels) / pixelsPerPoint }
    func snap(_ rect: CGRect) -> CGRect {
        CGRect(x: snap(rect.minX), y: snap(rect.minY), width: snap(rect.width), height: snap(rect.height))
    }
}

/// How much of a window an overlay covers.
struct WindowReach {
    /// The covered part of the window.
    let overlap: CGSize
    /// The furthest the overlay gets from the nearest window edge, in points.
    let depth: CGFloat
    let coversButtons: Bool

    init(of rect: CGRect, in window: CGSize) {
        let covered = rect.intersection(CGRect(origin: .zero, size: window))
        guard !covered.isNull, !covered.isEmpty else {
            overlap = .zero
            depth = 0
            coversButtons = false
            return
        }
        overlap = covered.size
        let sideways = min(covered.maxX, window.width - covered.minX)
        let downwards = min(covered.maxY, window.height - covered.minY)
        depth = min(sideways, downwards)
        coversButtons = covered.overlaps(FrameLayout.buttonArea)
    }
}

extension CGRect {
    /// Shares some area. Unlike `intersects`, this is false for rectangles that only touch.
    func overlaps(_ other: CGRect) -> Bool {
        min(maxX, other.maxX) - max(minX, other.minX) > 0.001 && min(maxY, other.maxY) - max(minY, other.minY) > 0.001
    }
}

extension FrameOverlay {
    func rect(in window: CGSize, scale: CGFloat) -> CGRect {
        let point = anchor.point(in: window)
        let size = CGSize(width: image.size.width * scale, height: image.size.height * scale)
        return CGRect(x: point.x + offset.x * scale - size.width / 2,
                      y: point.y + offset.y * scale - size.height / 2,
                      width: size.width, height: size.height)
    }
}

import Foundation
#if canImport(CoreGraphics)
import CoreGraphics
#endif

/// `frame.json`, exactly as an artist writes it. `FramePackLoader` turns it into a checked `FramePack`.
struct FrameManifest: Decodable {
    var format: Int
    var id: String
    var name: String
    var category: String?
    var author: String?
    var license: String?
    var style: FrameStyle
    var thickness: Double
    var corners: [String]
    var edges: Edges
    var edgeFit: EdgeFit?
    var lining: Lining?
    var overlays: [Overlay]?
    var dark: Dark?

    /// Each side takes one picture, or a list that is used in turn along the side.
    struct Edges: Decodable {
        var top: OneOrMany
        var right: OneOrMany
        var bottom: OneOrMany
        var left: OneOrMany
    }

    struct OneOrMany: Decodable {
        var names: [String]
        init(from decoder: Decoder) throws {
            let box = try decoder.singleValueContainer()
            if let one = try? box.decode(String.self) {
                names = [one]
            } else {
                names = try box.decode([String].self)
            }
        }
    }

    struct Lining: Decodable {
        var color: String
        var width: Double
        var stitch: String?
    }

    struct Overlay: Decodable {
        var image: String
        var anchor: OverlayAnchor
        var x: Double?
        var y: Double?
    }

    /// Replaces parts of the frame in dark mode. Anything left out is taken from the light version.
    struct Dark: Decodable {
        var corners: [String]?
        var edges: Edges?
        var lining: Lining?
        var overlays: [Overlay]?
    }
}

public enum FrameStyle: String, Decodable, Sendable {
    /// Hard pixels. Tiles are never stretched.
    case pixel
    /// Drawings and photos. Tiles stretch very slightly so that a whole number fits.
    case smooth
}

public enum EdgeFit: String, Decodable, Sendable {
    case `repeat`
    case stretch
}

public enum OverlayAnchor: String, Decodable, CaseIterable, Sendable {
    case topLeft = "top-left", top, topRight = "top-right"
    case left, right
    case bottomLeft = "bottom-left", bottom, bottomRight = "bottom-right"

    /// The anchor's place on a window, where (0, 0) is its top left corner and y goes down.
    func point(in size: CGSize) -> CGPoint {
        let x: CGFloat
        switch self {
        case .topLeft, .left, .bottomLeft: x = 0
        case .top, .bottom: x = size.width / 2
        case .topRight, .right, .bottomRight: x = size.width
        }
        let y: CGFloat
        switch self {
        case .topLeft, .top, .topRight: y = 0
        case .left, .right: y = size.height / 2
        case .bottomLeft, .bottom, .bottomRight: y = size.height
        }
        return CGPoint(x: x, y: y)
    }
}

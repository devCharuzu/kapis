import Foundation
#if canImport(CoreGraphics)
import CoreGraphics
#endif

/// A frame that passed every check and is safe to draw.
public struct FramePack: Equatable, Sendable, Identifiable {
    public let id: String
    public let name: String
    /// The heading it is listed under, such as “Modern”.
    public let category: String?
    public let author: String
    public let license: String
    public let style: FrameStyle
    /// How far the frame reaches outside the window, in points.
    public let thickness: CGFloat
    public let edgeFit: EdgeFit
    public let light: FrameArt
    public let dark: FrameArt?
    public let directory: URL

    public func art(dark wantsDark: Bool) -> FrameArt {
        wantsDark ? (dark ?? light) : light
    }

    /// Every file the pack uses, relative to its folder. Only these are copied when a pack is added.
    public let files: [String]
}

public struct FrameArt: Equatable, Sendable {
    /// Top left, top right, bottom right, bottom left.
    public let corners: [FrameImage]
    public let edges: [FrameSide: [FrameImage]]
    public let lining: FrameLining?
    public let overlays: [FrameOverlay]
}

public enum FrameSide: String, CaseIterable, Sendable {
    case top, right, bottom, left
    public var isHorizontal: Bool { self == .top || self == .bottom }
}

/// Pictures are supplied at double size, so two image pixels make one point.
public struct FrameImage: Hashable, Sendable {
    public let url: URL
    public let pixelWidth: Int
    public let pixelHeight: Int
    public var size: CGSize { CGSize(width: CGFloat(pixelWidth) / 2, height: CGFloat(pixelHeight) / 2) }
}

/// A thin line drawn by the app along the real window edge, so it follows
/// the window's corners on every version of macOS.
public struct FrameLining: Equatable, Sendable {
    public let color: HexColor
    public let width: CGFloat
    public let stitch: HexColor?
}

public struct FrameOverlay: Equatable, Sendable {
    public let image: FrameImage
    public let anchor: OverlayAnchor
    /// From the anchor to the middle of the picture. Positive y goes down.
    public let offset: CGPoint
}

public struct HexColor: Equatable, Sendable {
    public let red, green, blue: Double

    public init?(_ text: String) {
        guard text.count == 7, text.hasPrefix("#"),
              text.dropFirst().allSatisfy({ $0.isASCII && $0.isHexDigit }),
              let value = Int(text.dropFirst(), radix: 16) else { return nil }
        red = Double((value >> 16) & 0xFF) / 255
        green = Double((value >> 8) & 0xFF) / 255
        blue = Double(value & 0xFF) / 255
    }
}

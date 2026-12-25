import AppKit
import ImageIO
import KapisCore

/// Keeps decoded pictures ready, so drawing during a resize never reads from disk.
@MainActor
final class PictureStore {
    static let shared = PictureStore()
    private struct Key: Hashable {
        let url: URL
        let strip: FrameSide?
    }
    private var pictures: [Key: CGImage] = [:]

    func picture(for image: FrameImage) -> CGImage? {
        let key = Key(url: image.url, strip: nil)
        if let known = pictures[key] { return known }
        let options = [kCGImageSourceShouldCacheImmediately: true] as CFDictionary
        guard let source = CGImageSourceCreateWithURL(image.url as CFURL, nil),
              let picture = CGImageSourceCreateImageAtIndex(source, 0, options) else { return nil }
        pictures[key] = picture
        return picture
    }

    /// The last column (or row, on the left and right sides) of a tile, used to lengthen a join.
    func joinStrip(for image: FrameImage, side: FrameSide) -> CGImage? {
        let key = Key(url: image.url, strip: side)
        if let known = pictures[key] { return known }
        guard let whole = picture(for: image) else { return nil }
        let strip = whole.cropping(to: side.isHorizontal
            ? CGRect(x: whole.width - 1, y: 0, width: 1, height: whole.height)
            : CGRect(x: 0, y: whole.height - 1, width: whole.width, height: 1))
        pictures[key] = strip
        return strip
    }

    /// Frames were added, removed or edited.
    func forget() {
        pictures = [:]
        FramePreview.forget()
    }
}

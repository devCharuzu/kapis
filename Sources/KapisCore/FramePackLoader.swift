import Foundation
#if canImport(CoreGraphics)
import CoreGraphics
#endif

/// Reads and checks a frame folder. Packs come from strangers, so nothing in one is trusted.
public enum FramePackLoader {
    public static let manifestName = "frame.json"
    static let maxFileBytes = 5 * 1024 * 1024
    static let maxImagePixels = 2048
    /// Overlays and corner pictures may reach this far over the window, in points.
    public static let maxReachInside: CGFloat = 40

    public static func load(_ directory: URL) throws -> FramePack {
        let folder = PackFolder(directory)
        let manifest = try decode(folder.data(manifestName, missing: .noManifest))

        guard manifest.format == 1 else { throw FramePackError.newerFormat(manifest.format) }
        guard isValidID(manifest.id) else {
            throw FramePackError.badSetting("id", "must use only small letters, digits and dashes, up to 64.")
        }
        let name = manifest.name.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !name.isEmpty, name.count <= 60 else {
            throw FramePackError.badSetting("name", "must be 1 to 60 characters long.")
        }
        let category = manifest.category?.trimmingCharacters(in: .whitespacesAndNewlines)
        guard category.map({ (1...24).contains($0.count) }) ?? true else {
            throw FramePackError.badSetting("category", "must be 1 to 24 characters long.")
        }
        guard (4...80).contains(manifest.thickness) else {
            throw FramePackError.badSetting("thickness", "must be between 4 and 80 points.")
        }

        let thickness = CGFloat(manifest.thickness)
        let light = FrameArt(
            corners: try corners(manifest.corners, thickness, folder),
            edges: try edges(manifest.edges, thickness, folder),
            lining: try manifest.lining.map { try lining($0, thickness) },
            overlays: try overlays(manifest.overlays ?? [], folder))
        let dark = try manifest.dark.map { dark in
            FrameArt(
                corners: try dark.corners.map { try corners($0, thickness, folder) } ?? light.corners,
                edges: try dark.edges.map { try edges($0, thickness, folder) } ?? light.edges,
                lining: try dark.lining.map { try lining($0, thickness) } ?? light.lining,
                overlays: try dark.overlays.map { try overlays($0, folder) } ?? light.overlays)
        }

        return FramePack(
            id: manifest.id, name: name, category: category,
            author: manifest.author ?? "Unknown", license: manifest.license ?? "Not stated",
            style: manifest.style, thickness: thickness, edgeFit: manifest.edgeFit ?? .repeat,
            light: light, dark: dark, directory: directory,
            files: folder.used.sorted())
    }

    static func isValidID(_ id: String) -> Bool {
        guard let first = id.unicodeScalars.first, first != "-", id.count <= 64 else { return false }
        return id.unicodeScalars.allSatisfy { ("a"..."z").contains($0) || ("0"..."9").contains($0) || $0 == "-" }
    }

    // MARK: Parts

    private static func corners(_ names: [String], _ thickness: CGFloat, _ folder: PackFolder) throws -> [FrameImage] {
        guard names.count == 4 else {
            throw FramePackError.badSetting(
                "corners", "needs 4 pictures: top left, top right, bottom right, bottom left.")
        }
        let limit = thickness + maxReachInside
        return try names.map { name in
            let image = try folder.image(name)
            guard image.size.width >= thickness, image.size.height >= thickness,
                  image.size.width <= limit, image.size.height <= limit else {
                throw FramePackError.badImageSize(
                    name, "With a thickness of \(text(thickness)), a corner must be "
                        + "\(text(thickness * 2)) to \(text(limit * 2)) pixels wide and tall.")
            }
            return image
        }
    }

    private static func edges(
        _ edges: FrameManifest.Edges, _ thickness: CGFloat, _ folder: PackFolder
    ) throws -> [FrameSide: [FrameImage]] {
        let named: [(FrameSide, [String])] = [
            (.top, edges.top.names), (.right, edges.right.names),
            (.bottom, edges.bottom.names), (.left, edges.left.names),
        ]
        var result: [FrameSide: [FrameImage]] = [:]
        for (side, names) in named {
            guard (1...16).contains(names.count) else {
                throw FramePackError.badSetting("edges.\(side.rawValue)", "needs 1 to 16 pictures.")
            }
            result[side] = try names.map { name in
                let image = try folder.image(name)
                let across = side.isHorizontal ? image.size.height : image.size.width
                let along = side.isHorizontal ? image.size.width : image.size.height
                guard across == thickness else {
                    throw FramePackError.badImageSize(
                        name, "With a thickness of \(text(thickness)), it must be \(text(thickness * 2)) pixels "
                            + (side.isHorizontal ? "tall." : "wide."))
                }
                guard along >= 8 else {
                    throw FramePackError.badImageSize(
                        name, "It must be at least 16 pixels " + (side.isHorizontal ? "wide." : "tall."))
                }
                return image
            }
        }
        return result
    }

    private static func lining(_ lining: FrameManifest.Lining, _ thickness: CGFloat) throws -> FrameLining {
        guard let color = HexColor(lining.color) else {
            throw FramePackError.badSetting("lining.color", "must look like \"#C98B4E\".")
        }
        guard lining.width >= 0.5, lining.width <= 12, CGFloat(lining.width) <= thickness else {
            throw FramePackError.badSetting("lining.width", "must be 0.5 to 12 points, and no more than the thickness.")
        }
        let stitch = try lining.stitch.map { text -> HexColor in
            guard let color = HexColor(text) else {
                throw FramePackError.badSetting("lining.stitch", "must look like \"#C98B4E\".")
            }
            return color
        }
        return FrameLining(color: color, width: CGFloat(lining.width), stitch: stitch)
    }

    private static func overlays(_ overlays: [FrameManifest.Overlay], _ folder: PackFolder) throws -> [FrameOverlay] {
        guard overlays.count <= 8 else {
            throw FramePackError.badSetting("overlays", "can hold up to 8 pictures.")
        }
        return try overlays.map { entry in
            let overlay = FrameOverlay(
                image: try folder.image(entry.image), anchor: entry.anchor,
                offset: CGPoint(x: entry.x ?? 0, y: entry.y ?? 0))
            // Checked on a large window: smaller ones are handled when the frame is laid out.
            let window = CGSize(width: 2000, height: 2000)
            let rect = overlay.rect(in: window, scale: 1)
            let reach = WindowReach(of: rect, in: window)
            guard reach.depth <= maxReachInside else {
                throw FramePackError.badOverlay(
                    entry.image, "covers \(text(reach.depth)) points of the window. The limit is \(text(maxReachInside)).")
            }
            guard !reach.coversButtons else {
                throw FramePackError.badOverlay(entry.image, "covers the close, minimise and zoom buttons. Move it away.")
            }
            guard rect.insetBy(dx: -120, dy: -120).intersects(CGRect(origin: .zero, size: window)) else {
                throw FramePackError.badOverlay(entry.image, "is too far from the window.")
            }
            return overlay
        }
    }

    // MARK: Reading

    private static func decode(_ data: Data) throws -> FrameManifest {
        do {
            return try JSONDecoder().decode(FrameManifest.self, from: data)
        } catch let error as DecodingError {
            throw FramePackError.badManifest(explain(error))
        }
    }

    private static func explain(_ error: DecodingError) -> String {
        func place(_ path: [CodingKey], _ last: CodingKey? = nil) -> String {
            (path + (last.map { [$0] } ?? []))
                .map { $0.intValue.map { "item \($0 + 1)" } ?? $0.stringValue }
                .joined(separator: ".")
        }
        switch error {
        case .keyNotFound(let key, let context):
            return "The setting “\(place(context.codingPath, key))” is missing."
        case .typeMismatch(_, let context), .valueNotFound(_, let context):
            let key = place(context.codingPath)
            return key.isEmpty ? "It must start with { and end with }." : "The setting “\(key)” has the wrong kind of value."
        case .dataCorrupted(let context):
            let key = place(context.codingPath)
            return key.isEmpty
                ? "Check for a missing comma, quote or bracket."
                : "The setting “\(key)” has a value that kapis does not know."
        @unknown default:
            return "Check the file against the guide."
        }
    }

    private static func text(_ value: CGFloat) -> String {
        value == value.rounded() ? String(Int(value)) : String(format: "%.1f", Double(value))
    }
}

/// Opens files by the names in a manifest, and refuses any that leave the folder.
private final class PackFolder {
    private let root: URL
    private(set) var used: Set<String> = []
    private var images: [String: FrameImage] = [:]

    init(_ directory: URL) {
        root = directory.resolvingSymlinksInPath().standardizedFileURL
    }

    /// - Parameter limit: read only this many bytes. A picture's size is in its first few.
    func data(_ name: String, missing: FramePackError, limit: Int = FramePackLoader.maxFileBytes) throws -> Data {
        let parts = name.split(separator: "/", omittingEmptySubsequences: false)
        guard !name.isEmpty, !name.contains("\\"), !name.contains("\0"),
              parts.allSatisfy({ !$0.isEmpty && $0 != "." && $0 != ".." }) else {
            throw FramePackError.outsideFolder(name)
        }
        let url = root.appendingPathComponent(name)
        // Resolving links here catches a picture that is really a link to somewhere else.
        guard url.resolvingSymlinksInPath().standardizedFileURL.path == url.standardizedFileURL.path else {
            throw FramePackError.outsideFolder(name)
        }
        guard let info = try? FileManager.default.attributesOfItem(atPath: url.path),
              info[.type] as? FileAttributeType == .typeRegular else { throw missing }
        guard let size = (info[.size] as? NSNumber)?.intValue, size <= FramePackLoader.maxFileBytes else {
            throw FramePackError.tooLarge(name)
        }
        guard let file = try? FileHandle(forReadingFrom: url) else { throw missing }
        defer { try? file.close() }
        guard let data = try? file.read(upToCount: limit) else { throw missing }
        used.insert(name)
        return data
    }

    func image(_ name: String) throws -> FrameImage {
        if let known = images[name] { return known }
        let data = try data(name, missing: .missingFile(name), limit: 24)
        guard let size = PNGHeader.size(of: data) else { throw FramePackError.notPNG(name) }
        guard size.width <= FramePackLoader.maxImagePixels, size.height <= FramePackLoader.maxImagePixels else {
            throw FramePackError.badImageSize(
                name, "Pictures can be up to \(FramePackLoader.maxImagePixels) pixels wide and tall.")
        }
        let image = FrameImage(url: root.appendingPathComponent(name), pixelWidth: size.width, pixelHeight: size.height)
        images[name] = image
        return image
    }
}

enum PNGHeader {
    /// Reads the size without decoding, so a tiny file cannot unpack into a huge picture.
    static func size(of data: Data) -> (width: Int, height: Int)? {
        let bytes = [UInt8](data.prefix(24))
        guard bytes.count == 24,
              bytes.starts(with: [0x89, 0x50, 0x4E, 0x47, 0x0D, 0x0A, 0x1A, 0x0A]),
              Array(bytes[12..<16]) == Array("IHDR".utf8) else { return nil }
        func number(_ start: Int) -> Int { bytes[start..<start + 4].reduce(0) { $0 << 8 | Int($1) } }
        let (width, height) = (number(16), number(20))
        return width > 0 && height > 0 ? (width, height) : nil
    }
}

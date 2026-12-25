import Foundation

/// The frames that come with the app, plus the ones in the user's Frames folder.
public struct FrameLibrary: Sendable {
    public struct Problem: Equatable, Sendable, Identifiable {
        public let folder: URL
        public let message: String
        public var id: URL { folder }
    }

    public let builtInFolder: URL
    public let userFolder: URL
    public private(set) var frames: [FramePack] = []
    public private(set) var problems: [Problem] = []
    private var builtInIDs: Set<String> = []

    static let builtInOrder = [
        "banig", "bintana", "parol", "jeepney", "inabel",
        "mercury", "glass", "neon", "aura", "blocks", "denim",
        "gilded", "lace", "deco", "porcelain", "stained-glass",
        "bloom", "postcard", "nightlight", "picnic", "candy",
        "monstera", "bamboo", "tide", "frost", "autumn",
    ]

    public struct Category: Equatable, Sendable, Identifiable {
        public let name: String
        public let frames: [FramePack]
        public var id: String { name }
    }

    /// Our own categories first, in order. A frame that names none is listed under “More”.
    public var categories: [Category] {
        var names: [String] = []
        var groups: [String: [FramePack]] = [:]
        for frame in frames {
            // “modern” and “Modern” are the same heading.
            let wanted = frame.category ?? "More"
            let name = names.first { $0.caseInsensitiveCompare(wanted) == .orderedSame } ?? wanted
            if groups[name] == nil { names.append(name) }
            groups[name, default: []].append(frame)
        }
        return names.map { Category(name: $0, frames: groups[$0] ?? []) }
    }

    public init(builtInFolder: URL, userFolder: URL) {
        self.builtInFolder = builtInFolder
        self.userFolder = userFolder
        reload()
    }

    public func isBuiltIn(_ id: String) -> Bool { builtInIDs.contains(id) }

    /// Reads every pack again. A broken pack is reported and skipped.
    public mutating func reload() {
        var problems: [Problem] = []
        func load(_ folder: URL, taken: Set<String>) -> [FramePack] {
            var seen = taken
            return Self.subfolders(of: folder).compactMap { directory in
                do {
                    let pack = try FramePackLoader.load(directory)
                    guard seen.insert(pack.id).inserted else {
                        throw taken.contains(pack.id)
                            ? FramePackError.idTaken(pack.id)
                            : FramePackError.badSetting("id", "is the same as another frame’s.")
                    }
                    return pack
                } catch {
                    problems.append(Problem(folder: directory, message: error.localizedDescription))
                    return nil
                }
            }
        }
        let builtIn = load(builtInFolder, taken: []).sorted { a, b in
            func place(_ pack: FramePack) -> Int { Self.builtInOrder.firstIndex(of: pack.id) ?? .max }
            return (place(a), a.name) < (place(b), b.name)
        }
        builtInIDs = Set(builtIn.map(\.id))
        let added = load(userFolder, taken: builtInIDs)
            .sorted { $0.name.localizedCaseInsensitiveCompare($1.name) == .orderedAscending }
        frames = builtIn + added
        self.problems = problems
    }

    /// Checks a folder, then copies only the files the frame uses. Adding the same id again replaces it.
    @discardableResult
    public mutating func add(_ source: URL) throws -> FramePack {
        let pack = try FramePackLoader.load(source)
        guard !isBuiltIn(pack.id) else { throw FramePackError.idTaken(pack.id) }

        let files = FileManager.default
        try files.createDirectory(at: userFolder, withIntermediateDirectories: true)
        let target = userFolder.appendingPathComponent(pack.id, isDirectory: true)
        // Someone may pick the folder that is already installed. Copying it onto itself would erase it.
        if source.resolvingSymlinksInPath().standardizedFileURL.path
            != target.resolvingSymlinksInPath().standardizedFileURL.path {
            let draft = userFolder.appendingPathComponent(".adding-\(UUID().uuidString)", isDirectory: true)
            defer { try? files.removeItem(at: draft) }
            for name in pack.files {
                let destination = draft.appendingPathComponent(name)
                try files.createDirectory(at: destination.deletingLastPathComponent(), withIntermediateDirectories: true)
                try files.copyItem(at: source.resolvingSymlinksInPath().appendingPathComponent(name), to: destination)
            }
            // The copy is what gets used, so the copy is what must pass.
            _ = try FramePackLoader.load(draft)
            if files.fileExists(atPath: target.path) { try files.removeItem(at: target) }
            try files.moveItem(at: draft, to: target)
        }
        reload()
        return try frames.first { $0.id == pack.id } ?? FramePackLoader.load(target)
    }

    /// Removes a frame the user added. Built-in frames stay.
    /// - Parameter discard: what to do with the folder, such as moving it to the Trash.
    public mutating func remove(_ id: String, discard: (URL) throws -> Void) throws {
        guard !isBuiltIn(id), let pack = frames.first(where: { $0.id == id }) else { return }
        try discard(pack.directory)
        reload()
    }

    private static func subfolders(of folder: URL) -> [URL] {
        let items = (try? FileManager.default.contentsOfDirectory(
            at: folder, includingPropertiesForKeys: [.isDirectoryKey], options: [.skipsHiddenFiles])) ?? []
        return items
            .filter { (try? $0.resourceValues(forKeys: [.isDirectoryKey]).isDirectory) == true }
            .sorted { $0.lastPathComponent < $1.lastPathComponent }
    }
}

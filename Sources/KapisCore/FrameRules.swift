import Foundation

/// Which frame to use: one choice for everything, plus exceptions for single apps.
public struct FrameRules: Equatable, Sendable {
    public enum Choice: Hashable, Sendable {
        case noFrame
        case frame(String)

        /// Saved as plain text: the frame's id, or "-" for no frame (an id never starts with a dash).
        public init(saved: String) { self = saved == "-" ? .noFrame : .frame(saved) }
        public var saved: String {
            switch self {
            case .noFrame: return "-"
            case .frame(let id): return id
            }
        }
    }

    public var isOn: Bool
    public var defaultFrame: String
    /// Keyed by bundle identifier. An app that is not here uses `defaultFrame`.
    public var apps: [String: Choice]

    public init(isOn: Bool = true, defaultFrame: String = "banig", apps: [String: Choice] = [:]) {
        self.isOn = isOn
        self.defaultFrame = defaultFrame
        self.apps = apps
    }

    /// Uses a frame from now on. An app with its own choice keeps having its own; every other app shares the usual one.
    /// So the frame that changes is always the one the user is looking at.
    public mutating func choose(_ id: String, for bundleID: String?) {
        isOn = true
        if let bundleID, apps[bundleID] != nil {
            apps[bundleID] = .frame(id)
        } else {
            defaultFrame = id
        }
    }

    /// Forgets frames that no longer exist, so that no menu shows an empty choice.
    public mutating func dropMissing(available: [String]) {
        if !available.contains(defaultFrame), let first = available.first { defaultFrame = first }
        apps = apps.filter { _, choice in
            guard case .frame(let id) = choice else { return true }
            return available.contains(id)
        }
    }

    /// The frame for an app, or nil for none. A chosen frame that was removed falls back to the default,
    /// then to the first one available, so a deleted pack never leaves the app looking broken.
    public func frameID(for bundleID: String?, available: [String]) -> String? {
        guard isOn else { return nil }
        if let bundleID, let choice = apps[bundleID] {
            switch choice {
            case .noFrame: return nil
            case .frame(let id) where available.contains(id): return id
            case .frame: break
            }
        }
        return available.contains(defaultFrame) ? defaultFrame : available.first
    }
}

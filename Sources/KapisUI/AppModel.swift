import AppKit
import KapisCore
import ServiceManagement

/// Everything the user can choose, saved as it changes.
@MainActor
final class AppModel: ObservableObject {
    struct App: Equatable {
        let bundleID: String
        let name: String

        init(bundleID: String, name: String) {
            self.bundleID = bundleID
            self.name = name
        }

        /// Finds the app's name as Finder shows it, even when the app is not running.
        init(bundleID: String) {
            let url = NSWorkspace.shared.urlForApplication(withBundleIdentifier: bundleID)
            let name = url.map { FileManager.default.displayName(atPath: $0.path) } ?? bundleID
            self.init(bundleID: bundleID, name: name.hasSuffix(".app") ? String(name.dropLast(4)) : name)
        }
    }

    @Published var rules: FrameRules { didSet { save() } }
    @Published var isThin: Bool { didSet { save() } }
    @Published var hidesFromScreenshots: Bool { didSet { save() } }
    @Published private(set) var library: FrameLibrary
    /// The app whose window has the frame now.
    @Published var currentApp: App?
    @Published var message: String?

    let isFirstLaunch: Bool
    private let defaults: UserDefaults

    init(defaults: UserDefaults = .standard, builtInFolder: URL? = nil, userFolder: URL? = nil) {
        self.defaults = defaults
        isFirstLaunch = defaults.object(forKey: "isOn") == nil
        rules = FrameRules(
            isOn: defaults.object(forKey: "isOn") as? Bool ?? true,
            defaultFrame: defaults.string(forKey: "frame") ?? "banig",
            apps: (defaults.dictionary(forKey: "appFrames") as? [String: String] ?? [:])
                .mapValues(FrameRules.Choice.init(saved:)))
        isThin = defaults.bool(forKey: "thin")
        hidesFromScreenshots = defaults.bool(forKey: "hideFromScreenshots")
        library = FrameLibrary(
            builtInFolder: builtInFolder ?? Bundle.main.resourceURL!.appendingPathComponent("Frames"),
            userFolder: userFolder ?? URL.applicationSupportDirectory.appendingPathComponent("Kapis/Frames"))
        save()
    }

    var scale: CGFloat { isThin ? FrameLayout.thinScale : 1 }

    func frame(for bundleID: String?) -> FramePack? {
        let id = rules.frameID(for: bundleID, available: library.frames.map(\.id))
        return library.frames.first { $0.id == id }
    }

    private func save() {
        defaults.set(rules.isOn, forKey: "isOn")
        defaults.set(rules.defaultFrame, forKey: "frame")
        defaults.set(rules.apps.mapValues(\.saved), forKey: "appFrames")
        defaults.set(isThin, forKey: "thin")
        defaults.set(hidesFromScreenshots, forKey: "hideFromScreenshots")
    }

    // MARK: Frames

    func addFrame() {
        let panel = NSOpenPanel()
        panel.canChooseDirectories = true
        panel.canChooseFiles = false
        panel.prompt = "Add Frame"
        panel.message = "Choose a frame folder. It holds a frame.json file and some PNG pictures."
        NSApp.activate(ignoringOtherApps: true)
        guard panel.runModal() == .OK, let folder = panel.url else { return }
        addFrame(from: folder)
    }

    func addFrame(from folder: URL) {
        do {
            let pack = try library.add(folder)
            PictureStore.shared.forget()
            rules.defaultFrame = pack.id
            message = nil
        } catch {
            message = "“\(folder.lastPathComponent)” was not added. \(error.localizedDescription)"
        }
    }

    func removeFrame(_ id: String) {
        do {
            try library.remove(id)
            PictureStore.shared.forget()
        } catch {
            message = "The frame was not removed. \(error.localizedDescription)"
        }
    }

    // MARK: Open at login

    var opensAtLogin: Bool {
        get { SMAppService.mainApp.status == .enabled }
        set {
            objectWillChange.send()
            do {
                if newValue { try SMAppService.mainApp.register() } else { try SMAppService.mainApp.unregister() }
                message = nil
            } catch {
                message = "Open at login could not be changed. Move kapis to the Applications folder, then try again."
            }
        }
    }
}

import AppKit
import Combine

public enum KapisApp {
    @MainActor private static var delegate: AppDelegate?

    public static func run() {
        MainActor.assumeIsolated {
            let app = NSApplication.shared
            delegate = AppDelegate()
            app.delegate = delegate
            // Menu bar only: no Dock icon.
            app.setActivationPolicy(.accessory)
            app.run()
        }
    }
}

@MainActor
final class AppDelegate: NSObject, NSApplicationDelegate {
    private let model = AppModel()
    private var frames: FrameController?
    private var menuBar: MenuBarController?
    private lazy var settings = SettingsWindow(model: model)

    func applicationDidFinishLaunching(_ notification: Notification) {
        let bundleID = Bundle.main.bundleIdentifier
        if let bundleID, NSRunningApplication.runningApplications(withBundleIdentifier: bundleID).count > 1 {
            // Two copies would draw two frames.
            return NSApp.terminate(nil)
        }
        frames = FrameController(model: model)
        menuBar = MenuBarController(model: model) { [weak self] in self?.settings.show() }
        if model.isFirstLaunch {
            // Point out where the app lives, as it has no Dock icon.
            DispatchQueue.main.asyncAfter(deadline: .now() + 0.6) { [weak self] in self?.menuBar?.showMenu() }
        }
    }

    /// Opening the app again is the way back in when the menu bar has no room for our item.
    func applicationShouldHandleReopen(_ sender: NSApplication, hasVisibleWindows: Bool) -> Bool {
        settings.show()
        return false
    }
}

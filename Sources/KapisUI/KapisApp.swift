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
        // macOS can list a copy for a moment after it has quit, so ask whether its process still exists.
        if let bundleID, NSRunningApplication.runningApplications(withBundleIdentifier: bundleID)
            .contains(where: { $0 != .current && kill($0.processIdentifier, 0) == 0 }) {
            // Two copies would draw two frames.
            return NSApp.terminate(nil)
        }
        NSApp.mainMenu = mainMenu()
        frames = FrameController(model: model)
        menuBar = MenuBarController(model: model) { [weak self] in self?.settings.show() }
        if model.isFirstLaunch {
            // Point out where the app lives, as it has no Dock icon.
            DispatchQueue.main.asyncAfter(deadline: .now() + 0.6) { [weak self] in self?.menuBar?.showMenu() }
        }
    }

    /// Never seen, as kapis has no Dock icon, but it makes the usual shortcuts work in Settings and when choosing a folder.
    private func mainMenu() -> NSMenu {
        func submenu(_ items: [(String, Selector, String)]) -> NSMenuItem {
            let menu = NSMenu()
            for (title, action, key) in items { menu.addItem(withTitle: title, action: action, keyEquivalent: key) }
            let item = NSMenuItem()
            item.submenu = menu
            return item
        }
        let menu = NSMenu()
        menu.addItem(submenu([
            ("Settings…", #selector(openSettings), ","),
            ("Close", #selector(NSWindow.performClose(_:)), "w"),
            ("Quit kapis", #selector(NSApplication.terminate(_:)), "q"),
        ]))
        menu.addItem(submenu([
            ("Cut", #selector(NSText.cut(_:)), "x"), ("Copy", #selector(NSText.copy(_:)), "c"),
            ("Paste", #selector(NSText.paste(_:)), "v"), ("Select All", #selector(NSText.selectAll(_:)), "a"),
        ]))
        return menu
    }

    @objc private func openSettings() { settings.show() }

    /// Opening the app again is the way back in when the menu bar has no room for our item.
    func applicationShouldHandleReopen(_ sender: NSApplication, hasVisibleWindows: Bool) -> Bool {
        settings.show()
        return false
    }
}

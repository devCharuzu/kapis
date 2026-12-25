import AppKit
import Combine
import SwiftUI

/// The menu bar item, and the menu that opens from it.
@MainActor
final class MenuBarController: NSObject, NSPopoverDelegate {
    private let item = NSStatusBar.system.statusItem(withLength: NSStatusItem.squareLength)
    private let popover = NSPopover()
    private var subscription: AnyCancellable?
    private var clickMonitor: Any?
    /// Using the menu makes kapis the active app. This is the one to go back to.
    private var previousApp: NSRunningApplication?

    init(model: AppModel, openSettings: @escaping () -> Void) {
        super.init()
        popover.behavior = .transient
        popover.delegate = self
        let menu = MenuView(model: model, close: { [weak self] in self?.close(goingBack: false) }, openSettings: openSettings)
        let host = NSHostingController(rootView: menu)
        host.sizingOptions = .preferredContentSize
        popover.contentViewController = host

        item.button?.target = self
        item.button?.action = #selector(toggleMenu)
        item.button?.toolTip = "kapis"
        subscription = model.$rules.map(\.isOn).removeDuplicates().sink { [item] isOn in
            item.button?.image = Brand.menuBarIcon(isOn: isOn)
        }
    }

    @objc private func toggleMenu() {
        popover.isShown ? close(goingBack: true) : showMenu()
    }

    private func close(goingBack: Bool) {
        if !goingBack { previousApp = nil }
        popover.performClose(nil)
    }

    func showMenu() {
        guard let button = item.button else { return }
        previousApp = NSWorkspace.shared.frontmostApplication
        popover.show(relativeTo: button.bounds, of: button, preferredEdge: .minY)
        // Take the keyboard without becoming the active app, so the user's window keeps its frame.
        popover.contentViewController?.view.window?.makeKey()
        // "Transient" misses clicks in other apps unless we are active, so watch for them.
        clickMonitor = NSEvent.addGlobalMonitorForEvents(matching: [.leftMouseDown, .rightMouseDown]) { [weak self] _ in
            // The click already chose where to go next.
            MainActor.assumeIsolated { self?.close(goingBack: false) }
        }
    }

    func popoverDidClose(_ notification: Notification) {
        clickMonitor.map(NSEvent.removeMonitor)
        clickMonitor = nil
        if NSApp.isActive, let previousApp, previousApp != .current {
            NSApp.yieldActivation(to: previousApp)
            previousApp.activate()
        }
        previousApp = nil
    }
}

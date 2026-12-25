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

    init(model: AppModel, openSettings: @escaping () -> Void) {
        super.init()
        popover.behavior = .transient
        popover.delegate = self
        let menu = MenuView(model: model, close: { [popover] in popover.performClose(nil) }, openSettings: openSettings)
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
        popover.isShown ? popover.performClose(nil) : showMenu()
    }

    func showMenu() {
        guard let button = item.button else { return }
        popover.show(relativeTo: button.bounds, of: button, preferredEdge: .minY)
        // Take the keyboard without becoming the active app, so the user's window keeps its frame.
        popover.contentViewController?.view.window?.makeKey()
        // "Transient" misses clicks in other apps unless we are active, so watch for them.
        clickMonitor = NSEvent.addGlobalMonitorForEvents(matching: [.leftMouseDown, .rightMouseDown]) { [popover] _ in
            MainActor.assumeIsolated { popover.performClose(nil) }
        }
    }

    func popoverDidClose(_ notification: Notification) {
        clickMonitor.map(NSEvent.removeMonitor)
        clickMonitor = nil
    }
}

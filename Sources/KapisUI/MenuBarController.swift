import AppKit
import Combine
import SwiftUI

/// The menu bar item, and the menu that opens from it.
@MainActor
final class MenuBarController: NSObject, NSPopoverDelegate {
    private let model: AppModel
    private let item = NSStatusBar.system.statusItem(withLength: NSStatusItem.squareLength)
    private let popover = NSPopover()
    private var subscription: AnyCancellable?
    private var clickMonitor: Any?
    /// Whether closing the menu should return to the user's app. Not when they clicked somewhere else themselves.
    private var goesBack = true
    private var closedAt = 0.0

    init(model: AppModel, openSettings: @escaping () -> Void) {
        self.model = model
        super.init()
        popover.behavior = .transient
        popover.delegate = self
        let menu = MenuView(
            model: model,
            addFrame: { [weak self] in
                self?.close(goingBack: false)
                model.addFrame()
                // Shows the new frame, or what was wrong with it.
                self?.showMenu()
            },
            openSettings: { [weak self] in
                self?.close(goingBack: false)
                openSettings()
            })
        let host = NSHostingController(rootView: menu)
        host.sizingOptions = .preferredContentSize
        popover.contentViewController = host

        item.button?.target = self
        item.button?.action = #selector(toggleMenu)
        item.button?.toolTip = "kapis"
        // Act on the press, as menus do.
        item.button?.sendAction(on: .leftMouseDown)
        subscription = model.$rules.map(\.isOn).removeDuplicates().sink { [item] isOn in
            item.button?.image = Brand.menuBarIcon(isOn: isOn)
        }
    }

    @objc private func toggleMenu() {
        // The press may have closed the menu already, just by landing outside it. Then it must not open it again.
        if popover.isShown || ProcessInfo.processInfo.systemUptime - closedAt < 0.3 {
            close(goingBack: true)
        } else {
            showMenu()
        }
    }

    private func close(goingBack: Bool) {
        goesBack = goingBack
        popover.performClose(nil)
    }

    func showMenu() {
        guard !popover.isShown, let button = item.button else { return }
        goesBack = true
        popover.show(relativeTo: button.bounds, of: button, preferredEdge: .minY)
        // Take the keyboard without becoming the active app, so the user's window keeps its frame.
        popover.contentViewController?.view.window?.makeKey()
        // "Transient" misses clicks in other apps unless we are active, so watch for them.
        clickMonitor = NSEvent.addGlobalMonitorForEvents(matching: [.leftMouseDown, .rightMouseDown]) { [weak self] _ in
            MainActor.assumeIsolated { self?.close(goingBack: false) }
        }
    }

    func popoverWillClose(_ notification: Notification) { closedAt = ProcessInfo.processInfo.systemUptime }

    func popoverDidClose(_ notification: Notification) {
        clickMonitor.map(NSEvent.removeMonitor)
        clickMonitor = nil
        if goesBack { model.goBack() }
    }
}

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
    /// When a press of the mouse closed the menu.
    private var pressedShutAt = -Double.infinity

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
        subscription = model.$rules.map(\.isOn).removeDuplicates().sink { [item] isOn in
            item.button?.image = Brand.menuBarIcon(isOn: isOn)
        }
    }

    @objc private func toggleMenu() {
        // This runs when the button is let go. Pressing it may have closed the menu already, just by landing
        // outside it, and then letting go must not open it again.
        if popover.isShown || ProcessInfo.processInfo.systemUptime - pressedShutAt < 0.6 {
            pressedShutAt = -.infinity
            close(goingBack: true)
        } else {
            showMenu()
        }
    }

    private func close(goingBack: Bool) {
        goesBack = goingBack
        popover.performClose(nil)
    }

    /// Opens the menu without a click. Right after launch, macOS may still be making room for the item in the
    /// menu bar, and a menu opened too early never appears. So wait for a place, then make sure it can be seen.
    /// - Parameter otherwise: runs when there is no place for the item, as behind the notch of a crowded menu bar.
    func showMenuWhenReady(tries: Int = 10, otherwise: @escaping () -> Void) {
        if popover.isShown, popover.contentViewController?.view.window?.occlusionState.contains(.visible) == true { return }
        if popover.isShown {
            goesBack = false
            popover.close()
        }
        guard tries > 0 else { return otherwise() }
        if isInMenuBar { showMenu() }
        // A slow Mac needs a moment to draw it.
        DispatchQueue.main.asyncAfter(deadline: .now() + (popover.isShown ? 1.5 : 0.5)) { [weak self] in
            self?.showMenuWhenReady(tries: tries - 1, otherwise: otherwise)
        }
    }

    private var isInMenuBar: Bool {
        guard let window = item.button?.window, let screen = window.screen else { return false }
        return window.isVisible && window.frame.width > 0 && window.frame.maxY > screen.frame.maxY - 60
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

    func popoverWillClose(_ notification: Notification) {
        if NSEvent.pressedMouseButtons & 1 == 1 { pressedShutAt = ProcessInfo.processInfo.systemUptime }
    }

    func popoverDidClose(_ notification: Notification) {
        clickMonitor.map(NSEvent.removeMonitor)
        clickMonitor = nil
        if goesBack { model.goBack() }
    }
}

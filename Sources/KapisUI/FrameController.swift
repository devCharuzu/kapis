import AppKit
import Combine
import KapisCore

/// Watches the active window and keeps the frame around it.
@MainActor
final class FrameController {
    private enum Pace: Equatable {
        case stopped, resting, fast
        var interval: TimeInterval { self == .fast ? 1.0 / 60 : 0.25 }
    }

    private let model: AppModel
    private let panel = FramePanel()
    private var machine = FollowMachine()
    private var timer: Timer?
    private var pace = Pace.stopped
    private var activeApp: NSRunningApplication?
    /// The screen is asleep or locked, or another user is using the Mac.
    private var isAway = false
    private var subscriptions: Set<AnyCancellable> = []
    private var mouseMonitor: Any?

    init(model: AppModel) {
        self.model = model
        activeApp = NSWorkspace.shared.frontmostApplication
        watchSystem()
        update()
    }

    private func watchSystem() {
        func on(_ center: NotificationCenter, _ names: [Notification.Name], _ action: @escaping (FrameController) -> Void) {
            for name in names {
                center.publisher(for: name).receive(on: RunLoop.main)
                    .sink { [weak self] _ in
                        guard let self else { return }
                        action(self)
                        self.update()
                    }
                    .store(in: &subscriptions)
            }
        }
        let workspace = NSWorkspace.shared.notificationCenter
        on(workspace, [NSWorkspace.didActivateApplicationNotification, NSWorkspace.didTerminateApplicationNotification,
                       NSWorkspace.didHideApplicationNotification, NSWorkspace.didUnhideApplicationNotification]) { _ in }
        // The panel belongs to one Space. Putting it away lets it open again on the new one.
        on(workspace, [NSWorkspace.activeSpaceDidChangeNotification]) { $0.panel.hide(fades: false) }
        on(workspace, [NSWorkspace.screensDidSleepNotification, NSWorkspace.willSleepNotification,
                       NSWorkspace.sessionDidResignActiveNotification]) { $0.isAway = true }
        on(workspace, [NSWorkspace.screensDidWakeNotification, NSWorkspace.didWakeNotification,
                       NSWorkspace.sessionDidBecomeActiveNotification]) { $0.isAway = false }
        on(.default, [NSApplication.didChangeScreenParametersNotification]) { $0.panel.forgetLayout() }

        // Fires before the value changes, so wait one turn of the run loop.
        model.objectWillChange.receive(on: RunLoop.main)
            .sink { [weak self] in self?.update() }
            .store(in: &subscriptions)
        // A frame's pictures may have changed while its sizes stayed the same.
        model.$library.receive(on: RunLoop.main)
            .sink { [weak self] _ in self?.panel.forgetLayout() }
            .store(in: &subscriptions)
        NSApp.publisher(for: \.effectiveAppearance).receive(on: RunLoop.main)
            .sink { [weak self] _ in self?.update() }
            .store(in: &subscriptions)

        // Mouse buttons (unlike keys) can be watched without permission. A press may start a drag or a resize.
        mouseMonitor = NSEvent.addGlobalMonitorForEvents(matching: [.leftMouseDown, .leftMouseUp]) { [weak self] _ in
            MainActor.assumeIsolated { self?.update() }
        }
    }

    /// One look at the screen, and one decision.
    private func update() {
        if let front = NSWorkspace.shared.frontmostApplication, front.processIdentifier != getpid() {
            // While our own menu or settings are in front, the frame stays where it was.
            activeApp = front
        }
        showCurrentApp()

        guard !isAway, let app = activeApp, !app.isTerminated, let pack = model.frame(for: app.bundleIdentifier) else {
            machine = FollowMachine()
            panel.hide(fades: false)
            // Nothing to follow. A notification will wake us.
            return setPace(.stopped)
        }

        let windows = WindowList.read()
        let decision = machine.update(.init(
            time: ProcessInfo.processInfo.systemUptime,
            target: WindowPicker.target(in: windows, activeProcess: app.processIdentifier, screens: WindowList.screens),
            mouseIsDown: NSEvent.pressedMouseButtons & 1 == 1))

        if let target = decision.frame {
            panel.hidesFromScreenshots = model.hidesFromScreenshots
            panel.show(pack, around: target, scale: model.scale, dark: NSApp.effectiveAppearance.isDark,
                       windows: windows, fades: decision.fades)
        } else {
            panel.hide(fades: decision.fades)
        }
        setPace(decision.needsFastChecks ? .fast : .resting)
    }

    private func showCurrentApp() {
        let app = activeApp.flatMap { app in
            app.bundleIdentifier.map { AppModel.App(bundleID: $0, name: app.localizedName ?? $0) }
        }
        if model.currentApp != app { model.currentApp = app }
    }

    private func setPace(_ new: Pace) {
        guard new != pace else { return }
        pace = new
        timer?.invalidate()
        timer = nil
        guard new != .stopped else { return }
        let timer = Timer(timeInterval: new.interval, repeats: true) { [weak self] _ in
            MainActor.assumeIsolated { self?.update() }
        }
        // Lets macOS group our checks with other work, which saves battery.
        timer.tolerance = new == .resting ? 0.1 : 0
        RunLoop.main.add(timer, forMode: .common)
        self.timer = timer
    }
}

extension NSAppearance {
    var isDark: Bool { bestMatch(from: [.aqua, .darkAqua]) == .darkAqua }
}

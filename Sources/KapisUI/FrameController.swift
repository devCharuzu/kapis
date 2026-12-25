import AppKit
import Combine
import KapisCore
import OSLog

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
    /// What the screen looked like just before the last full look, and the active app's windows then.
    private var lastGlance: WindowList.Glance?
    private var watched: [UInt32] = []
    private var lastCheck = 0.0
    private var lastFullLook = 0.0
    /// Says why the frame shows or hides, to help with bug reports. Read it with:
    /// log show --last 5m --predicate 'subsystem == "io.github.devcharuzu.kapis"'
    private let log = Logger(subsystem: "io.github.devcharuzu.kapis", category: "frame")
    private var lastReason = ""
    /// The screen is asleep or locked, or another user is using the Mac.
    private var isAway = false
    private var subscriptions: Set<AnyCancellable> = []
    private var mouseMonitor: Any?

    init(model: AppModel) {
        self.model = model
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
        // This also catches changes that come without a notification. Asking for the value on every check would be slow.
        NSWorkspace.shared.publisher(for: \.frontmostApplication).receive(on: RunLoop.main)
            .sink { [weak self] _ in self?.update() }
            .store(in: &subscriptions)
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

    /// The timer's check. At rest nearly every one finds nothing new, so it looks for changes before doing any work.
    private func check() {
        if pace == .resting, let lastGlance {
            // Windows seldom change by themselves. With nobody at the keyboard or mouse, one check a second is plenty.
            let time = ProcessInfo.processInfo.systemUptime
            // Whatever the quick check might miss, the frame is never wrong for longer than this.
            if time - lastFullLook > 5 { return update() }
            if time - lastCheck < 0.9, Self.secondsSinceInput > 5 { return }
            lastCheck = time
            let now = WindowList.glance(at: watched)
            // macOS can also put the frame away by itself, or leave it behind on another Space.
            if now == lastGlance, now.order.contains(UInt32(panel.windowNumber)) == panel.isShowing { return }
        }
        update()
    }

    /// Only how long ago, never what was pressed. This needs no permission.
    private static var secondsSinceInput: Double {
        CGEventSource.secondsSinceLastEventType(.combinedSessionState, eventType: CGEventType(rawValue: ~0)!)
    }

    /// One full look at the screen, and one decision.
    private func update() {
        lastGlance = nil
        lastFullLook = ProcessInfo.processInfo.systemUptime
        if let front = frontApp {
            activeApp = front
            model.lastApp = front
        }
        showCurrentApp()

        guard !isAway, model.rules.isOn else {
            // Nothing can change until a notification or a setting wakes us. The same goes for an app with no frame.
            return rest(isAway ? "hidden: the screen is asleep or locked" : "hidden: frames are off", at: .stopped)
        }
        guard let app = activeApp, !app.isTerminated else {
            // macOS does not always send word of the next active app, as when kapis has just started, or a
            // helper such as Mission Control's launcher was in front for a moment. So keep looking for it.
            return rest("hidden: waiting for an active app", at: .resting)
        }
        guard let pack = model.frame(for: app.bundleIdentifier) else {
            return rest("hidden: no frame for process \(app.processIdentifier)", at: .stopped)
        }

        // Glance first. Anything that changes from here on, even while we work, will differ from it at the next check.
        let before = pace == .fast ? nil : WindowList.glance(at: watched)
        let windows = WindowList.read()
        let screens = WindowList.screens
        if WindowPicker.isMissionControlOpen(in: windows, screens: screens, processName: WindowList.processName) {
            return rest("hidden: Mission Control", at: .resting)
        }
        let target = WindowPicker.target(in: windows, activeProcess: app.processIdentifier, screens: screens)
        let mouseIsDown = NSEvent.pressedMouseButtons & 1 == 1
        let decision = machine.update(.init(
            time: ProcessInfo.processInfo.systemUptime, target: target, mouseIsDown: mouseIsDown))

        if let target = decision.frame {
            panel.hidesFromScreenshots = model.hidesFromScreenshots
            panel.show(pack, around: target, scale: model.scale, dark: NSApp.effectiveAppearance.isDark,
                       windows: windows, fades: decision.fades)
            report("on window \(target.id)")
        } else {
            panel.hide(fades: decision.fades)
            report(target == nil ? "hidden: no window to frame in process \(app.processIdentifier)" : "hidden: dragging, mouse is \(mouseIsDown ? "down" : "up")")
        }
        setPace(decision.needsFastChecks ? .fast : .resting)
        let nowWatched = windows.filter { $0.processID == app.processIdentifier && $0.layer == 0 }.map(\.id)
        if nowWatched == watched, pace == .resting { lastGlance = before }
        watched = nowWatched
    }

    /// The app whose window should have the frame. While our own menu or settings are in front, that stays the last one.
    private var frontApp: NSRunningApplication? {
        let workspace = NSWorkspace.shared
        if let front = workspace.frontmostApplication, front.processIdentifier != getpid() { return front }
        // Opening kapis can put it in front before it has seen any other app, and the last one may have quit.
        guard activeApp?.isTerminated ?? true, let owner = workspace.menuBarOwningApplication,
              owner.processIdentifier != getpid() else { return nil }
        return owner
    }

    /// Hides the frame, forgets what it was following, and slows down.
    private func rest(_ reason: String, at pace: Pace) {
        machine = FollowMachine()
        panel.hide(fades: false)
        report(reason)
        setPace(pace)
    }

    private func report(_ reason: String) {
        guard reason != lastReason else { return }
        lastReason = reason
        log.notice("\(reason, privacy: .public)")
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
            MainActor.assumeIsolated { self?.check() }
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

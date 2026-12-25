import AppKit
import KapisCore

@MainActor
final class Checks {
    /// The parts share nothing, so CI runs them at the same time on separate machines.
    enum Part: String { case frames, windows, mouse, apps, spaces, menu, cost }

    private struct Shown {
        let id: UInt32
        let pid: Int32
        let layer: Int
        let bounds: CGRect
        let owner: String
        var alpha = 1.0
    }

    private let app: URL
    private let output: URL
    private let bundleID: String
    private let library: FrameLibrary
    private var kapis: Process?
    private var testWindow: Process?
    private let testInput = Pipe()
    private var clicks = 0
    private var failures: [String] = []
    private var notes: [String] = []

    init(app: URL, output: URL) {
        self.app = app
        self.output = output
        let bundle = Bundle(url: app)!
        bundleID = bundle.bundleIdentifier!
        library = FrameLibrary(builtInFolder: bundle.resourceURL!.appendingPathComponent("Frames"),
                               userFolder: URL(fileURLWithPath: "/nonexistent"))
    }

    func run(_ part: Part) {
        try? FileManager.default.createDirectory(at: output, withIntermediateDirectories: true)
        let version = ProcessInfo.processInfo.operatingSystemVersion
        note("macOS \(version.majorVersion).\(version.minorVersion).\(version.patchVersion), "
            + "\(NSScreen.screens.count) screen, \(NSScreen.main!.frame.size), ×\(NSScreen.main!.backingScaleFactor)")

        if NSEvent.pressedMouseButtons != 0 {
            note("the mouse button was still down from an earlier part, so it was let go")
            mouse(.leftMouseUp, CGPoint(x: 400, y: 400))
            pause(0.5)
        }
        startTestWindow()
        // The control: some virtual machines cannot leave full screen at all. Find that out before kapis runs.
        let canLeaveFullScreen = part != .spaces || fullScreenAndBack()
        // Every part starts from the same settings, whatever an earlier one chose.
        set("isOn", "-bool", "YES")
        set("frame", "-string", "postcard")
        set("appFrames", "-dict")
        startKapis()

        switch part {
        case .frames:
            checkFollowing()
            checkEveryFrame()
        case .windows:
            checkSheetsAndSecondWindows()
            checkLastWindow()
        case .mouse:
            checkMouse()
        case .apps:
            checkOtherApps()
            checkRules()
        case .spaces:
            checkMissionControl()
            if canLeaveFullScreen {
                checkFullScreen()
            } else {
                note("FULL SCREEN NOT TESTED: without kapis running, the test window could not leave full screen here either")
            }
        case .menu:
            checkMenu()
        case .cost:
            checkCost()
        }

        kapis?.terminate()
        testWindow?.terminate()
        notes.forEach { print("NOTE  \($0)") }
        print(failures.isEmpty ? "ALL PASSED" : "\(failures.count) FAILED")
        let report = (notes.map { "NOTE \($0)" } + failures.map { "FAIL \($0)" }).joined(separator: "\n")
        try? report.write(to: output.appendingPathComponent("report.txt"), atomically: true, encoding: .utf8)
        exit(failures.isEmpty ? 0 : 1)
    }

    // MARK: Checks

    private func checkFollowing() {
        expect("the frame appears around the active window") { self.isFramed() }
        shoot("following")
        for place in ["100 200 500 400", "700 150 300 260", "40 60 1100 640", "350 300 160 120", "250 250 801 603"] {
            tell("place \(place)")
            expect("the frame follows to \(place)") { self.isFramed() }
        }
        tell("place 300 300 90 70")
        expect("no frame on a very small window") { self.panel() == nil }
        tell("place 300 260 640 420")
        expect("the frame returns at a normal size") { self.isFramed() }
        checkColour()
    }

    /// Compares the screen with the pack's own colours, so a blank panel cannot pass.
    private func checkColour() {
        guard let target = target(), let picture = capture("colour") else { return note("no screenshot was possible") }
        let scale = CGFloat(picture.pixelsWide) / NSScreen.main!.frame.width
        // Postcard's paper, between the stripes and the lining, in the middle of the left side.
        let x = Int((target.bounds.minX - 8) * scale), y = Int(target.bounds.midY * scale)
        guard let colour = picture.colorAt(x: x, y: y)?.usingColorSpace(.sRGB) else { return note("no pixel at \(x), \(y)") }
        let isPaper = colour.redComponent > 0.9 && colour.greenComponent > 0.9 && colour.blueComponent > 0.85
        let isNight = colour.redComponent < 0.25 && colour.blueComponent < 0.35
        expect("the frame is really drawn (\(colour))", within: 0) { isPaper || isNight }
    }

    private func checkEveryFrame() {
        for pack in library.frames {
            restartKapis(frame: pack.id)
            expect("\(pack.name) fits the window", within: 8) { self.isFramed(by: pack.id) }
            shoot("frame-\(pack.id)")
        }
        set("thin", "-bool", "YES")
        restartKapis(frame: "bloom")
        expect("the thin size fits the window", within: 8) { self.isFramed(by: "bloom", scale: FrameLayout.thinScale) }
        shoot("frame-bloom-thin")
        set("thin", "-bool", "NO")
        restartKapis(frame: "postcard")
    }

    private func checkSheetsAndSecondWindows() {
        // The window is already active, so macOS sends no word of it. kapis must find it alone, every time.
        for attempt in 1...4 {
            restartKapis(frame: "postcard", activatesWindow: false)
            expect("kapis finds the active window by itself, start \(attempt)", within: 8) { self.isFramed() }
        }
        tell("sheet")
        pause(1)
        expect("a sheet keeps the frame on its parent window") { self.isFramed() }
        shoot("sheet")
        tell("endsheet")
        pause(1)
        tell("second")
        expect("the frame moves to a new window in the same app") {
            guard let front = self.windows(of: self.testWindow!).first else { return false }
            return front.bounds.width == 500 && self.isFramed(front)
        }
        shoot("second-window")
        tell("closesecond")
        expect("the frame goes back when that window closes") { self.isFramed() }
    }

    private func checkMouse() {
        guard CGPreflightPostEventAccess() else { return note("mouse checks skipped: this session may not post clicks") }
        tell("place 300 260 640 420")
        expect("a frame before the mouse checks") { self.target()?.bounds.size == CGSize(width: 640, height: 420) && self.isFramed() }
        pause(0.5)
        guard let start = target()?.bounds else { return }

        // A click on the frame itself must reach whatever is under it, not kapis.
        let before = clicks
        click(CGPoint(x: start.midX, y: start.midY))
        expect("clicks reach the window inside the frame") { self.clicks == before + 1 }

        // Drag the title bar.
        let grip = CGPoint(x: start.midX, y: start.minY + 10)
        mouse(.leftMouseDown, grip)
        for step in 1...20 {
            mouse(.leftMouseDragged, CGPoint(x: grip.x + CGFloat(step) * 5, y: grip.y + CGFloat(step) * 3))
            pause(0.02)
        }
        let moved = target()!.bounds != start
        pause(0.4)
        let shotDuringDrag = capture("drag-middle")
        if moved {
            if let shotDuringDrag, let bounds = target()?.bounds {
                let scale = CGFloat(shotDuringDrag.pixelsWide) / NSScreen.main!.frame.width
                let colour = shotDuringDrag.colorAt(x: Int((bounds.minX - 8) * scale), y: Int(bounds.midY * scale))?
                    .usingColorSpace(.sRGB)
                expect("the frame is hidden during a drag (\(String(describing: colour)))", within: 0) {
                    guard let colour else { return false }
                    return !(colour.redComponent > 0.95 && colour.greenComponent > 0.95 && colour.blueComponent > 0.9)
                }
            }
        } else {
            note("the title bar did not move under a simulated drag")
        }
        mouse(.leftMouseUp, CGPoint(x: grip.x + 100, y: grip.y + 60))
        expect("the frame returns after a drag") { self.isFramed() }
        pause(0.4)
        shoot("drag-after")

        // Resize from each corner and side, with the frame on.
        for (name, x, y) in [("bottom right", 1.0, 1.0), ("bottom left", 0.0, 1.0), ("top right", 1.0, 0.0), ("right", 1.0, 0.5),
                             ("bottom", 0.5, 1.0), ("left", 0.0, 0.5)] {
            // Well inside the screen, whose own edges get in the way.
            tell("place 180 200 600 400")
            pause(0.4)
            guard let box = target()?.bounds else { return }
            // Just inside the edge, where macOS starts a resize.
            let from = CGPoint(x: x == 1 ? box.maxX - 1 : x == 0 ? box.minX + 1 : box.midX,
                               y: y == 1 ? box.maxY - 1 : y == 0 ? box.minY + 1 : box.midY)
            let out = CGVector(dx: x == 1 ? -3 : x == 0 ? 3 : 0, dy: y == 1 ? -3 : y == 0 ? 3 : 0)
            mouse(.mouseMoved, from)
            pause(0.1)
            mouse(.leftMouseDown, from)
            var worst = 0.0
            for step in 1...10 {
                mouse(.leftMouseDragged, CGPoint(x: from.x + out.dx * CGFloat(step), y: from.y + out.dy * CGFloat(step)))
                let began = Date()
                var problem: String?
                repeat {
                    problem = misfit()
                    if problem != nil { pause(0.004) }
                } while problem != nil && Date().timeIntervalSince(began) < 0.5
                if let problem { note("resizing from the \(name), step \(step): \(problem)") }
                worst = max(worst, Date().timeIntervalSince(began))
            }
            mouse(.leftMouseUp, CGPoint(x: from.x + out.dx * 10, y: from.y + out.dy * 10))
            pause(0.6) // so that the next press is not taken as a double click
            let resized = target()?.bounds.size != box.size
            if resized { note(String(format: "resizing from the %@: at most %.0f ms behind", name, worst * 1000)) }
            expect("resizing from the \(name) works with the frame on") { resized && self.isFramed() }
        }
        tell("place 300 260 640 420")
    }

    private func checkOtherApps() {
        // The plan's list: Finder, Safari, another browser, a code editor, an Office app.
        // Opening a file skips most welcome screens.
        let page = output.appendingPathComponent("page.html"), code = output.appendingPathComponent("Example.swift")
        try? "<title>kapis</title><h1>A page</h1>".write(to: page, atomically: true, encoding: .utf8)
        try? "let greeting = \"hello\"\n".write(to: code, atomically: true, encoding: .utf8)
        let apps: [(name: String, id: String, file: String?)] = [
            ("Finder", "com.apple.finder", NSHomeDirectory()), ("Safari", "com.apple.Safari", nil),
            ("TextEdit", "com.apple.TextEdit", "/etc/hosts"), ("Chrome", "com.google.Chrome", page.path),
            ("Firefox", "org.mozilla.firefox", page.path), ("Edge", "com.microsoft.edgemac", page.path),
            ("VS Code", "com.microsoft.VSCode", code.path), ("Xcode", "com.apple.dt.Xcode", code.path),
        ]
        for app in apps {
            guard let url = NSWorkspace.shared.urlForApplication(withBundleIdentifier: app.id) else {
                note("\(app.name) is not installed here")
                continue
            }
            let options = NSWorkspace.OpenConfiguration()
            options.activates = true
            if let file = app.file {
                NSWorkspace.shared.open([URL(fileURLWithPath: file)], withApplicationAt: url, configuration: options)
            } else {
                NSWorkspace.shared.openApplication(at: url, configuration: options)
            }
            var picked: TargetWindow?
            let opened = wait(20) {
                guard NSWorkspace.shared.frontmostApplication?.bundleIdentifier == app.id else { return false }
                picked = self.targetOfFrontApp()
                return picked != nil
            }
            guard opened else {
                let front = NSWorkspace.shared.frontmostApplication?.localizedName ?? "nothing"
                note("\(app.name) did not open a normal window here; \(front) was in front")
                shoot("not-opened-\(app.name.lowercased())")
                NSRunningApplication.runningApplications(withBundleIdentifier: app.id).forEach { $0.forceTerminate() }
                continue
            }
            pause(2)
            expect("\(app.name) gets a frame") {
                // A first-launch dialog may have taken the window's place. Then there should be no frame.
                guard let now = self.targetOfFrontApp() else { return self.panel() == nil }
                return self.isFramed(Shown(id: now.id, pid: 0, layer: 0, bounds: now.bounds, owner: app.name))
            }
            shoot("app-\(app.name.lowercased().replacingOccurrences(of: " ", with: "-"))")
            NSRunningApplication.runningApplications(withBundleIdentifier: app.id).forEach {
                if app.id == "com.apple.finder" { $0.hide() } else { $0.forceTerminate() }
            }
            pause(1)
        }
        tell("activate")
        expect("the frame comes back to the test window") { self.isFramed() }
    }

    private func checkRules() {
        set("isOn", "-bool", "NO")
        restartKapis(frame: "postcard")
        pause(1)
        expect("switched off means no frame", within: 0) { self.panel() == nil }
        set("isOn", "-bool", "YES")
        set("appFrames", "-dict", "com.apple.finder", "-")
        restartKapis(frame: "postcard")
        expect("other apps keep the frame", within: 8) { self.isFramed() }
        NSWorkspace.shared.open(URL(fileURLWithPath: NSHomeDirectory()))
        if wait(10, { self.targetOfFrontApp() != nil && NSWorkspace.shared.frontmostApplication?.bundleIdentifier == "com.apple.finder" }) {
            expect("an app set to no frame has none") { self.panel() == nil }
        } else {
            note("Finder did not come to the front for the rule check")
        }
        NSRunningApplication.runningApplications(withBundleIdentifier: "com.apple.finder").forEach { $0.hide() }
        set("appFrames", "-dict")
        tell("activate")
        expect("the frame returns after the rule check") { self.isFramed() }
    }

    private func checkMissionControl() {
        // With two windows, Mission Control has to move them apart.
        tell("second")
        pause(1)
        let before = describeSystemWindows()
        run("/usr/bin/open", "-a", "Mission Control")
        // The same signs that kapis looks for, on the window list's own names.
        func isOpen() -> Bool {
            shown().contains {
                (18...19).contains($0.layer) && $0.alpha > WindowPicker.minimumAlpha && WindowPicker.missionControlProcesses.contains($0.owner)
                    && $0.bounds.width >= NSScreen.main!.frame.width
            }
        }
        guard wait(6, isOpen) else {
            shoot("mission-control-missing")
            tell("closesecond")
            return note("Mission Control did not open here; the mouse is \(NSEvent.pressedMouseButtons == 0 ? "up" : "down")")
        }
        expect("no frame in Mission Control") { self.panel() == nil }
        pause(1)
        expect("the frame stays away until Mission Control closes", within: 0) { self.panel() == nil }
        shoot("mission-control")
        let during = describeSystemWindows()
        note("system windows, normally: \(before)")
        note("system windows, Mission Control: \(during)")
        run("/usr/bin/open", "-a", "Mission Control")
        expect("Mission Control closes") { !isOpen() }
        pause(1)
        tell("closesecond")
        tell("activate")
        expect("the frame is right after Mission Control") { self.isFramed() }
    }

    private func checkFullScreen() {
        let returned = fullScreenAndBack {
            self.expect("no frame in full screen") { self.panel() == nil }
            self.shoot("full-screen")
        }
        expect("the test window leaves full screen", within: 1) { returned }
        expect("the frame returns after full screen", within: 8) { self.isFramed() }
        shoot("after-full-screen")
    }

    /// Puts the test window in full screen and takes it out again. False when it could not leave.
    /// macOS ignores a request to leave while the window is still entering, and slow machines take their time.
    /// So this waits for the window itself at each step, and never for the clock.
    private func fullScreenAndBack(whileFull: () -> Void = {}) -> Bool {
        let screen = NSScreen.main!.frame.size
        func isFull() -> Bool { target()?.bounds.size == screen }
        tell("activate")
        pause(0.5)
        tell("fullscreen")
        expect("the test window enters full screen", within: 20) { isFull() }
        pause(3)
        whileFull()
        for _ in 1...3 where isFull() {
            tell("fullscreen")
            _ = wait(10) { !isFull() }
        }
        pause(1)
        return !isFull()
    }

    /// Stage 4's pass test: someone new changes the frame, quickly, with only the mouse.
    private func checkMenu() {
        guard CGPreflightPostEventAccess() else { return note("menu checks skipped: this session may not post clicks") }
        // On macOS 26 and later, menu bar items belong to Control Center, which can keep one for a while after its
        // app quits. A first launch has no old item, so wait for ours to go. The new one is ours too.
        func items() -> Set<UInt32> { Set(shown().filter { $0.layer == 25 }.map(\.id)) }
        _ = wait(8) { self.isFramed() }
        pause(2)
        let withKapis = items()
        run("/usr/bin/defaults", "delete", bundleID)
        kapis?.terminate()
        kapis?.waitUntilExit()
        if !wait(10, { items().count < withKapis.count }) { note("the old menu bar item stayed after kapis quit") }
        pause(1)
        let earlier = items()
        startKapis()
        currentFrame = "banig"
        expect("the menu opens by itself the first time", within: 10) { self.menu() != nil }
        expect("a new user starts with Banig") { self.isFramed(by: "banig") }
        pause(0.5)
        shoot("menu-first")

        let began = Date()
        clickMenu(tab: "Nature")
        pause(0.4)
        shoot("menu-nature")
        clickMenu(column: 1, row: 0)
        expect("picking Bamboo changes the frame") { self.isFramed(by: "bamboo") }
        note(String(format: "changing the frame took %.1f seconds", Date().timeIntervalSince(began)))
        shoot("menu-bamboo")
        clickMenu(tab: "Modern")
        pause(0.4)
        clickMenu(column: 2, row: 1)
        expect("picking Denim changes the frame") { self.isFramed(by: "denim") }
        shoot("menu-modern")
        // The switch, at the top right.
        guard let open = menuContent() else { return }
        click(CGPoint(x: open.maxX - 35, y: open.minY + 30))
        expect("the switch turns frames off") { self.panel() == nil }
        shoot("menu-off")
        clickMenu(column: 0, row: 0)
        expect("picking a frame turns them on again") { self.isFramed(by: "mercury") }

        // A choice for this app alone, at the bottom right: open the list, go down one to "No frame", and take it.
        click(CGPoint(x: open.maxX - 50, y: open.maxY - 16 - Self.appLine / 2))
        pause(0.8)
        shoot("menu-app-choices")
        press(125)
        pause(0.2)
        press(36)
        expect("this app can have no frame") { self.panel() == nil }
        pause(0.3)
        shoot("menu-app-none")
        clickMenu(column: 1, row: 0)
        expect("picking a frame now changes this app only") { self.isFramed(by: "glass") }

        press(53) // Escape
        expect("Escape closes the menu") { self.menu() == nil }
        expect("the app you were using is active again") {
            NSWorkspace.shared.frontmostApplication?.processIdentifier == self.testWindow?.processIdentifier
        }

        guard let item = shown().first(where: { $0.layer == 25 && !earlier.contains($0.id) }) else {
            return note("the menu bar item was not found, so it was not clicked")
        }
        let place = CGPoint(x: item.bounds.midX, y: item.bounds.midY)
        click(place)
        expect("the menu bar item opens the menu") { self.menu() != nil }
        pause(0.5)
        click(place)
        expect("the menu bar item closes the menu") { self.menu() == nil }
        pause(0.5)
        click(place)
        expect("it opens again") { self.menu() != nil }
        // Not on the desktop: macOS answers that by moving every window away.
        if let window = target()?.bounds { click(CGPoint(x: window.minX + 60, y: window.maxY - 40)) }
        expect("a click elsewhere closes the menu") { self.menu() == nil }
    }

    /// The open menu's window: ours, wide, and above normal windows.
    private func menu() -> Shown? {
        shown().first { $0.pid == kapis?.processIdentifier && $0.layer > 0 && $0.bounds.width >= 420 && $0.bounds.height > 300 }
    }

    /// The part of the menu inside its border. The arrow, where there is one, is at the top.
    private func menuContent() -> CGRect? {
        menu().map { menu in
            let border = (menu.bounds.width - 420) / 2
            let height: CGFloat = 16 + 28 + 16 + 28 + 12 + 234 + 16 + Self.appLine + 16
            return CGRect(x: menu.bounds.minX + border, y: menu.bounds.maxY - border - height, width: 420, height: height)
        }
    }

    /// About how tall the line for the current app is. The panes are large, so a few points either way do no harm.
    private static let appLine: CGFloat = 22

    private func clickMenu(column: Int, row: Int) {
        guard let menu = menuContent() else { return }
        let width = (420.0 - 32 - 20) / 3
        click(CGPoint(x: menu.minX + 16 + width / 2 + CGFloat(column) * (width + 10),
                      y: menu.maxY - 16 - Self.appLine - 16 - 234 + 56 + CGFloat(row) * 122))
    }

    private func clickMenu(tab name: String) {
        guard let menu = menuContent() else { return }
        let font = NSFont.systemFont(ofSize: NSFont.preferredFont(forTextStyle: .callout).pointSize, weight: .medium)
        var x = menu.minX + 16
        for category in library.categories {
            let width = (category.name as NSString).size(withAttributes: [.font: font]).width + 24
            if category.name == name {
                return click(CGPoint(x: x + width / 2, y: menu.maxY - 16 - Self.appLine - 16 - 234 - 12 - 14))
            }
            x += width + 4
        }
    }

    private func checkLastWindow() {
        tell("activate")
        expect("a frame before the last window closes") { self.isFramed() }
        tell("hide")
        expect("no frame once the window is gone") { self.panel() == nil }
    }

    private func checkCost() {
        guard let kapis else { return }
        pause(3)
        let first = usage(kapis.processIdentifier)
        let seconds = 20.0
        pause(seconds)
        let last = usage(kapis.processIdentifier)
        let share = (last.cpu - first.cpu) / seconds * 100
        let megabytes = Double(last.memory) / 1_048_576
        // What the system call behind each full look costs on this machine, to compare slow machines with fast ones.
        let before = usage(getpid())
        for _ in 0..<50 { _ = shown() }
        note(String(format: "one full look costs %.2f ms on this machine", (usage(getpid()).cpu - before.cpu) * 20))
        note(String(format: "at rest: %.2f%% of one processor core, %.1f MB of memory", share, megabytes))
        expect(String(format: "under 1%% processor use at rest (%.2f%%)", share), within: 0) { share < 1 }
        expect(String(format: "under 80 MB of memory (%.1f MB)", megabytes), within: 0) { megabytes < 80 }
    }

    // MARK: What is on screen

    private func shown() -> [Shown] {
        let list = CGWindowListCopyWindowInfo([.optionOnScreenOnly], kCGNullWindowID) as? [[CFString: Any]] ?? []
        return list.map {
            Shown(id: ($0[kCGWindowNumber] as? NSNumber)?.uint32Value ?? 0,
                  pid: ($0[kCGWindowOwnerPID] as? NSNumber)?.int32Value ?? 0,
                  layer: ($0[kCGWindowLayer] as? NSNumber)?.intValue ?? 0,
                  bounds: CGRect(dictionaryRepresentation: $0[kCGWindowBounds] as! CFDictionary) ?? .zero,
                  owner: $0[kCGWindowOwnerName] as? String ?? "?",
                  alpha: ($0[kCGWindowAlpha] as? NSNumber)?.doubleValue ?? 1)
        }
    }

    private func windows(of process: Process) -> [Shown] {
        shown().filter { $0.pid == process.processIdentifier && $0.layer == 0 && $0.bounds.width > 50 }
    }
    private func panel() -> Shown? { kapis.flatMap { windows(of: $0).first } }
    /// The test app's largest window: its sheet is smaller.
    private func target() -> Shown? {
        testWindow.flatMap { windows(of: $0).max { $0.bounds.width * $0.bounds.height < $1.bounds.width * $1.bounds.height } }
    }

    private func targetOfFrontApp() -> TargetWindow? {
        guard let front = NSWorkspace.shared.frontmostApplication else { return nil }
        let height = NSScreen.screens[0].frame.height
        return WindowPicker.target(
            in: shown().map { WindowInfo(id: $0.id, processID: $0.pid, layer: $0.layer, alpha: $0.alpha, bounds: $0.bounds) },
            activeProcess: front.processIdentifier,
            screens: NSScreen.screens.map { CGRect(x: $0.frame.minX, y: height - $0.frame.maxY, width: $0.frame.width, height: $0.frame.height) })
    }

    private var currentFrame = "postcard"

    private func isFramed(_ window: Shown? = nil, by id: String? = nil, scale: CGFloat = 1) -> Bool {
        misfit(window, by: id, scale: scale) == nil
    }

    /// Nil when the panel is exactly where the layout says, and directly above its window. Otherwise, what is wrong.
    private func misfit(_ window: Shown? = nil, by id: String? = nil, scale: CGFloat = 1) -> String? {
        let all = shown()
        func largest(_ process: Process?) -> Shown? {
            all.filter { $0.pid == process?.processIdentifier && $0.layer == 0 && $0.bounds.width > 50 }
                .max { $0.bounds.width * $0.bounds.height < $1.bounds.width * $1.bounds.height }
        }
        guard let window = window ?? largest(testWindow) else { return "no window" }
        guard let panel = largest(kapis) else {
            // It may exist without being on screen, such as on another Space.
            let hidden = (CGWindowListCopyWindowInfo([.optionAll], kCGNullWindowID) as? [[CFString: Any]] ?? [])
                .filter { ($0[kCGWindowOwnerPID] as? NSNumber)?.int32Value == kapis?.processIdentifier }
                .map { "\($0[kCGWindowNumber] ?? "?") layer \($0[kCGWindowLayer] ?? "?") \(($0[kCGWindowBounds] as? [String: Any])?["Width"] ?? "?") wide" }
            let state = kapis?.isRunning == true ? "running" : "not running"
            let tested = testWindow?.processIdentifier ?? 0
            let front = NSWorkspace.shared.frontmostApplication?.localizedName ?? "nothing"
            let mouse = NSEvent.pressedMouseButtons == 0 ? "up" : "down"
            return "no frame (kapis is \(state), \(front) is in front, the test window is process \(tested), mouse \(mouse), its windows: \(hidden.joined(separator: ", ")))"
        }
        guard let pack = library.frames.first(where: { $0.id == id ?? currentFrame }) else { return "no pack" }
        let layout = FrameLayout(pack: pack, dark: false, windowSize: window.bounds.size, cornerRadius: 20,
                                 scale: scale, pixelsPerPoint: NSScreen.main!.backingScaleFactor)
        let wanted = CGRect(x: window.bounds.minX - layout.left, y: window.bounds.minY - layout.top,
                            width: layout.size.width, height: layout.size.height)
        guard abs(panel.bounds.minX - wanted.minX) <= 1, abs(panel.bounds.minY - wanted.minY) <= 1,
              abs(panel.bounds.maxX - wanted.maxX) <= 1, abs(panel.bounds.maxY - wanted.maxY) <= 1 else {
            return "frame at \(panel.bounds), wanted \(wanted)"
        }
        let order = all.filter { $0.layer == 0 }
        let known = all.map { WindowInfo(id: $0.id, processID: $0.pid, layer: $0.layer, alpha: $0.alpha, bounds: $0.bounds) }
        guard WindowPicker.isInPlace(frame: panel.id, over: TargetWindow(id: window.id, bounds: window.bounds), in: known) else {
            return "order, front to back: " + order.map { "\($0.owner) \($0.id) \($0.bounds)" }.joined(separator: " > ")
        }
        return nil
    }

    private func describeSystemWindows() -> String {
        var counts: [String: Int] = [:]
        for window in shown() where window.pid != kapis?.processIdentifier && window.pid != testWindow?.processIdentifier {
            counts["\(window.owner) layer \(window.layer) \(Int(window.bounds.width))x\(Int(window.bounds.height))", default: 0] += 1
        }
        return counts.map { "\($0.key) ×\($0.value)" }.sorted().joined(separator: "; ")
    }

    // MARK: Tools

    private func expect(_ name: String, within seconds: Double = 3, _ check: @escaping () -> Bool) {
        let began = Date()
        if wait(seconds, check) {
            print(String(format: "PASS  %@ (%.0f ms)", name, Date().timeIntervalSince(began) * 1000))
        } else {
            let detail = misfit() ?? "the frame fits \(target()?.bounds ?? .zero)"
            print("FAIL  \(name): \(detail)")
            print("      kapis says: \(reasons())")
            print("      windows of the test app: " + shown().filter { $0.pid == testWindow?.processIdentifier }
                .map { "\($0.id) layer \($0.layer) alpha \($0.alpha) \($0.bounds)" }.joined(separator: "; "))
            print("      windows above the desktop: " + shown().filter { (1...23).contains($0.layer) }
                .map { "\($0.owner) layer \($0.layer) alpha \($0.alpha) \($0.bounds)" }.joined(separator: "; "))
            failures.append("\(name): \(detail)")
            shoot("fail-\(failures.count)")
        }
        fflush(stdout)
    }

    /// The last few reasons kapis gave for showing or hiding the frame.
    private func reasons() -> String {
        let process = Process(), pipe = Pipe()
        process.executableURL = URL(fileURLWithPath: "/usr/bin/log")
        process.arguments = ["show", "--last", "20s", "--style", "compact", "--predicate", "subsystem == \"\(bundleID)\""]
        process.standardOutput = pipe
        try? process.run()
        let text = String(decoding: pipe.fileHandleForReading.readDataToEndOfFile(), as: UTF8.self)
        return text.split(separator: "\n").filter { $0.contains(bundleID) }.suffix(8)
            .map { "\($0.prefix(23).suffix(12)) \($0.components(separatedBy: "] ").last ?? "")" }.joined(separator: " | ")
    }

    private func wait(_ seconds: Double, _ check: () -> Bool) -> Bool {
        let end = Date().addingTimeInterval(seconds)
        repeat {
            if check() { return true }
            pause(0.01)
        } while Date() < end
        return false
    }

    private func pause(_ seconds: Double) { RunLoop.main.run(until: Date().addingTimeInterval(seconds)) }
    private func note(_ text: String) { notes.append(text) }

    private func startTestWindow() {
        let process = Process()
        process.executableURL = makeTestApp()
        process.arguments = ["window"]
        process.standardInput = testInput
        let results = Pipe()
        process.standardOutput = results
        results.fileHandleForReading.readabilityHandler = { handle in
            let count = String(decoding: handle.availableData, as: UTF8.self).components(separatedBy: "click").count - 1
            DispatchQueue.main.async { MainActor.assumeIsolated { self.clicks += count } }
        }
        try! process.run()
        testWindow = process
        expect("the test window opens", within: 15) { self.target() != nil }
        expect("the test window is active", within: 5) {
            NSWorkspace.shared.frontmostApplication?.processIdentifier == process.processIdentifier
        }
    }

    /// Copies this tool into an app of its own, so that the test window has a name and an identity, as real apps do.
    private func makeTestApp() -> URL {
        let contents = output.appendingPathComponent("Test Window.app/Contents")
        let program = contents.appendingPathComponent("MacOS/TestWindow")
        let info: [String: Any] = ["CFBundleIdentifier": Self.testApp, "CFBundleName": "Test Window",
                                   "CFBundleExecutable": "TestWindow", "CFBundlePackageType": "APPL"]
        try? FileManager.default.removeItem(at: contents)
        try! FileManager.default.createDirectory(at: program.deletingLastPathComponent(), withIntermediateDirectories: true)
        try! FileManager.default.copyItem(at: URL(fileURLWithPath: CommandLine.arguments[0]), to: program)
        (info as NSDictionary).write(to: contents.appendingPathComponent("Info.plist"), atomically: true)
        return program
    }
    private static let testApp = "io.github.devcharuzu.kapis.test-window"

    private func tell(_ command: String) { testInput.fileHandleForWriting.write(Data((command + "\n").utf8)) }

    private func startKapis() {
        let process = Process()
        process.executableURL = app.appendingPathComponent("Contents/MacOS/Kapis")
        try! process.run()
        kapis = process
    }

    private func restartKapis(frame: String, activatesWindow: Bool = true) {
        kapis?.terminate()
        kapis?.waitUntilExit()
        set("frame", "-string", frame)
        currentFrame = frame
        startKapis()
        if activatesWindow { tell("activate") }
    }

    private func set(_ key: String, _ value: String...) { run("/usr/bin/defaults", ["write", bundleID, key] + value) }
    private func run(_ tool: String, _ arguments: String...) { run(tool, arguments) }
    private func run(_ tool: String, _ arguments: [String]) {
        let process = Process()
        process.executableURL = URL(fileURLWithPath: tool)
        process.arguments = arguments
        try? process.run()
        process.waitUntilExit()
    }

    private func shoot(_ name: String) {
        pause(0.3)
        run("/usr/sbin/screencapture", "-x", output.appendingPathComponent("\(name).png").path)
    }

    private func capture(_ name: String) -> NSBitmapImageRep? {
        shoot(name)
        return (try? Data(contentsOf: output.appendingPathComponent("\(name).png"))).flatMap(NSBitmapImageRep.init(data:))
    }

    private func mouse(_ type: CGEventType, _ point: CGPoint) {
        CGEvent(mouseEventSource: nil, mouseType: type, mouseCursorPosition: point, mouseButton: .left)?.post(tap: .cghidEventTap)
    }
    private func press(_ key: CGKeyCode) {
        for down in [true, false] { CGEvent(keyboardEventSource: nil, virtualKey: key, keyDown: down)?.post(tap: .cghidEventTap) }
    }
    private func click(_ point: CGPoint) {
        mouse(.mouseMoved, point)
        pause(0.1)
        mouse(.leftMouseDown, point)
        pause(0.05)
        mouse(.leftMouseUp, point)
    }

    private func usage(_ pid: Int32) -> (cpu: Double, memory: UInt64) {
        var info = rusage_info_v4()
        _ = withUnsafeMutablePointer(to: &info) {
            $0.withMemoryRebound(to: rusage_info_t?.self, capacity: 1) { proc_pid_rusage(pid, RUSAGE_INFO_V4, $0) }
        }
        var base = mach_timebase_info_data_t()
        mach_timebase_info(&base)
        let ticks = Double(info.ri_user_time + info.ri_system_time)
        return (ticks * Double(base.numer) / Double(base.denom) / 1e9, info.ri_phys_footprint)
    }
}

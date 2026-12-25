import AppKit
import KapisCore
import SwiftUI
import XCTest
@testable import KapisUI

@MainActor
final class DrawingTests: XCTestCase {
    private static let framesFolder = URL(fileURLWithPath: #filePath)
        .deletingLastPathComponent().deletingLastPathComponent().deletingLastPathComponent()
        .appendingPathComponent("Frames")
    private var suite = ""

    private func model() -> AppModel {
        suite = "kapis-tests-\(UUID().uuidString)"
        return AppModel(defaults: UserDefaults(suiteName: suite)!, builtInFolder: Self.framesFolder,
                        userFolder: FileManager.default.temporaryDirectory.appendingPathComponent(suite))
    }

    override func tearDown() {
        UserDefaults().removePersistentDomain(forName: suite)
        super.tearDown()
    }

    /// Set KAPIS_SNAPSHOTS to a folder to keep the pictures.
    private func save(_ image: NSBitmapImageRep, _ name: String) throws {
        guard let folder = ProcessInfo.processInfo.environment["KAPIS_SNAPSHOTS"] else { return }
        try FileManager.default.createDirectory(atPath: folder, withIntermediateDirectories: true)
        try image.representation(using: .png, properties: [:])!.write(to: URL(fileURLWithPath: "\(folder)/\(name).png"))
    }

    func testEveryPictureInEveryPackDecodes() {
        for pack in model().library.frames {
            for art in [pack.light, pack.dark].compactMap({ $0 }) {
                for image in art.corners + art.edges.values.flatMap({ $0 }) + art.overlays.map(\.image) {
                    let picture = PictureStore.shared.picture(for: image)
                    XCTAssertEqual(picture?.width, image.pixelWidth, image.url.path)
                    XCTAssertEqual(picture?.height, image.pixelHeight, image.url.path)
                }
            }
        }
    }

    /// The layers on screen and the previews are drawn by different code, so check that they agree.
    func testLayersMatchThePreviewDrawing() throws {
        for pack in model().library.frames {
            let layout = FrameLayout(pack: pack, dark: false, windowSize: CGSize(width: 420, height: 300),
                                     cornerRadius: 20, pixelsPerPoint: 2)
            let layers = FrameLayers()
            layers.root.frame = CGRect(origin: .zero, size: layout.size)
            layers.draw(layout, style: pack.style, pixelsPerPoint: 2)
            let live = try bitmap(layout.size) { layers.root.render(in: $0) }
            let preview = try bitmap(layout.size) { FramePreview.draw(layout, in: $0, store: .shared) }
            try save(live, "layers-\(pack.id)")

            var different = 0
            var painted = 0
            for x in stride(from: 2, to: live.pixelsWide, by: 5) {
                for y in stride(from: 2, to: live.pixelsHigh, by: 5) {
                    let a = live.colorAt(x: x, y: y)!, b = preview.colorAt(x: x, y: y)!
                    if b.alphaComponent > 0.5 { painted += 1 }
                    if abs(a.alphaComponent - b.alphaComponent) > 0.3 { different += 1 }
                }
            }
            XCTAssertGreaterThan(painted, 500, pack.id)
            XCTAssertLessThan(Double(different) / Double(painted), 0.03, pack.id)
            let middle = live.colorAt(x: Int(layout.window.midX * 2), y: Int(layout.window.midY * 2))!
            XCTAssertEqual(middle.alphaComponent, 0, "\(pack.id) must leave the window clear")
        }
    }

    private func bitmap(_ size: CGSize, _ draw: (CGContext) -> Void) throws -> NSBitmapImageRep {
        let image = try XCTUnwrap(NSBitmapImageRep(
            bitmapDataPlanes: nil, pixelsWide: Int(size.width * 2), pixelsHigh: Int(size.height * 2),
            bitsPerSample: 8, samplesPerPixel: 4, hasAlpha: true, isPlanar: false,
            colorSpaceName: .deviceRGB, bytesPerRow: 0, bitsPerPixel: 0))
        let context = try XCTUnwrap(NSGraphicsContext(bitmapImageRep: image)).cgContext
        context.scaleBy(x: 2, y: 2)
        draw(context)
        return image
    }

    func testMenuAndSettingsDrawInLightAndDark() throws {
        let model = model()
        model.currentApp = .init(bundleID: "com.apple.Safari", name: "Safari")
        model.rules.apps = ["com.apple.finder": .noFrame, "com.apple.TextEdit": .frame("lace")]
        for appearance in [NSAppearance.Name.aqua, .darkAqua] {
            let name = appearance == .aqua ? "light" : "dark"
            NSApplication.shared.appearance = NSAppearance(named: appearance)
            defer { NSApplication.shared.appearance = nil }
            for category in model.library.categories {
                // Opens on the category of the frame in use, so this visits every tab.
                model.rules.defaultFrame = category.frames[1].id
                let menu = try picture(MenuView(model: model, addFrame: {}, openSettings: {}), appearance)
                XCTAssertEqual(menu.size.width, MenuView.width)
                XCTAssertLessThan(menu.size.height, 460, "short enough for the smallest Mac screen")
                try save(menu, "menu-\(category.name.lowercased())-\(name)")
            }
            model.rules.isOn = false
            try save(picture(MenuView(model: model, addFrame: {}, openSettings: {}), appearance), "menu-off-\(name)")
            model.rules.isOn = true
            try save(picture(SettingsView(model: model).frame(width: 440, height: 620), appearance), "settings-\(name)")
        }
    }

    /// People should notice a problem without it hiding anything else.
    func testALongMessageStillFits() throws {
        let model = model()
        model.addFrame(from: Self.framesFolder.deletingLastPathComponent())
        XCTAssertNotNil(model.message)
        try save(picture(MenuView(model: model, addFrame: {}, openSettings: {}), .aqua), "menu-message")
    }

    /// Opening every tab must not keep full-size pictures of every frame.
    func testPreviewsAreSmall() {
        let pack = model().library.frames[0]
        let image = FramePreview.image(of: pack, dark: false, size: CGSize(width: 104, height: 70))
        XCTAssertEqual(image.representations.map(\.pixelsWide), [208])
        XCTAssertTrue(image === FramePreview.image(of: pack, dark: false, size: CGSize(width: 104, height: 70)))
    }

    private func picture(_ view: some View, _ appearance: NSAppearance.Name) throws -> NSBitmapImageRep {
        let host = NSHostingView(rootView: view.background(Color(nsColor: .windowBackgroundColor)))
        let window = NSWindow(contentRect: CGRect(origin: .zero, size: host.fittingSize), styleMask: [.borderless],
                              backing: .buffered, defer: false)
        window.appearance = NSAppearance(named: appearance)
        window.contentView = host
        window.layoutIfNeeded()
        RunLoop.main.run(until: Date().addingTimeInterval(0.3))
        XCTAssertGreaterThan(host.bounds.width, 100)
        let image = try XCTUnwrap(host.bitmapImageRepForCachingDisplay(in: host.bounds))
        NSAppearance(named: appearance)!.performAsCurrentDrawingAppearance {
            host.cacheDisplay(in: host.bounds, to: image)
        }
        return image
    }

    /// The quick check must notice the same changes as a full look.
    func testAGlanceNoticesMovesAndNewWindows() {
        NSApplication.shared.setActivationPolicy(.accessory)
        func open(_ x: CGFloat) -> NSWindow {
            let window = NSWindow(contentRect: CGRect(x: x, y: 200, width: 300, height: 200), styleMask: [.titled],
                                  backing: .buffered, defer: false)
            window.isReleasedWhenClosed = false
            window.orderFrontRegardless()
            return window
        }
        func settle() { RunLoop.main.run(until: Date().addingTimeInterval(0.3)) }
        let window = open(200)
        settle()
        let id = UInt32(window.windowNumber)
        let first = WindowList.glance(at: [id])
        XCTAssertTrue(first.order.contains(id))
        XCTAssertEqual(first.places, WindowList.read().filter { $0.id == id }.map(\.bounds))
        XCTAssertEqual(WindowList.glance(at: [id]), first)

        window.setFrameOrigin(CGPoint(x: 260, y: 200))
        settle()
        let moved = WindowList.glance(at: [id])
        XCTAssertNotEqual(moved.places, first.places)
        let another = open(500)
        settle()
        XCTAssertNotEqual(WindowList.glance(at: [id]).order, moved.order)
        another.close()
        window.close()
    }

    func testTheLitPaneIsTheFrameOnTheWindowInFront() {
        let model = model()
        model.currentApp = .init(bundleID: "quiet", name: "Quiet")
        XCTAssertEqual(model.frameInUse, "banig")
        model.rules.apps["quiet"] = .noFrame
        XCTAssertNil(model.frameInUse)
        model.choose("neon")
        XCTAssertEqual(model.frameInUse, "neon")
        model.currentApp = .init(bundleID: "other", name: "Other")
        XCTAssertEqual(model.frameInUse, "banig")
    }

    func testChoicesAreSaved() {
        let first = model()
        XCTAssertTrue(first.isFirstLaunch)
        first.rules.defaultFrame = "bloom"
        first.rules.apps["com.apple.finder"] = .noFrame
        first.isThin = true
        let second = AppModel(defaults: UserDefaults(suiteName: suite)!, builtInFolder: Self.framesFolder,
                              userFolder: first.library.userFolder)
        XCTAssertFalse(second.isFirstLaunch)
        XCTAssertEqual(second.rules, first.rules)
        XCTAssertTrue(second.isThin)
        XCTAssertNil(second.frame(for: "com.apple.finder"))
        XCTAssertEqual(second.frame(for: "com.apple.Safari")?.id, "bloom")
    }

    func testABadFrameShowsAMessageAndChangesNothing() {
        let model = model()
        model.addFrame(from: FileManager.default.temporaryDirectory.appendingPathComponent("no-such-frame"))
        XCTAssertEqual(model.message, "“no-such-frame” was not added. This folder has no frame.json file.")
        XCTAssertEqual(model.rules.defaultFrame, "banig")
        XCTAssertEqual(model.library.problems, [])
    }
}

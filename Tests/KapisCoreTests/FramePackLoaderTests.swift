import XCTest
#if canImport(CoreGraphics)
import CoreGraphics
#endif
@testable import KapisCore

final class FramePackLoaderTests: XCTestCase {
    func testLoadsAPackAndFillsInDefaults() throws {
        let pack = try PackBuilder().load()
        XCTAssertEqual(pack.thickness, 20)
        XCTAssertEqual(pack.edgeFit, .repeat)
        XCTAssertNil(pack.dark)
        XCTAssertEqual(pack.light.corners[0].size, CGSize(width: 40, height: 40))
        XCTAssertEqual(pack.files, ["across.png", "corner.png", "down.png", "frame.json"])
    }

    func testReadsTheExampleFromThePlan() throws {
        let pack = try PackBuilder()
        try pack.png("moon.png", 136, 136)
        pack.json["overlays"] = [["image": "moon.png", "anchor": "top-right", "x": 2, "y": -4] as [String: Any]]
        pack.json["dark"] = NSNull()
        XCTAssertEqual(try pack.load().light.overlays.first?.offset, CGPoint(x: 2, y: -4))
    }

    /// Follows docs/make-your-own-frame.md to the letter: its example, at the sizes in its table.
    func testTheGuideExampleWorks() throws {
        let guide = try String(contentsOf: framesFolder.deletingLastPathComponent()
            .appendingPathComponent("docs/make-your-own-frame.md"), encoding: .utf8)
        let example = try XCTUnwrap(guide.components(separatedBy: "```json\n").dropFirst().first?
            .components(separatedBy: "```").first)
        let builder = try PackBuilder()
        for corner in ["top-left", "top-right", "bottom-right", "bottom-left"] { try builder.png("\(corner).png", 160, 160) }
        for edge in ["top", "bottom"] { try builder.png("\(edge).png", 16, 80) }
        for edge in ["left", "right"] { try builder.png("\(edge).png", 80, 16) }
        try Data(example.utf8).write(to: builder.folder.appendingPathComponent("frame.json"))
        XCTAssertEqual(try FramePackLoader.load(builder.folder).name, "My Frame")
    }

    func testDarkVersionReplacesOnlyWhatItNames() throws {
        let builder = try PackBuilder()
        try builder.png("night.png", 80, 80)
        builder.json["dark"] = ["corners": Array(repeating: "night.png", count: 4)]
        let pack = try builder.load()
        XCTAssertEqual(pack.art(dark: true).corners[0].url.lastPathComponent, "night.png")
        XCTAssertEqual(pack.art(dark: true).edges, pack.light.edges)
        XCTAssertEqual(pack.art(dark: false), pack.light)
    }

    func testBrokenManifestsExplainThemselves() throws {
        let builder = try PackBuilder()
        let file = builder.folder.appendingPathComponent("frame.json")
        func message(_ text: String) throws -> String {
            try Data(text.utf8).write(to: file)
            do { _ = try FramePackLoader.load(builder.folder); return "" } catch { return error.localizedDescription }
        }
        XCTAssertTrue(try message("{ \"format\": 1, ").contains("missing comma, quote or bracket"))
        XCTAssertTrue(try message("{ \"format\": 1, \"id\": \"a\" }").contains("“name” is missing"))
        XCTAssertTrue(try message("{ \"format\": \"one\" }").contains("“format” has the wrong kind of value"))
        XCTAssertTrue(try message("[]").contains("frame.json could not be read"))
        try FileManager.default.removeItem(at: file)
        XCTAssertThrowsError(try FramePackLoader.load(builder.folder)) {
            XCTAssertEqual($0 as? FramePackError, .noManifest)
        }
    }

    func testRejectsBadSettings() throws {
        func fails(_ key: String, _ value: Any, file: StaticString = #filePath, line: UInt = #line) throws {
            let builder = try PackBuilder()
            builder.json[key] = value
            builder.assertFails({ _ in true }, file: file, line: line)
        }
        try fails("format", 2)
        try fails("id", "../evil")
        try fails("id", "Has Spaces")
        try fails("id", "")
        try fails("name", "  ")
        try fails("category", " ")
        try fails("category", "A category name that goes on and on")
        try fails("thickness", 0)
        try fails("thickness", 500)
        try fails("style", "glitter")
        try fails("corners", ["corner.png"])
        try fails("lining", ["color": "red", "width": 2])
        try fails("lining", ["color": "#FF0000", "width": 99])
    }

    func testRejectsPathsThatLeaveTheFolder() throws {
        for name in ["../corner.png", "/etc/hosts", "a/../../b.png", "..", "", "a//b.png", "a\\b.png"] {
            let builder = try PackBuilder()
            builder.json["corners"] = Array(repeating: name, count: 4)
            builder.assertFails { $0 == .outsideFolder(name) }
        }
    }

    func testRejectsALinkToAnotherFolder() throws {
        let builder = try PackBuilder()
        let secret = builder.folder.deletingLastPathComponent().appendingPathComponent("secret.png")
        try FileManager.default.copyItem(at: builder.folder.appendingPathComponent("corner.png"), to: secret)
        try FileManager.default.createSymbolicLink(
            at: builder.folder.appendingPathComponent("link.png"), withDestinationURL: secret)
        builder.json["corners"] = Array(repeating: "link.png", count: 4)
        builder.assertFails { $0 == .outsideFolder("link.png") }
    }

    func testRejectsBadPictures() throws {
        let missing = try PackBuilder()
        missing.json["corners"] = Array(repeating: "gone.png", count: 4)
        missing.assertFails { $0 == .missingFile("gone.png") }

        let text = try PackBuilder()
        try Data(repeating: 65, count: 100).write(to: text.folder.appendingPathComponent("corner.png"))
        text.assertFails { $0 == .notPNG("corner.png") }

        let huge = try PackBuilder()
        try Data(count: 5 * 1024 * 1024 + 1).write(to: huge.folder.appendingPathComponent("corner.png"))
        huge.assertFails { $0 == .tooLarge("corner.png") }

        let bomb = try PackBuilder()
        try bomb.png("across.png", 60_000, 40)
        bomb.assertFails { if case .badImageSize = $0 { return true } else { return false } }

        let thin = try PackBuilder()
        try thin.png("across.png", 60, 38)
        thin.assertFails { $0.localizedDescription.contains("40 pixels tall") }

        let wideCorner = try PackBuilder()
        try wideCorner.png("corner.png", 122, 80)
        wideCorner.assertFails { $0.localizedDescription.contains("40 to 120 pixels") }
    }

    func testOverlayLimits() throws {
        func load(_ anchor: String, _ x: Double, _ y: Double) throws -> FramePack {
            let builder = try PackBuilder()
            try builder.png("star.png", 60, 60) // 30 points
            builder.json["overlays"] = [["image": "star.png", "anchor": anchor, "x": x, "y": y] as [String: Any]]
            return try builder.load()
        }
        XCTAssertNoThrow(try load("top-right", -25, 25)) // reaches exactly 40 points in
        XCTAssertThrowsError(try load("top-right", -26, 26))
        XCTAssertNoThrow(try load("bottom", 0, -25))
        XCTAssertThrowsError(try load("bottom", 0, -30))
        XCTAssertThrowsError(try load("top-left", 0, 0), "covers the window buttons")
        XCTAssertNoThrow(try load("top-left", -15, -15))
        XCTAssertThrowsError(try load("right", 900, 0), "nowhere near the window")
    }
}

final class FrameLibraryTests: XCTestCase {
    private func library() throws -> FrameLibrary {
        let user = FileManager.default.temporaryDirectory.appendingPathComponent("kapis-user-\(UUID().uuidString)")
        return FrameLibrary(builtInFolder: framesFolder, userFolder: user)
    }

    func testStarterFramesAllLoadInOrder() throws {
        let library = try library()
        XCTAssertEqual(library.problems, [])
        XCTAssertEqual(library.categories.map(\.name), ["Filipino", "Modern", "Classic", "Playful", "Nature"])
        XCTAssertEqual(library.categories.flatMap(\.frames).map(\.id), FrameLibrary.builtInOrder)
        for category in library.categories {
            // The menu shows six without scrolling.
            XCTAssertTrue((5...6).contains(category.frames.count), category.name)
        }
    }

    func testAddCopiesOnlyTheFilesItUses() throws {
        var library = try library()
        let builder = try PackBuilder()
        _ = try builder.load()
        try Data("#!/bin/sh".utf8).write(to: builder.folder.appendingPathComponent("run.sh"))
        try library.add(builder.folder)
        XCTAssertEqual(library.frames.last?.id, "test")
        let installed = try FileManager.default.contentsOfDirectory(
            atPath: library.userFolder.appendingPathComponent("test").path)
        XCTAssertEqual(installed.sorted(), ["across.png", "corner.png", "down.png", "frame.json"])
        XCTAssertEqual(try FileManager.default.contentsOfDirectory(atPath: library.userFolder.path), ["test"])

        // Adding again replaces it, and picking the installed folder itself must not erase it.
        builder.json["name"] = "Renamed"
        _ = try builder.load()
        try library.add(builder.folder)
        XCTAssertEqual(library.frames.last?.name, "Renamed")
        try library.add(library.userFolder.appendingPathComponent("test"))
        XCTAssertEqual(library.frames.filter { $0.id == "test" }.count, 1)

        try library.remove("test", discard: FileManager.default.removeItem)
        XCTAssertFalse(library.frames.contains { $0.id == "test" })
        try library.remove("banig") { _ in XCTFail("built-in frames cannot be removed") }
        XCTAssertTrue(library.frames.contains { $0.id == "banig" })
    }

    func testAddedFramesJoinACategoryOrGoUnderMore() throws {
        var library = try library()
        for (id, category) in [("a", "modern"), ("b", "Spooky"), ("c", nil)] {
            let builder = try PackBuilder()
            builder.json["id"] = id
            builder.json["category"] = category
            _ = try builder.load()
            try library.add(builder.folder)
        }
        XCTAssertEqual(library.categories.map(\.name), ["Filipino", "Modern", "Classic", "Playful", "Nature", "Spooky", "More"])
        XCTAssertEqual(library.categories[1].frames.last?.id, "a")
    }

    func testAPackCannotReplaceABuiltInFrame() throws {
        var library = try library()
        let builder = try PackBuilder()
        builder.json["id"] = "banig"
        _ = try builder.load()
        XCTAssertThrowsError(try library.add(builder.folder)) { XCTAssertEqual($0 as? FramePackError, .idTaken("banig")) }
    }

    func testABrokenPackIsReportedAndTheRestStillLoad() throws {
        var library = try library()
        let broken = library.userFolder.appendingPathComponent("broken")
        try FileManager.default.createDirectory(at: broken, withIntermediateDirectories: true)
        try Data("{".utf8).write(to: broken.appendingPathComponent("frame.json"))
        library.reload()
        XCTAssertEqual(library.frames.count, FrameLibrary.builtInOrder.count)
        XCTAssertEqual(library.problems.map { $0.folder.lastPathComponent }, ["broken"])
    }
}

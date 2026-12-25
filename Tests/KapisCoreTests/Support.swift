import Foundation
import XCTest
@testable import KapisCore

let framesFolder = URL(fileURLWithPath: #filePath)
    .deletingLastPathComponent().deletingLastPathComponent().deletingLastPathComponent()
    .appendingPathComponent("Frames")

/// Builds frame folders on disk, so tests go through the same reading code as real packs.
final class PackBuilder {
    let folder: URL
    var json: [String: Any] = [
        "format": 1, "id": "test", "name": "Test", "style": "smooth", "thickness": 20,
        "corners": ["corner.png", "corner.png", "corner.png", "corner.png"],
        "edges": ["top": "across.png", "right": "down.png", "bottom": "across.png", "left": "down.png"],
    ]

    init(_ name: String = "test") throws {
        folder = FileManager.default.temporaryDirectory
            .appendingPathComponent("kapis-tests-\(UUID().uuidString)").appendingPathComponent(name)
        try FileManager.default.createDirectory(at: folder, withIntermediateDirectories: true)
        try png("corner.png", 80, 80)
        try png("across.png", 60, 40)
        try png("down.png", 40, 60)
    }

    /// Only the header matters to KapisCore, which never decodes pictures.
    func png(_ name: String, _ width: Int, _ height: Int) throws {
        var bytes: [UInt8] = [0x89, 0x50, 0x4E, 0x47, 0x0D, 0x0A, 0x1A, 0x0A, 0, 0, 0, 13] + Array("IHDR".utf8)
        for number in [width, height] {
            bytes += (0..<4).reversed().map { UInt8((number >> ($0 * 8)) & 0xFF) }
        }
        try Data(bytes + [8, 6, 0, 0, 0]).write(to: folder.appendingPathComponent(name))
    }

    func load() throws -> FramePack {
        try JSONSerialization.data(withJSONObject: json).write(to: folder.appendingPathComponent("frame.json"))
        return try FramePackLoader.load(folder)
    }

    func assertFails(_ check: (FramePackError) -> Bool, file: StaticString = #filePath, line: UInt = #line) {
        XCTAssertThrowsError(try load(), file: file, line: line) { error in
            guard let error = error as? FramePackError else { return XCTFail("\(error)", file: file, line: line) }
            XCTAssertTrue(check(error), error.localizedDescription, file: file, line: line)
        }
    }
}

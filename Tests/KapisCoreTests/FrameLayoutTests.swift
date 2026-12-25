import XCTest
#if canImport(CoreGraphics)
import CoreGraphics
#endif
@testable import KapisCore

final class FrameLayoutTests: XCTestCase {
    private func starters() -> [FramePack] {
        FrameLibrary(builtInFolder: framesFolder, userFolder: URL(fileURLWithPath: "/nonexistent")).frames
    }

    /// Stage 2's pass test: no gaps or cut tiles, from the smallest window to the largest.
    func testEveryStarterFrameTilesWithoutGapsAtEverySize() {
        let packs = starters()
        XCTAssertEqual(packs.count, FrameLibrary.builtInOrder.count)
        var sizes = [FrameLayout.minimumWindow, CGSize(width: 5120, height: 2880), CGSize(width: 801.5, height: 603.5)]
        for step in 0..<140 { sizes.append(CGSize(width: 160 + step * 13, height: 120 + step * 7)) }

        for pack in packs {
            for size in sizes {
                for scale in [1, FrameLayout.thinScale] {
                    for density in [CGFloat(1), 2] {
                        let layout = FrameLayout(pack: pack, dark: false, windowSize: size, cornerRadius: 20,
                                                 scale: scale, pixelsPerPoint: density)
                        check(layout, pack, scale, density, "\(pack.id) \(size) ×\(scale) @\(density)")
                    }
                }
            }
        }
    }

    private func check(_ layout: FrameLayout, _ pack: FramePack, _ scale: CGFloat, _ density: CGFloat, _ label: String) {
        for side in FrameSide.allCases {
            let pieces = layout.edges[side]!
            func start(_ r: CGRect) -> CGFloat { side.isHorizontal ? r.minX : r.minY }
            func end(_ r: CGRect) -> CGFloat { side.isHorizontal ? r.maxX : r.maxY }
            let (first, last): (Int, Int) = [.top: (0, 1), .right: (1, 2), .bottom: (3, 2), .left: (0, 3)][side]!

            var position = end(layout.corners[first].rect)
            for piece in pieces {
                XCTAssertEqual(start(piece.rect), position, accuracy: 0.001, "gap on \(side): \(label)")
                position = end(piece.rect)
                let pixels = position * density
                XCTAssertEqual(pixels, pixels.rounded(), accuracy: 0.001, "blurry join on \(side): \(label)")
                XCTAssertGreaterThan(end(piece.rect), start(piece.rect), label)

                let natural = (side.isHorizontal ? piece.image.size.width : piece.image.size.height) * scale
                let drawn = end(piece.rect) - start(piece.rect)
                if pack.style == .pixel, !piece.fillsJoin {
                    XCTAssertEqual(drawn, natural, accuracy: 0.501, "stretched pixels on \(side): \(label)")
                }
                XCTAssertFalse(piece.rect.overlaps(layout.window), "covers the window on \(side): \(label)")
            }
            XCTAssertEqual(position, start(layout.corners[last].rect), accuracy: 0.001, "gap before corner on \(side): \(label)")
        }
        XCTAssertTrue(CGRect(origin: .zero, size: layout.size).insetBy(dx: -0.01, dy: -0.01)
            .contains(layout.overlays.map(\.rect).reduce(layout.window) { $0.union($1) }), label)
    }

    func testTilesOnlyStretchSlightlyOnNormalWindows() {
        for pack in starters() where pack.style == .smooth && pack.edgeFit == .repeat {
            let layout = FrameLayout(pack: pack, dark: false, windowSize: CGSize(width: 900, height: 640),
                                     cornerRadius: 20, pixelsPerPoint: 2)
            for piece in layout.edges[.top]! {
                XCTAssertEqual(piece.rect.width / piece.image.size.width, 1, accuracy: 0.06, pack.id)
            }
        }
    }

    func testTheThinSizeKeepsPixelArtOnWholePixels() {
        let bloom = starters().first { $0.id == "bloom" }!
        for density in [CGFloat(1), 2] {
            let layout = FrameLayout(pack: bloom, dark: false, windowSize: CGSize(width: 800, height: 600),
                                     cornerRadius: 20, scale: FrameLayout.thinScale, pixelsPerPoint: density)
            XCTAssertEqual(layout.top, 33) // 11 art pixels of 3 points
            XCTAssertEqual(layout.corners[0].rect.width, 45)
        }
    }

    func testOverlaysMakeRoomForThemselvesAndSitOnTheRightCorner() {
        let night = starters().first { $0.id == "nightlight" }!
        let layout = FrameLayout(pack: night, dark: false, windowSize: CGSize(width: 560, height: 340),
                                 cornerRadius: 20, pixelsPerPoint: 2)
        XCTAssertEqual(layout.overlays.count, 2)
        let moon = layout.overlays[0].rect
        XCTAssertEqual(moon.midX, layout.window.maxX + 2)
        XCTAssertEqual(moon.midY, layout.window.minY - 4)
        XCTAssertEqual(layout.top, 38) // the moon rises 2 points above the 36-point frame
        XCTAssertEqual(layout.left, 36)
    }

    func testOverlaysStepAsideOnTinyWindows() throws {
        let builder = try PackBuilder()
        try builder.png("banner.png", 240, 40)
        builder.json["overlays"] = [["image": "banner.png", "anchor": "top"] as [String: Any]]
        let pack = try builder.load()
        func overlays(_ width: CGFloat) -> Int {
            FrameLayout(pack: pack, dark: false, windowSize: CGSize(width: width, height: 300),
                        cornerRadius: 10, pixelsPerPoint: 2).overlays.count
        }
        XCTAssertEqual(overlays(900), 1)
        XCTAssertEqual(overlays(200), 0, "it would cover the window buttons")
    }

    func testStretchUsesOnePicture() throws {
        let builder = try PackBuilder()
        builder.json["edgeFit"] = "stretch"
        let layout = FrameLayout(pack: try builder.load(), dark: false, windowSize: CGSize(width: 500, height: 400),
                                 cornerRadius: 10, pixelsPerPoint: 2)
        XCTAssertEqual(layout.edges[.top]!.count, 1)
        XCTAssertEqual(layout.edges[.top]![0].rect, CGRect(x: 40, y: 0, width: 460, height: 20))
    }

    func testCornerRadiusForEachVersion() {
        XCTAssertEqual([14, 15, 16, 26, 27, 28].map(WindowCorners.radius), [10, 10, 26, 26, 20, 20])
    }
}

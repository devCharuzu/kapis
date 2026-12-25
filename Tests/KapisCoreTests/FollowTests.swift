import XCTest
#if canImport(CoreGraphics)
import CoreGraphics
#endif
@testable import KapisCore

final class WindowPickerTests: XCTestCase {
    private let screen = CGRect(x: 0, y: 0, width: 1440, height: 900)

    private func window(_ id: UInt32, _ x: CGFloat, _ y: CGFloat, _ w: CGFloat, _ h: CGFloat,
                        pid: Int32 = 1, layer: Int = 0, alpha: Double = 1) -> WindowInfo {
        WindowInfo(id: id, processID: pid, layer: layer, alpha: alpha, bounds: CGRect(x: x, y: y, width: w, height: h))
    }
    private func pick(_ windows: [WindowInfo], screens: [CGRect]? = nil) -> UInt32? {
        WindowPicker.target(in: windows, activeProcess: 1, screens: screens ?? [screen])?.id
    }

    func testTakesTheFrontWindowOfTheActiveApp() {
        XCTAssertEqual(pick([window(9, 0, 50, 400, 300, pid: 2), window(1, 100, 100, 500, 400), window(2, 0, 50, 500, 400)]), 1)
        XCTAssertNil(pick([window(9, 0, 50, 400, 300, pid: 2)]))
    }

    func testSkipsPopupsPaletteAndInvisibleWindows() {
        XCTAssertEqual(pick([
            window(1, 0, 0, 1440, 24, layer: 25),      // menu bar item
            window(2, 200, 200, 400, 225, layer: 3),   // picture-in-picture video
            window(3, 200, 200, 80, 30),               // tooltip
            window(4, 0, 0, 800, 600, alpha: 0),       // hidden helper
            window(5, 100, 100, 700, 500),
        ]), 5)
    }

    func testASheetFramesItsParent() {
        let parent = window(2, 100, 100, 800, 600)
        XCTAssertEqual(pick([window(1, 300, 200, 400, 300), parent]), 2)
        XCTAssertEqual(pick([window(1, 340, 200, 400, 300), parent]), 1, "off centre, so its own window")
        XCTAssertEqual(pick([window(1, 300, 600, 400, 300), parent]), 1, "hangs outside, so its own window")
    }

    func testNoFrameInFullScreenOrSplitView() {
        XCTAssertNil(pick([window(1, 0, 0, 1440, 900)]))
        XCTAssertNil(pick([window(1, 0, 0, 720, 900)]), "left half of split view")
        XCTAssertNil(pick([window(1, 0, 25, 1440, 875)]), "no room on any side")
        XCTAssertEqual(pick([window(1, 0, 25, 720, 875)]), 1, "tiled beside another window: the inner side still shows")
        XCTAssertEqual(pick([window(1, 0, 25, 1440, 800)]), 1, "the Dock leaves room below")
    }

    func testMissionControlIsRecognised() {
        let names: [Int32: String] = [7: "Dock", 8: "WindowManager", 9: "Drawing App"]
        func isOpen(_ windows: [WindowInfo]) -> Bool {
            WindowPicker.isMissionControlOpen(in: windows, screens: [screen]) { names[$0] }
        }
        func cover(_ pid: Int32, _ layer: Int, width: CGFloat = 1440) -> WindowInfo {
            window(1, 0, 0, width, 900, pid: pid, layer: layer)
        }
        // As listed by macOS 15.8 and 26.7, then by 27.0.
        XCTAssertFalse(isOpen([cover(7, 20)]))
        XCTAssertTrue(isOpen([cover(7, 18), cover(7, 20)]))
        XCTAssertFalse(isOpen([cover(7, 20), cover(8, -2_147_483_624)]))
        XCTAssertTrue(isOpen([cover(8, 19), cover(7, 20), cover(8, -2_147_483_624)]))

        let leftBehind = window(1, 0, 0, 1440, 900, pid: 7, layer: 18, alpha: 0)
        XCTAssertFalse(isOpen([leftBehind, cover(7, 20)]), "still listed, but not to be seen")
        XCTAssertFalse(isOpen([cover(9, 19)]), "another app's overlay")
        XCTAssertFalse(isOpen([cover(8, 19, width: 200)]), "too small")
    }

    func testAFrameMayHaveOnlySheetsBetweenItAndItsWindow() {
        let frame = window(1, 0, 0, 900, 700, pid: 5), sheet = window(2, 200, 200, 300, 200), parent = window(3, 50, 50, 800, 600)
        let other = window(4, 0, 0, 300, 300, pid: 8)
        func isInPlace(_ windows: [WindowInfo]) -> Bool {
            WindowPicker.isInPlace(frame: 1, over: TargetWindow(id: 3, bounds: parent.bounds), in: windows)
        }
        XCTAssertTrue(isInPlace([frame, parent, other]))
        XCTAssertTrue(isInPlace([frame, sheet, parent]))
        XCTAssertFalse(isInPlace([frame, other, parent]))
        XCTAssertFalse(isInPlace([parent, frame]))
        XCTAssertFalse(isInPlace([parent]))
    }

    func testLooksPastAnEmptyWindowLeftFromFullScreen() {
        XCTAssertEqual(pick([window(1, 0, 0, 1440, 900), window(2, 200, 200, 640, 400)]), 2)
        XCTAssertNil(pick([window(1, 520, 300, 400, 300), window(2, 0, 0, 1440, 900)]), "a sheet in full screen")
    }

    func testFullScreenOnASecondDisplay() {
        let second = CGRect(x: 1440, y: -200, width: 1920, height: 1080)
        XCTAssertNil(pick([window(1, 1440, -200, 1920, 1080)], screens: [screen, second]))
        XCTAssertEqual(pick([window(1, 1500, -100, 900, 700)], screens: [screen, second]), 1)
    }
}

final class FollowMachineTests: XCTestCase {
    private var machine = FollowMachine()
    private var clock = 0.0

    private func box(_ x: CGFloat, _ w: CGFloat = 500, id: UInt32 = 1) -> TargetWindow {
        TargetWindow(id: id, bounds: CGRect(x: x, y: 100, width: w, height: 400))
    }
    private func step(_ target: TargetWindow?, mouse: Bool = false, after: Double = 1 / 60) -> FollowMachine.Decision {
        clock += after
        return machine.update(.init(time: clock, target: target, mouseIsDown: mouse))
    }

    func testShowsAtOnceThenRests() {
        let shown = step(box(0))
        XCTAssertEqual(shown, .init(frame: box(0), fades: false, needsFastChecks: true))
        XCTAssertFalse(step(box(0), after: 1).needsFastChecks)
    }

    func testDragHidesThenFadesBackWhenTheWindowIsStill() {
        _ = step(box(0))
        XCTAssertEqual(step(box(0), mouse: true).frame, box(0), "a click alone changes nothing")
        XCTAssertEqual(step(box(5), mouse: true), .init(frame: nil, fades: true, needsFastChecks: true))
        XCTAssertNil(step(box(5), mouse: true, after: 2).frame, "holding still mid-drag stays hidden")
        XCTAssertNil(step(box(5), mouse: true, after: 2).frame)
        // Released, but macOS slides the window into a tiled place.
        XCTAssertNil(step(box(40)).frame)
        XCTAssertNil(step(box(80)).frame)
        XCTAssertNil(step(box(80)).frame)
        XCTAssertEqual(step(box(80), after: 0.1), .init(frame: box(80), fades: true, needsFastChecks: true))
        XCTAssertFalse(step(box(80), after: 1).needsFastChecks)
    }

    func testReleasingWithoutMoreMovementShowsStraightAway() {
        _ = step(box(0)); _ = step(box(5), mouse: true)
        XCTAssertEqual(step(box(5), after: 0.5).frame, box(5))
    }

    func testResizeKeepsFollowing() {
        _ = step(box(0))
        for width in stride(from: CGFloat(500), to: 700, by: 10) {
            let now = step(box(0, width), mouse: true)
            XCTAssertEqual(now.frame, box(0, width))
            XCTAssertTrue(now.needsFastChecks)
        }
        // Dragging the left edge moves and resizes together.
        XCTAssertEqual(step(box(-10, 710), mouse: true).frame, box(-10, 710))
    }

    func testMoveWithoutTheMouseFollows() {
        _ = step(box(0))
        XCTAssertEqual(step(box(300)).frame, box(300))
    }

    func testSwitchingWindowsMidDragStartsAgain() {
        _ = step(box(0)); _ = step(box(5), mouse: true)
        XCTAssertEqual(step(box(200, id: 2), mouse: true).frame, box(200, id: 2))
    }

    func testClosingTheWindowHidesAtOnce() {
        _ = step(box(0))
        XCTAssertEqual(step(nil), .init(frame: nil, fades: false, needsFastChecks: true))
        XCTAssertFalse(step(nil, after: 1).needsFastChecks)
    }
}

final class FrameRulesTests: XCTestCase {
    private let all = ["banig", "bloom"]

    func testRules() {
        var rules = FrameRules(defaultFrame: "bloom", apps: ["quiet": .noFrame, "mat": .frame("banig"), "gone": .frame("old")])
        XCTAssertEqual(rules.frameID(for: "other", available: all), "bloom")
        XCTAssertEqual(rules.frameID(for: nil, available: all), "bloom")
        XCTAssertNil(rules.frameID(for: "quiet", available: all))
        XCTAssertEqual(rules.frameID(for: "mat", available: all), "banig")
        XCTAssertEqual(rules.frameID(for: "gone", available: all), "bloom")
        rules.defaultFrame = "deleted"
        XCTAssertEqual(rules.frameID(for: "other", available: all), "banig")
        rules.isOn = false
        XCTAssertNil(rules.frameID(for: "mat", available: all))
    }

    func testChoosingChangesTheFrameYouAreLookingAt() {
        var rules = FrameRules(isOn: false, defaultFrame: "banig", apps: ["quiet": .noFrame])
        rules.choose("bloom", for: "other")
        XCTAssertTrue(rules.isOn, "picking a frame shows it")
        XCTAssertEqual(rules.defaultFrame, "bloom")
        rules.choose("banig", for: "quiet")
        XCTAssertEqual(rules.apps, ["quiet": .frame("banig")])
        XCTAssertEqual(rules.defaultFrame, "bloom", "other apps keep the usual frame")
        rules.choose("banig", for: nil)
        XCTAssertEqual(rules.defaultFrame, "banig")
    }

    func testRemovingAFrameLeavesNoEmptyChoices() {
        var rules = FrameRules(defaultFrame: "gone", apps: ["a": .frame("gone"), "b": .noFrame, "c": .frame("bloom")])
        rules.dropMissing(available: all)
        XCTAssertEqual(rules, FrameRules(defaultFrame: "banig", apps: ["b": .noFrame, "c": .frame("bloom")]))
    }

    func testChoicesSurviveSaving() {
        for choice in [FrameRules.Choice.noFrame, .frame("banig"), .frame("none")] {
            XCTAssertEqual(FrameRules.Choice(saved: choice.saved), choice)
        }
    }
}

import Foundation

/// Decides when the frame shows, moves or hides. It holds no timers and makes no system
/// calls, so every case can be tested by feeding it a list of moments.
public struct FollowMachine: Sendable {
    public struct Moment: Sendable {
        /// Seconds, from any steady clock.
        public let time: Double
        public let target: TargetWindow?
        public let mouseIsDown: Bool

        public init(time: Double, target: TargetWindow?, mouseIsDown: Bool) {
            self.time = time
            self.target = target
            self.mouseIsDown = mouseIsDown
        }
    }

    public struct Decision: Equatable, Sendable {
        /// The window to put the frame around, or nil to hide it.
        public let frame: TargetWindow?
        /// Fade, rather than change at once.
        public let fades: Bool
        /// True while the window may be changing, so check again at the next screen refresh.
        public let needsFastChecks: Bool
    }

    /// Keep checking quickly for this long after the last change.
    static let settleTime = 0.4
    /// After a drag ends, wait for the window to hold still, as it may slide into a tiled place.
    static let restAfterDrag = 0.08

    private var last: TargetWindow?
    private var lastChange = -Double.infinity
    private var isDragging = false

    public init() {}

    public mutating func update(_ now: Moment) -> Decision {
        defer { last = now.target }
        guard let target = now.target else {
            isDragging = false
            // A window can close or go off screen for a moment, so look again soon after.
            if last != nil { lastChange = now.time }
            return Decision(frame: nil, fades: false, needsFastChecks: isSettling(now))
        }
        guard let last, last.id == target.id else {
            isDragging = false
            lastChange = now.time
            return Decision(frame: target, fades: false, needsFastChecks: true)
        }

        if last.bounds != target.bounds {
            lastChange = now.time
            // Same size in a new place with the button held is a drag. A new size is a resize, which we follow.
            if now.mouseIsDown, last.bounds.size == target.bounds.size { isDragging = true }
        }
        if isDragging {
            if now.mouseIsDown || now.time - lastChange < Self.restAfterDrag {
                return Decision(frame: nil, fades: true, needsFastChecks: true)
            }
            isDragging = false
            return Decision(frame: target, fades: true, needsFastChecks: true)
        }
        return Decision(frame: target, fades: false, needsFastChecks: now.mouseIsDown || isSettling(now))
    }

    private func isSettling(_ now: Moment) -> Bool { now.time - lastChange < Self.settleTime }
}

import Foundation
#if canImport(CoreGraphics)
import CoreGraphics
#endif

/// How round window corners are on each version of macOS, in points.
public enum WindowCorners {
    public static func radius(macOS major: Int) -> CGFloat {
        switch major {
        case ...15: return 10
        // macOS 26 says it is 16 to apps built with older tools. It uses several sizes; the largest
        // is safe for all of them, because it leaves no gap between the frame and the window.
        case 16...26: return 26
        default: return 20
        }
    }
}

import AppKit

// KapisE2E window                     a plain test window, driven through standard input
// KapisE2E run <Kapis.app> <folder> <part>
//                                     starts kapis, checks one part from outside, saves screenshots

let arguments = CommandLine.arguments
switch arguments.dropFirst().first {
case "window":
    MainActor.assumeIsolated { TestWindow.run() }
case "run" where arguments.count == 5:
    guard let part = Checks.Part(rawValue: arguments[4]) else { fallthrough }
    MainActor.assumeIsolated {
        Checks(app: URL(fileURLWithPath: arguments[2]), output: URL(fileURLWithPath: arguments[3])).run(part)
    }
default:
    print("Usage: KapisE2E run <Kapis.app> <output folder> <frames|windows|mouse|apps|spaces|menu|cost>")
    exit(2)
}

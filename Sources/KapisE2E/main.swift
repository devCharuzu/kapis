import AppKit

// KapisE2E window                     a plain test window, driven through standard input
// KapisE2E run <Kapis.app> <folder>   starts kapis, checks it from outside, saves screenshots

let arguments = CommandLine.arguments
switch arguments.dropFirst().first {
case "window":
    MainActor.assumeIsolated { TestWindow.run() }
case "run" where arguments.count == 4:
    MainActor.assumeIsolated {
        Checks(app: URL(fileURLWithPath: arguments[2]), output: URL(fileURLWithPath: arguments[3])).run()
    }
default:
    print("Usage: KapisE2E run <Kapis.app> <output folder>")
    exit(2)
}

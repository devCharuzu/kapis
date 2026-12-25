// swift-tools-version:5.9
import PackageDescription

// KapisCore has no AppKit in it, so its tests also run on Linux.
var targets: [Target] = [
    .target(name: "KapisCore"),
    .testTarget(name: "KapisCoreTests", dependencies: ["KapisCore"]),
]
var products: [Product] = []

#if os(macOS)
targets += [
    .target(name: "WindowGlance"),
    .target(name: "KapisUI", dependencies: ["KapisCore", "WindowGlance"]),
    .executableTarget(name: "Kapis", dependencies: ["KapisUI"]),
    // Drives real windows and checks the running app. Never shipped.
    .executableTarget(name: "KapisE2E", dependencies: ["KapisCore"]),
    .testTarget(name: "KapisUITests", dependencies: ["KapisUI", "KapisCore"]),
]
products += [.executable(name: "Kapis", targets: ["Kapis"])]
#endif

let package = Package(
    name: "Kapis",
    platforms: [.macOS(.v14)],
    products: products,
    targets: targets
)

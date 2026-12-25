import AppKit
import KapisCore
import SwiftUI
import UniformTypeIdentifiers

@MainActor
final class SettingsWindow {
    private let model: AppModel
    private var window: NSWindow?

    init(model: AppModel) { self.model = model }

    func show() {
        if window == nil {
            let window = NSWindow(contentViewController: NSHostingController(rootView: SettingsView(model: model)))
            window.title = "Settings"
            window.styleMask = [.titled, .closable, .resizable]
            window.setContentSize(NSSize(width: 440, height: 560))
            window.isReleasedWhenClosed = false
            window.center()
            self.window = window
        }
        NSApp.activate(ignoringOtherApps: true)
        window?.makeKeyAndOrderFront(nil)
    }
}

struct SettingsView: View {
    @ObservedObject var model: AppModel

    var body: some View {
        Form {
            if let message = model.message {
                MessageRow(text: message) { model.message = nil }
            }
            Section {
                // Also in the menu. They are here for when the menu bar is too full to show it.
                Toggle("Show frames", isOn: $model.rules.isOn)
                Picker("Usual frame", selection: $model.rules.defaultFrame) {
                    FrameOptions(model: model) { $0 }
                }
                Toggle("Thin frames", isOn: $model.isThin)
                Toggle("Hide in screenshots", isOn: $model.hidesFromScreenshots)
                    .help("Also hides the frame when you share your screen. Some recording apps show it anyway.")
                Toggle("Open at login", isOn: $model.opensAtLogin)
            }
            Section("Apps") {
                ForEach(apps, id: \.bundleID) { app in
                    LabeledContent { AppFramePicker(model: model, app: app) } label: { AppLabel(app: app) }
                }
                Button("Add an App…", action: addApp)
            }
            Section("Your frames") {
                ForEach(model.library.frames.filter { !model.library.isBuiltIn($0.id) }) { pack in
                    LabeledContent(pack.name) {
                        Button("Remove", role: .destructive) { model.removeFrame(pack.id) }
                    }
                }
                ForEach(model.library.problems) { problem in
                    LabeledContent {
                        Button("Show") { NSWorkspace.shared.activateFileViewerSelecting([problem.folder]) }
                    } label: {
                        Text(problem.folder.lastPathComponent)
                        Text(problem.message)
                    }
                }
                HStack {
                    Button("Add a Frame…") { model.addFrame() }
                    Spacer()
                    Link("Make your own", destination: Brand.frameGuide)
                }
            }
            Section {
                LabeledContent("Version \(Brand.version)") {
                    Link("GitHub", destination: Brand.website)
                }
            }
        }
        .formStyle(.grouped)
        .tint(Brand.control)
        .frame(minWidth: 400, minHeight: 320)
    }

    private var apps: [AppModel.App] {
        model.rules.apps.keys.map(AppModel.App.init(bundleID:)).sorted { $0.name < $1.name }
    }

    private func addApp() {
        let panel = NSOpenPanel()
        panel.allowedContentTypes = [.application]
        panel.directoryURL = URL(fileURLWithPath: "/Applications")
        panel.prompt = "Add App"
        panel.message = "Choose an app. It starts with no frame, and you can pick one for it."
        guard panel.runModal() == .OK, let url = panel.url, let id = Bundle(url: url)?.bundleIdentifier else { return }
        if model.rules.apps[id] == nil { model.rules.apps[id] = .noFrame }
    }
}

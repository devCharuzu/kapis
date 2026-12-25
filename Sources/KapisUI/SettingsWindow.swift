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
            window.title = "kapis Settings"
            window.styleMask = [.titled, .closable, .resizable]
            window.setContentSize(NSSize(width: 480, height: 600))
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
                Toggle("Show frames", isOn: $model.rules.isOn)
                Picker("Usual frame", selection: $model.rules.defaultFrame) {
                    ForEach(model.library.categories) { category in
                        Section(category.name) {
                            ForEach(category.frames) { Text($0.name).tag($0.id) }
                        }
                    }
                }
                Toggle("Thin frames", isOn: $model.isThin)
                Toggle("Open at login", isOn: $model.opensAtLogin)
                Toggle(isOn: $model.hidesFromScreenshots) {
                    Text("Hide from screenshots and screen sharing")
                    Text("Some recording apps on macOS 15 and later show the frame anyway.")
                }
            }
            appSection
            frameSection
            Section {
                LabeledContent("Version", value: Brand.version)
                Link("kapis on GitHub", destination: Brand.website)
            }
        }
        .formStyle(.grouped)
        .tint(Brand.tide)
        .frame(minWidth: 420, minHeight: 360)
    }

    private var appSection: some View {
        Section("Frames for single apps") {
            ForEach(model.rules.apps.keys.sorted { AppFrameRow.name($0) < AppFrameRow.name($1) }, id: \.self) { id in
                AppFrameRow(model: model, app: .init(bundleID: id, name: AppFrameRow.name(id)))
            }
            if model.rules.apps.isEmpty {
                Text("Every app uses the usual frame.").foregroundStyle(.secondary)
            }
            Button("Add an App…", action: addApp)
        }
    }

    private var frameSection: some View {
        Section("Your frames") {
            ForEach(model.library.frames.filter { !model.library.isBuiltIn($0.id) }) { pack in
                LabeledContent {
                    Button("Remove", role: .destructive) { model.removeFrame(pack.id) }
                } label: {
                    Text(pack.name)
                    Text("By \(pack.author) · \(pack.license)")
                }
            }
            ForEach(model.library.problems) { problem in
                Label {
                    Text(problem.folder.lastPathComponent)
                    Text(problem.message)
                } icon: {
                    Image(systemName: "exclamationmark.triangle.fill").foregroundStyle(Brand.lamp)
                }
            }
            HStack {
                Button("Add a Frame…") { model.addFrame() }
                Button("Show Folder") { model.showFramesFolder() }
                Button("Reload") { model.reloadFrames() }
                Spacer()
                Link("Make your own", destination: Brand.frameGuide)
            }
        }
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

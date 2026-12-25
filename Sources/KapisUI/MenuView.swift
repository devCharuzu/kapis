import AppKit
import KapisCore
import SwiftUI

struct MenuView: View {
    @ObservedObject var model: AppModel
    let close: () -> Void
    let openSettings: () -> Void

    var body: some View {
        VStack(spacing: 0) {
            header.padding(16)
            Divider()
            FrameGrid(model: model)
            if let app = model.currentApp {
                Divider()
                AppFrameRow(model: model, app: app).padding(.horizontal, 16).padding(.vertical, 10)
            }
            if let message = model.message {
                Divider()
                MessageRow(text: message) { model.message = nil }.padding(16)
            }
            Divider()
            footer.padding(.horizontal, 10).padding(.vertical, 8)
        }
        .frame(width: 340)
        .tint(Brand.tide)
    }

    private var header: some View {
        HStack {
            Wordmark()
            Spacer()
            Toggle("Show frames", isOn: $model.rules.isOn)
                .toggleStyle(.switch)
                .labelsHidden()
                .help("Show frames")
        }
    }

    private var footer: some View {
        HStack(spacing: 2) {
            Button("Add a Frame…") { close(); model.addFrame() }
            Spacer()
            Button("Settings…") { close(); openSettings() }
            Button("Quit") { NSApp.terminate(nil) }
        }
        .buttonStyle(.accessoryBar)
    }
}

struct Wordmark: View {
    var body: some View {
        if let image = Brand.wordmark {
            Image(nsImage: image).accessibilityLabel("kapis")
        } else {
            Text("kapis").font(.title.weight(.semibold))
        }
    }
}

/// Every frame by category, drawn around a small window. The one in use glows.
struct FrameGrid: View {
    @ObservedObject var model: AppModel
    @Environment(\.colorScheme) private var colorScheme

    private static let preview = CGSize(width: 134, height: 88)

    var body: some View {
        ScrollViewReader { scroll in
            ScrollView {
                VStack(alignment: .leading, spacing: 18) {
                    ForEach(model.library.categories) { category in
                        VStack(alignment: .leading, spacing: 8) {
                            Text(category.name).font(.headline).accessibilityAddTraits(.isHeader)
                            LazyVGrid(columns: [GridItem(.flexible(), spacing: 12), GridItem(.flexible())], spacing: 12) {
                                ForEach(category.frames) { pack in cell(pack).id(pack.id) }
                            }
                        }
                    }
                }
                .padding(16)
            }
            // Tall enough to show that there is more below.
            .frame(height: 400)
            .onAppear { scroll.scrollTo(model.rules.defaultFrame, anchor: .center) }
        }
        .opacity(model.rules.isOn ? 1 : 0.45)
    }

    private func cell(_ pack: FramePack) -> some View {
        let isChosen = model.rules.defaultFrame == pack.id
        return Button {
            model.rules.defaultFrame = pack.id
            model.rules.isOn = true
        } label: {
            VStack(spacing: 6) {
                Image(nsImage: FramePreview.image(of: pack, dark: colorScheme == .dark, size: Self.preview))
                Text(pack.name).font(.callout.weight(isChosen ? .semibold : .regular)).lineLimit(1)
            }
            .padding(8)
            .frame(maxWidth: .infinity)
            .background(isChosen ? Brand.lamp.opacity(0.22) : Color.primary.opacity(0.04), in: shape)
            .overlay(shape.strokeBorder(isChosen ? Brand.lamp : .clear, lineWidth: 2))
            .contentShape(shape)
        }
        .buttonStyle(.plain)
        .help("By \(pack.author) · \(pack.license)")
        .accessibilityLabel(pack.name)
        .accessibilityAddTraits(isChosen ? .isSelected : [])
    }

    private var shape: RoundedRectangle { RoundedRectangle(cornerRadius: 12, style: .continuous) }
}

/// Chooses a different frame, or none, for one app.
struct AppFrameRow: View {
    @ObservedObject var model: AppModel
    let app: AppModel.App

    var body: some View {
        HStack(spacing: 8) {
            Image(nsImage: Self.icon(app.bundleID)).resizable().frame(width: 20, height: 20).accessibilityHidden(true)
            Text(app.name).lineLimit(1)
            Spacer()
            Picker("Frame for \(app.name)", selection: $model.rules.apps[app.bundleID]) {
                Text("Usual frame").tag(FrameRules.Choice?.none)
                Text("No frame").tag(FrameRules.Choice?.some(.noFrame))
                Divider()
                ForEach(model.library.categories) { category in
                    Section(category.name) {
                        ForEach(category.frames) { Text($0.name).tag(FrameRules.Choice?.some(.frame($0.id))) }
                    }
                }
            }
            .labelsHidden()
            .fixedSize()
        }
    }

    private static func icon(_ bundleID: String) -> NSImage {
        guard let url = NSWorkspace.shared.urlForApplication(withBundleIdentifier: bundleID) else {
            return NSImage(named: NSImage.applicationIconName) ?? NSImage()
        }
        return NSWorkspace.shared.icon(forFile: url.path)
    }

    /// The app's name as Finder shows it, even when the app is not running.
    static func name(_ bundleID: String) -> String {
        guard let url = NSWorkspace.shared.urlForApplication(withBundleIdentifier: bundleID) else { return bundleID }
        let name = FileManager.default.displayName(atPath: url.path)
        return name.hasSuffix(".app") ? String(name.dropLast(4)) : name
    }
}

struct MessageRow: View {
    let text: String
    let dismiss: () -> Void

    var body: some View {
        HStack(alignment: .top, spacing: 8) {
            Image(systemName: "exclamationmark.triangle.fill").foregroundStyle(Brand.lamp).accessibilityHidden(true)
            Text(text).fixedSize(horizontal: false, vertical: true)
            Spacer(minLength: 0)
            Button("Dismiss", systemImage: "xmark", action: dismiss).labelStyle(.iconOnly).buttonStyle(.plain)
        }
        .font(.callout)
    }
}

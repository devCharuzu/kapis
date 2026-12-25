import AppKit
import KapisCore
import SwiftUI

struct MenuView: View {
    @ObservedObject var model: AppModel
    let close: () -> Void
    let openSettings: () -> Void

    static let width: CGFloat = 420

    var body: some View {
        VStack(alignment: .leading, spacing: 16) {
            HStack(spacing: 12) {
                Wordmark()
                Spacer()
                more
                Toggle("Show frames", isOn: $model.rules.isOn)
                    .toggleStyle(.switch)
                    .labelsHidden()
            }
            FrameChooser(model: model)
            if let message = model.message {
                MessageRow(text: message) { model.message = nil }
            }
            if let app = model.currentApp {
                HStack {
                    AppLabel(app: app)
                    Spacer()
                    AppFramePicker(model: model, app: app)
                }
            }
        }
        .padding(16)
        .frame(width: Self.width)
        .tint(Brand.control)
    }

    private var more: some View {
        Menu {
            Button("Add a Frame…") { close(); model.addFrame() }
            Button("Settings…") { close(); openSettings() }.keyboardShortcut(",")
            Divider()
            Button("Quit kapis") { NSApp.terminate(nil) }.keyboardShortcut("q")
        } label: {
            Image(systemName: "ellipsis").font(.system(size: 15, weight: .semibold)).frame(width: 28, height: 28)
        }
        .menuStyle(.button)
        .buttonStyle(.borderless)
        .menuIndicator(.hidden)
        .fixedSize()
        .foregroundStyle(.primary)
        .accessibilityLabel("More")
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

/// Category tabs, and a pane for each frame. The pane in use is lit, like the one in the icon.
struct FrameChooser: View {
    @ObservedObject var model: AppModel
    /// The tab the user chose. Nil shows the category of the frame in use.
    @State private var tab: String?
    @State private var hovered: String?
    @Environment(\.colorScheme) private var colorScheme

    static let paneHeight: CGFloat = 112
    static let gap: CGFloat = 10
    private static let preview = CGSize(width: 104, height: 70)
    private static let columns = Array(repeating: GridItem(.flexible(), spacing: gap), count: 3)

    init(model: AppModel, tab: String? = nil) {
        self.model = model
        _tab = State(initialValue: tab)
    }

    private var shown: FrameLibrary.Category? {
        let all = model.library.categories
        return all.first { $0.name == tab }
            ?? all.first { $0.frames.contains { $0.id == model.rules.defaultFrame } }
            ?? all.first
    }

    var body: some View {
        let frames = shown?.frames ?? []
        VStack(alignment: .leading, spacing: 12) {
            tabs
            ScrollView {
                LazyVGrid(columns: Self.columns, spacing: Self.gap) {
                    ForEach(frames, content: pane)
                }
            }
            .scrollDisabled(frames.count <= 6)
            // Two rows hold six frames. A larger category shows half a row more, as a sign that it scrolls.
            .frame(height: Self.paneHeight * (frames.count > 6 ? 2.5 : 2) + Self.gap * (frames.count > 6 ? 2 : 1))
        }
        // A frame that was just added may be in another category.
        .onChange(of: model.rules.defaultFrame) { tab = nil }
    }

    private var tabs: some View {
        ScrollView(.horizontal, showsIndicators: false) {
            HStack(spacing: 4) {
                ForEach(model.library.categories) { category in
                    let isShown = category.id == shown?.id
                    Button { tab = category.name } label: {
                        Text(category.name)
                            .font(.callout.weight(.medium))
                            .foregroundStyle(isShown ? Brand.tabText : .primary)
                            .padding(.horizontal, 12)
                            .frame(height: 28)
                            .background(isShown ? Brand.tab : .clear, in: Capsule())
                            .contentShape(Capsule())
                    }
                    .buttonStyle(.plain)
                    .accessibilityAddTraits(isShown ? .isSelected : [])
                }
            }
        }
        .accessibilityElement(children: .contain)
        .accessibilityLabel("Categories")
    }

    private func pane(_ pack: FramePack) -> some View {
        let isLit = model.rules.isOn && model.rules.defaultFrame == pack.id
        let shape = RoundedRectangle(cornerRadius: 14, style: .continuous)
        return Button {
            model.rules.defaultFrame = pack.id
            model.rules.isOn = true
        } label: {
            VStack(spacing: 8) {
                Image(nsImage: FramePreview.image(of: pack, dark: colorScheme == .dark, size: Self.preview))
                    .opacity(model.rules.isOn ? 1 : 0.5)
                HStack(spacing: 4) {
                    if isLit { Image(systemName: "checkmark").font(.caption.weight(.bold)) }
                    Text(pack.name).lineLimit(1)
                }
                .font(.callout.weight(isLit ? .semibold : .regular))
                .foregroundStyle(isLit ? Brand.lagoon : .primary)
            }
            .frame(maxWidth: .infinity)
            .frame(height: Self.paneHeight)
            .background(isLit ? Brand.lamp : Color.primary.opacity(hovered == pack.id ? 0.1 : 0.05), in: shape)
            .contentShape(shape)
        }
        .buttonStyle(.plain)
        .onHover { hovered = $0 ? pack.id : nil }
        .help("By \(pack.author)")
        .accessibilityLabel(pack.name)
        .accessibilityAddTraits(isLit ? .isSelected : [])
    }
}

struct AppLabel: View {
    let app: AppModel.App

    var body: some View {
        HStack(spacing: 8) {
            Image(nsImage: Self.icon(app.bundleID)).resizable().frame(width: 20, height: 20).accessibilityHidden(true)
            Text(app.name).lineLimit(1)
        }
    }

    private static func icon(_ bundleID: String) -> NSImage {
        guard let url = NSWorkspace.shared.urlForApplication(withBundleIdentifier: bundleID) else {
            return NSImage(named: NSImage.applicationIconName) ?? NSImage()
        }
        return NSWorkspace.shared.icon(forFile: url.path)
    }
}

/// Chooses a different frame, or none, for one app.
struct AppFramePicker: View {
    @ObservedObject var model: AppModel
    let app: AppModel.App

    var body: some View {
        Picker("Frame for \(app.name)", selection: $model.rules.apps[app.bundleID]) {
            Text("Usual frame").tag(FrameRules.Choice?.none)
            Text("No frame").tag(FrameRules.Choice?.some(.noFrame))
            FrameOptions(model: model) { FrameRules.Choice?.some(.frame($0)) }
        }
        .labelsHidden()
        .fixedSize()
    }
}

/// Every frame as picker options, grouped by category.
struct FrameOptions<Tag: Hashable>: View {
    @ObservedObject var model: AppModel
    let tag: (String) -> Tag

    var body: some View {
        ForEach(model.library.categories) { category in
            Section(category.name) {
                ForEach(category.frames) { Text($0.name).tag(tag($0.id)) }
            }
        }
    }
}

struct MessageRow: View {
    let text: String
    let dismiss: () -> Void

    var body: some View {
        HStack(alignment: .top, spacing: 8) {
            Image(systemName: "exclamationmark.triangle").accessibilityHidden(true)
            Text(text).fixedSize(horizontal: false, vertical: true)
            Spacer(minLength: 0)
            Button("Dismiss", systemImage: "xmark", action: dismiss).labelStyle(.iconOnly).buttonStyle(.plain)
        }
        .font(.callout)
    }
}

import AppKit
import KapisCore
import SwiftUI

struct MenuView: View {
    @ObservedObject var model: AppModel
    let addFrame: () -> Void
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
                    // No icon: asking macOS for one can block, and the name is enough.
                    Text(app.name).lineLimit(1)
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
            Button("Add a Frame…", action: addFrame)
            Button("Settings…", action: openSettings).keyboardShortcut(",")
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
    /// The tab the user chose. Nil shows the category of the frame on the window in front.
    @State private var tab: String?
    @State private var hovered: String?
    @Environment(\.colorScheme) private var colorScheme

    static let paneHeight: CGFloat = 112
    static let gap: CGFloat = 10
    private static let preview = CGSize(width: 104, height: 70)
    private static let columns = Array(repeating: GridItem(.flexible(), spacing: gap), count: 3)

    private var shown: FrameLibrary.Category? {
        let all = model.library.categories
        return all.first { $0.name == tab }
            ?? all.first { $0.frames.contains { $0.id == model.frameInUse ?? model.rules.defaultFrame } }
            ?? all.first
    }

    var body: some View {
        let frames = shown?.frames ?? []
        VStack(alignment: .leading, spacing: 12) {
            tabs
            ScrollViewReader { scroll in
                ScrollView {
                    LazyVGrid(columns: Self.columns, spacing: Self.gap) {
                        ForEach(frames, content: pane)
                    }
                }
                .scrollDisabled(frames.count <= 6)
                .onChange(of: shown?.id, initial: true) {
                    if let lit = model.frameInUse { scroll.scrollTo(lit) }
                }
            }
            // Two rows hold six frames. A larger category shows half a row more, as a sign that it scrolls.
            .frame(height: Self.paneHeight * (frames.count > 6 ? 2.5 : 2) + Self.gap * (frames.count > 6 ? 2 : 1))
        }
        // A frame that was just added may be in another category.
        .onChange(of: model.frameInUse) { if model.frameInUse != nil { tab = nil } }
    }

    private var tabs: some View {
        ScrollViewReader { scroll in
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
            // Added frames can bring more categories than fit.
            .onChange(of: shown?.id, initial: true) {
                if let shown { scroll.scrollTo(shown.id) }
            }
        }
        .accessibilityElement(children: .contain)
        .accessibilityLabel("Categories")
    }

    private func pane(_ pack: FramePack) -> some View {
        let isLit = model.frameInUse == pack.id
        let shape = RoundedRectangle(cornerRadius: 14, style: .continuous)
        return Button {
            model.choose(pack.id)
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
        .help(model.library.isBuiltIn(pack.id) ? "" : "By \(pack.author)")
        .accessibilityLabel(pack.name)
        .accessibilityAddTraits(isLit ? .isSelected : [])
    }
}

/// Chooses a different frame, or none, for one app.
struct AppFramePicker: View {
    @ObservedObject var model: AppModel
    let app: AppModel.App
    var offersUsual = true

    var body: some View {
        Picker("Frame for \(app.name)", selection: $model.rules.apps[app.bundleID]) {
            if offersUsual { Text("Usual frame").tag(FrameRules.Choice?.none) }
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
            Button(action: dismiss) {
                Image(systemName: "xmark").frame(width: 24, height: 24).contentShape(Rectangle())
            }
            .buttonStyle(.plain)
            .accessibilityLabel("Dismiss")
        }
        .font(.callout)
    }
}

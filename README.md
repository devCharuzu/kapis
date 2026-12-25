<p align="center">
  <img src="docs/icon.png" width="128" alt="kapis icon: a shell window with one lit pane">
</p>
<h1 align="center">kapis</h1>
<p align="center">Let a little light in. A free Mac app that puts an illustrated frame around the window you are using.</p>
<p align="center"><img src="docs/frames.gif" width="720" alt="The ten kapis frames, one after another, around a window"></p>

*Kapis* (say it KAH-pis) is the thin, milky shell set into the sliding windows of old Filipino houses.

## Install

kapis needs macOS 14 or later, and runs on both Intel and Apple silicon Macs.

1. Download the disk image from [Releases](https://github.com/devCharuzu/kapis/releases).
2. Drag kapis to Applications, and open it.
3. Look for the four-pane window in your menu bar.

kapis has no Dock icon. If you cannot see it in the menu bar, open the app again to show its settings.

## What it does

- Frames the active window, and follows it as you resize or switch. The frame steps aside while you drag.
- Comes with ten frames, in four categories.
- Uses a different frame, or none, for any app.
- Takes your own frames, made from PNG pictures.

| Category | Frames |
| --- | --- |
| Filipino | **Banig**, a woven sleeping mat · **Bintana**, a shell window with one pane lit |
| Modern | **Mercury**, poured liquid chrome · **Denim**, stitched hems and brass buttons |
| Classic | **Gilded**, a carved picture frame · **Lace**, open lace with a satin ribbon |
| Playful | **Bloom**, pixel-art vines · **Postcard**, airmail stripes · **Nightlight**, a sleepy moon · **Picnic**, red gingham |

kapis asks for no permissions. It never reads window titles or contents, and never uses the network. Clicks go straight through the frame.

## Make your own frame

If you can draw a PNG, you can make a frame. No code needed: read **[Make your own frame](docs/make-your-own-frame.md)**.

## Build it yourself

You need Xcode 16 or later.

```bash
scripts/build-app.sh && open dist/Kapis.app
```

```bash
swift test
```

| Folder | What is in it |
| --- | --- |
| `Sources/KapisCore` | Pack checks, layout, window choice, and when to show or hide. No AppKit, so its tests also run on Linux. |
| `Sources/KapisUI` | The overlay, menu and settings. `WindowList.swift` holds everything we know about how macOS reports windows. |
| `Sources/WindowGlance` | A few lines of C for one system call that Swift cannot make. |
| `Sources/KapisE2E` | Checks the finished app by driving real windows. CI runs it on each macOS version that GitHub hosts. |
| `Frames` | The ten frames. `tools/build_frames.py` and `tools/build_relief_frames.py` draw them. |

[docs/testing.md](docs/testing.md) lists what is checked by machine, and what still needs a person with a Mac.

## Similar apps

If kapis is not for you, look at [Window Sweaters](https://github.com/saragordic/window-sweaters) for knitted borders, [Windowcase](https://www.cnyldz.com/apps/windowcase/) for wood and leather, [JankyBorders](https://github.com/FelixKratz/JankyBorders) for plain coloured borders, or [Alan](https://github.com/tylerhall/Alan) for a simple border on the active window. kapis shares no code with them.

## Licence

The code is [MIT](LICENSE). The ten frames are [CC BY 4.0](Frames/LICENSE.md). The kapis name and logo are not covered by either licence, so please give your own version a different name and icon.

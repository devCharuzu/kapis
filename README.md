<p align="center">
  <img src="docs/icon.png" width="128" alt="kapis icon: a shell window with one lit pane">
</p>
<h1 align="center">kapis</h1>
<p align="center">Let a little light in. A free Mac app that puts an illustrated frame around the window you are using.</p>
<p align="center"><img src="docs/frames.gif" width="720" alt="Ten of the kapis frames, one after another, around a window"></p>

*Kapis* (say it KAH-pis) is the thin, milky shell set into the sliding windows of old Filipino houses.

## Install

kapis needs macOS 14 or later, and runs on both Intel and Apple silicon Macs.

### 1. Download kapis

1. Download **Kapis-0.1.0.dmg** from the [latest release](https://github.com/devCharuzu/kapis/releases/latest). Skip the two "Source code" files, which are for developers.
2. Open the file, and drag **Kapis** onto **Applications**.
3. Open **Kapis** from your Applications folder.

### 2. Allow it in Privacy & Security

macOS blocks kapis the first time, and says that Apple could not verify it. This is expected: Apple only checks apps from paid developer accounts, and kapis does not have one yet.

1. In the message, click **Done**. Do not click **Move to Trash**, because that deletes kapis.
2. Open the Apple menu, at the top left of your screen, and choose **System Settings**.
3. Click **Privacy & Security** in the sidebar, and scroll down to **Security**.
4. Next to the message that Kapis was blocked, click **Open Anyway**.
5. Click **Open Anyway** again, then enter your Mac password or use Touch ID.

You do this once for each version you install.

### 3. Find it in the menu bar

Click the four-pane window at the top right of your screen, and pick a frame. kapis has no Dock icon.

### If something looks different

| What you see | What to do |
| --- | --- |
| There is no **Open Anyway** button. | Open Kapis again, click **Done**, and go straight back to Privacy & Security. The button only stays for about an hour after you try to open the app. |
| You have macOS 14, and the messages use other words. | The steps are the same. There is also a shortcut: hold Control, click Kapis in Applications, choose **Open**, then **Open** again. |
| macOS says that Kapis is damaged. | Delete it, and download it again from the [latest release](https://github.com/devCharuzu/kapis/releases/latest). |
| Your Mac belongs to a company or school. | It may not allow apps like this. Ask the person who looks after it. |
| You cannot see kapis in the menu bar. | Open Kapis from Applications again, to show its settings. |

**To update**, choose **Quit kapis** from the ••• button in its menu, then follow the same steps with the new version. **To remove it**, quit kapis and drag it from Applications to the Trash.

## What it does

- Frames the active window, and follows it as you resize or switch. The frame steps aside while you drag.
- Comes with 26 frames, in five categories.
- Uses a different frame, or none, for any app.
- Takes your own frames, made from PNG pictures.

| Category | Frames |
| --- | --- |
| Filipino | Banig, Bintana, Parol, Jeepney, Inabel |
| Modern | Mercury, Glass, Neon, Aura, Blocks, Denim |
| Classic | Gilded, Lace, Deco, Porcelain, Stained Glass |
| Playful | Bloom, Postcard, Nightlight, Picnic, Candy |
| Nature | Monstera, Bamboo, Tide, Frost, Autumn |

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
| `Frames` | The 26 frames. `tools/build_frames.py` draws them. |

[docs/testing.md](docs/testing.md) lists what is checked by machine, and what still needs a person with a Mac.

## Similar apps

If kapis is not for you, look at [Window Sweaters](https://github.com/saragordic/window-sweaters) for knitted borders, [Windowcase](https://www.cnyldz.com/apps/windowcase/) for wood and leather, [JankyBorders](https://github.com/FelixKratz/JankyBorders) for plain coloured borders, or [Alan](https://github.com/tylerhall/Alan) for a simple border on the active window. kapis shares no code with them.

## Licence

The code is [MIT](LICENSE). The frames are [CC BY 4.0](Frames/LICENSE.md). The kapis name and logo are not covered by either licence, so please give your own version a different name and icon.

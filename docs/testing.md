# Testing

## Checked by machine

`swift test` covers the parts with no window on screen: reading and refusing frame packs, laying out tiles at every size, choosing the window, and deciding when to show or hide. It also draws every frame, the menu and the settings.

`KapisE2E` checks the finished app from outside. It opens real windows in another process, moves them, clicks and drags, and reads the system's window list to see where the frame is. CI builds the app once, then runs that same build on macOS 15 (Intel), 26 (Intel and Apple silicon) and 27 (Apple silicon).

| Part | What it checks |
| --- | --- |
| `frames` | The frame follows moves and size changes. Every frame, and the thin size, fits. |
| `windows` | Sheets, a second window, and closing the last window. |
| `mouse` | Clicks inside the frame, dragging by the title bar, and resizing from the edges and corners. |
| `apps` | Finder, Safari and the other browsers and editors on the machine. Switching off, and an app set to no frame. |
| `menu` | Opening the menu, changing category, picking a frame and switching frames off, all with the mouse. |
| `cost` | Processor use at rest is under 1%, and memory is under 80 MB. |
| `spaces` | Mission Control and full screen. |

To run it on your own Mac, close your other windows first. It moves the mouse, and replaces your kapis settings.

```bash
scripts/build-app.sh && swift build -c release --product KapisE2E
```

```bash
"$(swift build -c release --show-bin-path)/KapisE2E" run dist/Kapis.app shots frames
```

kapis notes why the frame shows or hides in the system log. A failed check prints the last few notes, and you can read them yourself:

```bash
log show --last 5m --style compact --predicate 'subsystem == "io.github.devcharuzu.kapis"'
```

## Still needs a person with a Mac

GitHub's machines cannot check these. Go through them before each release.

- [ ] macOS 14. GitHub no longer hosts it, so only the compiler checks that kapis uses nothing newer.
- [ ] Full screen and Mission Control on macOS 26 with an Intel Mac. GitHub's machine cannot leave full screen, even when kapis is not running. Both are checked on Apple silicon.
- [ ] On macOS 27, clicking the kapis icon in the menu bar to open and close the menu. The system no longer lists the icon as a window, so the test cannot find it.
- [ ] Two displays with different sharpness, and unplugging one while in use
- [ ] Split view, Stage Manager, and swiping between Spaces
- [ ] A window touching the screen edge, menu bar or Dock
- [ ] Picture-in-picture video in front of a framed window
- [ ] An Office app
- [ ] Screen sharing, with the setting to hide the frame on and off
- [ ] Reduce Motion on: the frame appears and disappears without fading
- [ ] Sleep, wake, log out and switching users
- [ ] Open at login, from the Applications folder
- [ ] One working day with no stuck or misplaced frame

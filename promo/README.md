# The kapis promo video

32 seconds, 1920 × 1080, 60 frames a second, made with [Remotion](https://www.remotion.dev). Every frame around a window is drawn from the pictures in `Frames/`, with the same layout rules as the app. The music and sound effects are made by `make-sound.py`, so there is nothing to license.

```bash
npm install && node prepare.mjs && python3 make-sound.py
```

```bash
npm run render
```

The video is saved as `out/kapis-promo.mp4`. Remotion is free for individuals and for companies of up to three people. Larger companies need [a licence](https://www.remotion.dev/license).

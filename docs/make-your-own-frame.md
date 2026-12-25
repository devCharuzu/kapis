# Make your own frame

A frame is a folder of PNG pictures and one text file called `frame.json`. If you can draw a PNG, you can make a frame. You do not need to write code.

The quickest start is to copy one of [our frames](../Frames) and draw over its pictures. `postcard` is the simplest.

## 1. Draw the pictures

Choose a **thickness** first. This is how far the frame reaches outside the window, in points. Our frames use 36 to 64.

**Draw everything at double size**, so it looks sharp on Retina screens. A thickness of 40 points means 80 pixels.

| Picture | How many | Size in pixels, for a thickness of 40 |
| --- | --- | --- |
| Corners | 4 | 80 to 160 wide and tall |
| Top and bottom edges | 1 or more each | 80 tall, any width from 16 |
| Left and right edges | 1 or more each | 80 wide, any height from 16 |
| Overlays (optional) | up to 8 | any size |

**Corners** keep their size. Make them 40 points (80 pixels) larger than the thickness if you can. The extra part reaches under the window, and kapis cuts it to the window's rounded corner. That matters because the corners are rounder on some versions of macOS than on others.

**Edges** repeat along each side. Small tiles, about 20 to 60 points, work best. kapis adjusts them slightly so that a whole number always fits. Make sure the end of a tile meets its own start.

**Overlays** are small pictures that sit on top, like the moon in Nightlight. They can cover up to 40 points of the window, but not the close, minimise and zoom buttons.

## 2. Write frame.json

```json
{
  "format": 1,
  "id": "my-frame",
  "name": "My Frame",
  "category": "Modern",
  "author": "Your name",
  "license": "CC-BY-4.0",
  "style": "smooth",
  "thickness": 40,
  "corners": ["top-left.png", "top-right.png", "bottom-right.png", "bottom-left.png"],
  "edges": { "top": "top.png", "right": "right.png", "bottom": "bottom.png", "left": "left.png" }
}
```

| Setting | What it does |
| --- | --- |
| `id` | A short name for the computer: small letters, digits and dashes. It must be different from every other frame's. |
| `category` | The heading it is listed under. Ours are Filipino, Modern, Classic, Playful and Nature, or make up your own. You can leave it out. |
| `style` | `smooth` for drawings and photos. `pixel` for pixel art, which is never stretched. |
| `corners` | Always in this order: top left, top right, bottom right, bottom left. |
| `edges` | One picture for each side, or a list to use in turn: `"top": ["leaf.png", "flower.png"]`. Lists run left to right, and top to bottom. |

These settings are optional:

| Setting | What it does |
| --- | --- |
| `edgeFit` | `repeat` (the usual choice), or `stretch` to pull one picture along the whole side. |
| `lining` | A thin line drawn along the window's own edge: `{ "color": "#5A2A86", "width": 4 }`. Add `"stitch": "#D92B3A"` for a dashed line on top. |
| `overlays` | A list such as `{ "image": "moon.png", "anchor": "top-right", "x": 2, "y": -4 }`. `x` and `y` are points from that corner or side of the window to the middle of the picture. Positive `y` goes down. |
| `dark` | Different pictures for dark mode. It can hold `corners`, `edges`, `lining` and `overlays`. Anything you leave out stays the same. |

Anchors are `top-left`, `top`, `top-right`, `left`, `right`, `bottom-left`, `bottom` and `bottom-right`.

**For pixel art:** choose a thickness that is a whole number of your pixels, and draw each art pixel as a square block of the same size. When a side needs a little more length, kapis repeats the last column of a tile, so end each tile on something plain, like a straight piece of vine.

## 3. Try it

1. Click kapis in the menu bar, then **Add a Frame…**
2. Choose your folder. The frame appears at once.
3. If something is wrong, kapis tells you which picture or setting to fix.

To change it, edit your folder and add it again. The new version replaces the old one.

Look at it on a wide window, a tiny window, and in dark mode.

## 4. Share it

Send it to us with a [frame submission](https://github.com/devCharuzu/kapis/issues/new?template=submit-a-frame.yml), or open a pull request that adds your folder to `Frames/`. We look at every frame by hand. It must be your own work, with no characters or logos that belong to someone else.

## Limits

These keep other people's Macs safe:

- Each file can be up to 5 MB, and each picture up to 2048 pixels wide and tall.
- Pictures must be PNG, and must be inside the frame's folder.
- kapis copies only `frame.json` and the pictures it names. It ignores everything else, and never runs code from a frame.

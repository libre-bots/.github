# Brand

The logos and the banner of Libre Bots.

## Layout

One folder per bot, plus `org/` for the project itself and `shared/` for what every project file uses.

| Folder | Used for |
|---|---|
| `org/` | Libre Bots, the project |
| `starboard/` | LibreStarboard |
| `tickets/` | LibreTickets |
| `moderation/` | LibreModeration |
| `giveaways/` | LibreGiveaways |
| `shared/` | The palette, as a swatch library |

## Files

| File | What it is |
|---|---|
| `logo.svg` | The logo on a 1024 × 1024 canvas. |
| `logo.png` | The same logo at 1024 × 1024 pixels. |
| `banner.svg` | The banner, 1280 × 320. Only `org/` has one. |
| `source/` | The VectorCraft projects that `logo.svg`, `logo.png` and `banner.svg` are exported from. |

## Colours

| Colour | Used for |
|---|---|
| `#2C2C2A` | Background and eyes |
| `#F1EFE8` | The project |
| `#EF9F27` | Starboard |
| `#5DCAA5` | Tickets |
| `#F0997B` | Moderation |
| `#ED93B1` | Giveaways |
| `#AFA9EC` | Not assigned yet |

`shared/palette.vcswatches` holds these colours as named swatches.

## Logo rules

- A bot's logo is the shape of what the bot does, such as a star, a ticket, a shield or a gift.
- Every logo has two vertical pill-shaped eyes in the background colour. It has no mouth and no text.
- On the 1024 × 1024 canvas an eye is 64 wide and 149 high with fully rounded ends. The eyes are 85 apart, one on
  each side of the vertical centre line.
- The project mark is a robot head with an antenna. No bot logo has an antenna.
- The background fills the whole canvas.

## Banner

The project mark stands left of the wordmark. The wordmark is drawn as strokes as wide as an eye, not set in a font.
The line under it has five dashes: one in each bot colour and one in the colour that is not assigned yet.

## Changing a logo

Every logo is drawn in [VectorCraft](https://getartcraft.com/apps/vectorcraft). Change the
project file there, then export both files again from the root of the repository with `vectorcraft-cli`, which is
installed separately from the app. For the project mark:

```sh
vectorcraft-cli convert brand/org/source/org.vectorcraft brand/org/logo.svg
vectorcraft-cli convert brand/org/source/org.vectorcraft brand/org/logo.png --scale 1
```

The other logos work the same way, with their folder's name in place of `org`. The banner has its own project:

```sh
vectorcraft-cli convert brand/org/source/banner.vectorcraft brand/org/banner.svg
```

The exported files are never edited by hand. With the same version of the tool, the same project file gives
the same files, so an export can be checked against its project. The project file names the version it was saved
with in its `generator` field.

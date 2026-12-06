# Brand

The logos, banners, icons and emojis of Libre Bots.

## Layout

One folder per bot, plus `org/` for the project itself, `shared/` for what every project file uses and `emojis/` for
the emojis every bot uses.

| Folder | Used for |
|---|---|
| `org/` | Libre Bots, the project |
| `starboard/` | LibreStarboard |
| `tickets/` | LibreTickets |
| `moderation/` | LibreModeration |
| `giveaways/` | LibreGiveaways |
| `welcome/` | LibreWelcome |
| `community/` | LibreCommunity |
| `tools/` | LibreTools |
| `shared/` | The palette, as a swatch library |
| `emojis/` | The emojis of every bot's panels |

## Files

| File | What it is |
|---|---|
| `logo.svg` | The logo on a 1024 × 1024 canvas. |
| `logo.png` | The same logo at 1024 × 1024 pixels. |
| `logo-test.svg`, `logo-test.png` | The logo with every colour inverted, for a test bot or a test server. It is meant to look different at a glance, not to look good. |
| `banner.svg` | The banner of the project, 1280 × 320. Only `org/` has one. |
| `banner.gif` | The animated profile banner of a bot: 1360 × 480, 50 frames a second, a loop of six seconds. |
| `icon.gif` | The animated project logo: 512 × 512, 50 frames a second, a loop of 4.6 seconds. Only `org/` has one. |
| `icon-<season>.gif` | The server icon for a season, `spring`, `summer`, `autumn` or `winter`: 512 × 512, 25 frames a second, a loop of six seconds. Only `org/` has them. |
| `emojis/` | The emojis only this bot uses, with their projects in `emojis/source/`. |
| `source/` | The projects the other files are exported from: VectorCraft for logos and the project banner, EffectCraft for the animated banners and the icons. In `org/` it also holds one folder per season with that icon's illustration, animation and pictures. |

## Colours

| Colour | Used for |
|---|---|
| `#2C2C2A` | Background and eyes |
| `#F1EFE8` | The project |
| `#EF9F27` | Starboard |
| `#5DCAA5` | Tickets |
| `#F0997B` | Moderation |
| `#ED93B1` | Giveaways |
| `#85B7EB` | Welcome |
| `#AFA9EC` | Community |
| `#CEDA84` | Tools |

`shared/palette.vcswatches` holds these colours as named swatches.

## Logo rules

- A bot's logo is the shape of what the bot does, such as a star, a ticket, a shield or a gift.
- Every logo has two vertical pill-shaped eyes in the background colour. It has no mouth and no text.
- On the 1024 × 1024 canvas an eye is 64 wide and 149 high with fully rounded ends. The eyes are 85 apart, one on
  each side of the vertical centre line.
- The project mark is a robot head with an antenna. No bot logo has an antenna.
- The background fills the whole canvas.

## Banners

The project banner: the project mark stands left of the wordmark. The wordmark is drawn as strokes as wide as an eye, not set in a font.
The line under it has five dashes, in the colours of Starboard, Tickets, Moderation, Giveaways and Community. It was
drawn before Welcome and Tools had colours, so theirs are not in it yet.

A bot's banner is a short cartoon for its Discord profile. The bot's logo is the character, and the story shows what
the bot does. It uses the same colours and the same dark ground as the logos and has no text. The bottom left stays
calm, because the profile picture covers it. The loop has no cut: it ends as it began.

## Icons

`icon.gif` is the project mark as a short animation: it blinks, hops and sends out rings in the bot colours, and the
four bot logos fly home into its antenna. It works as a server icon too.

The season icons are Discord server icons, one for each season:

| File | What it shows |
|---|---|
| `icon-spring.gif` | A meadow in the morning. A butterfly lands on the antenna. |
| `icon-summer.gif` | A beach in the late afternoon. A wave runs up the sand, then a crab digs out and hurries past. |
| `icon-autumn.gif` | A forest clearing. A falling maple leaf lands on the antenna and is flicked away. |
| `icon-winter.gif` | A snowy night. Snow gathers on the hat and is shaken off. |

They are illustrations, with gradients, soft shadows and depth, and are not bound to the colours above. The mascot in
them is the project mark unchanged, flat in `#F1EFE8` and `#2C2C2A`; in winter it wears a hat.

Discord shows the first frame of a server icon until the pointer is over it, so the first frame stands on its own as
a still. Discord plays an animated server icon only for a server that has that perk through server boosts. A server
icon is uploaded in Discord's server settings. Unlike the Developer Portal's banner dialog, that upload keeps every
frame and its timing.

## Emojis

The bots use their own emojis in their panels, in place of the standard ones. Each bot uploads the shared emojis in
`emojis/` and its own in `<bot>/emojis/` as application emojis to its Discord application, and finds each one by its
name. A bot copies both folders into one and uploads that folder in one go: the upload removes every application
emoji the folder does not hold, so uploading the folders one after the other would remove the first set again. The
name is the file name without `.png`: 2 to 23 characters, lower-case letters, digits and underscores, and no two
emojis share one, since a bot uploads both folders.

An emoji is a 128 × 128 PNG with a transparent background, made from its own VectorCraft project in `source/` next to
it. All of them stand on the same rounded square in the background colour, like a small logo: the symbol on it in the
colours above, its details in the background colour. Green means on and done, coral off and failed, orange a warning
or one of the starboard's areas, and the project colour an action.

To change one, change its project and export it again from the root of the repository:

```sh
vectorcraft-cli convert brand/emojis/source/edit.vectorcraft brand/emojis/edit.png --scale 1
```

A bot's own emoji works the same way in its folder, such as `brand/starboard/emojis/`. After a change, upload the
emoji again in every bot that uses it.

## Changing a logo, a banner or an icon

Every logo is drawn in [VectorCraft](https://getartcraft.com/apps/vectorcraft). Change the
project file there, then export both files again from the root of the repository with `vectorcraft-cli`, which is
installed separately from the app. For the project mark:

```sh
vectorcraft-cli convert brand/org/source/org.vectorcraft brand/org/logo.svg
vectorcraft-cli convert brand/org/source/org.vectorcraft brand/org/logo.png --scale 1
```

The other logos work the same way, with their folder's name in place of `org`. After a logo changed, write the
test versions of all logos again:

```sh
python3 scripts/invert_logos.py
```

The banner has its own project:

```sh
vectorcraft-cli convert brand/org/source/banner.vectorcraft brand/org/banner.svg
```

An animated banner is made in [EffectCraft](https://getartcraft.com/apps/effectcraft) and rendered with
`effectcraft-cli`, which comes with EffectCraft's releases. For the starboard banner:

```sh
effectcraft-cli render --comp Output --format gif --project brand/starboard/source/banner.ecproj --out brand/starboard/banner.gif
```

A bot's banner is set through Discord's API, never in the Developer Portal: the portal's upload dialog drops frames
and changes the frame times, and the banner then plays slowly and in jerks.

A season icon has an illustration and an animation. The illustration is the VectorCraft project, such as
`org/source/spring/spring.vectorcraft`, and holds the whole scene. The animation is the EffectCraft project next to
it, such as `spring.ecproj`. `icon.gif` has only an animation, `org/source/icon.ecproj`. Some things exist only in
the animation, because the still does not show them: winter's twinkling stars, its snow cap and the snow that
settles, splashes and is shaken off, and summer's swell, foam and wet sand.

What the animation takes from the illustration can be read from the folder:

- A layer with a file of its name in `assets/` is a picture, and the animation shows that file.
- A layer that only groups other layers is neither a picture nor a shape.
- Every other layer lives in the animation as shapes, the mascot included. It is in the illustration so that the
  scene stays whole, and the animation holds its own copy, so changing it in VectorCraft alone does not change the
  icon. Winter has no pictures: all of its layers are shapes.

To change a picture, change its layer in VectorCraft and export it again into `assets/` under the layer's name: the
layer alone, at 100 %, as a PNG with a transparent background, over the artboard of the layer's name if there is
one, else over the artboard named like its parent layer, else over `scene`. Nothing is trimmed. A picture on an
artboard of its own is placed by a fixed point of that artboard, so a redrawn one keeps that point where it was: on
autumn's leaf artboards the foot of the stem sits at (100, 150), and the top left corner of the `leaf-shadow`
artboard stands for the point (452, 150) of the scene. Some placement lives only in the animation, such as the base
a summer frond turns about; moving it means changing the animation as well.

To change something that moves, or the motion itself, change the animation in EffectCraft, and the illustration as
well so that it stays whole.

Then render the frames into an empty folder outside the repository and pack them with `scripts/pack_gif.py`, from
the root of the repository. [uv](https://docs.astral.sh/uv/), a tool that runs Python scripts, installs the exact
Pillow and NumPy versions the packer's header names. For winter:

```sh
effectcraft-cli render --comp Output --format png --project brand/org/source/winter/winter.ecproj --out /tmp/icon-winter/f.png
uv run scripts/pack_gif.py /tmp/icon-winter brand/org/icon-winter.gif --fps 25 --keep '#f1efe8' --keep '#2c2c2a'
```

The other seasons work the same way, with their name in place of `winter`. For `icon.gif`:

```sh
effectcraft-cli render --comp Output --format png --project brand/org/source/icon.ecproj --out /tmp/icon/f.png
uv run scripts/pack_gif.py /tmp/icon brand/org/icon.gif --fps 50 --keep '#f1efe8' --keep '#2c2c2a'
```

`--keep` holds the mascot's two colours exact; without it a season icon comes out with other bytes.

Saving an EffectCraft project that has pictures stores their paths as absolute ones, with the home folder in them.
Make them relative again before committing, with this command in the project's folder; it finds `assets/` from
where it runs. For spring:

```sh
cd brand/org/source/spring
effectcraft-cli script --eval 'for (var i = 1; i <= app.project.numItems; i++) { var item = app.project.item(i); if (item instanceof FootageItem) item.replace(new File("assets/" + item.file.name)); }' --project spring.ecproj --save
```

Run from anywhere else, it stops with an error but still saves, and then every picture path is absolute, even
those that were relative before. If the command is forgotten or run in the wrong folder, the tests fail and name
every absolute path. They run from the root of the repository:

```sh
uv run --python 3.12 --with pytest --with pillow --with numpy pytest scripts
```

CI runs the same tests with the exact versions in `.github/workflows/ci.yml`.

The exported files are never edited by hand. With the same version of the tool, and for an icon the same packer, the
same project file gives the same files, so an export can be checked against its project. A VectorCraft project
names the version it was saved with in its `generator` field, an EffectCraft project in `savedBy`.

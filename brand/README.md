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
| `banner.svg` | The banner of the project, 1280 × 320. Only `org/` has one. |
| `banner.gif` | The animated profile banner of a bot: 1360 × 480, 50 frames a second, a loop of six seconds. |
| `source/` | The projects the other files are exported from: VectorCraft for logos and the project banner, EffectCraft for the animated banners. |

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

## Banners

The project banner: the project mark stands left of the wordmark. The wordmark is drawn as strokes as wide as an eye, not set in a font.
The line under it has five dashes: one in each bot colour and one in the colour that is not assigned yet.

A bot's banner is a short cartoon for its Discord profile. The bot's logo is the character, and the story shows what
the bot does. It uses the same colours and the same dark ground as the logos and has no text. The bottom left stays
calm, because the profile picture covers it. The loop has no cut: it ends as it began.

## Changing a logo or a banner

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

An animated banner is made in [EffectCraft](https://getartcraft.com/apps/effectcraft) and rendered with
`effectcraft-cli`, which comes with EffectCraft's releases. For the starboard banner:

```sh
effectcraft-cli render --comp Output --format gif --project brand/starboard/source/banner.ecproj --out brand/starboard/banner.gif
```

Set a bot's banner through Discord's API, not in the Developer Portal: the portal's upload dialog drops frames and
changes the frame times, and the banner then plays slowly and in jerks. With the bot's token in `DISCORD_TOKEN`:

```sh
printf '{"banner":"data:image/gif;base64,%s"}' "$(base64 < brand/starboard/banner.gif | tr -d '\n')" |
  curl -X PATCH https://discord.com/api/v10/users/@me -A "DiscordBot (https://github.com/libre-bots, 1.0)" \
    -H "Authorization: Bot $DISCORD_TOKEN" -H "Content-Type: application/json" --data-binary @-
```

The exported files are never edited by hand. With the same version of the tool, the same project file gives
the same files, so an export can be checked against its project. The project file names the version it was saved
with in its `generator` field.

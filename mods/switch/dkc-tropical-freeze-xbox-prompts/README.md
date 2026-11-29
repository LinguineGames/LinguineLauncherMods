# Donkey Kong Country: Tropical Freeze: Xbox prompts

Mod file: [mod.rlmod](mod.rlmod) (a texture part). Title `0100C1F0051B6000`, recorded on **1.0.0** (the
base game, no update), English, RyuLinguine 1.5.88 (b730ec57), 2026-11-14.

## Where it was recorded

A new game from the title screen: PRESS L + R, Game Select, Play Mode (with its Details), Controller Select and
every controls page (Pro Controller, handheld, Joy-Con, Joy-Con (L), Joy-Con (R), each Default and Alternate),
Character Select, the opening of 1-1 (the star sign), the first part of 1-1 to the first beach, the pause menu
(Options, Audio, Controls, Inventory, Exit Level), the map with its menu (Summary, Options with Add / Drop,
Extras: Figurines, Images, Music, Dioramas) and the level menu. Every texture of the UI's kind (Astc5x5Unorm, one
level) was decoded and looked at as contact sheets.

The engine stores its UI pictures upside down (the GPU draws them flipped), so every rectangle below is in the
stored picture; a donor letter taken from a picture of the same game is upside down too, and lands the right way.

## The game's face-button textures

Every one is Astc5x5Unorm with one level.

| Texture | Size | What it is | Seen on |
|---|---|---|---|
| `AD630213E4D59039` | 64x64 | A: white disc, dark letter, thin ring, tan glow | button bars on the light parchment (A SELECT) |
| `33F981B7171DE3D1` | 64x64 | B, same style | B BACK |
| `667D84C0AF9F6B51` | 64x64 | X, same style | X DETAILS, X ERASE |
| `88C2E90A969A4E16` | 64x64 | Y, same style | Y COPY, Y MOTION, Y DONE |
| `269FFB5236670529` | 64x64 | A: white disc, thick black ring | the dark pop-ups (A CONTINUE, A YES) |
| `1BC09D639A4057CD` | **44x44** | B in that thick-ring style | the dark pop-ups (B NO, B BACK) |
| `4919880CB938D139` | 64x64 | X, thick ring | |
| `179C955070699E19` | 64x64 | Y, thick ring | |
| `C42030BCD61E7B52` | 64x64 | X, grey disc (the star signs' style) | loaded in 1-1 |
| `2ED0FAC73142094A` | 64x64 | Y, grey disc | loaded in 1-1 |
| `B03951E4B73C32A4` | 128x128 | the star sign's (Y) / (X), white discs | 1-1's opening (ground pound the plane) |
| `1627B961C6EAD71A` | 128x128 | the same sign, grey discs | 1-1's opening |
| `751E4792158E0CDC` | 444x308 | the Pro Controller picture, letters on its face buttons | the controls pages |
| `3756BCED16D11FE5` | 208x132 | the small Pro Controller picture (letters a few pixels) | Controller Select |
| `CD2D7B216DD82A16` | 636x288 | the handheld picture | Handheld controls |
| `C29DAC19287F6693` | 388x376 | the two Joy-Con picture | Joy-Con controls |
| `C8F05B86B2902BCE` | 508x256 | the sideways right Joy-Con picture, letters turned with it | Joy-Con (R) controls |

Greyed-out prompts (Y COPY before a game exists, B ADD with nothing to add) are these same textures drawn
faded. Text is typeset from R8Unorm 256x1024 glyph pages; no button glyph was seen in running text.

## What the mod covers

- **A/B and X/Y, light style** (two groups): each laid anew with its partner's bytes.
- **A/B, thick ring**: the A (64x64) and the B (44x44) are not one size, so each letter is drawn into the other
  (the B from the 44x44 B, the A from the 64x64 A); **X/Y, thick ring**: partners' bytes.
- **X/Y, grey style**: partners' bytes.
- **The star sign** (both the white and the grey one): its Y and X exchanged, each at its own size.
- **The controller pictures** (Pro, small Pro, handheld, two Joy-Con, sideways right Joy-Con): the letters on the
  face buttons exchanged, A with B and X with Y, so the picture shows an Xbox pad's letters where the prompts
  beside it point. The small Pro picture's letters are a few pixels high blobs; they are exchanged too.

ASTC is drawn in through ARM's astcenc (the tool's `textures.py`); only the blocks of the drawn areas change.

## What it does not cover

- **A and B in the grey style** were never loaded (only the grey X and Y). Until someone records them, **the
  whole mod is left out** (see "Groups" below). A sign of another pair (a "B / A" jump sign, say) would be its own
  texture, not recorded here.
- Later tutorial signs and shops (Funky's Flights could not be reached: the path past 1-1 opens only once it is
  cleared) were not recorded; any face-button texture there shows its own letter. Record, add, build again.
- The single Joy-Con pictures shown small (`84031D2F`, `E860A33D`, `F59192E5` and others, 64x128 and 128x64) have
  button blobs too small to hold letters: left alone. Sideways Joy-Con prompts use direction dots, not letters.

## Groups

Every entry is one group, `every button picture`, so the mod builds whole or not at all; while the grey A and B
have no hash it builds nothing, and the mod is hidden in the launcher until they are recorded.

Why one group (seen live on 1.0.0, 2026-11-29): the grey discs are not only the star signs' style. The level's
speech bubbles are typeset from them (1-1's first underwater bubble: stick + (X) / (Y), the grey X and Y, which
the core replaced there), so a bubble of the jump or swim boost would show the grey A and B. The pause menu keeps
the level in view beside it, with its (A) BACK (B) SELECT, so a grey (B) left alone in a bubble and the light (B)
drawn as A would sit on one screen. That joins the grey A/B to the light and thick-ring A/B. The controller
pictures exchange A with B too, on the same controls pages as those prompts, so they join; each picture is one
entry that also exchanges X with Y, so the light X/Y (on the same pages, and on Controller Select beside the small
picture) joins, and with it the thick-ring X/Y (the dark pop-ups open over those pages), the grey X/Y and the star
signs (the bubbles and signs share the level). A texture has one entry, so a picture cannot be split.

## Tried live (2026-11-14)

The core log: `Texture replacement: 17 textures from "...Tropical Freeze Xbox prompts\textures\catalog.json"`,
then `Texture replaced:` for every entry but the grey X and Y (not loaded in that run). On screen (mod off, then
on): Game Select (Y) COPY (X) ERASE (B) BACK (A) SELECT, then (X) COPY (Y) ERASE (A) BACK (B) SELECT; Controller
Select and its pop-up (B) NO (A) YES, then (A) NO (B) YES; the Pro Controller page with the picture's letters and
(Y)(X) Ground Pound, (B)(A) Jump, then (X)(Y) and (A)(B) with the picture's Y on top and B on the right; the
handheld and Joy-Con pages likewise; the map (A) SELECT, then (B) SELECT; Inventory with the faded (A) ADD, then a
faded (B) ADD; the star sign (Y) / (X), then (X) / (Y); the pause menu.

## Where the textures live in the game file (`source`)

Every texture of the mod file is in `romfs/UI/UIPak.pak`, a Retro Studios `RFRM` `PACK` like Metroid Prime
Remastered's, but **big-endian** and with a shorter table: `ADIR` entries of 36 bytes (type, 16-byte asset ID, then
the asset's offset and size as big-endian 64-bit numbers). A `TXTR` asset has a `HEAD` (format `0x37` for
Astc5x5Unorm, width, height, all big-endian) and a `GPU ` section whose data, 28 bytes into it, is **one zlib
stream** when the byte 24 bytes into the section is `0x0D` (every texture here); `0x0C` and `0x08` mark other forms,
not worked out (no button texture uses them). Inflated, the stream is the first level, block-linear from its first
byte.

Since no chain step reads this pack, each source names the zlib stream by its place in the file: `offset:<n>` (the
stream's first byte in `UIPak.pak`), then `zlib` (inflated from there), then `blocklinear:<n>`. Unswizzled that way
and hashed as the core does, all 17 recorded textures matched their recorded hashes: **confirmed**. The offsets are
for 1.0.0, the base game the recording was made on; an update that replaces `UIPak.pak` moves them.

A step that reads the pack itself would keep the sources right across versions: `pack:TXTR:<asset id>` for this
big-endian form of `RFRM` (told from Metroid Prime Remastered's little-endian one by its byte order) and a
`gpu-zlib` for its GPU section. The asset IDs, for that day:

| Texture | Asset ID | Block height (GOBs) |
|---|---|---|
| `a_light` | `f757eedb9d7643489813e06bf6c36a7c` | 2 |
| `b_light` | `ccccb7952d874f83a16f90d282207662` | 2 |
| `x_light` | `0c1bf306add74431892c59eb31f87499` | 2 |
| `y_light` | `3df37e23346741a4b785f978ccd9a10c` | 2 |
| `a_dark` | `0157bff73c0241b1a69a72d56c9b5a88` | 2 |
| `b_dark` | `af925afa347c415ca5acacf1593d5695` | 1 |
| `x_dark` | `5f2d36c00f434ad485e82077390c91b9` | 2 |
| `y_dark` | `0b021e44ef234871a373d63438429ec0` | 2 |
| `x_grey` | `133ef36cd9df407b8486607df729bb94` | 2 |
| `y_grey` | `5c4c2759e9ec4ded91679243838c9bd3` | 2 |
| `sign_yx` | `ebe4953087f441c2ae91bc2279579ee8` | 4 |
| `sign_yx_grey` | `4f941d82a980464984cb02330fa3d52a` | 4 |
| `pro` | `c798c52dbe504a3fafbe46f0e17ad4dd` | 8 |
| `pro_small` | `049e9ed629f14065a82833cef21f5258` | 4 |
| `handheld` | `1913ca915f0d443d8e6972a0ac06b6fa` | 8 |
| `joycons` | `e8cb581b59974389bab58ec3d30a18d4` | 8 |
| `joycon_r` | `1d5978e7852a4aa0a1c67f65b6d1aab0` | 8 |

The grey A and B (never recorded) were not looked for.

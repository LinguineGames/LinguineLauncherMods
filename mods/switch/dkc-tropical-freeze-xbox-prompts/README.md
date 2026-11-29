# Donkey Kong Country: Tropical Freeze: Xbox prompts

Recipe: [recipe.json](recipe.json). Title `0100C1F0051B6000`, recorded on **1.0.0** (the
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

- **A and B in the grey sign style** were never loaded (only grey X and Y, from the Y / X sign). The group is
  left out until someone records them; the grey X/Y group is built, since the sign that shows them carries no A
  or B. A sign of another pair (a "B / A" jump sign, say) would be its own texture, not recorded here.
- Later tutorial signs and shops (Funky's Flights could not be reached: the path past 1-1 opens only once it is
  cleared) were not recorded; any face-button texture there shows its own letter. Record, add, build again.
- The single Joy-Con pictures shown small (`84031D2F`, `E860A33D`, `F59192E5` and others, 64x128 and 128x64) have
  button blobs too small to hold letters: left alone. Sideways Joy-Con prompts use direction dots, not letters.

## Tried live (2026-11-14)

The core log: `Texture replacement: 17 textures from "...Tropical Freeze Xbox prompts\textures\catalog.json"`,
then `Texture replaced:` for every entry but the grey X and Y (not loaded in that run). On screen (mod off, then
on): Game Select (Y) COPY (X) ERASE (B) BACK (A) SELECT, then (X) COPY (Y) ERASE (A) BACK (B) SELECT; Controller
Select and its pop-up (B) NO (A) YES, then (A) NO (B) YES; the Pro Controller page with the picture's letters and
(Y)(X) Ground Pound, (B)(A) Jump, then (X)(Y) and (A)(B) with the picture's Y on top and B on the right; the
handheld and Joy-Con pages likewise; the map (A) SELECT, then (B) SELECT; Inventory with the faded (A) ADD, then a
faded (B) ADD; the star sign (Y) / (X), then (X) / (Y); the pause menu.

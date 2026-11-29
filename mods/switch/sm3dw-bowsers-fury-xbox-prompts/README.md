# Super Mario 3D World + Bowser's Fury: Xbox prompts

Mod file: [mod.rlmod](mod.rlmod) (a texture part). Title `010028600EBDA000`, recorded on **1.0.0**: the
file is named `[v1.1.0]`, but the core logged `Update none` and ran version 1.0.0. English, RyuLinguine 1.5.88
(b730ec57), 2026-11-15. One game section covers both games: they are one title and share the font.

## Where it was recorded

The game select (both games), 3D World: Start, Select a character (L + R Join, (A) OK), the opening, the
World 1 map with its first tutorial ((B) Jump) and the 1-1 bubble, the map menu and every Guides page
(Dual and Single Joy-Con Controls, Action Guide, touch cursor, amiibo, Snapshot Mode, Connect and Play), World 1-1
with its pause menu and Options, Exit Course, Exit to Title Screen; Bowser's Fury: Start, the opening, the first
steps at Lake Lapcat ((R) Look around), the pause menu and every Guides page (with Two-Player Mode Controls, the
Action Guide scrolled down). Every single-level texture, every small BC4/BC5 texture and every large BC4 sheet was
decoded and looked at as contact sheets.

## The game's face-button textures

Like Super Mario Odyssey, every prompt is typeset from the UI font: a Bc4Unorm 1024x1024 glyph sheet in three
layers, each known by its own hash, stored upside down.

| Texture | Format, size | What it is |
|---|---|---|
| `577347D14A2BE1EF` layer 0 | Bc4Unorm 1024x1024 | Latin letters, digits, punctuation (left alone: the plain letters A, B, X, Y of running text) |
| `087F0506DFBB8C11` layer 1 | Bc4Unorm 1024x1024 | Cyrillic, Greek, symbols, arrows (left alone) |
| `A53E31EC1D75F11A` layer 2 | Bc4Unorm 1024x1024 | kana, and the button glyphs: the A, B, X, Y discs (dark letter cut out), L, R, ZL, ZR, SL, SR, Plus, Minus, the D-pad arrows, both sticks, the sideways-Joy-Con dot glyphs |

The game draws these glyphs in any colour (white on the bars, red on Select a character and the course bubble,
dark in the guides), so one change reaches every prompt of both games. The other 1024x1024, 512x1024 and 400x800
BC4 sheets are the title and number fonts and shapes; no button among them. No separate button texture was found.

## What the mod covers

- **The font's A/B and X/Y** (one entry, one texture): the 56x56 cells of the A and B discs exchanged, and of the
  X and Y discs, as whole BC4 blocks (`move_blocks`; the cells sit on 4-pixel edges at x 112, 168, 224, 280, y 336),
  so the stored bytes are the game's own, only moved. Every face-button prompt of both games follows: (A) OK
  becomes (B) OK, (B) Back becomes (A) Back, Jump (B) / (A) becomes Jump (A) / (B), Dash + (Y) / (X) becomes
  + (X) / (Y), the red (A) on the course bubble becomes a red (B).

## What it does not cover

- **The letters printed on the guides' Joy-Con pictures** (the small X, Y, A, B on the right Joy-Con's buttons)
  stay as they are: they are the plain letters of font layer 0, typeset over drawn circles, and changing them would
  change every A, B, X and Y in all text. They show the Switch pad's own buttons, so the picture still matches
  itself; only the prompts beside it change.
- The sideways-Joy-Con dot glyphs (one dot filled) name a button by place, not letter: correct for any pad, left
  alone.
- Later tutorials, shops and modes were not recorded; since every prompt seen comes from this one font layer,
  they are expected to follow, but that was not seen.
- Recorded on 1.0.0 only. If 1.1.0's font layer has another hash, the entry stops matching: record on it and add
  the hash.

## Tried live (2026-11-15)

The core log: `Texture replacement: 1 textures from "...3D World + Bowser's Fury Xbox prompts\textures\catalog.json"`,
then `Texture replaced: "Super Mario 3D World + Bowser's Fury: the font's A and B glyphs exchanged, and X and Y",
layer 2` (at 10 s, the game select). On screen (mod off, then on): game select (A) OK, then (B) OK; Bowser's Fury
title (B) Back, then (A) Back; its pause menu (B) Back (A) OK, then (A) Back (B) OK; its Dual Joy-Con Controls
Jump (B) / (A), Dash + (Y) / (X), then Jump (A) / (B), + (X) / (Y); the Action Guide's (Y) and hold (B), then (X)
and hold (A); 3D World Select a character (A) OK, then (B) OK; the 1-1 bubble's red (A), then (B); its guides
likewise.

## Where the texture lives in the game file (`source`)

The font sheet is the third layer of the BNTX inside `nintendo_NTLG_DB_002_Switch_50px.bffnt`, a member of the
Yaz0-packed SARC `romfs/LocalizedData/UsEn/LayoutData/FontData.szs` (`yaz0`, `sarc:<member>`, `bffnt:bntx`,
`bntx:0`, `layer:2`). Unswizzled there (block height 16 GOBs, as the BNTX says) and hashed as the core does, layer 2
gave `A53E31EC1D75F11A` and layers 0 and 1 the recorded `577347D14A2BE1EF` and `087F0506DFBB8C11`: **confirmed**,
in the 1.0.0 romfs the recording was made on.

The 1.1.0 update replaces `FontData.szs` (943,937 bytes against 1.0.0's 943,480), and none of its layers hashes to
these three: on 1.1.0 the sheet has other hashes, so the entry, and this source, fit 1.0.0 only until someone
records on 1.1.0. Other languages have their own `FontData.szs` (`EuEn`, `JpJa` and others), not read.

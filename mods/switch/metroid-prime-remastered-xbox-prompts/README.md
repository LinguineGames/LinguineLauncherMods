# Metroid Prime Remastered: Xbox prompts

Mod file: [mod.rlmod](mod.rlmod) (a texture part). Title `010012101468C000`. Recorded on
**1.0.0**: the base game, no update on the machine (the core logged `Metroid Prime Remastered v1.0.0`). English,
RyuLinguine 1.0.0+7060ec539 (the `feature/texture-hash-padding` build), 2026-11-28.

## Where it was recorded

- the title screen (Press (A) to Start), the main menu, Difficulty, the save slots, Options (Controls, Display,
  Sound) with (B) Back and (X) Restore defaults, Extras: the Concept, Character and Soundtrack galleries
  ((B) Cancel, (L) Rotate, (X) Reset, (A) Play)
- a new game: the opening cinematic (skipped from its pause), the Frigate Orpheon's docking hangar, Morph Ball
- the pause screens: Map ((B) Exit, (X) Key/Legend), Inventory (Zoom (X)), Log Book, Options with the
  quit-game question, and the controls pages (View Controls: FPS and Morph Ball Controls, the Joy-Con picture)

Every texture without mip levels and every UI texture with them was looked at on contact sheets. Every BC7 texture
up to 512 pixels in the five UI packs of the game file was also decoded and looked at (below).

Not reached: the scan visor's hints and the Frigate's tutorial messages beyond the hangar (the virtual pad has no
sticks), the Log Book's entries, the Pointer and Hybrid controls pages. Their prompts use the same icons.

## The game's face-button textures

Every prompt is a small icon, a texture of its own (not a font glyph), stored upside down: one set for the front end
(menus before the game) and one for the game.

| Texture | Format, size | What it is | Seen on |
|---|---|---|---|
| `FFCBAC2C7FE3B87C`, `E56DACFF13ABB302`, `42CE328A5FAF1DDC` | Bc7Srgb 36x36, 1 level | the in-game A, B, X: a cyan letter on a dark blue disc | (B) Back (A) Select on the pause menu, (B) Exit (X) Key/Legend on the map, Zoom (X), View Controls (X) |
| `1672622B9D8F3B25` (game file only) | the same | the in-game Y | never seen in the screens reached |
| `7826C2E08FC8AB75`, `1546093E43B03379`, `D118CBAD8C8BB848` | Bc7Srgb 36x36, 1 level | the front end's A, B, X: a pink letter on a dark red disc | Press (A) to Start, (B) Back (A) Select, (X) Restore defaults, (X) Reset |
| `2BA428FAF35D8317` (game file only) | the same | the front end's Y | never seen |
| `0DE0DE23519C6563`, `9E965AF911391695`; `9DF478255A29D678`, `C01FD631AD81EFF9` | Bc7Srgb 36x36, 1 level | gold A and B (an orange letter on a gold disc), in the game's pack and in the front end's | loaded in both; no gold X or Y exists |
| `387A5BA774B86EFE` | Bc7Srgb 1024x1024, 11 levels | the pair of Joy-Cons on the controls pages, the right one's face buttons lettered A, B, X, Y | View Controls (Dual Stick, FPS and Morph Ball) |

None of them needs the padding fix (BC7 rows are never padded).

Checked and left alone: L, R, ZL, ZR, Plus, Minus, the sticks and the D-pad icons, the map legend's letters
(E, M, S, ?: places, not buttons), the Switch console picture (`76CE1080BE3522F5`, its back only).

## What the mod covers

- **A/B**: each A icon is laid anew with its B's bytes and each B with its A's (`replace_with`), in all four sets.
- **X/Y**: each X icon shows a Y, drawn in from the Joy-Con picture's Y (BC7 drawn in R, G and B, `"ground": "rows"`,
  `clear` 3); each Y icon is laid with its X's bytes. The Ys were never recorded: their hashes were worked out
  from the game file (unswizzled and hashed exactly as the core does, the way that gave every recorded icon of the
  same packs its recorded hash), so the mod file vouches for them with the new `unrecorded_ok`. Without them, a Y
  prompt the game draws on a screen not reached would read X beside an X drawn as Y.
- **The Joy-Con picture**: its four letters exchanged in place (A with B, X with Y, `"height": "donor"`), so the
  right button reads B, the bottom A, the top Y and the left X, as on an Xbox pad, and the labels beside each button
  still name that button. First level only (`levels_ok`).
- All in one group: built together or not at all.

In the game, mod off then on (shots in the session scratchpad, `shots\`):

- title: Press (A) to Start became Press (B) to Start (before `n13.png`, after `o03.png`);
- Difficulty: (B) Back (A) Select became (A) Back (B) Select (before, the main menu: `n14.png`; after `o05.png`);
- the Controls options page: (X) Restore defaults became (Y) Restore defaults (`n05.png`, `o06.png`, `o06z.png`);
- the map: (B) Exit, (X) Key/Legend became (A) Exit, (Y) Key/Legend (`o10.png`);
- the pause screens: (B) Back (A) Select became (A) Back (B) Select, and the inventory's Zoom (X) became Zoom (Y)
  (before, the pause Options page: `n11.png`; after, the inventory: `o11.png`);
- View Controls: the Joy-Con lettered Y top, B right, A bottom, X left, and (Y) Show Morph Ball Controls (A) Back
  (`o12.png`, `o12z.png`, `o13.png`).

The core logged `Texture replacement: 13 textures` and `Texture replaced:` for all of them but the two Ys and the
in-game gold B, which no screen reached loaded.

## What it does not cover

- **The Ys are unconfirmed on screen**: no screen reached drew a Y, so their hashes were never seen by the core.
  They were worked out from the game file the same way as the confirmed ones.
- **The Joy-Con picture's smaller levels** keep the old letters: where the game draws it small (the Options page's
  controller), a smaller level may show the Switch lettering.
- The scan visor's hint messages, the Log Book and the other controls schemes were not reached; they are expected to
  use these icons.

## Where the textures live in the game file (`source`)

The romfs is Retro Studios' own: `RFRM` `PACK` files with a table of assets (`ADIR`: type, 16-byte asset ID,
offset, sizes). A `TXTR` asset holds a `HEAD` (format `0x54` for BC7, width, height) and a `GPU ` section packed
with an LZSS of 4-byte units (one flag byte for eight items, a set flag a two-byte back reference: count in the top
four bits plus one, distance in the low twelve, both in 4-byte units). Unpacked, the first level sits block-linear
at the start, block height 1 GOB for these 36x36 icons. The chain is written `pack:TXTR:<asset id>`, `gpu-lzss`,
`blocklinear:<n>`.

- The in-game icons are in `romfs/Preload/MPR1/GuiSysMP1.pak` (also in `romfs/UI/MPR1/UIMP1.pak`), the front end's
  in `romfs/Preload/MPRT/PreloadFrontEndMPT.pak`. Unswizzled and hashed, every recorded icon matched its recorded
  hash: **confirmed** (and the 92x92 title tiles and 256x512 pictures of `StartupUI.pak` matched too).
- **The GPU section is one or more chunks**, each a 4-byte kind (3 for this LZSS) and then its LZSS stream; the
  stream does not mark its own end, so a chunk ends where it has unpacked its share. A texture of one level has one
  chunk (the icons above). A texture with more levels has its smaller levels, block-linear, in the
  first chunk and its first level alone in the next: for a 1024x1024 BC7 texture of 11 levels, 351,744 bytes and then
  1,048,576. A reader that runs one stream over the whole section (as the textures above allow) breaks at the second
  chunk's kind word: most likely the "second form" an earlier reading met in 27 textures of `GuiSysMP1.pak`.
- **The Joy-Con picture is in `romfs/Preload/MPR1/GuiSysMP1.pak`**, asset `39f68c7b9c755643978ee4ba770b3e9b` (format
  `0x54`, 1024x1024, 11 levels): its second chunk, unswizzled with a block height of 16 GOBs and hashed as the core
  does, gave the recorded `387A5BA774B86EFE`. It has **no `source` yet**, because no defined step reaches it: `gpu-lzss`
  is defined for a section of one chunk. Needed: `gpu-lzss` defined over every chunk of the section, laid end to end,
  each chunk's unpacked size known from the `HEAD` (the block-linear sizes of the levels it holds); the source would
  then be `"chain": ["pack:TXTR:39f68c7b9c755643978ee4ba770b3e9b", "gpu-lzss", "offset:351744", "blocklinear:16"]`.
  Until a format version defines that, the picture is built from the recording only.

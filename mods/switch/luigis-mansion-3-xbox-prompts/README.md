# Luigi's Mansion 3: Xbox prompts

Mod file: [mod.rlmod](mod.rlmod) (a texture part). Title `0100DCA0064A6000`. Recorded on **1.4.0**: the base game
with the v327680 update laid over it (the launcher found the update beside the game; the core logged
`Loading update NCA from '...[v327680]...'` and `Luigi's Mansion 3 v1.4.0`), with both Multiplayer Packs. English,
RyuLinguine 1.0.0+7060ec539 (the `feature/texture-hash-padding` build), 2026-11-28.

## Where it was recorded

- the title screen (Press (A) to Start), the Story / ScreamPark / Downloadable Content menu, the file select and the
  save slot list, a new game
- the opening on the bus and at the hotel, skipped where it could be (Minus skips a cutscene)
- the first controllable part: the Lobby, the elevator hall, talking to the staff and the Steward (dialogue boxes
  with their (A) and Yes / No), Luigi's room and the bed, the night-time room after the opening
- the pause menu, the "Quit the game and return to the title screen?" box
- ScreamPark: the DLC notices, Ghost Hunt's rules, players and Controls pages, a practice round and its pause menu

Every texture of one level and the small layered icons were decoded and looked at as contact sheets.

Not reached: the Virtual Boo screen (it comes after the opening's first floor), the elevator's floor buttons, the
Gooigi and Suction Shot tutorials, ScreamPark's other games and their results, Settings. Instead, the game file was
searched for every icon of the button style (below).

## The game's face-button textures

Text names a button with a glyph of the game's font; the world and the dialogue boxes draw buttons as small icons of
their own (64x64 ASTC, 7 levels).

| Texture | Format, size | What it is | Seen on |
|---|---|---|---|
| `A03E01CA7C262AB3` | Bc3Unorm 512x512, 1 level | the font's third page (white glyphs in alpha): circled A, B, X, Y in one row of 72-pixel cells (A at 1, B at 74, X at 145, Y at 218, rows 195-262), with L, R, ZL, ZR, SL, SR, the clusters, D-pad arrows, Plus, Minus, Home | Press (A) to Start; (B) Cancel (Y) Delete (A) Select on the file select; (B) Back (A) Confirm in ScreamPark |
| `37C4DB4E3EF71BFC` | Astc4x4Srgb 64x64, 7 levels | the flat A icon (dark A on a white disc) | the (A) at a dialogue box's corner and beside a Yes / No choice |
| `255DA0741D818630` | Astc4x4Srgb 64x64, 7 levels | the flat X icon, the same style | recorded in the Lobby; not seen loaded in the live run |
| `B587177B61C4C3F1` | Astc4x4Srgb 64x64, 7 levels | the raised X icon (a shaded button side) | the (X) over Luigi's head beside a person, a door, a bed |
| `31FAD76082823B7F` | Astc4x4Srgb 64x64, 7 levels | a greyed A (light A on a grey disc) | loaded with the dialogue boxes (a choice not yet ready) |

None of them needs the padding fix (BC3 and ASTC rows are never padded).

From the game file, never recorded (the mod file holds them, and builds them once a recording does):

- the flat B (`2DE2D693FD6606DB`) and flat Y (`8FA8541D86BCE5CF`), beside the flat A and X;
- a second raised X (`F4287730ADEE31CE`) and its raised Y (`AD4CB2215CCBC0F7`);
- four raised A's (`8C357A0E9FFD3ACA`, `735A97639E578844`, `BB65655752C2461B`, `220B63831D59E693`); no raised B exists.

Checked and left alone: the cluster glyphs and icons (four circles with one filled, a place, not a letter), L, R, ZL,
ZR, SL, SR, Plus, Minus, Home, the stick icons.

## What the mod covers

- **The font's circled A/B and X/Y**: the 72x72 cells exchanged as whole BC3 blocks (`move_blocks`), on block edges:
  A's [0, 192] with B's [72, 192], X's [144, 192] with Y's [216, 192]. Every prompt written as text.
- **The flat A icon** shows a B, **the flat X** a Y, **the raised X** a Y, **the greyed A** a B: the old letter cleared
  and the font's B or Y drawn in at its height (`draw` from the font's alpha, drawn in R, G and B together; the new
  `"ground": "rows"` lays each cleared row with its own shade of the disc). The game has a B and a Y in the flat style
  (below), but they were never loaded in this recording, so the A and X are drawn rather than replaced.
- These change the first level only (`levels_ok`): the icons are drawn at about 40 pixels on a 1080p screen, from the
  first level.
- **Groups**: the font, the four recorded icons, the flat B, the flat Y and the other raised X/Y are **one group**, built
  together or not at all: the flat B becomes the A (replace_with), the flat Y the X, the raised X and Y exchange. They
  were separate groups once, but a builder that can reach the flat B and Y from the game file (and not the font) then
  swapped B to A while the A icon stayed A: two As on one screen, worse than no swap. Each raised A (a B drawn in) stays
  a group of its own: the game has no raised B, so it can never show two Bs.

In the game, mod off then on (shots in the session scratchpad):

- title: Press (A) to Start became Press (B) to Start;
- file select: (B) Cancel (Y) Delete (A) Select became (A) Cancel (X) Delete (B) Select;
- the Lobby: the (X) over Luigi's head beside the Steward became (Y);
- the Steward's Yes / No: the (A) beside No became (B).

## What it does not cover

- **The flat B and Y icons, the second raised X/Y and the raised A's** until a recording holds them (above). If the
  game draws a flat B before then, it shows B next to a flat A drawn as B: two Bs. Not seen in the screens reached.
- **The flat X** was not seen loaded in the live run (the world prompt there was the raised X), so its swap is
  unconfirmed on screen; it was built and its hash is the recording's.
- **The Virtual Boo screen**, the elevator and the tutorials were not reached; their prompts are expected to be these
  icons and font glyphs, not seen.
- **Pictures of the controllers** (none were met in the screens reached).

## Where the textures live in the game file (`source`)

The romfs is not SARC/BNTX: Next Level Games' engine keeps each scene as `<name>.data` (zlib streams laid end to end,
an index in `<name>.dict`) with a `.patch` from the update beside it. The icons are in `romfs/global.data`: inflated,
their bytes sit raw, block-linear with a block height of 2 GOBs, at the offsets in the mod file (`zlib`, `offset:<n>`,
`blocklinear:2`). Unswizzling there and hashing as the core does gave `37C4DB4E3EF71BFC`, `255DA0741D818630`,
`B587177B61C4C3F1` and `31FAD76082823B7F`: **confirmed**. The B, Y and raised icons come from the same walk (each at a
512-byte step with the same corner), not seen by the core: not confirmed. The offsets are in the inflated base file;
the update's `global.patch` (a binary patch the game applies itself) was not read, so an offset could move once it is
applied, though every confirmed icon matched the 1.4.0 recording without it.

**The font page is in `romfs/init.data`**: inflated (the same `zlib` as `global.data`), its bytes sit raw at
offset 111,013,256, block-linear with a block height of 16 GOBs (`zlib`, `offset:111013256`, `blocklinear:16`).
Unswizzled there and hashed as the core does, it gave the recorded `A03E01CA7C262AB3`: **confirmed**. An earlier
search missed it; the base file is enough, as for the icons (the update's `init.patch` was not applied, and the
1.4.0 recording matched without it). With it every texture of the one group has a source.

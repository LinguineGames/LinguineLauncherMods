# Pokémon Violet and Scarlet: Xbox prompts

One mod for both games, one mod file, [mod.rlmod](mod.rlmod): Violet's section holds the texture part, and
Scarlet's section `extends` Violet's (by its title id).
Violet's notes come first; [Scarlet's](#pokémon-scarlet) follow.

## Pokémon Violet

Mod file: [mod.rlmod](mod.rlmod), Violet's section. Title `01008F6008C5E000`, recorded on **4.0.0** (base v0 with
the 4.0.0 update), English, RyuLinguine 1.5.88, 2026-11-14. Scarlet (`0100A3D008C5C000`) loads every one of these
textures with the same hash; its section extends this one, so a texture added here (a partner
filled in) is added to both.

### Where it was recorded

A new game from the title screen: the intro, the house, Options, the bag, the main menu (X), the boxes, the
Pokémon summary (all pages), the walk to the beach, the first battle (Battle, moves, Move Info, Pokémon, Bag, the
win), the Pokédex and Rotom Phone (map, with its tutorials), and the field after it. Every texture loaded was
decoded and looked at as contact sheets, and the spike's detector was run over all of them (single buttons, every
channel): it found exactly the eight textures below and nothing else.

### Violet's face-button textures

| Texture | Format, size | What it is | Seen on |
|---|---|---|---|
| `C8F20C35A8D2D2AD` | Bc4Unorm 32x32 | A: white disc, letter cut out | every button bar, dialog boxes, menus |
| `8C545E103DFA09BC` | Bc4Unorm 32x32 | B, same style | Back on every page, battle |
| `4869FAA720900F03` | Bc4Unorm 32x32 | X, same style | main menu (X Make Lead Pokémon), summary, boxes, Rotom Phone (X →) |
| `2F89497931BC10F4` | Bc4Unorm 32x32 | Y, same style | Options, summary, boxes |
| `6FD26923FB1C067C` | Bc4Unorm 40x40 | A, same style, larger | summary, Moves and Stats: A Change Moves |
| `E86AA26AABFE6009` | Bc5Unorm 52x70 | Y, a tinted style: dark letter in R, disc in G, coloured by the game | Rotom Phone's orange exit pill, field quest banner (Y Check), battle (Y Check Status, Move Info) |
| `91EA5AE2851E9631` | Bc5Unorm 52x70 | A in the tinted style | loaded during the intro; where it is drawn was not seen |
| `941A1BB0CE8D2241` | Bc5Unorm 450x80 | the title screen's PRESS (A) BUTTON | title screen |

Never loaded in the recorded play: a 40x40 X or Y, and a tinted B or X. The game file holds all four (see
[the sources](#where-the-textures-live-in-the-game-file-source)) and no 40x40 B at all; the mod file gives them their
hashes and sources:

| Texture | Format, size | What it is | Where the game file has it |
|---|---|---|---|
| `0B7B506D457CBD49` | Bc4Unorm 40x40 | X, the 40x40 style | `icon_key_x_40px_00^s` |
| `7F34251640C5536F` | Bc4Unorm 40x40 | Y, the 40x40 style | `icon_key_y_40px_00^s` |
| `5519720EDD56FA28` | Bc5Unorm 52x70 | B in the tinted style | `icon_key_b_52px_00^t` |
| `7FB59F77481B659D` | Bc5Unorm 52x70 | X in the tinted style | `icon_key_x_52px_00^t` |

The same small style holds L, R, ZL,
Plus, Minus and the arrows (left alone). Text is drawn from R8Unorm 2048x2048 glyph atlases filled as text needs
them; no button glyph was seen in running text (the tutorials write "X Button" in words).

### What the mod covers

Two groups, each built whole or not at all, so no screen shows half a swap:

- **A/B**: the small A and B, the tinted A and B, each laid anew with its partner's bytes; the **40x40 A** drawn
  as B (the B from the small B: the game file has no 40x40 B, so none can appear beside it); and the **title
  screen**, PRESS (A) BUTTON shown with the B: the A is cleared from its disc in both channels and the B of the word
  BUTTON, from the same texture, drawn there. Only the disc's blocks change.
- **X/Y**: the small, 40x40 and tinted X and Y, each laid anew with its partner's bytes.

The 40x40 X and Y and the tinted B and X were never recorded: their hashes are the game file's textures unswizzled
and hashed as the core does, and a build from the game file checks every one. They give their partners pixels, which
`unrecorded_ok` does not allow (a build from a recording could not read them), so they carry no `unrecorded_ok`: the
makers' tool, building from a recording, leaves both groups out; the core, building from the game file, builds them.

### What it does not cover

- The tinted and 40x40 buttons were not seen on screen in the live check (2026-11-29): their swaps are built and
  hash-checked from the game file, not looked at.

### Tried live (2026-11-29)

Built by the published core (Kraken) from the person's Violet and Scarlet 4.0.0: 12 entries each, nothing left out.
Violet, a new game in a throwaway launcher: the core log `Texture replacement: 12 textures from "...Violet Xbox
prompts\textures\catalog.json"`, then `Texture replaced:` for the title screen, the small B, A and Y. On screen: the
title PRESS (B) BUTTON (the thumbnail), the look screen (B) Select (A) Back, the main menu (A) Back, Options
(B) Confirm (X) Restore Defaults (A) Back; no unswapped A, B, X or Y beside them.

### Tried live (2026-11-14), with the earlier recipe

The core log: `Texture replacement: 8 textures from "...Violet Xbox prompts\textures\catalog.json"`, then
`Texture replaced:` for the title screen, the tinted Y, the small Y, B, X and A, and the 40x40 A. On screen
(mod off, then on): title PRESS (A) BUTTON, then PRESS (B) BUTTON; Options (A) Confirm (B) Back, then
(B) Confirm (A) Back; summary (A) Change Moves, (Y) Rearrange Moves, then (B) Change Moves, (X) Rearrange Moves;
Rotom Phone (Y) exit and (X) →, then (X) exit and (Y) →.

## Pokémon Scarlet

Mod file: [mod.rlmod](mod.rlmod), Scarlet's section. Title `0100A3D008C5C000`, recorded on **4.0.0** (base v0 with
the 4.0.0 update), English, RyuLinguine 1.5.88, 2026-11-14.

Scarlet draws its prompts from the very textures Violet does: every texture of
Violet's section was recorded in Scarlet with the same hash, format and size, and the mod built
from Scarlet's recording is byte for byte the one built from Violet's. So Scarlet's section only `extends` Violet's and
gives Scarlet's game name, title ID, mod name and what it was recorded on; the textures, entries and groups are
Violet's, and a fix there is a fix for both.

### Where it was recorded

A new game from the language screen: the bedroom, Options, the bag, the house, the yard, and the Rotom Phone's
map (with its tutorial); then, on a save carried over from Violet's recorded play (the two games read each
other's saves), the title screen, the main menu, the Pokémon summary (all pages) and the Rotom Phone again.
Every 32x32 and 40x40 BC4 texture and every 52x70 BC5 texture loaded was decoded and looked at as contact sheets:
the same button set as Violet (small A, B, X, Y, L, R, ZL, ZR, Plus, Minus, the stick icons; the 40x40 A; the
tinted A and Y, and a tinted L stick icon), and no partner Violet's section is missing.

### What the mod covers, and what it does not

The same as Violet's: see [its notes](#pokémon-violet). A 40x40 X or Y and a tinted B or X were not loaded in
Scarlet either; their hashes and sources, from the game file, are in Violet's section, and Scarlet's game file gives
the same (its build from the core: 12 entries, nothing left out).

### Tried live (2026-11-14), with the earlier recipe

The core log: `Texture replacement: 8 textures from "...Scarlet Xbox prompts\textures\catalog.json"`, then
`Texture replaced:` for the title screen, the tinted Y, the small Y, B, X and A, and the 40x40 A. On screen
(mod off, then on): title PRESS (A) BUTTON, then PRESS (B) BUTTON; summary (A) Change Moves, (Y) Rearrange Moves,
(B) Back, then (B) Change Moves, (X) Rearrange Moves, (A) Back; Rotom Phone (Y) exit and (X) →, then (X) exit
and (Y) →.

## Where the textures live in the game file (`source`)

Read 2026-11-29 from the person's Violet and Scarlet, each base v0 with the 4.0.0 update (the version recorded).
Violet keeps nearly the whole romfs in Game Freak's `romfs/arc/data.trpfs` (8 GB in Violet 4.0.0), with its index
`romfs/arc/data.trpfd` beside it; Scarlet's index is byte for byte Violet's. Every table is FlatBuffers:

- **The TRPFD**: the hashes of 408,641 files (sorted), the names of 23,589 `.trpak` packs, which pack holds each file
  (left out for pack 0: FlatBuffers' default), and each pack's size.
- **The TRPFS**: `ONEPACK`, a zero, its table's offset, then the packs; the table: the packs' hashes (sorted) and
  their offsets.
- **A TRPAK**: its files' hashes and, for each, how it is stored (3 Oodle Kraken, 255 as it is), its size unpacked
  and its bytes.

**The hash** is FNV-1a 64 with Game Freak's own offset basis, `0xCBF29CE484222645` (the standard one ends `…2325`,
which is why the packs' hashes did not match before): of a file's path (`appli/data/title/title_body_b_00.arc`), and
of a pack's name as the index spells it (`arc/applidatatitletitle_body_b_00.arc.trpak`, the path of one of its files
with the slashes left out). All 23,589 pack names hash to the TRPFS's table.

The prompts are in the layouts: each `.arc` is a SARC whose `timg/__Combined.bntx` holds the layout's textures, by
name (`icon_key_a_32px_00^s`). The same textures, with the same hashes, are in dozens of layouts; the sources use
four language-neutral ones, so a build reads four packs:

| Texture | Name in the BNTX | Layout |
|---|---|---|
| `a_small`, `b_small`, `x_small`, `y_small` | `icon_key_a_32px_00^s` (`b`, `x`, `y`) | `appli/data/picnic/picnic_wash_00.arc` |
| `a_medium`, `y_medium` | `icon_key_a_40px_00^s` (`y`) | `appli/data/picnic/picnic_wash_00.arc` |
| `x_medium` | `icon_key_x_40px_00^s` | `appli/data/waza_remember/waza_remember_top_00.arc` |
| `a_large`, `b_large`, `x_large`, `y_large` | `icon_key_a_52px_00^t` (`b`, `x`, `y`) | `appli/data/hud_buttonguide/hud_buttonguide_top_00.arc` |
| `title` | `grptext_title_pressbutton_00^t` | `appli/data/title/title_body_b_00.arc` |

Each chain is `["trpfs:<layout>", "trpak:<layout>", "sarc:timg/__Combined.bntx", "bntx:<name>"]` on
`romfs/arc/data.trpfs`. The files are Oodle Kraken, decompressed by the RyuLinguine core's own decoder (written from a
specification, no Oodle library); it unpacked every one of the 8,444 files of the 1,233 `appli` packs read, none
refused. Every source was confirmed by its hash in Violet and Scarlet 4.0.0.

**In the game file, never recorded**: the tinted B and X, and the 40x40 X and Y, hashed as the core hashes them;
no 40x40 B was found in any layout. They are filled in (2026-11-29), so the tinted A and Y take their partners whole
rather than drawn, and the 40x40 X and Y are exchanged; each source was confirmed by a build from the game file,
which checks the hash.

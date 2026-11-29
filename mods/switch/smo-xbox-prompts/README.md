# Super Mario Odyssey: Xbox prompts

Mod file: [mod.rlmod](mod.rlmod) (a texture part). Title `0100000000010000`. Recorded on **1.0.0**: the base game with no update. The core
logged `Update none` and `SUPER MARIO ODYSSEY v1.0.0`. English, RyuLinguine 1.5.93, 2026-11-28.

## Where it was recorded

- the boot screen (the Joy-Con pictures)
- the mode select of a new file, Start with A
- the opening and the "Skip the movie?" box
- the title screen (Resume, Resume 2P, New Game, Action Guide, Options)
- Options, Controls (scrolled to Map Controls), Data Management and Load (the file select)
- the Cap Kingdom wake-up: Look Around, then (B) Jump, then the first walking prompts (L Run, B Jump, R Look Around)
- the pause menu (Continue, Two Players, Action Guide, Save, Options)

The recording's one-level textures were decoded and looked at as contact sheets: every BC4 font sheet, the ASTC
and BC4 layout pictures, and the small RGBA ones.

Not reached:

- the Odyssey's world map
- a capture and its prompts
- the shop
- the map screen (Minus was bound to the camera for driving)
- Action Guide (it opens the system's manual, which the core does nothing with)

Instead, the game file was checked for every other place a button could be drawn (below).

## The game's face-button textures

Every prompt is text. Layouts and messages write a button as a glyph of one font, **DeviceFont80**. That font's
sheet is one BC4 texture holding the glyphs:

- the A, B, X and Y discs
- L, R, ZL, ZR, SL and SR
- Plus and Minus, the D-pad arrows and the sticks
- the face-button cluster with one button filled

| Texture | Format, size | What it is | Seen on |
|---|---|---|---|
| `6B7176C69C2DBAE1` | Bc4Unorm 512x1024, 1 level | DeviceFont80's glyph sheet, stored upside down; the A, B, X and Y discs are 65x67 cells in one row (A at 163, B at 244, X at 325, Y at 406, rows 857-923) | (A) Confirm on the title screen, mode select and menus; (B) Back and (Y) Reset on Options and Controls; (B) Jump in Cap Kingdom |

This is the texture the prompt-swap spike found (RyuLinguine `feature/prompt-swap-spike`, `PromptSwaps.json`). Its
hash is the same on this version.

Checked and left alone:

- **The cluster glyphs** (four circles with one filled) show *where* the button is, not a letter. The East button
  is East on an Xbox pad too, so they are right as they are.
- **The other font sheets** are text only, no button glyphs:
  - TitleFont60: `89DC5117`, `67A4FFD6`, `2BECDBF2`
  - MessageFont38: `3684BEEC`, `979F7AD3`
  - HeadFont72: `D0D303F9`
- **Every layout's own textures** (all 173 `LayoutData/*.szs`, 519 textures, listed by name): no button pictures.
  `IconHardKeyParts`, which places the button icons, has only an 8x8 dummy; the icon is DeviceFont text.

## What the mod covers

- **The button font's A/B and X/Y**: the cells are exchanged as whole BC4 blocks (`move_blocks`):
  - A's [160, 856, 72, 68] with B's [240, 856];
  - X's [320, 856, 72, 68] with Y's [400, 856].
- The discs sit 81 pixels apart, which is not on block edges. So each box is the block-aligned one around its
  disc, with clear ground on every side. A moved disc lands one pixel right of where the old one sat, inside its
  cell, which does not show at any size the game draws it.
- This covers every prompt the game writes with these glyphs, in every layout and message, for both players.

## What it does not cover

**Pictures of the controllers themselves.** These are photographs and drawings of Joy-Cons and the Pro Controller
whose buttons carry the Switch's letters. They show the hardware, not a prompt, so they are left as they are:

- the boot screen's "Try playing with detached Joy-Con controllers" (BootLoading: MyControllerJoyCon,
  MyControllerStrap, MyControllerOther)
- the mode select's picture (SelectModeParts: MyImageModeAW)
- the Two Players guide (ControllerGuideMulti: NyImageMulti00, NyImageMulti01)
- the amiibo guide (ControllerGuideAmiibo: MyImageAmiiboTouch)
- the controller videos beside tutorials (PlayGuideMovie)

## Where the texture lives in the game file (`source`)

The source is `romfs/LocalizedData/USen/LayoutData/FontData.szs`: Yaz0, then SARC member `DeviceFont80.bffnt`, the
BNTX inside the BFFNT, its texture 0, layer 0.

It was found by walking the archive with the same Yaz0 / SARC / BFFNT / BNTX reader as New Super Mario Bros. U
Deluxe's mod file, unswizzling each texture's first level with the BNTX's own block height, and hashing it as the
core does. It hashed to `6B7176C69C2DBAE1`: **confirmed**.

`EUen` has the same `FontData.szs` (same size). Other languages' font archives were not checked; a language whose
DeviceFont differs would have its own hash.

## Tried live (2026-11-28)

The core log:

- `Texture replacement: 1 textures from "...Super Mario Odyssey Xbox prompts\textures\catalog.json"`
- `Texture replaced: "Super Mario Odyssey: the button font's A and B discs exchanged, and X and Y", layer 0` at 26 s

On screen, mod off then on:

- the title screen's (A) Confirm became (B) Confirm;
- Options' (B) Back (A) Confirm became (A) Back (B) Confirm;
- Controls' (Y) Reset (B) Back became (X) Reset (A) Back;
- Cap Kingdom's L Run (B) Jump became L Run (A) Jump.

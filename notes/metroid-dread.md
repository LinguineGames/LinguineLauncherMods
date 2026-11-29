# Metroid Dread: no texture recipe

Title `010093801237C000`. Looked at on **2.1.0**: the base game with the v327680 update laid over it (the core
logged `Loading update NCA from '...[v327680].nsp'` and `Metroid Dread v2.1.0`). English, RyuLinguine
1.0.0+7060ec539 (the `feature/texture-hash-padding` build), 2026-11-28.

**There is no recipe.** Every face-button prompt is a small texture of its own, and its source in the game file is
known exactly, but the core never sees those textures load: none of them is ever recorded, so texture replacement
cannot change them either.

## Where it was recorded

- the title screen (Press (A)), Adjust Brightness ((L) slider, (A) Accept) and its question ((B) Cancel, (A) Accept)
- Samus Files ((B) Back, (A) Accept, Boss Rush (R)), File 1 - Select Difficulty
- the opening (text, the intro video and the ship scenes; most of it cannot be skipped) up to the first control
  in Artaria
- the map ((B) Close, (Y) Highlight Icons, (A) Remove Marker, (X) Global Map, Map Controls with L, ZL, ZR and the
  stick), the Mission Log ((ZL) Events, Tutorials (ZR)), the Samus page, and Options from Minus (Adjust
  Brightness, Rumble, amiibo, System; (B) Close, (A) Accept)

307 textures were recorded (render-target-sized frames deleted as they came). Every texture without mip levels was
looked at on contact sheets: none holds a button. The only small textures recorded are two `R8Unorm` 32x32 ones
(not buttons); **no `R8G8B8A8` texture of 32x32 or 50x50 was recorded at all**, though every screen above drew
the 32x32 button icons.

Not reached: the first tutorial hints in play (the virtual pad has no sticks), the controls picture
(`nxcontrols.bctex`, below; the Options of this version have no controls page reached here).

## The game's face-button textures

MercurySteam's engine keeps each UI texture as a loose file, `romfs/textures/gui/textures/<name>.bctex`. Every
button prompt (in menus, in the map, beside the text) is one of these, drawn as a picture of its own (a dark
letter on a white disc); the game's text font (a static `Bc3Srgb` 2048x1024 atlas, recorded as
`1927298E00F4FE94`) holds no lettered button.

| File | Format, size | What it is | Hash worked out from the file |
|---|---|---|---|
| `texturetext_a`, `_b`, `_x`, `_y` | R8G8B8A8 32x32, 1 level | the A, B, X, Y icons | `2E70F848EAF39A0C`, `EA955F50A6E71E2B`, `23426A384D78FD7F`, `AC57A2505043CD9F` |
| `texturetext_a_20`, `_b_20`, `_x_20`, `_y_20` | R8G8B8A8 32x32, 1 level | the same, with a smaller letter | `128ECCD65A871326`, `45DE249EE5711A56`, `4EDA727C2D83D807`, `0F24635F7E9B2D50` |
| `texturetext_big_a` | R8G8B8A8 50x50, 1 level | a large A icon | `664B970CE0EF4EF9` |
| `nxcontrols` | R8G8B8A8 1024x512, 1 level | the controls picture | not looked at further |

None needs the padding fix (4-byte formats are never padded). Also there and left alone: `texturetext_dbuttons`
(the four discs, no letters), L, R, ZL, ZR, SL, SR, Plus, Minus, Home, Capture, the sticks and the D-pad.

## Why textures cannot reach the prompts

The hashes above are each icon's first level unswizzled (block height 4 GOBs for 32x32, 8 for 50x50) and hashed
as the core does, the same way that gives the recorded hash of every UI texture of the same folder that *was*
recorded (below). None of them was in the recording, on screens that showed them.

The likely reason is in the core: RyuLinguine records and replaces a texture only where it converts the texture's
bytes read from guest memory (`Texture.ConvertToHostCompatibleFormat`). When a game uploads a texture with the DMA
engine as one complete copy into a texture the cache already holds, `DmaClass` hands the bytes straight to
`Texture.SetData`, which uploads them to the host without that conversion, so the texture is neither recorded nor
replaceable (the "never loaded from guest memory" limit of the tool's README). The UI textures that were recorded
are large ones, or of sizes whose copy is not one whole block-linear surface; the 32x32 icons are exactly two GOBs
wide, the case that takes the direct path. This was read from the code, not traced at run time.

Changing that would be a change to the core (the replacement applied on the DMA path too), not a recipe; it is not
started. With it, the icons could be exchanged whole (`replace_with`: A with B, X with Y, in both sizes; the big A
has no big B, so it would need a B drawn in), and every source below is known.

## Where the textures live in the game file (`source`)

A `.bctex` is `MTXT`, a 4-byte version, then a gzip stream; inflated, a 0x78-byte header (width, height, sizes,
the name at the end) and an NVIDIA XTX file (`DFvN`, blocks `HBvN`: type 2 the texture's info, format `0x25` for
R8G8B8A8, type 3 its block-linear bytes). A chain for it would read `["mtxt-gzip", "xtx:0", "blocklinear:<n>"]`.

Confirmed byte for byte on the textures of the same folder that were recorded: `gamma-adjust` =
`28D1F9AE0CB40295`, `hud_tileset` = `24F6C7EF17696A2D`, `grid_tile` (80x70) = `83121C15BB73C276`, `czdr-rwk`,
`difmode_normal`, `areanames_artaria`, `gui_ornaments`, `loadingscreentileset`, `samusicon_anim`,
`samussuit-power` and `white`, each unswizzled from its file and hashed to its recorded hash. The icons' hashes
come from their files the same way but are **unconfirmed**, since the core never saw them.

## Tried, 2026-11-28: the core's DMA-path fix, and shelved

A RyuLinguine change (branch `feature/texture-dma-path`, 93cd1a42b, not merged) made recording and replacement see
whole textures the DMA and inline-to-memory engines upload straight into a cached texture. A live run on 2.1.0 with it
recorded none of the icons above (no 32x32 or 50x50 texture at all, and no "uploaded whole" line), so the game must make
them another way: a GPU copy from another texture, or a write into part of a larger one. Finding which needs a debug
build logging Dread's small uploads. Shelved as too complex for now (2026-11-28); the branch is kept.

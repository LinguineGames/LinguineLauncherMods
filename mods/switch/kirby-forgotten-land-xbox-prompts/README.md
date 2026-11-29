# Kirby and the Forgotten Land: Xbox prompts

Mod file: [mod.rlmod](mod.rlmod). Title `01004D300C5AE000`. The files were read on **1.1.0** (base with the 1.1.0
update laid over) by the makers' tool [tools/kirby-xbox-prompts](../../../tools/kirby-xbox-prompts/README.md),
2026-11-28; the glyph sheet's hash is from **1.0.0** (the prompt-swap spike) and is not checked on 1.1.0 yet.

Shows the button prompts as an Xbox pad has them: the Switch's A (right) is drawn as B, B (bottom) as A, X (top) as Y
and Y (left) as X.

**Hidden in the launcher for now**: the glyphs in running text have no source in the game file (below), and every
part of the mod is one group, so a core building from the game file builds none of it. No thumbnail yet, for the
same reason.

## What the mod file holds

Both parts of the type `ryulinguine.mod`: an **archive part** (`archive_edit`: files laid over the game's romfs, kind
`files`) and a **texture part** (`texture_recipe`: the texture replacement's catalog, kind `textures`).

1. **The shared buttons** (`lyt/Cmn/BtnIcon/Parts.arc.cmp`, a 4-byte size then a zstd frame: `sized:u32le`, `zstd`):
   every layout that places the common button part shows the picture its animation names. In the eight animations
   `anim/CmnBtnIcon(Large)_Btn{A,B,X,Y}.bflan` each texture name is exchanged with its partner's (`BtnIconA^t` with
   `BtnIconB^t`, X with Y, and the Large ones): one letter in each, 8 bytes (`exchange_strings`, one string each).
   The textures are not touched, and their names in the BNTX are left alone, since the BNTX name dictionary is a
   lookup tree that a rename would break. Tried in the game on 2026-11-14: the corner prompt changed from A to B.
2. **Private copies of the A picture**: `Arena/Entry`, `Cmn/HeroPanel` and `MgameBall/Game` each carry their own
   `BtnIconA^t` inside their own `timg/__Combined.bntx`, so the animation rename does not reach them. On 1.1.0 each
   copy's texture info is byte for byte the shared `BtnIconA^t`'s (BC5_UNORM, 128x128, 1 mip, 16384 bytes, tile
   mode 0, block height 2^2) and its pixels are the same picture, so the shared `BtnIconB^t`'s pixels are written in
   the copy's place (`copy_texture`, guarded by `before_sha256`, the copy's picture as the game has it). 979 of the
   16384 bytes differ. No private B, X or Y copy exists on 1.1.0.
3. **The glyphs in running text** (the texture part): a prompt inside a line of text ("Press ⓐ") is a glyph from a
   BC4 1024x1024 font sheet (hash `539DD0338ADC3F10`) that no file of the game holds whole, so its six cells are
   exchanged as the texture loads (`swaps`). The entry is the prompt-swap spike's.

Each file's `sha256` is the SHA-256 of its bytes unpacked, before any edit: a version of the game whose file differs
leaves the edits of that file out, so the mod fits 1.1.0 until someone reads another version.

## Groups

**One group for everything** (`A/B and X/Y`): the archive edits of both pairs and the glyph swaps are built together
or not at all. The glyph sheet has no source in the game file (it is filled as text needs glyphs), so a core
building from the game file cannot build the glyphs; if the icons were built without them, a screen would show an
icon B beside a text "Press ⓐ" for the same button: two names for one button, worse than no swap. So the mod is
hidden in the launcher until the glyphs can be built from the game file too, as Luigi's Mansion 3's icons are one
group with its font.

The makers' tool builds all three parts from the person's own game files, so it is not held back by this.

## Not covered

The Quad prompts (drawn by position), and a letter the text puts over a circle. Kirby draws a text box once, so a
swapped glyph shows when the box is next drawn. The spike's other Kirby entry, "composed A to B" (a BC5 128x128
texture replaced whole), is left out: parts 1 and 2 cover that picture in the files; it is the fallback if a layout
turns out to draw the shared `BtnIconA^t` without the animations.

## Making the mod file again

From an extracted romfs (base with the update laid over), in `tools/kirby-xbox-prompts`:

    py -3.12 -I make_mod.py --romfs "<extracted romfs>" --write-mod ../../mods/switch/kirby-forgotten-land-xbox-prompts/mod.rlmod

It reads the four files' hashes and the private copies from the game files and writes this file as it is here.

# Kirby Xbox prompts

**A maker's tool, not yet a mod of the repository.** Kirby's mod is archive edits (files laid over the game's
romfs), not a texture recipe: it is another format its core is to define (`ryulinguine.file-recipe`, say; a
format belongs to its core, see `spec/README.md`), not built yet. Until RyuLinguine defines and builds that format, this tool stays here in `tools/` and builds the mod
on the person's machine from their own game files as before; it gets a folder under `mods/switch/` (its `mod.json`,
its recipe, a thumbnail) when the format is in `spec/known.json`.

Makes a mod for **Kirby and the Forgotten Land** (title `01004D300C5AE000`) that shows the button prompts as an
Xbox pad has them: the Switch's A (right) is drawn as B, B (bottom) as A, X (top) as Y and Y (left) as X. It is
built from your own game files; nothing of the game is in this repository.

## Run it

Needs the .NET 10 SDK (for the small LibHac reader in `romfs-reader/`) and Python 3.12 with zstandard:

    py -3.12 -m pip install --target .pylib zstandard

Then, from this folder:

    py -3.12 -I make_mod.py --base "<Kirby base>.nsp" --update "<Kirby 1.1.0 update>.nsp" --keys "<prod.keys>" --out "<folder>"

It extracts the game's `lyt/` folder (about 170 MB, update laid over) to a temporary folder, writes
`<folder>/01004D300C5AE000/Kirby Xbox prompts/` (under the game's title ID, so the core knows the game and
nobody is asked which game it is for), checks it (below), and removes the temporary folder. `--work <folder>` keeps
the extraction; `--romfs <folder>` uses one already made instead of the NSPs. Your game files are only read.

    py -3.12 -I make_mod.py --verify --romfs "<extracted romfs>" --out "<folder>"

re-reads a built mod and checks every change against the originals: the archive's member table is the same,
only the intended bytes differ, each animation name is its partner's (8 bytes in all), each private picture now
holds the partner's pixels and nothing outside a texture's pixel data moved, and every catalog swap lies inside
its sheet. It prints `VERIFIED` and exits 0, or names each failure and exits 1.

## What the mod holds, and what covers what

    01004D300C5AE000/Kirby Xbox prompts/
      romfs/lyt/Cmn/BtnIcon/Parts.arc.cmp      the shared buttons
      romfs/lyt/Arena/Entry/Parts.arc.cmp       private copies of the A picture
      romfs/lyt/Cmn/HeroPanel/Parts.arc.cmp
      romfs/lyt/MgameBall/Game/Parts.arc.cmp
      textures/catalog.json                     the glyph in running text

1. **The shared buttons** (`lyt/Cmn/BtnIcon`): every layout that places the common button part shows the
   picture its animation names. In the eight animations `anim/CmnBtnIcon(Large)_Btn{A,B,X,Y}.bflan` each
   texture name is exchanged with its partner's (`BtnIconA^t` with `BtnIconB^t`, X with Y, and the Large ones):
   one letter in each, 8 bytes. The textures are not touched, and their names in the BNTX are left alone, since
   the BNTX name dictionary is a lookup tree that a rename would break. Tried in the game on 2026-11-14: the
   corner prompt changed from A to B.
2. **Private copies of the A picture**: `Arena/Entry`, `Cmn/HeroPanel` and `MgameBall/Game` each carry their own
   `BtnIconA^t` inside their own `timg/__Combined.bntx`, so the animation rename does not reach them. On 1.1.0
   each copy's texture info is byte for byte the shared `BtnIconA^t`'s (BC5_UNORM, 128x128, 1 mip, 16384 bytes,
   tile mode 0, block height 2^2) and its pixels are the same picture, so the shared `BtnIconB^t`'s pixels
   (same layout) are written into the copy's place. 979 of the 16384 bytes differ. The tool finds such copies by
   scanning every layout, refuses loudly if a copy's layout or picture is not the shared one's, and says so if
   the layouts holding copies are not these three. No private B, X or Y copy exists on 1.1.0.
3. **The glyph in running text** (`textures/catalog.json`): a prompt inside a line of text ("Press ⓐ") is a glyph
   from a font sheet that no file holds whole, so it is swapped as a texture by RyuLinguine's texture
   replacement. The entry is the prompt-swap spike's (RyuLinguine `feature/prompt-swap-spike`,
   `src/Ryujinx/PromptSwaps.json`), in its schema: the BC4 1024x1024 sheet with hash `539DD0338ADC3F10` and its
   six cell swaps. **That hash was recorded on version 1.0.0 and must be checked on 1.1.0 in the live test.**

The spike's other Kirby entry, "composed A to B" (a BC5 128x128 texture replaced whole), is **left out**: it is
the A button picture as the GPU sees it, and parts 1 and 2 cover it in the files (the shared one by its
animations, the three private copies by their pixels). If the live test shows an A that still is one, a layout
draws the shared `BtnIconA^t` without the animations, and that entry is the fallback.

Not covered, as the game has them: the Quad prompts (drawn by position), and a letter the text puts over a
circle. Kirby draws a text box once, so a swapped glyph shows when the box is next drawn.

## The formats (in `formats.py`)

- `.cmp`: a 4-byte little-endian size, then a zstd frame. Written at level 19 and read back before it is kept.
- SARC: header, SFAT (each member's name hash, name offset, start and end), SFNT (names). Members are
  overwritten in place with bytes of the same size, so no offset or alignment moves.
- BNTX: header and NX header (texture count, BRTI pointer array, BRTD, `_DIC`), `_STR` names, one BRTI per
  texture (format, size, mips, tiling, image size, mip offset table into BRTD), BRTD with the pixel data.
- BFLAN: texture-pattern animations list the names they show as NUL-terminated strings; only whole names are
  exchanged.

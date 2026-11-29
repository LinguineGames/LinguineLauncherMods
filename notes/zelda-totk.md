# The Legend of Zelda: Tears of the Kingdom: no texture recipe

Title `0100F2C0115B6000`. Looked at on **1.1.2**. That is the base game with the v262144 update laid over it: the
launcher found the update beside the game, and the core logged `Loading update NCA from '...[v262144].nsp'` and
`The Legend of Zelda: Tears of the Kingdom v1.1.2`. English, RyuLinguine 1.0.0+7060ec539 (the
`feature/texture-hash-padding` build), 2026-11-28.

**There is no recipe.** Almost every face-button prompt is a letter of a scalable font that the game draws while it
runs. Texture replacement cannot reach those letters. The few prompts that *are* textures cannot be changed alone
without putting two names on one button.

## Where it was recorded

- the opening (Beneath Hyrule Castle), with its control guide: Move (L), Controls (+), Camera (R); and, while
  climbing, Jump (X), Let go (B)
- the System menu from Plus: Basic Controls (a Pro Controller picture with its face buttons lettered, and the list
  (A) Action, (B) Put Away, (X) Jump), Select (A) and Back (B) at the bottom, Save and its question, Special
  Controls (nothing unlocked yet), To Title Screen and its question
- the title screen (Continue, New Game, Options, amiibo), its Options page (Default settings (Y), Back (B)), and
  the load list and its question

733 textures were recorded. Every texture without mip levels was looked at on contact sheets. Every UI texture in
the game file (below) was also decoded and looked at, by name and by eye.

Not reached: the Purah Pad, the inventory, the map, cooking and Zonai building. The virtual pad has no sticks: a
temporary layout with the left stick on the D-pad and no camera got Link through the opening's first climb, slowly.
For those screens the game file was searched instead: every picture of a button in the UI archives is listed below.

## Why textures cannot reach the prompts

The game's fonts are scalable outline fonts: `romfs/Font/Font.Nin_NX_NVN.bfarc.zs` holds `.bfotf` files and no
bitmap font. The game draws their glyphs while it runs into one glyph cache, an `R8Unorm` 2048x4096 texture,
stored upside down and filled from the bottom. Glyphs are added there as text appears. The recording caught that
cache under **26 different hashes** in a short session. Its last state held the circled X, B, A and Y, the boxed
ZL, R and L, and the round stick glyphs, in the same rows as letters of the menus' words. The circled A, B, X and Y
of every text prompt come from it: the Basic Controls list, Select (A) and Back (B), Default settings (Y), the
control guide's Jump (X) and Let go (B), and every button a message names.

A texture that has a new hash each time a glyph is added cannot be followed by a replacement or by an engine swap.
Both are known by the hash (see the tool's README, "Limits"). The button glyphs are most likely the font
`External.bfotf` (18 KB, beside `Symbol.bfotf`), judging by its name and size. It was not opened: the `.bfotf`
files are stored scrambled.

## The prompts that are textures, and why they are left alone

In all three UI layout archives (`romfs/UI/LayoutArchive/{Boot,Common,Title}.Product.110.Nin_NX_NVN.blarc.zs`),
only two layouts use a picture of a button:

| Texture | Format, size | What it is | Used by |
|---|---|---|---|
| `CAA404A4225B3F0C` (recorded), `206C96A0B4A8E5A0`, `055A1D6B1F295A93`, `A03DD96FEB5F1D13` | R8Unorm 72x72, 1 level | `Nt_KeyTexA_00^d`, `B`, `X`, `Y`: a dark letter on a white disc | `DoCommand_00.bflyt`, the action prompt beside what Link can act on (also `L`, `ZL` and the stick) |
| `B38F4CCE4946A757` (recorded) | Astc4x4Srgb 580x340, 1 level | `Controller_Pro^w`: the Pro Controller picture with X, Y, A, B on its face buttons | `PaActionGuide_00.bflyt`, the System menu's Basic Controls |
| `F36C7AFACD7C54BF`, `824DCF1729594646`, `77228CC9AB9C0BAC`, `B61D15524D99F489`, `C84BE6943903B805` | Astc4x4Srgb 580x340 | `Controller_Console`, `Console1`, `Grip`, `Grip1`, `Pro1`: the same page's pictures for handheld, Joy-Cons in a grip, and a second Pro picture | the same page, for those controllers |

None of them needs the padding fix: 72 is a multiple of 4, and ASTC rows are never padded.

These could be changed: the Pro picture's letters by `move_blocks`, and the A/B and X/Y icons by `replace_with`
with each other. But each of them sits beside font prompts that would stay as they are:

- **Basic Controls**: with the picture changed, its right-hand button would read B while the list beside it still
  says (A) Action, so one button has two names. This is the same case as Yoshi's Crafted World's controller page.
- **The action prompt**: an A icon drawn as B would sit on the same screen as the control guide's font (B) (for
  example Let go (B) while climbing, or the guides shown while holding or building). Then two Bs mean two
  different buttons.

A partial swap is worse than none (one button would have two names), so no entry is made for them. They are
recorded here so that a later mod that also changes the font can change them too.

Checked and left alone in the same archives: the cluster and D-pad pictures (`ActionGuideSquare`, `Btn01_74x74`),
L, ZL and the sticks, the R on `IconBtnParamBase`, and the sage-ability tutorial pictures
(`romfs/UI/Tex/ActionGuideWithPict/*.bntx.zs`, game scenes with no buttons drawn).

## Where the textures live in the game file (`source`)

The game's files were read with LibHac (the library RyuLinguine uses), with the update laid over the base. They
were decompressed with zstd, using the game's own dictionaries from `romfs/Pack/ZsDic.pack.zs` (`zs.zsdic` for
`.blarc.zs` and `.bntx.zs`). Every texture above is in
`romfs/UI/LayoutArchive/Common.Product.110.Nin_NX_NVN.blarc.zs`, chain
`["zstd:zs.zsdic", "sarc:timg/__Combined.bntx", "bntx:<name>"]`, block height 8 GOBs. Two of them were unswizzled
and hashed as the core does, and both match the recording: `Nt_KeyTexA_00^d` = `CAA404A4225B3F0C` and
`Controller_Pro^w` = `B38F4CCE4946A757`. **Confirmed.**

**The glyph cache has no source**: it is filled while the game runs.

## What it would take

The font itself would have to change: the A/B and X/Y glyph outlines exchanged inside `External.bfotf` (unscrambled,
edited, scrambled again, and put back in the `.bfarc` with zstd). That is a file-format tool like Kirby's, which
writes a romfs file instead of textures. A texture recipe for the action icons and the Basic Controls pictures
(above) would then go with it.

**Approved for later, not started:** a **font glyph-swap format**: the A/B and X/Y glyphs
exchanged in `External.bfotf`, written back as a romfs file; together with a **texture recipe** for the action icons
and the Basic Controls pictures, the two switched on and off together, so no button ever has two names. Like every
recipe here, the glyph-swap recipe holds only instructions (which glyphs, where in the game file): it **never stores
the font** or any byte of it; the font is read from the player's own game when the mod is built. Such a format is the
core's to define (a new part or step of the type `ryulinguine.mod`, as Kirby's archive edits are its archive part)
and enters `types/ryulinguine.mod/README.md` and `spec/known.json` (a new type version) when it does.

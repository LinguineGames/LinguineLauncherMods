# Yoshi's Crafted World: no texture recipe

Title `01006000040C2000`. Looked at on **1.0.0** (the base game, no update on the machine; the core logged
`Yoshi's Crafted World v1.0.0`), English, RyuLinguine 1.0.0+7060ec539 (the `feature/texture-hash-padding` build),
2026-11-28. **There is no recipe: the game's face-button prompts cannot be reached by texture replacement.**

## Where it was recorded

- the play style choice (Mellow / Classic) and its (A) to go on, the title screen (Start Game with (A))
- the opening, skipped scene by scene (Plus), with its (Plus) Skip; Bowser Jr.'s dialogue boxes with their (A)
- How many Yoshis should go? / Which Yoshi? / All set? with (Stick) Choose (A) Select (B) Back, and the controller
  applet a choice of two players opens
- the world map (Sunshine Station) with (Plus) Menu, (X) Zoom Out, (Y) Courses; the zoomed-out map, the Courses list
- the Menu: the Scrapbook with its (B) back, Controller Settings: Buttons (the A, B, X and Y of each type, A to C)
  and Egg Tossing ("Press (X) and a cursor will appear...")
- the first course (Rail-Yard Run) up to its first turn, its course card and its pause menu

2,438 textures were recorded. Every texture without mip levels was looked at as a contact sheet, and the prompt-swap
spike's `buttons()` was run on every texture and channel (it finds the circled letters of Luigi's Mansion 3's font
page and its icons, checked on that recording): **no texture holds a button letter**.

## Why textures cannot reach the prompts

The game is made with Unreal Engine 4 (`romfs/PJ033/Content/Paks/PJ033-Switch.pak`, `UE4CommandLine.txt`). Every
prompt is a letter of the game's font: a white ring with the letter in it (the dialogue box's (A) on a teal octagon,
the world map's (X), (Y) and (Plus) on navy octagons) or a white disc with a dark letter (the (A) Select, (B) Back
bars, the Controller Settings list, the letters inside sentences). The octagons behind them are textures; the
letters are typed like any other text.

Unreal draws text from a font cache it fills as glyphs are needed (one `R8Unorm` 1024x1024 texture here). The core
saw that texture once, holding only the glyphs of "Loading": it is filled afterwards by the GPU, not loaded again
from the game's memory, so no later glyph (no menu text, no button letter) ever appears in a recording, and
texture replacement never sees it. Even if it did, a cache filled as text appears has a new hash at each change
(the tool's README, "Limits").

So every face-button prompt is out of reach of `xbox-prompts`. Changing them needs the font itself changed (its
A/B and X/Y glyphs exchanged), inside the game's pak: a file-format tool, not started (see below).

Left alone, and why: the Controller Settings page's Pro Controller picture (`5B5CE6AC1AC40824`, Bc3Srgb 768x512,
no mips) has A, B, X and Y on its face buttons and could be changed by a texture, but the list beside it names the
buttons with font letters that stay as they are; changing the picture alone would put two names on one button.

## Where the textures live in the game file (`source`)

Not found, and blocked:

- the romfs holds one Unreal pak (5.6 GB, version 4). Its index (16.7 MB at offset 5603495750) is encrypted
  (AES-256); the key is not stored as plain bytes in the program (every byte offset of the decompressed `main`, its
  text, ro and data, was tried as a key against the index's first block);
- the pak's file data holds no plain Unreal package header (`C1832A9E`) and none of five recorded UI textures'
  block-linear bytes (a 64-byte piece of one GOB each, searched through the whole pak): the data is compressed
  and/or encrypted too.

A preprocessing step for this game would need the pak's key (built by the program at run time, not read from it)
and its compression, and then Unreal's asset format; and the prompts it would need to change are the font's
glyphs, not textures.

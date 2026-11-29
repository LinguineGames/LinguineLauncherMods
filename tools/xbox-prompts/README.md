# Xbox prompts (texture mods from a mod file)

Makes a mod that draws a Switch game's face-button prompts the way an Xbox pad has them: the game's A (right)
shown as B, B (bottom) as A, X (top) as Y and Y (left) as X. It works on the textures the GPU loads, through
RyuLinguine's **texture replacement** (documented with the core, under "Mods"), so it needs nothing
of a game's file formats: one tool for every game, and one small **mod file** per mod (`mod.rlmod`, type
[ryulinguine.mod](../../types/ryulinguine.mod/README.md)): this tool builds a game section's **texture part**.

A mod file holds only numbers and instructions (hashes, formats, sizes, rectangles). Every pixel the built mod holds
is made at build time from **your own recording** of your own game. Recordings and built mods are never committed
(`.gitignore`).

## Make a mod

Needs Python 3.12 with numpy, scipy and Pillow, and three packages kept beside the tool:

    py -3.12 -m pip install --target .pylib texture2ddecoder xxhash astc-encoder-py

(`astc-encoder-py` is ARM's astcenc, needed only to draw in an ASTC texture.)

1. **Record.** Start the game with the environment variable `RYU_TEXTURE_RECORD=<an empty folder>` set (a
   core started by Linguine Launcher inherits it). Every flat texture's first level is written there once per hash, as
   `<hash>_<format>_<w>x<h>_L<levels>_S<layer>.bin`. Reach the screens the mod's README names (the title
   screen and a menu are usually enough); a texture the mod file needs that is not in the recording is left out,
   and the tool says so. The folder grows quickly (Violet: about 1 GB in 20 minutes, mostly `R8Unorm_960x540`
   frames, which can be deleted as they come).
2. **Build.**

       py -3.12 -I make_mod.py --mod ../../mods/switch/<mod id>/mod.rlmod --recording <folder> --out "<the launcher's mods folder>/switch" --preview <folder>

   (`--game <title id>` names the game's section where the mod file has more than one, as Pokémon's has) writes
   the built mod, `<out>/<title id>/<mod>/textures/catalog.json` and a `.bin` beside it for each texture laid anew,
   prints what was built and what was left out (and why), checks the result (below), and with `--preview`
   writes a before-and-after picture of each changed texture. Look at the pictures.
3. **Switch it on** in Linguine Launcher for the game and a profile, and start the game. The core log says
   `Texture replacement: N textures from "...catalog.json"` at the start and `Texture replaced: "<name>"` the
   first time each texture loads.

`--verify` (same arguments) checks a built mod against the recording without building: every entry is one the
texture part makes from this recording, each hash is the recorded texture's XxHash64, each replacement file has the
level's exact length and is byte for byte what the texture part makes (and not the texture unchanged), a drawn
texture differs only in the blocks of its drawn areas, engine swaps are only in formats the engine swaps, no
two entries know one texture, and nothing the texture part builds is missing. It prints `VERIFIED` and exits 0, or
names each failure and exits 1.

## The mod file

The mod file's type is `ryulinguine.mod`, version 1, specified in
[types/ryulinguine.mod](../../types/ryulinguine.mod/README.md): the file's shape, both parts' every key, step and
check, and the groups. This tool builds a section's texture part; a group the section's archive part also uses is left
out (a group is built whole, across both parts, and this tool builds no archive edits: the core does, or the game's
own makers' tool, as `tools/kirby-xbox-prompts` does for Kirby).

Beside the tool:

- `modfile.py` reads a mod file (its shape, its limits, `extends`) and writes one in the repository's hand format
  (each texture, entry, file and edit on a line of its own), for a maker's tool that writes one.
- `check_mod.py` is the type's check (`spec/known.json`, run by `tools/check`): `check_mod.py <mod file> --game <id>
  ...` checks the whole file as the core reads it (both parts' keys and grammar, the groups) and says per game whether
  it can be built from the game file, with no recording and no game.

## Limits (the engine's, said plainly)

- Only textures loaded from the guest's memory are seen. A prompt the game draws into a texture of its own on the
  GPU, or a letter its text typesets over a circle, cannot be reached by any texture mod.
- A texture is known by its hash: a game update that changes a texture changes its hash, and the entry quietly
  stops matching. Record again on the new version, update the hashes, and say the version in `recorded_on`.
- A font atlas filled as text needs glyphs has a new hash each time it changes; neither a replacement nor a swap
  can follow it.

## Mods

Each is a mod of its own under `mods/switch/` (its `mod.json`, mod file, thumbnail and README); the games with
no mod have their write-ups in `notes/`.

| Mod | Game | Covers |
|---|---|---|
| [pokemon-sv-xbox-prompts](../../mods/switch/pokemon-sv-xbox-prompts/README.md) | Pokémon Violet | every face-button texture found: A/B and X/Y in the small style, the 40x40 A, the tinted A and Y, the title screen's PRESS (A) |
| [pokemon-sv-xbox-prompts](../../mods/switch/pokemon-sv-xbox-prompts/README.md#pokémon-scarlet) | Pokémon Scarlet | the same textures as Violet (same hashes): its section extends Violet's |
| [dkc-tropical-freeze-xbox-prompts](../../mods/switch/dkc-tropical-freeze-xbox-prompts/README.md) | Donkey Kong Country: Tropical Freeze | the light and thick-ring A/B/X/Y, the grey X/Y, the star sign's Y / X, the letters on every controller picture of the controls pages (all ASTC) |
| [sm3dw-bowsers-fury-xbox-prompts](../../mods/switch/sm3dw-bowsers-fury-xbox-prompts/README.md) | Super Mario 3D World + Bowser's Fury | both games' prompts: the UI font's A/B and X/Y glyphs (one BC4 font layer), exchanged as whole blocks |
| [nsmbu-deluxe-xbox-prompts](../../mods/switch/nsmbu-deluxe-xbox-prompts/README.md) | New Super Mario Bros. U Deluxe | both games (U and Luigi U): the prompts' A/B (R8G8), the Button Settings pages' A/B/X/Y discs (BC5), the Button Settings icon's letters (R8; needs a core that hashes row padding as zero), the message font's circled A/B/X/Y (BC4 blocks) |
| [smo-xbox-prompts](../../mods/switch/smo-xbox-prompts/README.md) | Super Mario Odyssey | every prompt: the button font's A/B and X/Y discs (one BC4 sheet), exchanged as whole blocks; pictures of the controllers themselves left alone |
| [mk8-deluxe-xbox-prompts](../../mods/switch/mk8-deluxe-xbox-prompts/README.md) | Mario Kart 8 Deluxe | the prompts' A/B/X/Y (BC5), the pause menu's (A) Accelerate (a B drawn in), the pause menu's Pro Controller picture (letters exchanged as blocks), the message font's circled A/B/X/Y (engine swaps; English, Spanish and the EU languages' font) |
| [luigis-mansion-3-xbox-prompts](../../mods/switch/luigis-mansion-3-xbox-prompts/README.md) | Luigi's Mansion 3 | the text font's circled A/B/X/Y (BC3 blocks), the flat A and X icons and the raised X (Y and B drawn in from the font), the greyed A; the flat B/Y, the other raised X/Y and four raised A's from the game file, built once recorded |
| [metroid-prime-remastered-xbox-prompts](../../mods/switch/metroid-prime-remastered-xbox-prompts/README.md) | Metroid Prime Remastered | every face-button icon (BC7): the in-game and front-end A/B exchanged, their X drawn as Y and their Y (never recorded; hash from the game file) shown as X, the gold A/B; the controls pages' Joy-Con picture lettered for an Xbox pad |
| [zelda-links-awakening-xbox-prompts](../../mods/switch/zelda-links-awakening-xbox-prompts/README.md) | The Legend of Zelda: Link's Awakening | the pictogram font's circled A/B and X/Y (RGBA cells moved), the X/Y item slot labels exchanged, the action prompt's and System page's A drawn as B (the B icon from the game file), the handheld picture's Joy-Con lettered for an Xbox pad; the System page's X/Y icons built once recorded |
| [no mod](../../notes/yoshis-crafted-world.md) | Yoshi's Crafted World | nothing: every prompt is a letter of the game's font, drawn through Unreal's font cache, which texture replacement never sees |
| [no mod](../../notes/zelda-totk.md) | The Legend of Zelda: Tears of the Kingdom | nothing: every text prompt is a glyph of a scalable font drawn at run time into a glyph cache whose hash changes as text appears; the action icons and the Basic Controls pictures are textures but left alone, since changing them alone would give one button two names |
| [no mod](../../notes/metroid-dread.md) | Metroid Dread | nothing: every prompt is a small texture of its own (sources known), but the core never sees it load (most likely uploaded by the DMA engine straight into the texture), so it is neither recorded nor replaced |

## Finding a game's prompt textures

Decode the recording and look: a contact sheet of the textures of one size and format is quickest (most prompt
sets are small square BC4, BC5 or ASTC textures of one size; some engines store UI pictures upside down). The prompt-swap spike's `detect.py` (RyuLinguine branch
`feature/prompt-swap-spike`, `tools/prompt-swap`) finds single buttons too if its `buttons()` is run on every
texture and channel, not only on sets of two letters; on Violet it found exactly the textures the eye found and no
plain letters. Confirm every one by eye, and in the game.

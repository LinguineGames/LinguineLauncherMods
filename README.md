# Linguine Launcher mods

**LinguineLauncherMods** (`github.com/LinguineGames/LinguineLauncherMods`): mods for particular games, as
**recipes**, and the tools that make them. **These mods are for Linguine Launcher and work only with it**: each is
built by its core (today RyuLinguine, the launcher's Switch core) from your own copy of the game. This repository is
the launcher's source of mods.

What every mod must meet, and everything the launcher relies on, is the spec in [spec/](spec/README.md): `mod.json`,
`spec/known.json`, the thumbnail, the check's rules, the list of mods and branch access. Each format's own
specification is in `formats/`.

**No game data is kept in the repository, except each mod's one thumbnail.** A recipe holds numbers and
instructions only (hashes, formats, sizes, rectangles, paths inside a game, container chains), never pixels or bytes
of a game. The mod itself is built on the player's machine, from the player's own copy of the game, into their
launcher's mods folder.

## Layout

```
mods/<system id>/<mod id>/   one folder per mod
  mod.json                   the launcher's metadata (spec/mod.schema.json)
  recipe.json                the core's own files, as its format says (several for a mod of several games)
  thumbnail.jpg              exactly one: thumbnail.png or thumbnail.jpg, 640 by 360
  README.md                  for people: what it covers, how it was made, what is not covered
spec/                        the spec every mod meets: mod.schema.json, known.json (systems, core families, formats)
formats/<format id>/         each format's specification, versioned, kept by its core's makers
notes/                       write-ups of games with no mod yet, and why
tools/                       the makers' tools (Python is fine here: only makers run them) and the check
docs/                        how the repository is run (branch-access.md: the GitHub settings to apply)
.github/                     the check on pull requests, the list of mods made on pushes to main, the PR template
```

## The mods

Every mod here is **Xbox prompts**: the game's face-button pictures shown where an Xbox controller has them (the
Switch's A, on the right, shown as B; B as A; X, on top, as Y; Y as X). All are in the format
`ryulinguine.texture-recipe` 1, built by RyuLinguine's texture replacement.

| Mod | Game | Thumbnail |
|---|---|---|
| [switch/pokemon-sv-xbox-prompts](mods/switch/pokemon-sv-xbox-prompts/README.md) | Pokémon Violet and Pokémon Scarlet (Scarlet's recipe extends Violet's) | not yet |
| [switch/dkc-tropical-freeze-xbox-prompts](mods/switch/dkc-tropical-freeze-xbox-prompts/README.md) | Donkey Kong Country: Tropical Freeze | not yet |
| [switch/sm3dw-bowsers-fury-xbox-prompts](mods/switch/sm3dw-bowsers-fury-xbox-prompts/README.md) | Super Mario 3D World + Bowser's Fury | not yet |
| [switch/nsmbu-deluxe-xbox-prompts](mods/switch/nsmbu-deluxe-xbox-prompts/README.md) | New Super Mario Bros. U Deluxe | yes |
| [switch/smo-xbox-prompts](mods/switch/smo-xbox-prompts/README.md) | Super Mario Odyssey | yes |
| [switch/mk8-deluxe-xbox-prompts](mods/switch/mk8-deluxe-xbox-prompts/README.md) | Mario Kart 8 Deluxe | yes |
| [switch/luigis-mansion-3-xbox-prompts](mods/switch/luigis-mansion-3-xbox-prompts/README.md) | Luigi's Mansion 3 | yes |
| [switch/metroid-prime-remastered-xbox-prompts](mods/switch/metroid-prime-remastered-xbox-prompts/README.md) | Metroid Prime Remastered | yes |
| [switch/zelda-links-awakening-xbox-prompts](mods/switch/zelda-links-awakening-xbox-prompts/README.md) | The Legend of Zelda: Link's Awakening | yes |

No mod yet, and why: [Yoshi's Crafted World](notes/yoshis-crafted-world.md),
[The Legend of Zelda: Tears of the Kingdom](notes/zelda-totk.md) (a font glyph-swap format approved for later),
[Metroid Dread](notes/metroid-dread.md).

## The tools

| Tool | What it makes |
|---|---|
| [tools/xbox-prompts](tools/xbox-prompts/README.md) | A texture mod from a recipe and the person's own texture recording, for any game; the recipes' format is [ryulinguine.texture-recipe](formats/ryulinguine.texture-recipe/README.md). Its `check_recipe.py` is that format's check. |
| [tools/kirby-xbox-prompts](tools/kirby-xbox-prompts/README.md) | Kirby and the Forgotten Land's Xbox prompts, as archive edits from the person's own game files: another format of its core, not built yet, so a tool only |
| [tools/check](tools/check/__main__.py) | The repository's check, and the list of mods |

For a new game, start with `tools/xbox-prompts`: record the game's textures, find its prompt textures in the
recording, and write a recipe, noting each texture's `source` in the game file. A file-format tool like Kirby's is
needed only where the textures cannot express it.

## How a mod reaches a player

Today a maker builds a texture mod from a **recording** of the textures the game loads (`tools/xbox-prompts`). For
players it goes this way instead:

1. GitHub Actions checks every mod on each push to `main` and, only if all pass, publishes one **list of mods**,
   `mods-list.json.gz`, on the branch `mods-list`: each mod's `mod.json` fields, its files' sizes and SHA-256, and
   per game whether it can be built (`buildable`). The list's schema is in [spec/README.md](spec/README.md).
2. Linguine Launcher offers a mod for the games it fits, on a core that builds its format; a mod that cannot be built
   from the game file for any game is hidden.
3. Switching a mod on fetches its files at the list's commit, checks them, and has the **core** build it from the
   player's own game file, with their keys: following each recipe texture's `source`, unswizzling it, checking its
   hash, and writing the built mod. No recording and no Python on the player's machine. (The core's builder is still
   to come in RyuLinguine; until then, makers build from a recording.)

## Contributing

- **Fork, branch, pull request.** Add or change a mod's folder under `mods/<system id>/<mod id>/`, fill in the pull
  request template (what it does, the games and versions it was checked on, how it was tried, the thumbnail's
  source), and the check runs on it. The maintainer reviews and merges.
- **Run the check first**, on your mod or on everything:

      py -3.12 -m pip install -r tools/requirements-check.txt
      py -3.12 -I tools/check mods/switch/<mod id>
      py -3.12 -I tools/check

  It writes each finding as `FAIL <file>[:<line>]: ...` or `WARN ...` and exits non-zero on any failure. The
  rules, in short ([spec/README.md](spec/README.md) has them all):
  - **Fails**: a folder not at `mods/<system id>/<mod id>/`, an unknown system, a mod id not matching
    `^[a-z][a-z0-9-]{2,63}$` or used before on `main`; `mod.json` missing, not UTF-8 JSON, with an unknown key, a
    missing or mistyped field or a value over its length; a format, version or kind not in `spec/known.json`; a
    game id not matching its system's pattern, or repeated; `revision` lower than `main`'s, or not raised when a
    file other than `README.md` changed; the thumbnail not exactly one 640 by 360 PNG or JPEG of at most 300 KB with
    no metadata or animation; the format's own check failing; a file in a mod's folder its format does not allow;
    any non-text file other than the thumbnails; a file over 1 MB, a mod over 4 MB; a list over its read limits.
  - **Warns**: a game whose recipe has no source in the game file (hidden in the launcher) or only some; a game with
    no versions checked; a mod with no `README.md`.
- **The check's own tests**: `py -3.12 -I -m unittest discover -s tools/check/tests -t tools/check/tests`.

## Branch access

Only reviewed work reaches `main` (a pull request, a passing check, one approval); only the publishing workflow
writes `mods-list`, with a deploy key. The exact GitHub settings, for applying when the repository is made:
[docs/branch-access.md](docs/branch-access.md).

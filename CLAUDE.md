# LinguineLauncherMods: rules for agents

Our own game mods and the tools that make them: the repository LinguineLauncherMods (to be
`github.com/LinguineGames/LinguineLauncherMods`; the folder is still named `LinguineMods` until it is renamed). Read
`README.md`, `spec/README.md` and the tool's own README before changing anything; the contract is `spec/` (its
README, `mod.schema.json`, `known.json`) and each type's specification in `types/<type id>/README.md`.

## No game data, except each mod's one thumbnail

- **Never commit game data of any kind, except each mod's one thumbnail** (`mods/<system id>/<mod id>/thumbnail.png`
  or `.jpg`, exactly in the spec's format: 640 by 360, PNG or JPEG, at most 300 KB, no metadata, no animation, one
  per mod; a screenshot or promo image of the mod at work; `tools/check`
  enforces it). Nothing else: game files (NSP, XCI, romfs or exefs files, archives, fonts, layouts),
  anything extracted or decompressed from them, texture recordings, decoded pictures, previews, built mods, or
  keys. The `.gitignore` files are a backstop, not permission: stage by path, never `git add -A`, and check
  `git status` before every commit.
- **A mod as it lives in this repository never contains game files or game data**, apart from its thumbnail. **A
  mod file never stores game data.** What this repository holds and shares is tools, mod files and the thumbnails
  only: numbers and instructions (hashes, formats, sizes, rectangles, file paths inside a game, container chains,
  names to exchange, SHA-256 of a game's files), never pixels or bytes from a game. A *built mod* may contain game
  files (modified textures, archives, layouts): that is fine, because it is built and kept on the player's machine
  and never enters this repository.
- Game data enters only at **build time, on the player's own machine, from the player's own copy of the game**
  (their recording today; their game file through the core's build later, see `README.md`, "How a mod reaches
  a player"). The built result stays on that machine, in their launcher's mods folder; it is never committed,
  uploaded, or handed to anyone.
- Never download or copy someone else's mod into a mod of ours, or into this repository. A community mod may be
  read about as a pointer (which files hold the prompts); its files are not used.

## Where things go

- This repository is public and stands alone. It knows Linguine Launcher only through the shared spec (`spec/`,
  `types/`) and the plain fact that these mods work only with Linguine Launcher (built by its core from the
  player's own copy of the game). Never link to the launcher's repository or quote its paths, internal names, pages
  or design documents, and never attribute a rule here to them: a spec the launcher relies on is written here in
  full.
- Each mod in `mods/<system id>/<mod id>/`: exactly `mod.json` (spec/mod.schema.json), its one mod file
  `mod.<extension>` (`mod.rlmod` for `ryulinguine.mod`: a section per game, its texture part and archive part), its
  thumbnail (a hidden mod may wait for it), `README.md`. Makers' tools and the check in `tools/`; games with no mod yet in `notes/`. Run
  `py -3.12 -I tools/check` before every commit that touches a mod, and raise `revision` when anything but
  `README.md` changes in an existing mod.
- Scratch work (recordings, extracted files, built mods, previews) goes in a scratch folder outside the
  repository, or in an ignored folder inside a tool.
- Each mod file's texture part notes, per texture, where it lives in the game file (`"source"`, optional, ignored
  by the Python tool) so the core can build it from the player's game; say in the mod's `README.md` where a texture
  has no single source. A game with no source for any group is hidden in the launcher.
- **Groups**: a pair is never split, and a group that cannot be built from the game file must not leave another
  group showing the same buttons on the same screens built: join them (types/ryulinguine.mod/README.md, "Groups").
  A group spans both parts of a game's section.
- Keep each mod file's hand formatting (one texture, entry, file or edit a line), so diffs read well; write it as
  bytes with LF line ends.

## Working here

- Branch `main`, no remote yet; never push, and never create anything online, unless the person asks.
- Python: `py -3.12 -I`; packages in each tool's `.pylib` (ignored).
- Keep tools generic: a change one game needs must work for every game and keep existing mod files building
  byte for byte.
- Commit messages end with the co-author line the session gives.

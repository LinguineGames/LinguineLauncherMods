# The spec

What every mod here must meet. These mods are for Linguine Launcher and work only with it: each is built, by the
core its type belongs to, from the player's own copy of the game. This page, [mod.schema.json](mod.schema.json),
[known.json](known.json) and each type's specification under `types/` are the whole contract between this
repository and the launcher. The check (`tools/check`) reads these files; nothing in them is copied into the check's
code.

- **[mod.schema.json](mod.schema.json)**: `mod.json`, spec version 1, as a JSON Schema: every field, its type, length
  and count (the table below says what each means). An unknown key fails.
- **[known.json](known.json)**: the ids the check accepts: each system id with its game id pattern, each core family
  with its name and the types it defines, and under `types` each type with its core family, its versions, its kinds
  (each with whether it affects play by default), the `extension` of its mod file, the command that checks a mod file
  of it (`check`), and where its specification is. A new system, core family or type is one pull request to this
  file, reviewed as any other. The launcher does not read this file: what it knows of types comes from each core.
- **The types' own specifications** are kept by each core's makers, versioned, in `types/<type id>/README.md`:
  [ryulinguine.mod](../types/ryulinguine.mod/README.md), the mod file RyuLinguine builds texture replacements and
  archive edits from.

## Words

- **The mod file**: the one file a mod is made of, `mod.<extension>`, written in its type; the instructions a core
  builds from. It holds numbers and instructions only, never game data.
- **The built mod**: what a core (or a makers' tool) makes from the mod file and the player's own game, on the
  player's machine (textures, archives laid over the game). It may hold game data, and never enters this repository.

## The layout

A mod is the folder `mods/<system id>/<mod id>/`. The system id is one in `known.json` (`switch`). The mod id is
lowercase letters, digits and hyphens, starting with a letter, 3 to 64 characters (`^[a-z][a-z0-9-]{2,63}$`). A mod's
full id is `<system id>/<mod id>` (`switch/smo-xbox-prompts`); it never changes once on `main`, and is never reused.

```
mods/switch/pokemon-sv-xbox-prompts/
  mod.json        the launcher's metadata (below)
  mod.rlmod       the one mod file, mod.<extension>: one file for both games, what is inside it is the type's
  thumbnail.jpg   exactly one: thumbnail.png or thumbnail.jpg (a hidden mod may wait for it)
  README.md       for people: what it covers, how it was made, what is not covered
```

The path names only the system and the mod, never a core or a game: a mod can fit several games (Pokémon Scarlet's
section of the mod file extends Violet's, so one mod covers both), several cores of one family, and game versions do
not fit a path at all. Which mods fit a game on a core is answered from `mod.json` and from what each core says it
builds.

The folder holds exactly `mod.json`, **one mod file** named `mod.<extension>` with the extension its types name in
`known.json` (`mod.rlmod` for `ryulinguine.mod`), one thumbnail (below) and a `README.md` (its absence warns); nothing
else, no folders. A fixed stem keeps the launcher from knowing any name a type chooses; the extension lets a maker's
tools open the file for what it is. What is inside the mod file is its type's, checked by the type's own check.

## `mod.json`, field by field

Spec version 1. A JSON object, UTF-8, no comments; **an unknown key fails the check**, so a typo is never silently
ignored.

| Field | Type | Required | Meaning |
|---|---|---|---|
| `spec` | integer | yes | The version of this spec the file is written to: `1`. A launcher lists only mods whose `spec` it reads. |
| `name` | string, 1 to 60 characters | yes | The mod's name as people see it ("Xbox prompts"). Data, shown as written, not translated. |
| `description` | string, 1 to 300 characters | yes | One or two sentences: what it changes, for the player. Data, not translated. |
| `games` | array of 1 to 32 objects | yes | Each game the mod is for (below). |
| `games[].id` | string | yes | The game's id for its system: on the Switch the title id, 16 upper-case hexadecimal digits. `known.json` gives each system's id pattern. Unique in the array. |
| `games[].name` | string, 1 to 100 characters | yes | The game's name, for people and for search where the game is not in the player's library. |
| `games[].versions` | array of strings, each 1 to 32 characters | yes, may be empty | The game versions the mod was checked on, as the core reports a game's version (`"1.0.0"`, `"4.0.0"`). Empty warns. |
| `types` | array of 1 to 8 objects | yes | The types of mod that can build it, in the order a launcher prefers them. A core that builds any of them, at its version, builds this mod. Every type listed names the same mod file extension. |
| `types[].id` | string | yes | The type's id, namespaced by the core family that defines it: `ryulinguine.mod` (the family's id, a dot, the type's own name). Must be in `known.json`. Unique in the array. |
| `types[].version` | integer, at least 1 | yes | The type's version the mod file is written to. Must be one `known.json` lists for the type. |
| `kinds` | array of 1 or more strings | yes | The kinds of mod it holds, by the ids its types' core declares (`textures`, `files`), as its mod file's parts give them. Must be among its types' kinds in `known.json`. |
| `revision` | integer, at least 1 | yes | Raised by one whenever anything in the mod's folder changes that a build reads. A launcher offers to build again where the list's revision is above the one built. |
| `affects_play` | boolean | no; `true` when absent | For netplay: whether the mod changes how the game plays. Absent counts as affecting play; a texture mod says `false`. The core's own answer about the built mod still wins. |
| `min_launcher` | string, three whole numbers (`0.1.1483`) | no; none when absent | The least launcher that can use the mod. A launcher older than that lists the mod, says it needs a newer launcher, and never builds it. A launcher that does not know this field ignores it, so it only protects players on launchers new enough to read it. |
| `authors` | array of strings, each 1 to 60 characters | no | Who made it, as they wish to be named. |

Not in `mod.json`, on purpose, each fact written once:

- **The system and the mod's id**: from the folder's path.
- **The core**: a type belongs to one core family (its id's namespace, and `known.json` says it), and which installed
  core builds it is that core's own answer.
- **The mod file, its size and hash**, **the thumbnail's**, and **whether it can be built**: computed by the check and
  carried in the list of mods.

An example:

```json
{
  "spec": 1,
  "name": "Xbox prompts",
  "description": "Shows the A, B, X and Y button pictures where an Xbox controller has them.",
  "games": [ { "id": "0100000000010000", "name": "Super Mario Odyssey", "versions": ["1.0.0"] } ],
  "types": [ { "id": "ryulinguine.mod", "version": 1 } ],
  "kinds": ["textures"],
  "revision": 1,
  "affects_play": false,
  "authors": ["Linguine Launcher"]
}
```

## The thumbnail

Exactly one per mod, a **screenshot or a promo image** of the mod at work. It is the one piece of game data the
repository may hold. Each rule fails the check where broken:

- **One file**, named `thumbnail.png` or `thumbnail.jpg`, in the mod's folder: neither, or both, fails. One
  exception: a mod hidden in the launcher (nothing buildable from the game file, below) may leave it out until it
  becomes buildable; the check then warns, and the list gives `"thumbnail": null`.
- **16:9, exactly 640 by 360 pixels.**
- **PNG** (8 bits a channel, RGB or RGBA, not animated: an `acTL` chunk fails) or **JPEG** (baseline or progressive,
  RGB or greyscale). The file's bytes must be what its extension says.
- **At most 300 KB.** A JPEG at quality 85 of a game screen is near 60 KB; a PNG of one is often over, so a screenshot
  is best as a JPEG at quality 85.
- **No animation, no text over the picture added by the maker, no metadata** (PNG text, EXIF or time chunks; JPEG
  EXIF, XMP or comment segments): the check strips nothing, it refuses.

## Sizes

Here **1 KB is 1,024 bytes and 1 MB is 1,048,576 bytes**: a thumbnail at most 307,200 bytes, any file at most 1 MB, a
mod's folder at most 4 MB in all; the list of mods at most 2 MB compressed and 16 MB as read. Every file but the
thumbnails and the mod files is text (no NUL byte, valid UTF-8); a type's mod file may be binary, and then its type's
check is what keeps game data out of it (`ryulinguine.mod`'s is text).

## Checking, before a merge

Every pull request runs the check (`.github/workflows/check.yml`); a failure blocks the merge, warnings show in the
log. Contributors, agents and CI all run the same script, `tools/check`, over one mod's folder or the whole
repository. It writes each finding with its file and, where it can, its line, and exits non-zero on any failure. The
pull request check also compares with `main` (for `revision` and reused ids).

**It fails** on:

- **Layout**: a mod's folder not at `mods/<system id>/<mod id>/`; an unknown system id; a mod id not matching its
  pattern; a mod id used before on `main` for another mod.
- **`mod.json`**: missing; not UTF-8 JSON; an unknown key; a missing required field; a wrong type; a value over its
  length or count; `spec` not one the check reads; a game id not matching its system's pattern, or repeated.
- **Known ids**: a type id or version not in `known.json`; a type listed twice; types naming different extensions;
  a kind not among its types' kinds.
- **`revision`**: lower than on `main`; or, where any file in the mod's folder other than `README.md` changed, not
  raised.
- **The thumbnail**: any rule under "The thumbnail" broken.
- **The mod file**: none; not named `mod.<extension>` with its types' extension; its types' own check fails
  (below).
- **Files**: any other file in a mod's folder (a second mod file, an old `recipe.json`, anything else); any non-text
  file anywhere in the repository other than the thumbnails and the mod files (by content, not extension: a NUL byte
  or invalid UTF-8 is binary); a file over 1 MB, or a mod's folder over 4 MB in all.
- **The list**: on `main`, a list that would exceed its read limits.

**It warns**, which never blocks a merge:

- A game of which **no group can be built from the game file** (`buildable` `none`: the mod is **hidden** in the
  launcher until sources are added), or only some groups (`part`, saying which).
- A game with no **versions checked** (`versions` empty).
- A mod with no **`README.md`**, or (while it is hidden) no thumbnail.

**The type's own check.** `known.json` names, per type, the command that checks a mod file of it and reports its
`buildable` per game: it is run as `<check> <mod file> --game <game id> ...` and writes one JSON object, its
`failures`, its `warnings` and per game `buildable` with the groups that have no source. A mod file may be binary (an
archive), so **the type's check is what keeps game data out of it**: it opens the file as its type says and refuses
anything that is not the type's own numbers and instructions. For `ryulinguine.mod` it is
`tools/xbox-prompts/check_mod.py`: the file's shape and limits, every key and the grammar of both parts, the groups
across them, and `buildable` (a group can be built from the game file when every texture its texture entries read has
a hash and a source; an archive edit always has one). Later it is to be the core's own build code run in a check-only
mode, with no game, so the check and the build cannot disagree.

## The list of mods

**One file, made by GitHub Actions** on every push to `main` (`.github/workflows/publish.yml`): the workflow runs the
check over every mod and, only if everything passes, writes the list and commits it to the branch **`mods-list`**.
Where anything fails it publishes nothing, and the last list stays. The list says the commit it was made from, and
every file it names is fetched at that commit, so a list and the files it names always agree.

**Its place**: the branch `mods-list`, which holds only the list, as `mods-list.json.gz` (gzip), at
`https://raw.githubusercontent.com/LinguineGames/LinguineLauncherMods/mods-list/mods-list.json.gz`. Not `main`, so
`main` stays reviewed-only and its history clean. Each publish is an ordinary new commit on the branch (never a force
push), so the branch's history is the list's history and a bad list is rolled back by a commit.

**Its schema**, version 1:

```json
{
  "list": 1,
  "commit": "<the 40-character commit it was made from>",
  "made": "2026-11-28T14:02:00Z",
  "mods": [
    {
      "id": "switch/smo-xbox-prompts",
      "system": "switch",
      "spec": 1,
      "name": "Xbox prompts",
      "description": "Shows the A, B, X and Y button pictures where an Xbox controller has them.",
      "games": [
        { "id": "0100000000010000", "name": "Super Mario Odyssey", "versions": ["1.0.0"], "buildable": "whole" }
      ],
      "types": [ { "id": "ryulinguine.mod", "version": 1 } ],
      "kinds": ["textures"],
      "revision": 1,
      "affects_play": false,
      "authors": ["Linguine Launcher"],
      "file": { "path": "mods/switch/smo-xbox-prompts/mod.rlmod", "size": 18034, "sha256": "…" },
      "thumbnail": { "path": "mods/switch/smo-xbox-prompts/thumbnail.jpg", "size": 58211, "sha256": "…" },
      "readme": { "path": "mods/switch/smo-xbox-prompts/README.md", "size": 2410, "sha256": "…" },
      "warnings": ["mod.json: games[0] (Super Mario Odyssey): built in part; these groups have no source in the game file: X/Y"]
    }
  ]
}
```

- **`list`**: the list's own version; a launcher reads only the versions it knows.
- **`commit`**, **`made`**: where and when it was made (UTC). Files are fetched at `commit`.
- **Each mod** carries its `mod.json` fields as they are (its `types` among them; `affects_play` always written, `true`
  where `mod.json` leaves it out; `authors` only where given), and adds: `id` and `system` (from its path); per game,
  `buildable`, from its types' own check: `whole` (every group can be built from the game file), `part` (some can),
  `none` (none can); the one mod file as **`file`**, the `thumbnail` (`null` where a hidden mod has none yet) and the
  `readme` (absent where there is none), each by its path from the repository's root, its size in bytes and its
  SHA-256 in lower-case hexadecimal; and the check's `warnings`, for makers.
- **A core family** to filter by is each type id's namespace (`ryulinguine` of `ryulinguine.mod`), so the list carries
  none of its own.
- **Sorted** by `id`, so a list differs from the last only where mods did.
- **Read limits**: 2 MB compressed and 16 MB as read; a larger list is refused by the check, and by a reader.

## Branch access

Only reviewed work reaches `main`: a pull request, a passing check and one approval, no force push, no deletion. Only
the publishing workflow writes `mods-list`, with a deploy key. The pull request check runs with a read-only token, on
`pull_request`, never `pull_request_target`, so a fork's pull request runs no code with write access. The exact GitHub
settings are in [docs/branch-access.md](../docs/branch-access.md).

# Type `ryulinguine.mod`, versions 1 and 2

The mod file RyuLinguine builds a mod from: an Xbox-prompts mod, or any mod that lays a game's textures anew or
edits the files that hold them. The type belongs to the RyuLinguine core family (`spec/known.json`); the launcher
never reads inside a mod file, it hands the file to the core. The core builds it from the player's own copy of the
game; until it can, the makers' tools build it from a recording (`tools/xbox-prompts`) or from the game files
(`tools/kirby-xbox-prompts`). This page is the makers' specification of the whole file; the core's own design
document of it says the same.

A change an older builder could not follow (a new step, a new container, a new edit) makes a new version, written as
a new section here and a new version in `spec/known.json`; a field an older builder may ignore does not.

## Versions

| Version | What it adds | First core |
|---|---|---|
| 1 | The file, both parts, every step and edit below not marked otherwise | RyuLinguine 1.5.106 |
| 2 | The chain steps `oodle-kraken`, `trpfs` and `trpak` (Pokémon Scarlet and Violet) | the release after 1.5.106 |

A file says the lowest version that holds every step it uses, in its own `version` and in `mod.json`'s `types`. A
file using a step of a later version than it says is not valid: the core refuses it, and so does the type's check, so
a core that builds only an earlier version is never offered a mod it cannot build. (Version 2's steps were first
added to version 1 by mistake, after 1.5.106 was released, which then refused Pokémon's mod as not valid.)

## The file

- **One file a mod**: `mod.rlmod` (the extension `spec/known.json` names for the type) in the mod's folder, beside
  `mod.json`, the thumbnail and `README.md`. One readable UTF-8 JSON text file, no zip.
- It holds a **section for each game** the mod is for (each game of `mod.json`, by its title id, and no other), and
  each section holds one or both **parts**:
  - the **texture part**, `texture_recipe`: textures laid anew, or exchanged by the engine, as they load (texture
    replacement); the built mod's kind `textures`;
  - the **archive part**, `archive_edit`: files of the game's romfs rewritten, every byte count kept, and laid over
    the game; the built mod's kind `files`.
- `mod.json`'s `kinds` lists the kinds its file's parts give.
- The type's check (`tools/xbox-prompts/check_mod.py`, run by `tools/check`) reads the file as the core reads it, with
  every rule below, and says per game whether it can be built from the game file: `whole` when every group can,
  `part` when some can (naming the others), `none` when none can. It needs no game and no recording. Later it is to be
  the core's own build code run in a check-only mode, so the check and the build cannot disagree.

```json
{
  "type": "ryulinguine.mod",
  "version": 2,
  "games": [
    {
      "game": "Pokémon Violet",
      "title_id": "01008F6008C5E000",
      "mod": "Violet Xbox prompts",
      "recorded_on": "Pokémon Violet 4.0.0, English, RyuLinguine 1.5.88",
      "texture_recipe": {
        "textures": {
          "a_small": { "hash": "C8F20C35A8D2D2AD", "format": "Bc4Unorm", "width": 32, "height": 32, "shows": "the A button" },
          "b_small": { "hash": "8C545E103DFA09BC", "format": "Bc4Unorm", "width": 32, "height": 32, "shows": "the B button" }
        },
        "entries": [
          { "group": "A/B", "name": "A shown as B", "texture": "a_small", "replace_with": "b_small" },
          { "group": "A/B", "name": "B shown as A", "texture": "b_small", "replace_with": "a_small" }
        ]
      }
    },
    {
      "game": "Pokémon Scarlet",
      "title_id": "0100A3D008C5C000",
      "mod": "Scarlet Xbox prompts",
      "recorded_on": "Pokémon Scarlet 4.0.0, English, RyuLinguine 1.5.88",
      "extends": "01008F6008C5E000"
    }
  ]
}
```

The repository writes each texture, entry, file and edit on a line of its own (a long entry may wrap), so a change
shows as the lines it touches.

### The top level

| Key | Type | Required | Meaning |
|---|---|---|---|
| `type` | string | yes | `"ryulinguine.mod"`. Missing or not a string: the file is not valid. Another string: a type this core does not build. |
| `version` | whole number | yes | `1` or `2` (above). Another: a version this core does not build. |
| `games` | array of 1 to 32 game sections | yes | Below. |

Nothing else; an unknown key is refused.

### A game section

| Key | Type | Required | Meaning |
|---|---|---|---|
| `game` | string | yes | The game's name: the start of each catalog entry's name (`"<game>: <entry name>"`). |
| `title_id` | string | yes | The game's title id, 16 hexadecimal digits, unique in the file (letter case aside). The section built is the one whose `title_id` is the game's (its program index cleared); none is *nothing matched*. |
| `mod` | string | yes | The mod's name for this game: the name of the built mod's folder the makers' tools write (`<out>/<title id>/<mod>/`). |
| `recorded_on` | string | yes | What it was made on, in words (version, language, core). Not read by a build. |
| `texture_recipe` | object | no | The texture part (below). |
| `archive_edit` | object | no | The archive part (below). |
| `extends` | string | no | The `title_id` of another section of the same file, laid under this one. |

`title_id` is given by every section itself; `game`, `mod` and `recorded_on` are required of a section with what it
extends laid under it, so a section that extends may leave out what it shares (as the core reads it).

Nothing else; an unknown key is refused. **`extends`**: for a game whose textures and files are another's (twin
releases such as Scarlet and Violet), the section names the other's title id and gives only what differs: `game`,
`title_id`, `mod`, `recorded_on`. The section it names (with what that one extends, at most 32 deep, never coming back
to itself) is laid under it: each key this section gives replaces the base's whole (a part given replaces the base's
part whole; `extends` itself is not carried). So a hash filled in the base serves both games. Only for textures
recorded with the same hashes, and files read the same, in both: check by recording.

After `extends`, a section has at least one part. A part present is checked whole, even with empty lists.

### Limits

At most **1 MB** (1,048,576 bytes); UTF-8 with no byte order mark; JSON with no comments and no trailing commas,
**nesting at most 24 deep** (each object and array a level; the deepest of today's files is 10); strings at most **4096 characters**; numbers whole as
written (`1`, never `1.0` or `1e0`); **every object refuses a key given twice**. A file that breaks any rule here or
below is refused whole, *the mod file is not valid*.

### Groups

**`group`** (on a texture entry or an edit): entries and edits built together or not at all. A partial swap is worse
than none (an A shown as B while the B is still B gives two Bs), so A with B and X with Y are each one group. **A
group spans both parts**: a group name used in the texture part and the archive part of one section is one group,
built whole or left out whole in both. Absent, an entry is a group of its own, `#<index>` (its place in `entries`),
and an edit too, `#edit-<index>` (its place in `edits`).

**No partial swaps between groups either.** Where one group cannot be built (a texture with no source in the game
file, or no hash) while another group showing the same buttons on the same screens can, a screen would show two names
for one button: the two belong in one group. Kirby and the Forgotten Land's icon edits and its running-text glyphs are
one group, as Luigi's Mansion 3's icons and its font are. A pair is never split across groups.

## The texture part (`texture_recipe`)

| Key | Type | Required | Meaning |
|---|---|---|---|
| `textures` | object | yes | Each texture by a name of the part's own (1 to 64 letters, digits, `_` and `-`; it names the entry's file, `<name>.bin`), at most 1024. |
| `entries` | array | yes | One catalog entry each, at most 1024. |

### A texture

| Key | Type | Required | Meaning |
|---|---|---|---|
| `hash` | string or null | yes | The XxHash64 texture replacement knows it by (its first level as loaded, one layer, row padding counted as zero), 16 hexadecimal digits; from the recording's file name. `null`: a texture known to exist that no recording has held yet: every group needing it is left out until someone records it and fills the hash in. |
| `format` | string | yes | A name of RyuLinguine's `Format` (`Bc4Unorm`, `R8G8Unorm`, `Astc8x8Srgb`…). |
| `width`, `height` | whole numbers, 1 to 16384 | yes | Its first level's size. |
| `shows` | string | no | In words, what the texture is and where the game shows it, for the person reading the file. Not read by a build. |
| `source` | object or null | no | Where it lives in the game file (below). Absent or null: no source; its groups cannot be built from the game file. |
| `unrecorded_ok` | string | no | The reason in words: the file vouches for the texture's hash without a recording, because it was worked out from the game file (the texture unswizzled and hashed as the core does, the same way that gave the recorded hash of its neighbours). Needs a hash. Its group is built though no recording holds it, but only by entries that lay it anew whole from a recorded partner (`replace_with`); it may not be drawn in, moved or give pixels. For a button the game draws only on screens hard to reach (Metroid Prime Remastered's Y), whose partner's change would otherwise leave two of one letter. The makers' tool says which entries were built this way; `--verify` checks their files against the partner but cannot check the hash. A build from the game file checks every hash anyway. |

A first level is at most 64 MB.

### A source

| Key | Type | Required | Meaning |
|---|---|---|---|
| `file` | string | yes | The file in the game: `romfs/<path>`, with `/` between parts, no empty part, no `.` or `..`, no `\`, `:` or `\|`. Read from the romfs the game sees: its newest update laid over its base. |
| `chain` | array of strings | yes | Each container or compression in order from the romfs file to the texture, at most 16 steps (the grammar below). |
| `confirmed` | boolean | no | True only when the texture, taken from the file this way, was seen to hash to the texture's `hash`. Not read by a build, which checks the hash itself. |

`"source": null`, or a word in the mod's `README.md`, where a texture has no single source. A game whose every group
lacks a source is hidden in the launcher.

### The source chain

Each step is a string, `<kind>` or `<kind>:<argument>`; an argument is 1 to 512 printable characters.

```
chain      = container* texture
container  = "yaz0" | "zstd" | "zstd:" dictionary | "sarc:" member | "bffnt:bntx"
           | "zlib" | "offset:" number | "pack:TXTR:" asset-id | "gpu-lzss" [ ":" share { "," share } ]
           | "oodle-kraken:" size | "trpfs:" file | "trpak:" file
texture    = "bntx:" name-or-index [ "layer:" number ] | "blocklinear:" gobs
dictionary = "romfs/" path { "|" ( "yaz0" | "zstd" | "sarc:" member | "offset:" number ) }
```

The chain ends at a texture, and only there: `bntx` (with `layer` after it), or `blocklinear`; `trpfs` comes only
first. Any other order is refused. A step a core does not build yet leaves its groups out ("update the core"), never the whole file.

| Step | What it reads |
|---|---|
| `yaz0` | Yaz0 (Nintendo's LZ77): `Yaz0`, the unpacked size big-endian, then groups of eight. At most 256 MB unpacked. |
| `zstd`, `zstd:<dictionary>` | Zstandard: a frame, or frames laid end to end, at most 256 MB unpacked. With a dictionary of the game's where the frames were made with one: `<dictionary>` is where it lives in the game, `romfs/<path>` and then, each after a `\|`, the steps from that file to it, at most 8, each `yaz0`, `zstd` (with no dictionary), `sarc:<member>` or `offset:<n>` (Tears of the Kingdom's `zstd:romfs/Pack/ZsDic.pack.zs\|zstd\|sarc:zs.zsdic`). |
| `sarc:<member>` | A SARC archive's member by its path (`Layout/PaKeyAssign.Nin_NX_NVN.szs`); a member stored with no name by its name hash, eight hexadecimal digits. |
| `bffnt:bntx` | The BNTX holding a BFFNT font's sheets: from the BNTX's magic to the font's end. |
| `bntx:<name or index>` | A BNTX's texture by its name (`NXBtnIconA_00^t`), or by its index where no texture has that name (`bntx:0`): its first level, unswizzled with the BNTX's own block height. |
| `layer:<n>` | After `bntx`: layer *n* of an array (a font's sheets), each layer a share of the image. 0 when absent. |
| `zlib` | Zlib streams laid end to end, inflated one after another, with up to 7 zero bytes of padding between two streams passed over (as Luigi's Mansion 3's `global.data` has). |
| `offset:<n>` | The bytes from byte *n* on (*n* at most 2147483647). After `zlib`: the texture's first byte in what the streams inflate to. **Before `zlib`**: the streams start at byte *n* of the file, inflated forward from there: one zlib stream inside a container no step reads, as in Donkey Kong Country: Tropical Freeze's packs (`["offset:6038307", "zlib", "blocklinear:2"]` on `romfs/UI/UIPak.pak`). |
| `blocklinear:<gobs>` | The texture itself, in the texture's format and size, block-linear with a block height of *gobs* GOBs (1, 2, 4, 8, 16 or 32), for an engine with no named containers. |
| `pack:TXTR:<asset id>` | Retro Studios' RFRM pack (Metroid Prime Remastered): the member by its 16-byte asset ID, 32 hexadecimal digits. |
| `gpu-lzss` | The LZSS of 4-byte units a `TXTR`'s `GPU ` section of one chunk is packed with: its first 32 bits say how (3, this LZSS), then one flag byte for eight items, top bit first, a set flag a two-byte back reference (units less one in the first byte's top four bits, distance in units in the low twelve), a clear one a 4-byte unit as it is; the stream runs to the section's end. |
| `gpu-lzss:<share>,<share>,…` | A `GPU ` section of several chunks laid end to end, each its kind (3) then its LZSS stream, which does not mark its own end: a chunk ends where it has unpacked its share, and the next chunk's kind follows. Every chunk's share is given, in order: 1 to 16 whole numbers of bytes, each a multiple of 4 and at least 4, at most 256 MB in all (the TXTR's `HEAD` does not state them: the first share is the GPU's padded layout of the smaller levels). A chunk refers back only into its own bytes. Metroid Prime Remastered's Joy-Con picture: `["pack:TXTR:39f68c7b9c755643978ee4ba770b3e9b", "gpu-lzss:351744,1048576", "offset:351744", "blocklinear:16"]`. |
| `oodle-kraken:<size>` | **Version 2.** Oodle Kraken, decompressed to exactly *size* bytes (0 to 268435456), the size its container records (Kraken data does not say it). The RyuLinguine core decodes it with its own decoder, written from a specification; data left over, or any part of the format it does not know, is refused. Where a TRPAK holds the data, `trpak` decompresses it itself: this step is for Kraken data in a container no step reads. |
| `trpfs:<file>` | **Version 2.** Game Freak's file system (Pokémon Scarlet and Violet's `romfs/arc/data.trpfs`): the TRPAK pack that holds *file*, found through the index beside it (`data.trpfd` for `data.trpfs`). *file* is the file's path as the game names it (`appli/…/x.bntx`), or its hash, 16 hexadecimal digits: FNV-1a 64 of the path's UTF-8 with Game Freak's offset basis, `0xCBF29CE484222645` (not the standard `…2325`), and the standard prime; the TRPFS knows a pack by the same hash of its name in the index (`arc/….trpak`). Only the index, the TRPFS's table and the one pack are read, however large the file. First in a chain only. |
| `trpak:<file>` | **Version 2.** A file in a TRPAK pack, by its path or hash as for `trpfs`, unpacked: stored as it is (kind 255), or Oodle Kraken (kind 3) to the size the pack gives. Another kind is refused. |

### An entry

| Key | Type | Required | Meaning |
|---|---|---|---|
| `name` | string | yes | What it does, for people: the catalog entry's name is `"<game>: <name>"`. |
| `texture` | string | yes | The texture it changes, one of the part's. **One entry per texture** (it names the texture's one file). |
| `group` | string | no | Above, "Groups". |
| `replace_with` | string | one of these four | The first level laid anew with another texture's bytes (same format and size): a button with a partner of its own (the A picture where the B is, and the B where the A is). Stands alone. |
| `draw` | array of draw steps | | Letters drawn anew (below). |
| `move_blocks` | array of moves | | Areas of whole blocks exchanged in the stored bytes, in any block format (BC1/3/7 and ASTC too), with no decoding: for a sheet whose cells sit on block edges (4 pixels for BC, the block's own size for ASTC, 1 for uncompressed). |
| `swaps` | array of moves | | Areas exchanged by the engine itself as the texture loads (only `Bc4Unorm` and the four-byte RGBA and BGRA formats); kept in the catalog, not baked into a file. For a sheet that is not the same each time (a swap is applied to whatever loads with that hash). |
| `unpaired_ok` | string | no | The reason in words: the file vouches for building the known half of a group whose partner no recording has held (`"hash": null`). For a button style whose partner the game may never draw, where leaving the half alone would itself put two of one letter on a screen (an A of one style next to a B of another style drawn as A). The makers' tool prints such groups as "half built", with the reason; its `--include-unpaired` does the same for every group, for trying one out; `--verify` accepts either. |
| `levels_ok` | boolean | no | A texture with more than one mip level refuses `replace_with`, `draw` and `move_blocks` (a replacement changes the first level only, so a smaller level would still show the old letter) unless the entry says `true`. |

At most 64 moves, swaps or draw steps an entry.

**A move or swap** is `{ "from": [x, y, width, height], "to": [x, y] }` in pixels of the first level, every number 0
to 16384. A block move's two areas lie on block edges, inside the texture's blocks and apart, and no two moves of an
entry touch the same blocks. A swap's areas lie inside the picture.

**A draw step** clears the letter in `letter.rect` of one channel and draws the letter found in `from.rect` (of this
texture or another) at the old one's height and centre:

- `letter`: `rect` (inside the texture, required), `channel` (an index, or a list of 1 to 4: `[0, 1, 2]` for the R, G
  and B of a colour picture; each one the format has: one for BC4 and R8, two for BC5 and R8G8, four otherwise; 0
  when absent), `mask`, `min_part`, `threshold`. With a list of channels the letter is found once, in their mean, and
  drawn in each with that channel's own ink and ground, so the channels stay in register.
- `from`: `rect` (inside that texture, required), `texture` (the entry's own when absent; the donor is the picture
  before any step), `channel` (the letter's when absent), `mask`, `transform`, `min_part`, `threshold`.
- `mask`: how the letter is found: `holes` (cut out of a bright shape; when absent), `dark` (dark on light) or
  `bright` (light on dark).
- `transform` (on `from`): `mirror_top` builds an X from a Y (its top half laid again upside down), `mirror_left` the
  same sideways, `flip` turns the donor letter upside down (a donor from a picture the game stores upside down, such
  as a font sheet, drawn into an upright one).
- `threshold` (0 to 255; 128 when absent): the value from which a pixel counts as bright: higher for a light letter on
  a mid-grey disc that is itself above 128. `min_part` (1 or more) drops pieces of a letter smaller than that many
  pixels (a stray pixel of shading).
- On the step: `height` (a whole number, or `"donor"` for the donor letter's own size, for two letters of one picture
  exchanged), `nudge` (`[x, y]`), `clear` (ground laid that many pixels around the old letter, 1 or more; 1 when
  absent), `ground` (`flat`, one value for all, when absent; `rows`: each row of the cleared area laid with that row's
  own ground, for a letter on a shaded disc, where a flat fill would leave the old letter's shape as a band).

The picture is decoded, drawn in, and only the blocks touched are encoded again (the rest stay byte for byte): BC4,
BC5, BC7, ASTC and uncompressed formats.

### Checked as it is read

Before anything is built: `recorded_on` is required; a key not named here (on the part, a texture, a source, an
entry, a draw step, its `letter` or `from`, a block move or a swap) is refused as a slip; every texture an entry names
(`texture`, `replace_with`, `from.texture`) must be one of the part's; every `rect` and channel must lie inside its
texture; one entry a texture; masks, transforms, heights and channel lists only as above.

## The archive part (`archive_edit`)

Files of the game's romfs, the containers around each, and edits inside them, each keeping every byte count. It holds
numbers and instructions only (paths, container chains, member and texture names, offsets, SHA-256 hashes), never a
byte of a game. First user: Kirby and the Forgotten Land.

| Key | Type | Required | Meaning |
|---|---|---|---|
| `files` | object | yes | Each file by a name of the part's own (1 to 64 letters, digits, `_` and `-`), at most 64. |
| `edits` | array | yes | At most 1024 (below). |

### A file

| Key | Type | Required | Meaning |
|---|---|---|---|
| `file` | string | yes | `romfs/<path>`, as a source's `file`, read from the romfs the game sees. It is also where the built file is written: `<out>/romfs/<path>`. No part may be one a disk refuses or reads as something else (ending in `.` or a space, holding `<>"?*` or a control character, `CON`, `PRN`, `AUX`, `NUL`, `COM0`-`COM9`, `LPT0`-`LPT9`, with or without an extension). Two files may not name one path, letter case aside. |
| `chain` | array of strings | yes | The containers around the bytes edited, outermost first, at most 16: `sized:u32le` (a 4-byte little-endian size, then the rest: the size is what the next step unpacks to, or the rest's own length when it is last), `zstd`, `zstd:<dictionary>` (the source chain's grammar), `yaz0`. May be empty (a plain file). |
| `sha256` | string | yes | 64 hexadecimal digits: the SHA-256 of the bytes the chain ends at, before any edit. **The version check**: a file that differs at all leaves out every group touching it, *nothing matched*. Of the unpacked bytes, so a file packed again but the same inside still matches. |

### An edit

| Key | Type | Required | Meaning |
|---|---|---|---|
| `name` | string | yes | What it does, for people and the log. |
| `group` | string | no | Above, "Groups". |
| `file` | string | yes | The part's name of the file it edits. |
| `at` | array of strings | yes | The steps from the file's unpacked bytes to the **target**, at most 16: `sarc:<member>` (by path, or by name hash as 8 hexadecimal digits for a member with no name), `bffnt:bntx` (the BNTX in a font, to the font's end), `bntx:<name or index>` (a texture's whole image: every level and layer; only last). Empty: the whole file. |
| `exchange_strings` | array of pairs | one of these three | Each pair `[a, b]`: two strings of one length, 1 to 255 printable ASCII characters, unlike; no string in two pairs; 1 to 64 pairs. In the target, every **whole** NUL-terminated string (begun at the target's start or after a NUL, ended by a NUL inside the target) that is `a` becomes `b`, and `b` becomes `a`, at once. For name tables (a BFLAN's texture pattern names, a BFLYT's material names). |
| `count` | whole number, 1 or more | with `exchange_strings`, and only with it | How many strings it changes in the target; any other number leaves the group out, *nothing matched*. |
| `copy_texture` | object | | The target, which ends at `bntx:`, has its whole image laid anew with another texture's: `{ "file": <the part's name of a file>, "at": [...] }`, also ending at `bntx:`, read from that file **as the game has it**. Their layouts must be the same, or the group is left out (*nothing matched*): the texture info's flags, dimension, tile mode, swizzle, levels, samples, format, width, height, depth, layers, block height, image size, alignment and each level's offset from the first. The texture info, names and name dictionary are never touched (a rename would break the dictionary's lookup tree). |
| `before_sha256` | string | with `copy_texture`, and only with it | The SHA-256 of the target's image as the game has it: the copy is made only over the picture the file knows. |
| `exchange_bytes` | array | | `[{ "a": <offset>, "b": <offset>, "length": <n> }]`, 1 to 64: two ranges of the target, offsets from its start, exchanged; no range of the edit overlapping another, its partner's included. Guarded by the file's `sha256`, since offsets mean nothing on another version. For fixed-layout tables (a font's `cmap`). |

An edit that changes no byte leaves its group out, *nothing matched*.

### Building it

Each file an edit reads (its own, and a `copy_texture` source's) is read once and unwrapped through its chain, then
hashed. Groups are tried in the order they first appear, each alone, on copies of its files: each edit's target is
found in the bytes as the game has them (never in bytes another edit changed), and its edit written in; then every
target of the group is found again in the edited bytes, at the same place and of the same length, or the group is
refused. A file is written when a group built edits it, with only the built groups' edits, wrapped again innermost
first (`zstd` packed as one frame with its size, `sized:u32le` written anew; `yaz0` can be read but not yet written,
so a group editing a `yaz0` file is left out), then read back through its chain and compared. Nothing in a file moves:
no offset, member table, alignment or relocation is rewritten, only the compression around it is redone.

## The built mod

What the core (or a makers' tool) writes, only under the out folder, only where something was built:
`textures/catalog.json` and `textures/<texture>.bin` for the texture part (the first level, rows padded to four
bytes, the padding zero; the catalog as Python's `json.dump` with an indent of 2 and a newline after writes it), and
`romfs/<path>` for each file of the archive part. Nothing built: nothing written. The built mod is kept on the
player's machine, in their launcher's mods folder, and never enters this repository.

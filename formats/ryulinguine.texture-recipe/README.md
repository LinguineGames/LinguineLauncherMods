# Format `ryulinguine.texture-recipe`, version 1

The texture recipe RyuLinguine's texture replacement is built from: an Xbox-prompts mod, or any mod that lays a
game's textures anew. The format belongs to the RyuLinguine core family (`spec/known.json`); the launcher never reads
a recipe. Today the makers' Python tool (`tools/xbox-prompts`) builds one from a recording; the core's own build from
the player's game file is to come.

A change an older builder could not follow (a new step, a new container) makes a new version, written as a new
section here and a new version in `spec/known.json`; a field an older builder may ignore does not.

## The files of a mod in this format

- One or more recipe files in the mod's folder, each named `<lowercase name>.json` (letters, digits and hyphens),
  no folders. **Each file is one game's recipe**: its `title_id` is that game's id in the mod's `mod.json`, and every
  game in `mod.json` has exactly one recipe file.
- A recipe may `extend` another file of the same folder, named by its file name alone (no folder, no `..`).
- The format's check (`tools/xbox-prompts/check_recipe.py`) reads each file as the tool reads it, with every check
  below, and says per game whether it can be built from the game file: `whole` when every group's every texture has
  a hash and a `source`, `part` when some groups do (naming the others), `none` when no group does.

## A recipe

```json
{
  "game": "Pokémon Violet",
  "title_id": "01008F6008C5E000",
  "mod": "Violet Xbox prompts",
  "recorded_on": "Pokémon Violet 4.0.0, English, RyuLinguine 1.5.88",
  "textures": {
    "a_small": { "hash": "C8F20C35A8D2D2AD", "format": "Bc4Unorm", "width": 32, "height": 32, "shows": "the A button" },
    "b_small": { "hash": "8C545E103DFA09BC", "format": "Bc4Unorm", "width": 32, "height": 32, "shows": "the B button" },
    "x_small": { "hash": null, "format": "Bc4Unorm", "width": 32, "height": 32, "shows": "the X button: not recorded yet" }
  },
  "entries": [
    { "group": "A/B", "name": "A shown as B", "texture": "a_small", "replace_with": "b_small" },
    { "group": "A/B", "name": "B shown as A", "texture": "b_small", "replace_with": "a_small" },
    { "group": "title", "name": "PRESS (A) shown with B", "texture": "title",
      "draw": [ { "letter": { "channel": 0, "rect": [171, 10, 60, 60], "mask": "holes" },
                  "from":   { "texture": "title", "channel": 0, "rect": [249, 24, 25, 33], "mask": "bright" } } ] }
  ]
}
```

- **`textures`**: each texture by a name of the recipe's own, known as the engine knows it (`hash` in hex,
  `format` a name of RyuLinguine's `Format`, the first level's `width` and `height`; all from the recording's
  file name). `"hash": null` names a texture known to exist that no recording has held yet: every entry needing
  it is left out until someone records it and fills the hash in. `shows` (optional) says in words what the
  texture is and where the game shows it, for the person reading the recipe; the tool does not use it.
- **`entries`**: one catalog entry each, for its `texture`, doing one of:
  - `replace_with`: the first level laid anew with another texture's bytes (same format and size): a button
    with a partner of its own (the A picture where the B is, and the B where the A is).
  - `draw`: letters drawn anew, each step clearing the letter in `letter.rect` of one channel and drawing the
    letter found in `from.rect` (of this texture or another) at the old one's height and centre. A letter is
    found by `mask`: `holes` (cut out of a bright shape), `dark` (dark on light) or `bright` (light on dark).
    `from.transform` `mirror_top` builds an X from a Y (its top half laid again upside down), `mirror_left`
    the same sideways, and `flip` turns the donor letter upside down (a donor from a picture the game stores
    upside down, such as a font sheet, drawn into an upright one); `height` and `nudge` adjust size and place (`"height": "donor"` keeps the donor letter's
    own size, for two letters of one picture exchanged). `letter.channel` may be a list (`[0, 1, 2]` for the R,
    G and B of a colour picture): the letter is found once, in their mean, and drawn in each with that channel's
    own ink and ground, so the channels stay in register; the donor is read from the same channels unless
    `from.channel` says. `threshold` (on `letter` or `from`) is the value from which a pixel counts as bright
    (128 unless said): higher for a light letter on a mid-grey disc that is itself above 128. `min_part` (on `letter` or `from`) drops pieces of a letter smaller than that many
    pixels (a stray pixel of shading); `clear` (on the step) lays ground that many pixels around the old
    letter (a whole number, 1 or more; 1 unless said); `"ground": "rows"` (on the step) lays each row of the cleared
    area with that row's own ground instead of one value for all, for a letter on a shaded disc (a flat fill would
    leave the old letter's shape as a band of one shade). The picture is decoded, drawn in, and only the blocks
    touched are encoded again (the rest stay byte for byte). BC4, BC5, BC7 (BC7's mode 6, one subset, by the
    tool itself), ASTC (every block size, through astcenc) and uncompressed formats.
  - `move_blocks`: areas of whole blocks exchanged in the stored bytes, in any block format (BC1/3/7 and ASTC
    too), with no decoding: for a sheet whose cells sit on block edges (4 pixels for BC, the block's own size
    for ASTC). Each move is `{ "from": [x, y, width, height], "to": [x, y] }`; its two areas lie inside the
    texture's blocks and apart, and no two moves of an entry touch the same blocks.
  - `swaps`: areas exchanged by the engine itself as the texture loads (only `Bc4Unorm` and the four-byte RGBA
    and BGRA formats); kept in the catalog, not baked into a file. Useful for a sheet that is not the same each
    time (a swap is applied to whatever loads with that hash).
- **`group`**: entries built together or not at all. A partial swap is worse than none (an A shown as B while
  the B is still B gives two Bs), so A with B and X with Y are each one group.
- **`unpaired_ok`** (on an entry, with the reason in words): the recipe vouches for building the known half of a
  group whose partner no recording has held (`"hash": null`). For a button style whose partner the game may never
  draw, where leaving the half alone would itself put two of one letter on a screen (an A of one style next to a
  B of another style drawn as A). The tool prints such groups as "half built", with the reason. `--include-unpaired`
  does the same for every group of a recipe, for trying one out; `--verify` accepts either.
- **`unrecorded_ok`** (on a texture, with the reason in words): the recipe vouches for a texture's hash without a
  recording, because it was worked out from the game file (the texture unswizzled and hashed as the core does, the
  same way that gave the recorded hash of its neighbours). Its group is built though no recording holds it, but
  only by entries that lay it anew whole from a recorded partner (`replace_with`); it may not be drawn in, moved
  or given pixels. For a button the game draws only on screens hard to reach (Metroid Prime Remastered's Y), whose
  partner's change would otherwise leave two of one letter. The tool says which entries were built this way, and
  `--verify` checks their files against the partner but cannot check the hash.
- **`extends`** (a recipe file's name, beside it): for a game whose textures are another's (twin releases such as
  Scarlet and Violet), the recipe names the other one's and gives only what differs: `game`, `title_id`, `mod`,
  `recorded_on`. Every key it gives replaces the base's; `textures` and `entries` come from the base, so a hash
  filled in there serves both games. Only for textures recorded with the same hashes in both: check by recording.
- A texture with more than one mip level refuses `replace_with`, `draw` and `move_blocks` (a replacement changes
  the first level only, so a smaller level would still show the old letter) unless the entry says
  `"levels_ok": true`.
- **`source`** (on a texture, optional): where the texture lives in the game file, **for a future preprocessing
  step, not used yet** (the Python tool ignores it; the core's build follows it: the repository's README, "How a mod reaches a player"):
  `{ "file": "romfs/<path>", "chain": ["yaz0", "sarc:<member>", "bntx:<texture name>"], "confirmed": true }`.
  `chain` is each container or compression in order from the romfs file to the texture (for example `zstd`,
  `zstd:<dictionary>` for a zstd frame made with one of the game's dictionaries, where `<dictionary>` is a romfs path, then `|` and the steps from that file to the dictionary (for example Tears of the Kingdom's `zstd:romfs/Pack/ZsDic.pack.zs|zstd|sarc:zs.zsdic`),
  `yaz0`, `sarc:<member path>`, `bffnt:bntx` for the BNTX inside a font, `bntx:<name or index>`, `layer:<n>` for
  one layer of an array; for an engine with no named containers, `zlib` for a file of zlib streams laid end to end (with up to 7 zero bytes of padding between streams, as Luigi's Mansion 3's `global.data` has),
  or, after an `offset:<n>`, the streams from that byte of the file on (one zlib stream inside a container no step reads,
  as in Donkey Kong Country: Tropical Freeze's packs),
  `offset:<n>` for the texture's first byte in what they inflate to, and `blocklinear:<block height in GOBs>` for how
  its first level is swizzled there; for Retro Studios' RFRM packs (Metroid Prime Remastered), `pack:TXTR:<asset id>`
  for the member by its 16-byte asset ID in hex, `gpu-lzss` for the LZSS of 4-byte units its GPU section is
  packed with). `confirmed` is true only when the texture, unswizzled from the file, was seen to hash to
  the recipe's `hash`. `null`, or a word in the mod's `README.md`, where a texture has no single source.
- The recipe is checked as it is read, before anything is built: `recorded_on` is required, a key not named in
  this specification (on the recipe, a texture, an entry, a draw step, its `letter` or `from`, a block move or a swap)
  is refused as a slip, every texture an entry names (`texture`, `replace_with`, `from.texture`) must be one of
  the recipe's, and every `rect` and channel must lie inside its texture.

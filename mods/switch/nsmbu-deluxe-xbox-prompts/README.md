# New Super Mario Bros. U Deluxe: Xbox prompts

Mod file: [mod.rlmod](mod.rlmod) (a texture part). Title `0100EA80032EA000`, recorded on **1.0.0** (the base game, no
update; the core logged `Update none` and version 1.0.0), English, RyuLinguine 1.5.93, 2026-11-28. One game section
covers both games (New Super Mario Bros. U and New Super Luigi U): they are one title and share their layouts.
Re-recorded the same day with the padding fix (title, file select, map menu, Button Settings); every texture
of the current build comes from that recording.

## Where it was recorded

Title screen (L + R), the controller check, the file select (with Delete), a new New Super Mario Bros. U file:
the opening, the World 1 map with its menu (Star Coins, Change Character, Quick Save, Main Menu, the Button
Settings icon), every Button Settings page and the "Controls have been changed" box, the Items screen, World 1-1
and its pause menu, Return to main menu; Hints (all pages) and Videos; New Super Luigi U: Story Mode, How many
people are playing, Choose a character, the opening, its map, World 1-1 and its pause menu and Button Settings.
Every one-level texture was decoded and looked at as contact sheets (the 82 BC4 1024x1024 font sheets, and every
small R8, R8G8, BC5, BC7 and ASTC texture).

## The game's face-button textures

The layouts' button pictures are separate textures (BNTX in `romfs/Pack/Layout.pack`), drawn by the layout over
coloured panes; text names buttons with circled glyphs of the message font.

| Texture | Format, size | What it is | Seen on |
|---|---|---|---|
| `37799B3D4E549200` | R8G8Unorm 84x84 | KeyPictA: the A prompt (red: ring and letter, green: the disc) | (A) Confirm on Choose a character |
| `8F3502CD65EAACD9` | R8G8Unorm 84x84 | KeyPictB, the same style | the back corner's (B) on every menu |
| `4B8803DCCEB352A8`, `652B7E215BAAE65B`, `31F00497798E0657`, `08A94AAA4FD9A837` | Bc5Unorm 83x83 | KeyPictSetUpA, B, X, Y: the discs on the controller pictures | Button Settings pages |
| `57D45F9E24FE6567`, `594A30F4E2F14B1C`, `34C06961D7524384`, `801395A05A743419` (padding counted as zero; see below) | R8Unorm 45x45 | 4BtnSettingA, B, X, Y: white letters laid over the red and blue pills | the Button Settings icon at the bottom right of the map menu and the pause menu |
| `9A17B9DB12FEE679` layer 60 | Bc4Unorm 1024x1024 | the outlined message font's sheet of symbols (stored upside down): circled A, B, X, Y, L, R, Plus, Minus and others | text that names a button (not seen on a screen in this recording) |

Not face buttons, left alone: KeyPictL/R, Plus/Minus, SL/SR (BC5), the 4BtnIcon pill picture (`7BEAD2ED`, R8G8
84x84, letterless), the Button Settings icon's base (`5C4F8822`, R8G8 196x196, letterless), and the other font
sheets' plain letters.

## What the mod covers

- **The prompts' A/B** (KeyPictA and KeyPictB): each laid anew with its partner's bytes. (A) Confirm becomes
  (B) Confirm, the back corner's (B) becomes (A).
- **The Button Settings discs** (A/B and X/Y groups): partners' bytes, so the pictures read X Y / A B where they
  read Y X / B A.
- **The Button Settings icon's letters** (A/B and X/Y): partners' bytes. **These hashes need a RyuLinguine core
  that counts row padding as zero** (branch `feature/texture-hash-padding`, 7060ec539, and anything built from it
  once merged); see "The icon letters and row padding" below.
- **The message font's circled A/B and X/Y**: the 80x80 cells exchanged as whole BC4 blocks (`move_blocks`; the
  A's cell at 912, 936 with the B's at 0, 836, the X's at 80, 836 with the Y's at 164, 836, all on block edges).

## What it does not cover

- **X and Y prompts in the KeyPict style** do not exist in the game file (PaKeyAssign holds only KeyPictA and
  KeyPictB): the mod file does not name them (it did once, with no hash, which left the mod marked as built
  in part for a group that can never have a source).
- **The Command layout's KeyPictA and KeyPictB** (Bc5Unorm 84x84; the layout also has a KeyPictY) were never loaded
  in the recording; their hashes in the mod file are worked out from the game file (unswizzled with the file's own
  block height, the same way every recorded texture here matched), not seen by the core. The group builds once a
  recording holds them. Its Y has no X partner in the file.
- Later worlds, Challenges, Boost Rush and Coin Battle were not recorded; their prompts are expected to be these
  same textures, but that was not seen.

## Where the textures live in the game file (`source`)

Each texture's `source` names its file and container chain; found by walking every Yaz0 / SARC / BNTX in
`romfs/Pack/Layout.pack` and `romfs/Font/BmpFont_US.szs`, unswizzling each texture's first level (block linear,
the BNTX's own block height) and hashing it as the core does.

- Confirmed byte for byte (hash equal): KeyPictA and KeyPictB (PaKeyAssign), the four KeyPictSetUp discs
  (SetUpBtn; the same textures are in SetUpBtnDL), and the font sheet (BmpFont_US.szs, Yaz0, SARC member
  `redpro_MessageFontOutline_42.bffnt`, the BNTX inside the BFFNT, layer 60 of its 63; every recorded layer of that
  font matched the same way).
- Pixels equal, hash not checked: the icon letters (Pa4BtnSettingBtn, 4BtnSetting A/B/X/Y): all 45x45 pixels are
  the file's and the file's padding is zero, so the file's texture should hash to the padding-free hashes the core
  now uses; that was not re-checked against the file after the change, so `confirmed` stays false.
- Unconfirmed: the Command layout's KeyPictA and KeyPictB (never recorded).

## Tried live before the padding fix (2026-11-28)

The core log: `Texture replacement: 15 textures from "...New Super Mario Bros. U Deluxe Xbox prompts\textures\catalog.json"`,
then `Texture replaced:` for the font sheet (at 10 s), the prompts' B (13 s), the prompts' A, and, in the second run,
the four icon letters. On screen (mod off, then on): the file select's (B) Title Screen, then (A); Choose a character
(A) Confirm, then (B) Confirm, and its back corner; the map menu's corner (B) and icon Y X B A, then (A) and X Y A B
(first run: the icon unchanged, see above); Button Settings "Controls 1" with Y X / B A, then X Y / A B.

## The icon letters and row padding

R8Unorm 45x45 rows are 45 bytes, padded to 48 by the core's layout converter. Cores before the padding fix hashed
the padding too, and it came from guest memory or a reused buffer, not the game file: the first recording held two
different paddings of the same pixels, and one live run loaded a third, so the icon stayed Y X B A there while the
prompts beside it were swapped. The mod then listed both recorded copies of each letter (`BEBC1C1E`, `72FEF487`,
`52371010`, `E45DEE52` and `1AC60757`, `D7C690DD`, `7CCD11C6`, `32421601`), which matched only sometimes.

The padding fix (RyuLinguine `feature/texture-hash-padding`, 7060ec539) hashes such a level with its padding counted
as zero and records it with zero padding, so each letter has one hash (the four above; the eight old ones all
reduce to them). With an older core these hashes match only when the guest's padding happens to be zero, so the
icon would rarely swap; build this mod for a core with the fix. A recording made with the fix is needed to build
it (the recording's letter files must have zero padding, which `--verify` checks through their hash).

Re-recorded and tried live with the fix, 2026-11-28: the recording's four letter files carry zero padding (135
padding bytes each, all zero) and hash to their names; four separate starts of the game each logged `Texture
replaced:` for all four icon letters, the prompts' A and B, the four discs and the font sheet (11 of the 11 built
textures), and showed the icon swapped on the map menu every time.

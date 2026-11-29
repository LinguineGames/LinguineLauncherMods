# The Legend of Zelda: Link's Awakening: Xbox prompts

Mod file: [mod.rlmod](mod.rlmod) (a texture part). Title `01006BB00C6F0000`. Recorded on **1.0.1**: the
base game with the v65536 update laid over it (the launcher found the update beside the game; the core logged
`Loading update NCA from '...[v65536].nsp'` and the program's version `'1.0.1'`). English (US), RyuLinguine
1.0.0+7060ec539 (the `feature/texture-hash-padding` build), 2026-11-28.

## Where it was recorded

- the title screen, the file select (new file, name entry), the opening on the beach and in Tarin's house
- the first controllable part: Tarin's house ((A) Talk, (A) Lift, the shield's "Hold (R)" message), Mabe Village,
  the path south to Toronbo Shores ((A) Check at a sign)
- the subscreen: Items (the X and Y slots, (X)/(Y) Set item, (B) Back), Map ((X) Memories, (Y) Hide markers, (A) Pin,
  (B) Back), System (the handheld Switch picture with its labels, (A) Confirm)
- dialogue boxes, the Game Over box

Every texture of the recording (not render targets) was decoded and looked at as contact sheets.

A second session (2026-11-28) went on from the autosave to the sword on Toronbo Shores and the System page with it
held ("(B) Attack" appeared beside "(A) Confirm").

Not reached: the Chamber Dungeon (Dampé's shack), the dungeons, the crane game, an item set in the X or Y slot (no
X/Y item is had before the sword, and none was reached after it), the amiibo page. Instead the game file's UI
archives were searched for every button texture (below).

## The game's face-button textures

Text names a button with a glyph of the **pictogram font**; the HUD, the action prompt and the System page use small
textures of their own (Grezzo's UI is Nintendo's layout format: SARC archives of BFLYT layouts with one BNTX).

| Texture | Format, size | What it is | Seen on |
|---|---|---|---|
| `B33DBCB1C1797F92` | R8G8B8A8Srgb 256x1024, stored upside down | the pictogram font (61-pixel cells): circled A, B (bottom row), X, Y (third row from the bottom), with +, -, L, R, SL, SR, ZL, ZR, the sticks, D-pad arrows and the trading items | every prompt written as text: (X)/(Y) Set item, (B) Back, (X) Memories, (Y) Hide markers, (A) Pin, (A) Back on the file screens, Hold (R) |
| `2C23A97A7B983DC3` | Bc3Srgb 48x48 | X on a green disc (`BtnX_01`) | the X item slot's label, top right in play and on the Items page |
| `44121B7BAB7AA473` | Bc3Srgb 48x48 | Y on a green disc (`BtnY_01`) | the Y item slot's label |
| `AEA32F99FECB2A16` | Astc4x4Srgb 48x48 | white A on a black disc (`BtnA_00^w`) | the action prompt beside Link: (A) Talk, (A) Lift, (A) Check |
| `735CCB1E9A318528` | Bc5Unorm 48x48 | A icon, letter in R, disc in G (`BtnA_00^t`) | (A) Confirm on the System page |
| `795854E7893B3452` | Astc4x4Srgb 562x250 | the Switch in handheld mode (`SwGrip_00`), its right Joy-Con lettered A, B, X, Y | the System page |
| `E41E9A2E40A11631` | Bc5Unorm 48x48 | B icon, the A icon's style (`BtnB_00^t`) | (B) Attack on the System page, once the sword is held (recorded 2026-11-28, second session) |

The B icon's hash was first taken from the game file (below) and only later recorded, with the sword held: the
recording gave the same hash. It is built from the recorded A (`replace_with`), and stays `unrecorded_ok` so a
recording made before the sword still builds it: the System page cannot show a B beside a drawn B.

From the game file, never recorded (the mod file holds them, by the hash the game file's texture unswizzles to, the
walk that gave the B icon's hash before it was recorded):

- the X and Y icons of that style (`58EC1633316A3074`, `B689A5923C49829F`, `BtnX_00^t`, `BtnY_00^t`), used by the
  System page's controls (the B icon joined them there as "(B) Attack" once the sword was held; with no item set,
  no X or Y line shows);
- the greyed X and Y on a white disc (`5C7CA6D4A25889B4`, `A548F4C08B94C93C`, `BtnX_03^t`, `BtnY_03^t`), used while
  setting an item.

None needs the padding fix (BC3, BC5, ASTC and four-byte RGBA rows are never padded).

Checked and left alone: L, R, ZL, ZR, +, -, the stick icons, the amiibo page's Joy-Con and Pro Controller pictures
(drawn without letters at the size the game shows them; not reached).

## What the mod covers

- **The pictogram font's circled A/B and X/Y**: the 60x60 cells exchanged in the stored bytes (`move_blocks`, an
  uncompressed format, so any rectangle): A [123, 963] with B [184, 963], X [123, 841] with Y [184, 841]. Every
  prompt written as text.
- **The X and Y slot labels** exchanged whole (`replace_with`): the slot used with the Switch X button now reads Y,
  the one used with Y reads X.
- **The action prompt's A** shows a B and **the System page's A icon** shows a B: the font's B (the original glyph,
  turned upright with the new `flip` transform) drawn in at the A's height. The game has no B in the action prompt's
  style; the System page's B icon (game file) is laid with the A.
- **The handheld picture's Joy-Con**: its four letters exchanged in place (right B, bottom A, top Y, left X), found
  above the grey disc with the new `threshold` (190: the disc itself is above 128).
- **Groups**: the font, the slot labels, the action prompt's and System page's A, the B icon and the handheld
  picture are one group, built together or not at all; the X/Y icons and the greyed X/Y are a group each. All three
  have a source in the game file, so a core building from it builds all three; the X/Y ones are not confirmed
  (below). Were one of them to be refused (its texture not as the mod file says), the System page would show the X
  icon beside the handheld picture's Y for the same button: then they belong in the first group.

In the game, mod off then on (shots in the session scratchpad):

- Items page: the slot labels X, Y became Y, X; "(X)/(Y) Set item (B) Back" became "(Y)/(X) Set item (A) Back";
- Map: "(X) Memories (Y) Hide markers (A) Pin (B) Back" became "(Y) Memories (X) Hide markers (B) Pin (A) Back";
- System: the handheld picture's A, B, X, Y became B, A, Y, X, and "(A) Confirm" became "(B) Confirm";
- the file screen's back prompt reads "(A) Back" (the game's B button, written with the font).

The core logged `Texture replacement: 7 textures` and `Texture replaced:` for the font, both slot labels, the
handheld picture and the A icon. The action prompt's A was not seen loaded in the live run (no person or sign was
reached with the mod on); its file is built and verified.

## What it does not cover

- **The System page's X and Y icons and the greyed X/Y** until a recording holds them: with an item set, the
  System page would show the X and Y icons unchanged beside a swapped A/B and swapped slot labels. Not seen in the
  screens reached (no item was set). Record with an item in each slot and the System page open to fill them in.
- **Other languages**: the hashes of the US English UI archive (`regionUS/common`), the same as `regionEU/common`.
  Japanese, Korean and Chinese have their own archives and fonts, not checked.

## Where the textures live in the game file (`source`)

romfs is Nintendo's formats: `romfs/region_common/ui/pictogram.bffnt` (a BFFNT whose sheet is a BNTX, texture 0),
and the icons in `romfs/regionUS/common/ui/GameRegionCommon.arc` (an uncompressed SARC, member
`timg/__Combined.bntx`, textures by name). The handheld picture is in `romfs/region_common/ui/Game.arc`. Each was
unswizzled with its BNTX block height and hashed as the core does: the font, the slot labels, the action prompt's A,
the A icon and the handheld picture give the recorded hashes, **confirmed**. The B, X, Y and grey icons come from
the same walk: the B icon has since been recorded with that hash, **confirmed**; the X, Y and grey ones are not
yet seen by the core, not confirmed. `Game.arc` has its own `BtnA_00^w` (`12CF6B455652E2B7`), which
the US game did not load; the region's copy is the one drawn.

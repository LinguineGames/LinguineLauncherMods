# Mario Kart 8 Deluxe: Xbox prompts

Mod file: [mod.rlmod](mod.rlmod) (a texture part). Title `0100152000022000`. Recorded on **1.0.0**: the base game with no
update (the core logged `Update none` and version `1.0.0`). English, RyuLinguine 1.0.0+7060ec539 (the
`feature/texture-hash-padding` build), 2026-11-28.

## Where it was recorded

- the title screen (Press L R), the attract race
- the main menu, Single Player, Grand Prix: the cc, character, kart (with the stats view opened by Plus) and cup
  screens, "Start Grand Prix?"
- two Grand Prix races at Mario Kart Stadium and Water Park, the pause menu with Smart Steering on and off, Quit
  and "Are you sure you want to quit?", the race results and the Next Race / View Highlight Reel / Quit menu
- Battle: the rules page, the course select, a Balloon Battle and its pause menu
- VS Race: the rules page, a full race and its end menu

Every one-level texture of the recording was decoded and looked at as contact sheets (all the small UI textures,
every larger one, and every 1024x1024 font sheet).

Not reached: Online and Wireless Play, Multiplayer (it opens the system's controller applet), the Info page (it
opens the system's manual, which the core does nothing with; the game then hangs), MKTV and the licence page. The
game file was checked instead for every layout texture named as a button (below).

## The game's face-button textures

The layouts draw buttons as textures of their own (BNTX inside the `UI/cmn` archives); text names a button with a
glyph of the outlined message font.

| Texture | Format, size | What it is | Seen on |
|---|---|---|---|
| `AC82C690C4992DF1`, `2E795852EEC42CE9`, `D77829AD8C883B5E`, `E15DBEE02E5BC6DC` | Bc5Unorm 40x40 | NXBtnIconA, B, X, Y: the prompts (red: ring and letter, green: the disc), drawn yellow | (A) OK and the back corner's (B) on every menu; (Y) Tilt Controls and (X) Map in the pause menu; (Y) on the kart stats view; the (X) star rating after a race |
| `CB7D96F14940FFCF` | Bc5Unorm 64x64 | ExpBtnIconA: a ring with the letter, drawn cyan (green: the shape the game shows; red: a sharper copy with marks outside it) | the pause menu's (A) Accelerate |
| `CA03A0FD42DEBD61` | Bc5Unorm 480x420 | NXFullConPict: the Pro Controller picture of the pause menu, its face buttons lettered | the pause menu, the Accelerate line pointing at its A |
| `101C30A2FCBED98E` layer 3 | Bc4Unorm 1024x1024 | the outlined message font's fourth sheet (stored upside down): the circled A, B, X, Y in one row of 62-pixel cells (A at 435, B at 497, X at 559, Y at 621, rows 799-860) | text that names a button (not seen on a screen in this recording) |

These are the textures the prompt-swap spike found (RyuLinguine `feature/prompt-swap-spike`, `PromptSwaps.json`: the
font sheet and the 40x40 A and B), with the same hashes on this version, plus the X and Y, the pause menu's A and
the Pro Controller picture.

None of them needs the padding fix (they are BC4 and BC5, whose rows are never padded).

Checked and left alone:

- **The cluster icons** (NXBtnIconDB, DL, DR, DT and the larger DL): four circles with one filled show *where* the
  button is, not a letter, and East is East on an Xbox pad too.
- **ExpBtnIconX** (`DE8D0F402316BBAA` in the file, Bc5Unorm 64x64): the X ring of the pause menu, drawn only for a
  single sideways Joy-Con, which an Xbox pad never is. Never recorded; on a single Joy-Con its X is right as it is.
- **The Joy-Con and handheld pictures** of the pause menu (NXJoiConLPict, NXJoiConRPict, NXJoiConLRPict, NXPict) and
  the Joy-Con pictures of the demo and controller screens: shown only for those controllers.
- **The message font's Wii and Wii U glyphs** (the row above the Switch's: the Wii Remote's A and B trigger, 1, 2, C,
  Z, the Classic Controller's lowercase a, b, x, y), left over from Mario Kart 8: the Switch game never draws them.
  The spike's catalog exchanged the lowercase x and y; this mod does not touch that row.
- The other font sheets (turbo_MARIOFont's eight layers, the message font's first three, DigitalNum, PointNum): text
  only.

## What the mod covers

- **The prompts' A/B and X/Y** (NXBtnIcon): each laid anew with its partner's bytes.
- **The pause menu's (A) Accelerate**: no B exists in its style, so the A is cleared and the B of NXBtnIconB drawn in
  its place (found once in the mean of both channels, which leaves out the marks of the red channel that lie outside
  the shape; drawn in both, `clear` 3 so the green channel's soft A leaves no trace). In the game: (B) Accelerate.
- **The Pro Controller picture**: its A with its B and its X with its Y, exchanged as 16x16 areas of whole blocks
  (`move_blocks`) centred on each letter inside its dark disc, so the letters are the picture's own, untouched. The
  X and Y land one pixel off their discs' centres (the block grid), which does not show.
- **The message font's circled A/B and X/Y**: exchanged by the engine (`swaps`) as whole 61x62 cells. The cells are 62
  pixels apart, not on block edges and with no room for whole blocks, so the engine's swap (which decodes, exchanges
  and encodes the touched blocks again) is the way.

This is one controller's view; the second player's view in split screen uses the same textures.

## What it does not cover

- **Other languages' message font**: the sheet is the same in USen, USes and every EU language (one `font.sarc`); in
  USfr its fourth layer hashes to `F3EC547308F66CBB` and Japanese has five layers of its own. Neither was recorded,
  so the swap does not reach them (the button textures above are shared by every language).
- Online, Wireless and Multiplayer screens, MKTV and the licence page were not recorded; their prompts are expected
  to be these same NXBtnIcon textures and font glyphs (no other button textures exist in the file), but that was not
  seen.

## Where the textures live in the game file (`source`)

Found by walking every SARC / Yaz0 / BFFNT / BNTX under `romfs/UI` (USen and cmn), unswizzling each texture's first
level with the BNTX's own block height, and hashing it as the core does. All seven hashed equal to the recording:
**confirmed**.

- NXBtnIconA/B/X/Y: `romfs/UI/cmn/common.sarc`, SARC member `cm_L_NXBtnIcon<letter>_00.szs`, Yaz0, then that SARC's one
  member with no name (`c3525d09`, its name hash), a BNTX, texture `NXBtnIcon<letter>_00^t`. The X is also in
  `cm_L_FavoEntry_00.szs` and `menu.sarc`'s `mn_CompeData.szs`, the Y in `mn_CompeData.szs`, with the same bytes.
- ExpBtnIconA and NXFullConPict: `romfs/UI/cmn/race.sarc`, member `rc_Pause_Sg_00.szs`, Yaz0, member `c3525d09`, BNTX.
- The font sheet: `romfs/UI/USen/font.sarc` (no compression), member `turbo_messageFontOutline_50.bffnt`, the BNTX inside
  the BFFNT, texture 0, layer 3 of its 4.

## Tried live (2026-11-28)

The core log:

- `Texture replacement: 7 textures from "...Mario Kart 8 Deluxe Xbox prompts\textures\catalog.json"`
- `Texture replaced:` for the font sheet (8 s), the B and A prompts (39 s, Single Player), the Y prompt (the kart stats
  view), then the Pro Controller picture, the pause menu's A and the X prompt (the pause menu)

On screen, mod off, then on:

- Single Player: (B) back corner and (A) OK became (A) and (B) OK;
- the kart stats view: (Y) on the tilt icon became (X);
- the pause menu: (Y) Tilt Controls, (X) Map, (A) Accelerate and the picture's X Y A B became (X) Tilt Controls,
  (Y) Map, (B) Accelerate and Y X B A, the Accelerate line now pointing at the picture's B;
- the end-of-race menu: the (X) star rating became (Y).

Once, on the first start after enabling the mod, the game's GPU stalled on entering Grand Prix ("GPU processing
thread is too slow"); the next start, with the same mod and the same three replacements loaded by then (the font, A and B),
went through the same screens without it, so it is not put down to the mod.

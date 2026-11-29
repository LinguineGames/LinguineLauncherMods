"""Makes an "Xbox button prompts" texture mod for a Switch game from a mod file's texture part and the person's own
recording.

    py -3.12 -I make_mod.py --mod ../../mods/switch/<mod id>/mod.rlmod [--game <title id>] --recording <folder> --out <mods folder> [--preview <folder>]
    py -3.12 -I make_mod.py --mod ../../mods/switch/<mod id>/mod.rlmod [--game <title id>] --recording <folder> --out <mods folder> --verify

Writes the built mod, `<out>/<title id>/<mod>/textures/catalog.json` and the replacement files beside it, in
RyuLinguine's texture-replacement format (documented with the core, under "Mods"). The mod file (type
ryulinguine.mod, types/ryulinguine.mod/README.md) holds only numbers (hashes, sizes, formats, rectangles) and
instructions; every pixel written comes from the recording, which the person makes by playing their own game with
RYU_TEXTURE_RECORD set. --game names the game's section; it may be left out when the mod file has one. See README.md.
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".pylib"))
sys.path.insert(0, HERE)

import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402
from scipy import ndimage  # noqa: E402

import modfile  # noqa: E402
import textures as tx  # noqa: E402

# The engine exchanges areas itself only in these formats (TextureReplacement.CanSwap).
ENGINE_SWAPS = {"Bc4Unorm", "R8G8B8A8Unorm", "R8G8B8A8Srgb", "B8G8R8A8Unorm", "B8G8R8A8Srgb"}


class Problem(Exception):
    pass


# --- recipes -------------------------------------------------------------------------------------------------

def load_mod(path, game=None):
    """One game's texture part of a mod file (modfile.py), checked as the tool reads it, as one recipe (game,
    title_id, mod, recorded_on, textures, entries); and the names of the groups the section's archive part uses too,
    which this tool leaves out (a group is built whole, across both parts: tools/kirby-xbox-prompts or the core
    builds a group with archive edits)."""
    try:
        section = modfile.section_for(modfile.read(path), game, path)
    except modfile.ModFileError as error:
        raise SystemExit(str(error))
    recipe = modfile.texture_recipe(section)
    where = f"{path}: {section['game']} ({section['title_id']})"
    if recipe is None:
        raise SystemExit(f"{where} has no texture part (texture_recipe): nothing for this tool to build")
    check_recipe(recipe, where)
    archive = section.get("archive_edit") or {}
    edits = archive.get("edits") if isinstance(archive.get("edits"), list) else []
    archive_groups = {e.get("group", f"#edit-{i}") for i, e in enumerate(edits) if isinstance(e, dict)}
    return recipe, archive_groups


# The keys each object of a texture part may hold (types/ryulinguine.mod/README.md); any other is a typing slip, refused.
RECIPE_KEYS = {"game", "title_id", "mod", "recorded_on", "textures", "entries"}
TEXTURE_KEYS = {"hash", "format", "width", "height", "shows", "source", "unrecorded_ok"}
ENTRY_KEYS = {"group", "name", "texture", "replace_with", "draw", "move_blocks", "swaps", "unpaired_ok", "levels_ok"}
STEP_KEYS = {"letter", "from", "height", "nudge", "clear", "ground"}
LETTER_KEYS = {"channel", "rect", "mask", "min_part", "threshold"}
FROM_KEYS = {"texture", "channel", "rect", "mask", "transform", "min_part", "threshold"}
MOVE_KEYS = {"from", "to"}


def unknown_keys(where, value, known):
    if not isinstance(value, dict):
        raise SystemExit(f"{where} is not an object")
    extra = sorted(set(value) - known)
    if extra:
        raise SystemExit(f"{where}: unknown key{'s' if len(extra) > 1 else ''} {', '.join(extra)} "
                         f"(known: {', '.join(sorted(known))})")


def numbers(value, count):
    return isinstance(value, list) and len(value) == count and all(isinstance(v, int) and not isinstance(v, bool) for v in value)


def check_rect(where, rect, ref, name):
    """An area (x, y, w, h) inside a texture's first level."""
    if not numbers(rect, 4):
        raise SystemExit(f"{where}: rect {rect} is not [x, y, width, height] in whole pixels")
    x, y, w, h = rect
    if w <= 0 or h <= 0 or x < 0 or y < 0 or x + w > ref["width"] or y + h > ref["height"]:
        raise SystemExit(f"{where}: rect {rect} is not inside \"{name}\" ({ref['width']}x{ref['height']})")


def check_channels(where, spec, ref, name):
    """A channel index, or a list of them, that the texture's decoded picture has."""
    chans = channels_of(spec)
    have = tx.channels_of(ref["format"])
    if not chans or not all(isinstance(c, int) and not isinstance(c, bool) and 0 <= c < have for c in chans):
        raise SystemExit(f"{where}: channel {spec} is not one of \"{name}\"'s {have} ({ref['format']})")


def check_recipe(recipe, path):
    """A texture part (with its game's game, title_id, mod and recorded_on) checked as the tool reads it; path says
    where, in each refusal."""
    unknown_keys(f"{path}: the recipe", recipe, RECIPE_KEYS)
    for key in ("game", "title_id", "mod", "recorded_on", "textures", "entries"):
        if key not in recipe:
            raise SystemExit(f"{path}: the recipe has no \"{key}\"")
    if not isinstance(recipe["textures"], dict) or not isinstance(recipe["entries"], list):
        raise SystemExit(f"{path}: textures is an object and entries a list")
    textures = recipe["textures"]
    for name, ref in textures.items():
        unknown_keys(f"{path}: texture \"{name}\"", ref, TEXTURE_KEYS)
        for key in ("hash", "format", "width", "height"):
            if key not in ref:
                raise SystemExit(f"{path}: texture \"{name}\" has no \"{key}\"")
        if ref["format"] not in tx.BLOCK:
            raise SystemExit(f"{path}: texture \"{name}\": format {ref['format']} is not one this tool knows")
    for entry in recipe["entries"]:
        where = f"{path}: entry \"{entry.get('name')}\"" if isinstance(entry, dict) else f"{path}: an entry"
        unknown_keys(where, entry, ENTRY_KEYS)
        if entry.get("texture") not in textures:
            raise SystemExit(f"{where} names no texture of the recipe")
        own, ref = entry["texture"], textures[entry["texture"]]
        kinds = [k for k in ("replace_with", "draw", "move_blocks", "swaps") if k in entry]
        if not kinds:
            raise SystemExit(f"{where} says nothing to do")
        if "replace_with" in entry and len(kinds) > 1:
            raise SystemExit(f"{where}: replace_with stands alone")
        if "replace_with" in entry and entry["replace_with"] not in textures:
            raise SystemExit(f"{where}: replace_with \"{entry['replace_with']}\" is no texture of the recipe")
        for i, step in enumerate(entry.get("draw", [])):
            at = f"{where}, draw step {i + 1}"
            unknown_keys(at, step, STEP_KEYS)
            for key in ("letter", "from"):
                if key not in step:
                    raise SystemExit(f"{at} has no \"{key}\"")
            unknown_keys(f"{at}, letter", step["letter"], LETTER_KEYS)
            unknown_keys(f"{at}, from", step["from"], FROM_KEYS)
            check_rect(f"{at}, letter", step["letter"].get("rect"), ref, own)
            check_channels(f"{at}, letter", step["letter"].get("channel", 0), ref, own)
            donor = step["from"].get("texture", own)
            if donor not in textures:
                raise SystemExit(f"{at}, from: texture \"{donor}\" is no texture of the recipe")
            check_rect(f"{at}, from", step["from"].get("rect"), textures[donor], donor)
            if "channel" in step["from"]:
                check_channels(f"{at}, from", step["from"]["channel"], textures[donor], donor)
            else:
                # The donor is read from the letter's own channels: the donor must have them too.
                check_channels(f"{at}, from (the letter's channels)", step["letter"].get("channel", 0), textures[donor], donor)
            clear = step.get("clear", 1)
            if not isinstance(clear, int) or isinstance(clear, bool) or clear < 1:
                raise SystemExit(f"{at}: clear {clear} is not a whole number of pixels, 1 or more")
            if step.get("ground", "flat") not in ("flat", "rows"):
                raise SystemExit(f"{at}: ground {step['ground']!r} is not flat or rows")
        areas = []
        for i, move in enumerate(entry.get("move_blocks", [])):
            at = f"{where}, block move {i + 1}"
            unknown_keys(at, move, MOVE_KEYS)
            if not numbers(move.get("from"), 4) or not numbers(move.get("to"), 2):
                raise SystemExit(f"{at}: needs \"from\": [x, y, width, height] and \"to\": [x, y] in whole pixels")
            try:
                tx.check_move(ref["format"], ref["width"], ref["height"], move["from"], move["to"])
            except ValueError as error:
                raise SystemExit(f"{at}: {error}")
            x, y, w, h = move["from"]
            mine = [(x, y, w, h), (*move["to"], w, h)]
            for a in mine:
                for j, b in areas:
                    if tx.overlap(a, b):
                        raise SystemExit(f"{at}: an area {list(a)} overlaps block move {j + 1}'s {list(b)}; "
                                         f"each move must touch blocks of its own")
            areas += [(i, a) for a in mine]
        for i, swap in enumerate(entry.get("swaps", [])):
            unknown_keys(f"{where}, swap {i + 1}", swap, MOVE_KEYS)
    for name, ref in textures.items():
        if "unrecorded_ok" not in ref:
            continue
        # A texture the recipe vouches for without a recording (its hash from the game file): only an entry
        # that lays it anew whole from a partner (replace_with) needs nothing of its own bytes.
        if not ref.get("hash") or not isinstance(ref["unrecorded_ok"], str) or not ref["unrecorded_ok"]:
            raise SystemExit(f"{path}: texture \"{name}\": unrecorded_ok needs a hash and the reason in words")
        for entry in recipe["entries"]:
            if entry["texture"] == name and "replace_with" not in entry:
                raise SystemExit(f"{path}: texture \"{name}\" is unrecorded_ok: an entry for it may only replace_with")
            if name in textures_of(recipe, entry)[1:]:
                raise SystemExit(f"{path}: texture \"{name}\" is unrecorded_ok: no entry may take pixels from it")
    return recipe


def textures_of(recipe, entry):
    """Every texture an entry reads: its own and any it takes pixels from."""
    names = [entry["texture"]]
    if "replace_with" in entry:
        names.append(entry["replace_with"])
    for step in entry.get("draw", []):
        names.append(step["from"].get("texture", entry["texture"]))
    return names


# --- drawing a letter ----------------------------------------------------------------------------------------

def letter(channel, rect, mode, min_part=1, threshold=128):
    """A letter in an area of one channel (or of the mean of several): its coverage (0..1, smooth at its edge),
    where it is, its ink and ground values, where it may be drawn, where it is, and its ground.

    mode "holes":  the letter is cut out of a bright shape (a white disc with a dark A);
         "dark":   the letter is the dark pixels of the area (a dark A on white);
         "bright": the letter is the bright pixels of the area (a white B in a line of text).
    min_part: pieces of the letter smaller than this many pixels are not part of it (a stray pixel of shading).
    threshold: the value from which a pixel is bright (128 unless said; higher for a light letter on a mid-grey disc)."""
    x, y, w, h = rect
    v = channel[y:y + h, x:x + w].astype(np.float32)
    bright = v >= threshold
    if mode == "holes":
        shape = ndimage.binary_fill_holes(bright)
        mask = shape & ~bright
        region = shape
    elif mode == "dark":
        mask = ~bright
        region = np.ones_like(bright)
    elif mode == "bright":
        mask = bright
        region = np.ones_like(bright)
    else:
        raise Problem(f"letter mask \"{mode}\" is not holes, dark or bright")
    if min_part > 1:
        parts, count = ndimage.label(mask)
        sizes = ndimage.sum(mask, parts, range(1, count + 1))
        mask = np.isin(parts, [i + 1 for i, n in enumerate(sizes) if n >= min_part])
    if not mask.any():
        raise Problem(f"no letter in {rect} ({mode})")
    near = ndimage.binary_dilation(mask, iterations=1)
    ground = region & ~ndimage.binary_dilation(mask, iterations=2)
    on = float(np.median(v[mask]))
    off = float(np.median(v[ground])) if ground.any() else (255.0 if on < 128 else 0.0)
    cover = np.clip((v - off) / (on - off), 0, 1) * near if on != off else mask.astype(np.float32)
    ys, xs = np.nonzero(mask)
    box = (int(xs.min()), int(ys.min()), int(xs.max() - xs.min() + 1), int(ys.max() - ys.min() + 1))
    return cover, box, on, off, region, near, mask, ground


def channels_of(spec):
    """A step's channel: one index, or a list (the R, G and B of a colour picture)."""
    return list(spec) if isinstance(spec, list) else [spec]


def mean_of(picture, channels):
    return picture[:, :, channels].astype(np.float32).mean(2)


def transform(cover, how):
    if how in (None, ""):
        return cover
    if how == "mirror_top":
        # The top half laid again, upside down, as the bottom half: an X from a Y whose arms meet at its middle.
        h = cover.shape[0]
        top = cover[:(h + 1) // 2]
        return np.concatenate([top, top[::-1][h % 2:]], 0)
    if how == "mirror_left":
        w = cover.shape[1]
        left = cover[:, :(w + 1) // 2]
        return np.concatenate([left, left[:, ::-1][:, w % 2:]], 1)
    if how == "flip":
        # The letter turned upright: a donor from a picture the game stores upside down (a font sheet).
        return cover[::-1]
    raise Problem(f"transform \"{how}\" is not mirror_top, mirror_left or flip")


def draw(picture, step, donors):
    """Clears the letter in the step's area and draws the donor's letter there at the same height and centre.
    With a list of channels the letter is found once, in their mean, and drawn in each with that channel's own ink
    and ground, so the channels stay in register. Returns the area changed."""
    target = step["letter"]
    chans = channels_of(target.get("channel", 0))
    x, y, w, h = target["rect"]
    cover, box, on, off, region, near, mask, ground = letter(mean_of(picture, chans), target["rect"], target.get("mask", "holes"), target.get("min_part", 1), target.get("threshold", 128))

    source = step["from"]
    donor = donors[source.get("texture")]
    # The donor is read from the letter's own channels unless the step says.
    dchans = channels_of(source.get("channel", chans))
    dcover, dbox, *_ = letter(mean_of(donor, dchans), source["rect"], source.get("mask", "holes"), source.get("min_part", 1), source.get("threshold", 128))
    bx, by, bw, bh = dbox
    glyph = transform(dcover[by:by + bh, bx:bx + bw], source.get("transform"))

    # The donor's letter at the old one's height (or the height the step asks, or "donor": its own size, for two
    # letters of one picture exchanged), keeping its shape.
    if step.get("height") == "donor":
        th, tw = glyph.shape
    else:
        th = int(step.get("height", box[3]))
        tw = max(1, round(glyph.shape[1] * th / glyph.shape[0]))
    scaled = np.asarray(Image.fromarray((glyph * 255).astype(np.uint8)).resize((tw, th), Image.LANCZOS), np.float32) / 255
    cx = box[0] + box[2] / 2 + step.get("nudge", [0, 0])[0]
    cy = box[1] + box[3] / 2 + step.get("nudge", [0, 0])[1]
    left, top = int(round(cx - tw / 2)), int(round(cy - th / 2))
    # "clear": how far around the old letter is laid with ground (pixels, 1 or more; 1 unless the step says).
    clear = near if step.get("clear", 1) == 1 else ndimage.binary_dilation(mask, iterations=int(step["clear"]))

    for c in chans:
        channel = picture[:, :, c].astype(np.float32)
        area = channel[y:y + h, x:x + w]
        if len(chans) > 1:
            on = float(np.median(area[mask]))
            off = float(np.median(area[ground])) if ground.any() else (255.0 if on < 128 else 0.0)
        if step.get("ground", "flat") == "rows":
            # Each row of the cleared area laid with that row's own ground, for a letter on a shaded disc (a flat
            # fill would leave the old letter's shape as a band of one shade across the shading).
            for j in range(h):
                lay = clear[j] & region[j]
                if lay.any():
                    row = ground[j]
                    area[j, lay] = float(np.median(area[j, row])) if row.any() else off
        else:
            area[clear & region] = off
        for j in range(th):
            for i in range(tw):
                yy, xx = top + j, left + i
                if 0 <= yy < h and 0 <= xx < w and region[yy, xx]:
                    k = scaled[j, i]
                    area[yy, xx] = area[yy, xx] * (1 - k) + on * k
        picture[:, :, c] = np.clip(np.round(channel), 0, 255).astype(np.uint8)
    return (x, y, w, h)


# --- building ------------------------------------------------------------------------------------------------

def build_entry(recipe, entry, recording):
    """The entry's catalog row and replacement bytes (or None), from the recording; Problem when it cannot be."""
    ref = recipe["textures"][entry["texture"]]
    fmt, width, height = ref["format"], ref["width"], ref["height"]
    found = recording.find(ref)
    data = recording.read(ref)
    size = tx.level_size(fmt, width, height)
    if found is None:
        # Never recorded, vouched for by the recipe (unrecorded_ok, replace_with only, checked as it was read).
        found = (f"\"{entry['texture']}\" (never recorded)", 1, 0)
    elif len(data) != size:
        raise Problem(f"{found[0]} holds {len(data)} bytes, not {size}")
    if found[1] > 1 and ("replace_with" in entry or "draw" in entry or "move_blocks" in entry) and not entry.get("levels_ok"):
        raise Problem(f"{found[0]} has {found[1]} levels; a replacement changes the first only (set levels_ok if that is enough)")

    row = {"name": f"{recipe['game']}: {entry['name']}", "format": fmt, "width": width, "height": height, "hash": ref["hash"].upper()}
    new = None
    if "replace_with" in entry:
        other = recipe["textures"][entry["replace_with"]]
        if (other["format"], other["width"], other["height"]) != (fmt, width, height):
            raise Problem(f"\"{entry['replace_with']}\" is not the same format and size as \"{entry['texture']}\"")
        new = recording.read(other)
    if "move_blocks" in entry:
        new = new or data
        for move in entry["move_blocks"]:
            new = tx.move_blocks(fmt, width, height, new, move["from"], move["to"])
    if "draw" in entry:
        if fmt not in tx.ENCODABLE:
            raise Problem(f"cannot draw in {fmt}")
        base = new or data
        picture = tx.decode(fmt, width, height, base).copy()
        donors = {}
        steps = entry["draw"]
        for step in steps:
            name = step["from"].get("texture", entry["texture"])
            if name not in donors:
                dref = recipe["textures"][name]
                donors[name] = picture.copy() if name == entry["texture"] else tx.decode(dref["format"], dref["width"], dref["height"], recording.read(dref))
            step["from"]["texture"] = name
        bw, bh, _ = tx.BLOCK[fmt]
        touched = np.zeros(((height + bh - 1) // bh, (width + bw - 1) // bw), bool)
        for step in steps:
            x, y, w, h = draw(picture, step, donors)
            touched[y // bh:(y + h + bh - 1) // bh, x // bw:(x + w + bw - 1) // bw] = True
        if not tx.is_block(fmt):
            touched[:] = True
        new = tx.encode(fmt, width, height, base, picture, touched)
    if "swaps" in entry:
        if fmt not in ENGINE_SWAPS:
            raise Problem(f"the engine swaps areas only in {sorted(ENGINE_SWAPS)}; use move_blocks or draw for {fmt}")
        for swap in entry["swaps"]:
            fx, fy, fw, fh = swap["from"]
            tx_, ty = swap["to"]
            if fx + fw > width or fy + fh > height or tx_ + fw > width or ty + fh > height:
                raise Problem(f"swap {swap} reaches past the texture")
        row["swaps"] = [{"from": s["from"], "to": s["to"]} for s in entry["swaps"]]
    if new is not None:
        if new == data:
            raise Problem("the replacement is the texture as it was")
        if len(new) != size:
            raise Problem(f"the replacement holds {len(new)} bytes, not {size}")
        row["replace"] = f"{entry['texture']}.bin"
    return row, new, data


def groups(recipe):
    """Entries by group: a group (a pair of buttons, say) is built whole or not at all."""
    out = {}
    for i, entry in enumerate(recipe["entries"]):
        out.setdefault(entry.get("group", f"#{i}"), []).append(entry)
    return out


def why_not(error):
    """An entry's failure in words: the tool's own reasons as they are, anything else named as unexpected (a fault
    in the tool or a recipe it did not catch), so one bad entry is reported rather than ending the run."""
    if isinstance(error, (Problem, ValueError)):
        return str(error)
    return f"unexpected {type(error).__name__}: {error}"


def build(recipe, recording, problems, unpaired=False, archive_groups=()):
    """Every entry that can be built, by group; the groups left out, with why.

    With unpaired, a group whose only gap is a texture no recording has held ("hash": null) is built without
    the entries that need it: the half that is known, for a partner the game may never draw. Off by default.
    A group the mod file's archive part uses too is left out: it is built whole, with its archive edits, or not
    at all, and this tool builds no archive edits."""
    built, left = [], []
    for group, entries in groups(recipe).items():
        if group in archive_groups:
            left.append((group, "the archive part has edits of this group too, which this tool does not build "
                                "(the core, or the game's own makers' tool, builds the group whole)"))
            continue
        names = sorted({n for e in entries for n in textures_of(recipe, e)})
        unknown = [n for n in names if not recipe["textures"][n].get("hash")]
        missing = [n for n in names if n not in unknown and recording.find(recipe["textures"][n]) is None
                   and "unrecorded_ok" not in recipe["textures"][n]]
        # A recipe may vouch for a group's known half ("unpaired_ok": why), when leaving it would itself mismatch.
        vouched = any(e.get("unpaired_ok") for e in entries)
        if (unpaired or vouched) and unknown and not missing:
            kept = [e for e in entries if not any(n in unknown for n in textures_of(recipe, e))]
            if kept:
                try:
                    built.extend((e, *build_entry(recipe, e, recording)) for e in kept)
                    left.append((group, ("built unpaired (recipe: " + next(e["unpaired_ok"] for e in entries if e.get("unpaired_ok")) + ")"
                                         if vouched else "built unpaired") + "; never recorded: " + ", ".join(unknown)))
                except Exception as error:
                    left.append((group, why_not(error)))
                    problems.append(f"{group}: {why_not(error)}")
                continue
        if unknown or missing:
            why = []
            if unknown:
                why.append("no hash in the recipe yet (never recorded): " + ", ".join(unknown))
            if missing:
                why.append("not in this recording: " + ", ".join(missing))
            left.append((group, "; ".join(why)))
            continue
        try:
            built.extend((e, *build_entry(recipe, e, recording)) for e in entries)
        except Exception as error:
            left.append((group, why_not(error)))
            problems.append(f"{group}: {why_not(error)}")
    return built, left


def gap(why):
    """How a group's note reads: half built, or left out."""
    return "half built" if why.startswith("built unpaired") else "left out"


def mod_folder(recipe, out):
    return os.path.join(out, recipe["title_id"].upper(), recipe["mod"])


def write(recipe, built, out):
    folder = os.path.join(mod_folder(recipe, out), "textures")
    os.makedirs(folder, exist_ok=True)
    for name in os.listdir(folder):
        if name.endswith(".bin") or name == "catalog.json":
            os.remove(os.path.join(folder, name))
    rows = []
    for entry, row, new, _ in built:
        if new is not None:
            with open(os.path.join(folder, row["replace"]), "wb") as f:
                f.write(new)
        rows.append(row)
    with open(os.path.join(folder, "catalog.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump({"entries": rows}, f, indent=2, ensure_ascii=False)
        f.write("\n")
    return folder


def picture_of(fmt, width, height, data):
    """A picture a person can look at: one channel grey, two side by side, colour on a checker."""
    p = tx.decode(fmt, width, height, data)
    if p.shape[2] == 1:
        return Image.fromarray(p[:, :, 0])
    if p.shape[2] == 2:
        return Image.fromarray(np.concatenate([p[:, :, 0], np.full((height, 2), 128, np.uint8), p[:, :, 1]], 1))
    checker = ((np.indices((height, width)).sum(0) // 4) % 2 * 60 + 60).astype(np.uint8)
    a = p[:, :, 3:4].astype(np.float32) / 255
    rgb = p[:, :, :3] * a + checker[:, :, None] * (1 - a)
    return Image.fromarray(rgb.astype(np.uint8))


def preview(recipe, built, folder):
    os.makedirs(folder, exist_ok=True)
    for entry, row, new, old in built:
        after = picture_of(row["format"], row["width"], row["height"], new) if new is not None else None
        before = picture_of(row["format"], row["width"], row["height"], old) if old is not None else Image.new("L", after.size, 128)
        after = after or before
        scale = max(1, 256 // max(before.size))
        sheet = Image.new("L", (before.width * 2 + 4, before.height), 128)
        sheet.paste(before.convert("L"), (0, 0))
        sheet.paste(after.convert("L"), (before.width + 4, 0))
        sheet = sheet.resize((sheet.width * scale, sheet.height * scale), Image.NEAREST)
        sheet.save(os.path.join(folder, f"{entry['texture']}.png"))


# --- verifying -----------------------------------------------------------------------------------------------

def verify(recipe, recording, out, archive_groups=()):
    """Checks a built mod against the recording and the recipe; True when every check holds."""
    failures = []
    folder = os.path.join(mod_folder(recipe, out), "textures")
    path = os.path.join(folder, "catalog.json")
    if not os.path.exists(path):
        print(f"FAIL no catalog at {path}")
        return False
    with open(path, encoding="utf-8") as f:
        catalog = json.load(f)
    # A catalog may hold the unpaired halves (--include-unpaired) or not; it must hold every complete group.
    built, _ = build(recipe, recording, [], unpaired=True, archive_groups=archive_groups)
    expected = {row["hash"]: (entry, row, new, old) for entry, row, new, old in built}
    paired, left = build(recipe, recording, [], archive_groups=archive_groups)
    required = {row["hash"] for _, row, _, _ in paired}
    unpaired_in = sorted(row["name"] for _, row, _, _ in built if row["hash"] not in required
                         and any(r["hash"] == row["hash"] for r in catalog.get("entries", [])))
    for name in unpaired_in:
        print(f"  ..  unpaired half included: {name}")
    seen = set()
    for row in catalog.get("entries", []):
        key = (row["format"], row["width"], row["height"], row["hash"])
        if key in seen:
            failures.append(f"{row['name']}: two entries know one texture")
        seen.add(key)
        if row["hash"] not in expected:
            failures.append(f"{row['name']}: not an entry the recipe builds from this recording")
            continue
        entry, want, new, old = expected[row["hash"]]
        ref = recipe["textures"][entry["texture"]]
        if old is None:
            print(f"  ..  never recorded, hash from the recipe (unrecorded_ok): {row['name']}")
        elif tx.xxh64(old) != row["hash"]:
            failures.append(f"{row['name']}: the recorded texture's XxHash64 is {tx.xxh64(old)}, not {row['hash']}")
        if (row["format"], row["width"], row["height"]) != (ref["format"], ref["width"], ref["height"]):
            failures.append(f"{row['name']}: format or size differs from the recipe")
        if row.get("swaps") != want.get("swaps"):
            failures.append(f"{row['name']}: swaps differ from the recipe")
        for swap in row.get("swaps", []):
            if row["format"] not in ENGINE_SWAPS:
                failures.append(f"{row['name']}: the engine cannot swap in {row['format']}")
        if "replace" in row:
            file = os.path.join(folder, row["replace"])
            if not os.path.exists(file):
                failures.append(f"{row['name']}: {row['replace']} is missing")
                continue
            with open(file, "rb") as f:
                have = f.read()
            size = tx.level_size(row["format"], row["width"], row["height"])
            if len(have) != size:
                failures.append(f"{row['name']}: {row['replace']} is {len(have)} bytes, the level is {size}")
            if have != new:
                failures.append(f"{row['name']}: {row['replace']} is not what the recipe makes from this recording")
            if have == old:
                failures.append(f"{row['name']}: {row['replace']} is the texture unchanged")
            if "replace_with" in entry and have != recording.read(recipe["textures"][entry["replace_with"]]):
                failures.append(f"{row['name']}: not the partner's bytes")
            if "draw" in entry and tx.is_block(row["format"]):
                bw, bh, bsize = tx.BLOCK[row["format"]]
                wide = (row["width"] + bw - 1) // bw
                stride = (wide * bsize + 3) & ~3
                # Only blocks of the drawn areas, and of the entry's block moves, may differ.
                areas = [step["letter"]["rect"] for step in entry["draw"]]
                areas += [a for move in entry.get("move_blocks", []) for a in (move["from"], [*move["to"], *move["from"][2:]])]
                allowed = set()
                for x, y, w, h in areas:
                    allowed |= {(by, bx) for by in range(y // bh, (y + h + bh - 1) // bh) for bx in range(x // bw, (x + w + bw - 1) // bw)}
                for by in range((row["height"] + bh - 1) // bh):
                    for bx in range(wide):
                        o = by * stride + bx * bsize
                        if have[o:o + bsize] != old[o:o + bsize] and (by, bx) not in allowed:
                            failures.append(f"{row['name']}: block {bx},{by} changed outside the drawn areas")
            print(f"  ok  {row['name']}: {row['hash']} {row['format']} {row['width']}x{row['height']}, {row['replace']}")
        else:
            print(f"  ok  {row['name']}: {row['hash']} {row['format']} {row['width']}x{row['height']}, {len(row.get('swaps', []))} swaps")
    for h, (entry, row, *_) in expected.items():
        if h in required and not any(r["hash"] == h for r in catalog.get("entries", [])):
            failures.append(f"{row['name']}: built from this recording but missing from the catalog")
    for group, why in left:
        print(f"  --  {gap(why)}: {group}: {why}")
    for failure in failures:
        print(f"FAIL {failure}")
    if failures:
        return False
    print("VERIFIED")
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--mod", required=True, help="../../mods/switch/<mod id>/mod.rlmod")
    parser.add_argument("--game", help="the title id of the game's section (may be left out when the mod file has one)")
    parser.add_argument("--recording", required=True, help="the folder RYU_TEXTURE_RECORD wrote")
    parser.add_argument("--out", required=True, help="the mods folder: the mod goes in <out>/<title id>/<mod>/")
    parser.add_argument("--verify", action="store_true", help="check a built mod instead of building")
    parser.add_argument("--include-unpaired", action="store_true",
                        help="also build the known half of a pair whose partner no recording has held (see README)")
    parser.add_argument("--preview", help="also write a before-and-after picture of every texture changed here")
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    recipe, archive_groups = load_mod(args.mod, args.game)
    recording = tx.Recording(args.recording)
    if args.verify:
        sys.exit(0 if verify(recipe, recording, args.out, archive_groups) else 1)

    problems = []
    built, left = build(recipe, recording, problems, unpaired=args.include_unpaired, archive_groups=archive_groups)
    if not built:
        for group, why in left:
            print(f"{gap(why)}: {group}: {why}")
        raise SystemExit("Nothing to build from this recording.")
    folder = write(recipe, built, args.out)
    if args.preview:
        preview(recipe, built, args.preview)
    for entry, row, new, old in built:
        print(f"built: {row['name']}")
        if old is None:
            print(f"  for a texture never recorded (recipe: {recipe['textures'][entry['texture']]['unrecorded_ok']})")
    for group, why in left:
        print(f"{gap(why)}: {group}: {why}")
    print(f"Wrote {folder}")
    ok = verify(recipe, recording, args.out, archive_groups)
    sys.exit(0 if ok and not problems else 1)


if __name__ == "__main__":
    main()

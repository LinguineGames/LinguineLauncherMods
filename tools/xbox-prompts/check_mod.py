"""The type check for `ryulinguine.mod` versions 1 and 2 (types/ryulinguine.mod/README.md), until the core has a check-only
mode: reads a mod file as the core reads it, with no game.

    py -3.12 -I check_mod.py <mod file> --game <game id> [--game <game id> ...]

Checks the file's shape and limits (modfile.py), every game section against mod.json's games (one section a game,
each section a game of mod.json's), the texture part as make_mod.py reads it plus the core's stricter rules and the
source chain's grammar, the archive part's every key and grammar, and the groups across both parts; then says per
game whether it can be built from the game file. Writes one JSON object to standard output:

    {"failures": [{"file": "...", "message": "..."}], "warnings": [...same...],
     "games": {"<game id>": {"buildable": "whole" | "part" | "none", "groups_without_source": ["..."]}}}

A group can be built from the game file when every texture its texture entries read has a hash and a source; an
archive edit always has one (its file is in the game). tools/check runs this for every mod of this type.
"""
import argparse
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".pylib"))
sys.path.insert(0, HERE)

import make_mod  # noqa: E402
import modfile  # noqa: E402

NAME = re.compile(r"^[A-Za-z0-9_-]{1,64}$")
HEX64 = re.compile(r"^[0-9A-Fa-f]{64}$")
MOST_TEXTURES = 1024
MOST_ENTRIES = 1024
MOST_STEPS = 64
MOST_CHAIN = 16
MOST_SIDE = 16384
MOST_ARGUMENT = 512
MOST_DICTIONARY_STEPS = 8
MOST_FILES = 64
MOST_EDITS = 1024
MOST_AT = 16
MOST_PAIRS = 64
MOST_STRING = 255
MOST_UNPACKED = 256 * 1024 * 1024
FILE_KEYS = ("file", "chain", "sha256")
EDIT_KEYS = ("group", "name", "file", "at", "exchange_strings", "count", "copy_texture", "before_sha256", "exchange_bytes")
COPY_KEYS = ("file", "at")
RANGE_KEYS = ("a", "b", "length")
SOURCE_KEYS = ("file", "chain", "confirmed")
DISK_REFUSED = re.compile(r"^(CON|PRN|AUX|NUL|COM[0-9]|LPT[0-9])$")
# The version of the type that added a chain step; a step not named here is version 1's. A file using a step of a later
# version than it says is refused, as the core refuses it, so a core building only the earlier version is never offered it.
STEP_VERSIONS = {"oodle-kraken": 2, "trpfs": 2, "trpak": 2}


class Refused(Exception):
    pass


def whole(value, least, most):
    return isinstance(value, int) and not isinstance(value, bool) and least <= value <= most


def keys(where, value, known):
    if not isinstance(value, dict):
        raise Refused(f"{where} is not an object")
    extra = sorted(set(value) - set(known))
    if extra:
        raise Refused(f"{where}: unknown key{'s' if len(extra) > 1 else ''} {', '.join(extra)} (known: {', '.join(known)})")


def text(where, value, key, required=True):
    if key not in value:
        if required:
            raise Refused(f"{where} has no \"{key}\"")
        return None
    if not isinstance(value[key], str):
        raise Refused(f"{where}: {key} is a string")
    return value[key]


def romfs_path(file, where):
    """romfs/<path>: / between parts, no empty part, no . or .., no \\, : or |."""
    if (not isinstance(file, str) or not file.startswith("romfs/") or file == "romfs/" or file.endswith("/")
            or any(c in file for c in "\\:|\0") or "//" in file or any(p in (".", "..") for p in file.split("/"))):
        raise Refused(f"{where}: file {file!r} is not a path in the game's romfs (romfs/<path>, no \"..\")")
    return file[len("romfs"):]


def whole_text(arg, least, most):
    return arg is not None and arg.isascii() and arg.isdigit() and least <= int(arg) <= most


def chain_step(step, where):
    """(kind, argument) of one chain step, by the grammar of types/ryulinguine.mod/README.md, "The source chain"."""
    if not isinstance(step, str):
        raise Refused(f"{where}: each chain step is a string")
    name, colon, argument = step.partition(":")
    argument = argument if colon else None
    if argument is not None and (not argument or len(argument) > MOST_ARGUMENT or not argument.isprintable()):
        raise Refused(f"{where}: chain step {step!r} has an empty, long or unprintable argument")
    if name in ("yaz0", "zlib") and argument is None:
        return name, None
    if name == "zstd":
        if argument is not None:
            dictionary(argument, where)
        return name, argument
    if name == "sarc" and argument is not None:
        return name, argument
    if name == "bffnt" and argument == "bntx":
        return name, argument
    if name == "bntx" and argument is not None:
        return name, argument
    if name == "layer" and whole_text(argument, 0, 1 << 16):
        return name, argument
    if name == "offset" and whole_text(argument, 0, 2 ** 31 - 1):
        return name, argument
    if name == "blocklinear" and whole_text(argument, 1, 32) and int(argument) & (int(argument) - 1) == 0:
        return name, argument
    if name == "pack" and argument is not None and argument.startswith("TXTR:") and re.fullmatch(r"[0-9A-Fa-f]{32}", argument[5:]):
        return name, argument
    if name == "gpu-lzss" and (argument is None or re.fullmatch(r"[0-9]{1,10}(,[0-9]{1,10}){0,15}", argument)):
        shares = [] if argument is None else [int(n) for n in argument.split(",")]
        if not all(n >= 4 and n % 4 == 0 for n in shares) or sum(shares) > MOST_UNPACKED:
            raise Refused(f"{where}: gpu-lzss's shares are 1 to 16 whole numbers of bytes, each a multiple of 4 and at least 4, "
                          f"at most {MOST_UNPACKED} in all")
        return name, argument
    if name == "oodle-kraken" and whole_text(argument, 0, MOST_UNPACKED):
        return name, argument
    if name in ("trpfs", "trpak") and argument is not None:
        return name, argument
    raise Refused(f"{where}: {step!r} is not a chain step of the type")


def dictionary(argument, where):
    """zstd:<dictionary>: romfs/<path>, then | and the steps from that file to it (yaz0, zstd, sarc:, offset:)."""
    parts = argument.split("|")
    romfs_path(parts[0], f"{where}: the dictionary of \"zstd:{argument}\"")
    if len(parts) - 1 > MOST_DICTIONARY_STEPS:
        raise Refused(f"{where}: a dictionary is at most {MOST_DICTIONARY_STEPS} steps into its file")
    for part in parts[1:]:
        kind, arg = chain_step(part, where)
        if not (kind in ("yaz0", "sarc", "offset") or (kind == "zstd" and arg is None)):
            raise Refused(f"{where}: {part!r} is not a step to a dictionary (yaz0, zstd, sarc:<member>, offset:<n>)")


ENDS = ("bntx", "layer", "blocklinear")


def check_chain(chain, where):
    """The source chain: containers (trpfs only first), then a texture: bntx:<name or index> (and layer:<n>), or blocklinear:<n>."""
    if not isinstance(chain, list) or len(chain) > MOST_CHAIN:
        raise Refused(f"{where}: the chain is a list of at most {MOST_CHAIN} steps, each a string")
    kinds = [chain_step(step, where)[0] for step in chain]
    for step, kind in zip(chain[1:], kinds[1:]):
        if kind == "trpfs":
            raise Refused(f"{where}: {step!r} reads a romfs file's own TRPFS, and comes only first")
    end = len(kinds)
    if end and kinds[-1] == "layer":
        end -= 1
        if not end or kinds[end - 1] != "bntx":
            raise Refused(f"{where}: layer comes only after bntx")
    if not end or kinds[end - 1] not in ("bntx", "blocklinear"):
        raise Refused(f"{where}: the chain ends at a texture: bntx:<name or index> (and layer:<n>), or blocklinear:<n>")
    for step, kind in zip(chain[:end - 1], kinds[:end - 1]):
        if kind in ENDS:
            raise Refused(f"{where}: {step!r} ends a chain, and comes only at its end")


def check_texture_part(recipe, where):
    """The texture part: as make_mod reads it (every key, bound and check), and the core's stricter rules."""
    try:
        make_mod.check_recipe(recipe, where)
    except SystemExit as error:
        raise Refused(str(error))
    textures, entries = recipe["textures"], recipe["entries"]
    if len(textures) > MOST_TEXTURES:
        raise Refused(f"{where}: more than {MOST_TEXTURES} textures")
    if len(entries) > MOST_ENTRIES:
        raise Refused(f"{where}: more than {MOST_ENTRIES} entries")
    for name, ref in textures.items():
        at = f"{where}: texture \"{name}\""
        if not NAME.match(name):
            raise Refused(f"{at}: a texture's name is 1 to 64 letters, digits, '_' and '-'")
        if ref["hash"] is not None and not (isinstance(ref["hash"], str) and re.fullmatch(r"[0-9A-Fa-f]{16}", ref["hash"])):
            raise Refused(f"{at}: hash is 16 hexadecimal digits, or null")
        for side in ("width", "height"):
            if not whole(ref[side], 1, MOST_SIDE):
                raise Refused(f"{at}: {side} is a whole number, 1 to {MOST_SIDE}")
        for key in ("shows", "unrecorded_ok"):
            if key in ref and not isinstance(ref[key], str):
                raise Refused(f"{at}: {key} is a string")
        source = ref.get("source")
        if source is not None:
            keys(f"{at}, source", source, SOURCE_KEYS)
            romfs_path(text(f"{at}, source", source, "file"), f"{at}, source")
            if "confirmed" in source and not isinstance(source["confirmed"], bool):
                raise Refused(f"{at}, source: confirmed is true or false")
            if "chain" not in source:
                raise Refused(f"{at}, source has no \"chain\" list")
            check_chain(source["chain"], f"{at}, source")
    owners = {}
    for i, entry in enumerate(entries):
        at = f"{where}: entry \"{entry.get('name')}\""
        if not isinstance(entry.get("name"), str):
            raise Refused(f"{where}: entry {i + 1} has no \"name\" string")
        if "group" in entry and not isinstance(entry["group"], str):
            raise Refused(f"{at}: group is a string")
        if entry["texture"] in owners:
            raise Refused(f"{at}: texture \"{entry['texture']}\" has an entry already ({owners[entry['texture']]}): one entry a texture")
        owners[entry["texture"]] = entry["name"]
        if "unpaired_ok" in entry and not isinstance(entry["unpaired_ok"], str):
            raise Refused(f"{at}: unpaired_ok is the reason in words")
        if "levels_ok" in entry and not isinstance(entry["levels_ok"], bool):
            raise Refused(f"{at}: levels_ok is true or false")
        for key in ("draw", "move_blocks", "swaps"):
            if key in entry and (not isinstance(entry[key], list) or len(entry[key]) > MOST_STEPS):
                raise Refused(f"{at}: {key} is a list of at most {MOST_STEPS}")
        for j, swap in enumerate(entry.get("swaps", [])):
            if not (make_mod.numbers(swap.get("from"), 4) and make_mod.numbers(swap.get("to"), 2)
                    and all(0 <= n <= MOST_SIDE for n in swap["from"] + swap["to"])):
                raise Refused(f"{at}, swap {j + 1}: needs \"from\": [x, y, width, height] and \"to\": [x, y], whole pixels 0 to {MOST_SIDE}")
        for j, step in enumerate(entry.get("draw", [])):
            sat = f"{at}, draw step {j + 1}"
            for part in ("letter", "from"):
                spec = step[part]
                if spec.get("mask", "holes") not in ("holes", "dark", "bright"):
                    raise Refused(f"{sat}, {part}: mask {spec['mask']!r} is not holes, dark or bright")
                if "threshold" in spec and not whole(spec["threshold"], 0, 255):
                    raise Refused(f"{sat}, {part}: threshold is a whole number, 0 to 255")
                if "min_part" in spec and not whole(spec["min_part"], 1, 1 << 20):
                    raise Refused(f"{sat}, {part}: min_part is a whole number, 1 or more")
                channel = spec.get("channel")
                if isinstance(channel, list) and not 1 <= len(channel) <= 4:
                    raise Refused(f"{sat}, {part}: channel is one index or a list of 1 to 4")
            if step["from"].get("transform") not in (None, "mirror_top", "mirror_left", "flip"):
                raise Refused(f"{sat}, from: transform {step['from']['transform']!r} is not mirror_top, mirror_left or flip")
            if "texture" in step["from"] and not isinstance(step["from"]["texture"], str):
                raise Refused(f"{sat}, from: texture is a string")
            height = step.get("height")
            if height is not None and height != "donor" and not whole(height, 1, MOST_SIDE):
                raise Refused(f"{sat}: height is a whole number, 1 to {MOST_SIDE}, or \"donor\"")
            nudge = step.get("nudge")
            if nudge is not None and not (make_mod.numbers(nudge, 2) and all(-MOST_SIDE <= n <= MOST_SIDE for n in nudge)):
                raise Refused(f"{sat}: nudge is [x, y] in whole pixels")
            if "clear" in step and not whole(step["clear"], 1, MOST_SIDE):
                raise Refused(f"{sat}: clear is a whole number of pixels, 1 or more")


def check_at(steps, where):
    if not isinstance(steps, list) or len(steps) > MOST_AT:
        raise Refused(f"{where}: at is a list of at most {MOST_AT} steps")
    kinds = []
    for step in steps:
        kind, _ = chain_step(step, where)
        if kind not in ("sarc", "bntx", "bffnt"):
            raise Refused(f"{where}: {step!r} is not a step of at (sarc:<member>, bffnt:bntx, bntx:<name or index>)")
        if kinds and kinds[-1] == "bntx":
            raise Refused(f"{where}: bntx:<name or index> is a texture, and comes only last")
        kinds.append(kind)
    return kinds


def check_archive_part(part, where):
    """The archive part: every key and grammar of types/ryulinguine.mod/README.md, "The archive part"."""
    keys(where, part, ("files", "edits"))
    files, edits = part.get("files"), part.get("edits")
    if not isinstance(files, dict):
        raise Refused(f"{where}: the archive part has no \"files\" object")
    if not isinstance(edits, list):
        raise Refused(f"{where}: the archive part has no \"edits\" list")
    if len(files) > MOST_FILES:
        raise Refused(f"{where}: more than {MOST_FILES} files")
    if len(edits) > MOST_EDITS:
        raise Refused(f"{where}: more than {MOST_EDITS} edits")
    paths = {}
    for name, file in files.items():
        at = f"{where}: file \"{name}\""
        if not NAME.match(name):
            raise Refused(f"{at}: a file's name is 1 to 64 letters, digits, '_' and '-'")
        keys(at, file, FILE_KEYS)
        written = text(at, file, "file")
        path = romfs_path(written, at)
        for piece in path.split("/")[1:]:
            stem = piece.split(".")[0].upper()
            if (piece.endswith(".") or piece.endswith(" ") or len(piece) > 255 or any(c < " " or c in "<>\"?*" for c in piece)
                    or DISK_REFUSED.match(stem)):
                raise Refused(f"{at}: file {written!r} has a part no disk can be trusted to write ({piece!r})")
        if path.lower() in paths:
            raise Refused(f"{at}: {written} is file \"{paths[path.lower()]}\"'s too (letter case aside)")
        paths[path.lower()] = name
        chain = file.get("chain")
        if not isinstance(chain, list) or len(chain) > MOST_AT:
            raise Refused(f"{at}: chain is a list of at most {MOST_AT} steps")
        for step in chain:
            if step == "sized:u32le":
                continue
            kind, _ = chain_step(step, at)
            if kind not in ("zstd", "yaz0"):
                raise Refused(f"{at}: {step!r} is not a step a file's chain may hold (sized:u32le, zstd, zstd:<dictionary>, yaz0)")
        if not HEX64.match(text(at, file, "sha256")):
            raise Refused(f"{at}: sha256 is 64 hexadecimal digits")
    for i, edit in enumerate(edits):
        at = f"{where}: edit \"{edit['name']}\"" if isinstance(edit, dict) and isinstance(edit.get("name"), str) else f"{where}: edit {i + 1}"
        keys(at, edit, EDIT_KEYS)
        text(at, edit, "name")
        text(at, edit, "group", required=False)
        if text(at, edit, "file") not in files:
            raise Refused(f"{at}: file \"{edit['file']}\" is no file of the archive part")
        target = check_at(edit.get("at"), at) if "at" in edit else None
        if target is None:
            raise Refused(f"{at} has no \"at\" list")
        ops = [k for k in ("exchange_strings", "copy_texture", "exchange_bytes") if k in edit]
        if len(ops) != 1:
            raise Refused(f"{at}: an edit does exactly one of exchange_strings, copy_texture, exchange_bytes")
        if ("count" in edit) != ("exchange_strings" in edit):
            raise Refused(f"{at}: count goes with exchange_strings, and only with it")
        if ("before_sha256" in edit) != ("copy_texture" in edit):
            raise Refused(f"{at}: before_sha256 goes with copy_texture, and only with it")
        if "exchange_strings" in edit:
            pairs = edit["exchange_strings"]
            if not isinstance(pairs, list) or not 1 <= len(pairs) <= MOST_PAIRS:
                raise Refused(f"{at}: exchange_strings is a list of 1 to {MOST_PAIRS} pairs")
            seen = set()
            for pair in pairs:
                if (not isinstance(pair, list) or len(pair) != 2 or not all(isinstance(s, str) for s in pair)
                        or len(pair[0]) != len(pair[1]) or not 1 <= len(pair[0]) <= MOST_STRING or pair[0] == pair[1]
                        or any(not " " <= c <= "~" for c in pair[0] + pair[1])):
                    raise Refused(f"{at}: each exchange is a pair [a, b] of two strings of one length, 1 to {MOST_STRING} printable ASCII characters, unlike")
                if pair[0] in seen or pair[1] in seen:
                    raise Refused(f"{at}: a string is in two exchanges")
                seen |= set(pair)
            if not whole(edit["count"], 1, 2 ** 31 - 1):
                raise Refused(f"{at}: count is a whole number, 1 or more")
        if "copy_texture" in edit:
            copy = edit["copy_texture"]
            keys(f"{at}: copy_texture", copy, COPY_KEYS)
            if text(f"{at}: copy_texture", copy, "file") not in files:
                raise Refused(f"{at}: copy_texture's file \"{copy['file']}\" is no file of the archive part")
            if "at" not in copy:
                raise Refused(f"{at}: copy_texture has no \"at\" list")
            source = check_at(copy["at"], f"{at}: copy_texture")
            if not target or target[-1] != "bntx" or not source or source[-1] != "bntx":
                raise Refused(f"{at}: copy_texture's target and source each end at a texture, bntx:<name or index>")
            if not isinstance(edit["before_sha256"], str) or not HEX64.match(edit["before_sha256"]):
                raise Refused(f"{at}: before_sha256 is 64 hexadecimal digits")
        if "exchange_bytes" in edit:
            ranges = edit["exchange_bytes"]
            if not isinstance(ranges, list) or not 1 <= len(ranges) <= MOST_PAIRS:
                raise Refused(f"{at}: exchange_bytes is a list of 1 to {MOST_PAIRS} ranges")
            taken = []
            for j, r in enumerate(ranges):
                rat = f"{at}: exchange_bytes {j + 1}"
                keys(rat, r, RANGE_KEYS)
                for key in RANGE_KEYS:
                    if key not in r:
                        raise Refused(f"{rat} has no \"{key}\"")
                if not (whole(r["a"], 0, MOST_UNPACKED) and whole(r["b"], 0, MOST_UNPACKED) and whole(r["length"], 1, MOST_UNPACKED)):
                    raise Refused(f"{rat}: a, b and length are whole numbers (length 1 or more)")
                mine = [(r["a"], r["length"]), (r["b"], r["length"])]
                if r["a"] < r["b"] + r["length"] and r["b"] < r["a"] + r["length"] or any(
                        s < o + ol and o < s + sl for s, sl in mine for o, ol in taken):
                    raise Refused(f"{rat}: its ranges overlap each other or another exchange's")
                taken += mine


def check_versions(section, version, where):
    """Every chain step a section reads through, against the version its file says (only a texture's source chain may
    hold a step a later version added: a file's chain and an edit's at take none of them)."""
    texture = section.get("texture_recipe")
    for name, ref in (texture or {}).get("textures", {}).items():
        for step in ((ref.get("source") or {}).get("chain") or []):
            kind = step.partition(":")[0]
            if STEP_VERSIONS.get(kind, 1) > version:
                raise Refused(f"{where}: texture \"{name}\": chain step {step!r} came in version {STEP_VERSIONS[kind]} "
                              f"of {modfile.TYPE}, and the file says version {version}")


def has_source(ref):
    source = ref.get("source")
    return bool(ref.get("hash")) and isinstance(source, dict) and isinstance(source.get("file"), str) and bool(source["file"])


def buildable(section):
    """whole, part or none, and the groups that cannot be built from the game file: across both parts, a group named
    in both is one group."""
    groups, without = {}, set()
    texture = section.get("texture_recipe")
    if texture is not None:
        for i, entry in enumerate(texture["entries"]):
            group = entry.get("group", f"#{i}")
            groups.setdefault(group, True)
            if not all(has_source(texture["textures"][n]) for n in make_mod.textures_of(texture, entry)):
                without.add(group)
    archive = section.get("archive_edit")
    if archive is not None:
        for i, edit in enumerate(archive["edits"]):
            groups.setdefault(edit.get("group", f"#edit-{i}"), True)
    without = sorted(without)
    if not groups or len(without) == len(groups):
        return "none", without
    return ("part" if without else "whole"), without


def check(path, games):
    name = os.path.basename(path)
    failures, warnings, result = [], [], {}
    try:
        with open(path, "rb") as f:
            data = f.read()
        parsed = modfile.parse(data, name)
        sections = modfile.sections_of(parsed, name)
    except OSError as error:
        return {"failures": [{"file": name, "message": f"cannot be read: {error}"}], "warnings": [], "games": {}}
    except modfile.ModFileError as error:
        return {"failures": [{"file": name, "message": str(error)}], "warnings": [], "games": {}}
    for i, section in enumerate(sections):
        where = f"{name}: games[{i}] ({section['game']}, {section['title_id']})"
        try:
            if "texture_recipe" in section:
                recipe = modfile.texture_recipe(section)
                check_texture_part(recipe, f"{where}, texture_recipe")
            if "archive_edit" in section:
                check_archive_part(section["archive_edit"], f"{where}, archive_edit")
            check_versions(section, parsed["version"], where)
        except Refused as error:
            failures.append({"file": name, "message": str(error)})
            continue
        except Exception as error:  # a file the checks above did not catch
            failures.append({"file": name, "message": f"{where}: unexpected {type(error).__name__}: {error}"})
            continue
        if section["title_id"] not in games:
            failures.append({"file": name, "message": f"{where}: title_id {section['title_id']} is not one of mod.json's games"})
            continue
        state, without = buildable(section)
        result[section["title_id"]] = {"buildable": state, "groups_without_source": without}
    titles = {s["title_id"] for s in sections}
    for game in games:
        if game not in titles:
            failures.append({"file": "mod.json", "message": f"game {game} has no section in {name} (no section's title_id is it)"})
    return {"failures": failures, "warnings": warnings, "games": result}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("mod_file")
    parser.add_argument("--game", action="append", default=[])
    args = parser.parse_args()
    out = check(args.mod_file, [g.upper() for g in args.game])
    sys.stdout.reconfigure(encoding="utf-8")
    json.dump(out, sys.stdout, ensure_ascii=False, indent=1)
    sys.stdout.write("\n")


if __name__ == "__main__":
    main()

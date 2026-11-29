"""Reads a mod file of the type `ryulinguine.mod`, version 1 (types/ryulinguine.mod/README.md): `mod.rlmod`, one
readable JSON file holding, per game, the texture part (`texture_recipe`) and the archive part (`archive_edit`).

    import modfile
    sections = modfile.read("mods/switch/<mod id>/mod.rlmod")      # every game's section, extends laid under
    section = modfile.section_for(sections, "0100000000010000")    # one game's
    text = modfile.dump(mod)                                        # the repository's hand format, for a tool that writes one

Only the file's own rules are checked here (its shape, its limits, `extends`); each part's keys and grammar are
checked by the part's reader: make_mod.check_recipe for the texture part, check_mod for both. Plain Python, no
packages.
"""
import json
import re

TYPE = "ryulinguine.mod"
VERSIONS = (1, 2)

MOST_BYTES = 1024 * 1024
MOST_DEPTH = 24
MOST_TEXT = 4096
MOST_GAMES = 32
MOST_EXTENDS = 32

TOP_KEYS = ("type", "version", "games")
SECTION_KEYS = ("game", "title_id", "mod", "recorded_on", "texture_recipe", "archive_edit", "extends")
PARTS = ("texture_recipe", "archive_edit")
HEX16 = re.compile(r"^[0-9A-Fa-f]{16}$")

# Why a file is refused, as the core's build reasons name them (types/ryulinguine.mod/README.md, "Refused").
NOTHING_MATCHED = 2
TYPE_NOT_BUILT = 5
NOT_VALID = 8


class ModFileError(Exception):
    """The mod file is refused: reason is one of the numbers above."""

    def __init__(self, reason, message):
        super().__init__(message)
        self.reason = reason


def _no_twice(pairs):
    seen = {}
    for key, value in pairs:
        if key in seen:
            raise ValueError(f"the key \"{key}\" is given twice")
        seen[key] = value
    return seen


def _not_whole(text):
    raise ValueError(f"{text} is not a whole number as written (no fraction, no exponent)")


def _depth(value):
    if isinstance(value, dict):
        return 1 + max((_depth(v) for v in value.values()), default=0)
    if isinstance(value, list):
        return 1 + max((_depth(v) for v in value), default=0)
    return 0


def _long_text(value, where="the file"):
    """The first string (a key or a value) longer than MOST_TEXT characters, as where it is; None when none."""
    if isinstance(value, str):
        return where if len(value) > MOST_TEXT else None
    if isinstance(value, dict):
        for key, item in value.items():
            if len(key) > MOST_TEXT:
                return f"{where}: a key"
            found = _long_text(item, f"{where}.{key}")
            if found:
                return found
    if isinstance(value, list):
        for i, item in enumerate(value):
            found = _long_text(item, f"{where}[{i}]")
            if found:
                return found
    return None


def parse(data, where="the mod file"):
    """The file's JSON from its bytes, with the file's limits: at most 1 MB, UTF-8 with no byte order mark, no key
    given twice, whole numbers as written, nesting at most 24 deep, strings at most 4096 characters."""
    if len(data) > MOST_BYTES:
        raise ModFileError(NOT_VALID, f"{where} is {len(data)} bytes, at most {MOST_BYTES} (1 MB)")
    if data.startswith(b"\xef\xbb\xbf"):
        raise ModFileError(NOT_VALID, f"{where} starts with a byte order mark: UTF-8 with none")
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError as error:
        raise ModFileError(NOT_VALID, f"{where} is not UTF-8: {error}")
    try:
        value = json.loads(text, object_pairs_hook=_no_twice, parse_float=_not_whole, parse_constant=_not_whole)
    except json.JSONDecodeError as error:
        raise ModFileError(NOT_VALID, f"{where} is not JSON: {error.msg} (line {error.lineno})")
    except ValueError as error:
        raise ModFileError(NOT_VALID, f"{where} is not JSON this type reads: {error}")
    depth = _depth(value)
    if depth > MOST_DEPTH:
        raise ModFileError(NOT_VALID, f"{where} nests {depth} deep, at most {MOST_DEPTH}")
    long = _long_text(value)
    if long:
        raise ModFileError(NOT_VALID, f"{where}: {long} is a string over {MOST_TEXT} characters")
    return value


def _keys(where, value, known):
    if not isinstance(value, dict):
        raise ModFileError(NOT_VALID, f"{where} is not an object")
    extra = sorted(set(value) - set(known))
    if extra:
        raise ModFileError(NOT_VALID, f"{where}: unknown key{'s' if len(extra) > 1 else ''} {', '.join(extra)} "
                                      f"(known: {', '.join(known)})")


def _text(where, section, key, required=True):
    if key not in section:
        if required:
            raise ModFileError(NOT_VALID, f"{where} has no \"{key}\"")
        return None
    if not isinstance(section[key], str):
        raise ModFileError(NOT_VALID, f"{where}: {key} is a string")
    return section[key]


def sections_of(value, where="the mod file"):
    """Every game section, each with what it extends laid under it, in the file's order: a list of dicts holding
    game, title_id (upper case), mod, recorded_on and the parts it has."""
    if not isinstance(value, dict):
        raise ModFileError(NOT_VALID, f"{where} is not a JSON object")
    if not isinstance(value.get("type"), str):
        raise ModFileError(NOT_VALID, f"{where} has no \"type\" string")
    if value["type"] != TYPE:
        raise ModFileError(TYPE_NOT_BUILT, f"{where} is of type \"{value['type']}\", not {TYPE}")
    _keys(where, value, TOP_KEYS)
    version = value.get("version")
    if not isinstance(version, int) or isinstance(version, bool):
        raise ModFileError(NOT_VALID, f"{where}: version is a whole number")
    if version not in VERSIONS:
        raise ModFileError(TYPE_NOT_BUILT, f"{where}: version {version} of {TYPE} is not one this tool reads ({', '.join(map(str, VERSIONS))})")
    games = value.get("games")
    if not isinstance(games, list) or not 1 <= len(games) <= MOST_GAMES:
        raise ModFileError(NOT_VALID, f"{where}: games is a list of 1 to {MOST_GAMES} game sections")
    by_title = {}
    for i, section in enumerate(games):
        at = f"{where}: games[{i}]"
        _keys(at, section, SECTION_KEYS)
        _text(at, section, "title_id")
        for key in ("game", "mod", "recorded_on"):
            _text(at, section, key, required=False)
        if not HEX16.match(section["title_id"]):
            raise ModFileError(NOT_VALID, f"{at}: title_id \"{section['title_id']}\" is not 16 hexadecimal digits")
        title = section["title_id"].upper()
        if title in by_title:
            raise ModFileError(NOT_VALID, f"{at}: title_id {title} is games[{by_title[title]}]'s too: one section a game")
        by_title[title] = i
        _text(at, section, "extends", required=False)
        for part in PARTS:
            if part in section and not isinstance(section[part], dict):
                raise ModFileError(NOT_VALID, f"{at}: {part} is an object")

    def resolved(i, chain):
        section = games[i]
        base = section.get("extends")
        if base is None:
            return dict(section)
        target = base.upper()
        if not HEX16.match(base) or target not in by_title:
            raise ModFileError(NOT_VALID, f"{where}: games[{i}] extends {base!r}, which is no other section's title_id")
        if target == section["title_id"].upper() or target in chain:
            raise ModFileError(NOT_VALID, f"{where}: games[{i}] extends a section that comes back to it")
        if len(chain) >= MOST_EXTENDS:
            raise ModFileError(NOT_VALID, f"{where}: games[{i}]: extends goes more than {MOST_EXTENDS} deep")
        under = resolved(by_title[target], chain + (section["title_id"].upper(),))
        mine = {k: v for k, v in section.items() if k != "extends"}
        return {**under, **mine}

    out = []
    for i in range(len(games)):
        section = resolved(i, ())
        section.pop("extends", None)
        section["title_id"] = section["title_id"].upper()
        for key in ("game", "mod", "recorded_on"):
            _text(f"{where}: games[{i}], with what it extends", section, key)
        if not any(part in section for part in PARTS):
            raise ModFileError(NOT_VALID, f"{where}: games[{i}] ({section['game']}) has no part: texture_recipe, archive_edit or both")
        out.append(section)
    return out


def read(path):
    """Every game section of the mod file at path (see sections_of)."""
    with open(path, "rb") as f:
        data = f.read()
    return sections_of(parse(data, path), path)


def section_for(sections, title_id=None, where="the mod file"):
    """The section of the game with this title id (program index cleared), or the one section when there is one and
    no title id is given."""
    if title_id is None:
        if len(sections) != 1:
            raise ModFileError(NOTHING_MATCHED, f"{where} is for {len(sections)} games: say which with --game <title id> "
                                                f"({', '.join(s['title_id'] for s in sections)})")
        return sections[0]
    title = title_id.upper()
    if not HEX16.match(title):
        raise ModFileError(NOTHING_MATCHED, f"{title_id} is not a title id (16 hexadecimal digits)")
    title = title[:13] + f"{int(title[13:], 16) & ~0xF:03X}"
    for section in sections:
        if section["title_id"] == title:
            return section
    raise ModFileError(NOTHING_MATCHED, f"{where} has no section for {title_id} "
                                        f"(it has {', '.join(s['title_id'] for s in sections)})")


def texture_recipe(section):
    """A section's texture part as one texture recipe (game, title_id, mod, recorded_on, textures, entries), the shape
    make_mod builds from; None when the section has no texture part."""
    part = section.get("texture_recipe")
    if part is None:
        return None
    head = {k: section[k] for k in ("game", "title_id", "mod", "recorded_on")}
    return {**head, **part}


# --- the repository's hand format ------------------------------------------------------------------------------

def _line(value):
    """One value on one line, as the repository's files write it: spaces after colons and commas, inside braces."""
    if isinstance(value, dict):
        if not value:
            return "{}"
        return "{ " + ", ".join(f"{json.dumps(k, ensure_ascii=False)}: {_line(v)}" for k, v in value.items()) + " }"
    if isinstance(value, list):
        return "[" + ", ".join(_line(v) for v in value) + "]"
    return json.dumps(value, ensure_ascii=False)


def _block(items, indent, opening, closing, named):
    pad = " " * indent
    if not items:
        return opening + closing
    lines = [f"{pad}  {json.dumps(k, ensure_ascii=False)}: {_line(v)}" if named else f"{pad}  {_line(v)}" for k, v in items]
    return opening + "\n" + ",\n".join(lines) + "\n" + pad + closing


def dump(mod):
    """A mod file's text in the repository's hand format: each texture, entry, file and edit on a line of its own, so a
    change shows as the lines it touches. LF line ends, a newline at the end."""
    out = ["{", f"  \"type\": {json.dumps(mod['type'])},", f"  \"version\": {mod['version']},", "  \"games\": ["]
    sections = []
    for section in mod["games"]:
        lines = ["    {"]
        fields = []
        for key in ("game", "title_id", "mod", "recorded_on", "extends"):
            if key in section:
                fields.append(f"      {json.dumps(key)}: {json.dumps(section[key], ensure_ascii=False)}")
        if "texture_recipe" in section:
            part = section["texture_recipe"]
            fields.append("      \"texture_recipe\": {\n"
                          "        \"textures\": " + _block(list(part["textures"].items()), 8, "{", "}", True) + ",\n"
                          "        \"entries\": " + _block([(None, e) for e in part["entries"]], 8, "[", "]", False) + "\n"
                          "      }")
        if "archive_edit" in section:
            part = section["archive_edit"]
            fields.append("      \"archive_edit\": {\n"
                          "        \"files\": " + _block(list(part["files"].items()), 8, "{", "}", True) + ",\n"
                          "        \"edits\": " + _block([(None, e) for e in part["edits"]], 8, "[", "]", False) + "\n"
                          "      }")
        lines.append(",\n".join(fields))
        lines.append("    }")
        sections.append("\n".join(lines))
    out.append(",\n".join(sections))
    out += ["  ]", "}"]
    return "\n".join(out) + "\n"

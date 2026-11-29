"""The repository's one check (spec/README.md, "Checking, before a merge"), and the
list of mods made from what it finds ("The list of mods"). Run through tools/check (its __main__.py); the tests in
tools/check/tests call these functions directly.

Every rule the spec says fails, fails here; every rule it says warns, warns. Nothing is fetched and nothing is run
but each type's own check named in spec/known.json, with this Python.
"""
import datetime
import gzip
import hashlib
import json
import os
import re
import struct
import subprocess
import sys
import zlib

KB = 1024
MB = 1024 * 1024

MOD_ID = re.compile(r"^[a-z][a-z0-9-]{2,63}$")
SPECS_READ = {1}
LIST_VERSION = 1
THUMBNAIL_NAMES = ("thumbnail.png", "thumbnail.jpg")
THUMBNAIL_SIZE = (640, 360)
THUMBNAIL_MOST = 300 * KB
FILE_MOST = 1 * MB
MOD_MOST = 4 * MB
LIST_MOST_COMPRESSED = 2 * MB
LIST_MOST_READ = 16 * MB
TYPE_CHECK_SECONDS = 600
MOD_FILE_STEM = "mod."
EXTENSION = re.compile(r"^[a-z0-9]{1,10}$")

# PNG chunks a thumbnail may hold: the picture and how its colours are meant. Anything else is metadata (text, EXIF,
# time), animation (acTL) or something a picture's reader need not read.
PNG_CHUNKS = {"IHDR", "IDAT", "IEND", "sRGB", "gAMA", "cHRM", "pHYs", "sBIT", "bKGD", "tRNS"}
PNG_METADATA = {"tEXt", "zTXt", "iTXt", "eXIf", "tIME"}


class Finding:
    def __init__(self, level, file, message, line=None):
        self.level, self.file, self.message, self.line = level, file, message, line

    def __str__(self):
        where = self.file + (f":{self.line}" if self.line else "")
        return f"{'FAIL' if self.level == 'fail' else 'WARN'} {where}: {self.message}"

    def __repr__(self):
        return f"Finding({self})"


class Report:
    def __init__(self):
        self.findings = []
        self.mods = {}  # full id -> what the list needs

    def fail(self, file, message, line=None):
        self.findings.append(Finding("fail", file, message, line))

    def warn(self, file, message, line=None):
        self.findings.append(Finding("warn", file, message, line))

    @property
    def failures(self):
        return [f for f in self.findings if f.level == "fail"]

    @property
    def warnings(self):
        return [f for f in self.findings if f.level == "warn"]


# --- reading ---------------------------------------------------------------------------------------------------

def rel(root, path):
    return os.path.relpath(path, root).replace(os.sep, "/")


def no_duplicates(pairs):
    seen = {}
    for key, value in pairs:
        if key in seen:
            raise ValueError(f"the key \"{key}\" is given twice")
        seen[key] = value
    return seen


def read_json(path):
    """(value, None, None) or (None, message, line). UTF-8 strictly, no byte order mark, no key given twice."""
    with open(path, "rb") as f:
        data = f.read()
    if data.startswith(b"\xef\xbb\xbf"):
        return None, "not UTF-8 JSON: it starts with a byte order mark", 1
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError as error:
        return None, f"not UTF-8: {error}", data[:error.start].count(b"\n") + 1
    try:
        return json.loads(text, object_pairs_hook=no_duplicates), None, None
    except json.JSONDecodeError as error:
        return None, f"not JSON: {error.msg}", error.lineno
    except ValueError as error:
        return None, f"not JSON: {error}", None


def line_of(path, key):
    """The first line naming a key, for a finding's place; None when not found."""
    try:
        with open(path, encoding="utf-8") as f:
            for number, text in enumerate(f, 1):
                if f"\"{key}\"" in text:
                    return number
    except (OSError, UnicodeDecodeError):
        pass
    return None


def is_binary(data):
    """By content, not extension: a NUL byte or invalid UTF-8 is binary."""
    if b"\x00" in data:
        return True
    try:
        data.decode("utf-8")
    except UnicodeDecodeError:
        return True
    return False


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def git_blob(data):
    return hashlib.sha1(b"blob %d\x00" % len(data) + data).hexdigest()


# --- a small JSON Schema reader, for the subset spec/mod.schema.json uses -----------------------------------------

def type_ok(kind, value):
    if kind == "object":
        return isinstance(value, dict)
    if kind == "array":
        return isinstance(value, list)
    if kind == "string":
        return isinstance(value, str)
    if kind == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if kind == "boolean":
        return isinstance(value, bool)
    raise ValueError(f"the schema uses a type this check does not read: {kind}")


SCHEMA_WORDS = {"$schema", "$id", "title", "description", "type", "const", "required", "properties",
                "additionalProperties", "minLength", "maxLength", "minItems", "maxItems", "minimum", "items"}


def validate(schema, value, where="mod.json"):
    """Every way value breaks schema, as (where, message, key)."""
    unknown = set(schema) - SCHEMA_WORDS
    if unknown:
        raise ValueError(f"the schema uses words this check does not read: {sorted(unknown)}")
    out = []
    key = where.rsplit(".", 1)[-1].split("[")[0]
    if "const" in schema and (value != schema["const"] or type(value) is not type(schema["const"])):
        return [(where, f"must be {json.dumps(schema['const'])}", key)]
    if "type" in schema and not type_ok(schema["type"], value):
        return [(where, f"must be {'an' if schema['type'][0] in 'aeiou' else 'a'} {schema['type']}", key)]
    if isinstance(value, str):
        if "minLength" in schema and len(value) < schema["minLength"]:
            out.append((where, f"must be at least {schema['minLength']} character{'s' if schema['minLength'] > 1 else ''}", key))
        if "maxLength" in schema and len(value) > schema["maxLength"]:
            out.append((where, f"is {len(value)} characters, at most {schema['maxLength']}", key))
    if isinstance(value, int) and not isinstance(value, bool) and "minimum" in schema and value < schema["minimum"]:
        out.append((where, f"must be {schema['minimum']} or more", key))
    if isinstance(value, list):
        if "minItems" in schema and len(value) < schema["minItems"]:
            out.append((where, f"must hold at least {schema['minItems']}", key))
        if "maxItems" in schema and len(value) > schema["maxItems"]:
            out.append((where, f"holds {len(value)}, at most {schema['maxItems']}", key))
        if "items" in schema:
            for i, item in enumerate(value):
                out += validate(schema["items"], item, f"{where}[{i}]")
    if isinstance(value, dict):
        props = schema.get("properties", {})
        for name in schema.get("required", []):
            if name not in value:
                out.append((where, f"has no \"{name}\", which is required", key))
        if schema.get("additionalProperties", True) is False:
            for name in sorted(set(value) - set(props)):
                out.append((f"{where}.{name}", "is not a key of the spec (a typo is never ignored)", name))
        for name, sub in props.items():
            if name in value:
                out += validate(sub, value[name], f"{where}.{name}")
    return out


# --- the thumbnail ---------------------------------------------------------------------------------------------

def png_problems(data):
    if not data.startswith(b"\x89PNG\r\n\x1a\n"):
        return ["is named .png but is not a PNG"]
    out, pos, first, ended = [], 8, True, False
    while pos < len(data):
        if ended:
            return out + ["holds bytes after its IEND chunk"]
        if pos + 12 > len(data):
            return out + ["ends inside a chunk"]
        length, kind = struct.unpack(">I4s", data[pos:pos + 8])
        body = data[pos + 8:pos + 8 + length]
        if len(body) != length or pos + 12 + length > len(data):
            return out + ["ends inside a chunk"]
        crc = struct.unpack(">I", data[pos + 8 + length:pos + 12 + length])[0]
        name = kind.decode("latin-1")
        if zlib.crc32(kind + body) & 0xFFFFFFFF != crc:
            out.append(f"chunk {name}'s CRC is wrong")
        if first:
            if name != "IHDR" or length != 13:
                return out + ["does not start with an IHDR chunk"]
            width, height, depth, colour, _, _, _ = struct.unpack(">IIBBBBB", body)
            if (width, height) != THUMBNAIL_SIZE:
                out.append(f"is {width} by {height} pixels, not {THUMBNAIL_SIZE[0]} by {THUMBNAIL_SIZE[1]}")
            if depth != 8:
                out.append(f"has {depth} bits a channel, not 8")
            if colour not in (2, 6):
                out.append("is not RGB or RGBA (a palette or grey PNG is refused)")
            first = False
        elif name == "acTL" or name in ("fcTL", "fdAT"):
            out.append("is animated (an acTL chunk): a thumbnail is one picture")
        elif name in PNG_METADATA:
            out.append(f"holds metadata (a {name} chunk): the maker's tool writes a clean file")
        elif name not in PNG_CHUNKS:
            out.append(f"holds a {name} chunk, which a thumbnail may not")
        if name == "IEND":
            ended = True
        pos += 12 + length
    if not ended:
        out.append("has no IEND chunk")
    return sorted(set(out), key=out.index)


def jpeg_problems(data):
    if not data.startswith(b"\xff\xd8"):
        return ["is named .jpg but is not a JPEG"]
    out, pos, frame = [], 2, None
    while True:
        if pos + 2 > len(data) or data[pos] != 0xFF:
            return out + ["is not a well-formed JPEG (a marker was expected)"]
        while pos < len(data) and data[pos] == 0xFF:
            pos += 1
        if pos >= len(data):
            return out + ["ends inside a marker"]
        marker = data[pos]
        pos += 1
        if marker == 0xD9:
            if pos != len(data):
                out.append("holds bytes after its end")
            break
        if 0xD0 <= marker <= 0xD7 or marker == 0x01:
            continue
        if pos + 2 > len(data):
            return out + ["ends inside a segment"]
        length = struct.unpack(">H", data[pos:pos + 2])[0]
        body = data[pos + 2:pos + length]
        if length < 2 or pos + length > len(data):
            return out + ["ends inside a segment"]
        if marker in (0xC0, 0xC2):
            precision, height, width, parts = struct.unpack(">BHHB", body[:6])
            frame = (width, height)
            if (width, height) != THUMBNAIL_SIZE:
                out.append(f"is {width} by {height} pixels, not {THUMBNAIL_SIZE[0]} by {THUMBNAIL_SIZE[1]}")
            if precision != 8:
                out.append(f"has {precision} bits a sample, not 8")
            if parts not in (1, 3):
                out.append(f"has {parts} colour components, not RGB (3) or greyscale (1)")
        elif 0xC1 <= marker <= 0xCF and marker not in (0xC4, 0xC8, 0xCC):
            out.append("is neither a baseline nor a progressive JPEG")
        elif marker == 0xE0:
            if body[:5] != b"JFIF\x00":
                out.append("holds an APP0 segment that is not JFIF")
            elif len(body) >= 14 and (body[12] or body[13]):
                out.append("holds a thumbnail picture inside its JFIF header")
        elif 0xE1 <= marker <= 0xEF:
            out.append(f"holds metadata (an APP{marker - 0xE0} segment: EXIF, XMP or the like): the maker's tool writes a clean file")
        elif marker == 0xFE:
            out.append("holds metadata (a comment segment)")
        pos += length
        if marker == 0xDA:
            # The scan's coded data, up to the next marker that is not a stuffed byte or a restart.
            while pos + 1 < len(data):
                if data[pos] == 0xFF and data[pos + 1] != 0x00 and not 0xD0 <= data[pos + 1] <= 0xD7:
                    break
                pos += 1
    if frame is None:
        out.append("has no frame header")
    return sorted(set(out), key=out.index)


def thumbnail_problems(name, data):
    """Every rule of "The thumbnail" this file breaks (its name is thumbnail.png or thumbnail.jpg)."""
    out = []
    if len(data) > THUMBNAIL_MOST:
        out.append(f"is {len(data)} bytes, at most {THUMBNAIL_MOST} (300 KB)")
    out += png_problems(data) if name.endswith(".png") else jpeg_problems(data)
    return out


# --- the repository ----------------------------------------------------------------------------------------------

def git(root, *args, check=True):
    done = subprocess.run(["git", "-C", root, *args], capture_output=True)
    if check and done.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)}: {done.stderr.decode('utf-8', 'replace').strip()}")
    return done


def is_git(root):
    return os.path.isdir(os.path.join(root, ".git")) or os.path.isfile(os.path.join(root, ".git"))


def repository_files(root):
    """Every file the repository holds or would: git's tracked and not-ignored files, or every file outside .git."""
    if is_git(root):
        done = git(root, "ls-files", "-z", "--cached", "--others", "--exclude-standard")
        names = sorted({n for n in done.stdout.decode("utf-8").split("\x00") if n})
        return [n for n in names if os.path.isfile(os.path.join(root, n))]
    out = []
    for folder, dirs, files in os.walk(root):
        dirs[:] = sorted(d for d in dirs if d != ".git")
        out += [rel(root, os.path.join(folder, f)) for f in files]
    return sorted(out)


def load_known(root, report):
    path = os.path.join(root, "spec", "known.json")
    known, error, line = read_json(path)
    if error:
        report.fail("spec/known.json", error, line)
        return None
    return known


def load_schema(root, report):
    path = os.path.join(root, "spec", "mod.schema.json")
    schema, error, line = read_json(path)
    if error:
        report.fail("spec/mod.schema.json", error, line)
        return None
    return schema


class Base:
    """What main holds, for the revision rule and the never-reused rule (the pull request check's --base)."""

    def __init__(self, root, ref):
        self.root, self.ref = root, ref
        self.files = {}  # path -> blob
        done = git(root, "ls-tree", "-r", "-z", ref, "--", "mods")
        for item in done.stdout.decode("utf-8").split("\x00"):
            if item:
                meta, path = item.split("\t", 1)
                self.files[path] = meta.split()[2]
        done = git(root, "log", ref, "--format=", "--name-only", "--", "mods")
        self.ever = {"/".join(p.split("/")[:3]) for p in done.stdout.decode("utf-8").split("\n") if p.count("/") >= 3}

    def mod_files(self, mod):
        prefix = mod + "/"
        return {p[len(prefix):]: b for p, b in self.files.items() if p.startswith(prefix)}

    def revision(self, mod):
        done = git(self.root, "show", f"{self.ref}:{mod}/mod.json", check=False)
        if done.returncode != 0:
            return None
        try:
            value = json.loads(done.stdout.decode("utf-8")).get("revision")
        except (ValueError, AttributeError):
            return None
        return value if isinstance(value, int) and not isinstance(value, bool) else None


def run_type_check(root, kind, path, games):
    """A type's own check (spec/known.json's "check"), run with this Python on the mod file: its JSON answer, or a
    message."""
    script = os.path.join(root, *kind["check"].split("/"))
    if not os.path.isfile(script):
        return None, f"the type's check {kind['check']} is not in the repository"
    args = [sys.executable, "-I", script, path]
    for game in games:
        args += ["--game", game]
    try:
        done = subprocess.run(args, capture_output=True, timeout=TYPE_CHECK_SECONDS)
    except subprocess.TimeoutExpired:
        return None, f"the type's check {kind['check']} took longer than {TYPE_CHECK_SECONDS} s"
    if done.returncode != 0:
        tail = done.stderr.decode("utf-8", "replace").strip().splitlines()[-3:]
        return None, f"the type's check {kind['check']} could not run: " + " / ".join(tail)
    try:
        answer = json.loads(done.stdout.decode("utf-8"))
        assert isinstance(answer.get("failures"), list) and isinstance(answer.get("games"), dict)
        return answer, None
    except (ValueError, AssertionError, AttributeError):
        return None, f"the type's check {kind['check']} gave no answer this check reads"


def check_mod(root, mod, known, schema, report, base=None):
    """Every rule for one mod's folder (mods/<system id>/<mod id>)."""
    folder = os.path.join(root, *mod.split("/"))
    _, system, mod_id = mod.split("/")
    names = sorted(os.listdir(folder))
    entry = {"id": f"{system}/{mod_id}", "system": system, "folder": mod, "ok": True}
    report.mods[entry["id"]] = entry
    before = len(report.failures)

    for name in names:
        if os.path.isdir(os.path.join(folder, name)):
            report.fail(f"{mod}/{name}", "a mod's folder holds files only, no folders")

    thumbs = [n for n in THUMBNAIL_NAMES if n in names]
    if not thumbs:
        pass  # judged at the end: a mod hidden in the launcher (nothing buildable) may wait for its thumbnail
    elif len(thumbs) > 1:
        report.fail(mod, "has both thumbnail.png and thumbnail.jpg: exactly one")
    else:
        with open(os.path.join(folder, thumbs[0]), "rb") as f:
            for problem in thumbnail_problems(thumbs[0], f.read()):
                report.fail(f"{mod}/{thumbs[0]}", problem)
    entry["thumbnail"] = thumbs[0] if len(thumbs) == 1 else None
    if "README.md" not in names:
        report.warn(mod, "has no README.md")

    path = os.path.join(folder, "mod.json")
    if "mod.json" not in names:
        report.fail(mod, "has no mod.json")
        entry["ok"] = False
        return
    data, error, line = read_json(path)
    if error:
        report.fail(f"{mod}/mod.json", error, line)
        entry["ok"] = False
        return
    for where, message, key in validate(schema, data):
        report.fail(f"{mod}/mod.json", f"{where} {message}", line_of(path, key))
    if not isinstance(data, dict):
        entry["ok"] = False
        return
    entry["data"] = data

    games = data.get("games") if isinstance(data.get("games"), list) else []
    pattern = re.compile(known["systems"].get(system, {}).get("game_id", "^$"))
    seen = set()
    for i, game in enumerate(games):
        if not isinstance(game, dict) or not isinstance(game.get("id"), str):
            continue
        if not pattern.match(game["id"]):
            report.fail(f"{mod}/mod.json", f"games[{i}].id \"{game['id']}\" is not a {system} game id "
                        f"({pattern.pattern})", line_of(path, "id"))
        if game["id"] in seen:
            report.fail(f"{mod}/mod.json", f"games[{i}].id \"{game['id']}\" is given twice", line_of(path, "id"))
        seen.add(game["id"])
        if isinstance(game.get("versions"), list) and not game["versions"]:
            report.warn(f"{mod}/mod.json", f"games[{i}] ({game.get('name')}): no versions checked")

    # The types: each in known.json at a version it lists, none twice, all naming one extension for the mod file.
    listed = data.get("types") if isinstance(data.get("types"), list) else []
    kinds_known, extensions, checks, seen_types = set(), [], [], set()
    types_ok = bool(listed)
    for i, item in enumerate(listed):
        if not isinstance(item, dict) or not isinstance(item.get("id"), str):
            types_ok = False
            continue
        if item["id"] in seen_types:
            report.fail(f"{mod}/mod.json", f"types[{i}].id \"{item['id']}\" is listed twice", line_of(path, "types"))
            types_ok = False
            continue
        seen_types.add(item["id"])
        kind = known["types"].get(item["id"])
        if kind is None:
            report.fail(f"{mod}/mod.json", f"types[{i}].id \"{item['id']}\" is not in spec/known.json", line_of(path, "types"))
            types_ok = False
            continue
        if item.get("version") not in kind["versions"]:
            report.fail(f"{mod}/mod.json", f"types[{i}].version {item.get('version')} is not one spec/known.json lists "
                        f"for {item['id']} ({kind['versions']})", line_of(path, "version"))
            types_ok = False
            continue
        if not isinstance(kind.get("extension"), str) or not EXTENSION.match(kind["extension"]) or kind["extension"] == "json":
            report.fail("spec/known.json", f"{item['id']}'s extension {kind.get('extension')!r} is not 1 to 10 lowercase "
                        "letters and digits other than json")
            types_ok = False
            continue
        kinds_known |= set(kind["kinds"])
        if kind["extension"] not in extensions:
            extensions.append(kind["extension"])
        if kind["check"] not in [c["check"] for c in checks]:
            checks.append(kind)
    if len(extensions) > 1:
        report.fail(f"{mod}/mod.json", f"its types name different extensions for the mod file ({', '.join(extensions)}): "
                    "every type a mod lists names the same one", line_of(path, "types"))
        types_ok = False
    entry["file"] = None
    if types_ok:
        for kind_id in data.get("kinds", []) if isinstance(data.get("kinds"), list) else []:
            if kind_id not in kinds_known:
                report.fail(f"{mod}/mod.json", f"kind \"{kind_id}\" is not among its types' kinds "
                            f"({', '.join(sorted(kinds_known))})", line_of(path, "kinds"))
        file_name = MOD_FILE_STEM + extensions[0]
        for name in names:
            if name in ("mod.json", "README.md", file_name) or name in THUMBNAIL_NAMES or os.path.isdir(os.path.join(folder, name)):
                continue
            report.fail(f"{mod}/{name}", f"is not a file this mod may hold: mod.json, {file_name} (the mod file its types "
                        "name), its thumbnail and README.md, nothing else")
        if file_name not in names:
            report.fail(mod, f"has no mod file: {file_name}, the one file its types ({', '.join(t['id'] for t in listed if isinstance(t, dict))}) build from")
        else:
            entry["file"] = file_name
            ids = [g["id"] for g in games if isinstance(g, dict) and isinstance(g.get("id"), str)]
            for number, kind in enumerate(checks):
                answer, problem = run_type_check(root, kind, os.path.join(folder, file_name), ids)
                if problem:
                    report.fail(f"{mod}/{file_name}", problem)
                    continue
                for item in answer["failures"]:
                    report.fail(f"{mod}/{item.get('file', '.')}".rstrip("/."), f"the type's check: {item.get('message')}")
                for item in answer.get("warnings", []):
                    report.warn(f"{mod}/{item.get('file', '.')}".rstrip("/."), f"the type's check: {item.get('message')}")
                if number:
                    continue  # whether it can be built: the first type's answer, the one a launcher prefers
                entry["buildable"] = {}
                for i, game in enumerate(games):
                    if not isinstance(game, dict):
                        continue
                    state = answer["games"].get(str(game.get("id")).upper())
                    if not state:
                        continue
                    entry["buildable"][game["id"]] = state["buildable"]
                    left = state.get("groups_without_source", [])
                    if state["buildable"] == "none":
                        report.warn(f"{mod}/mod.json", f"games[{i}] ({game.get('name')}): no group of the mod file can be built "
                                    "from the game file (each has a texture with no source), so it is hidden in the "
                                    "launcher until sources are added")
                    elif state["buildable"] == "part":
                        report.warn(f"{mod}/mod.json", f"games[{i}] ({game.get('name')}): built in part; these groups have no "
                                    f"source in the game file: {', '.join(left)}")

    if not thumbs:
        buildable = entry.get("buildable") or {}
        if buildable and all(state == "none" for state in buildable.values()):
            report.warn(mod, "has no thumbnail; allowed only while the mod is hidden in the launcher (nothing buildable "
                        "from the game file): add exactly one thumbnail.png or thumbnail.jpg before it can be built")
        else:
            report.fail(mod, "has no thumbnail: exactly one of thumbnail.png or thumbnail.jpg")

    if base is not None:
        check_against_base(root, mod, folder, names, data, base, report)

    if len(report.failures) > before:
        entry["ok"] = False


def check_against_base(root, mod, folder, names, data, base, report):
    was = base.mod_files(mod)
    if not was:
        if mod in base.ever:
            report.fail(mod, f"the mod id {mod.split('/', 1)[1]} was used before on main for another mod: ids are never reused")
        return
    revision = data.get("revision")
    old = base.revision(mod)
    if not isinstance(revision, int) or isinstance(revision, bool) or old is None:
        return
    path = os.path.join(folder, "mod.json")
    if revision < old:
        report.fail(f"{mod}/mod.json", f"revision {revision} is lower than main's {old}", line_of(path, "revision"))
        return
    now = {}
    for name in names:
        full = os.path.join(folder, name)
        if os.path.isfile(full):
            with open(full, "rb") as f:
                now[name] = git_blob(f.read())
    changed = sorted(n for n in set(now) | set(was) if n != "README.md" and now.get(n) != was.get(n))
    if changed and revision <= old:
        report.fail(f"{mod}/mod.json", f"revision {revision} is not raised, though {', '.join(changed)} changed "
                    f"(main has {old})", line_of(path, "revision"))


def check_tree(root, report, base=None, only=None):
    """The whole repository, or with only, the named mods' folders (mods/<system>/<mod>)."""
    known = load_known(root, report)
    schema = load_schema(root, report)
    if known is None or schema is None:
        return
    mods_root = os.path.join(root, "mods")
    mods = []
    if not os.path.isdir(mods_root):
        report.fail("mods", "there is no mods folder")
    else:
        for system in sorted(os.listdir(mods_root)):
            sys_path = os.path.join(mods_root, system)
            if not os.path.isdir(sys_path):
                report.fail(f"mods/{system}", "only system folders go in mods/: a mod is at mods/<system id>/<mod id>/")
                continue
            if system not in known["systems"]:
                report.fail(f"mods/{system}", f"\"{system}\" is not a system id in spec/known.json")
                continue
            for mod_id in sorted(os.listdir(sys_path)):
                path = os.path.join(sys_path, mod_id)
                if not os.path.isdir(path):
                    report.fail(f"mods/{system}/{mod_id}", "only mod folders go in a system's folder: mods/<system id>/<mod id>/")
                    continue
                if not MOD_ID.match(mod_id):
                    report.fail(f"mods/{system}/{mod_id}", f"the mod id \"{mod_id}\" does not match {MOD_ID.pattern}")
                    continue
                mods.append(f"mods/{system}/{mod_id}")
    if only is not None:
        missing = [m for m in only if m not in mods]
        for m in missing:
            report.fail(m, "is not a mod's folder at mods/<system id>/<mod id>/ with a known system and a good id")
        mods = [m for m in mods if m in only]
    for mod in mods:
        check_mod(root, mod, known, schema, report, base)
    check_files(root, report, [m + "/" for m in only] if only is not None else None)


def check_files(root, report, prefixes=None):
    """Sizes everywhere, binary files anywhere but the thumbnails and the mod files (a type's check reads its own
    file, and keeps game data out of it), and each mod's folder in all."""
    thumbnail = re.compile(r"^mods/[^/]+/[^/]+/(thumbnail\.(png|jpg)|mod\.(?!json$)[a-z0-9]{1,10})$")
    per_mod = {}
    for name in repository_files(root):
        if prefixes is not None and not any(name.startswith(p) for p in prefixes):
            continue
        with open(os.path.join(root, name), "rb") as f:
            data = f.read()
        if len(data) > FILE_MOST:
            report.fail(name, f"is {len(data)} bytes, over the 1 MB a file may be")
        if not thumbnail.match(name) and is_binary(data):
            report.fail(name, "is not a text file (a NUL byte or invalid UTF-8): the only files here that may be are the mods' "
                        "thumbnails and mod files")
        parts = name.split("/")
        if len(parts) >= 4 and parts[0] == "mods":
            key = "/".join(parts[:3])
            per_mod[key] = per_mod.get(key, 0) + len(data)
    for mod, total in sorted(per_mod.items()):
        if total > MOD_MOST:
            report.fail(mod, f"holds {total} bytes in all, over the 4 MB a mod may")


# --- the list of mods ------------------------------------------------------------------------------------------

def file_entry(root, path):
    with open(os.path.join(root, *path.split("/")), "rb") as f:
        data = f.read()
    return {"path": path, "size": len(data), "sha256": sha256(data)}


def make_list(root, report, commit, made=None):
    """The list of mods as its JSON object, from a report with no failures."""
    mods = []
    for full_id in sorted(report.mods):
        entry = report.mods[full_id]
        data = entry["data"]
        item = {"id": full_id, "system": entry["system"], "spec": data["spec"], "name": data["name"],
                "description": data["description"]}
        item["games"] = [{"id": g["id"], "name": g["name"], "versions": g["versions"],
                          "buildable": entry.get("buildable", {}).get(g["id"], "none")} for g in data["games"]]
        item["types"] = data["types"]
        item["kinds"] = data["kinds"]
        item["revision"] = data["revision"]
        item["affects_play"] = data.get("affects_play", True)
        if "authors" in data:
            item["authors"] = data["authors"]
        item["file"] = file_entry(root, f"{entry['folder']}/{entry['file']}")
        item["thumbnail"] = file_entry(root, f"{entry['folder']}/{entry['thumbnail']}") if entry["thumbnail"] else None
        if os.path.isfile(os.path.join(root, *entry["folder"].split("/"), "README.md")):
            item["readme"] = file_entry(root, f"{entry['folder']}/README.md")
        prefix = entry["folder"]
        item["warnings"] = [(f.file[len(prefix) + 1:] + ": " if f.file.startswith(prefix + "/") else "") + f.message
                            for f in report.warnings if f.file == prefix or f.file.startswith(prefix + "/")]
        mods.append(item)
    made = made or datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    return {"list": LIST_VERSION, "commit": commit, "made": made, "mods": mods}


def encode_list(listing):
    raw = (json.dumps(listing, ensure_ascii=False, indent=1) + "\n").encode("utf-8")
    return raw, gzip.compress(raw, compresslevel=9, mtime=0)


def check_list_limits(report, raw, packed):
    if len(packed) > LIST_MOST_COMPRESSED:
        report.fail("mods-list.json.gz", f"the list would be {len(packed)} bytes compressed, over its 2 MB read limit")
    if len(raw) > LIST_MOST_READ:
        report.fail("mods-list.json.gz", f"the list would be {len(raw)} bytes as read, over its 16 MB read limit")

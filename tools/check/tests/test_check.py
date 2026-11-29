"""Tests for tools/check, on small repositories made in a temporary folder. No game data: every picture is made here
from a few bytes of one colour, every mod file is made up.

    py -3.12 -I -m unittest discover -s tools/check/tests -t tools/check/tests
"""
import gzip
import json
import os
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
CHECK = os.path.dirname(HERE)
REPO = os.path.dirname(os.path.dirname(CHECK))
sys.path.insert(0, CHECK)

import checker  # noqa: E402

# --- pictures made from nothing ----------------------------------------------------------------------------------


def chunk(kind, body):
    return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body) & 0xFFFFFFFF)


def png(width=640, height=360, colour=2, depth=8, extra=()):
    """A flat grey PNG; extra chunks (kind, body) go after IHDR."""
    per = {2: 3, 6: 4, 3: 1, 0: 1}[colour]
    rows = b"".join(b"\x00" + b"\x80" * (width * per) for _ in range(height))
    out = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, depth, colour, 0, 0, 0))
    for kind, body in extra:
        out += chunk(kind, body)
    return out + chunk(b"IDAT", zlib.compress(rows, 9)) + chunk(b"IEND", b"")


def segment(marker, body):
    return bytes([0xFF, marker]) + struct.pack(">H", len(body) + 2) + body


def jpeg(width=640, height=360, sof=0xC0, extra=(), jfif=True):
    """A JPEG's structure (the check reads markers, not pixels): SOI, JFIF, a frame, a scan, EOI."""
    out = b"\xff\xd8"
    if jfif:
        out += segment(0xE0, b"JFIF\x00\x01\x01\x00\x00\x01\x00\x01\x00\x00")
    for marker, body in extra:
        out += segment(marker, body)
    out += segment(0xDB, b"\x00" + b"\x01" * 64)
    out += segment(sof, struct.pack(">BHHB", 8, height, width, 3) + b"\x01\x11\x00\x02\x11\x00\x03\x11\x00")
    out += segment(0xDA, b"\x03\x01\x00\x02\x00\x03\x00\x00\x3f\x00")
    return out + b"\x12\x34\xff\x00\x56" + b"\xff\xd9"


# --- a repository made from nothing ------------------------------------------------------------------------------

FAKE_CHECK = '''
import json, os, sys
path = sys.argv[1]
games = [sys.argv[i + 1] for i, a in enumerate(sys.argv) if a == "--game"]
out = {"failures": [], "warnings": [], "games": {}}
data = json.load(open(path, encoding="utf-8"))
if data.get("bad"):
    out["failures"].append({"file": os.path.basename(path), "message": "a bad mod file"})
out["games"][data["game"]] = {"buildable": data.get("buildable", "whole"), "groups_without_source": data.get("left", [])}
print(json.dumps(out))
'''

KNOWN = {
    "known": 1,
    "systems": {"switch": {"name": "Nintendo Switch", "game_id": "^[0-9A-F]{16}$"}},
    "core_families": {"testcore": {"name": "Test core", "types": ["testcore.mod", "testcore.alt"]},
                      "othercore": {"name": "Other core", "types": ["othercore.mod"]}},
    "types": {
        "testcore.mod": {"core_family": "testcore", "versions": [1], "kinds": {"textures": {"affects_play": False}},
                         "extension": "rcp", "check": "tools/fake_check.py", "specification": "x"},
        "testcore.alt": {"core_family": "testcore", "versions": [1], "kinds": {"files": {"affects_play": True}},
                         "extension": "rcp", "check": "tools/fake_check.py", "specification": "x"},
        "othercore.mod": {"core_family": "othercore", "versions": [1], "kinds": {"textures": {"affects_play": False}},
                          "extension": "zip", "check": "tools/fake_check.py", "specification": "x"},
    },
}

GAME = "0100000000ABC000"


def mod_json(**changes):
    data = {"spec": 1, "name": "Test prompts", "description": "Made-up words for a test.",
            "games": [{"id": GAME, "name": "A test game", "versions": ["1.0.0"]}],
            "types": [{"id": "testcore.mod", "version": 1}], "kinds": ["textures"], "revision": 1,
            "affects_play": False, "authors": ["Tester"]}
    data.update(changes)
    return data


class Repo:
    def __init__(self, folder):
        self.root = folder
        os.makedirs(os.path.join(folder, "spec"))
        os.makedirs(os.path.join(folder, "tools"))
        shutil.copy(os.path.join(REPO, "spec", "mod.schema.json"), os.path.join(folder, "spec", "mod.schema.json"))
        self.write("spec/known.json", json.dumps(KNOWN, indent=1))
        self.write("tools/fake_check.py", FAKE_CHECK)

    def write(self, path, content):
        full = os.path.join(self.root, *path.split("/"))
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, "wb") as f:
            f.write(content if isinstance(content, bytes) else content.encode("utf-8"))

    def remove(self, path):
        os.remove(os.path.join(self.root, *path.split("/")))

    def add_mod(self, mod="mods/switch/test-prompts", data=None, thumbnail=("thumbnail.jpg", None), readme=True,
                mod_file=None):
        self.write(f"{mod}/mod.json", data if isinstance(data, (str, bytes)) else json.dumps(data or mod_json(), indent=2))
        if thumbnail:
            name, content = thumbnail
            self.write(f"{mod}/{name}", content if content is not None else (jpeg() if name.endswith(".jpg") else png()))
        if readme:
            self.write(f"{mod}/README.md", "# Test prompts\n")
        self.write(f"{mod}/mod.rcp", json.dumps(mod_file or {"game": GAME}))

    def check(self, base=None, only=None):
        report = checker.Report()
        checker.check_tree(self.root, report, base=checker.Base(self.root, base) if base else None, only=only)
        return report

    def git(self, *args):
        subprocess.run(["git", "-C", self.root, "-c", "user.name=Test", "-c", "user.email=test@example.invalid",
                        "-c", "commit.gpgsign=false", *args], check=True, capture_output=True)


def messages(report, level="fail"):
    return [str(f) for f in report.findings if f.level == level]


class CheckTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="check-test-")
        self.repo = Repo(self.tmp)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def assertFails(self, report, *parts):
        text = "\n".join(messages(report))
        for part in parts:
            self.assertIn(part, text)

    # good

    def test_a_good_mod_passes(self):
        self.repo.add_mod()
        report = self.repo.check()
        self.assertEqual(messages(report), [])
        self.assertEqual(messages(report, "warn"), [])

    def test_a_good_png_thumbnail_passes(self):
        self.repo.add_mod(thumbnail=("thumbnail.png", None))
        self.assertEqual(messages(self.repo.check()), [])

    def test_a_progressive_jpeg_passes(self):
        self.repo.add_mod(thumbnail=("thumbnail.jpg", jpeg(sof=0xC2)))
        self.assertEqual(messages(self.repo.check()), [])

    def test_the_list(self):
        self.repo.add_mod("mods/switch/second-mod")
        self.repo.add_mod("mods/switch/first-mod", data=mod_json(authors=["A"]))
        report = self.repo.check()
        listing = checker.make_list(self.tmp, report, "a" * 40, made="2026-11-28T00:00:00Z")
        self.assertEqual(listing["list"], 1)
        self.assertEqual(listing["commit"], "a" * 40)
        self.assertEqual([m["id"] for m in listing["mods"]], ["switch/first-mod", "switch/second-mod"])
        mod = listing["mods"][1]
        self.assertEqual(mod["system"], "switch")
        self.assertEqual(mod["types"], [{"id": "testcore.mod", "version": 1}])
        self.assertNotIn("core_family", mod)
        self.assertNotIn("format", mod)
        self.assertEqual(mod["games"][0]["buildable"], "whole")
        self.assertEqual(mod["thumbnail"]["path"], "mods/switch/second-mod/thumbnail.jpg")
        self.assertEqual(mod["thumbnail"]["size"], len(jpeg()))
        self.assertEqual(mod["thumbnail"]["sha256"], checker.sha256(jpeg()))
        self.assertEqual(mod["readme"]["path"], "mods/switch/second-mod/README.md")
        self.assertEqual(mod["file"]["path"], "mods/switch/second-mod/mod.rcp")
        self.assertEqual(mod["file"]["size"], len(json.dumps({"game": GAME})))
        self.assertNotIn("files", mod)
        self.assertEqual(mod["warnings"], [])
        raw, packed = checker.encode_list(listing)
        self.assertEqual(gzip.decompress(packed), raw)
        self.assertEqual(checker.encode_list(listing)[1], packed, "the same list compresses to the same bytes")

    def test_affects_play_absent_counts_as_true_in_the_list(self):
        data = mod_json()
        del data["affects_play"]
        self.repo.add_mod(data=data)
        report = self.repo.check()
        self.assertTrue(checker.make_list(self.tmp, report, "b" * 40)["mods"][0]["affects_play"])

    def test_the_command_writes_the_list_only_when_nothing_fails(self):
        self.repo.add_mod()
        out = os.path.join(self.tmp, "out.json.gz")
        main = load_main()
        self.assertEqual(main(["--root", self.tmp, "--list", out, "--commit", "c" * 40]), 0)
        with gzip.open(out) as f:
            self.assertEqual(json.load(f)["mods"][0]["id"], "switch/test-prompts")
        os.remove(out)
        self.repo.remove("mods/switch/test-prompts/thumbnail.jpg")
        self.assertEqual(main(["--root", self.tmp, "--list", out, "--commit", "c" * 40]), 1)
        self.assertFalse(os.path.exists(out))

    def test_list_limits(self):
        report = checker.Report()
        old = checker.LIST_MOST_COMPRESSED, checker.LIST_MOST_READ
        try:
            checker.LIST_MOST_COMPRESSED, checker.LIST_MOST_READ = 10, 20
            checker.check_list_limits(report, b"x" * 30, b"y" * 11)
        finally:
            checker.LIST_MOST_COMPRESSED, checker.LIST_MOST_READ = old
        self.assertFails(report, "over its 2 MB read limit", "over its 16 MB read limit")

    # layout

    def test_unknown_system(self):
        self.repo.add_mod("mods/wii/test-prompts")
        self.assertFails(self.repo.check(), "\"wii\" is not a system id")

    def test_bad_mod_ids(self):
        for bad in ("Test", "1mod", "ab", "a_b", "x" * 65):
            with self.subTest(bad=bad):
                shutil.rmtree(os.path.join(self.tmp, "mods"), ignore_errors=True)
                self.repo.add_mod(f"mods/switch/{bad}")
                self.assertFails(self.repo.check(), "does not match")

    def test_a_file_outside_a_mod_folder(self):
        self.repo.add_mod()
        self.repo.write("mods/switch/notes.md", "x")
        self.repo.write("mods/stray.txt", "x")
        self.assertFails(self.repo.check(), "mods/switch/notes.md: only mod folders", "mods/stray.txt: only system folders")

    def test_a_folder_inside_a_mod(self):
        self.repo.add_mod()
        self.repo.write("mods/switch/test-prompts/sub/mod.rcp", "{}")
        self.assertFails(self.repo.check(), "holds files only, no folders")

    # mod.json

    def test_no_mod_json(self):
        self.repo.add_mod()
        self.repo.remove("mods/switch/test-prompts/mod.json")
        self.assertFails(self.repo.check(), "has no mod.json")

    def test_not_json_names_the_line(self):
        self.repo.add_mod(data='{\n  "spec": 1,\n  "name": oops\n}')
        report = self.repo.check()
        self.assertFails(report, "mod.json:3: not JSON")

    def test_not_utf8_and_bom(self):
        self.repo.add_mod(data=b'{"name": "\xff"}')
        self.assertFails(self.repo.check(), "not UTF-8")
        self.repo.add_mod(data=b"\xef\xbb\xbf" + json.dumps(mod_json()).encode())
        self.assertFails(self.repo.check(), "byte order mark")

    def test_a_key_given_twice(self):
        text = json.dumps(mod_json(), indent=2).replace('"spec": 1,', '"spec": 1,\n  "spec": 1,')
        self.repo.add_mod(data=text)
        self.assertFails(self.repo.check(), "given twice")

    def test_an_unknown_key_fails(self):
        self.repo.add_mod(data=mod_json(colour="red"))
        self.assertFails(self.repo.check(), "mod.json.colour is not a key of the spec")
        self.repo.add_mod(data=mod_json(games=[{"id": GAME, "name": "x", "versions": [], "year": 1}]))
        self.assertFails(self.repo.check(), "games[0].year is not a key")

    def test_a_missing_required_field(self):
        for key in ("spec", "name", "description", "games", "types", "kinds", "revision"):
            with self.subTest(key=key):
                data = mod_json()
                del data[key]
                self.repo.add_mod(data=data)
                self.assertFails(self.repo.check(), f"has no \"{key}\"")

    def test_wrong_types_and_bounds(self):
        cases = [
            (mod_json(spec=2), "spec must be 1"),
            (mod_json(spec=True), "spec must be 1"),
            (mod_json(name=""), "name must be at least 1"),
            (mod_json(name="x" * 61), "61 characters, at most 60"),
            (mod_json(description="x" * 301), "at most 300"),
            (mod_json(games=[]), "must hold at least 1"),
            (mod_json(games=[{"id": "%016X" % i, "name": "g", "versions": ["1"]} for i in range(33)]), "holds 33, at most 32"),
            (mod_json(revision=0), "revision must be 1 or more"),
            (mod_json(revision="1"), "revision must be an integer"),
            (mod_json(revision=1.0), "revision must be an integer"),
            (mod_json(affects_play="no"), "affects_play must be a boolean"),
            (mod_json(kinds=[]), "kinds must hold at least 1"),
            (mod_json(authors=["x" * 61]), "authors[0] is 61 characters"),
            (mod_json(types=[{"id": "testcore.mod", "version": 0}]), "types[0].version must be 1 or more"),
            (mod_json(types=[]), "types must hold at least 1"),
            (mod_json(types=[{"id": "testcore.mod", "version": 1}] * 9), "types holds 9, at most 8"),
            (mod_json(types=[{"id": "testcore.mod"}]), "has no \"version\""),
            (mod_json(format={"id": "testcore.mod", "version": 1}), "mod.json.format is not a key of the spec"),
        ]
        for data, expected in cases:
            with self.subTest(expected=expected):
                self.repo.add_mod(data=data)
                self.assertFails(self.repo.check(), expected)

    def test_game_ids(self):
        self.repo.add_mod(data=mod_json(games=[{"id": "0100abc", "name": "g", "versions": ["1"]}]))
        self.assertFails(self.repo.check(), "is not a switch game id")
        twice = [{"id": GAME, "name": "g", "versions": ["1"]}, {"id": GAME, "name": "h", "versions": ["1"]}]
        self.repo.add_mod(data=mod_json(games=twice))
        self.assertFails(self.repo.check(), "is given twice")

    # known ids

    def test_unknown_type_version_and_kind(self):
        self.repo.add_mod(data=mod_json(types=[{"id": "other.mod", "version": 1}]))
        self.assertFails(self.repo.check(), "types[0].id \"other.mod\" is not in spec/known.json")
        self.repo.add_mod(data=mod_json(types=[{"id": "testcore.mod", "version": 2}]))
        self.assertFails(self.repo.check(), "types[0].version 2 is not one spec/known.json lists")
        self.repo.add_mod(data=mod_json(kinds=["sounds"]))
        self.assertFails(self.repo.check(), "kind \"sounds\" is not among")
        self.repo.add_mod(data=mod_json(kinds=["files"]))
        self.assertFails(self.repo.check(), "kind \"files\" is not among its types' kinds (textures)")

    def test_several_types(self):
        both = [{"id": "testcore.mod", "version": 1}, {"id": "testcore.alt", "version": 1}]
        self.repo.add_mod(data=mod_json(types=both, kinds=["textures", "files"]))
        self.assertEqual(messages(self.repo.check()), [], "two types naming one extension, kinds from either")
        self.repo.add_mod(data=mod_json(types=[both[0], both[0]]))
        self.assertFails(self.repo.check(), "types[1].id \"testcore.mod\" is listed twice")
        self.repo.add_mod(data=mod_json(types=[both[0], {"id": "othercore.mod", "version": 1}]))
        self.assertFails(self.repo.check(), "its types name different extensions for the mod file (rcp, zip)")

    def test_a_known_extension_is_checked(self):
        known = json.loads(json.dumps(KNOWN))
        known["types"]["testcore.mod"]["extension"] = "json"
        self.repo.write("spec/known.json", json.dumps(known))
        self.repo.add_mod()
        self.assertFails(self.repo.check(), "spec/known.json: testcore.mod's extension 'json'")

    # the thumbnail

    def test_thumbnail_rules(self):
        cases = [
            (("thumbnail.png", png(1280, 720)), "is 1280 by 720 pixels"),
            (("thumbnail.png", png(colour=3, extra=[(b"PLTE", b"\x00\x00\x00")])), "is not RGB or RGBA"),
            (("thumbnail.png", png(depth=16)), "16 bits a channel"),
            (("thumbnail.png", png(extra=[(b"tEXt", b"Software\x00x")])), "holds metadata (a tEXt chunk)"),
            (("thumbnail.png", png(extra=[(b"eXIf", b"MM\x00*")])), "holds metadata (a eXIf chunk)"),
            (("thumbnail.png", png(extra=[(b"acTL", b"\x00\x00\x00\x02\x00\x00\x00\x00")])), "is animated"),
            (("thumbnail.png", png() + b"x"), "after its IEND"),
            (("thumbnail.png", jpeg()), "named .png but is not a PNG"),
            (("thumbnail.jpg", png()), "named .jpg but is not a JPEG"),
            (("thumbnail.jpg", jpeg(320, 180)), "is 320 by 180 pixels"),
            (("thumbnail.jpg", jpeg(extra=[(0xE1, b"Exif\x00\x00MM")])), "holds metadata (an APP1"),
            (("thumbnail.jpg", jpeg(extra=[(0xFE, b"a comment")])), "a comment segment"),
            (("thumbnail.jpg", jpeg(sof=0xC1)), "neither a baseline nor a progressive"),
            (("thumbnail.jpg", jpeg(extra=[(0xDB, b"\x00" * 65)] * 5000)), "at most 307200"),
            (("thumbnail.gif", b"GIF89a"), "has no thumbnail"),
        ]
        for thumbnail, expected in cases:
            with self.subTest(expected=expected):
                shutil.rmtree(os.path.join(self.tmp, "mods"), ignore_errors=True)
                self.repo.add_mod(thumbnail=thumbnail)
                self.assertFails(self.repo.check(), expected)

    def test_none_or_both_thumbnails(self):
        self.repo.add_mod(thumbnail=None)
        self.assertFails(self.repo.check(), "has no thumbnail")
        self.repo.add_mod(thumbnail=("thumbnail.png", None))
        self.repo.write("mods/switch/test-prompts/thumbnail.jpg", jpeg())
        self.assertFails(self.repo.check(), "has both thumbnail.png and thumbnail.jpg")

    # the mod file

    def test_the_types_own_check_fails(self):
        self.repo.add_mod(mod_file={"game": GAME, "bad": True})
        self.assertFails(self.repo.check(), "mod.rcp: the type's check: a bad mod file")

    def test_a_type_check_that_cannot_run(self):
        self.repo.write("tools/fake_check.py", "raise SystemExit(3)")
        self.repo.add_mod()
        self.assertFails(self.repo.check(), "could not run")

    def test_no_mod_file(self):
        self.repo.add_mod()
        self.repo.remove("mods/switch/test-prompts/mod.rcp")
        self.assertFails(self.repo.check(), "has no mod file: mod.rcp")

    def test_one_mod_file_by_its_types_extension(self):
        for name in ("recipe.json", "mod.zip", "other.rcp", "mod.rcp.bak"):
            with self.subTest(name=name):
                shutil.rmtree(os.path.join(self.tmp, "mods"), ignore_errors=True)
                self.repo.add_mod()
                self.repo.write(f"mods/switch/test-prompts/{name}", "{}")
                self.assertFails(self.repo.check(), f"{name}: is not a file this mod may hold: mod.json, mod.rcp")

    # files

    def test_a_file_the_layout_does_not_allow(self):
        self.repo.add_mod()
        self.repo.write("mods/switch/test-prompts/notes.txt", "x")
        self.assertFails(self.repo.check(), "notes.txt: is not a file this mod may hold")

    def test_binary_files_anywhere_but_thumbnails_and_mod_files(self):
        self.repo.add_mod()
        self.repo.write("tools/blob.bin", b"\x00\x01")
        self.repo.write("docs/latin1.md", b"caf\xe9")
        self.repo.write("tools/picture.png", png())
        self.repo.write("mods/switch/test-prompts/mod.json.bin", b"\x00")
        report = self.repo.check()
        self.assertFails(report, "tools/blob.bin: is not a text file", "docs/latin1.md: is not a text file",
                         "tools/picture.png: is not a text file", "mod.json.bin: is not a text file")
        self.repo.write("mods/switch/test-prompts/mod.rcp", b"\x00\x01")
        self.assertNotIn("mod.rcp: is not a text file", "\n".join(messages(self.repo.check())),
                         "a mod file may be binary: its type's check reads it")

    def test_size_caps(self):
        self.repo.add_mod()
        self.repo.write("docs/big.md", "x" * (checker.FILE_MOST + 1))
        self.repo.write("mods/switch/test-prompts/README.md", "x" * (900 * 1024))
        self.repo.write("mods/switch/test-prompts/mod.rcp", json.dumps({"game": GAME, "pad": "x" * (checker.FILE_MOST)}))
        for i in range(4):
            self.repo.write(f"mods/switch/test-prompts/part-{i}.md", "x" * (900 * 1024))
        self.assertFails(self.repo.check(), "docs/big.md: is 1048577 bytes", "mod.rcp: is", "test-prompts: holds")

    # warnings

    def test_warnings_never_fail(self):
        answer = {"game": GAME, "buildable": "part", "left": ["X/Y"]}
        self.repo.add_mod(data=mod_json(games=[{"id": GAME, "name": "A test game", "versions": []}]), readme=False,
                          mod_file=answer)
        report = self.repo.check()
        self.assertEqual(messages(report), [])
        warns = "\n".join(messages(report, "warn"))
        self.assertIn("has no README.md", warns)
        self.assertIn("no versions checked", warns)
        self.assertIn("built in part; these groups have no source in the game file: X/Y", warns)
        listing = checker.make_list(self.tmp, report, "d" * 40)
        self.assertEqual(listing["mods"][0]["games"][0]["buildable"], "part")
        self.assertNotIn("readme", listing["mods"][0])
        self.assertEqual(len(listing["mods"][0]["warnings"]), 3)

    def test_nothing_buildable_warns_hidden(self):
        self.repo.add_mod(mod_file={"game": GAME, "buildable": "none"})
        report = self.repo.check()
        self.assertEqual(messages(report), [])
        self.assertIn("hidden in the launcher", "\n".join(messages(report, "warn")))

    def test_a_hidden_mod_may_wait_for_its_thumbnail(self):
        self.repo.add_mod(mod_file={"game": GAME, "buildable": "none"}, thumbnail=None)
        report = self.repo.check()
        self.assertEqual(messages(report), [])
        self.assertIn("has no thumbnail; allowed only while the mod is hidden", "\n".join(messages(report, "warn")))
        self.assertIsNone(checker.make_list(self.tmp, report, "e" * 40)["mods"][0]["thumbnail"])
        for state in ("part", "whole"):
            with self.subTest(state=state):
                self.repo.add_mod(mod_file={"game": GAME, "buildable": state}, thumbnail=None)
                self.assertFails(self.repo.check(), "has no thumbnail: exactly one")

    # compared with main

    def test_revision_against_main(self):
        self.repo.add_mod()
        self.repo.git("init", "-q", "-b", "main")
        self.repo.git("add", ".")
        self.repo.git("commit", "-q", "-m", "base")
        self.assertEqual(messages(self.repo.check(base="main")), [])

        self.repo.write("mods/switch/test-prompts/README.md", "# Changed words only\n")
        self.assertEqual(messages(self.repo.check(base="main")), [], "a README change needs no new revision")

        self.repo.write("mods/switch/test-prompts/mod.rcp", json.dumps({"game": GAME, "changed": 1}))
        self.assertFails(self.repo.check(base="main"), "revision 1 is not raised, though mod.rcp changed")

        self.repo.write("mods/switch/test-prompts/mod.json", json.dumps(mod_json(revision=2)))
        self.assertEqual(messages(self.repo.check(base="main")), [])

        self.repo.git("add", ".")
        self.repo.git("commit", "-q", "-m", "two")
        self.repo.write("mods/switch/test-prompts/mod.json", json.dumps(mod_json(revision=1)))
        self.assertFails(self.repo.check(base="main"), "revision 1 is lower than main's 2")

    def test_a_mod_id_is_never_reused(self):
        self.repo.add_mod()
        self.repo.git("init", "-q", "-b", "main")
        self.repo.git("add", ".")
        self.repo.git("commit", "-q", "-m", "base")
        self.repo.git("rm", "-q", "-r", "mods")
        self.repo.git("commit", "-q", "-m", "gone")
        self.repo.add_mod()
        self.assertFails(self.repo.check(base="main"), "was used before on main for another mod")

    def test_one_mod_only(self):
        self.repo.add_mod()
        self.repo.add_mod("mods/switch/broken-mod", thumbnail=None)
        self.assertEqual(messages(self.repo.check(only=["mods/switch/test-prompts"])), [])
        self.assertFails(self.repo.check(only=["mods/switch/broken-mod"]), "has no thumbnail")


def load_main():
    import importlib.util
    spec = importlib.util.spec_from_file_location("check_main", os.path.join(CHECK, "__main__.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.main


class RealSpecTests(unittest.TestCase):
    """The repository's own spec files read as the check reads them."""

    def test_known_json_and_schema_read(self):
        report = checker.Report()
        known = checker.load_known(REPO, report)
        schema = checker.load_schema(REPO, report)
        self.assertEqual(messages(report), [])
        self.assertEqual(checker.validate(schema, mod_json() | {"types": [{"id": "ryulinguine.mod", "version": 1}]}), [])
        self.assertNotIn("formats", known)
        self.assertEqual(known["types"]["ryulinguine.mod"]["extension"], "rlmod")
        for name, kind in known["types"].items():
            self.assertTrue(os.path.isfile(os.path.join(REPO, *kind["check"].split("/"))), name)
            self.assertTrue(os.path.isfile(os.path.join(REPO, *kind["specification"].split("/"))), name)
            self.assertIn(name, known["core_families"][kind["core_family"]]["types"])
            self.assertRegex(kind["extension"], checker.EXTENSION)
        self.assertFalse(os.path.exists(os.path.join(REPO, "formats")), "formats/ is replaced by types/")


if __name__ == "__main__":
    unittest.main()

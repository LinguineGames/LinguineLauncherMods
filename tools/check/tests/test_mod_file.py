"""Tests for the type check of ryulinguine.mod (tools/xbox-prompts/check_mod.py, reading with modfile.py), on made-up
mod files: the hashes, sizes and paths below name no game's texture or file.

Needs what make_mod.py imports (numpy, scipy, Pillow); skipped where they are missing.
"""
import copy
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
TOOL = os.path.join(REPO, "tools", "xbox-prompts")
SCRIPT = os.path.join(TOOL, "check_mod.py")
sys.path.insert(0, TOOL)

import modfile  # noqa: E402

try:
    import numpy, scipy, PIL  # noqa: F401,E401
    HAVE = True
except ImportError:
    HAVE = False

GAME_A, GAME_B = "0100000000AAA000", "0100000000BBB000"
SOURCE = {"file": "romfs/made/up.bin", "chain": ["yaz0", "sarc:made/up.bntx", "bntx:0"], "confirmed": False}
SHA = "ab" * 32


def texture_part(sources=(True, True, True, True)):
    textures = {}
    for i, name in enumerate(["a", "b", "x", "y"]):
        textures[name] = {"hash": "%016X" % (i + 1), "format": "Bc4Unorm", "width": 32, "height": 32}
        if sources[i]:
            textures[name]["source"] = copy.deepcopy(SOURCE)
    return {"textures": textures, "entries": [
        {"group": "A/B", "name": "A as B", "texture": "a", "replace_with": "b"},
        {"group": "A/B", "name": "B as A", "texture": "b", "replace_with": "a"},
        {"group": "X/Y", "name": "X as Y", "texture": "x", "replace_with": "y"},
        {"group": "X/Y", "name": "Y as X", "texture": "y", "replace_with": "x"},
    ]}


def archive_part(group="A/B"):
    return {"files": {"icons": {"file": "romfs/made/icons.arc.cmp", "chain": ["sized:u32le", "zstd"], "sha256": SHA}},
            "edits": [{"group": group, "name": "names exchanged", "file": "icons", "at": ["sarc:anim/made.bflan"],
                       "exchange_strings": [["IconA", "IconB"]], "count": 1},
                      {"group": group, "name": "a picture copied", "file": "icons", "at": ["sarc:timg/a.bntx", "bntx:IconA"],
                       "copy_texture": {"file": "icons", "at": ["sarc:timg/a.bntx", "bntx:IconB"]}, "before_sha256": SHA}]}


def section(title=GAME_A, **parts):
    out = {"game": "A made-up game", "title_id": title, "mod": "Made-up prompts", "recorded_on": "nothing, a test"}
    out.update(parts)
    return out


def mod(*sections, **changes):
    data = {"type": "ryulinguine.mod", "version": 1, "games": list(sections) or [section(texture_recipe=texture_part())]}
    data.update(changes)
    return data


@unittest.skipUnless(HAVE, "numpy, scipy and Pillow are needed for the texture part's check")
class ModFileCheckTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.mkdtemp(prefix="mod-file-test-")
        self.path = os.path.join(self.folder, "mod.rlmod")

    def tearDown(self):
        shutil.rmtree(self.folder, ignore_errors=True)

    def write(self, data):
        with open(self.path, "wb") as f:
            f.write(data if isinstance(data, bytes) else (data if isinstance(data, str) else json.dumps(data)).encode("utf-8"))

    def run_check(self, data, *games):
        self.write(data)
        args = [sys.executable, "-I", SCRIPT, self.path]
        for game in games or (GAME_A,):
            args += ["--game", game]
        done = subprocess.run(args, capture_output=True, check=True)
        return json.loads(done.stdout.decode("utf-8"))

    def failures(self, answer):
        return "\n".join(f"{f['file']}: {f['message']}" for f in answer["failures"])

    def assertRefused(self, data, expected, *games):
        self.assertIn(expected, self.failures(self.run_check(data, *games)))

    # what can be built

    def test_whole_part_none(self):
        for sources, state in (((True,) * 4, "whole"), ((True, True, False, True), "part"), ((False,) * 4, "none")):
            with self.subTest(state=state):
                answer = self.run_check(mod(section(texture_recipe=texture_part(sources))))
                self.assertEqual(answer["failures"], [])
                self.assertEqual(answer["games"][GAME_A]["buildable"], state)
                if state == "part":
                    self.assertEqual(answer["games"][GAME_A]["groups_without_source"], ["X/Y"])

    def test_a_texture_with_no_hash_has_no_source(self):
        part = texture_part()
        part["textures"]["y"]["hash"] = None
        self.assertEqual(self.run_check(mod(section(texture_recipe=part)))["games"][GAME_A]["buildable"], "part")

    def test_an_archive_part_always_has_a_source(self):
        answer = self.run_check(mod(section(archive_edit=archive_part())))
        self.assertEqual(answer["failures"], [])
        self.assertEqual(answer["games"][GAME_A], {"buildable": "whole", "groups_without_source": []})

    def test_a_group_spans_both_parts(self):
        # The texture part's A/B has no source: the archive part's A/B, the same group, cannot be built either.
        answer = self.run_check(mod(section(texture_recipe=texture_part((False, False, True, True)), archive_edit=archive_part())))
        self.assertEqual(answer["games"][GAME_A], {"buildable": "part", "groups_without_source": ["A/B"]})
        answer = self.run_check(mod(section(texture_recipe=texture_part((True, True, False, False)), archive_edit=archive_part())))
        self.assertEqual(answer["games"][GAME_A], {"buildable": "part", "groups_without_source": ["X/Y"]})
        answer = self.run_check(mod(section(texture_recipe=texture_part((False,) * 4), archive_edit=archive_part("own"))))
        self.assertEqual(answer["games"][GAME_A], {"buildable": "part", "groups_without_source": ["A/B", "X/Y"]})

    # the file

    def test_extends_two_games(self):
        twin = section(GAME_B, extends=GAME_A.lower())
        answer = self.run_check(mod(section(texture_recipe=texture_part()), twin), GAME_A, GAME_B)
        self.assertEqual(answer["failures"], [])
        self.assertEqual(set(answer["games"]), {GAME_A, GAME_B})

    def test_extends_names_another_section(self):
        self.assertRefused(mod(section(texture_recipe=texture_part()), section(GAME_B, extends="0100000000CCC000")),
                           "which is no other section's title_id", GAME_A, GAME_B)
        self.assertRefused(mod(section(extends=GAME_B), section(GAME_B, extends=GAME_A)), "comes back to it", GAME_A, GAME_B)
        self.assertRefused(mod(section(extends=GAME_A, texture_recipe=texture_part())), "comes back to it")

    def test_the_files_own_rules(self):
        cases = [
            ("{ not json", "is not JSON"),
            (b"\xef\xbb\xbf" + json.dumps(mod()).encode(), "byte order mark"),
            (json.dumps(mod()).replace('"version": 1', '"version": 1, "version": 1'), "given twice"),
            (json.dumps(mod()).replace('"width": 32', '"width": 32.0', 1), "is not a whole number as written"),
            (mod(colour="red"), "unknown key colour"),
            (mod(type="ryulinguine.texture-recipe"), "is of type \"ryulinguine.texture-recipe\""),
            (mod(version=3), "version 3 of ryulinguine.mod"),
            ({"version": 1, "games": []}, "has no \"type\" string"),
            (mod(games=[]), "games is a list of 1 to 32"),
            (mod(section(), ), "has no part"),
            (mod(section(texture_recipe=texture_part(), colour="red")), "unknown key colour"),
            (mod(section(title_id="0100", texture_recipe=texture_part())), "is not 16 hexadecimal digits"),
            (mod(section(texture_recipe=texture_part()), section(GAME_A.lower(), texture_recipe=texture_part())), "one section a game"),
            (mod(section(recorded_on="x" * 4097, texture_recipe=texture_part())), "over 4096 characters"),
            ("[" * 25 + "]" * 25, "nests 25 deep"),
        ]
        for data, expected in cases:
            with self.subTest(expected=expected):
                self.assertRefused(data, expected)

    def test_games_and_sections_match(self):
        data = mod()
        self.assertRefused(data, "is not one of mod.json's games", GAME_B)
        self.assertRefused(data, f"game {GAME_B} has no section", GAME_A, GAME_B)

    # the texture part

    def test_the_tools_own_checks(self):
        def with_entries(entries):
            part = texture_part()
            part["entries"] = entries
            return mod(section(texture_recipe=part))
        part = texture_part()
        part["colour"] = "red"
        cases = [
            (mod(section(texture_recipe=part)), "unknown key colour"),
            (with_entries([{"group": "A/B", "name": "A as Q", "texture": "a", "replace_with": "q"}]), "is no texture of the recipe"),
            (with_entries([{"group": "A", "name": "draw", "texture": "a", "draw": [
                {"letter": {"channel": 0, "rect": [30, 30, 10, 10]}, "from": {"texture": "b", "rect": [0, 0, 8, 8]}}]}]), "is not inside"),
            (with_entries([{"group": "A", "name": "draw", "texture": "a", "draw": [
                {"letter": {"channel": 2, "rect": [0, 0, 8, 8]}, "from": {"texture": "b", "rect": [0, 0, 8, 8]}}]}]), "channel 2 is not one of"),
            (with_entries([{"name": "one", "texture": "a", "replace_with": "b"}, {"name": "two", "texture": "a", "replace_with": "x"}]),
             "has an entry already"),
            (with_entries([{"name": "mask", "texture": "a", "draw": [
                {"letter": {"rect": [0, 0, 8, 8], "mask": "odd"}, "from": {"texture": "b", "rect": [0, 0, 8, 8]}}]}]), "mask 'odd'"),
            (with_entries([{"name": "far", "texture": "a", "swaps": [{"from": [0, 0, 8, 8], "to": [0, 99999]}]}]), "whole pixels 0 to"),
        ]
        for data, expected in cases:
            with self.subTest(expected=expected):
                self.assertRefused(data, expected)

    def chain(self, steps, file="romfs/made/up.bin", version=2):
        part = texture_part()
        part["textures"]["a"]["source"] = {"file": file, "chain": steps}
        return mod(section(texture_recipe=part), version=version)

    def test_a_step_of_a_later_version_is_refused(self):
        for steps in (["trpfs:ui/made/up.bntx", "trpak:ui/made/up.bntx", "bntx:a"], ["offset:16", "oodle-kraken:4096", "bntx:0"]):
            with self.subTest(steps=steps):
                self.assertRefused(self.chain(steps, version=1), "came in version 2 of ryulinguine.mod, and the file says version 1")
                self.assertEqual(self.run_check(self.chain(steps, version=2))["failures"], [])
        self.assertEqual(self.run_check(self.chain(["zlib", "offset:4096", "blocklinear:2"], version=1))["failures"], [])

    def test_the_source_chain(self):
        good = [
            ["offset:6038307", "zlib", "blocklinear:2"],
            ["zlib", "offset:4096", "blocklinear:2"],
            ["pack:TXTR:39f68c7b9c755643978ee4ba770b3e9b", "gpu-lzss", "offset:351744", "blocklinear:16"],
            ["pack:TXTR:39f68c7b9c755643978ee4ba770b3e9b", "gpu-lzss:351744,1048576", "offset:351744", "blocklinear:16"],
            ["zstd:romfs/Pack/ZsDic.pack.zs|zstd|sarc:zs.zsdic", "sarc:a", "bntx:b", "layer:2"],
            ["yaz0", "sarc:a.bffnt", "bffnt:bntx", "bntx:0", "layer:0"],
            ["trpfs:ui/made/up.bntx", "trpak:ui/made/up.bntx", "bntx:a"],
            ["trpfs:00C0FFEE00C0FFEE", "trpak:00C0FFEE00C0FFEE", "bntx:0"],
            ["offset:16", "oodle-kraken:4096", "bntx:0"],
            ["oodle-kraken:0", "blocklinear:1"],
        ]
        for steps in good:
            with self.subTest(steps=steps):
                self.assertEqual(self.run_check(self.chain(steps))["failures"], [])
        bad = [
            (["yaz0"], "the chain ends at a texture"),
            (["bntx:0", "yaz0", "bntx:1"], "ends a chain, and comes only at its end"),
            (["layer:1"], "layer comes only after bntx"),
            (["blocklinear:3"], "is not a chain step"),
            (["lz4", "bntx:0"], "is not a chain step"),
            (["gpu-lzss:12,x", "blocklinear:1"], "is not a chain step"),
            (["gpu-lzss:0", "blocklinear:1"], "shares are 1 to 16 whole numbers"),
            (["gpu-lzss:6", "blocklinear:1"], "each a multiple of 4"),
            (["gpu-lzss:" + ",".join(["4"] * 17), "blocklinear:1"], "is not a chain step"),
            (["zstd:romfs/a|bntx:0", "bntx:0"], "is not a step to a dictionary"),
            (["sarc:" + "x" * 513, "bntx:0"], "long or unprintable argument"),
            (["trpfs", "bntx:0"], "is not a chain step"),
            (["trpak", "bntx:0"], "is not a chain step"),
            (["yaz0", "trpfs:a", "bntx:0"], "comes only first"),
            (["oodle-kraken", "bntx:0"], "is not a chain step"),
            (["oodle-kraken:268435457", "bntx:0"], "is not a chain step"),
            (["oodle-kraken:-1", "bntx:0"], "is not a chain step"),
        ]
        for steps, expected in bad:
            with self.subTest(steps=steps):
                self.assertRefused(self.chain(steps), expected)
        self.assertRefused(self.chain(["bntx:0"], "romfs/../up.bin"), "is not a path in the game's romfs")

    # the archive part

    def test_the_archive_parts_rules(self):
        def edited(change):
            part = archive_part()
            change(part)
            return mod(section(archive_edit=part))
        cases = [
            (lambda p: p.update(colour="red"), "unknown key colour"),
            (lambda p: p["files"]["icons"].update(sha256="12"), "sha256 is 64 hexadecimal digits"),
            (lambda p: p["files"]["icons"].update(chain=["yaz0", "sarc:x"]), "is not a step a file's chain may hold"),
            (lambda p: p["files"]["icons"].update(file="romfs/made/CON.arc"), "no disk can be trusted to write"),
            (lambda p: p["files"].update(other={"file": "romfs/MADE/icons.arc.cmp", "chain": [], "sha256": SHA}), "letter case aside"),
            (lambda p: p["files"].update({"bad name": p["files"]["icons"]}), "a file's name is 1 to 64"),
            (lambda p: p["edits"][0].pop("count"), "count goes with exchange_strings"),
            (lambda p: p["edits"][1].update(count=1), "count goes with exchange_strings"),
            (lambda p: p["edits"][1].pop("before_sha256"), "before_sha256 goes with copy_texture"),
            (lambda p: p["edits"][0].update(exchange_bytes=[{"a": 0, "b": 8, "length": 4}]), "does exactly one of"),
            (lambda p: p["edits"][0].update(exchange_strings=[["IconA", "IconBB"]]), "two strings of one length"),
            (lambda p: p["edits"][0].update(exchange_strings=[["IconA", "IconB"], ["IconB", "IconC"]]), "a string is in two exchanges"),
            (lambda p: p["edits"][0].update(file="nowhere"), "is no file of the archive part"),
            (lambda p: p["edits"][0].update(at=["bntx:IconA", "sarc:x"]), "comes only last"),
            (lambda p: p["edits"][0].update(at=["yaz0"]), "is not a step of at"),
            (lambda p: p["edits"][1]["copy_texture"].update(at=["sarc:timg/a.bntx"]), "each end at a texture"),
            (lambda p: p["edits"].append({"name": "ranges", "file": "icons", "at": [], "exchange_bytes": [{"a": 0, "b": 2, "length": 4}]}),
             "overlap"),
            (lambda p: p.pop("edits"), "has no \"edits\" list"),
        ]
        for change, expected in cases:
            with self.subTest(expected=expected):
                answer = self.run_check(edited(change))
                if expected is None:
                    self.assertEqual(answer["failures"], [])
                else:
                    self.assertIn(expected, self.failures(answer))
        answer = self.run_check(edited(lambda p: p["edits"].append(
            {"name": "ranges", "file": "icons", "at": [], "exchange_bytes": [{"a": 0, "b": 8, "length": 4}]})))
        self.assertEqual(answer["failures"], [])


class HandFormatTests(unittest.TestCase):
    def test_dump_reads_back_the_same(self):
        data = mod(section(texture_recipe=texture_part(), archive_edit=archive_part()), section(GAME_B, extends=GAME_A))
        text = modfile.dump(data)
        self.assertEqual(json.loads(text), data)
        self.assertNotIn("\r", text)
        self.assertTrue(text.endswith("}\n"))
        lines = text.splitlines()
        self.assertEqual(sum(1 for line in lines if '"replace_with"' in line), 4, "one entry a line")
        self.assertEqual(sum(1 for line in lines if '"sha256"' in line and '"file"' in line), 1, "one file a line")
        sections = modfile.sections_of(modfile.parse(text.encode()))
        self.assertEqual(sections[1]["texture_recipe"], sections[0]["texture_recipe"])
        self.assertEqual(sections[1]["title_id"], GAME_B)

    def test_section_for(self):
        sections = modfile.sections_of(mod(section(texture_recipe=texture_part()), section(GAME_B, extends=GAME_A)))
        self.assertEqual(modfile.section_for(sections, "0100000000BBB001")["title_id"], GAME_B, "program index cleared")
        with self.assertRaises(modfile.ModFileError):
            modfile.section_for(sections)
        with self.assertRaises(modfile.ModFileError):
            modfile.section_for(sections, "0100000000CCC000")
        self.assertEqual(modfile.section_for(sections[:1])["title_id"], GAME_A)


if __name__ == "__main__":
    unittest.main()

"""Tests for the format check of ryulinguine.texture-recipe (tools/xbox-prompts/check_recipe.py), on made-up recipes:
the hashes, sizes and paths below name no game's texture.

Needs what make_mod.py imports (numpy, scipy, Pillow); skipped where they are missing.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
SCRIPT = os.path.join(REPO, "tools", "xbox-prompts", "check_recipe.py")

try:
    import numpy, scipy, PIL  # noqa: F401,E401
    HAVE = True
except ImportError:
    HAVE = False

GAME_A, GAME_B = "0100000000AAA000", "0100000000BBB000"
SOURCE = {"file": "romfs/made/up.bin", "chain": ["yaz0"], "confirmed": False}


def recipe(title=GAME_A, sources=(True, True, True, True), **changes):
    names = ["a", "b", "x", "y"]
    textures = {}
    for i, name in enumerate(names):
        textures[name] = {"hash": "%016X" % (i + 1), "format": "Bc4Unorm", "width": 32, "height": 32}
        if sources[i]:
            textures[name]["source"] = SOURCE
    data = {"game": "A made-up game", "title_id": title, "mod": "Made-up prompts", "recorded_on": "nothing, a test",
            "textures": textures,
            "entries": [
                {"group": "A/B", "name": "A as B", "texture": "a", "replace_with": "b"},
                {"group": "A/B", "name": "B as A", "texture": "b", "replace_with": "a"},
                {"group": "X/Y", "name": "X as Y", "texture": "x", "replace_with": "y"},
                {"group": "X/Y", "name": "Y as X", "texture": "y", "replace_with": "x"},
            ]}
    data.update(changes)
    return data


@unittest.skipUnless(HAVE, "numpy, scipy and Pillow are needed for the texture recipe's check")
class TextureRecipeCheckTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.mkdtemp(prefix="recipe-test-")

    def tearDown(self):
        shutil.rmtree(self.folder, ignore_errors=True)

    def write(self, name, data):
        with open(os.path.join(self.folder, name), "w", encoding="utf-8") as f:
            f.write(data if isinstance(data, str) else json.dumps(data))

    def run_check(self, *games):
        args = [sys.executable, "-I", SCRIPT, self.folder]
        for game in games:
            args += ["--game", game]
        done = subprocess.run(args, capture_output=True, check=True)
        return json.loads(done.stdout.decode("utf-8"))

    def failures(self, answer):
        return "\n".join(f"{f['file']}: {f['message']}" for f in answer["failures"])

    def test_whole_part_none(self):
        for sources, state in (((True,) * 4, "whole"), ((True, True, False, True), "part"), ((False,) * 4, "none")):
            with self.subTest(state=state):
                self.write("recipe.json", recipe(sources=sources))
                answer = self.run_check(GAME_A)
                self.assertEqual(answer["failures"], [])
                self.assertEqual(answer["games"][GAME_A]["buildable"], state)
                if state == "part":
                    self.assertEqual(answer["games"][GAME_A]["groups_without_source"], ["X/Y"])

    def test_a_texture_with_no_hash_has_no_source(self):
        data = recipe()
        data["textures"]["y"]["hash"] = None
        self.write("recipe.json", data)
        self.assertEqual(self.run_check(GAME_A)["games"][GAME_A]["buildable"], "part")

    def test_extends_two_games(self):
        self.write("first.json", recipe())
        self.write("second.json", {"extends": "first.json", "game": "Its twin", "title_id": GAME_B, "mod": "Twin prompts",
                                   "recorded_on": "nothing, a test"})
        answer = self.run_check(GAME_A, GAME_B)
        self.assertEqual(answer["failures"], [])
        self.assertEqual(set(answer["games"]), {GAME_A, GAME_B})

    def test_extends_stays_in_the_folder(self):
        self.write("recipe.json", {"extends": "../elsewhere.json", "title_id": GAME_A})
        self.assertIn("is not a recipe file's name in this folder", self.failures(self.run_check(GAME_A)))
        self.write("recipe.json", {"extends": "missing.json", "title_id": GAME_A})
        self.assertIn("which is not in this folder", self.failures(self.run_check(GAME_A)))

    def test_the_tools_own_checks(self):
        cases = [
            (recipe(colour="red"), "unknown key colour"),
            ({k: v for k, v in recipe().items() if k != "recorded_on"}, "has no \"recorded_on\""),
            (recipe(entries=[{"group": "A/B", "name": "A as Q", "texture": "a", "replace_with": "q"}]), "is no texture of the recipe"),
            (recipe(entries=[{"group": "A", "name": "draw", "texture": "a", "draw": [
                {"letter": {"channel": 0, "rect": [30, 30, 10, 10]}, "from": {"texture": "b", "rect": [0, 0, 8, 8]}}]}]), "is not inside"),
            (recipe(entries=[{"group": "A", "name": "draw", "texture": "a", "draw": [
                {"letter": {"channel": 2, "rect": [0, 0, 8, 8]}, "from": {"texture": "b", "rect": [0, 0, 8, 8]}}]}]), "channel 2 is not one of"),
        ]
        for data, expected in cases:
            with self.subTest(expected=expected):
                self.write("recipe.json", data)
                self.assertIn(expected, self.failures(self.run_check(GAME_A)))

    def test_games_and_recipes_match(self):
        self.write("recipe.json", recipe())
        self.assertIn("is not one of mod.json's games", self.failures(self.run_check(GAME_B)))
        self.assertIn(f"game {GAME_B} has no recipe file", self.failures(self.run_check(GAME_A, GAME_B)))
        self.write("again.json", recipe())
        self.assertIn("one recipe per game", self.failures(self.run_check(GAME_A)))

    def test_not_json(self):
        self.write("recipe.json", "{ not json")
        self.assertIn("not UTF-8 JSON", self.failures(self.run_check(GAME_A)))


if __name__ == "__main__":
    unittest.main()

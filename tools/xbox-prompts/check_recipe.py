"""The format check for `ryulinguine.texture-recipe` version 1 (formats/ryulinguine.texture-recipe/README.md).

    py -3.12 -I check_recipe.py <mod folder> --game <game id> [--game <game id> ...]

Reads every recipe file in the mod's folder exactly as make_mod.py reads it (the same checks: unknown keys, bounds,
overlaps, partners, donor channels), matches each recipe to one of the mod's games by its title_id, and says per
game whether it can be built from the game file. Writes one JSON object to standard output:

    {"failures": [{"file": "...", "message": "..."}], "warnings": [...same...],
     "games": {"<game id>": {"buildable": "whole" | "part" | "none", "groups_without_source": ["..."]}}}

It needs no recording and no game: only the recipe files. tools/check runs it for every mod in this format.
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

RECIPE_NAME = re.compile(r"^[a-z0-9][a-z0-9-]*\.json$")


def textures_of(entry):
    """Every texture an entry names, as make_mod reads them (its own, its partner, its donors)."""
    names = [entry.get("texture")]
    if "replace_with" in entry:
        names.append(entry["replace_with"])
    for step in entry.get("draw", []):
        names.append(step.get("from", {}).get("texture", entry.get("texture")))
    return names


def has_source(ref):
    source = ref.get("source")
    return bool(ref.get("hash")) and isinstance(source, dict) and isinstance(source.get("file"), str) and bool(source["file"])


def buildable(recipe):
    """whole, part or none, and the groups that cannot be built from the game file."""
    groups = make_mod.groups(recipe)
    without = sorted(g for g, entries in groups.items()
                     if not all(has_source(recipe["textures"][n]) for e in entries for n in textures_of(e)))
    if not groups or len(without) == len(groups):
        return "none", without
    return ("part" if without else "whole"), without


def check(folder, games):
    failures, warnings, result = [], [], {}
    names = sorted(n for n in os.listdir(folder) if n.endswith(".json") and n != "mod.json")
    by_game = {}
    for name in names:
        rel = name
        path = os.path.join(folder, name)
        if not RECIPE_NAME.match(name):
            failures.append({"file": rel, "message": "a recipe file is named <lowercase letters, digits, hyphens>.json"})
            continue
        try:
            with open(path, encoding="utf-8") as f:
                raw = json.load(f)
        except (ValueError, UnicodeDecodeError) as error:
            failures.append({"file": rel, "message": f"not UTF-8 JSON: {error}"})
            continue
        if isinstance(raw, dict) and "extends" in raw:
            base = raw["extends"]
            if not isinstance(base, str) or not RECIPE_NAME.match(base) or base == "mod.json":
                failures.append({"file": rel, "message": f"extends {base!r} is not a recipe file's name in this folder"})
                continue
            if not os.path.isfile(os.path.join(folder, base)):
                failures.append({"file": rel, "message": f"extends {base}, which is not in this folder"})
                continue
        try:
            recipe = make_mod.load_recipe(path)
        except SystemExit as error:
            message = str(error).replace(os.path.abspath(path), name).replace(path, name)
            failures.append({"file": rel, "message": message})
            continue
        except Exception as error:  # a recipe the tool's checks did not catch
            failures.append({"file": rel, "message": f"unexpected {type(error).__name__}: {error}"})
            continue
        title = str(recipe["title_id"]).upper()
        if title in by_game:
            failures.append({"file": rel, "message": f"title_id {title} is also {by_game[title]}'s: one recipe per game"})
            continue
        by_game[title] = name
        if title not in games:
            failures.append({"file": rel, "message": f"title_id {title} is not one of mod.json's games"})
            continue
        state, without = buildable(recipe)
        result[title] = {"buildable": state, "groups_without_source": without}
    if not names:
        failures.append({"file": ".", "message": "no recipe file"})
    for game in games:
        if game not in by_game and names:
            failures.append({"file": "mod.json", "message": f"game {game} has no recipe file (no recipe's title_id is it)"})
    return {"failures": failures, "warnings": warnings, "games": result}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("folder")
    parser.add_argument("--game", action="append", default=[])
    args = parser.parse_args()
    out = check(args.folder, [g.upper() for g in args.game])
    sys.stdout.reconfigure(encoding="utf-8")
    json.dump(out, sys.stdout, ensure_ascii=False, indent=1)
    sys.stdout.write("\n")


if __name__ == "__main__":
    main()

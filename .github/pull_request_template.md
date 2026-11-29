## What the mod does

<!-- For a player, in a sentence or two: what it changes, in which game. For a change to an existing mod, what
changed and why. -->

## Games and versions it was checked on

<!-- Each game by name and title id, and each version you built and tried it on (as the launcher shows the
version: "1.0.0"). Say the language too where textures differ by language. -->

| Game | Title id | Versions |
|---|---|---|
|  |  |  |

## How it was tried

<!-- How the built mod was made (from a recording, or from the game file), and what you saw in the game with the mod
off and then on: which screens, which prompts changed. Before and after pictures help; attach them to this pull request,
never commit them. -->

## The thumbnail's source

<!-- Where the one picture came from: a screenshot you took of the mod at work (which screen), or a promo image you
made. 640 by 360, PNG or JPEG, at most 300 KB, no metadata, no text added over it. -->

## Checklist

- [ ] `py -3.12 -I tools/check mods/<system id>/<mod id>` passes on my machine (warnings are fine; say why below if
      any).
- [ ] No game data is committed apart from the one thumbnail: no recording, no extracted or decoded file, no built
      mod, no keys. The mod folder holds only `mod.json`, the one mod file, the thumbnail and `README.md`.
- [ ] No partial swaps: a pair is in one group, and a group with no source in the game file shares a group with any
      other showing the same buttons on the same screens.
- [ ] `revision` is raised by one where anything other than `README.md` changed in an existing mod.
- [ ] The mod's `README.md` says what it covers, how it was made and what it does not cover.

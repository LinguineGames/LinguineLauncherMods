"""Makes the "Kirby Xbox prompts" mod for Kirby and the Forgotten Land from the person's own game files.

    py -3.12 -I make_mod.py --base <base.nsp> [--update <update.nsp>] --keys <prod.keys> --out <folder>
    py -3.12 -I make_mod.py --romfs <an extracted romfs> --out <folder>        (skip the extraction)
    py -3.12 -I make_mod.py --verify --romfs <the original romfs> --out <folder>
    py -3.12 -I make_mod.py --romfs <an extracted romfs> --write-mod <mod.rlmod>  (the repository's mod file)

The mod is written to <out>/01004D300C5AE000/Kirby Xbox prompts/ in RyuLinguine's mod shape, under the
game's title ID so the core knows which game it is for and nobody is asked: romfs/ files laid over the game, and textures/catalog.json for the texture replacement. No game
data lives in the repository: everything under romfs/ is made here from the person's files. What each part
covers is in README.md beside this file.

The game's files are only read. Changes keep every byte count, so no offset in any file moves.

--write-mod writes the repository's mod file for the game instead (mods/switch/kirby-forgotten-land-xbox-prompts/
mod.rlmod, type ryulinguine.mod): the same three parts as instructions the core builds from the player's game, the
archive part (the files' SHA-256 and each edit) read from the given game files, the texture part from the glyph
sheet's entry below, all in one group, so the core builds all of it or none.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

# Run with -I (isolated), Python adds neither this folder nor the user's site to the path: both are said here.
# .pylib holds zstandard, installed with: py -3.12 -m pip install --target .pylib zstandard
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)),
                os.path.join(os.path.dirname(os.path.abspath(__file__)), '.pylib')]

from formats import (bntx_texture, bntx_textures, cmp_pack, cmp_unpack, sarc_member, sarc_members,
                     sarc_replace_in_place)

# The mod file's reader and writer, shared with the texture tool.
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'xbox-prompts'))
import modfile  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
MOD_NAME = 'Kirby Xbox prompts'
TITLE_ID = '01004D300C5AE000'

# Nintendo's layout puts A on the right and B at the bottom; an Xbox pad puts B on the right and A at the
# bottom. So the picture for each Switch button is exchanged with its partner: A with B, X with Y.
PARTNERS = {'A': 'B', 'B': 'A', 'X': 'Y', 'Y': 'X'}

# The shared button textures, all in this archive's BNTX, and the animations that pick one per button.
BTNICON = 'lyt/Cmn/BtnIcon/Parts.arc.cmp'
BTNICON_ANIM = re.compile(r'^anim/CmnBtnIcon(Large)?_Btn[ABXY]\.bflan$')
BUTTON_TEXTURE = re.compile(r'^BtnIcon(Large)?([ABXY])\^t$')

# The layouts found (Kirby 1.1.0) to carry a private copy of a button picture in their own BNTX. Any
# layout holding one is found by the scan; this list only makes a difference from 1.1.0 loud.
EXPECTED_PRIVATE = {
    'lyt/Arena/Entry/Parts.arc.cmp': ['BtnIconA^t'],
    'lyt/Cmn/HeroPanel/Parts.arc.cmp': ['BtnIconA^t'],
    'lyt/MgameBall/Game/Parts.arc.cmp': ['BtnIconA^t'],
}

COMBINED = 'timg/__Combined.bntx'


def partner_texture(name: str) -> str:
    m = BUTTON_TEXTURE.match(name)
    return f'BtnIcon{m.group(1) or ""}{PARTNERS[m.group(2)]}^t'


# ---------------------------------------------------------------------------------------------------------
# Reading the game
# ---------------------------------------------------------------------------------------------------------

def extract_layouts(base: str, update: str | None, keys: str, into: str) -> None:
    """Builds the small C# reader (LibHac) and has it write the game's lyt/ folder, update laid over."""
    project = os.path.join(HERE, 'romfs-reader')
    subprocess.run(['dotnet', 'build', project, '-c', 'Release', '-v', 'q', '-nologo'], check=True,
                   stdout=subprocess.DEVNULL)
    dll = os.path.join(project, 'bin', 'Release', 'net10.0', 'romfs-reader.dll')
    subprocess.run(['dotnet', dll, keys, base, update or '-', 'extract', into, 'lyt/'], check=True)


def read_romfs_file(romfs: str, path: str) -> bytes:
    with open(os.path.join(romfs, *path.split('/')), 'rb') as f:
        return f.read()


def layout_archives(romfs: str) -> list[str]:
    found = []
    for folder, _dirs, files in os.walk(os.path.join(romfs, 'lyt')):
        for f in files:
            if f.endswith('.arc.cmp'):
                found.append(os.path.relpath(os.path.join(folder, f), romfs).replace(os.sep, '/'))
    return sorted(found)


def combined_bntx(raw: bytes) -> tuple[int, bytes] | None:
    names = {m.name for m in sarc_members(raw)}
    if COMBINED not in names:
        return None
    m = sarc_member(raw, COMBINED)
    return m.start, raw[m.start:m.end]


# ---------------------------------------------------------------------------------------------------------
# Part 1: the shared buttons, by exchanging the texture names the eight button animations show
# ---------------------------------------------------------------------------------------------------------

def swap_animation_names(anim: bytes) -> tuple[bytes, list[tuple[int, str, str]]]:
    """In a BFLAN, a texture-pattern animation lists the texture names it shows as NUL-terminated strings.
    Each whole name of a button texture (preceded by a NUL or the start, ended by its NUL) is exchanged with
    its partner's, which has the same length, so the file keeps its size."""
    out = bytearray(anim)
    changes = []
    for m in re.finditer(rb'BtnIcon(?:Large)?[ABXY]\^t\0', anim):
        at = m.start()
        if at and anim[at - 1] != 0:
            continue
        name = m.group()[:-1].decode()
        new = partner_texture(name)
        out[at:at + len(new)] = new.encode()
        changes.append((at, name, new))
    return bytes(out), changes


def make_btnicon(original: bytes) -> tuple[bytes, list[str]]:
    raw = bytearray(cmp_unpack(original))
    log = []
    for m in sarc_members(raw):
        if BTNICON_ANIM.match(m.name):
            new, changes = swap_animation_names(bytes(raw[m.start:m.end]))
            if not changes:
                raise SystemExit(f'{BTNICON}: {m.name} names no button texture; the game is not the one known')
            sarc_replace_in_place(raw, m.name, new)
            log += [f'{m.name}: {a} -> {b}' for _at, a, b in changes]
    if len(log) != 8:
        raise SystemExit(f'{BTNICON}: expected 8 names in 8 animations, found {len(log)}')
    return cmp_pack(bytes(raw)), log


# ---------------------------------------------------------------------------------------------------------
# Part 2: the private copies, by writing the partner's pixels into the copy's place in its own BNTX
# ---------------------------------------------------------------------------------------------------------

def shared_buttons(romfs: str) -> bytes:
    raw = cmp_unpack(read_romfs_file(romfs, BTNICON))
    return combined_bntx(raw)[1]


def find_private_copies(romfs: str) -> dict[str, list[str]]:
    """Every layout other than BtnIcon whose BNTX holds a texture named like a shared button."""
    found = {}
    for path in layout_archives(romfs):
        if path == BTNICON:
            continue
        raw = cmp_unpack(read_romfs_file(romfs, path))
        bntx = combined_bntx(raw)
        if bntx is None:
            continue
        names = [t.name for t in bntx_textures(bntx[1]) if BUTTON_TEXTURE.match(t.name)]
        if names:
            found[path] = names
    return found


def transplant(original: bytes, names: list[str], shared: bytes, path: str) -> tuple[bytes, list[str]]:
    raw = bytearray(cmp_unpack(original))
    start, bntx = combined_bntx(bytes(raw))
    bntx = bytearray(bntx)
    log = []
    for name in names:
        mine = bntx_texture(bntx, name)
        same = bntx_texture(shared, name)
        source = bntx_texture(shared, partner_texture(name))
        # The copy must be laid out as the shared texture and its partner are (format, size, mips, tiling,
        # data size), and must be the same picture, or its slot is not known to take the partner's bytes.
        for other, what in ((same, 'its shared original'), (source, 'the partner it would take')):
            if mine.layout() != other.layout():
                raise SystemExit(f'{path}: {name} is not laid out as {what}; refusing.\n'
                                 f'  here:  {mine.describe()}\n  there: {other.describe()}')
        if bytes(bntx[mine.data_start:mine.data_end]) != shared[same.data_start:same.data_end]:
            raise SystemExit(f'{path}: {name} is not the same picture as the shared {name}; refusing')
        bntx[mine.data_start:mine.data_end] = shared[source.data_start:source.data_end]
        log.append(f'{COMBINED}: {name} given the pixels of {source.name} ({mine.describe()})')
    sarc_replace_in_place(raw, COMBINED, bytes(bntx))
    if raw[start:start + len(bntx)] != bntx:
        raise SystemExit(f'{path}: the BNTX did not land where it was')
    return cmp_pack(bytes(raw)), log


# ---------------------------------------------------------------------------------------------------------
# Part 3: the texture catalog, for the glyph sheet running text draws from (a font's sheet, GLYPH_SOURCE)
# ---------------------------------------------------------------------------------------------------------

# The prompt-swap spike's entry (RyuLinguine, feature/prompt-swap-spike, src/Ryujinx/PromptSwaps.json), in
# its own schema: the sheet is matched by format, size and hash of its pixel data as the GPU sees it, and
# each swap copies the cell at `from` [x, y, w, h] to `to` [x, y] and back. Recorded on 1.0.0.
GLYPH_SHEET = {
    'name': 'Kirby and the Forgotten Land 1.0.0: detected',
    'format': 'Bc4Unorm',
    'width': 1024,
    'height': 1024,
    'hash': '539DD0338ADC3F10',
    'swaps': [
        {'from': [244, 793, 96, 104], 'to': [367, 793]},
        {'from': [0, 797, 96, 104], 'to': [121, 797]},
        {'from': [489, 793, 96, 104], 'to': [613, 793]},
        {'from': [244, 913, 96, 104], 'to': [367, 913]},
        {'from': [736, 915, 96, 104], 'to': [859, 915]},
        {'from': [489, 913, 96, 104], 'to': [613, 913]},
    ],
}

# Where the sheet lives in the game file: layer 0 (of 2) of the BNTX inside the button font Ext-Operation (a
# 4-byte size, then a zstd frame; the BFFNT's TGLP: cells 122x117, 8 by 8, BC4 1024x1024, block height 16 GOBs).
# Taken from the file and unswizzled with the BNTX's own block height, it hashes to 539DD0338ADC3F10, on 1.0.0 and
# on 1.1.0 (the update does not change the file), 2026-11-29: so `confirmed`.
GLYPH_SOURCE = {'file': 'romfs/font/Region/STD/Ext-Operation.bffnt.cmp',
                'chain': ['offset:4', 'zstd', 'bffnt:bntx', 'bntx:0', 'layer:0'], 'confirmed': True}


def catalog_json() -> str:
    return json.dumps({'entries': [GLYPH_SHEET]}, indent=2) + '\n'


# ---------------------------------------------------------------------------------------------------------
# Building and verifying
# ---------------------------------------------------------------------------------------------------------

def write(path: str, data: bytes) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'wb') as f:
        f.write(data)


def build(romfs: str, out: str) -> None:
    mod = os.path.join(out, TITLE_ID, MOD_NAME)
    if os.path.exists(mod):
        shutil.rmtree(mod)
    shared = shared_buttons(romfs)

    data, log = make_btnicon(read_romfs_file(romfs, BTNICON))
    write(os.path.join(mod, 'romfs', *BTNICON.split('/')), data)
    print(f'{BTNICON}:')
    for line in log:
        print('  ' + line)

    private = find_private_copies(romfs)
    if private != EXPECTED_PRIVATE:
        print('!! The layouts holding a private button picture are not those found on Kirby 1.1.0.\n'
              f'!!   expected: {EXPECTED_PRIVATE}\n!!   found:    {private}\n'
              '!! Each found one is still changed; check it in the game.', file=sys.stderr)
    for path, names in private.items():
        data, log = transplant(read_romfs_file(romfs, path), names, shared, path)
        write(os.path.join(mod, 'romfs', *path.split('/')), data)
        print(f'{path}:')
        for line in log:
            print('  ' + line)

    write(os.path.join(mod, 'textures', 'catalog.json'), catalog_json().encode())
    print(f'textures/catalog.json: {len(GLYPH_SHEET["swaps"])} glyph cell swaps on sheet {GLYPH_SHEET["hash"]}')
    print(f'Written: {mod}')


def changed_runs(a: bytes, b: bytes) -> list[tuple[int, int]]:
    """The [start, end) runs where two equal-length byte strings differ."""
    runs, i, n = [], 0, len(a)
    while i < n:
        if a[i] != b[i]:
            j = i
            while j < n and a[j] != b[j]:
                j += 1
            runs.append((i, j))
            i = j
        else:
            i += 1
    return runs


def verify(romfs: str, out: str) -> bool:
    """Re-reads the mod and checks every change against the original files: nothing but the intended bytes
    differ, each name is its partner's, each private picture is the partner's pixels."""
    mod = os.path.join(out, TITLE_ID, MOD_NAME)
    ok = True

    def fail(message: str) -> None:
        nonlocal ok
        ok = False
        print('FAIL ' + message)

    shared = shared_buttons(romfs)
    expected = {f'romfs/{BTNICON}'} | {f'romfs/{p}' for p in EXPECTED_PRIVATE} | {'textures/catalog.json'}
    present = set()
    for folder, _dirs, files in os.walk(mod):
        for f in files:
            present.add(os.path.relpath(os.path.join(folder, f), mod).replace(os.sep, '/'))
    if present != expected:
        fail(f'files: expected {sorted(expected)}, found {sorted(present)}')

    for rel in sorted(p for p in present if p.startswith('romfs/')):
        path = rel[len('romfs/'):]
        with open(os.path.join(mod, *rel.split('/')), 'rb') as f:
            packed = f.read()
        new = cmp_unpack(packed)  # also checks the 4-byte size against the zstd frame
        old = cmp_unpack(read_romfs_file(romfs, path))
        if len(new) != len(old):
            fail(f'{path}: {len(new)} bytes unpacked, the original has {len(old)}')
            continue
        old_members = [(m.name, m.start, m.end) for m in sarc_members(old)]
        if old_members != [(m.name, m.start, m.end) for m in sarc_members(new)]:
            fail(f'{path}: the SARC member table changed')
            continue
        total = sum(e - s for s, e in changed_runs(old, new))
        print(f'{path}: {len(packed)} bytes on disk, {len(new)} unpacked, {total} bytes changed')
        transplanted = []
        for name, start, end in old_members:
            a, b = old[start:end], new[start:end]
            if a == b:
                continue
            runs = changed_runs(a, b)
            changed = sum(e - s for s, e in runs)
            if path == BTNICON and BTNICON_ANIM.match(name):
                # Each change must be inside a button name that is now its partner's.
                _, swaps = swap_animation_names(a)
                if swap_animation_names(a)[0] != b:
                    fail(f'{path}: {name} is not the original with its names exchanged')
                else:
                    print(f'  {name}: {changed} byte(s) changed; '
                          + ', '.join(f'{x} -> {y}' for _at, x, y in swaps))
            elif name == COMBINED and path != BTNICON:
                textures = bntx_textures(a)
                for t in textures:
                    if b[t.data_start:t.data_end] == a[t.data_start:t.data_end]:
                        continue
                    if not BUTTON_TEXTURE.match(t.name):
                        fail(f'{path}: {t.name} changed, it is no button picture')
                        continue
                    source = bntx_texture(shared, partner_texture(t.name))
                    if b[t.data_start:t.data_end] != shared[source.data_start:source.data_end]:
                        fail(f'{path}: {t.name} does not hold the pixels of {source.name}')
                        continue
                    transplanted.append(t.name)
                    n = sum(e - s for s, e in changed_runs(a[t.data_start:t.data_end], b[t.data_start:t.data_end]))
                    print(f'  {name}: {t.name} now holds {source.name}\'s {t.image_size} bytes '
                          f'({n} of them differ from the original A)')
                inside = [(t.data_start, t.data_end) for t in textures]
                if any(not any(lo <= s and e <= hi for lo, hi in inside) for s, e in runs):
                    fail(f'{path}: bytes changed outside any texture\'s pixel data')
                if b[:0x20] != a[:0x20] or bntx_textures(b) != textures:
                    fail(f'{path}: a BNTX header or texture info changed')
            else:
                fail(f'{path}: {name} changed ({changed} bytes), which nothing here should touch')
        if path == BTNICON and total != 8:
            fail(f'{path}: {total} bytes changed, 8 expected (one letter in each of 8 names)')
        if path in EXPECTED_PRIVATE and sorted(transplanted) != sorted(EXPECTED_PRIVATE[path]):
            fail(f'{path}: pictures changed {transplanted}, expected {EXPECTED_PRIVATE[path]}')

    with open(os.path.join(mod, 'textures', 'catalog.json'), encoding='utf-8') as f:
        catalog = json.load(f)
    for entry in catalog.get('entries', []):
        for key in ('format', 'width', 'height', 'hash'):
            if key not in entry:
                fail(f'catalog: an entry lacks {key}')
        for swap in entry.get('swaps', []):
            x, y, w, h = swap['from']
            tx, ty = swap['to']
            if not (0 <= x and x + w <= entry['width'] and 0 <= y and y + h <= entry['height']
                    and 0 <= tx and tx + w <= entry['width'] and 0 <= ty and ty + h <= entry['height']):
                fail(f'catalog: swap {swap} leaves the {entry["width"]}x{entry["height"]} sheet')
    print(f'textures/catalog.json: {len(catalog.get("entries", []))} entry, '
          f'{sum(len(e.get("swaps", [])) for e in catalog.get("entries", []))} swaps, all inside their sheet')
    print('VERIFIED' if ok else 'VERIFY FAILED')
    return ok


# ---------------------------------------------------------------------------------------------------------
# The repository's mod file
# ---------------------------------------------------------------------------------------------------------

# Every edit and the glyph sheet's entry in one group: a core builds all of it or none, never icons showing B while
# the text beside them still shows A (types/ryulinguine.mod/README.md, "Groups").
GROUP = 'A/B and X/Y'
FILE_NAMES = {BTNICON: 'btnicon', 'lyt/Arena/Entry/Parts.arc.cmp': 'arena_entry',
              'lyt/Cmn/HeroPanel/Parts.arc.cmp': 'hero_panel', 'lyt/MgameBall/Game/Parts.arc.cmp': 'mgame_ball'}
LABELS = {'arena_entry': 'Arena entry', 'hero_panel': 'Hero panel', 'mgame_ball': 'Ball minigame'}
RECORDED_ON = ("Kirby and the Forgotten Land 1.1.0 for the files (the makers' tool tools/kirby-xbox-prompts, "
               "2026-11-28); the glyph sheet's hash from 1.0.0 (the prompt-swap spike), its source found and "
               "hashed on 1.0.0 and 1.1.0 (2026-11-29)")


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def mod_file(romfs: str) -> dict:
    """The mod file for this game, as the core builds it: the archive part read from these game files (the
    files' SHA-256 before any edit, and the private copies found), the texture part from GLYPH_SHEET and GLYPH_SOURCE."""
    private = find_private_copies(romfs)
    if private != EXPECTED_PRIVATE:
        raise SystemExit(f'The layouts holding a private button picture are not those found on Kirby 1.1.0: '
                         f'expected {EXPECTED_PRIVATE}, found {private}; name each in FILE_NAMES first')
    unpacked = {name: cmp_unpack(read_romfs_file(romfs, path)) for path, name in FILE_NAMES.items()}
    files = {name: {'file': f'romfs/{path}', 'chain': ['sized:u32le', 'zstd'], 'sha256': sha256(unpacked[name])}
             for path, name in FILE_NAMES.items()}
    edits = []
    for pair in ('AB', 'XY'):
        for large in ('', 'Large'):
            for button in pair:
                names = [f'BtnIcon{large}{pair[0]}^t', f'BtnIcon{large}{pair[1]}^t']
                edits.append({'group': GROUP, 'name': f'{"Large " if large else ""}{button} button animation shows {PARTNERS[button]}',
                              'file': 'btnicon', 'at': [f'sarc:anim/CmnBtnIcon{large}_Btn{button}.bflan'],
                              'exchange_strings': [names], 'count': 1})
        if pair == 'AB':
            for path, names in EXPECTED_PRIVATE.items():
                name = FILE_NAMES[path]
                _start, bntx = combined_bntx(unpacked[name])
                for texture in names:
                    t = bntx_texture(bntx, texture)
                    letter = BUTTON_TEXTURE.match(texture).group(2)
                    edits.append({'group': GROUP, 'name': f"{LABELS[name]}'s own {letter} picture shows {PARTNERS[letter]}",
                                  'file': name, 'at': [f'sarc:{COMBINED}', f'bntx:{texture}'],
                                  'copy_texture': {'file': 'btnicon', 'at': [f'sarc:{COMBINED}', f'bntx:{partner_texture(texture)}']},
                                  'before_sha256': sha256(bntx[t.data_start:t.data_end])})
    texture_part = {
        'textures': {'glyph_sheet': {'hash': GLYPH_SHEET['hash'], 'format': GLYPH_SHEET['format'],
                                     'width': GLYPH_SHEET['width'], 'height': GLYPH_SHEET['height'],
                                     'source': GLYPH_SOURCE,
                                     'shows': "the button font's glyph sheet (Ext-Operation, sheet 0) running text draws button glyphs from"}},
        'entries': [{'group': GROUP, 'name': 'button glyphs in running text, A/B and X/Y exchanged', 'texture': 'glyph_sheet',
                     'swaps': GLYPH_SHEET['swaps']}],
    }
    return {'type': modfile.TYPE, 'version': 1, 'games': [{
        'game': 'Kirby and the Forgotten Land', 'title_id': TITLE_ID, 'mod': MOD_NAME, 'recorded_on': RECORDED_ON,
        'texture_recipe': texture_part, 'archive_edit': {'files': files, 'edits': edits}}]}


def write_mod(romfs: str, path: str) -> None:
    text = modfile.dump(mod_file(romfs))
    modfile.sections_of(modfile.parse(text.encode('utf-8'), path), path)  # read back as the type's readers read it
    with open(path, 'wb') as f:
        f.write(text.encode('utf-8'))
    print(f'Written: {path}')


def main() -> int:
    p = argparse.ArgumentParser(description='Make the Kirby Xbox prompts mod from your own Kirby and the '
                                            'Forgotten Land files.')
    p.add_argument('--base', help='the base game NSP')
    p.add_argument('--update', help='the update NSP (optional)')
    p.add_argument('--keys', help='prod.keys')
    p.add_argument('--romfs', help='an already extracted romfs (base with update laid over), instead of NSPs')
    p.add_argument('--out', help=f'the folder to write "{MOD_NAME}" into')
    p.add_argument('--write-mod', help="write the repository's mod file (mod.rlmod) here instead of building the mod")
    p.add_argument('--work', help='where to extract the game\'s layouts (default: a temporary folder, removed after)')
    p.add_argument('--verify', action='store_true', help='only check an existing mod against --romfs or the NSPs')
    a = p.parse_args()

    if not a.romfs and not (a.base and a.keys):
        p.error('give --base and --keys (and --update), or --romfs')
    if bool(a.out) == bool(a.write_mod):
        p.error('give --out (build or verify the mod) or --write-mod (write its mod file)')

    temporary = None
    romfs = a.romfs
    try:
        # Inside the try, so a failed extraction still removes the temporary folder of game files.
        if not romfs:
            romfs = a.work or (temporary := tempfile.mkdtemp(prefix='kirby-xbox-prompts-'))
            extract_layouts(a.base, a.update, a.keys, romfs)
        if a.write_mod:
            write_mod(romfs, a.write_mod)
            return 0
        if not a.verify:
            build(romfs, a.out)
        return 0 if verify(romfs, a.out) else 1
    finally:
        if temporary:
            shutil.rmtree(temporary, ignore_errors=True)


if __name__ == '__main__':
    sys.exit(main())

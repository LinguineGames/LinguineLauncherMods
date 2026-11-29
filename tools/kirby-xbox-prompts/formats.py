"""The three file formats this tool reads and writes, each parsed from its headers, never by guessed offsets.

Kirby and the Forgotten Land keeps its 2D layouts as:

    <name>.arc.cmp   a compressed SARC: 4-byte little-endian uncompressed size, then one zstd frame
      SARC           Nintendo's flat archive: a header, a file table (SFAT) and a name table (SFNT)
        blyt/*.bflyt     layouts
        anim/*.bflan     animations, which name the texture a pane shows by its texture name
        timg/__Combined.bntx   every texture the layout uses, in one BNTX

    BNTX             Nintendo's texture container for the Switch:
      header + NX header   counts and pointers to the blocks below
      _STR                 the string pool (texture names)
      _DIC                 the name dictionary: a Patricia lookup tree over the names, so a name is never
                           renamed in place (the tree would no longer find it)
      BRTI x N             one texture info block per texture: format, size, mips, and a pointer to its
                           mip offset table, whose entries point into BRTD
      BRTD                 the raw (swizzled, block-compressed) pixel data of every texture
      _RLT                 the relocation table, used by the console to turn offsets into pointers

Every change this tool makes keeps each byte count the same, so no offset, size or alignment anywhere in a
file moves: a member of a SARC is overwritten in place, and a texture's pixels are overwritten in place.
"""

from __future__ import annotations

import struct
from dataclasses import dataclass

import zstandard


# ---------------------------------------------------------------------------------------------------------
# .cmp: 4-byte little-endian uncompressed size, then a zstd frame.
# ---------------------------------------------------------------------------------------------------------

def cmp_unpack(data: bytes) -> bytes:
    size = struct.unpack_from('<I', data, 0)[0]
    out = zstandard.ZstdDecompressor().decompress(data[4:], max_output_size=size + 16)
    if len(out) != size:
        raise ValueError(f'.cmp says {size} bytes, the zstd frame held {len(out)}')
    return out


def cmp_pack(raw: bytes) -> bytes:
    """Compress, then decompress again and compare, so a written file is known to read back."""
    packed = struct.pack('<I', len(raw)) + zstandard.ZstdCompressor(level=19).compress(raw)
    if cmp_unpack(packed) != raw:
        raise ValueError('zstd round trip did not give back the same bytes')
    return packed


# ---------------------------------------------------------------------------------------------------------
# SARC
#   0x00 'SARC', u16 header size (0x14), u16 BOM (0xFEFF), u32 file size, u32 data offset, u16 version, u16 0
#   0x14 'SFAT', u16 header size (0x0C), u16 node count, u32 hash key
#        nodes, 16 bytes each: u32 name hash, u32 attributes (0x01000000 | name offset / 4),
#                              u32 data start, u32 data end (both relative to the data offset)
#   then 'SFNT', u16 header size (8), u16 0, then the NUL-terminated names, each 4-byte aligned
# ---------------------------------------------------------------------------------------------------------

@dataclass
class SarcMember:
    name: str
    start: int   # absolute offset of the member's first byte in the archive
    end: int     # absolute offset one past its last byte


def sarc_members(raw: bytes) -> list[SarcMember]:
    if raw[:4] != b'SARC':
        raise ValueError('not a SARC')
    header_size, bom = struct.unpack_from('<HH', raw, 4)
    if header_size != 0x14 or bom != 0xFEFF:
        raise ValueError(f'unexpected SARC header (size {header_size:#x}, BOM {bom:#06x}); only little endian is read')
    file_size, data_offset = struct.unpack_from('<II', raw, 8)
    if file_size != len(raw):
        raise ValueError(f'SARC says {file_size} bytes, it has {len(raw)}')
    sfat = header_size
    if raw[sfat:sfat + 4] != b'SFAT':
        raise ValueError('SFAT missing')
    sfat_size, count = struct.unpack_from('<HH', raw, sfat + 4)
    nodes = sfat + sfat_size
    sfnt = nodes + count * 16
    if raw[sfnt:sfnt + 4] != b'SFNT':
        raise ValueError('SFNT missing')
    names = sfnt + struct.unpack_from('<H', raw, sfnt + 4)[0]
    members = []
    for i in range(count):
        _hash, attributes, start, end = struct.unpack_from('<IIII', raw, nodes + i * 16)
        if not attributes >> 24:
            raise ValueError('a SARC member without a name is not expected here')
        at = names + (attributes & 0xFFFFFF) * 4
        name = raw[at:raw.index(b'\0', at)].decode('utf-8')
        members.append(SarcMember(name, data_offset + start, data_offset + end))
    return members


def sarc_member(raw: bytes, name: str) -> SarcMember:
    found = [m for m in sarc_members(raw) if m.name == name]
    if len(found) != 1:
        raise ValueError(f'{name}: {len(found)} members of that name')
    return found[0]


def sarc_replace_in_place(raw: bytearray, name: str, new: bytes) -> None:
    """Overwrite one member with bytes of exactly its size; nothing else in the archive moves."""
    m = sarc_member(raw, name)
    if len(new) != m.end - m.start:
        raise ValueError(f'{name}: replacement is {len(new)} bytes, the member is {m.end - m.start}')
    raw[m.start:m.end] = new


# ---------------------------------------------------------------------------------------------------------
# BNTX
#   0x00 'BNTX', u32 0, u32 version, u16 BOM (0xFEFF), u8 alignment shift, u8 address size,
#   0x10 u32 file name offset, u16 flags, u16 first block offset, u32 relocation table offset, u32 file size
#   0x20 'NX  ', u32 texture count, u64 offset of the BRTI pointer array, u64 offset of BRTD,
#        u64 offset of the _DIC, ...
#
# BRTI, one per texture (offsets from the block's start):
#   0x00 'BRTI', u32 next block offset, u32 block size, u32 0
#   0x10 u8 flags, u8 dimension, u16 tile mode, u16 swizzle, u16 mip count, u32 sample count,
#   0x1C u32 format, u32 access flags, s32 width, s32 height, s32 depth, s32 array length,
#   0x34 s32 block height log2, s32 layout 2, 20 reserved bytes,
#   0x50 u32 image size (every mip and layer), u32 alignment, u32 channel selectors, u32 texture dimension,
#   0x60 u64 name offset (into _STR: u16 length, then the bytes), u64 parent (the NX header),
#   0x70 u64 offset of the mip offset table (u64 per mip, each an absolute offset into BRTD's data), ...
#
# BRTD: 'BRTD', u32 0, u64 block size (the 16-byte header included), then the data.
# ---------------------------------------------------------------------------------------------------------

@dataclass
class Brti:
    name: str
    info_offset: int       # where the BRTI block starts in the file
    flags: int
    dimension: int
    tile_mode: int
    swizzle: int
    mip_count: int
    sample_count: int
    format: int
    access_flags: int
    width: int
    height: int
    depth: int
    array_length: int
    block_height_log2: int
    image_size: int
    alignment: int
    channels: int
    texture_dimension: int
    mip_offsets: list[int]  # absolute offsets in the file

    @property
    def data_start(self) -> int:
        return self.mip_offsets[0]

    @property
    def data_end(self) -> int:
        return self.mip_offsets[0] + self.image_size

    def layout(self) -> tuple:
        """Everything that decides how the pixel data is laid out. Two textures with equal layouts hold
        pixel data that can be exchanged byte for byte."""
        mips_relative = tuple(o - self.mip_offsets[0] for o in self.mip_offsets)
        return (self.flags, self.dimension, self.tile_mode, self.swizzle, self.mip_count, self.sample_count,
                self.format, self.width, self.height, self.depth, self.array_length, self.block_height_log2,
                self.image_size, self.alignment, self.texture_dimension, mips_relative)

    def describe(self) -> str:
        return (f'{self.name}: format {format_name(self.format)} {self.width}x{self.height}, '
                f'{self.mip_count} mips, {self.image_size} bytes, tile mode {self.tile_mode}, '
                f'block height 2^{self.block_height_log2}, channels {self.channels:#010x}')


# The texture formats seen in Kirby's layouts; the number is the high byte (type) and low byte (variant).
_FORMATS = {
    0x0B01: 'R8G8B8A8_UNORM', 0x0B06: 'R8G8B8A8_SRGB',
    0x1A01: 'BC1_UNORM', 0x1A06: 'BC1_SRGB', 0x1B01: 'BC2_UNORM', 0x1B06: 'BC2_SRGB',
    0x1C01: 'BC3_UNORM', 0x1C06: 'BC3_SRGB', 0x1D01: 'BC4_UNORM', 0x1D02: 'BC4_SNORM',
    0x1E01: 'BC5_UNORM', 0x1E02: 'BC5_SNORM', 0x2001: 'BC7_UNORM', 0x2006: 'BC7_SRGB',
    0x0201: 'R8_UNORM', 0x0901: 'R8G8_UNORM',
}


def format_name(fmt: int) -> str:
    return _FORMATS.get(fmt, f'{fmt:#06x}')


def _u64(b: bytes, at: int) -> int:
    return struct.unpack_from('<Q', b, at)[0]


def _string(b: bytes, at: int) -> str:
    length = struct.unpack_from('<H', b, at)[0]
    return b[at + 2:at + 2 + length].decode('utf-8')


def bntx_textures(b: bytes) -> list[Brti]:
    if b[:4] != b'BNTX':
        raise ValueError('not a BNTX')
    bom = struct.unpack_from('<H', b, 0x0C)[0]
    if bom != 0xFEFF:
        raise ValueError('only little endian BNTX is read')
    file_size = struct.unpack_from('<I', b, 0x1C)[0]
    if file_size != len(b):
        raise ValueError(f'BNTX says {file_size} bytes, it has {len(b)}')
    if b[0x20:0x24] != b'NX  ':
        raise ValueError('NX header missing')
    count = struct.unpack_from('<I', b, 0x24)[0]
    pointers = _u64(b, 0x28)
    brtd = _u64(b, 0x30)
    if b[brtd:brtd + 4] != b'BRTD':
        raise ValueError('BRTD missing where the NX header points')
    brtd_end = brtd + _u64(b, brtd + 8)
    textures = []
    for i in range(count):
        at = _u64(b, pointers + i * 8)
        if b[at:at + 4] != b'BRTI':
            raise ValueError(f'texture {i}: BRTI missing at {at:#x}')
        (flags, dimension, tile_mode, swizzle, mip_count, sample_count, fmt, access, width, height, depth,
         array_length, block_height_log2) = struct.unpack_from('<BBHHHIIIiiiii', b, at + 0x10)
        image_size, alignment, channels, texture_dimension = struct.unpack_from('<IIII', b, at + 0x50)
        name = _string(b, _u64(b, at + 0x60))
        table = _u64(b, at + 0x70)
        mips = [_u64(b, table + 8 * m) for m in range(mip_count)]
        t = Brti(name, at, flags, dimension, tile_mode, swizzle, mip_count, sample_count, fmt, access, width,
                 height, depth, array_length, block_height_log2, image_size, alignment, channels,
                 texture_dimension, mips)
        if not (brtd + 0x10 <= t.data_start and t.data_end <= brtd_end):
            raise ValueError(f'{name}: pixel data {t.data_start:#x}..{t.data_end:#x} is outside BRTD')
        if any(not (t.data_start <= o < t.data_end) for o in mips):
            raise ValueError(f'{name}: a mip lies outside its own image')
        textures.append(t)
    return textures


def bntx_texture(b: bytes, name: str) -> Brti:
    found = [t for t in bntx_textures(b) if t.name == name]
    if len(found) != 1:
        raise ValueError(f'{name}: {len(found)} textures of that name')
    return found[0]

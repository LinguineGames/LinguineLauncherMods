"""Textures as RyuLinguine's texture recorder writes them, and as its texture replacement reads them.

A recorded file is the first level of one layer of a texture, named
`<hash>_<format>_<width>x<height>_L<levels>_S<layer>.bin` (an older spike's `_<path>` suffix is also read).
Its bytes are in the layout the GPU's layout converter hands over: rows of blocks (or pixels), each row padded
to four bytes (RyuLinguine `TextureReplacement.LevelSize`). A replacement file is that same layout and length.

Decoding is texture2ddecoder's (BC1 to BC7, ASTC); encoding is done here for the formats a person's picture can
be rebuilt in losslessly enough: BC4 and BC5 (one or two channels, the touched blocks only, as the engine does),
ASTC (ARM's astcenc, the astc-encoder-py package; the touched blocks only) and the four-byte RGBA/BGRA formats. Any block-compressed format can have whole blocks moved, which needs no
encoding at all.
"""
import os
import re

import numpy as np

NAME = re.compile(r"^([0-9A-F]{16})_([A-Za-z0-9]+?)_(\d+)x(\d+)_L(\d+)_S(\d+)(?:_\w+)?\.bin$")

# Block width and height in pixels, and bytes a block, for the formats a recipe may name.
BLOCK = {
    "Bc1RgbaUnorm": (4, 4, 8), "Bc1RgbaSrgb": (4, 4, 8),
    "Bc2Unorm": (4, 4, 16), "Bc2Srgb": (4, 4, 16),
    "Bc3Unorm": (4, 4, 16), "Bc3Srgb": (4, 4, 16),
    "Bc4Unorm": (4, 4, 8), "Bc4Snorm": (4, 4, 8),
    "Bc5Unorm": (4, 4, 16), "Bc5Snorm": (4, 4, 16),
    "Bc7Unorm": (4, 4, 16), "Bc7Srgb": (4, 4, 16),
    "R8G8B8A8Unorm": (1, 1, 4), "R8G8B8A8Srgb": (1, 1, 4),
    "B8G8R8A8Unorm": (1, 1, 4), "B8G8R8A8Srgb": (1, 1, 4),
    "R8Unorm": (1, 1, 1), "R8G8Unorm": (1, 1, 2),
}
# ASTC, every block size the Switch's GPU knows (RyuLinguine's Astc<w>x<h>Unorm and Srgb): 16 bytes a block.
for _w, _h in ((4, 4), (5, 4), (5, 5), (6, 5), (6, 6), (8, 5), (8, 6), (8, 8), (10, 5), (10, 6), (10, 8), (10, 10), (12, 10), (12, 12)):
    BLOCK[f"Astc{_w}x{_h}Unorm"] = BLOCK[f"Astc{_w}x{_h}Srgb"] = (_w, _h, 16)


def is_block(fmt):
    """Whether the format is stored in compressed blocks (BC or ASTC) rather than pixel by pixel."""
    return BLOCK[fmt][0] > 1


# The formats whose picture this tool can encode again after drawing in it.
ENCODABLE = {"Bc4Unorm", "Bc5Unorm", "R8G8B8A8Unorm", "R8G8B8A8Srgb", "B8G8R8A8Unorm", "B8G8R8A8Srgb", "R8Unorm", "R8G8Unorm"}
ENCODABLE |= {f for f in BLOCK if f.startswith("Astc")}
ENCODABLE |= {"Bc7Unorm", "Bc7Srgb"}


def level_size(fmt, width, height):
    """The first level's length in the converter's layout: rows of blocks, each padded to four bytes."""
    bw, bh, size = BLOCK[fmt]
    wide = (width + bw - 1) // bw
    high = (height + bh - 1) // bh
    return ((wide * size + 3) & ~3) * high


def channels_of(fmt):
    """How many channels a decoded picture of this format has that mean something."""
    if fmt.startswith("Bc4") or fmt == "R8Unorm":
        return 1
    if fmt.startswith("Bc5") or fmt == "R8G8Unorm":
        return 2
    return 4


class Recording:
    """A folder the recorder wrote: each texture by (hash, format, width, height)."""

    def __init__(self, folder):
        if not os.path.isdir(folder):
            raise SystemExit(f"No recording folder at {folder}")
        self.folder = folder
        self.files = {}
        for name in os.listdir(folder):
            m = NAME.match(name)
            if m:
                key = (m[1], m[2], int(m[3]), int(m[4]))
                # One texture's first layer is the one a catalog entry knows; later layers are their own hashes.
                self.files.setdefault(key, (name, int(m[5]), int(m[6])))

    def find(self, ref):
        """The file name, levels and layer of a texture a recipe names, or None (also for one the recipe has no
        hash for yet: "hash": null, a texture known to exist but not recorded)."""
        if not ref.get("hash"):
            return None
        return self.files.get((ref["hash"].upper(), ref["format"], ref["width"], ref["height"]))

    def read(self, ref):
        found = self.find(ref)
        if found is None:
            return None
        with open(os.path.join(self.folder, found[0]), "rb") as f:
            return f.read()


def decode(fmt, width, height, data):
    """The picture as an (height, width, channels) uint8 array: R, G, B, A order (only the channels that mean something)."""
    import texture2ddecoder as t2d

    if fmt not in BLOCK:
        raise ValueError(f"format {fmt} is not one this tool knows")
    bw, bh, size = BLOCK[fmt]
    if fmt.startswith("Astc"):
        # Rows of 16-byte blocks need no padding; the decoder gives the picture at its own size.
        bgra = np.frombuffer(t2d.decode_astc(data, width, height, bw, bh), np.uint8).reshape(height, width, 4)
        return np.ascontiguousarray(bgra[:, :, [2, 1, 0, 3]])
    if bw == 4:
        pw, ph = (width + 3) // 4 * 4, (height + 3) // 4 * 4
        stride = (width + 3) // 4 * size
        if stride % 4:
            # Rows padded to four bytes: never for BC (8 or 16 bytes a block), kept for completeness.
            rows = np.frombuffer(data, np.uint8).reshape(ph // 4, (stride + 3) & ~3)[:, :stride]
            data = rows.tobytes()
        decoder = {"Bc1": t2d.decode_bc1, "Bc2": getattr(t2d, "decode_bc2", t2d.decode_bc3), "Bc3": t2d.decode_bc3,
                   "Bc4": t2d.decode_bc4, "Bc5": t2d.decode_bc5, "Bc7": t2d.decode_bc7}[fmt[:3]]
        bgra = np.frombuffer(decoder(data, pw, ph), np.uint8).reshape(ph, pw, 4)[:height, :width]
        rgba = bgra[:, :, [2, 1, 0, 3]]
        return np.ascontiguousarray(rgba[:, :, :channels_of(fmt)])
    stride = (width * size + 3) & ~3
    rows = np.frombuffer(data, np.uint8)[:stride * height].reshape(height, stride)[:, :width * size]
    pixels = rows.reshape(height, width, size)
    if fmt.startswith("B8G8R8A8"):
        pixels = pixels[:, :, [2, 1, 0, 3]]
    return np.ascontiguousarray(pixels)


def _bc4_block(values):
    """Sixteen values to one BC4 block, the first end higher (eight steps), as RyuLinguine's encoder does."""
    high, low = int(values.max()), int(values.min())
    if high == low:
        low = max(0, high - 1)
    if high > low:
        palette = [high, low] + [((7 - i) * high + i * low) // 7 for i in range(1, 7)]
    else:
        palette = [high, low] + [((5 - i) * high + i * low) // 5 for i in range(1, 5)] + [0, 255]
    index = np.abs(values.reshape(16, 1).astype(int) - np.array(palette).reshape(1, 8)).argmin(1)
    bits = 0
    for i, k in enumerate(index):
        bits |= int(k) << (3 * i)
    return bytes([high, low]) + bits.to_bytes(6, "little")


_BC7_WEIGHTS = np.array([0, 4, 9, 13, 17, 21, 26, 30, 34, 38, 43, 47, 51, 55, 60, 64])


def _bc7_palette(ends):
    """The sixteen colours of a BC7 mode 6 block from its two 8-bit RGBA ends, as the decoder makes them."""
    e0, e1 = ends[0].astype(int), ends[1].astype(int)
    return ((64 - _BC7_WEIGHTS[:, None]) * e0[None] + _BC7_WEIGHTS[:, None] * e1[None] + 32) >> 6


def _bc7_quantize(end):
    """An RGBA end to 7 bits a channel and a P bit shared by its channels: the pair nearest the end."""
    best = None
    for p in (0, 1):
        q = np.clip(np.round((end - p) / 2), 0, 127).astype(int)
        error = float(((q * 2 + p - end) ** 2).sum())
        if best is None or error < best[0]:
            best = (error, q, p)
    return best[1], best[2]


def _bc7_fit(pixels, e0, e1):
    """Quantized ends, indices and error for a block whose ends are (about) e0 and e1."""
    q0, p0 = _bc7_quantize(e0)
    q1, p1 = _bc7_quantize(e1)
    palette = _bc7_palette(np.array([q0 * 2 + p0, q1 * 2 + p1]))
    distance = ((pixels[:, None, :] - palette[None, :, :]) ** 2).sum(2)
    index = distance.argmin(1)
    return (q0, p0, q1, p1, index), float(distance[np.arange(16), index].sum())


def _bc7_block(values):
    """Sixteen RGBA pixels to one BC7 block in mode 6 (one subset, 7-bit ends with a P bit each, 4-bit indices):
    ends along the colours' main axis, then refined once by least squares; the same bytes every time."""
    pixels = values.reshape(16, 4).astype(float)
    mean = pixels.mean(0)
    centred = pixels - mean
    axis = np.linalg.eigh(centred.T @ centred)[1][:, -1]
    if axis.sum() < 0:
        axis = -axis
    t = centred @ axis
    fit, error = _bc7_fit(pixels, mean + t.min() * axis, mean + t.max() * axis)
    # One least-squares pass: the ends that best give the pixels for the indices just chosen.
    w = _BC7_WEIGHTS[fit[4]] / 64.0
    a = np.stack([1 - w, w], 1)
    if np.linalg.matrix_rank(a) == 2:
        ends = np.linalg.lstsq(a, pixels, rcond=None)[0]
        fit2, error2 = _bc7_fit(pixels, np.clip(ends[0], 0, 255), np.clip(ends[1], 0, 255))
        if error2 < error:
            fit = fit2
    q0, p0, q1, p1, index = fit
    if index[0] >= 8:
        # The first index keeps only three bits (its top bit is taken as 0): swap the ends to make it so.
        q0, p0, q1, p1, index = q1, p1, q0, p0, 15 - index
    bits, at = 1 << 6, 7
    for c in range(4):
        for q in (q0, q1):
            bits |= int(q[c]) << at
            at += 7
    bits |= p0 << at
    bits |= p1 << (at + 1)
    at += 2
    for i, k in enumerate(index):
        bits |= int(k) << at
        at += 3 if i == 0 else 4
    return bits.to_bytes(16, "little")


def encode(fmt, width, height, data, picture, touched):
    """The stored bytes with the picture written back: for BC4/BC5 and ASTC only the touched blocks (`touched`,
    one flag a block) are made again (the rest stay byte for byte as they were); for uncompressed formats, every
    pixel."""
    if fmt not in ENCODABLE:
        raise ValueError(f"cannot draw in {fmt}: only whole blocks can be moved in it")
    out = bytearray(data)
    bw, bh, size = BLOCK[fmt]
    if fmt.startswith("Astc"):
        # The whole picture through ARM's astcenc (thorough, one thread: the same bytes every time), then only
        # the touched blocks taken from it; every other block stays byte for byte as it was.
        import astc_encoder as astc

        profile = astc.ASTCProfile.LDR_SRGB if fmt.endswith("Srgb") else astc.ASTCProfile.LDR
        context = astc.ASTCContext(astc.ASTCConfig(profile, bw, bh, 1, astc.ASTCQualityPreset.THOROUGH))
        image = astc.ASTCImage(astc.ASTCType.U8, width, height, 1, np.ascontiguousarray(picture, np.uint8).tobytes())
        fresh = context.compress(image, astc.ASTCSwizzle.from_str("RGBA"))
        stride = (width + bw - 1) // bw * size
        for by, bx in zip(*np.nonzero(touched)):
            offset = by * stride + bx * size
            out[offset:offset + size] = fresh[offset:offset + size]
        return bytes(out)
    if fmt.startswith("Bc7"):
        # BC7 in mode 6, the touched blocks only (an sRGB texture's stored values are encoded as they decode).
        wide = (width + 3) // 4
        for by, bx in zip(*np.nonzero(touched)):
            values = np.zeros((4, 4, 4), np.uint8)
            part = picture[by * 4:by * 4 + 4, bx * 4:bx * 4 + 4, :4]
            values[:part.shape[0], :part.shape[1]] = part
            if part.shape[0] < 4:
                values[part.shape[0]:, :] = values[part.shape[0] - 1, :]
            if part.shape[1] < 4:
                values[:, part.shape[1]:] = values[:, part.shape[1] - 1:part.shape[1]]
            offset = (by * wide + bx) * 16
            out[offset:offset + 16] = _bc7_block(values)
        return bytes(out)
    if is_block(fmt):
        wide = (width + 3) // 4
        stride = (wide * size + 3) & ~3
        chans = channels_of(fmt)
        for by, bx in zip(*np.nonzero(touched)):
            for c in range(chans):
                values = np.zeros((4, 4), np.uint8)
                part = picture[by * 4:by * 4 + 4, bx * 4:bx * 4 + 4, c]
                values[:part.shape[0], :part.shape[1]] = part
                # Edge blocks past the picture repeat its last row and column, as the engine's encoder does.
                if part.shape[0] < 4:
                    values[part.shape[0]:, :] = values[part.shape[0] - 1, :]
                if part.shape[1] < 4:
                    values[:, part.shape[1]:] = values[:, part.shape[1] - 1:part.shape[1]]
                offset = by * stride + bx * size + c * 8
                out[offset:offset + 8] = _bc4_block(values)
        return bytes(out)
    stride = (width * size + 3) & ~3
    pixels = picture
    if fmt.startswith("B8G8R8A8"):
        pixels = pixels[:, :, [2, 1, 0, 3]]
    for y in range(height):
        out[y * stride:y * stride + width * size] = pixels[y].astype(np.uint8).tobytes()
    return bytes(out)


def overlap(a, b):
    """Whether two areas (x, y, w, h) share a pixel."""
    return a[0] < b[0] + b[2] and b[0] < a[0] + a[2] and a[1] < b[1] + b[3] and b[1] < a[1] + a[3]


def check_move(fmt, width, height, rect, to):
    """ValueError unless a block move's two areas are on block edges, inside the texture's blocks (an edge block
    reaching past the picture counts as inside) and apart; otherwise a row would run on into the next one."""
    bw, bh, _ = BLOCK[fmt]
    x, y, w, h = rect
    tx, ty = to
    if any(v % bw for v in (x, w, tx)) or any(v % bh for v in (y, h, ty)):
        raise ValueError(f"block swap {rect} -> {to} is not on {bw}x{bh}-pixel block edges")
    right, bottom = (width + bw - 1) // bw * bw, (height + bh - 1) // bh * bh
    if w <= 0 or h <= 0:
        raise ValueError(f"block swap {rect} -> {to} has no area")
    for ax, ay in ((x, y), (tx, ty)):
        if ax < 0 or ay < 0 or ax + w > right or ay + h > bottom:
            raise ValueError(f"block swap {rect} -> {to}: the area at {ax},{ay} ({w}x{h}) reaches past the "
                             f"{width}x{height} texture")
    if overlap((x, y, w, h), (tx, ty, w, h)):
        raise ValueError(f"block swap {rect} -> {to}: the two areas overlap")


def move_blocks(fmt, width, height, data, rect, to):
    """Exchanges two areas of whole blocks in stored bytes, any format: the engine's swaps without its format limit."""
    bw, bh, size = BLOCK[fmt]
    x, y, w, h = rect
    tx, ty = to
    check_move(fmt, width, height, rect, to)
    wide = (width + bw - 1) // bw
    stride = (wide * size + 3) & ~3
    out = bytearray(data)
    for row in range(h // bh):
        a = (y // bh + row) * stride + (x // bw) * size
        b = (ty // bh + row) * stride + (tx // bw) * size
        n = (w // bw) * size
        out[a:a + n], out[b:b + n] = data[b:b + n], data[a:a + n]
    return bytes(out)


def xxh64(data):
    import xxhash

    return xxhash.xxh64_hexdigest(data).upper()

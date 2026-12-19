#!/usr/bin/env python3
"""PreToolUse hook for the Read tool.

Blocks Claude from opening an image that is too big to view (which errors the
request) and tells it to make a preview with photo-prep instead.

Standard library only: image dimensions are read from the file header, so no
Pillow is needed and the check is fast. Fails open: any error lets the Read go
through.

Limits (override with environment variables):
  CMS_IMG_MAX_MB  default 3.5   (file size Claude can safely view)
  CMS_IMG_MAX_PX  default 2000  (longest side Claude can safely view)
"""

import json
import os
import struct
import sys

IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp", ".gif", ".bmp", ".tif", ".tiff"}
HEADER_BYTES = 512 * 1024  # enough to reach the JPEG SOF marker past big EXIF blocks


def _jpeg_size(f):
    f.seek(2)
    while True:
        b = f.read(1)
        while b and b != b"\xff":
            b = f.read(1)
        while b == b"\xff":
            b = f.read(1)
        if not b:
            return None
        marker = b[0]
        if marker in (0xD8, 0x01) or 0xD0 <= marker <= 0xD7:
            continue  # markers without a length field
        seg = f.read(2)
        if len(seg) < 2:
            return None
        length = struct.unpack(">H", seg)[0]
        if 0xC0 <= marker <= 0xCF and marker not in (0xC4, 0xC8, 0xCC):
            data = f.read(5)
            if len(data) < 5:
                return None
            h, w = struct.unpack(">HH", data[1:5])
            return w, h
        if f.tell() > HEADER_BYTES * 64:  # give up on pathological files
            return None
        f.seek(length - 2, 1)


def _tiff_size(head):
    endian = "<" if head[:2] == b"II" else ">"
    ifd = struct.unpack(endian + "I", head[4:8])[0]
    if ifd + 2 > len(head):
        return None
    count = struct.unpack(endian + "H", head[ifd:ifd + 2])[0]
    w = h = None
    for i in range(count):
        e = ifd + 2 + i * 12
        if e + 12 > len(head):
            break
        tag, typ = struct.unpack(endian + "HH", head[e:e + 4])
        fmt = endian + ("H" if typ == 3 else "I")
        val = struct.unpack(fmt, head[e + 8:e + 8 + struct.calcsize(fmt)])[0]
        if tag == 256:
            w = val
        elif tag == 257:
            h = val
    return (w, h) if w and h else None


def image_size(path):
    """Return (width, height) from the file header, or None if unknown."""
    with open(path, "rb") as f:
        head = f.read(64)
        if head[:8] == b"\x89PNG\r\n\x1a\n":
            return struct.unpack(">II", head[16:24])
        if head[:6] in (b"GIF87a", b"GIF89a"):
            return struct.unpack("<HH", head[6:10])
        if head[:2] == b"BM":
            w, h = struct.unpack("<ii", head[18:26])
            return w, abs(h)
        if head[:4] == b"RIFF" and head[8:12] == b"WEBP":
            chunk = head[12:16]
            if chunk == b"VP8 ":
                w, h = struct.unpack("<HH", head[26:30])
                return w & 0x3FFF, h & 0x3FFF
            if chunk == b"VP8L":
                b = head[21:25]
                w = 1 + (((b[1] & 0x3F) << 8) | b[0])
                h = 1 + (((b[3] & 0x0F) << 10) | (b[2] << 2) | ((b[1] & 0xC0) >> 6))
                return w, h
            if chunk == b"VP8X":
                w = 1 + int.from_bytes(head[24:27], "little")
                h = 1 + int.from_bytes(head[27:30], "little")
                return w, h
            return None
        if head[:4] in (b"II*\x00", b"MM\x00*"):
            f.seek(0)
            return _tiff_size(f.read(HEADER_BYTES))
        if head[:2] == b"\xff\xd8":
            return _jpeg_size(f)
    return None


def main():
    raw = sys.stdin.read()
    if not raw:
        return 0
    data = json.loads(raw)
    path = (data.get("tool_input") or {}).get("file_path")
    if not path:
        return 0
    if os.path.splitext(path)[1].lower() not in IMAGE_EXTS:
        return 0
    if not os.path.isabs(path) and data.get("cwd"):
        path = os.path.join(data["cwd"], path)
    if not os.path.isfile(path):
        return 0

    max_mb = float(os.environ.get("CMS_IMG_MAX_MB") or 3.5)
    max_px = int(os.environ.get("CMS_IMG_MAX_PX") or 2000)

    size = os.path.getsize(path)
    try:
        dims = image_size(path)
    except Exception:
        dims = None  # unknown or corrupt header: fall back to the size check only
    w, h = dims if dims else (0, 0)

    if size > max_mb * 1024 * 1024 or w > max_px or h > max_px:
        dim_text = f"{w}x{h} px, " if w else ""
        mb = round(size / (1024 * 1024), 1)
        sys.stderr.write(
            f"Blocked: '{path}' is too big to view ({dim_text}{mb} MB; limit {max_px} px / {max_mb} MB). "
            "Don't open original images directly. Use the photo-prep skill: run prep_images.py with "
            "--previews (or --previews-only for viewing only) and Read the files in _previews/ or the "
            "_contact-sheet-*.jpg files instead.\n"
        )
        return 2
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except SystemExit:
        raise
    except Exception:
        sys.exit(0)  # fail open

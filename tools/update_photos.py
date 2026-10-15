"""
Update the website's photo album from the photos/ folder.

What it does (run it via update-photos.bat after adding/removing photos):
  1. Backs up any photo it is about to clean into photos_original/ (never uploaded).
  2. Removes hidden data (GPS location, camera info, etc.) from each photo IN PLACE.
     The image itself is NOT resized or re-compressed - the picture stays byte-for-byte
     the same quality. Only the metadata blocks are taken out.
  3. Writes js/photos.js - the list the website reads to build the album.

Order rules (based on file names in photos/):
  - main.jpg / main.png      -> the big photo at the top of the page (not in the album)
  - 01.jpg, 02.jpg, 05a.jpg  -> album in number order (05a comes after 05, before 06)
  - any other name           -> added at the end of the album (sorted by name)

Uses only the Python standard library - nothing to install.
"""

import json
import os
import re
import shutil
import struct
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PHOTOS_DIR = os.path.join(ROOT, "photos")
BACKUP_DIR = os.path.join(ROOT, "photos_original")
OUTPUT_JS = os.path.join(ROOT, "js", "photos.js")

SUPPORTED = {".jpg", ".jpeg", ".png", ".webp"}
UNSUPPORTED_HINTS = {
    ".heic": "iPhone HEIC photos don't open in most browsers - export it as JPG (Most Compatible) and add that instead.",
    ".heif": "HEIF photos don't open in most browsers - export it as JPG and add that instead.",
}


# --------------------------------------------------------------------------- JPEG

# Segments that only carry metadata and are safe to drop:
#   APP1  (0xE1) - EXIF (incl. GPS) and XMP
#   APP13 (0xED) - Photoshop / IPTC
#   COM   (0xFE) - comments
# APP2 is kept when it holds the ICC colour profile (keeps colours exact),
# but dropped when it is MPF (extra embedded images such as iPhone HDR maps).
DROP_MARKERS = {0xE1, 0xED, 0xFE}
SOF_MARKERS = set(range(0xC0, 0xD0)) - {0xC4, 0xC8, 0xCC}


def _exif_orientation(payload):
    """Return the EXIF orientation value (1-8) from an APP1 payload, or None."""
    if not payload.startswith(b"Exif\x00\x00"):
        return None
    tiff = payload[6:]
    if len(tiff) < 8:
        return None
    endian = "<" if tiff[:2] == b"II" else ">"
    try:
        ifd = struct.unpack(endian + "I", tiff[4:8])[0]
        count = struct.unpack(endian + "H", tiff[ifd:ifd + 2])[0]
        for i in range(count):
            entry = tiff[ifd + 2 + i * 12: ifd + 14 + i * 12]
            tag = struct.unpack(endian + "H", entry[:2])[0]
            if tag == 0x0112:
                return struct.unpack(endian + "H", entry[8:10])[0]
    except struct.error:
        return None
    return None


def _orientation_segment(value):
    """A tiny EXIF block holding only the orientation (no location, no camera info)."""
    tiff = b"MM\x00\x2a" + struct.pack(">I", 8)
    tiff += struct.pack(">H", 1)                                # 1 entry
    tiff += struct.pack(">HHI", 0x0112, 3, 1) + struct.pack(">HH", value, 0)
    tiff += struct.pack(">I", 0)                                # no next IFD
    payload = b"Exif\x00\x00" + tiff
    return b"\xff\xe1" + struct.pack(">H", len(payload) + 2) + payload


def clean_jpeg(data):
    """Return (cleaned_bytes, width, height, changed)."""
    if data[:2] != b"\xff\xd8":
        raise ValueError("not a JPEG file")
    out = bytearray(b"\xff\xd8")
    pos, changed = 2, False
    width = height = None
    orientation = None
    inserted_orientation = False

    while pos < len(data):
        if data[pos] != 0xFF:
            raise ValueError("broken JPEG structure")
        marker = data[pos + 1]
        if marker == 0xFF:                       # padding byte
            pos += 1
            continue
        if marker == 0xD9:                       # end of image
            out += b"\xff\xd9"
            pos += 2
            break
        if 0xD0 <= marker <= 0xD7 or marker == 0x01:
            out += data[pos:pos + 2]
            pos += 2
            continue

        length = struct.unpack(">H", data[pos + 2:pos + 4])[0]
        segment = data[pos:pos + 2 + length]
        payload = data[pos + 4:pos + 2 + length]

        if marker == 0xE1:
            found = _exif_orientation(payload)
            if found:
                orientation = found
        if marker in SOF_MARKERS:
            height, width = struct.unpack(">HH", payload[1:5])

        drop = marker in DROP_MARKERS or (marker == 0xE2 and payload.startswith(b"MPF\x00"))
        if drop:
            changed = True
        else:
            # keep the photo upright: re-add only the orientation, right before the image data
            if marker == 0xDA and orientation not in (None, 1) and not inserted_orientation:
                out += _orientation_segment(orientation)
                inserted_orientation = True
            out += segment
        pos += 2 + length

        if marker == 0xDA:                       # start of scan: copy compressed image data
            start = pos
            while pos < len(data) - 1:
                if data[pos] == 0xFF:
                    nxt = data[pos + 1]
                    if nxt == 0x00 or 0xD0 <= nxt <= 0xD7 or nxt == 0xFF:
                        pos += 1 if nxt == 0xFF else 2
                        continue
                    break                         # a real marker (next scan, tables or EOI)
                pos += 1
            out += data[start:pos]

    if pos < len(data):                          # extra images glued after the main one
        changed = True
    if orientation in (5, 6, 7, 8) and width and height:
        width, height = height, width
    return bytes(out), width, height, changed


# ---------------------------------------------------------------------------- PNG

PNG_DROP = {b"eXIf", b"tEXt", b"zTXt", b"iTXt", b"tIME"}


def clean_png(data):
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("not a PNG file")
    out = bytearray(data[:8])
    pos, changed = 8, False
    width = height = None
    while pos < len(data):
        length = struct.unpack(">I", data[pos:pos + 4])[0]
        ctype = data[pos + 4:pos + 8]
        chunk = data[pos:pos + 12 + length]
        if ctype == b"IHDR":
            width, height = struct.unpack(">II", data[pos + 8:pos + 16])
        if ctype in PNG_DROP:
            changed = True
        else:
            out += chunk
        pos += 12 + length
        if ctype == b"IEND":
            break
    return bytes(out), width, height, changed


# --------------------------------------------------------------------------- WEBP

def clean_webp(data):
    if data[:4] != b"RIFF" or data[8:12] != b"WEBP":
        raise ValueError("not a WebP file")
    chunks, pos, changed = [], 12, False
    width = height = None
    while pos + 8 <= len(data):
        ctype = data[pos:pos + 4]
        size = struct.unpack("<I", data[pos + 4:pos + 8])[0]
        body = data[pos + 8:pos + 8 + size]
        pos += 8 + size + (size & 1)
        if ctype in (b"EXIF", b"XMP "):
            changed = True
            continue
        if ctype == b"VP8X":
            body = bytes([body[0] & ~0x0C]) + body[1:]          # clear EXIF/XMP flags
            width = 1 + int.from_bytes(body[4:7], "little")
            height = 1 + int.from_bytes(body[7:10], "little")
        elif ctype == b"VP8 " and width is None:
            width, height = (v & 0x3FFF for v in struct.unpack("<HH", body[6:10]))
        elif ctype == b"VP8L" and width is None:
            bits = int.from_bytes(body[1:5], "little")
            width, height = (bits & 0x3FFF) + 1, ((bits >> 14) & 0x3FFF) + 1
        chunks.append(ctype + struct.pack("<I", len(body)) + body + (b"\x00" if len(body) & 1 else b""))
    payload = b"WEBP" + b"".join(chunks)
    return b"RIFF" + struct.pack("<I", len(payload)) + payload, width, height, changed


CLEANERS = {".jpg": clean_jpeg, ".jpeg": clean_jpeg, ".png": clean_png, ".webp": clean_webp}


# ------------------------------------------------------------------------ helpers

def sort_key(name):
    stem = os.path.splitext(name)[0].lower()
    match = re.match(r"^(\d+)(.*)$", stem)
    if match:
        return (0, int(match.group(1)), match.group(2), name.lower())
    return (1, 0, "", name.lower())


def backup(name, data):
    os.makedirs(BACKUP_DIR, exist_ok=True)
    target = os.path.join(BACKUP_DIR, name)
    if os.path.exists(target):
        with open(target, "rb") as f:
            if f.read() == data:
                return
        stem, ext = os.path.splitext(name)
        n = 2
        while os.path.exists(os.path.join(BACKUP_DIR, f"{stem}_{n}{ext}")):
            n += 1
        target = os.path.join(BACKUP_DIR, f"{stem}_{n}{ext}")
    with open(target, "wb") as f:
        f.write(data)


def previous_album():
    try:
        with open(OUTPUT_JS, encoding="utf-8") as f:
            text = f.read()
        data = json.loads(text[text.index("{"):text.rindex("}") + 1])
        return {p["src"] for p in data.get("album", [])}
    except (OSError, ValueError, KeyError):
        return set()


def main():
    if not os.path.isdir(PHOTOS_DIR):
        print(f"Can't find the photos folder: {PHOTOS_DIR}")
        return 1

    main_photo, album, cleaned, skipped = None, [], [], []
    for name in sorted(os.listdir(PHOTOS_DIR), key=sort_key):
        path = os.path.join(PHOTOS_DIR, name)
        if not os.path.isfile(path) or name.startswith("."):
            continue
        ext = os.path.splitext(name)[1].lower()
        if ext not in SUPPORTED:
            skipped.append((name, UNSUPPORTED_HINTS.get(ext, "not a photo type the website can show (use JPG or PNG).")))
            continue

        with open(path, "rb") as f:
            data = f.read()
        try:
            new_data, width, height, changed = CLEANERS[ext](data)
        except (ValueError, struct.error, IndexError) as err:
            skipped.append((name, f"couldn't read it ({err})."))
            continue

        if changed:
            backup(name, data)
            with open(path, "wb") as f:
                f.write(new_data)
            cleaned.append(name)

        entry = {"src": f"photos/{name}", "w": width, "h": height}
        if os.path.splitext(name)[0].lower() == "main":
            main_photo = entry
        else:
            album.append(entry)

    before = previous_album()
    after = {p["src"] for p in album}

    os.makedirs(os.path.dirname(OUTPUT_JS), exist_ok=True)
    with open(OUTPUT_JS, "w", encoding="utf-8", newline="\n") as f:
        f.write("/* AUTO-GENERATED by update-photos.bat - do not edit by hand.\n"
                "   Add, remove or rename photos in the photos/ folder and run the script again. */\n")
        f.write("window.PHOTOS = ")
        json.dump({"main": main_photo, "album": album}, f, indent=2)
        f.write(";\n")

    print()
    print("  Photo album updated")
    print("  -------------------")
    print(f"  Main photo     : {main_photo['src'].split('/')[-1] if main_photo else 'NOT FOUND - name one photo main.jpg or main.png'}")
    print(f"  Album photos   : {len(album)}")
    if before:
        print(f"  New            : {len(after - before)}")
        print(f"  Removed        : {len(before - after)}")
    print(f"  Location/hidden data removed from : {len(cleaned)} photo(s)"
          + (f"  (originals backed up in photos_original/)" if cleaned else ""))
    for name, reason in skipped:
        print(f"  SKIPPED {name}: {reason}")
    print()
    print("  Next: commit and push to GitHub to put the changes online.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

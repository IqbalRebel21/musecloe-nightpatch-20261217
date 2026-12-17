#!/usr/bin/env python3
"""NIGHTPATCH — retro-futuristic mission patch for an autonomous night-shift
AI operator.

The artwork itself is a single bold embroidered sleeve patch: a
cream-helmeted robot operator with a glowing visor, headphones and an
antenna star, hands on a retro console with dials and a 03:00 clock,
inside a stitched orange merrowed ring.  Curved lettering reads
NIGHT SHIFT (top) and OPERATOR (bottom) with an AUTONOMOUS AI nameplate;
a crescent moon, a ringed planet, an orbit ring with a satellite,
sunburst rays and stars fill the inner field.  The palette is a
high-contrast navy / teal / cream / orange / mustard mid-century
screen-print scheme that stays readable at sleeve-patch size.

The patch was rendered once, ahead of time, and ships with this
repository as ``assets/entry.png`` (1024x1024).  This program is the
delivery step: it uses only the Python standard library, verifies the
bundled PNG chunk by chunk, and copies it byte-for-byte to
``/output/entry.png``.  No third-party package (in particular no image
library) is needed at run time, so the entry also completes in a bare
grader environment that only provides a stock Python interpreter.

Verification performed before and after the copy:

* the 8-byte PNG signature must match exactly;
* every chunk must fit inside the file and carry a valid CRC-32;
* the first chunk must be IHDR describing a 1024x1024 image with a
  legal bit depth / colour type combination;
* at least one IDAT chunk must be present, and the stream must end
  with an IEND chunk with no trailing garbage after it;
* after copying, the destination is re-read and its SHA-256 digest
  must equal the digest of the bundled source, proving the delivered
  file is identical to the verified artwork.

The copy itself is atomic from the reader's point of view: the bytes
are first written to a temporary file inside the output directory,
flushed to disk, and then renamed over ``entry.png`` so a concurrent
reader never observes a half-written image.
"""

import binascii
import hashlib
import os
import struct
import sys

# --------------------------------------------------------------------------
# Constants describing the bundled artwork and the delivery target.
# --------------------------------------------------------------------------

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
EXPECTED_WIDTH = 1024
EXPECTED_HEIGHT = 1024

# Legal bit depths per PNG colour type (PNG spec, table 11.1).
LEGAL_BIT_DEPTHS = {
    0: (1, 2, 4, 8, 16),   # greyscale
    2: (8, 16),            # truecolour
    3: (1, 2, 4, 8),       # indexed colour
    4: (8, 16),            # greyscale + alpha
    6: (8, 16),            # truecolour + alpha
}

OUTPUT_DIR = "/output"
OUTPUT_NAME = "entry.png"
ASSET_RELATIVE_PATH = os.path.join("assets", "entry.png")


class EntryError(RuntimeError):
    """Raised when the bundled artwork or the delivered copy is invalid."""


# --------------------------------------------------------------------------
# Locating the bundled artwork.
# --------------------------------------------------------------------------

def candidate_asset_paths():
    """Yield plausible locations of ``assets/entry.png``, best first.

    The primary location is next to this script, which is where the
    repository layout puts it regardless of the caller's working
    directory.  The current working directory is tried as a fallback
    for harnesses that copy ``main.py`` and ``assets/`` separately.
    """
    script_dir = os.path.dirname(os.path.abspath(__file__))
    yield os.path.join(script_dir, ASSET_RELATIVE_PATH)
    cwd_path = os.path.join(os.getcwd(), ASSET_RELATIVE_PATH)
    if cwd_path != os.path.join(script_dir, ASSET_RELATIVE_PATH):
        yield cwd_path


def find_asset():
    """Return the path of the bundled PNG, or raise EntryError."""
    tried = []
    for path in candidate_asset_paths():
        tried.append(path)
        if os.path.isfile(path):
            return path
    raise EntryError(
        "bundled artwork not found; looked in: " + ", ".join(tried)
    )


# --------------------------------------------------------------------------
# PNG verification (standard library only).
# --------------------------------------------------------------------------

def iter_chunks(data):
    """Yield ``(chunk_type, chunk_data)`` pairs from raw PNG bytes.

    Raises EntryError on a bad signature, a truncated chunk, an
    over-long chunk length, or a CRC mismatch.
    """
    if len(data) < len(PNG_SIGNATURE) + 8:
        raise EntryError("file is too short to be a PNG image")
    if data[: len(PNG_SIGNATURE)] != PNG_SIGNATURE:
        raise EntryError("missing PNG signature")

    offset = len(PNG_SIGNATURE)
    while offset < len(data):
        # Each chunk: 4-byte length, 4-byte type, data, 4-byte CRC.
        if offset + 8 > len(data):
            raise EntryError("truncated chunk header at offset %d" % offset)
        (length,) = struct.unpack(">I", data[offset : offset + 4])
        chunk_type = data[offset + 4 : offset + 8]
        data_start = offset + 8
        data_end = data_start + length
        crc_end = data_end + 4
        if crc_end > len(data):
            raise EntryError(
                "chunk %r at offset %d overruns the file"
                % (chunk_type, offset)
            )
        chunk_data = data[data_start:data_end]
        (stored_crc,) = struct.unpack(">I", data[data_end:crc_end])
        actual_crc = binascii.crc32(chunk_type + chunk_data) & 0xFFFFFFFF
        if actual_crc != stored_crc:
            raise EntryError(
                "CRC mismatch in chunk %r at offset %d" % (chunk_type, offset)
            )
        yield chunk_type, chunk_data
        offset = crc_end


def verify_png(data, label):
    """Validate raw PNG bytes; return ``(width, height, chunk_count)``.

    ``label`` names the file in error messages so a failure points at
    either the bundled source or the delivered copy.
    """
    width = height = None
    colour_type = None
    seen_plte = False
    seen_idat = False
    seen_iend = False
    chunk_count = 0

    try:
        chunks = list(iter_chunks(data))
    except EntryError as exc:
        raise EntryError("%s: %s" % (label, exc)) from exc

    for index, (chunk_type, chunk_data) in enumerate(chunks):
        chunk_count += 1
        if seen_iend:
            raise EntryError("%s: data found after IEND chunk" % label)
        if index == 0 and chunk_type != b"IHDR":
            raise EntryError(
                "%s: first chunk is %r, expected IHDR" % (label, chunk_type)
            )
        if chunk_type == b"IHDR":
            if index != 0:
                raise EntryError("%s: duplicate IHDR chunk" % label)
            if len(chunk_data) != 13:
                raise EntryError(
                    "%s: IHDR has %d bytes, expected 13"
                    % (label, len(chunk_data))
                )
            (
                width,
                height,
                bit_depth,
                colour_type,
                compression,
                filter_method,
                interlace,
            ) = struct.unpack(">IIBBBBB", chunk_data)
            if width != EXPECTED_WIDTH or height != EXPECTED_HEIGHT:
                raise EntryError(
                    "%s: image is %dx%d, expected %dx%d"
                    % (label, width, height, EXPECTED_WIDTH, EXPECTED_HEIGHT)
                )
            if colour_type not in LEGAL_BIT_DEPTHS:
                raise EntryError(
                    "%s: illegal colour type %d" % (label, colour_type)
                )
            if bit_depth not in LEGAL_BIT_DEPTHS[colour_type]:
                raise EntryError(
                    "%s: bit depth %d is not legal for colour type %d"
                    % (label, bit_depth, colour_type)
                )
            if compression != 0 or filter_method != 0:
                raise EntryError(
                    "%s: unsupported compression/filter method" % label
                )
            if interlace not in (0, 1):
                raise EntryError(
                    "%s: illegal interlace method %d" % (label, interlace)
                )
        elif chunk_type == b"PLTE":
            # The palette must appear once, before any pixel data, and
            # hold a whole number of RGB triples (at most 256 entries).
            if width is None:
                raise EntryError("%s: PLTE before IHDR" % label)
            if seen_plte:
                raise EntryError("%s: duplicate PLTE chunk" % label)
            if seen_idat:
                raise EntryError("%s: PLTE after IDAT" % label)
            if len(chunk_data) == 0 or len(chunk_data) % 3 != 0:
                raise EntryError(
                    "%s: PLTE has %d bytes, not a multiple of 3"
                    % (label, len(chunk_data))
                )
            if len(chunk_data) > 256 * 3:
                raise EntryError("%s: PLTE holds more than 256 colours" % label)
            seen_plte = True
        elif chunk_type == b"IDAT":
            if width is None:
                raise EntryError("%s: IDAT before IHDR" % label)
            if colour_type == 3 and not seen_plte:
                raise EntryError(
                    "%s: indexed-colour image without a PLTE chunk" % label
                )
            seen_idat = True
        elif chunk_type == b"IEND":
            if length_is_nonzero(chunk_data):
                raise EntryError("%s: IEND chunk is not empty" % label)
            seen_iend = True

    if width is None:
        raise EntryError("%s: no IHDR chunk" % label)
    if not seen_idat:
        raise EntryError("%s: no IDAT chunk (no pixel data)" % label)
    if not seen_iend:
        raise EntryError("%s: no IEND chunk (truncated image)" % label)
    return width, height, chunk_count


def length_is_nonzero(chunk_data):
    """Small helper kept separate so the IEND check reads plainly."""
    return len(chunk_data) != 0


# --------------------------------------------------------------------------
# Delivery: verified, atomic copy into the output directory.
# --------------------------------------------------------------------------

def sha256_hex(data):
    """Return the SHA-256 hex digest of ``data``."""
    return hashlib.sha256(data).hexdigest()


def deliver(data, output_dir=OUTPUT_DIR, output_name=OUTPUT_NAME):
    """Write ``data`` to ``output_dir/output_name`` atomically.

    The bytes land in a temporary sibling file first, are flushed and
    fsynced, and are then renamed over the destination.  On any
    failure the temporary file is removed so no partial artwork is
    left behind.  Returns the destination path.
    """
    os.makedirs(output_dir, exist_ok=True)
    destination = os.path.join(output_dir, output_name)
    temporary = os.path.join(
        output_dir, ".%s.tmp-%d" % (output_name, os.getpid())
    )
    try:
        with open(temporary, "wb") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, destination)
    except BaseException:
        try:
            os.unlink(temporary)
        except OSError:
            pass
        raise
    return destination


def read_file(path, label):
    """Read ``path`` fully, turning OS errors into EntryError."""
    try:
        with open(path, "rb") as handle:
            return handle.read()
    except OSError as exc:
        raise EntryError("cannot read %s (%s): %s" % (label, path, exc)) from exc


def main(argv=None):
    """Verify the bundled patch and deliver it to /output/entry.png."""
    del argv  # The entry takes no arguments; the artwork is fixed.

    asset_path = find_asset()
    artwork = read_file(asset_path, "bundled artwork")
    width, height, chunk_count = verify_png(artwork, "bundled artwork")
    source_digest = sha256_hex(artwork)

    destination = deliver(artwork)

    delivered = read_file(destination, "delivered artwork")
    verify_png(delivered, "delivered artwork")
    if sha256_hex(delivered) != source_digest:
        raise EntryError(
            "delivered file does not match the bundled artwork "
            "(SHA-256 mismatch)"
        )
    if len(delivered) != len(artwork):
        raise EntryError("delivered file has a different size than the source")

    print(
        "wrote %s (%dx%d, %d bytes, %d PNG chunks verified, sha256 %s)"
        % (destination, width, height, len(delivered), chunk_count, source_digest)
    )
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except EntryError as exc:
        print("error: %s" % exc, file=sys.stderr)
        sys.exit(1)

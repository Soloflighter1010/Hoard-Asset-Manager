"""Small pictures for Hoard for Blender's tests, animated ones among them, made by hand: no other program is needed."""
import base64

RED, GREEN, BLUE, BLACK = (200, 40, 40), (40, 200, 40), (40, 40, 200), (0, 0, 0)
# Two frames of 32 by 32: red and blue, then green and black
WEBP = base64.b64decode("UklGRpwAAABXRUJQVlA4WAoAAAACAAAAHwAAHwAAQU5JTQYAAAAAAAAAAABBTk1GNAAAAAAAAAAAAB8AAB8AAGQAAAJWUDhMHAAAAC8fwAcA"
                        "DzAoRwE9GPL8RwvEgsn8pSPoj+h/FGtBTk1GNAAAAAAAAAAAAB8AAB8AAGQAAABWUDhMGwAAAC8fwAcADzDIgzIo8x94EAsm85eOoD+i/1Gs"
                        "AQA=")


def gif(*frames, side: int = 32, comment: bytes = b"made by hand") -> bytes:
    """A GIF with a frame for each pair of colours: its left half, and its right."""
    colours = [c for pair in frames for c in pair]
    table = b"".join(bytes(c) for c in colours).ljust(3 * 128, b"\0")
    size = side.to_bytes(2, "little") * 2
    out = b"GIF89a" + size + bytes([0xF6, 0, 0]) + table + b"\x21\xff\x0bNETSCAPE2.0\x03\x01\0\0\0"
    if comment:
        out += b"\x21\xfe" + bytes([len(comment)]) + comment + b"\0"
    for n in range(len(frames)):
        row = bytes([2 * n]) * (side // 2) + bytes([2 * n + 1]) * (side // 2)
        # (each code a byte: the table is emptied before it grows enough to need more)
        codes = b"".join(b"\x80" + (row * side)[i:i + 120] for i in range(0, side * side, 120)) + b"\x81"
        out += b"\x21\xf9\x04\x04\x0a\0\0\0" + b"\x2c\0\0\0\0" + size + b"\0\x07"
        out += b"".join(bytes([len(codes[i:i + 255])]) + codes[i:i + 255] for i in range(0, len(codes), 255)) + b"\0"
    return out + b"\x3b"

"""Logo validation and ClamAV INSTREAM. No data leaves the chosen scanner."""

import io
import os
import socket
import struct
import warnings

from PIL import Image, UnidentifiedImageError

MAX_LOGO = 1024 * 1024


class ScanUnavailable(Exception):
    pass


class MalwareFound(Exception):
    pass


def scan(data: bytes):
    host = os.getenv("CLAMAV_HOST", "clamav")
    port = int(os.getenv("CLAMAV_PORT", "3310"))
    try:
        with socket.create_connection((host, port), timeout=10) as conn:
            conn.settimeout(10)
            conn.sendall(b"zINSTREAM\0")
            for offset in range(0, len(data), 32768):
                chunk = data[offset : offset + 32768]
                conn.sendall(struct.pack("!I", len(chunk)) + chunk)
            conn.sendall(b"\0\0\0\0")
            response = b""
            while b"\0" not in response and len(response) < 1024:
                block = conn.recv(1024)
                if not block:
                    break
                response += block
            if response == b"stream: OK\0":
                return
            if b" FOUND\0" in response:
                raise MalwareFound()
    except (OSError, ValueError):
        raise ScanUnavailable() from None
    raise ScanUnavailable()


def clean_image(data: bytes) -> bytes:
    if not 0 < len(data) <= MAX_LOGO:
        raise ValueError("Das Logo darf höchstens 1 MB groß sein.")
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(io.BytesIO(data), formats=["PNG", "JPEG", "WEBP"]) as img:
                if img.format not in {"PNG", "JPEG", "WEBP"} or getattr(img, "n_frames", 1) != 1:
                    raise ValueError("Nur statische PNG-, JPEG- oder WEBP-Bilder.")
                if img.width * img.height > 8_000_000 or min(img.size) < 1:
                    raise ValueError("Bildabmessungen zu groß.")
                img.verify()
            with Image.open(io.BytesIO(data), formats=["PNG", "JPEG", "WEBP"]) as img:
                img.thumbnail((1600, 1200))
                fresh = Image.new("RGBA", img.size)
                fresh.paste(img.convert("RGBA"))
                out = io.BytesIO()
                fresh.save(out, format="PNG", optimize=True)
                result = out.getvalue()
                if len(result) > MAX_LOGO:
                    raise ValueError("Das aufbereitete Logo ist zu groß.")
                return result
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError, Image.DecompressionBombWarning):
        raise ValueError("Ungültiges Bild.") from None

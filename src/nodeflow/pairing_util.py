"""Utility for generating pairing codes and QR codes."""

from __future__ import annotations

import random
import string
from urllib.parse import urlencode

import qrcode
from qrcode.image.pil import PilImage

def generate_pairing_code() -> str:
    """Generate a random 6-character uppercase alphanumeric code."""
    return "".join(random.choices(string.ascii_uppercase + string.digits, k=6))

def generate_qr_code(code: str, host: str, port: int) -> PilImage:
    """Generate a QR code image that redirects to the mobile app."""
    # URI format: nodeflow://connect?host=192.168.1.10&port=9843&code=XXXXXX
    uri = f"nodeflow://connect?{urlencode({'host': host, 'port': port, 'code': code})}"
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_L,
        box_size=10,
        border=4,
    )
    qr.add_data(uri)
    qr.make(fit=True)
    return qr.make_image(fill_color="black", back_color="white")

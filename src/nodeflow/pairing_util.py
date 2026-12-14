"""Utility for generating pairing codes."""

from __future__ import annotations

import random
import string


def generate_pairing_code() -> str:
    """Generate a random 6-character uppercase alphanumeric code."""
    return "".join(random.choices(string.ascii_uppercase + string.digits, k=6))

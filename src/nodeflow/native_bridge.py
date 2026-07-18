"""Optional ``nodeflow_native`` DLL (built from ``native/``)."""

from __future__ import annotations

import ctypes
import sys
from pathlib import Path


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[2]


def _candidate_library_paths() -> list[Path]:
    root = _repo_root()
    b = root / "native" / "build"
    if sys.platform.startswith("win"):
        return [
            b / "Release" / "nodeflow_native.dll",
            b / "Debug" / "nodeflow_native.dll",
            b / "nodeflow_native.dll",
        ]
    if sys.platform == "darwin":
        return [b / "libnodeflow_native.dylib"]
    return [b / "libnodeflow_native.so"]


def load_native():
    """Return an object with ``crc32(bytes) -> int``, or ``None`` if the library is missing."""
    for path in _candidate_library_paths():
        if not path.is_file():
            continue
        try:
            lib = ctypes.CDLL(str(path))
        except OSError:
            # DLL exists but cannot be loaded (missing runtime, wrong arch, etc.)
            continue
        try:
            fn = lib.nodeflow_crc32
        except AttributeError:
            # DLL loaded but doesn't export the expected symbol
            continue
        fn.argtypes = [ctypes.POINTER(ctypes.c_uint8), ctypes.c_size_t]
        fn.restype = ctypes.c_uint32

        def crc32(data: bytes, _fn=fn) -> int:
            n = len(data)
            if n == 0:
                return int(_fn(ctypes.cast(0, ctypes.POINTER(ctypes.c_uint8)), 0))
            buf = (ctypes.c_uint8 * n).from_buffer_copy(data)
            return int(_fn(buf, n))

        return type("_Native", (), {"crc32": staticmethod(crc32), "path": path})()

    return None

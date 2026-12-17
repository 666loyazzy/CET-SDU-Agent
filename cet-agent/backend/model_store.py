"""Per-installation model overrides. Never write generated values into .env."""

from __future__ import annotations

import ctypes
import json
import logging
import os
import secrets
import tempfile
from dataclasses import asdict
from pathlib import Path
from threading import RLock

from backend.config import Settings, SpeechOptions, TextModel

log = logging.getLogger(__name__)

# Persisted files can outlive the executable. Unknown channels or protocols
# cannot safely be ignored, as that would reactivate a different provider.
_PROTOCOLS = {
    "main": {"openai", "anthropic"},
    "chat": {"openai", "anthropic"},
    "writing": {"openai", "anthropic"},
    "speaking": {"openai", "anthropic"},
    "pronunciation": {"openai", "anthropic"},
    "judge": {"openai", "anthropic"},
    "memory": {"openai", "anthropic"},
    "asr": {"dashscope"},
    "tts": {"edge", "minimax"},
    "embedding": {"embeddings"},
}


def _windows_data(data: bytes, *, encrypt: bool) -> bytes:
    """Protect the complete document with current-user DPAPI, without showing UI."""

    class Blob(ctypes.Structure):
        _fields_ = [("size", ctypes.c_uint32), ("ptr", ctypes.c_void_p)]

    crypt = ctypes.WinDLL("crypt32", use_last_error=True)
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    function = crypt.CryptProtectData if encrypt else crypt.CryptUnprotectData
    function.argtypes = [
        ctypes.POINTER(Blob),
        ctypes.c_void_p,
        ctypes.c_void_p,
        ctypes.c_void_p,
        ctypes.c_void_p,
        ctypes.c_uint32,
        ctypes.POINTER(Blob),
    ]
    function.restype = ctypes.c_int
    kernel.LocalFree.argtypes = [ctypes.c_void_p]
    kernel.LocalFree.restype = ctypes.c_void_p
    buffer = ctypes.create_string_buffer(data)
    source = Blob(len(data), ctypes.addressof(buffer))
    result = Blob()
    # CRYPTPROTECT_UI_FORBIDDEN. Do not use machine-wide encryption.
    if not function(ctypes.byref(source), None, None, None, None, 1, ctypes.byref(result)):
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        return ctypes.string_at(result.ptr, result.size)
    finally:
        kernel.LocalFree(result.ptr)


def _encode(routes: dict[str, TextModel]) -> bytes:
    data = json.dumps(
        {name: {k: v for k, v in asdict(route).items() if v is not None}
         for name, route in routes.items()}, ensure_ascii=False
    ).encode()
    if os.name == "nt":
        return b"CET-W1\n" + _windows_data(data, encrypt=True)
    # Non-Windows installations use an owner-only 0600 file.
    return b"CET-P1\n" + data


def _decode(payload: bytes) -> dict[str, TextModel]:
    header, _, data = payload.partition(b"\n")
    if header == b"CET-W1" and os.name == "nt":
        data = _windows_data(data, encrypt=False)
    elif header != b"CET-P1" or os.name == "nt":
        raise ValueError("Unsupported local model configuration")
    rows = json.loads(data)
    if not isinstance(rows, dict):
        raise ValueError("Invalid model configuration")
    routes = {}
    for name, row in rows.items():
        if not isinstance(row, dict):
            raise ValueError("Invalid model configuration")
        options = row.pop("speech", None)
        if not all(isinstance(item, str) for item in row.values()):
            raise ValueError("Invalid model fields")
        if options is not None:
            if name != "tts" or not isinstance(options, dict):
                raise ValueError("Invalid speech settings")
            row["speech"] = SpeechOptions(**options)
        routes[name] = TextModel(**row)
    for name, route in routes.items():
        if route.protocol not in _PROTOCOLS.get(name, set()):
            raise ValueError("Unknown saved model route")
        if route.protocol == "edge":
            required = (route.voice, route.male_voice)
        else:
            required = (route.api_key, route.base_url, route.model)
            if route.protocol == "minimax":
                required += (route.voice,)
        if not all(value.strip() for value in required):
            raise ValueError("Incomplete saved model route")
    return routes


class ModelStore:
    """Serialize changes and publish a complete snapshot only after atomic replacement."""

    def __init__(self, config: Settings):
        self.config = config
        self.path = config.data_dir / "model-settings.dat"
        self.lock = RLock()
        self.revision = secrets.token_hex(16)
        self.payload: bytes | None = None
        self.unreadable = False

    def read(self):
        try:
            return self.path.read_bytes()
        except FileNotFoundError:
            return None

    def load(self):
        with self.lock:
            try:
                payload = self.read()
                if payload is None and self.payload is not None:
                    raise FileNotFoundError("Saved model configuration disappeared")
                routes = _decode(payload) if payload is not None else {}
            except (OSError, TypeError, ValueError, RecursionError):
                self.unreadable = True
                # An existing snapshot can continue serving requests. On first load
                # no route is trusted, including legacy credentials and keyless TTS.
                if self.config._model_state != "ready":
                    self.config._model_state = "blocked"
                log.error(
                    "Local model configuration could not be opened. The original file was preserved."
                )
                return
            self.config._model_routes = routes
            self.config._model_state = "ready"
            self.payload = payload
            self.unreadable = False
            self.revision = secrets.token_hex(16)

    def commit(self, channel: str, route: TextModel | None):
        with self.lock:
            if self.unreadable:
                raise OSError("Cannot overwrite unreadable model configuration")
            if self.read() != self.payload:
                self.load()
                raise FileExistsError("Model configuration changed externally")
            routes = dict(self.config._model_routes)
            if route is None:
                routes.pop(channel, None)
            else:
                routes[channel] = route
            payload = _encode(routes)
            self.path.parent.mkdir(parents=True, exist_ok=True)
            temp = None
            try:
                with tempfile.NamedTemporaryFile(
                    dir=self.path.parent, prefix=".models-", delete=False
                ) as f:
                    temp = Path(f.name)
                    f.write(payload)
                    f.flush()
                    os.fsync(f.fileno())
                os.replace(temp, self.path)
            finally:
                if temp is not None:
                    temp.unlink(missing_ok=True)
            self.config._model_routes = routes
            self.config._model_state = "ready"
            self.payload = payload
            self.revision = secrets.token_hex(16)

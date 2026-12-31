import json
import os
import re
import tempfile
from pathlib import Path

from .evidence import canonical_json


_KEY_PATTERN = re.compile(r"^[A-Za-z0-9_.-]{1,128}$")
_MAX_VALUE_BYTES = 65536


class MemoryError(ValueError):
    pass


class MemoryStore:
    def __init__(self, path: str | Path | None = None):
        self.path = Path(path) if path is not None else None
        self._data = {}
        if self.path is not None and self.path.exists():
            with self.path.open("r", encoding="utf-8") as handle:
                loaded = json.load(handle)
            if not isinstance(loaded, dict):
                raise MemoryError("memory file must contain a JSON object")
            self._data = loaded

    def _validate_key(self, key: str) -> None:
        if not isinstance(key, str) or not _KEY_PATTERN.fullmatch(key):
            raise MemoryError("invalid memory key")

    def _validate_value(self, value) -> None:
        try:
            encoded = canonical_json(value)
        except (TypeError, ValueError) as error:
            raise MemoryError("memory value must be JSON serializable") from error
        if len(encoded.encode("utf-8")) > _MAX_VALUE_BYTES:
            raise MemoryError("memory value exceeds 65536 bytes")

    def get(self, key: str):
        self._validate_key(key)
        return self._data.get(key)

    def set(self, key: str, value) -> None:
        self._validate_key(key)
        self._validate_value(value)
        self._data[key] = value
        self._persist()

    def delete(self, key: str) -> None:
        self._validate_key(key)
        self._data.pop(key, None)
        self._persist()

    def keys(self) -> list[str]:
        return sorted(self._data)

    def snapshot(self) -> dict:
        return json.loads(canonical_json(self._data))

    def restore(self, data: dict) -> None:
        if not isinstance(data, dict):
            raise MemoryError("snapshot must be a JSON object")
        for key, value in data.items():
            self._validate_key(key)
            self._validate_value(value)
        self._data = json.loads(canonical_json(data))
        self._persist()

    def _persist(self) -> None:
        if self.path is None:
            return
        self.path.parent.mkdir(parents=True, exist_ok=True)
        descriptor, temporary_name = tempfile.mkstemp(prefix=self.path.name + ".", dir=self.path.parent)
        try:
            with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
                handle.write(canonical_json(self._data))
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(temporary_name, self.path)
        finally:
            if os.path.exists(temporary_name):
                os.unlink(temporary_name)

"""File storage for uploaded datasets.

Files are stored outside the database under server-generated keys
(`<workspace_id>/<uuid>.<ext>`), so user-supplied filenames never reach
the filesystem. Access always goes through the API, which checks
workspace membership first. Swap LocalFileStorage for an object-storage
implementation with the same interface in production.
"""

import re
import uuid
from functools import lru_cache
from pathlib import Path

from app.core.config import get_settings

_KEY_RE = re.compile(r"^[0-9a-f-]{36}/[0-9a-f-]{36}\.(csv|xlsx)$")


class LocalFileStorage:
    def __init__(self, root: Path) -> None:
        self.root = root
        self.root.mkdir(parents=True, exist_ok=True)

    @staticmethod
    def new_key(workspace_id: uuid.UUID, ext: str) -> str:
        return f"{workspace_id}/{uuid.uuid4()}.{ext}"

    def _path(self, key: str) -> Path:
        if not _KEY_RE.match(key):
            raise ValueError("Invalid storage key")
        return self.root / key

    def save(self, key: str, data: bytes) -> None:
        path = self._path(key)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)

    def read(self, key: str) -> bytes:
        return self._path(key).read_bytes()

    def delete(self, key: str) -> None:
        path = self._path(key)
        path.unlink(missing_ok=True)


@lru_cache
def get_storage() -> LocalFileStorage:
    return LocalFileStorage(get_settings().storage_dir)

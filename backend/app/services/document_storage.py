"""Where the original uploaded files live.

Does: `DocumentStorage` is the small interface the ingestion pipeline uses (put, get, delete by
key); `LocalDocumentStorage` keeps files under one root folder, which Docker mounts as a persistent
volume. A later S3 adapter implements the same three methods, and nothing else changes.
Must NOT: let a key leave the root folder, take a key from a user (keys are built from ids), or
hold ingestion rules.
"""

import asyncio
from pathlib import Path
from typing import Protocol

from app.core.config import get_settings


class DocumentStorage(Protocol):
    async def put(self, key: str, data: bytes) -> None: ...

    async def get(self, key: str) -> bytes: ...

    async def delete(self, key: str) -> None: ...


def storage_key(tenant: str, document_id: str, version: int, file_type: str) -> str:
    return f"{tenant}/{document_id}/v{version}.{file_type}"


class LocalDocumentStorage:
    def __init__(self, root: str | Path) -> None:
        self._root = Path(root).resolve()

    def _path(self, key: str) -> Path:
        path = (self._root / key).resolve()
        if self._root not in path.parents:
            raise ValueError("storage key leaves the storage root")
        return path

    async def put(self, key: str, data: bytes) -> None:
        def write() -> None:
            path = self._path(key)
            path.parent.mkdir(parents=True, exist_ok=True)
            tmp = path.with_suffix(path.suffix + ".part")
            tmp.write_bytes(data)
            tmp.replace(path)  # a reader never sees half a file

        await asyncio.to_thread(write)

    async def get(self, key: str) -> bytes:
        return await asyncio.to_thread(lambda: self._path(key).read_bytes())

    async def delete(self, key: str) -> None:
        def remove() -> None:
            path = self._path(key)
            path.unlink(missing_ok=True)
            for parent in (path.parent, path.parent.parent):
                if parent != self._root and parent.is_dir() and not any(parent.iterdir()):
                    parent.rmdir()

        await asyncio.to_thread(remove)


def get_storage() -> DocumentStorage:
    return LocalDocumentStorage(get_settings().document_storage_path)

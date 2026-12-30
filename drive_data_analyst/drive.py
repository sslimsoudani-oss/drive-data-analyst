from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Protocol
from urllib.parse import parse_qs, urlparse
import re

from .constants import CSV_MIME_TYPES, MAX_CSV_BYTES, READ_ONLY_DRIVE_TOOLS
from .errors import DatasetLimitError, SourceError, UnauthorizedAccessError


@dataclass(frozen=True)
class DriveFileMetadata:
    file_id: str
    name: str
    mime_type: str
    size_bytes: int


@dataclass(frozen=True)
class SourceContent:
    file_id: str
    name: str
    source_uri: str
    content: bytes


class DriveBackend(Protocol):
    def get_file_metadata(self, file_id: str) -> DriveFileMetadata: ...

    def download_file_content(self, file_id: str) -> bytes: ...


class LocalDriveBackend:
    """Synthetic Drive backend used only for local fixtures and contract tests."""

    def __init__(self, root: str | Path):
        self.root = Path(root)

    def _path(self, file_id: str) -> Path:
        if not re.fullmatch(r"[A-Za-z0-9_-]+", file_id):
            raise SourceError("Invalid synthetic Drive file id.")
        path = self.root / f"{file_id}.csv"
        if not path.is_file():
            raise SourceError(f"Synthetic Drive file not found: {file_id}")
        return path

    def get_file_metadata(self, file_id: str) -> DriveFileMetadata:
        path = self._path(file_id)
        return DriveFileMetadata(
            file_id=file_id,
            name=path.name,
            mime_type="text/csv",
            size_bytes=path.stat().st_size,
        )

    def download_file_content(self, file_id: str) -> bytes:
        return self._path(file_id).read_bytes()


class ReadOnlyDriveConnector:
    """The only Drive operations exposed to the analyst."""

    def __init__(self, backend: DriveBackend):
        self.backend = backend

    def call_tool(self, tool_name: str, arguments: dict[str, object]) -> object:
        if tool_name not in READ_ONLY_DRIVE_TOOLS:
            raise UnauthorizedAccessError(f"Drive tool is not read-only or allowed: {tool_name}")
        file_id = arguments.get("file_id")
        if not isinstance(file_id, str) or not file_id:
            raise SourceError("file_id is required.")
        if tool_name == "get_file_metadata":
            return self.get_file_metadata(file_id)
        return self.download_file_content(file_id)

    def get_file_metadata(self, file_id: str) -> DriveFileMetadata:
        metadata = self.backend.get_file_metadata(file_id)
        self._validate_metadata(metadata)
        return metadata

    def download_file_content(self, file_id: str) -> bytes:
        metadata = self.get_file_metadata(file_id)
        content = self.backend.download_file_content(file_id)
        if len(content) > MAX_CSV_BYTES:
            raise DatasetLimitError("CSV exceeds the 5 MB limit.")
        if len(content) != metadata.size_bytes:
            raise SourceError("Drive metadata size does not match the downloaded content.")
        return content

    def create_file(self, **kwargs: object) -> None:
        raise UnauthorizedAccessError("Drive writes are forbidden.")

    def update_file(self, **kwargs: object) -> None:
        raise UnauthorizedAccessError("Drive writes are forbidden.")

    def delete_file(self, **kwargs: object) -> None:
        raise UnauthorizedAccessError("Drive writes are forbidden.")

    @staticmethod
    def _validate_metadata(metadata: DriveFileMetadata) -> None:
        if metadata.mime_type.lower() not in CSV_MIME_TYPES:
            raise SourceError("Only CSV files are accepted.")
        if metadata.size_bytes > MAX_CSV_BYTES:
            raise DatasetLimitError("CSV exceeds the 5 MB limit.")


def parse_drive_file_id(source: str) -> str | None:
    source = source.strip()
    if re.fullmatch(r"[A-Za-z0-9_-]+", source):
        return source
    if not source.startswith(("https://", "http://")):
        return None
    parsed = urlparse(source)
    if parsed.hostname not in {"drive.google.com", "docs.google.com"}:
        raise SourceError("Only Google Drive CSV links are accepted.")
    match = re.search(r"/file/d/([A-Za-z0-9_-]+)", parsed.path)
    if match:
        return match.group(1)
    file_id = parse_qs(parsed.query).get("id", [None])[0]
    if file_id and re.fullmatch(r"[A-Za-z0-9_-]+", file_id):
        return file_id
    raise SourceError("The Google Drive link does not contain a file id.")


def read_source(source: str, connector: ReadOnlyDriveConnector | None = None) -> SourceContent:
    file_id = parse_drive_file_id(source)
    if file_id is not None:
        if connector is None:
            raise SourceError("A read-only Drive connector is required for Drive sources.")
        metadata = connector.get_file_metadata(file_id)
        content = connector.download_file_content(file_id)
        return SourceContent(
            file_id=file_id,
            name=metadata.name,
            source_uri=source,
            content=content,
        )
    path = Path(source).expanduser()
    if path.suffix.lower() != ".csv":
        raise SourceError("Only .csv files are accepted.")
    if not path.is_file():
        raise SourceError(f"CSV file not found: {path}")
    content = path.read_bytes()
    if len(content) > MAX_CSV_BYTES:
        raise DatasetLimitError("CSV exceeds the 5 MB limit.")
    return SourceContent(
        file_id=f"local:{path.name}",
        name=path.name,
        source_uri=str(path),
        content=content,
    )

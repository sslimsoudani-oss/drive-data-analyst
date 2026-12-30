from __future__ import annotations

from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import tempfile
import uuid

from .csv_tools import Dataset, load_csv
from .errors import SessionNotFoundError, StaleResultError


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _valid_id(value: str, pattern: str, label: str) -> str:
    if not re.fullmatch(pattern, value):
        raise ValueError(f"Invalid {label}.")
    return value


class SessionStore:
    """Local JSON metadata and content-addressed CSV storage."""

    def __init__(self, root: str | Path):
        self.root = Path(root)
        self.sessions_dir = self.root / "sessions"
        self.datasets_dir = self.root / "datasets"
        self.sessions_dir.mkdir(parents=True, exist_ok=True)
        self.datasets_dir.mkdir(parents=True, exist_ok=True)

    def new_session_id(self) -> str:
        return str(uuid.uuid4())

    def session_path(self, session_id: str) -> Path:
        _valid_id(session_id, r"[A-Za-z0-9_-]+", "session id")
        return self.sessions_dir / f"{session_id}.json"

    def dataset_path(self, sha256: str) -> Path:
        _valid_id(sha256, r"[0-9a-f]{64}", "dataset hash")
        return self.datasets_dir / f"{sha256}.csv"

    def save_session(self, data: dict[str, object]) -> None:
        path = self.session_path(str(data["session_id"]))
        payload = json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=self.sessions_dir, delete=False
        ) as handle:
            temporary = Path(handle.name)
            handle.write(payload)
        os.replace(temporary, path)

    def load_session(self, session_id: str) -> dict[str, object]:
        path = self.session_path(session_id)
        if not path.is_file():
            raise SessionNotFoundError(f"Session not found: {session_id}")
        return json.loads(path.read_text(encoding="utf-8"))

    def store_dataset(self, dataset: Dataset) -> str:
        path = self.dataset_path(dataset.sha256)
        if not path.exists():
            path.write_bytes(dataset.content)
        return str(path.relative_to(self.root))

    def read_dataset(self, sha256: str) -> bytes:
        return self.dataset_path(sha256).read_bytes()


class AnalyticalSession:
    def __init__(self, store: SessionStore, data: dict[str, object]):
        self.store = store
        self.data = data

    @classmethod
    def create(cls, store: SessionStore, session_id: str | None = None) -> "AnalyticalSession":
        session_id = session_id or store.new_session_id()
        _valid_id(session_id, r"[A-Za-z0-9_-]+", "session id")
        data: dict[str, object] = {
            "session_id": session_id,
            "created_at": _now(),
            "updated_at": _now(),
            "active_dataset": None,
            "dataset_history": [],
            "messages": [],
            "results": [],
            "last_intent": None,
        }
        session = cls(store, data)
        session.save()
        return session

    @classmethod
    def load(cls, store: SessionStore, session_id: str) -> "AnalyticalSession":
        return cls(store, store.load_session(session_id))

    @property
    def session_id(self) -> str:
        return str(self.data["session_id"])

    @property
    def active_dataset(self) -> dict[str, object] | None:
        value = self.data.get("active_dataset")
        return value if isinstance(value, dict) else None

    def save(self) -> None:
        self.data["updated_at"] = _now()
        self.store.save_session(self.data)

    def add_message(self, role: str, content: str) -> None:
        messages = self.data.setdefault("messages", [])
        assert isinstance(messages, list)
        messages.append({"role": role, "content": content, "created_at": _now()})
        self.save()

    def activate_dataset(self, dataset: Dataset) -> dict[str, object]:
        self.store.store_dataset(dataset)
        previous = self.active_dataset
        previous_hash = previous.get("sha256") if previous else None
        changed = bool(previous_hash and previous_hash != dataset.sha256)
        if changed:
            results = self.data.setdefault("results", [])
            assert isinstance(results, list)
            for result in results:
                if isinstance(result, dict):
                    result["stale"] = True
                    result["stale_reason"] = "dataset_changed"
            self.data["last_intent"] = None
        metadata = dataset.metadata()
        metadata["stored_at"] = _now()
        self.data["active_dataset"] = metadata
        history = self.data.setdefault("dataset_history", [])
        assert isinstance(history, list)
        if not any(isinstance(item, dict) and item.get("sha256") == dataset.sha256 for item in history):
            history.append(metadata.copy())
        self.save()
        return {"changed": changed, "previous_sha256": previous_hash, "dataset": metadata}

    def dataset(self) -> Dataset:
        active = self.active_dataset
        if active is None:
            raise StaleResultError("No dataset is loaded in this session.")
        sha256 = str(active["sha256"])
        content = self.store.read_dataset(sha256)
        dataset = load_csv(
            content,
            file_id=str(active["file_id"]),
            name=str(active["name"]),
            source_uri=str(active.get("source_uri", "")),
        )
        if dataset.sha256 != sha256:
            raise StaleResultError("Stored dataset content does not match its SHA-256 metadata.")
        return dataset

    def record_result(self, result: dict[str, object]) -> dict[str, object]:
        active = self.active_dataset
        record = dict(result)
        record["id"] = str(uuid.uuid4())
        record["created_at"] = _now()
        record["stale"] = bool(
            active is None or record.get("dataset_sha256") != active.get("sha256")
        )
        if record["stale"]:
            record["stale_reason"] = "dataset_changed"
        results = self.data.setdefault("results", [])
        assert isinstance(results, list)
        results.append(record)
        if not record["stale"] and isinstance(result.get("intent"), dict):
            self.data["last_intent"] = result["intent"]
        self.save()
        return record

    def stale_results(self) -> list[dict[str, object]]:
        results = self.data.get("results", [])
        assert isinstance(results, list)
        return [result for result in results if isinstance(result, dict) and result.get("stale")]

    def public_metadata(self) -> dict[str, object]:
        return {
            "session_id": self.session_id,
            "created_at": self.data.get("created_at"),
            "updated_at": self.data.get("updated_at"),
            "active_dataset": self.active_dataset,
            "dataset_history": self.data.get("dataset_history", []),
            "message_count": len(self.data.get("messages", [])),
            "result_count": len(self.data.get("results", [])),
            "stale_result_count": len(self.stale_results()),
            "last_intent": self.data.get("last_intent"),
        }

import hashlib
import os
from uuid import uuid4

from .db import FileRecord
from .settings import DATA_ROOT


def save_file(
    db,
    *,
    org_id,
    owner_id,
    name,
    mime,
    data: bytes,
    task_id=None,
    artifact_id=None,
    data_mode="demo",
):
    key = uuid4().hex
    DATA_ROOT.mkdir(parents=True, exist_ok=True)
    path = DATA_ROOT / key
    # Atomic replace prevents a committed FileRecord referencing a partial write.
    temporary = path.with_suffix(".tmp")
    with temporary.open("xb") as stream:
        stream.write(data)
        stream.flush()
        os.fsync(stream.fileno())
    temporary.replace(path)
    record = FileRecord(
        org_id=org_id,
        owner_id=owner_id,
        storage_key=key,
        original_name=name,
        mime=mime,
        size_bytes=len(data),
        sha256=hashlib.sha256(data).hexdigest(),
        task_id=task_id,
        artifact_id=artifact_id,
        data_mode=data_mode,
    )
    db.add(record)
    db.flush()
    return record


def file_path(record):
    # Even a corrupted storage key cannot escape the controlled storage directory.
    if len(record.storage_key) != 32 or any(
        c not in "0123456789abcdef" for c in record.storage_key
    ):
        return None
    path = DATA_ROOT / record.storage_key
    return path if path.is_file() else None

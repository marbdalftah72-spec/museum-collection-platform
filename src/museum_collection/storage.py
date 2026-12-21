"""JSON persistence with schema versioning and atomic writes."""
import json
import os
import tempfile

from .constants import SCHEMA_VERSION
from .errors import ValidationError
from .repository import Repository


def save_repository(repo, path):
    payload = {
        "schema_version": SCHEMA_VERSION,
        "id_counters": repo.ids.snapshot(),
        "collections": repo.to_dict(),
    }
    directory = os.path.dirname(os.path.abspath(path))
    os.makedirs(directory, exist_ok=True)
    fd, tmp_path = tempfile.mkstemp(dir=directory, suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(payload, handle, indent=2, ensure_ascii=False, sort_keys=True)
            handle.write("\n")
        os.replace(tmp_path, path)
    except BaseException:
        if os.path.exists(tmp_path):
            os.unlink(tmp_path)
        raise
    return path


def load_repository(path):
    if not os.path.exists(path):
        raise ValidationError(f"data file not found: {path}")
    with open(path, encoding="utf-8") as handle:
        try:
            payload = json.load(handle)
        except json.JSONDecodeError as exc:
            raise ValidationError(f"data file is not valid JSON: {exc}") from None
    if not isinstance(payload, dict) or "collections" not in payload:
        raise ValidationError("data file has no collections section")
    version = payload.get("schema_version", SCHEMA_VERSION)
    if version != SCHEMA_VERSION:
        raise ValidationError(f"unsupported schema version: {version}")
    repo = Repository.from_dict(payload["collections"])
    repo.ids.restore(payload.get("id_counters", {}))
    for name in repo.data:
        for record_id in repo.data[name]:
            repo.ids.observe(record_id)
    return repo


def dumps_repository(repo):
    return json.dumps(
        {"schema_version": SCHEMA_VERSION, "collections": repo.to_dict()},
        indent=2, ensure_ascii=False, sort_keys=True,
    )

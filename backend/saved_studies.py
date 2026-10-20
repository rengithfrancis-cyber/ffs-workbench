"""Verify and archive study previews without accepting client-computed results."""
import hashlib
import json
from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, ConfigDict, StringConstraints

from .storage import RevisionConflict, Store
from .studies import StudyRequest, preview_study

ARCHIVE_VERSION = '1.0.0'
ReferenceId = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
StudyHash = Annotated[str, StringConstraints(min_length=64, max_length=64, pattern=r'^[0-9a-f]{64}$')]


class SaveStudyRequest(BaseModel):
    model_config = ConfigDict(extra='forbid')
    study: StudyRequest
    expected_study_hash: StudyHash
    project_id: ReferenceId | None = None
    source_study_id: ReferenceId | None = None
    idempotency_key: UUID


def save_study(store: Store, request: SaveStudyRequest, audit=None):
    """Return (immutable record, created); successful retries never recalculate."""
    command = json.dumps(request.model_dump(mode='json'), sort_keys=True,
                         separators=(',', ':'), allow_nan=False)
    command_hash = hashlib.sha256(command.encode()).hexdigest()
    retry_key = str(request.idempotency_key)
    previous = store.find_study_retry(retry_key, command_hash)
    if previous is not None:
        return previous, False

    preview = preview_study(request.study)
    if preview['study_hash'] != request.expected_study_hash:
        raise RevisionConflict('The preview no longer matches this study or the current engine. '
                               'Preview the study again before saving; no study was saved.')
    return store.save_study(preview, record_version=ARCHIVE_VERSION,
                            project_id=request.project_id, source_study_id=request.source_study_id,
                            idempotency_key=retry_key, command_hash=command_hash, audit=audit)

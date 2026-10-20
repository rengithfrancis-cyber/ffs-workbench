"""Immutable tool-run records (P1-4, owner decision 2026-10-17).

A tool run archives one stateless-calculator result against a project. The server never trusts the
client's displayed numbers: the save request carries the exact calculator request plus the fingerprint
of the previewed response, the server recalculates through the same endpoint function and refuses the
save when the recomputed fingerprint differs (stale preview, changed calculator or changed inputs).
Saved records are immutable (SQLite triggers); reopening, JSON export and the printable report read the
stored payload and never recalculate. A record is a numerical tool result with disposition
`not_evaluated`; it is not an engineering approval.
"""
import hashlib
import json
from typing import Annotated
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, StringConstraints

from .storage import RevisionConflict, now

TOOL_RUN_VERSION = '1.0.0'
ReferenceId = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
Title = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
Fingerprint = Annotated[str, StringConstraints(min_length=64, max_length=64, pattern=r'^[0-9a-f]{64}$')]


def tool_fingerprint(tool, response):
    """Canonical hash of one tool response (excluding the fingerprint key itself)."""
    content = {key: value for key, value in response.items() if key != 'fingerprint'}
    canonical = json.dumps({'tool': tool, 'response': content},
                           sort_keys=True, separators=(',', ':'), allow_nan=False)
    return hashlib.sha256(canonical.encode()).hexdigest()


def with_fingerprint(tool, response):
    """Attach the tool id and fingerprint to a calculate response (every tool endpoint)."""
    response['tool'] = tool
    response['fingerprint'] = tool_fingerprint(tool, response)
    return response


class SaveToolRunRequest(BaseModel):
    model_config = ConfigDict(extra='forbid')
    tool: ReferenceId
    request: dict
    title: Title
    project_id: ReferenceId
    expected_fingerprint: Fingerprint
    idempotency_key: UUID
    source: str = ''


def save_tool_run(store, registry, save_request, *, app_version, versions, audit=None):
    """Return (immutable record, created). Retries with the same key and content never recalculate."""
    if save_request.tool not in registry:
        raise ValueError(f"Unknown tool '{save_request.tool}'. Saved tools: {', '.join(sorted(registry))}.")
    command = json.dumps(save_request.model_dump(mode='json'), sort_keys=True,
                         separators=(',', ':'), allow_nan=False)
    command_hash = hashlib.sha256(command.encode()).hexdigest()
    retry_key = str(save_request.idempotency_key)
    previous = store.find_tool_run_retry(retry_key, command_hash)
    if previous is not None:
        return previous, False

    entry = registry[save_request.tool]
    model = entry['model'].model_validate(save_request.request)   # the endpoint's own validation
    response = entry['endpoint'](model)                           # the endpoint's own calculation
    if response.get('fingerprint') != save_request.expected_fingerprint:
        raise RevisionConflict('The previewed result no longer matches this request and the current '
                               'calculators. Calculate again and save the fresh result; nothing was saved.')
    record = {'record_version': TOOL_RUN_VERSION, 'id': str(uuid4()), 'tool': save_request.tool,
              'tool_name': entry['name'], 'title': save_request.title, 'created_at': now(),
              'project_id': save_request.project_id, 'project_name': None,
              'source': save_request.source, 'app_version': app_version,
              'calculator_versions': {key: versions[key] for key in entry['versions']},
              'fingerprint': response['fingerprint'],
              'request': model.model_dump(mode='json'), 'result': response,
              'disposition': 'not_evaluated'}
    summary = {key: record[key] for key in ('id', 'tool', 'tool_name', 'title', 'created_at',
                                            'project_id', 'project_name', 'fingerprint',
                                            'app_version', 'record_version')}
    fad = response.get('fad')
    summary['fad_status'] = response.get('fad_status') or (fad.get('status') if isinstance(fad, dict) else None)
    return store.save_tool_run(record, summary, idempotency_key=retry_key, command_hash=command_hash, audit=audit)

"""Bounded, read-only scenario orchestration over the existing calculation engine.

Cases are independent full requests. This layer never supplies engineering data,
rebinds evidence, changes a lookup, or treats an envelope result as acceptance.
"""
import hashlib
import json
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

from .ffs import EDITION, ENGINE_VERSION, STANDARD
from .ffs.engine import calculate
from .ffs.fad_points import assessed_points
from .ffs.models import CalculationRequest

STUDY_VERSION = '0.1.0'
MIN_CASES = 2
MAX_CASES = 25
Label = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
CaseId = Annotated[str, StringConstraints(pattern=r'^[A-Za-z0-9][A-Za-z0-9_-]{0,47}$')]


class StudyCase(BaseModel):
    model_config = ConfigDict(extra='forbid')
    id: CaseId
    label: Label
    calculation: CalculationRequest


class StudyRequest(BaseModel):
    model_config = ConfigDict(extra='forbid')
    name: Label
    cases: list[StudyCase] = Field(min_length=MIN_CASES, max_length=MAX_CASES)

    @model_validator(mode='after')
    def compatible_cases(self):
        if len({case.id for case in self.cases}) != len(self.cases):
            raise ValueError('Each study case must have a unique ID.')
        if len({case.calculation.example_id for case in self.cases}) != 1:
            raise ValueError('All study cases must use the same example/method family.')
        return self


def preview_study(request: StudyRequest):
    """Return reproducible, per-case results without touching persistent storage."""
    cases = []
    counts = {'calculated': 0, 'incomplete': 0, 'blocked': 0}
    max_lr = max_kr = None
    outside_envelope = False
    for case in request.cases:
        entry = {'id': case.id, 'label': case.label, 'status': 'blocked',
                 'result': None, 'error': None}
        try:
            result = calculate(case.calculation.model_copy(deep=True))
        except ValueError as exc:
            entry['error'] = {'code': 'calculation_blocked', 'message': str(exc)}
        else:
            fad = result.get('fad')
            entry['result'] = result
            entry['status'] = 'calculated' if fad and fad['complete'] else 'incomplete'
            observation = {'case_id': case.id, 'label': case.label}
            if max_lr is None or result['lr'] > max_lr['value']:
                max_lr = {**observation, 'value': result['lr']}
            if fad:
                outside_envelope |= fad['status'] == 'outside_envelope'
                for point in assessed_points(fad):            # 0.99.41 (R-52): with the interior crack-front maximum
                    kr = point['kr']
                    if kr is not None and (max_kr is None or kr > max_kr['value']):
                        max_kr = {**observation, 'position': point['position'], 'value': kr}
        counts[entry['status']] += 1
        cases.append(entry)

    complete = counts['calculated'] == len(cases)
    envelope_status = ('outside_envelope' if outside_envelope else
                       'within_envelope' if complete else 'incomplete')
    response = {
        'study_version': STUDY_VERSION, 'engine_version': ENGINE_VERSION,
        'standard': STANDARD, 'edition': EDITION,
        'name': request.name, 'request': request.model_dump(),
        'disposition': 'not_evaluated', 'cases': cases,
        'summary': {'total_cases': len(cases), 'counts': counts,
                    'numerical_complete': complete, 'envelope_status': envelope_status,
                    'max_lr': max_lr, 'max_kr': max_kr},
        'limitations': [
            'Only the explicitly supplied cases were evaluated. No interpolation, safe operating limit, maximum acceptable flaw or remaining life is inferred.',
            'Highest observed Lr and Kr are separate observations over available results, not a governing engineering assessment.',
            'Each case retains its own coefficient, interaction and applicability evidence requirements. Full code applicability and equipment acceptance remain unevaluated.',
            'This preview is not saved to the workspace database. Export its JSON to retain the inputs and results.',
        ],
    }
    response['study_hash'] = hashlib.sha256(json.dumps(
        response, sort_keys=True, separators=(',', ':'), allow_nan=False,
    ).encode()).hexdigest()
    return response

"""Workspace documents are versioned independently from calculation inputs."""
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from .ffs.models import CalculationRequest

Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
Text = Annotated[str, StringConstraints(strip_whitespace=True, max_length=4000)]


class ProjectCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: Name
    description: Text = ""


class ProjectUpdate(ProjectCreate):
    """Rename or re-describe a project; saved runs, drafts and studies are not changed."""


class AssessmentBasis(BaseModel):
    model_config = ConfigDict(extra="forbid")
    equipment_tag: str = Field(default="", max_length=120)
    component: str = Field(default="", max_length=120)
    material: str = Field(default="", max_length=160)
    author: str = Field(default="", max_length=120)
    purpose: Text = ""
    load_source: Text = ""
    material_source: Text = ""
    inspection_source: Text = ""
    applicability_notes: Text = ""


class DraftContent(BaseModel):
    model_config = ConfigDict(extra="forbid")
    title: Name
    basis: AssessmentBasis = Field(default_factory=AssessmentBasis)
    calculation: CalculationRequest


class DraftCreate(DraftContent):
    project_id: str = Field(min_length=1, max_length=100)


class DraftUpdate(DraftContent):
    expected_revision: int = Field(ge=1)


class RunDraft(BaseModel):
    model_config = ConfigDict(extra="forbid")
    expected_revision: int = Field(ge=1)


class CompareRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    assessment_ids: list[str] = Field(min_length=2, max_length=4)


class FlawFigureRequest(BaseModel):
    """Selections that determine the code figure and solution for the flaw schematic."""
    model_config = ConfigDict(extra='forbid')
    method: Literal['KCSCLE1', 'KCSCLE2', 'KCTCC1', 'KCTCC2', 'KCSCCE1', 'KCSCCE2', 'KCSCCL1', 'KCSCCL2', 'KSTC', 'KSSCCL1', 'KSSCCL2', 'KSSCCE1', 'KSSCCE2', 'KPTC', 'KPSCL1', 'KPSCE1', 'KPSCE2', 'KPECL', 'KPECE1', 'KPECE2', 'KCECLL', 'KCECCL', 'KCECLE', 'KCECCE', 'KSECCL', 'KSECCE', 'KNCC1', 'KNCC2', 'KBSCL', 'KBSCS', 'KBSCC', 'KBSC', 'KRCSCCL1', 'KRCSCCL2', 'KFWSCE1', 'KPHTC1', 'KPHTC2', 'KPHSC1', 'KPHSC2'] = 'KCSCLE2'
    crack_type: Literal['surface', 'through_wall'] = 'surface'
    crack_length: Literal['finite', 'infinite'] = 'finite'
    surface: Literal['inside', 'outside'] = 'inside'
    orientation: Literal['longitudinal', 'circumferential'] = 'longitudinal'
    component: Literal['cylinder', 'sphere', 'plate', 'embedded', 'nozzle', 'bar', 'ring', 'fillet', 'hole'] = 'cylinder'
    inside_radius: float | None = Field(default=None, gt=0, allow_inf_nan=False)
    thickness: float | None = Field(default=None, gt=0, allow_inf_nan=False)
    depth: float | None = Field(default=None, gt=0, allow_inf_nan=False)
    half_length: float | None = Field(default=None, gt=0, allow_inf_nan=False)
    nozzle_thickness: float | None = Field(default=None, gt=0, allow_inf_nan=False)
    unit: Literal['in', 'mm'] = 'in'


class ReviewFlagsRequest(BaseModel):
    """Flags for a calculation and its basis before saving (0.81.0)."""
    model_config = ConfigDict(extra='forbid')
    calculation: dict
    basis: dict | None = None


class ReviewDisposition(BaseModel):
    model_config = ConfigDict(extra='forbid')
    code: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=60)]
    disposition: Literal['accepted_as_is', 'justified', 'needs_change']
    note: Annotated[str, StringConstraints(strip_whitespace=True, max_length=2000)] = ''


class ReviewCreate(BaseModel):
    """An engineering review event (0.82.0): appended to the record's review history; the record itself is untouched."""
    model_config = ConfigDict(extra='forbid')
    state: Literal['submitted', 'reviewed', 'returned', 'accepted']
    reviewer_name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
    reviewer_role: Literal['author', 'reviewer', 'approver', 'other'] = 'reviewer'
    notes: Annotated[str, StringConstraints(strip_whitespace=True, max_length=4000)] = ''
    dispositions: list[ReviewDisposition] = []


class Provenance(BaseModel):
    model_config = ConfigDict(extra='forbid')
    source: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
    edition: Annotated[str, StringConstraints(strip_whitespace=True, max_length=120)] = ''
    reference: Annotated[str, StringConstraints(strip_whitespace=True, max_length=200)] = ''
    note: Annotated[str, StringConstraints(strip_whitespace=True, max_length=1000)] = ''


class MaterialCreate(BaseModel):
    """A library material (0.86.0): a specification with its Table 2E.7 group and/or specification minimums, with provenance."""
    model_config = ConfigDict(extra='forbid')
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
    specification: Annotated[str, StringConstraints(strip_whitespace=True, max_length=120)] = ''
    product_form: Annotated[str, StringConstraints(strip_whitespace=True, max_length=120)] = ''
    material_group: str | None = None                      # Table 2E.7 group key, or None when only specification minimums are recorded
    material_class: Literal['yield_plateau', 'a508', 'c_mn', 'austenitic', 'unknown'] = 'unknown'
    unit_system: Literal['US', 'SI'] = 'US'
    yield_rt: Annotated[float, Field(gt=0, allow_inf_nan=False)] | None = None       # specification minimum at room temperature (psi or MPa)
    tensile_rt: Annotated[float, Field(gt=0, allow_inf_nan=False)] | None = None
    modulus: Annotated[float, Field(gt=0, allow_inf_nan=False)] | None = None        # E at the assessment temperature range (psi or MPa)
    modulus_note: Annotated[str, StringConstraints(strip_whitespace=True, max_length=400)] = ''
    provenance: Provenance
    notes: Annotated[str, StringConstraints(strip_whitespace=True, max_length=2000)] = ''


class WeldProcedureCreate(BaseModel):
    """A library weld procedure (0.86.0): process, heat input and PWHT with provenance, feeding the Annex 9D inputs."""
    model_config = ConfigDict(extra='forbid')
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
    process: Literal['SMAW', 'SAW', 'GTAW', 'GMAW', 'FCAW', 'other'] = 'SMAW'
    heat_input_bound: Literal['average', 'upper_bound'] = 'average'
    arc_current: Annotated[float, Field(gt=0, allow_inf_nan=False)] | None = None
    arc_voltage: Annotated[float, Field(gt=0, allow_inf_nan=False)] | None = None
    travel_speed: Annotated[float, Field(gt=0, allow_inf_nan=False)] | None = None
    unit_system: Literal['US', 'SI'] = 'US'
    pwht: bool = False
    pwht_note: Annotated[str, StringConstraints(strip_whitespace=True, max_length=400)] = ''
    weld_yield_strength: Annotated[float, Field(gt=0, allow_inf_nan=False)] | None = None
    weld_yield_basis: Annotated[str, StringConstraints(strip_whitespace=True, max_length=400)] = ''
    provenance: Provenance
    notes: Annotated[str, StringConstraints(strip_whitespace=True, max_length=2000)] = ''


class StrengthQuery(BaseModel):
    model_config = ConfigDict(extra='forbid')
    temperature: Annotated[float, Field(allow_inf_nan=False)]
    unit_system: Literal['US', 'SI']


class PolicyDocument(BaseModel):
    """The workspace policy (0.85.0): requirements that gate saving, accepting and printing. Kept as an append-only history."""
    model_config = ConfigDict(extra='forbid')
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
    required_basis_fields: list[Literal['equipment_tag', 'component', 'material', 'author', 'purpose', 'load_source', 'material_source', 'inspection_source']] = []
    residual_at_welds: Literal['any', 'sourced_or_annex_9d'] = 'any'
    toughness: Literal['any', 'annex_9f_or_sourced'] = 'any'
    cutoff_basis: Literal['any', 'figure_9_19_only'] = 'any'
    save_with_open_flags: Literal['allow', 'block'] = 'allow'
    accept_with_open_comments: Literal['allow', 'block'] = 'allow'
    print_unaccepted: Literal['mark', 'block'] = 'mark'
    require_sign_in: bool = False
    notes: Annotated[str, StringConstraints(strip_whitespace=True, max_length=4000)] = ''


class LoginRequest(BaseModel):
    model_config = ConfigDict(extra='forbid')
    username: Annotated[str, StringConstraints(strip_whitespace=True, to_lower=True, min_length=1, max_length=40)]
    password: Annotated[str, StringConstraints(min_length=1, max_length=200)]


class UserCreate(BaseModel):
    """A local account (0.84.0). The first account of a workspace must be an approver; later accounts are created by an approver."""
    model_config = ConfigDict(extra='forbid')
    username: Annotated[str, StringConstraints(strip_whitespace=True, to_lower=True, min_length=3, max_length=40, pattern=r'^[A-Za-z0-9][A-Za-z0-9._-]*$')]
    display_name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
    role: Literal['author', 'reviewer', 'approver'] = 'author'
    password: Annotated[str, StringConstraints(min_length=8, max_length=200)]


class PasswordChange(BaseModel):
    model_config = ConfigDict(extra='forbid')
    password: Annotated[str, StringConstraints(min_length=8, max_length=200)]
    current_password: Annotated[str, StringConstraints(min_length=1, max_length=200)] | None = None


class CommentCreate(BaseModel):
    """A comment on a saved record (0.83.0), optionally anchored to a Level 2 STEP or a named section, replying to a parent
    or resolving an earlier thread. Append-only; the record itself is untouched."""
    model_config = ConfigDict(extra='forbid')
    body: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=4000)]
    author_name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
    author_role: Literal['author', 'reviewer', 'approver', 'other'] = 'reviewer'
    anchor_step: Annotated[int, Field(ge=1, le=12)] | None = None
    anchor_label: Annotated[str, StringConstraints(strip_whitespace=True, max_length=120)] | None = None
    parent_id: str | None = None
    resolves: str | None = None

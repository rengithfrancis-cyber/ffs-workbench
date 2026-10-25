"""Workspace documents are versioned independently from calculation inputs."""
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator, model_serializer

from .ffs.models import CalculationRequest, SolutionDeclaration

Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
Text = Annotated[str, StringConstraints(strip_whitespace=True, max_length=4000)]


class ProjectCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: Name
    description: Text = ""


class ProjectUpdate(ProjectCreate):
    """Rename or re-describe a project; saved runs, drafts and studies are not changed."""


class ProjectMemberSet(BaseModel):
    """0.99.32 (firm-access design §3): add an account to a project or change its project role."""
    model_config = ConfigDict(extra="forbid")
    user_id: str = Field(min_length=1, max_length=100)
    project_role: Literal['lead', 'engineer', 'reviewer', 'reader']
    reason: Annotated[str, StringConstraints(strip_whitespace=True, max_length=500)] = ''


class ProjectVisibilitySet(BaseModel):
    """0.99.32: 'firm' (every account of the workspace) or 'restricted' (members only; needs a lead)."""
    model_config = ConfigDict(extra="forbid")
    visibility: Literal['firm', 'restricted']
    reason: Annotated[str, StringConstraints(strip_whitespace=True, max_length=500)] = ''


class ProcedureConfirmation(BaseModel):
    """0.95.0: a company checklist step confirmed on an assessment (who, when, an optional note)."""
    model_config = ConfigDict(extra="forbid")
    by: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
    at: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=40)]
    note: Annotated[str, StringConstraints(strip_whitespace=True, max_length=2000)] = ''


def _datasheet_model():
    """0.99.16 (EDR-H55): the Table 9.1 datasheet and the 9.3 data requirements (backend/datasheet.py names the fields)."""
    from pydantic import create_model
    from .datasheet import FIELDS
    fields = {key: ((Literal[tuple(c for c, _ in choices)] | None) if choices else Text, None if choices else '') for key, _, _, _, choices in FIELDS}
    fields['growth_model'] = (Text, '')
    model = create_model('Table91Datasheet', __config__=ConfigDict(extra='forbid'), **fields)
    return model


Table91Datasheet = _datasheet_model()


class NextAction(BaseModel):
    """0.99.18 (EDR-H57): the action the engineer records when the level's criterion is not met (9.4.2.4, 9.4.3.6) or the next step chosen."""
    model_config = ConfigDict(extra='forbid')
    action: Literal['refine_data', 'rerate', 'repair', 'replace', 'retire', 'level_2', 'level_3', 'none_required']
    note: Text = ''


class RemediationMethod(BaseModel):
    model_config = ConfigDict(extra='forbid')
    method: Literal['removal_or_repair', 'crack_arrest', 'process_change', 'barrier_lining', 'injection', 'weld_overlay', 'leak_monitoring']
    reason: Text = ''


class RemediationPlan(BaseModel):
    """0.99.21 (EDR-H60): 9.6.2 methods with the reason for each (9.8.3)."""
    model_config = ConfigDict(extra='forbid')
    methods: list[RemediationMethod] = Field(default_factory=list, max_length=7)


class MonitoringDocuments(BaseModel):
    model_config = ConfigDict(extra='forbid')
    specification: Text = ''
    installation: Text = ''
    validation_calibration: Text = ''
    recording: Text = ''
    data_location: Text = ''


class MonitoringPlan(BaseModel):
    """0.99.21 (EDR-H60): 9.7 in-service monitoring and the 9.8.4 documents (sizing allowance in the assessment length unit)."""
    model_config = ConfigDict(extra='forbid')
    nde_method: Text = ''
    interval: Text = ''
    validation: Text = ''
    sizing_allowance: Annotated[float, Field(ge=0, allow_inf_nan=False)] | None = None
    documents: MonitoringDocuments | None = None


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
    procedure: dict[Annotated[str, StringConstraints(pattern=r'^[a-z0-9_-]{1,40}$')], ProcedureConfirmation] = Field(default_factory=dict, max_length=30)
    datasheet: Table91Datasheet | None = None      # 0.99.16 (EDR-H55)
    next_action: NextAction | None = None           # 0.99.18 (EDR-H57)
    remediation_plan: RemediationPlan | None = None  # 0.99.21 (EDR-H60)
    monitoring_plan: MonitoringPlan | None = None    # 0.99.21 (EDR-H60)

    @model_serializer(mode='wrap')
    def _without_empty_procedure(self, handler):
        # Bases without company checklist confirmations (or a datasheet) keep their earlier shape; a datasheet keeps only its entries.
        data = handler(self)
        if not data.get('procedure'):
            data.pop('procedure', None)
        ds = data.get('datasheet')
        if ds is not None:
            ds = {k: v for k, v in ds.items() if v not in (None, '')}
            if ds:
                data['datasheet'] = ds
            else:
                data.pop('datasheet')
        else:
            data.pop('datasheet', None)
        for key in ('next_action', 'remediation_plan', 'monitoring_plan'):
            if data.get(key) is None:
                data.pop(key, None)
        return data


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


class IssuanceCreate(BaseModel):
    """An issuance of an accepted record (0.99.0, design §6): the engineer's conclusion, the firm reference and, when superseding an
    earlier issuance, the reason. Append-only; the record itself is untouched. `issuer_name` is used only in an open workspace."""
    model_config = ConfigDict(extra='forbid')
    conclusion: Literal['fit_for_service', 'fit_with_conditions', 'not_fit', 'further_assessment', 'other']
    conclusion_text: Annotated[str, StringConstraints(strip_whitespace=True, max_length=4000)] = ''
    firm_reference: Annotated[str, StringConstraints(strip_whitespace=True, max_length=200)] = ''
    issuer_name: Annotated[str, StringConstraints(strip_whitespace=True, max_length=120)] = ''
    supersedes: Annotated[str, StringConstraints(strip_whitespace=True, max_length=64)] | None = None
    supersede_reason: Annotated[str, StringConstraints(strip_whitespace=True, max_length=2000)] = ''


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
    review_independence: Literal['author_approver', 'author_checker_approver', 'none'] = 'author_approver'   # 0.98.0 (E-04)
    require_sign_in: bool = False
    notes: Annotated[str, StringConstraints(strip_whitespace=True, max_length=4000)] = ''
    procedure_steps: list['ProcedureStep'] = Field(default_factory=list, max_length=30)

    @field_validator('procedure_steps')
    @classmethod
    def _distinct_step_ids(cls, steps):
        ids = [s.id for s in steps]
        if len(set(ids)) != len(ids):
            raise ValueError('Each company checklist step needs its own id.')
        return steps


BasisField = Literal['equipment_tag', 'component', 'material', 'author', 'purpose', 'load_source', 'material_source', 'inspection_source',
                     'applicability_notes']


class ProcedureStep(BaseModel):
    """0.95.0: a company checklist step: a confirmation, or a basis field that must be recorded, before saving or before acceptance."""
    model_config = ConfigDict(extra='forbid')
    id: Annotated[str, StringConstraints(pattern=r'^[a-z0-9_-]{1,40}$')]
    title: Name
    detail: Text = ''
    kind: Literal['confirm', 'basis_field'] = 'confirm'
    basis_field: BasisField | None = None
    gate: Literal['save', 'accept'] = 'save'

    @field_validator('basis_field')
    @classmethod
    def _field_for_kind(cls, value, info):
        if info.data.get('kind') == 'basis_field' and value is None:
            raise ValueError('A basis-field step names the basis field it requires.')
        return value


class TemplateCreate(BaseModel):
    """0.95.0: a user's own assessment template — the route and set-up of an assessment, with the values of the kept steps."""
    model_config = ConfigDict(extra='forbid')
    name: Name
    description: Text = ''
    declaration: SolutionDeclaration | None = None     # 0.99.43 (T42-2): omitted → derived from the calculation's route (templates.declaration_for)
    prior_declaration: SolutionDeclaration | None = None   # 0.99.44 (EDR-H85): the declaration before a route edit; its loading/orientation are kept when the route offers them
    route: Annotated[str, StringConstraints(max_length=80)] = ''
    route_title: Annotated[str, StringConstraints(max_length=300)] = ''
    calculation: dict
    keep_steps: list[Literal['geometry', 'loads', 'material', 'residual', 'basis']] = Field(default_factory=lambda: ['material', 'residual', 'basis'])
    basis: dict = Field(default_factory=dict)


class LoginRequest(BaseModel):
    model_config = ConfigDict(extra='forbid')
    username: Annotated[str, StringConstraints(strip_whitespace=True, to_lower=True, min_length=1, max_length=40)]
    password: Annotated[str, StringConstraints(min_length=1, max_length=200)]


class UserCreate(BaseModel):
    """A local account (0.84.0). The first account of a workspace holds the administrator role (0.99.1); later accounts are created by an
    administrator. `role` is one role or the pair 'approver,administrator' (firm-access design §4)."""
    model_config = ConfigDict(extra='forbid')
    username: Annotated[str, StringConstraints(strip_whitespace=True, to_lower=True, min_length=3, max_length=40, pattern=r'^[A-Za-z0-9][A-Za-z0-9._-]*$')]
    display_name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
    role: Literal['author', 'reviewer', 'approver', 'administrator', 'approver,administrator'] = 'author'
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


PolicyDocument.model_rebuild()


class FinderFacts(BaseModel):
    """0.99.27 (EDR-H66): the facts the user has confirmed in the assessment finder; an absent fact is unknown, never a default."""
    model_config = ConfigDict(extra='forbid')
    component: Literal['cylinder', 'sphere', 'plate', 'nozzle', 'bar', 'bolt', 'ring_stiffened_cylinder', 'fillet_tee_joint', 'elbow', 'plate_with_hole'] | None = None
    crack: Literal['surface', 'through_wall', 'embedded', 'corner'] | None = None
    orientation: Literal['longitudinal', 'circumferential'] | None = None
    extent: Literal['finite', 'full'] | None = None
    surface: Literal['inside', 'outside'] | None = None
    loading: Literal['pressure', 'membrane_bending', 'polynomial', 'force_moment'] | None = None
    joint: Literal['none', 'longitudinal_seam', 'circumferential_girth', 'tee_fillet', 'nozzle_corner', 'branch_connection', 'repair'] | None = None
    objective: Literal['assessment', 'screening', 'remaining_life', 'fatigue_growth', 'lbb', 'toughness', 'residual_stress', 'stress_input'] | None = None


class FinderInterpret(BaseModel):
    """0.99.29 (EDR-H68): a description for the finder's model to read, with the facts already confirmed (never changed by the answer)."""
    model_config = ConfigDict(extra='forbid')
    query: str = Field(min_length=3, max_length=500)
    facts: FinderFacts = Field(default_factory=FinderFacts)


class FinderSearch(BaseModel):
    """0.99.27: a finder search: words (a description, an identifier or a clause) and the confirmed facts."""
    model_config = ConfigDict(extra='forbid')
    query: str = Field(default='', max_length=500)
    facts: FinderFacts = Field(default_factory=FinderFacts)
    limit: int = Field(default=12, ge=1, le=50)

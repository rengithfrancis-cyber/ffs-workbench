import math
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator, model_serializer

Number = Annotated[float, Field(allow_inf_nan=False)]
Positive = Annotated[float, Field(gt=0, allow_inf_nan=False)]
Nonnegative = Annotated[float, Field(ge=0, allow_inf_nan=False)]
Finite = Annotated[float, Field(allow_inf_nan=False)]
SourceNote = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)]


class GeometryRatios(BaseModel):
    model_config = ConfigDict(extra="forbid")
    t_over_ri: Positive
    a_over_c: Annotated[float, Field(gt=0, le=2, allow_inf_nan=False)]   # 0.99.60 (EDR-H97): the Table 9B.12/9B.13 rows are tabulated to a/c = 2.0
    a_over_t: Annotated[float, Field(gt=0, lt=1, allow_inf_nan=False)]


class ExampleCoefficients(BaseModel):
    model_config = ConfigDict(extra="forbid")
    mode: Literal['example'] = 'example'


class TableCoefficients(BaseModel):
    model_config = ConfigDict(extra="forbid")
    # Method and inside/outside table are derived from the selected solution.
    mode: Literal['table_9b'] = 'table_9b'


class ManualCoefficients(BaseModel):
    model_config = ConfigDict(extra="forbid")
    mode: Literal['manual'] = 'manual'
    method: Literal['KCSCLE1', 'KCSCLE2']
    # Legacy manual rows were inside-only. Never infer outside from the template.
    surface: Literal['inside', 'outside'] = 'inside'
    a0: list[Number] = Field(min_length=7, max_length=7)
    a1: list[Number] | None = Field(default=None, min_length=7, max_length=7)
    geometry: GeometryRatios
    source: SourceNote
    entered_by: SourceNote

    @model_validator(mode='after')
    def required_vectors(self):
        if self.method == 'KCSCLE2' and self.a1 is None:
            raise ValueError('Polynomial loading requires all seven A1 coefficients as well as A0.')
        return self


CoefficientInput = Annotated[ExampleCoefficients | ManualCoefficients | TableCoefficients, Field(discriminator='mode')]


class ManualXi(BaseModel):
    model_config = ConfigDict(extra="forbid")
    xi: Nonnegative | None = None
    bound_lr: Nonnegative | None = None
    bound_x: Nonnegative | None = None
    source: str = Field(default='', max_length=2000)


LR_MAX_BASIS = {'yield_plateau': (1.00, 'Figure 9.19 note 2(a): yield-point plateau (strain hardening exponent > 15)'),
                'a508': (1.15, 'Figure 9.19 note 2(b): ASTM A508'),
                'c_mn': (1.25, 'Figure 9.19 note 2(c): C-Mn steels'),
                'austenitic': (1.80, 'Figure 9.19 note 2(d): austenitic stainless steels'),
                'unknown': (1.00, 'Figure 9.19 note 2(f): strain-hardening characteristics unknown')}


class RedundancyCutoff(BaseModel):
    """Figure 9.19 note 3 / 9C.2.5.2(b): an Lr cut-off extended for a redundant structure to the value relating to global collapse,
    confirmed by analysis that plasticity at the cracked section is contained (0.89.0, EDR-C100)."""
    model_config = ConfigDict(extra='forbid')
    lr_max: Annotated[float, Field(gt=0, le=5, allow_inf_nan=False)]
    collapse_basis: SourceNote             # the analysis showing global collapse occurs after Lr,max and the plasticity is contained
    constraint_note: SourceNote            # ferritic steels: local constraint does not induce cleavage (9C.2.5.2(b))


class FadOptions(BaseModel):
    model_config = ConfigDict(extra="forbid")
    base_constraint: Literal['plane_strain', 'plane_stress'] = 'plane_strain'
    edge_constraint: Literal['plane_strain', 'plane_stress'] = 'plane_stress'
    lr_max: Annotated[float, Field(gt=0, le=1, allow_inf_nan=False)] = 1.0
    interaction_mode: Literal['published_example', 'manual', 'table_9_3'] = 'published_example'
    base: ManualXi | None = None
    edge: ManualXi | None = None
    # STEP 12.1 cut-off (Figure 9.19 note 2): 'entered' keeps lr_max as the cut-off; a material class takes the printed value;
    # 'flow_stress' takes σf/σys with σf = (σys + σuts)/2 (Annex 2E) from the tensile strength at the assessment temperature.
    lr_max_basis: Literal['entered', 'yield_plateau', 'a508', 'c_mn', 'austenitic', 'flow_stress', 'unknown'] = 'entered'
    tensile_strength: Positive | None = None
    cutoff_source: SourceNote | None = None
    redundancy_cutoff: RedundancyCutoff | None = None   # 0.89.0, Figure 9.19 note 3
    # 0.99.14 (EDR-H53): Figure 9.19 note 4 — with Lr,max = 1.0 the FAD may be Eq. 9.23 instead of Eq. 9.22.
    curve: Literal['eq_9_22', 'eq_9_23'] = 'eq_9_22'

    @model_serializer(mode='wrap')
    def _drop_default_cutoff(self, handler):
        # Records keep their earlier shape while the entered cut-off is used (no basis, tensile strength or source keys).
        data = handler(self)
        if self.curve == 'eq_9_22':
            data.pop('curve', None)
        if self.redundancy_cutoff is None:
            data.pop('redundancy_cutoff', None)
        if self.lr_max_basis == 'entered' and self.tensile_strength is None and not self.cutoff_source:
            for key in ('lr_max_basis', 'tensile_strength', 'cutoff_source'):
                data.pop(key, None)
        return data

    @model_validator(mode='after')
    def check_cutoff(self):
        if self.lr_max_basis == 'flow_stress' and self.tensile_strength is None:
            raise ValueError('The flow-stress cut-off Lr,max = σf/σys needs the tensile strength at the assessment temperature (Figure 9.19 note 2(e)).')
        if self.lr_max_basis not in ('entered', 'unknown') and not (self.cutoff_source or '').strip():
            raise ValueError('A material-class or flow-stress cut-off needs its basis (material specification, heat data or stress–strain evidence).')
        return self


class MaterialFadCurve(BaseModel):
    """Level 3 Method B material-specific FAD input (9.4.4.1(b)): the stress–strain curve of the base or
    weld metal containing the flaw at the assessment temperature, with provenance. HAZ is refused by the
    calculator (the clause excludes it). Stresses use the assessment's stress unit; strains are ratios."""
    model_config = ConfigDict(extra='forbid')
    metal: Literal['base', 'weld', 'haz']
    modulus: Positive
    yield_strength: Positive          # 0.2% offset at the assessment temperature; must equal the Lr yield
    tensile_strength: Positive
    data_type: Literal['engineering', 'true'] = 'engineering'
    strain_basis: Literal['total_true', 'plastic'] = 'total_true'   # 'plastic' is refused with guidance
    points: Annotated[list[Annotated[list[float], Field(min_length=2, max_length=2)]],
                      Field(min_length=2, max_length=200)]
    source: SourceNote                # provenance: material, specification, test report, temperature basis


class SuppliedToughness(BaseModel):
    model_config = ConfigDict(extra='forbid')
    mode: Literal['supplied'] = 'supplied'


class IndexedToughness(BaseModel):
    model_config = ConfigDict(extra='forbid')
    mode: Literal['indexed_curve'] = 'indexed_curve'
    curve: Literal['KIC', 'KIR']
    reference_temperature: Number | None = None
    reference_source: SourceNote
    applicability_note: SourceNote
    upper_shelf_toughness: Positive | None = None
    # 0.92.0 (owner's Kmat workbook, ASME XI sheet): T_ref from the exemption-curve Charpy transition (9F.29) and the hydrogen rule.
    tref_method: Literal['supplied', 'charpy_exemption', 'table_9_2'] = 'supplied'   # 0.99.73 (owner decision 2026-11-02, EDR-H98): Part 9 Table 9.2
    exemption_curve: Literal['A', 'B', 'C', 'D'] | None = None
    specified_yield: Positive | None = None       # σmsys, input stress unit
    steel_type: Literal['carbon', 'low_alloy'] = 'carbon'
    charpy_energy: Positive | None = None         # C_V for T_ref; blank: 20 J / 15 ft·lb (carbon) or 27 J / 20 ft·lb (low alloy), 9F.2.4.3
    hydrogen: Literal['yes', 'no', 'unknown'] | None = None   # can the service cause hydrogen embrittlement? yes/unknown → KIR

    @model_serializer(mode='wrap')
    def _drop_defaults(self, handler):
        data = handler(self)
        if self.tref_method == 'supplied':
            for k in ('tref_method', 'exemption_curve', 'specified_yield', 'steel_type', 'charpy_energy'):
                data.pop(k, None)
        if self.hydrogen is None:
            data.pop('hydrogen', None)
        return data

    @model_validator(mode='after')
    def check_tref(self):
        if self.tref_method == 'supplied' and self.reference_temperature is None:
            raise ValueError('A supplied reference temperature T_ref is needed (or derive it from the exemption curve, 9F.29).')
        if self.tref_method == 'charpy_exemption' and None in (self.exemption_curve, self.specified_yield):
            raise ValueError('9F.29 needs the ASME exemption curve and the specified minimum yield strength.')
        if self.tref_method == 'table_9_2' and None in (self.exemption_curve, self.specified_yield):
            raise ValueError('Table 9.2 needs the ASME exemption curve and the specified minimum yield strength.')
        if self.hydrogen in ('yes', 'unknown') and self.curve == 'KIC':
            raise ValueError('Hydrogen embrittlement possible or unknown: use the crack-arrest curve KIR (9F.4.6.2; owner workbook rule).')
        return self


class AsmeViiiToughness(BaseModel):
    """9F.3.5: dynamic K_Id or static K_IC consistent with the ASME VIII Div 1/2 exemption curves (Eqs. 9F.40–9F.43)."""
    model_config = ConfigDict(extra='forbid')
    mode: Literal['asme_viii'] = 'asme_viii'
    exemption_curve: Literal['A', 'B', 'C', 'D']
    specified_yield: Positive                     # σmsys, input stress unit
    rate: Literal['static', 'dynamic'] = 'static'
    reference_source: SourceNote
    applicability_note: SourceNote


class TestDataToughness(BaseModel):
    """Kmat directly from a fracture toughness test result: critical J (Eq. 9F.76) or CTOD (Eqs. 9F.77/9F.78), no size adjustment."""
    model_config = ConfigDict(extra='forbid')
    mode: Literal['test_data'] = 'test_data'
    test_input: Literal['j', 'ctod']
    test_j: Positive | None = None                # in·lb/in² (US) or kJ/m² (SI)
    test_ctod: Positive | None = None             # in (US) or mm (SI)
    test_m: Positive = 1.4                        # CTOD constraint factor m (default 1.4 per the workbook unless better data exist)
    modulus: Positive
    poisson: Annotated[float, Field(ge=0, lt=0.5, allow_inf_nan=False)] = 0.3
    test_yield: Positive | None = None
    test_tensile: Positive | None = None
    reference_source: SourceNote
    applicability_note: SourceNote

    @model_validator(mode='after')
    def check_inputs(self):
        if self.test_input == 'j' and self.test_j is None:
            raise ValueError('Enter the critical J from the test.')
        if self.test_input == 'ctod' and None in (self.test_ctod, self.test_yield, self.test_tensile):
            raise ValueError('CTOD needs δcrit, the yield and the tensile strength at the test temperature (Eqs. 9F.77/9F.78).')
        return self


class UpperShelfCharpyToughness(BaseModel):
    """9F.4.4.2 Option A: upper-shelf toughness from the upper-shelf Charpy energy (Wallin J1mm correlation, Eqs. 9F.86–9F.90)."""
    model_config = ConfigDict(extra='forbid')
    mode: Literal['upper_shelf_charpy'] = 'upper_shelf_charpy'
    cv_upper_shelf: Positive | None = None        # full-size upper-shelf Charpy energy: J (SI) or ft·lb (US); Option A
    correlation: Literal['median', 'lower_bound'] = 'lower_bound'
    modulus: Positive | None = None               # E at the assessment temperature (stress unit); Option A
    poisson: Annotated[float, Field(gt=0, lt=0.5)] = 0.3
    reference_source: SourceNote
    applicability_note: SourceNote
    option: Literal['A', 'B'] = 'A'               # 0.92.0: Option B (9F.91/9F.92)
    chemistry: Literal['unknown', 'qualified'] = 'unknown'   # B: qualified = low-sulfur CS (≤ 0.01 %), 1.25Cr-0.5Mo X̄ ≤ 15, 2.25Cr-1Mo J ≤ 150

    @model_serializer(mode='wrap')
    def _drop_option_defaults(self, handler):
        data = handler(self)
        if self.option == 'A':
            data.pop('option', None); data.pop('chemistry', None)
        return data

    @model_validator(mode='after')
    def check_option(self):
        if self.option == 'A' and None in (self.cv_upper_shelf, self.modulus):
            raise ValueError('9F.4.4.2 Option A needs the upper-shelf Charpy energy and the elastic modulus.')
        return self


class AusteniticTableToughness(BaseModel):
    """9F.4.12: Jc from Table 9F.2 / 9F.2M for austenitic stainless steels (Types 304, 308, 309, 316, 321, 347), converted by Eq. 9F.36."""
    model_config = ConfigDict(extra='forbid')
    mode: Literal['austenitic_table'] = 'austenitic_table'
    condition: Literal['wrought', 'gta_weld', 'sa_weld']
    bound: Literal['mean', 'lower_bound'] = 'lower_bound'
    modulus: Positive
    poisson: Annotated[float, Field(gt=0, lt=0.5)] = 0.3
    reference_source: SourceNote
    applicability_note: SourceNote


class TeeJunctionOptions(BaseModel):
    """9B.12.2 general solution: a surface, through-wall or embedded crack at a tee-junction fillet weld assessed with the listed
    component solution and σ(x) computed for the uncracked junction including the fillet-weld geometry (Figure 9B.33(b))."""
    model_config = ConfigDict(extra='forbid')
    junction: Literal['flat_plate', 'longitudinal_cylinder', 'circumferential_cylinder', 'sphere']
    weld_description: SourceNote                  # the fillet weld and attachment (size, geometry, loads)
    stress_basis: SourceNote                      # how σ(x) normal to the crack plane was obtained for the uncracked junction
    stiffness_note: SourceNote | None = None      # whether the crack reduces the junction stiffness significantly (9B.12.2)


class TemperEmbrittlement(BaseModel):
    """9F.4.7: Cr-Mo temper embrittlement from chemistry (weight percent) or the conservative defaults."""
    model_config = ConfigDict(extra='forbid')
    grade: Literal['1.25cr_0.5mo', '2.25cr_1mo_base', '2.25cr_1mo_weld']
    x_bar: Nonnegative | None = None
    j_factor: Nonnegative | None = None
    tramp_p: Nonnegative | None = None
    tramp_sb: Nonnegative | None = None
    tramp_sn: Nonnegative | None = None
    tramp_as: Nonnegative | None = None
    tramp_mn: Nonnegative | None = None
    tramp_si: Nonnegative | None = None
    vintage: Literal['post_1990', '1975_1990', 'pre_1975'] | None = None


class HydrogenEffect(BaseModel):
    """9F.4.6.2: dissolved hydrogen in ferritic steel."""
    model_config = ConfigDict(extra='forbid')
    concentration_ppm: Nonnegative
    material: Literal['2.25cr_1mo', '2.25cr_1mo_v', 'carbon_or_low_chrome']
    alternative_shift: Number | None = None            # 2.25Cr-1Mo: shift from data for the material (input temperature unit)
    alternative_basis: SourceNote | None = None

    @model_validator(mode='after')
    def check_alternative(self):
        if self.alternative_shift is not None and not self.alternative_basis:
            raise ValueError('An alternative hydrogen temperature shift needs the data it comes from (9F.4.6.2(a)(1)).')
        return self


class T0Adjustments(BaseModel):
    """0.89.0: Master Curve T0 adjustments for loading rate (9F.4.5), hydrogen (9F.4.6.2) and temper embrittlement (9F.4.7)."""
    model_config = ConfigDict(extra='forbid')
    loading_rate: Literal['static', 'dynamic', 'arrest'] = 'static'
    k_rate_dynamic: Positive | None = None             # K̇ in MPa√m/s (SI) or ksi√in/s (US)
    k_rate_static: Positive | None = None              # default 1 MPa√m/s (0.91 ksi√in/s)
    nickel_percent: Nonnegative | None = None          # arrest: Ni > 1 % uses 9F.100/9F.101
    hydrogen: HydrogenEffect | None = None
    temper_embrittlement: TemperEmbrittlement | None = None
    basis: SourceNote                                  # why these adjustments apply (service, loading event, chemistry source)

    @model_validator(mode='after')
    def check_rate(self):
        if self.loading_rate == 'dynamic' and self.k_rate_dynamic is None:
            raise ValueError('Dynamic loading (9F.4.5.2) needs the stress-intensity rate K̇ of the event.')
        return self


class Constraint9H(BaseModel):
    """Annex 9H: constraint-modified Master Curve toughness for surface flaws (0.90.1, EDR-C102)."""
    model_config = ConfigDict(extra='forbid')
    probability: Annotated[float, Field(gt=0, lt=1, allow_inf_nan=False)] = 0.05      # STEP 10 Pf
    primary_membrane: Number | None = None      # σm^P linearised over 0 ≤ x ≤ a (input stress unit), when not derived from the profile
    primary_bending: Number | None = None
    primary_basis: SourceNote | None = None
    material_note: SourceNote                   # carbon or low-alloy steel in the transition region, no overlay or cladding (9H.1.2)
    linearity_note: SourceNote                  # the stresses over 0 ≤ x ≤ a are represented by membrane and bending (9H.1.2)

    @model_validator(mode='after')
    def check_primary(self):
        if self.primary_membrane is not None and not self.primary_basis:
            raise ValueError('A supplied linearised primary stress needs its basis (Eqs. 9H.1/9H.2).')
        return self


class MasterCurveToughness(BaseModel):
    """9F.4.3 Master Curve toughness at a cumulative probability, capped by an upper-shelf value."""
    model_config = ConfigDict(extra='forbid')
    mode: Literal['master_curve'] = 'master_curve'
    t0_method: Literal['supplied', 'exemption_curve', 'cvn_single', 'cvn_t28', 'toughness_tests'] = 'supplied'
    reference_temperature: Number | None = None  # T0 when supplied, input temperature unit
    exemption_curve: Literal['A', 'B', 'C', 'D'] | None = None
    sulfur: Literal['low', 'high'] | None = None
    specified_yield: Positive | None = None  # input stress unit, for Option A
    # Option B (one average full-size CVN result) / Option C (T28J or T20ft-lb known); energies in J (SI) or ft-lb (US).
    cv: Positive | None = None
    cv_temperature: Number | None = None
    cv_lower_shelf: Positive | None = None
    cv_upper_shelf: Positive | None = None
    shear_area: Annotated[float, Field(gt=0, le=100, allow_inf_nan=False)] | None = None
    microstructure: Literal['ferritic', 'duplex'] = 'ferritic'
    tanh_c: Positive | None = None
    t_reference: Number | None = None
    # Option D (lowest of three transition-region tests at one temperature).
    test_input: Literal['k', 'j', 'ctod'] = 'k'
    test_temperature: Number | None = None
    test_toughness: Positive | None = None
    test_j: Positive | None = None
    test_ctod: Positive | None = None
    test_m: Positive | None = None
    test_modulus: Positive | None = None
    test_poisson: Annotated[float, Field(ge=0, lt=0.5, allow_inf_nan=False)] = 0.3
    test_yield: Positive | None = None
    test_tensile: Positive | None = None
    test_thickness: Positive | None = None
    probability: Annotated[float, Field(gt=0, lt=1, allow_inf_nan=False)] = 0.05
    upper_shelf_toughness: Positive | None = None
    reference_source: SourceNote
    applicability_note: SourceNote
    t0_adjustments: T0Adjustments | None = None    # 0.89.0
    constraint_9h: Constraint9H | None = None      # 0.90.1
    modern_cr_mo: bool = False                     # 0.98.16: API 934 Cr-Mo steel, 9F.4.3.4 statement recorded

    @model_serializer(mode='wrap')
    def _drop_no_adjustment(self, handler):
        data = handler(self)
        if self.t0_adjustments is None:
            data.pop('t0_adjustments', None)
        if self.constraint_9h is None:
            data.pop('constraint_9h', None)
        if not self.modern_cr_mo:
            data.pop('modern_cr_mo', None)
        return data

    @model_validator(mode='after')
    def check_t0(self):
        if self.t0_method == 'supplied' and self.reference_temperature is None:
            raise ValueError('A supplied Master Curve T0 needs its reference temperature.')
        if self.t0_method == 'exemption_curve' and None in (self.exemption_curve, self.sulfur, self.specified_yield):
            raise ValueError('9F.4.3.2 Option A needs the ASME exemption curve, sulfur class and specified minimum yield strength.')
        if self.t0_method == 'cvn_single':
            if None in (self.cv, self.cv_temperature, self.specified_yield):
                raise ValueError('9F.4.3.2 Option B needs the average full-size CVN energy, its test temperature and the specified minimum yield strength.')
            if self.cv_upper_shelf is None and self.shear_area is None and self.sulfur is None:
                raise ValueError('Option B needs the upper-shelf energy, the percent shear area or the sulfur class (Eqs. 9F.62–9F.67).')
        if self.t0_method == 'cvn_t28' and None in (self.t_reference, self.cv_upper_shelf, self.specified_yield):
            raise ValueError('9F.4.3.2 Option C needs T28J (T20ft-lb), the upper-shelf energy and the specified minimum yield strength.')
        if self.t0_method == 'toughness_tests':
            required = {'k': (self.test_toughness,), 'j': (self.test_j, self.test_modulus),
                        'ctod': (self.test_ctod, self.test_m, self.test_modulus, self.test_yield, self.test_tensile)}[self.test_input]
            if None in (self.test_temperature, self.test_thickness, *required):
                raise ValueError('9F.4.3.2 Option D needs the test temperature, specimen thickness and the lowest measured K, J or CTOD with its properties.')
        return self


class UniformResidual(BaseModel):
    model_config = ConfigDict(extra='forbid')
    mode: Literal['uniform'] = 'uniform'
    source: SourceNote | None = None          # basis of the uniform value (test data, source report, "remote from welds"); 0.81.0

    @model_serializer(mode='wrap')
    def _drop_empty_source(self, handler):
        data = handler(self)
        if self.source is None:
            data.pop('source', None)
        return data


class NoSecondary(BaseModel):
    model_config = ConfigDict(extra='forbid')
    mode: Literal['none'] = 'none'


class PolynomialProfile(BaseModel):
    """A fourth-order residual or secondary profile entered directly. For a residual profile the optional basis records the 9D.2.7
    alternative route (literature, measurement, experimental or numerical analysis) or a 9D.2.8 welding simulation (0.98.13, EDR-C124)."""
    model_config = ConfigDict(extra='forbid')
    mode: Literal['polynomial'] = 'polynomial'
    coefficients: list[Number] = Field(min_length=5, max_length=5)
    source: SourceNote
    basis: Literal['literature', 'measurement', 'experimental_analysis', 'numerical_analysis', 'welding_simulation', 'other'] | None = None

    @model_serializer(mode='wrap')
    def _drop_empty_basis(self, handler):
        data = handler(self)
        if self.basis is None:
            data.pop('basis', None)
        return data


class ExampleWeldResidual(BaseModel):
    model_config = ConfigDict(extra='forbid')
    mode: Literal['weld_9_5'] = 'weld_9_5'
    weld_yield_strength: Positive
    weld_width: Positive
    distance: Nonnegative
    source: SourceNote
    applicability_note: SourceNote


class PressureTestReduction(BaseModel):
    """9D.4.2: a quantified reduction of the as-welded residual stress by a pressure test after welding (0.89.0, EDR-E05)."""
    model_config = ConfigDict(extra='forbid')
    factor: Annotated[float, Field(gt=0, le=1, allow_inf_nan=False)]   # multiplier on the as-welded distribution
    basis: SourceNote                                                  # how the reduction was quantified (test conditions, geometry, reference)
    flaw_timing: Literal['after_test', 'before_test', 'unknown']       # whether the flaw formed after the test (9D.4.2)


class Annex9DResidual(BaseModel):
    """Annex 9D through-wall profile at a butt weld (cylinder 9D.5/9D.6, sphere 9D.7/9D.8, storage tank 9D.9), a repair weld (9D.12),
    a 9D.10 nozzle corner joint / piping branch connection, or a 9D.11 tee joint (input units)."""
    model_config = ConfigDict(extra='forbid')

    @model_serializer(mode='wrap')
    def _drop_no_pressure_test(self, handler):
        data = handler(self)
        if self.pressure_test is None:
            data.pop('pressure_test', None)
        return data
    mode: Literal['annex_9d'] = 'annex_9d'
    weld: Literal['longitudinal_seam', 'circumferential_girth', 'repair', 'corner_joint', 'branch_connection', 'tee_joint']
    condition: Literal['as_welded', 'pwht_uniform'] = 'as_welded'
    yield_basis: Literal['specified_minimum', 'actual'] = 'specified_minimum'
    yield_strength: Positive
    # The surface, in the assessment frame (x = 0 at the cracked surface; the inside surface of the cylinder templates), at which
    # the clause's local coordinate starts: 'inside' keeps the clause's x, 'outside' reflects it through the wall (9D.2.6).
    reference_surface: Literal['inside', 'outside'] = 'inside'
    weld_width: Positive | None = None
    distance: Nonnegative | None = None
    # Butt welds: the shell the clause is read for, and the residual stress direction relative to the weld seam. A blank direction
    # keeps the longitudinal-flaw reading (seam perpendicular 9D.6.1, girth parallel 9D.5.2); 'parallel' at a seam (9D.6.2) and
    # 'perpendicular' at a girth weld (9D.5.1, by heat input, attenuation needing the mean radius r) are for circumferential flaws.
    shell: Literal['cylinder', 'sphere', 'storage_tank'] | None = None
    direction: Literal['perpendicular', 'parallel'] | None = None
    heat_input: Literal['high', 'medium', 'low'] | None = None
    mean_radius: Positive | None = None
    # 9D.5.1(a): the linear heat input q = I·V/u (Eq. 9D.5, J/mm with mm/s) or 0.06·I·V/u (Eq. 9D.6, kJ/in with in/min), or q directly;
    # q/t against 50 and 120 J/mm² (32.3 and 77.4 kJ/in²) sets the class, with medium/low austenitic welds taking the low distribution.
    arc_current: Positive | None = None
    arc_voltage: Positive | None = None
    travel_speed: Positive | None = None
    heat_input_rate: Positive | None = None
    weld_material: Literal['ferritic', 'austenitic'] | None = None
    # Table 9D.1 / 9D.1M: heat input by welding process when the procedure is unknown (average or upper bound).
    welding_process: Literal['SMAW', 'SAW', 'GTAW', 'GMAW'] | None = None
    heat_input_bound: Literal['average', 'upper_bound'] | None = None
    pressure_test: PressureTestReduction | None = None   # 0.89.0, 9D.4.2
    # 9D.11 tee joints: the member containing the flaw and, for the two-piece main-plate distribution, the polynomial fit used.
    tee_member: Literal['main_plate', 'stay_plate'] | None = None
    profile_fit: Literal['full_thickness', 'crack_face'] | None = None
    # 9D.12 repair weld: repair depth tw from the last-pass surface, the original joint for attenuation, and the polynomial basis.
    repair_depth: Positive | None = None
    original_weld: Literal['longitudinal_seam', 'circumferential_girth'] | None = None
    repair_fit: Literal['crack_depth_fit', 'uniform_upper_bound'] | None = None
    # 9D.12.1(a): a repair deep enough to dominate (Eqs. 9D.64/9D.65), or, for shallow repairs and flaws opposite the repair,
    # the original as-welded distribution modified by yield over the repair depth.
    repair_basis: Literal['repair_dominant', 'original_modified'] | None = None
    original_reference_surface: Literal['inside', 'outside'] | None = None
    # 9D.10 corner joints at nozzles and 9D.10.4 piping branch connections.
    corner_direction: Literal['perpendicular', 'parallel'] | None = None
    corner_joint: Literal['set_in', 'set_on', 'pad_fillet'] | None = None
    corner_member: Literal['shell', 'nozzle_neck'] | None = None
    corner_shell_thickness: Positive | None = None
    corner_shell_radius: Positive | None = None
    branch_material: Literal['ferritic', 'austenitic'] | None = None
    source: SourceNote
    applicability_note: SourceNote

    @model_validator(mode='after')
    def check_attenuation(self):
        corner = self.weld in ('corner_joint', 'branch_connection')
        butt = self.weld in ('longitudinal_seam', 'circumferential_girth')
        if self.weld == 'tee_joint':
            if self.weld_width is not None:
                raise ValueError('The 9D.11 tee-joint attenuation is by distance y from the plate face in multiples of t (9D.58/9D.59); no weld width is used.')
            if self.repair_depth is not None or self.original_weld is not None or self.repair_fit is not None or self.repair_basis is not None \
                    or self.original_reference_surface is not None or self.corner_direction is not None or self.corner_joint is not None \
                    or self.corner_member is not None or self.corner_shell_thickness is not None or self.corner_shell_radius is not None \
                    or self.branch_material is not None or self.heat_input is not None or self.mean_radius is not None or self.shell is not None \
                    or self.arc_current is not None or self.arc_voltage is not None or self.travel_speed is not None \
                    or self.heat_input_rate is not None or self.weld_material is not None or self.welding_process is not None or self.heat_input_bound is not None:
                raise ValueError('Repair, corner-joint, heat-input, mean-radius and shell fields do not apply to the 9D.11 tee-joint profile.')
            if self.tee_member is None:
                object.__setattr__(self, 'tee_member', 'main_plate')
            if self.profile_fit is not None and self.tee_member != 'main_plate':
                raise ValueError('The profile fit applies to the two-piece main-plate distribution only; the stay-plate distribution is a printed quartic.')
            return self
        if self.tee_member is not None or self.profile_fit is not None:
            raise ValueError('The tee-joint member and profile fit apply to the 9D.11 tee-joint profile only.')
        if not butt and (self.shell is not None or self.direction is not None or self.heat_input is not None or self.mean_radius is not None):
            raise ValueError('The shell, stress direction, heat input and mean radius apply to seam and girth butt welds only (9D.5–9D.9).')
        if butt:
            direction = self.direction or ('perpendicular' if self.weld == 'longitudinal_seam' else 'parallel')
            girth_perpendicular = self.weld == 'circumferential_girth' and direction == 'perpendicular' and (self.shell or 'cylinder') != 'storage_tank'
            params = (self.arc_current, self.arc_voltage, self.travel_speed)
            if any(v is not None for v in params) and not all(v is not None for v in params):
                raise ValueError('The heat input from welding parameters needs the current, voltage and travel speed together (Eqs. 9D.5/9D.6).')
            if all(v is not None for v in params) and self.heat_input_rate is not None:
                raise ValueError('Enter either the welding parameters or the heat input q, not both.')
            if self.welding_process is not None and (self.heat_input_rate is not None or all(v is not None for v in params)):
                raise ValueError('Enter the welding process (Table 9D.1) only when neither q nor the welding parameters are known.')
            if self.heat_input_bound is not None and self.welding_process is None:
                raise ValueError('The Table 9D.1 bound needs the welding process.')
            if not girth_perpendicular and (self.heat_input_rate is not None or any(v is not None for v in params) or self.weld_material is not None
                                            or self.welding_process is not None or self.heat_input_bound is not None):
                raise ValueError('The heat input and weld material family apply to the girth-weld distribution perpendicular to the weld (9D.5.1) only.')
            if girth_perpendicular and self.condition == 'as_welded' and self.heat_input is None \
                    and self.heat_input_rate is None and self.welding_process is None and not all(v is not None for v in params):
                raise ValueError('The 9D.5.1 girth-weld distribution perpendicular to the weld needs the linear heat input class (high, medium or low; '
                                 'Eqs. 9D.5–9D.9, Table 9D.1 when unknown; low is the conservative bound).')
            if girth_perpendicular and self.condition == 'as_welded' and self.distance is not None and self.mean_radius is None:
                raise ValueError('The 9D.5.1(c) attenuation ends at 2√(rt): enter the mean radius r (the chord radius rc for a sphere, 9D.7.1(b)).')
            if not girth_perpendicular and (self.heat_input is not None or self.mean_radius is not None):
                raise ValueError('The heat input and mean radius apply to the girth-weld distribution perpendicular to the weld (9D.5.1) only.')
        if corner:
            if self.corner_direction is None or self.corner_member is None:
                raise ValueError('The 9D.10 profiles need the stress direction (perpendicular or parallel to the weld seam) and the member the flaw is in (shell or nozzle neck).')
            if self.weld == 'corner_joint' and self.corner_joint is None:
                raise ValueError('Select the corner-joint configuration: set-in (9D.10.1), set-on (9D.10.2) or reinforcing-pad fillet (9D.10.3).')
            if self.weld == 'branch_connection':
                if self.branch_material is None:
                    raise ValueError('The 9D.10.4 branch-connection profile needs the material family (ferritic, Eqs. 9D.45/9D.47, or austenitic, Eqs. 9D.46/9D.48).')
                if self.corner_joint is None:
                    object.__setattr__(self, 'corner_joint', 'set_in')  # attenuation "as appropriate" (9D.10.4); set-in is the base case
            if self.distance is not None and self.condition == 'as_welded':
                if self.corner_direction == 'perpendicular' and self.corner_joint == 'pad_fillet' and self.weld_width is None:
                    raise ValueError('The pad fillet-weld attenuation (Eqs. 9D.43/9D.44) needs the weld width w.')
                if (self.corner_direction == 'perpendicular' and self.corner_member == 'shell'
                        and self.corner_joint != 'pad_fillet' and self.corner_shell_radius is None):
                    raise ValueError('The shell attenuation end Ls (Eqs. 9D.31-9D.33) needs the shell mean radius rs.')
            if self.repair_depth is not None or self.original_weld is not None or self.repair_fit is not None or self.repair_basis is not None:
                raise ValueError('Repair fields apply to 9D.12 repair welds only.')
            return self
        if self.corner_direction is not None or self.corner_joint is not None or self.corner_member is not None \
                or self.corner_shell_thickness is not None or self.corner_shell_radius is not None or self.branch_material is not None:
            raise ValueError('The corner-joint fields apply to the 9D.10 corner-joint and branch-connection profiles only.')
        if (self.weld_width is None) != (self.distance is None):
            raise ValueError('Annex 9D attenuation needs both the weld width w and the distance y from the weld centerline, or neither.')
        if self.weld == 'repair':
            if self.repair_depth is None:
                raise ValueError('A 9D.12 repair weld needs the repair depth tw.')
            if self.condition != 'as_welded':
                raise ValueError('9D.12 gives as-welded repair profiles only; 9D.4.1 PWHT values are not applied to repairs here.')
            if self.weld_width is not None and self.original_weld is None:
                raise ValueError('Repair attenuation follows the original weld joint (9D.12.1(b)): select the original seam or girth weld.')
            if self.repair_basis == 'original_modified' and self.original_weld is None:
                raise ValueError('The original distribution modified by yield (9D.12.1(a)) needs the original seam or girth weld.')
        elif (self.repair_depth is not None or self.original_weld is not None or self.repair_fit is not None
              or self.repair_basis is not None or self.original_reference_surface is not None):
            raise ValueError('Repair depth, original weld and repair fit apply to 9D.12 repair welds only.')
        return self


class StressProfiles(BaseModel):
    model_config = ConfigDict(extra='forbid')
    residual: Annotated[UniformResidual | PolynomialProfile | ExampleWeldResidual | Annex9DResidual, Field(discriminator='mode')] = Field(default_factory=UniformResidual)
    secondary: Annotated[NoSecondary | PolynomialProfile, Field(discriminator='mode')] = Field(default_factory=NoSecondary)


class Inputs(BaseModel):
    model_config = ConfigDict(extra="forbid")
    unit_system: Literal["US", "SI"]
    # 0.94.0 (EDR-H31): an input the selected route does not use may be blank (None); the record then holds no invented value.
    # relevance.complete_inputs refuses a blank the route uses and supplies neutral values for the calculation only.
    inside_radius: Positive | None
    thickness: Positive
    depth: Positive | None
    half_length: Positive | None
    pressure: Nonnegative | None
    primary_stress: list[Number] = Field(min_length=5, max_length=5)
    residual_stress: Nonnegative | None
    yield_strength: Positive
    toughness: Positive | None
    temperature: Number | None

    @model_validator(mode="after")
    def check_geometry(self):
        if self.depth is not None and self.depth >= self.thickness:
            raise ValueError("Surface crack depth must be less than the assessment wall thickness.")
        # 0.99.60 (EDR-H97): the a/c ≤ 1 refusal that lived here is applied by the engine route by route (engine.aspect_guard): the
        # longitudinal semi-elliptical cylinder route takes a/c to 2.0 with Tables 9B.12/9B.13 and 9C.2; every other route keeps a/c ≤ 1.
        if self.temperature is not None and self.temperature < (-459.67 if self.unit_system == "US" else -273.15):
            raise ValueError("Temperature cannot be below absolute zero.")
        return self


Angle = Annotated[float, Field(ge=0, le=90, allow_inf_nan=False)]


class FlawEntry(BaseModel):
    """One individually characterized flaw (input length unit): a surface flaw of depth a, or (0.99.17, EDR-H56) an embedded flaw of
    height 2a at ligament d from the same reference surface."""
    model_config = ConfigDict(extra='forbid')
    label: str = Field(default='', max_length=120)
    plane_offset: Number = 0.0  # position of its plane, perpendicular to the flaw planes
    start: Number               # position of one end along the flaw length
    length: Positive            # 2c
    depth: Positive             # a (surface) or 2a (embedded height)
    kind: Literal['surface', 'embedded'] = 'surface'
    ligament: Nonnegative | None = None     # d, embedded flaws

    @model_serializer(mode='wrap')
    def _surface_shape(self, handler):
        data = handler(self)
        if self.kind == 'surface':
            data.pop('kind', None)
        if self.ligament is None:
            data.pop('ligament', None)
        return data


class FlawGroup(BaseModel):
    model_config = ConfigDict(extra='forbid')
    flaws: list[FlawEntry] = Field(min_length=1, max_length=20)
    selected: Annotated[int, Field(ge=0)] = 0


class MultipleFlawPreview(BaseModel):
    model_config = ConfigDict(extra='forbid')
    unit_system: Literal['US', 'SI']
    flaws: list[FlawEntry] = Field(min_length=1, max_length=20)


class CharacterizationInput(BaseModel):
    """Measured single surface flaw and the 9.3.6 options used to idealize it (input units)."""
    model_config = ConfigDict(extra='forbid')
    measured_length: Positive  # 2cm
    length_method: Literal['principal', 'option_1', 'option_2'] = 'principal'
    alpha: Angle | None = None  # angle from the σ1 plane, degrees
    sigma1: Number | None = None
    sigma2: Number | None = None
    projection_plane: Literal['sigma1', 'sigma2'] = 'sigma1'
    depth_method: Literal['measured', 'oblique', 'default_surface', 'branched'] = 'measured'
    measured_depth: Positive | None = None  # am
    theta: Angle | None = None  # degrees from the through-thickness normal
    source: str = Field(default='', max_length=2000)
    flaw_group: FlawGroup | None = None

    @model_validator(mode='after')
    def check_options(self):
        if self.length_method == 'option_2' and None in (self.alpha, self.sigma1, self.sigma2):
            raise ValueError('9.3.6.2 Option 2 needs the flaw angle α and principal stresses σ1 and σ2.')
        if self.depth_method in ('measured', 'oblique', 'branched') and self.measured_depth is None:
            raise ValueError('A measured flaw depth am is required for measured or oblique depth characterization.')
        if self.depth_method == 'oblique' and self.theta is None:
            raise ValueError('Oblique depth characterization (9.3.6.3(b)) needs the flaw angle θ.')
        return self


class CoaStressDistribution(BaseModel):
    """Annex 9B through-wall stress distribution for the COA (9E.2.x.2): linear [σ0, σ1] (σ0 + σ1·x/t, x from the inside surface)
    or fourth-order [σ0 … σ4] (Eq. 9B.3), replaced by its equivalent membrane and bending stresses (Eqs. 9B.4/9B.5)."""
    model_config = ConfigDict(extra='forbid')
    form: Literal['linear', 'fourth_order']
    coefficients: list[Number]

    @model_validator(mode='after')
    def check_length(self):
        expected = 2 if self.form == 'linear' else 5
        if len(self.coefficients) != expected:
            raise ValueError(f'The {self.form} distribution takes {expected} coefficients (σ0 … σ{expected-1}).')
        return self


class StressProfileSpec(BaseModel):
    """9B.2.2 / 9C.2.2 through-wall stress distribution: entered points [x, σ] (x from the cracked surface, 0 ≤ x ≤ t) or the
    fourth-order coefficients σ0 … σ4 of Eq. 9B.3; optional Eq. 9B.6 net-section terms and the Eq. 9B.7 misalignment ratio."""
    model_config = ConfigDict(extra='forbid')
    kind: Literal['points', 'polynomial'] = 'points'
    thickness: Positive
    points: list[list[Number]] | None = None
    coefficients: list[Number] | None = None
    net_section: 'NetSectionSpec | None' = None
    misalignment_rb: Nonnegative | None = None

    @model_validator(mode='after')
    def check(self):
        if self.kind == 'points':
            if not self.points or len(self.points) < 2:
                raise ValueError('Enter at least two through-wall points [x, σ] for Eqs. 9B.1/9B.2.')
            if len(self.points) > 500 or any(len(p) != 2 for p in self.points):
                raise ValueError('Points are [x, σ] pairs (at most 500).')
        elif not self.coefficients or len(self.coefficients) != 5:
            raise ValueError('The fourth-order polynomial takes five coefficients σ0 … σ4 (Eq. 9B.3).')
        return self


class NetSectionSpec(BaseModel):
    """Eq. 9B.6: σ5·yg/(Ri + t) + σ6·xg/(Ri + t) added to the polynomial, evaluated at x/t and (xg, yg)."""
    model_config = ConfigDict(extra='forbid')
    sigma5: Number = 0.0
    sigma6: Number = 0.0
    inside_radius: Positive
    x_over_t: Annotated[float, Field(ge=0, le=1, allow_inf_nan=False)] = 0.0
    xg: Number = 0.0
    yg: Number = 0.0


class ShellCorrectionSpec(BaseModel):
    """9C.2.3 surface correction: component, Ri, t, through-wall half-length c; a depth a adds the surface-crack Ms methods."""
    model_config = ConfigDict(extra='forbid')
    component: Literal['cylinder_longitudinal', 'cylinder_circumferential', 'sphere'] = 'cylinder_longitudinal'
    inside_radius: Positive
    thickness: Positive
    half_length: Positive
    depth: Positive | None = None
    c_factor: Annotated[float, Field(gt=0, le=1, allow_inf_nan=False)] = 0.85
    crack_area: Nonnegative | None = None
    reference_area: Positive | None = None


class CollapseSpec(BaseModel):
    """9C.2.4 / 9C.2.5: Lr from a reference stress (Eq. 9C.25) or from loads (Eqs. 9C.24/9C.26); the Figure 9C.1 zone when Kr is
    given; the collapse type of a solution; the structural cut-off of 9C.2.5.4(b) from gross and cracked-section collapse loads."""
    model_config = ConfigDict(extra='forbid')
    yield_strength: Positive
    sigma_ref: Nonnegative | None = None
    load: Nonnegative | None = None
    yield_load: Positive | None = None
    kr: Nonnegative | None = None
    lr_max: Annotated[float, Field(gt=0, le=1.5, allow_inf_nan=False)] = 1.0
    solution: str = Field(default='', max_length=20)
    gross_collapse_load: Positive | None = None
    cracked_section_collapse_load: Positive | None = None


class SubsizeCharpySpec(BaseModel):
    """9F.2.2(b): plate sub-size specimen (C_V-ss, transition temperature TT_ss, thickness t_ss in mm or in)."""
    model_config = ConfigDict(extra='forbid')
    cv_ss: Positive
    tt_ss: Number
    t_ss: Positive


class PipelineCharpySpec(BaseModel):
    """9F.2.2(c): pipeline sub-size procedure in ft·lb, in and °F as printed; at least two of cv_ss, cv_us_ss, sa_ss (fraction) and tc_ss."""
    model_config = ConfigDict(extra='forbid')
    specimen_size: Literal['1/4', '1/3', '1/2', '2/3', 'full'] = '1/2'
    t_ss: Positive
    t_std: Positive = 0.394
    t_nwt: Positive
    temperature: Number
    cv_ss: Positive | None = None
    cv_us_ss: Positive | None = None
    sa_ss: Annotated[float, Field(ge=0, le=1, allow_inf_nan=False)] | None = None
    tc_ss: Number | None = None


class TransitionFitSpec(BaseModel):
    """9F.2.3: (T, C_V) points for the tanh fit; target_cv asks for the temperature of a given energy (Eqs. 9F.19–9F.21)."""
    model_config = ConfigDict(extra='forbid')
    points: list[Annotated[list[Number], Field(min_length=2, max_length=2)]] = Field(min_length=4, max_length=500)
    target_cv: Positive | None = None
    epsilon_cvn: Annotated[float, Field(gt=0, lt=0.5, allow_inf_nan=False)] = 0.05


class ExemptionSpec(BaseModel):
    """9F.2.4.2–9F.2.4.5: exemption curve, specified minimum yield (psi or MPa), steel family, sulfur class for the printed shelves."""
    model_config = ConfigDict(extra='forbid')
    curve: Literal['A', 'B', 'C', 'D']
    specified_yield: Positive
    steel_type: Literal['carbon', 'low_alloy'] = 'carbon'
    sulfur: Literal['low', 'high'] = 'low'
    charpy_energy: Positive | None = None


class ToughnessParameterSpec(BaseModel):
    """9F.3.2: J_crit (in·lb/in² or kJ/m²) and/or CTOD (in or mm) with m_CTOD, the yield and tensile strengths (psi or MPa), E and ν."""
    model_config = ConfigDict(extra='forbid')
    j: Positive | None = None
    ctod: Positive | None = None
    m_ctod: Annotated[float, Field(gt=0, le=3, allow_inf_nan=False)] = 1.5
    yield_strength: Positive | None = None
    tensile_strength: Positive | None = None
    modulus: Positive
    poisson: Annotated[float, Field(gt=0, lt=0.5, allow_inf_nan=False)] = 0.3


class ViiiToughnessSpec(BaseModel):
    """9F.3.5: K_Id and K_IC at a temperature (°F or °C) for an exemption curve and specified minimum yield (psi or MPa)."""
    model_config = ConfigDict(extra='forbid')
    curve: Literal['A', 'B', 'C', 'D']
    specified_yield: Positive
    temperature: Number


class MinimumOfThreeSpec(BaseModel):
    """Table 9F.1: 3 to 30 toughness results (K or J) → the equivalent to the minimum of three."""
    model_config = ConfigDict(extra='forbid')
    values: list[Positive] = Field(min_length=3, max_length=30)
    kind: Literal['K', 'J'] = 'K'


class CharpyToughnessRequest(BaseModel):
    """Annex 9F.2 / 9F.3 helpers (0.98.15): any combination of the blocks."""
    model_config = ConfigDict(extra='forbid')
    unit_system: Literal['US', 'SI'] = 'US'
    subsize_plate: SubsizeCharpySpec | None = None
    subsize_pipeline: PipelineCharpySpec | None = None
    transition: TransitionFitSpec | None = None
    exemption: ExemptionSpec | None = None
    parameters: ToughnessParameterSpec | None = None
    viii: ViiiToughnessSpec | None = None
    minimum_of_three: MinimumOfThreeSpec | None = None
    include_jr_table: bool = False
    source: str = Field(default='', max_length=2000)

    @model_validator(mode='after')
    def something(self):
        if all(getattr(self, k) is None for k in ('subsize_plate', 'subsize_pipeline', 'transition', 'exemption', 'parameters', 'viii', 'minimum_of_three')) and not self.include_jr_table:
            raise ValueError('Select at least one block.')
        if self.subsize_pipeline is not None and self.unit_system != 'US':
            raise ValueError('The 9F.2.2(c) pipeline procedure is printed in ft·lb, in and °F: use US units for that block.')
        return self


class AsmeXiSpec(BaseModel):
    """9F.4.2: RT_NDT supplied, or the exemption curve with the specified minimum yield (psi or MPa) for the 9F.2.4.3 reference temperature."""
    model_config = ConfigDict(extra='forbid')
    rt_ndt: Number | None = None
    curve: Literal['A', 'B', 'C', 'D'] | None = None
    specified_yield: Positive | None = None
    steel_type: Literal['carbon', 'low_alloy'] = 'carbon'
    charpy_energy: Positive | None = None
    chemistry: Literal['unknown', 'qualified'] = 'unknown'

    @model_validator(mode='after')
    def check_reference(self):
        if self.rt_ndt is None and None in (self.curve, self.specified_yield):
            raise ValueError('9F.4.2.2: enter RT_NDT (STEP 1) or the exemption curve and specified minimum yield (STEPs 2–3).')
        return self


class UpperShelfSpec(BaseModel):
    """9F.4.4.2: Option A (upper-shelf Charpy energy in J or ft·lb, E in MPa or psi) or Option B (chemistry bound)."""
    model_config = ConfigDict(extra='forbid')
    option: Literal['A', 'B'] = 'A'
    cv_upper_shelf: Positive | None = None
    correlation: Literal['median', 'lower_bound'] = 'lower_bound'
    modulus: Positive | None = None
    poisson: Annotated[float, Field(gt=0, lt=0.5, allow_inf_nan=False)] = 0.3
    chemistry: Literal['unknown', 'qualified'] = 'unknown'

    @model_validator(mode='after')
    def check_option(self):
        if self.option == 'A' and None in (self.cv_upper_shelf, self.modulus):
            raise ValueError('9F.4.4.2 Option A needs the upper-shelf Charpy energy and the elastic modulus.')
        return self


class ElectroslagSpec(BaseModel):
    """9F.4.8: FATT (°C or °F), specified minimum yield (MPa or psi) and the upper-shelf Charpy energy for Eq. 9F.74/9F.75."""
    model_config = ConfigDict(extra='forbid')
    fatt: Number
    specified_yield: Positive
    cv_upper_shelf: Positive


class WarmPrestressSpec(BaseModel):
    """9F.4.10.3: K_1-WPS, K_2 and K_mat in the same unit (ksi√in or MPa√m)."""
    model_config = ConfigDict(extra='forbid')
    k1_wps: Positive
    k2: Nonnegative
    k_mat: Positive


class JrCurveSpec(BaseModel):
    """9F.4.13: J-R curve from the upper-shelf Charpy energy (J or ft·lb) and yield strength (MPa or psi); Δa in mm or in."""
    model_config = ConfigDict(extra='forbid')
    cv_upper_shelf: Positive
    yield_strength: Positive
    correlation: Literal['median', 'lower_bound'] = 'lower_bound'
    j1mm: Positive | None = None
    m: Positive | None = None
    delta_a: list[Positive] = Field(default=[0.1, 0.2, 0.5, 1.0, 2.0, 3.0], min_length=1, max_length=50)


class AusteniticSpec(BaseModel):
    """9F.4.12: Table 9F.2 listing; with a temperature (°C or °F) and condition the value is selected and converted by Eq. 9F.36 when E is given."""
    model_config = ConfigDict(extra='forbid')
    temperature: Number | None = None
    condition: Literal['wrought', 'gta_weld', 'sa_weld'] | None = None
    bound: Literal['mean', 'lower_bound'] = 'lower_bound'
    modulus: Positive | None = None
    poisson: Annotated[float, Field(gt=0, lt=0.5, allow_inf_nan=False)] = 0.3


class ToughnessEstimationRequest(BaseModel):
    """Annex 9F.4 helpers (0.98.16): any combination of the blocks at an assessment temperature (°C or °F)."""
    model_config = ConfigDict(extra='forbid')
    unit_system: Literal['US', 'SI'] = 'US'
    temperature: Number
    crack_length: Positive = 1.0                   # 2c for L (Eq. 9F.83), mm or in
    yield_strength: Positive | None = None         # σysA at the assessment temperature (psi or MPa); required for the 9F.4.5 shifts (0.99.2, Codex R-11)
    asme_xi: AsmeXiSpec | None = None
    master_curve: MasterCurveToughness | None = None
    upper_shelf: UpperShelfSpec | None = None
    electroslag: ElectroslagSpec | None = None
    warm_prestress: WarmPrestressSpec | None = None
    jr_curve: JrCurveSpec | None = None
    austenitic: AusteniticSpec | None = None
    source: str = Field(default='', max_length=2000)

    @model_validator(mode='after')
    def something(self):
        if all(getattr(self, k) is None for k in ('asme_xi', 'master_curve', 'upper_shelf', 'electroslag', 'warm_prestress', 'jr_curve', 'austenitic')):
            raise ValueError('Select at least one block.')
        if self.master_curve is not None and self.master_curve.constraint_9h is not None:
            raise ValueError('The Annex 9H constraint adjustment belongs to the assessment, not to this helper.')
        adj = self.master_curve.t0_adjustments if self.master_curve is not None else None
        if adj is not None and adj.loading_rate in ('dynamic', 'arrest') and self.yield_strength is None:
            raise ValueError('The 9F.4.5 dynamic and arrest shifts need the yield strength at the assessment temperature (psi or MPa, in the request units); no default is assumed.')
        return self


class CyclicLawSpec(BaseModel):
    """9F.5.2 / 9F.5.3.9 / 9F.5.4.1: da/dN at ΔK (ksi√in or MPa√m) with R and the law constants in the unit system of the request."""
    model_config = ConfigDict(extra='forbid')
    law: Literal['paris', 'paris_threshold', 'paris_temperature', 'modified_paris', 'modified_paris_temperature', 'walker', 'bilinear', 'trilinear',
                 'modified_forman', 'nasgro', 'collipriest', 'pipeline_crude', 'b31_12_hydrogen'] = 'paris_threshold'
    delta_k: Positive
    r: Annotated[float, Field(ge=0, lt=1, allow_inf_nan=False)] = 0.0
    k_max: Positive | None = None
    c: Positive | None = None
    n: Positive | None = None
    threshold: Nonnegative | None = None
    modulus_ratio: Positive = 1.0                   # E_y/E_yT (9F.139)
    walker_m: Annotated[float, Field(ge=0, le=1, allow_inf_nan=False)] = 0.0
    c1: Positive | None = None
    n1: Positive | None = None
    c2: Positive | None = None
    n2: Positive | None = None
    c3: Positive | None = None
    n3: Positive | None = None
    transition_1: Positive | None = None
    transition_2: Positive | None = None
    forman_m: Number = 0.0
    p: Annotated[float, Field(ge=0, le=1, allow_inf_nan=False)] = 0.0
    q: Annotated[float, Field(ge=0, le=1, allow_inf_nan=False)] = 0.0
    k_ic: Positive | None = None
    closure_f: Annotated[float, Field(ge=0, lt=1, allow_inf_nan=False)] = 0.0
    collipriest_a: Positive = 1.0
    crude: Literal['sour', 'sweet'] = 'sweet'
    h2s_ppm: Nonnegative | None = None

    @model_validator(mode='after')
    def check_law(self):
        needs_cn = self.law in ('paris', 'paris_threshold', 'paris_temperature', 'modified_paris', 'modified_paris_temperature', 'walker', 'modified_forman', 'nasgro', 'collipriest')
        if needs_cn and None in (self.c, self.n):
            raise ValueError('This law needs C and n.')
        if self.law in ('paris_threshold', 'paris_temperature', 'modified_paris', 'modified_paris_temperature', 'collipriest') and self.threshold is None:
            raise ValueError('This law needs the threshold ΔK_th.')
        if self.law in ('bilinear', 'trilinear') and None in (self.c1, self.n1, self.c2, self.n2, self.transition_1):
            raise ValueError('The bilinear and trilinear equations need C1, n1, C2, n2 and ΔK_tran,1.')
        if self.law == 'trilinear' and None in (self.c3, self.n3, self.transition_2):
            raise ValueError('The trilinear equation needs C3, n3 and ΔK_tran,2.')
        if self.law == 'trilinear' and self.transition_2 <= self.transition_1:
            raise ValueError('ΔK_tran,2 must exceed ΔK_tran,1.')
        if self.law in ('modified_forman', 'nasgro', 'collipriest') and self.k_ic is None:
            raise ValueError('This law needs K_IC.')
        if self.law in ('modified_forman', 'nasgro') and self.threshold is None:
            raise ValueError('This law needs the threshold ΔK_th.')
        if self.law == 'pipeline_crude' and self.crude == 'sour' and self.h2s_ppm is None:
            raise ValueError('Sour crude (Eqs. 9F.160/9F.162) needs the H2S concentration in ppm.')
        if self.k_max is not None and self.k_max < self.delta_k:
            raise ValueError('K_max cannot be less than ΔK.')
        return self


class TimeLawSpec(BaseModel):
    """9F.5.5: da/dt (in/h or mm/h) at K with the SCC (9F.171–9F.173) or HAC (9F.174) constants."""
    model_config = ConfigDict(extra='forbid')
    equation: Literal['9F.171', '9F.172', '9F.173', '9F.174'] = '9F.171'
    k: Positive
    d: Positive
    n: Number = 0.0
    t_hours: Nonnegative = 0.0
    k_threshold: Nonnegative = 0.0
    k_upper: Positive

    @model_validator(mode='after')
    def check(self):
        if self.k_upper <= self.k_threshold:
            raise ValueError('K_IC (or K_IC-H) must exceed K_th.')
        return self


class UnitConversionSpec(BaseModel):
    """9F.5.7: convert C between in/cycle·ksi√in and mm/cycle·MPa√m (or the per-hour forms)."""
    model_config = ConfigDict(extra='forbid')
    kind: Literal['cyclic', 'time'] = 'cyclic'
    direction: Literal['US_to_SI', 'SI_to_US'] = 'US_to_SI'
    c: Positive
    n: Number


class GrowthLawsRequest(BaseModel):
    """Annex 9F.5 helpers (0.98.17): any combination of a cyclic law, a time-dependent law, a unit conversion and the data tables."""
    model_config = ConfigDict(extra='forbid')
    unit_system: Literal['US', 'SI'] = 'US'
    cyclic: CyclicLawSpec | None = None
    time_dependent: TimeLawSpec | None = None
    conversion: UnitConversionSpec | None = None
    include_tables: bool = False
    source: str = Field(default='', max_length=2000)

    @model_validator(mode='after')
    def something(self):
        if self.cyclic is None and self.time_dependent is None and self.conversion is None and not self.include_tables:
            raise ValueError('Select at least one block.')
        return self


class StressAnalysisRequest(BaseModel):
    """Annex 9B.2 / 9C.2 stress analysis helpers (0.98.4): any combination of a stress distribution, a shell surface-correction
    block and a load-ratio / collapse block; consistent units (US in, psi; SI mm, MPa)."""
    model_config = ConfigDict(extra='forbid')
    unit_system: Literal['US', 'SI'] = 'US'
    profile: StressProfileSpec | None = None
    shell: ShellCorrectionSpec | None = None
    collapse: CollapseSpec | None = None
    source: str = Field(default='', max_length=2000)

    @model_validator(mode='after')
    def something(self):
        if self.profile is None and self.shell is None and self.collapse is None:
            raise ValueError('Enter a stress distribution, a shell geometry or a load-ratio block.')
        return self


class CrackOpeningAreaRequest(BaseModel):
    """Through-wall crack in a cylinder or sphere, Annex 9E.2.1–9E.2.3 (any consistent units), with the 9E.1 conditions."""
    model_config = ConfigDict(extra='forbid')
    unit_system: Literal['US', 'SI']
    orientation: Literal['longitudinal', 'circumferential', 'sphere_meridional'] = 'longitudinal'
    inside_radius: Positive
    thickness: Positive
    half_length: Positive
    modulus: Positive
    moment: Number = 0.0  # net-section bending moment for circumferential cracks (lbf·in or N·mm); positive opens the crack (9E.1.2.5)
    pressure: Nonnegative = 0.0
    membrane: Number = 0.0
    bending: Number = 0.0
    stress_distribution: CoaStressDistribution | None = None   # alternative to membrane/bending (9E.2.x.2, Annex 9B)
    load_ratio: Annotated[float, Field(ge=0, le=1.2, allow_inf_nan=False)] | None = None
    load_ratio_source: str = Field(default='', max_length=2000)
    yield_strength: Positive | None = None                     # computes the through-wall Lr from the Part 9 reference stress (9E.2.4)
    remote_from_discontinuity: bool | None = None              # 9E.1.2.1 declaration
    mean_properties: bool | None = None                        # 9E.1.2.2 declaration
    residual_rotation: str = Field(default='', max_length=2000)  # 9E.1.2.4 engineer's evaluation
    source: str = Field(default='', max_length=2000)

    @model_validator(mode='after')
    def check_inputs(self):
        if self.orientation != 'circumferential' and self.moment != 0:
            raise ValueError('A global bending moment applies only to circumferential cracks (9E.2.2.3).')
        if self.stress_distribution is not None and (self.membrane or self.bending):
            raise ValueError('Enter either the membrane and bending stresses or an Annex 9B stress distribution, not both (9E.2.x.2).')
        if self.load_ratio is not None and self.yield_strength is not None:
            raise ValueError('Enter either the through-wall load ratio with its basis or a yield strength for the computed Lr (9E.2.4), not both.')
        return self


class LoadStep(BaseModel):
    """One step of a repeated load block: n cycles of the primary load between min_factor and max_factor of its full value."""
    model_config = ConfigDict(extra='forbid')
    cycles: Annotated[float, Field(gt=0, le=1e9, allow_inf_nan=False)]
    min_factor: Annotated[float, Field(ge=0, lt=1, allow_inf_nan=False)]
    max_factor: Annotated[float, Field(gt=0, le=1, allow_inf_nan=False)]

    @model_validator(mode='after')
    def check_order(self):
        if self.min_factor >= self.max_factor:
            raise ValueError('Each load step needs min_factor < max_factor.')
        return self


class RainflowRequest(BaseModel):
    model_config = ConfigDict(extra='forbid')
    values: Annotated[list[Finite], Field(min_length=2, max_length=20000)]


class AnnexGrowthLaw(BaseModel):
    """0.99.11 (EDR-H50): any printed 9F.5 cyclic law for the growth and remaining-life forms — the constants of CyclicLawSpec without ΔK, R and
    K_max, which the integration supplies at every step (K in ksi√in or MPa√m, rate in in/cycle or mm/cycle, the request's unit system)."""
    model_config = ConfigDict(extra='forbid')
    law: Literal['paris', 'paris_threshold', 'paris_temperature', 'modified_paris', 'modified_paris_temperature', 'walker', 'bilinear', 'trilinear',
                 'modified_forman', 'nasgro', 'collipriest', 'pipeline_crude', 'b31_12_hydrogen']
    c: Positive | None = None
    n: Positive | None = None
    threshold: Nonnegative | None = None
    modulus_ratio: Positive = 1.0
    walker_m: Annotated[float, Field(ge=0, le=1, allow_inf_nan=False)] = 0.0
    c1: Positive | None = None
    n1: Positive | None = None
    c2: Positive | None = None
    n2: Positive | None = None
    c3: Positive | None = None
    n3: Positive | None = None
    transition_1: Positive | None = None
    transition_2: Positive | None = None
    forman_m: Number = 0.0
    p: Annotated[float, Field(ge=0, le=1, allow_inf_nan=False)] = 0.0
    q: Annotated[float, Field(ge=0, le=1, allow_inf_nan=False)] = 0.0
    k_ic: Positive | None = None
    closure_f: Annotated[float, Field(ge=0, lt=1, allow_inf_nan=False)] = 0.0
    collipriest_a: Positive = 1.0
    crude: Literal['sour', 'sweet'] = 'sweet'
    h2s_ppm: Nonnegative | None = None

    @model_validator(mode='after')
    def same_checks_as_the_laws_tool(self):
        CyclicLawSpec(**self.model_dump(), delta_k=1.0)        # the laws tool's constant checks, at a nominal ΔK
        return self


class GrowthSettings(BaseModel):
    """9F.5.2 crack growth law and constant-amplitude primary-load cycling (input unit convention)."""
    model_config = ConfigDict(extra='forbid')
    preset: Literal['custom', 'barsom_martensitic', 'barsom_ferritic_pearlitic', 'barsom_austenitic', 'welded_upper', 'welded_mean'] = 'barsom_ferritic_pearlitic'
    law: Literal['paris', 'paris_threshold', 'modified_paris', 'walker'] = 'paris_threshold'
    c: Positive | None = None
    n: Positive | None = None
    walker_m: Annotated[float, Field(ge=0, lt=1, allow_inf_nan=False)] = 0.0
    threshold_mode: Literal['none', 'constant', 'barsom'] = 'barsom'
    threshold: Nonnegative = 0.0
    min_load_factor: Annotated[float, Field(ge=0, lt=1, allow_inf_nan=False)] = 0.0
    target_cycles: Annotated[float, Field(gt=0, le=1e12, allow_inf_nan=False)]
    step_fraction: Annotated[float, Field(ge=0.001, le=0.05, allow_inf_nan=False)] = 0.01
    source: str = Field(default='', max_length=2000)
    # 9.5.1.2 STEP 6 numerical comparison (optional): required operating cycles and in-service margin factor.
    required_cycles: Annotated[float, Field(gt=0, le=1e12, allow_inf_nan=False)] | None = None
    life_margin: Annotated[float, Field(ge=1, le=100, allow_inf_nan=False)] = 1.0
    # Variable amplitude (9.5.1.1(e)): a repeated block of load steps; min_load_factor is then unused and must stay 0.
    blocks: Annotated[list[LoadStep], Field(min_length=1, max_length=500)] | None = None
    block_source: str = Field(default='', max_length=2000)
    annex_law: AnnexGrowthLaw | None = None      # 0.99.11: any printed 9F.5 law (with custom constants); replaces law/C/n/threshold when set

    @model_serializer(mode='wrap')
    def _drop_no_annex_law(self, handler):
        data = handler(self)
        if self.annex_law is None:
            data.pop('annex_law', None)
        return data

    @model_validator(mode='after')
    def check_custom(self):
        if self.blocks is not None and self.min_load_factor != 0:
            raise ValueError('With a load block, give each step its own minimum factor; leave the constant-amplitude minimum load factor at 0.')
        if self.annex_law is not None:
            if self.preset != 'custom':
                raise ValueError('A 9F.5 law with its own constants needs the custom crack growth data (the tabulated presets are Paris-type constants).')
            return self
        if self.preset == 'custom' and None in (self.c, self.n):
            raise ValueError('A custom crack growth law needs C and n.')
        if self.law == 'modified_paris' and self.threshold_mode == 'none':
            raise ValueError('The modified Paris equation (9F.140) needs a threshold ΔKth.')
        return self


class CrackGrowthRequest(BaseModel):
    model_config = ConfigDict(extra='forbid')
    calculation: 'CalculationRequest'
    growth: GrowthSettings


class InfiniteCrackRequest(BaseModel):
    """KCSCLL1/RCSCLL1 (internal pressure) or KCSCLL2/RCSCLL2 (fourth-order polynomial stress) infinite-length
    longitudinal surface crack (input units). Polynomial coefficients σ0–σ4 act on (x/t)^i with x from the cracked surface."""
    model_config = ConfigDict(extra='forbid')
    unit_system: Literal['US', 'SI']
    loading: Literal['pressure', 'polynomial'] = 'pressure'
    surface: Literal['inside', 'outside'] = 'inside'
    inside_radius: Positive
    thickness: Positive
    depth: Positive
    pressure: Nonnegative = 0.0
    stress: Annotated[list[Finite], Field(min_length=5, max_length=5)] | None = None
    crack_face_pressure: Nonnegative = 0.0
    residual_stress: Nonnegative = 0.0
    residual_profile: Annotated[list[Finite], Field(min_length=5, max_length=5)] | None = None
    yield_strength: Positive
    toughness: Positive  # psi√in (US) or MPa√m (SI)
    constraint: Literal['plane_strain', 'plane_stress'] = 'plane_strain'
    lr_max: Annotated[float, Field(gt=0, le=1, allow_inf_nan=False)] = 1.0
    source: str = Field(default='', max_length=2000)



def _apply_linear_stress(model):
    """0.92.0: a through-wall first-order polynomial σ(x) = σ0 + σ1·(x/t), x from the inside surface, is the membrane and bending pair
    σm = σ0 + σ1/2, σb = −σ1/2 (σb > 0 tension at the inside surface); KCTCL/KCTCC1/KSTC rows of the owner's 9B workbook."""
    lin = getattr(model, 'linear_stress', None)
    if lin is None:
        return model
    if model.loading != 'membrane_bending':
        raise ValueError('A first-order polynomial σ0 + σ1·x/t is entered with the membrane-and-bending loading.')
    sm, sb = lin[0] + lin[1]/2, -lin[1]/2
    if (model.membrane_stress, model.bending_stress) == (0.0, 0.0):
        object.__setattr__(model, 'membrane_stress', sm); object.__setattr__(model, 'bending_stress', sb)
    elif abs(model.membrane_stress - sm) > 1e-9*max(1.0, abs(sm)) or abs(model.bending_stress - sb) > 1e-9*max(1.0, abs(sb)):
        raise ValueError('The membrane and bending stresses do not match σ0 + σ1·x/t (σm = σ0 + σ1/2, σb = −σ1/2).')
    return model

class ThroughWallRequest(BaseModel):
    """Through-wall crack in a cylinder: KCTCL/RCTCL (longitudinal) or KCTCC1/2 / RCTCC1/2 (circumferential), input units.
    σb > 0 is tension at the inside surface. axial_force (lbf or N) and moment (lbf·in or N·mm) apply to circumferential cracks."""
    model_config = ConfigDict(extra='forbid')
    unit_system: Literal['US', 'SI']
    orientation: Literal['longitudinal', 'circumferential'] = 'longitudinal'
    loading: Literal['pressure', 'membrane_bending'] = 'pressure'
    axial_force: Finite = 0.0
    moment: Nonnegative = 0.0
    inside_radius: Positive
    thickness: Positive
    half_length: Positive
    pressure: Nonnegative = 0.0
    membrane_stress: Finite = 0.0
    bending_stress: Finite = 0.0
    linear_stress: list[Number] | None = Field(default=None, min_length=2, max_length=2)   # 0.92.0: σ0, σ1 of σ0 + σ1·x/t

    @model_serializer(mode='wrap')
    def _drop_no_linear(self, handler):
        data = handler(self)
        if self.linear_stress is None:
            data.pop('linear_stress', None)
        return data

    @model_validator(mode='after')
    def _linear(self):
        return _apply_linear_stress(self)
    crack_face_pressure: Nonnegative = 0.0
    residual_membrane: Finite = 0.0
    residual_bending: Finite = 0.0
    yield_strength: Positive
    toughness: Positive  # psi√in (US) or MPa√m (SI)
    constraint: Literal['plane_strain', 'plane_stress'] = 'plane_strain'
    lr_max: Annotated[float, Field(gt=0, le=1, allow_inf_nan=False)] = 1.0
    source: str = Field(default='', max_length=2000)


class LbbRequest(ThroughWallRequest):
    """9.5.2 leak-before-break numerical steps for a longitudinal cylinder crack. half_length is ignored: the LBB flaw follows Eq. 9.21."""
    half_length: Positive = 1.0
    flaw_half_length: Positive
    flaw_depth: Positive | None = None
    modulus: Positive
    use_plasticity: bool = True
    detectable_area: Positive | None = None
    detectable_area_source: str = Field(default='', max_length=2000)


class CharacterizationPreview(BaseModel):
    model_config = ConfigDict(extra='forbid')
    unit_system: Literal['US', 'SI']
    thickness: Positive
    characterization: CharacterizationInput


class ApplicabilityDeclarations(BaseModel):
    model_config = ConfigDict(extra='forbid')
    assessment_level: Literal['unknown', 'level_1', 'level_2', 'level_3', 'other'] = 'unknown'
    component: Literal['unknown', 'cylinder', 'sphere', 'plate', 'nozzle', 'bar', 'bolt', 'ring_stiffened', 'fillet_tee', 'plate_with_hole', 'other'] = 'unknown'
    crack_surface: Literal['unknown', 'inside', 'outside', 'through_wall', 'embedded', 'corner'] = 'unknown'
    orientation: Literal['unknown', 'longitudinal', 'circumferential', 'other'] = 'unknown'
    crack_shape: Literal['unknown', 'semi_elliptical', 'infinite_length', 'full_circumference', 'elliptical', 'quarter_circular', 'straight_front', 'semi_circular', 'through_wall', 'other'] = 'unknown'
    stress_coordinate: Literal['unknown', 'inside_x_over_t', 'source_report_polynomial', 'other'] = 'unknown'
    material_family: Literal['unknown', 'ferritic', 'other'] = 'unknown'
    weld_condition: Literal['unknown', 'as_welded_longitudinal_parallel', 'pwht', 'other'] = 'unknown'
    # Part 9, 9.2.2(a)-(d): conditions for both Level 1 and Level 2 (supplied 2021 PDF 457).
    design_basis: Literal['unknown', 'part_2_2_2_3', 'other'] = 'unknown'
    creep_range: Literal['unknown', 'below_creep_range', 'in_creep_range'] = 'unknown'
    dynamic_loading: Literal['unknown', 'not_significant', 'significant'] = 'unknown'
    crack_growth: Literal['unknown', 'no_growth_expected', 'growth_expected'] = 'unknown'
    # Distance to the nearest major structural discontinuity, Lmsd, in the input length unit.
    discontinuity_distance: Nonnegative | None = None
    # 0.99.15 (EDR-H54): Part 9 scope, 9.1.3–9.1.6 and 9.2.1/9.2.3/9.2.4. Left out of records while not established, so the scope
    # fingerprints of earlier records (and the reviews bound to them) are unchanged.
    flaw_type: Literal['unknown', 'planar_crack', 'lack_of_fusion_or_penetration', 'groove_like_corrosion', 'branched_environmental',
                       'volumetric_as_planar', 'groove_notch'] = 'unknown'
    damage_mechanism: Literal['unknown', 'fabrication', 'fatigue', 'corrosion_fatigue', 'stress_corrosion', 'hydrogen', 'creep',
                              'embrittlement', 'other'] = 'unknown'
    predominant_crack: Literal['unknown', 'single_flaw', 'identified', 'not_identifiable'] = 'unknown'
    design_code: Literal['unknown', 'recognized_code', 'other'] = 'unknown'
    high_gradients: Literal['unknown', 'none', 'present'] = 'unknown'

    @model_serializer(mode='wrap')
    def _drop_unestablished_scope(self, handler):
        data = handler(self)
        for key in ('flaw_type', 'damage_mechanism', 'predominant_crack', 'design_code', 'high_gradients'):
            if data.get(key) == 'unknown':
                data.pop(key)
        return data


ReviewKey = Literal['inspection', 'flaw_interaction', 'discontinuities', 'load_classification',
                    'material_basis', 'coefficient_evidence', 'reference_stress', 'service_conditions',
                    'independent_review']


class ApplicabilityReview(BaseModel):
    model_config = ConfigDict(extra='forbid')
    status: Literal['requires_review', 'satisfied', 'not_satisfied'] = 'requires_review'
    reviewer: str = Field(default='', max_length=120)
    evidence: str = Field(default='', max_length=4000)
    bound_scope: str | None = Field(default=None, pattern=r'^[a-f0-9]{64}$')


class ApplicabilityOptions(BaseModel):
    model_config = ConfigDict(extra='forbid')
    declarations: ApplicabilityDeclarations = Field(default_factory=ApplicabilityDeclarations)
    reviews: dict[ReviewKey, ApplicabilityReview] = Field(default_factory=dict)


Declared = Literal['unknown', 'met', 'not_met']


class LbbLimitations(BaseModel):
    """9.5.2.2(a)–(d) as the engineer's declarations (0.99.20, EDR-H59)."""
    model_config = ConfigDict(extra='forbid')
    detectable: Declared = 'unknown'
    no_stress_concentration: Declared = 'unknown'
    growth_rate_not_high: Declared = 'unknown'
    consequences_acceptable: Declared = 'unknown'


class LbbOptions(BaseModel):
    """Optional 9.5.2 leak-before-break evaluation of a surface-flaw assessment (input units; area in in² or mm²)."""
    model_config = ConfigDict(extra='forbid')
    modulus: Positive
    use_plasticity: bool = True
    detectable_area: Positive | None = None
    detectable_area_source: str = Field(default='', max_length=2000)
    # 0.99.20 (EDR-H59): 9.5.2.2 limitations, the STEP 4 leak rate (9.5.2.6, user-supplied with its model) and the 9.5.2.7 detection basis.
    limitations: LbbLimitations | None = None
    leak_rate: Positive | None = None
    detectable_leak_rate: Positive | None = None
    leak_rate_unit: str = Field(default='', max_length=40)
    leak_rate_basis: str = Field(default='', max_length=2000)
    detection_basis: str = Field(default='', max_length=2000)

    @model_serializer(mode='wrap')
    def _earlier_shape(self, handler):
        data = handler(self)
        for key in ('limitations', 'leak_rate', 'detectable_leak_rate'):
            if data.get(key) is None:
                data.pop(key, None)
        for key in ('leak_rate_unit', 'leak_rate_basis', 'detection_basis'):
            if not data.get(key):
                data.pop(key, None)
        return data

    @model_validator(mode='after')
    def leak_rate_with_basis(self):
        if (self.leak_rate is not None or self.detectable_leak_rate is not None) and not (self.leak_rate_unit.strip() and self.leak_rate_basis.strip()):
            raise ValueError('A leak rate (9.5.2.6) needs its unit and the model or reference it comes from (for example Annex 9A references [18], [32]).')
        return self


class CircumferentialRequest(BaseModel):
    """Circumferential surface crack in a cylinder (9B.5.7/9B.5.8, 9B.5.13/9B.5.14 with 9C.5.7/9C.5.8, 9C.5.13/9C.5.14).

    Consistent input units: US in, psi, lbf, lbf·in, toughness psi√in; SI mm, MPa, N, N·mm, toughness MPa√m."""
    model_config = ConfigDict(extra='forbid')
    unit_system: Literal['US', 'SI'] = 'US'
    shape: Literal['semi_elliptical', '360'] = 'semi_elliptical'
    surface: Literal['inside', 'outside'] = 'inside'
    loading: Literal['pressure', 'polynomial'] = 'pressure'
    inside_radius: Positive
    thickness: Positive
    depth: Positive
    half_length: Positive | None = None
    pressure: Nonnegative = 0.0
    axial_force: Number = 0.0
    moment: Nonnegative = 0.0           # 360° pressure form (KCSCCL1/RCSCCL1)
    moment_x: Number = 0.0              # semi-elliptical polynomial form: σ5 (Eq. 9B.201)
    moment_y: Number = 0.0              # σ6 (Eq. 9B.202)
    stress: list[Number] | None = Field(default=None, min_length=5, max_length=5)
    crack_face_pressure: Nonnegative = 0.0
    polynomial_includes_axial: bool = True
    residual_profile: list[Number] | None = Field(default=None, min_length=5, max_length=5)
    yield_strength: Positive
    toughness: Positive
    deepest_constraint: Literal['plane_strain', 'plane_stress'] = 'plane_strain'
    tip_constraint: Literal['plane_strain', 'plane_stress'] = 'plane_stress'
    lr_max: Annotated[float, Field(gt=0, le=1.5, allow_inf_nan=False)] = 1.0
    source: str = Field(default='', max_length=2000)

    @model_validator(mode='after')
    def consistent(self):
        if self.shape == 'semi_elliptical' and self.half_length is None:
            raise ValueError('A semi-elliptical crack needs the half-length c.')
        if self.loading == 'polynomial' and self.stress is None:
            raise ValueError('The polynomial form needs the axial stress coefficients σ0–σ4 normal to the crack face.')
        if self.loading == 'pressure' and (self.stress is not None or self.crack_face_pressure):
            raise ValueError('Stress coefficients and crack-face pressure apply to the polynomial form only.')
        if self.shape == '360' and (self.moment_x or self.moment_y):
            raise ValueError('A 360° crack uses the net-section moment M (pressure form) or a polynomial that includes bending.')
        if self.shape == 'semi_elliptical' and self.moment:
            raise ValueError('For a semi-elliptical crack enter the net-section moments as Mx and My (polynomial form).')
        return self


class LongitudinalRequest(BaseModel):
    """Longitudinal semi-elliptical surface crack in a cylinder (9B.5.10/9B.5.11 with 9C.5.10/9C.5.11 and the 9C.14 heavy-wall branch; 0.98.9).

    Consistent input units: US in, psi, toughness psi√in; SI mm, MPa, toughness MPa√m. Polynomial stresses use x/t from the cracked surface."""
    model_config = ConfigDict(extra='forbid')
    unit_system: Literal['US', 'SI'] = 'US'
    surface: Literal['inside', 'outside'] = 'inside'
    loading: Literal['pressure', 'polynomial'] = 'pressure'
    inside_radius: Positive
    thickness: Positive
    depth: Positive
    half_length: Positive
    pressure: Nonnegative = 0.0
    stress: list[Number] | None = Field(default=None, min_length=5, max_length=5)
    crack_face_pressure: Nonnegative = 0.0
    ms_method: Literal['net_section', 'local'] = 'net_section'      # 9C.2.3.3: Eq. 9C.18 (recommended) or Eq. 9C.17
    c_factor: Annotated[float, Field(gt=0, le=1, allow_inf_nan=False)] = 0.85   # Eq. 9C.17 area factor C
    residual_profile: list[Number] | None = Field(default=None, min_length=5, max_length=5)
    yield_strength: Positive
    toughness: Positive
    deepest_constraint: Literal['plane_strain', 'plane_stress'] = 'plane_strain'
    tip_constraint: Literal['plane_strain', 'plane_stress'] = 'plane_stress'
    lr_max: Annotated[float, Field(gt=0, le=1.5, allow_inf_nan=False)] = 1.0
    source: str = Field(default='', max_length=2000)

    @model_validator(mode='after')
    def consistent(self):
        if self.loading == 'polynomial' and self.stress is None:
            raise ValueError('The polynomial form needs the hoop stress coefficients σ0–σ4 normal to the crack face.')
        if self.loading == 'pressure' and (self.stress is not None or self.crack_face_pressure):
            raise ValueError('Stress coefficients and crack-face pressure apply to the polynomial form only (Eqs. 9B.187/9B.188 include the pressure).')
        if self.loading == 'pressure' and self.pressure <= 0:
            raise ValueError('The pressure form needs a positive internal pressure.')
        if self.surface == 'outside' and self.crack_face_pressure:
            raise ValueError('An outside-surface crack has no crack-face pressure.')
        return self


class Level1Request(BaseModel):
    """Level 1 screening (9.4.2) in input units: US in/°F/ksi, SI mm/°C/MPa."""
    model_config = ConfigDict(extra='forbid')
    unit_system: Literal['US', 'SI'] = 'US'
    component: Literal['plate', 'cylinder', 'sphere']
    joint: Literal['longitudinal', 'circumferential'] | None = None
    orientation: Literal['parallel', 'perpendicular']
    location: Literal['weld', 'base'] = 'weld'
    pwht: Literal['yes', 'no', 'uncertain'] = 'uncertain'
    depth_qualified: bool = True
    thickness: Positive
    inside_radius: Positive | None = None
    depth: Nonnegative
    length: Positive
    temperature: Number
    tref_mode: Literal['table', 'supplied'] = 'table'
    material_class: Literal['carbon', 'low_alloy'] = 'carbon'
    exemption_curve: Literal['A', 'B', 'C', 'D'] = 'B'
    smys: Positive | None = None
    tref: Number | None = None
    tref_source: str = Field(default='', max_length=2000)
    lmsd: Nonnegative | None = None
    allowable_stress: Positive | None = None
    smys_base: Positive | None = None
    smts_base: Positive | None = None
    design_basis_ok: bool | None = None
    not_creep: bool | None = None
    no_dynamic: bool | None = None
    no_growth: bool | None = None
    principal_orientation: bool | None = None
    membrane_only: bool | None = None
    within_design: bool | None = None
    v_groove: bool | None = None
    p1_carbon: bool | None = None
    toughness_ok: bool | None = None

    @model_validator(mode='after')
    def consistent(self):
        if self.component == 'cylinder' and self.joint is None:
            raise ValueError('A cylinder needs the weld joint: longitudinal or circumferential.')
        if self.tref_mode == 'table' and self.smys is None:
            raise ValueError('Table 9.2 needs the specified minimum yield strength at ambient temperature.')
        return self


class PrimaryProfileBasis(BaseModel):
    """How σ0–σ4 were obtained (9B.2.2.3). Recorded with the run; the engine re-derives the fit and checks it matches."""
    model_config = ConfigDict(extra='forbid')
    method: Literal['points', 'lame', 'membrane_bending']   # 0.99.74 (owner decision 2026-11-02, EDR-H99): σm + σb as the first-order profile
    points: list[Annotated[list[Number], Field(min_length=2, max_length=2)]] | None = Field(default=None, max_length=500)  # [x/t, σ]
    membrane_stress: Number | None = None        # σm (input stress unit)
    bending_stress: Number | None = None         # σb, tension at the cracked surface positive
    source: str = Field(default='', max_length=2000)

    @model_validator(mode='after')
    def consistent(self):
        if self.method == 'points' and not self.points:
            raise ValueError('A point-fit basis records its through-wall points as [x/t, σ].')
        if self.method == 'lame' and self.points:
            raise ValueError('A Lamé basis is generated from p, Ri and t; it records no points.')
        if self.method == 'membrane_bending' and None in (self.membrane_stress, self.bending_stress):
            raise ValueError('A membrane-and-bending basis records σm and σb.')
        if self.method != 'membrane_bending' and (self.membrane_stress is not None or self.bending_stress is not None):
            raise ValueError('σm and σb belong to the membrane-and-bending basis only.')
        return self


class PrimaryProfileRequest(BaseModel):
    """Build σ0–σ4 from through-wall points, the Lamé hoop stress or membrane and bending stresses (input units)."""
    model_config = ConfigDict(extra='forbid')
    method: Literal['points', 'lame', 'membrane_bending']
    points: list[Annotated[list[Number], Field(min_length=2, max_length=2)]] | None = Field(default=None, max_length=500)
    membrane_stress: Number | None = None
    bending_stress: Number | None = None
    x_basis: Literal['x_over_t', 'distance'] = 'x_over_t'
    thickness: Positive | None = None
    inside_radius: Positive | None = None
    pressure: Nonnegative | None = None


class BrittleFractureOptions(BaseModel):
    """Part 3 brittle fracture steps (3.1.5(h) screening, 3.4.2.1 Level 1, 3.4.3.1 Level 2 Method A). Input units."""
    model_config = ConfigDict(extra='forbid')
    construction_code: Literal['div1', 'div2_pre2007', 'div2_2007_or_later', 'other'] = 'div1'
    cet: Number | None = None  # critical exposure temperature; defaults to the assessment temperature
    start: Literal['curve', 'impact_test']
    curve: Literal['A', 'B', 'C', 'D'] | None = None
    governing_thickness: Positive | None = None  # uncorroded tg; defaults to the nominal thickness
    impact_test_temperature: Number | None = None
    specified_yield: Positive | None = None
    pwht: bool = False
    p1_group: bool = False  # ASME P1 Group 1 or 2
    weld_thickness: Positive | None = None
    allowable_room: Positive  # design allowable stress at room temperature (Figure 3.7 notes; Method A ≤ 25 ksi)
    rts_basis: Literal['thickness', 'stress', 'pressure_rating'] = 'thickness'
    rating_pressure: Positive | None = None
    source: str = Field(default='', max_length=2000)

    @model_validator(mode='after')
    def consistent(self):
        if self.start == 'curve' and self.curve is None:
            raise ValueError('Option A (exemption curve) needs the Figure 3.5 curve letter.')
        if self.start == 'impact_test' and self.impact_test_temperature is None:
            raise ValueError('Option B needs the impact test temperature.')
        if self.rts_basis == 'pressure_rating' and self.rating_pressure is None:
            raise ValueError('The pressure-rating basis (Eq. 3.4) needs the component pressure rating.')
        return self


class ComponentOptions(BaseModel):
    """Annex 2C cylinder thickness, MAWP and membrane stress at the assessment pressure (input units).

    The assessment inputs Ri and t are the corroded dimensions; nominal thickness, LOSS and FCA are recorded here."""
    model_config = ConfigDict(extra='forbid')
    allowable_stress: Positive
    e_longitudinal: Annotated[float, Field(gt=0, le=1, allow_inf_nan=False)] = 1.0
    e_circumferential: Annotated[float, Field(gt=0, le=1, allow_inf_nan=False)] = 1.0
    thickness_nominal: Positive
    loss: Nonnegative = 0.0
    fca: Nonnegative = 0.0
    supplemental_thickness: Nonnegative = 0.0
    formula: Literal['annex_2c', 'exponential'] = 'annex_2c'
    name: str = Field(default='', max_length=200)
    brittle_fracture: BrittleFractureOptions | None = None


class CircumferentialOptions(BaseModel):
    """A circumferential surface crack in a saved assessment (9B.5.7/9B.5.8, 9B.5.13/9B.5.14 with 9C.5.7/9C.5.8, 9C.5.13/9C.5.14).

    Geometry, pressure, yield strength, toughness and residual/secondary profiles come from the assessment inputs. Values here are in
    the assessment's units: US lbf, lbf·in, psi; SI N, N·mm, MPa. The axial stress polynomial is normal to the crack plane with x
    measured from the cracked surface (Eqs. 9B.186/9B.196); the template's hoop polynomial is not used."""
    model_config = ConfigDict(extra='forbid')
    # 0.99.7 (EDR-H46): 'through_wall' is the KCTCC1/KCTCC2 through-wall crack (9B.5.2/9B.5.3 with 9C.5.2/9C.5.3): pressure with the
    # end-cap axial stress, the net-section axial force F and the net-section moment M (KCTCC2), or the axial polynomial reduced to its
    # membrane and bending equivalents (Eqs. 9B.4/9B.5) with crack-face pressure p (Eq. 9B.162). The surface and depth are not used.
    shape: Literal['semi_elliptical', '360', 'through_wall'] = 'semi_elliptical'
    surface: Literal['inside', 'outside'] = 'inside'
    loading: Literal['pressure', 'polynomial'] = 'pressure'
    axial_force: Number = 0.0
    moment: Nonnegative = 0.0           # 360° pressure form (KCSCCL1/RCSCCL1) and the through-wall pressure form (KCTCC2)
    moment_x: Number = 0.0              # semi-elliptical polynomial form: σ5 (Eq. 9B.201)
    moment_y: Number = 0.0              # σ6 (Eq. 9B.202)
    axial_stress: list[Number] | None = Field(default=None, min_length=5, max_length=5)
    polynomial_includes_axial: bool = True
    stress_source: str = Field(default='', max_length=2000)

    @model_validator(mode='after')
    def consistent(self):
        if self.loading == 'polynomial':
            if self.axial_stress is None:
                raise ValueError('The polynomial form needs the axial stress coefficients σ0–σ4 normal to the crack plane.')
            if not self.stress_source.strip():
                raise ValueError('Record the source of the axial stress polynomial.')
        elif self.axial_stress is not None:
            raise ValueError('Axial stress coefficients apply to the polynomial form only.')
        if self.shape == '360' and (self.moment_x or self.moment_y):
            raise ValueError('A 360° crack uses the net-section moment M (pressure form) or a polynomial that includes bending.')
        if self.shape == 'semi_elliptical' and self.moment:
            raise ValueError('For a semi-elliptical crack enter the net-section moments as Mx and My (polynomial form).')
        if self.shape == 'through_wall':
            if self.moment_x or self.moment_y:
                raise ValueError('A through-wall circumferential crack takes one net-section moment M with the pressure form (KCTCC2, Eq. 9B.170).')
            if self.loading == 'polynomial' and self.axial_force:
                raise ValueError('In the polynomial form of a through-wall crack include the axial force in the membrane stress σ0 (Eq. 9B.162).')
        if self.loading == 'polynomial' and self.moment:
            raise ValueError('The net-section moment M belongs to the 360° pressure form; include bending in the polynomial instead.')
        return self


class TimeGrowthLaw(BaseModel):
    """Time-dependent crack growth (9F.5.5, PDF 906–907): SCC Eqs. 9F.171–9F.173 and HAC Eq. 9F.174.

    da/dt in in/h (US) or mm/h (SI) with K in ksi√in or MPa√m; t in hours (Eq. 9F.172). The law applies for Kth ≤ K ≤ K_upper:
    no growth below Kth, and growth stops as a limiting size when K reaches K_upper (KIC, or KIC-H for HAC)."""
    model_config = ConfigDict(extra='forbid')
    equation: Literal['9F.171', '9F.172', '9F.173', '9F.174']
    d: Positive
    n: Number = 0.0
    k_threshold: Nonnegative = 0.0
    k_upper: Positive | None = None
    elapsed_hours: Nonnegative = 0.0
    sustained_load_factor: Annotated[float, Field(ge=0, le=1, allow_inf_nan=False)] = 1.0

    @model_validator(mode='after')
    def check(self):
        if self.equation == '9F.174' and self.k_upper is None:
            raise ValueError('The HAC model (Eq. 9F.174) applies up to KIC-H: enter the toughness in the hydrogen environment.')
        if self.equation == '9F.172' and self.n < 0 and self.elapsed_hours == 0:
            raise ValueError('Eq. 9F.172 with a negative exponent needs the elapsed time at the start of the period (t > 0).')
        if self.k_upper is not None and self.k_upper <= self.k_threshold:
            raise ValueError('The upper stress intensity must exceed the threshold Kth.')
        return self


class StepSixConditions(BaseModel):
    """9.5.1.2 STEP 6(2)–(5) as the engineer's declarations (0.99.20, EDR-H59)."""
    model_config = ConfigDict(extra='forbid')
    monitored: Literal['unknown', 'met', 'not_met'] = 'unknown'
    observed_rate_below: Literal['unknown', 'met', 'not_met'] = 'unknown'
    upsets_avoidable: Literal['unknown', 'met', 'not_met'] = 'unknown'
    lbb_if_through_wall: Literal['unknown', 'met', 'not_met', 'not_applicable'] = 'unknown'


class RemainingLifeOptions(BaseModel):
    """9.5.1.2 remaining-life workflow (STEPs 1–7, PDF 476–477) for a growing crack in a saved assessment."""
    model_config = ConfigDict(extra='forbid')
    mechanism: Literal['fatigue', 'corrosion_fatigue', 'scc', 'hac']
    growth: GrowthSettings | None = None
    time_law: TimeGrowthLaw | None = None
    cycle_period_hours: Positive | None = None
    target_hours: Annotated[float, Field(gt=0, le=1e7, allow_inf_nan=False)] | None = None
    required_hours: Annotated[float, Field(gt=0, le=1e7, allow_inf_nan=False)] | None = None
    life_margin: Annotated[float, Field(ge=1, le=100, allow_inf_nan=False)] = 1.0
    step_fraction: Annotated[float, Field(ge=0.001, le=0.05, allow_inf_nan=False)] = 0.01
    data_basis: SourceNote
    environment: SourceNote
    remediation: str = Field(default='', max_length=2000)
    future_conditions: str = Field(default='', max_length=2000)
    monitoring: str = Field(default='', max_length=2000)
    conditions: 'StepSixConditions | None' = None      # 0.99.20 (EDR-H59): 9.5.1.2 STEP 6(2)–(5)

    @model_serializer(mode='wrap')
    def _without_conditions(self, handler):
        data = handler(self)
        if data.get('conditions') is None:
            data.pop('conditions', None)
        return data

    @model_validator(mode='after')
    def consistent(self):
        cyclic = self.mechanism in ('fatigue', 'corrosion_fatigue')
        if cyclic:
            if self.growth is None:
                raise ValueError('Fatigue and corrosion fatigue need the cyclic growth law and loading.')
            if self.target_hours is not None or self.required_hours is not None:
                raise ValueError('Cyclic mechanisms use target and required cycles in the growth settings, not hours.')
        else:
            if self.growth is not None:
                raise ValueError('Stress corrosion and hydrogen assisted cracking use a time-dependent law, not the cyclic settings.')
            if self.time_law is None or self.target_hours is None:
                raise ValueError('Time-dependent growth needs the growth law (9F.171–9F.174) and the target period in hours.')
        if self.mechanism == 'fatigue' and self.time_law is not None:
            raise ValueError('Fatigue in an inert environment has no time-dependent term; select corrosion fatigue to superimpose one.')
        if self.mechanism == 'corrosion_fatigue':
            if self.growth.preset != 'custom':
                raise ValueError('The tabulated growth data are for air. Corrosion fatigue needs constants for the environment '
                                 '(9F.5.1.4(b): an upper-bound model): select custom constants.')
            if self.time_law is not None:
                if self.time_law.equation not in ('9F.171', '9F.172', '9F.173'):
                    raise ValueError('The stress-corrosion term of corrosion fatigue uses Eqs. 9F.171–9F.173.')
                if self.cycle_period_hours is None:
                    raise ValueError('Superimposing stress corrosion on fatigue needs the duration of one load cycle (hours).')
            elif self.cycle_period_hours is not None:
                raise ValueError('The cycle duration is used only with a superimposed stress-corrosion term.')
        if self.mechanism == 'scc' and self.time_law.equation == '9F.174':
            raise ValueError('Eq. 9F.174 is the hydrogen assisted cracking model; select HAC.')
        if self.mechanism == 'hac' and self.time_law.equation != '9F.174':
            raise ValueError('Hydrogen assisted cracking uses Eq. 9F.174.')
        return self


class SphereRequest(BaseModel):
    """Crack in a spherical shell: KSTC/RSTC (through-wall), KSSCCL1/2 with RSSCCL1/2 (360°), KSSCCE1/2 with RSSCCE1/2 (semi-elliptical).

    Consistent units: US in, psi, toughness psi√in; SI mm, MPa, toughness MPa√m. Polynomial coefficients σ0–σ4 act on (x/t)^i with x from the
    cracked surface; membrane/bending stresses (through-wall crack) are positive in tension at the inside surface."""
    model_config = ConfigDict(extra='forbid')
    unit_system: Literal['US', 'SI'] = 'US'
    shape: Literal['through_wall', '360', 'semi_elliptical'] = 'semi_elliptical'
    surface: Literal['inside', 'outside'] = 'inside'
    loading: Literal['pressure', 'polynomial', 'membrane_bending'] = 'pressure'
    inside_radius: Positive
    thickness: Positive
    depth: Positive | None = None
    half_length: Positive | None = None
    pressure: Nonnegative = 0.0
    stress: list[Number] | None = Field(default=None, min_length=5, max_length=5)
    membrane_stress: Number = 0.0
    bending_stress: Number = 0.0
    linear_stress: list[Number] | None = Field(default=None, min_length=2, max_length=2)   # 0.92.0: σ0, σ1 of σ0 + σ1·x/t

    @model_serializer(mode='wrap')
    def _drop_no_linear(self, handler):
        data = handler(self)
        if self.linear_stress is None:
            data.pop('linear_stress', None)
        return data

    @model_validator(mode='after')
    def _linear(self):
        return _apply_linear_stress(self)
    crack_face_pressure: Nonnegative = 0.0
    residual_profile: list[Number] | None = Field(default=None, min_length=5, max_length=5)
    yield_strength: Positive
    toughness: Positive
    deepest_constraint: Literal['plane_strain', 'plane_stress'] = 'plane_strain'
    tip_constraint: Literal['plane_strain', 'plane_stress'] = 'plane_stress'
    lr_max: Annotated[float, Field(gt=0, le=1.5, allow_inf_nan=False)] = 1.0
    source: str = Field(default='', max_length=2000)

    @model_validator(mode='after')
    def consistent(self):
        tw = self.shape == 'through_wall'
        if tw and self.half_length is None:
            raise ValueError('A through-wall crack needs the half-length c.')
        if not tw and self.depth is None:
            raise ValueError('A surface crack needs the depth a.')
        if not tw and self.depth >= self.thickness:
            raise ValueError('The crack depth must be less than the wall thickness.')
        if self.shape == 'semi_elliptical' and self.half_length is None:
            raise ValueError('A semi-elliptical crack needs the half-length c.')
        if self.loading == 'membrane_bending' and not tw:
            raise ValueError('Membrane and bending stresses are the through-wall form (Eq. 9B.203); use the polynomial for a surface crack.')
        if self.loading == 'polynomial' and tw:
            raise ValueError('A through-wall crack uses membrane and bending stresses (Eq. 9B.203) or pressure (Eq. 9B.205).')
        if self.loading == 'polynomial' and self.stress is None:
            raise ValueError('The polynomial form needs the stress coefficients σ0–σ4.')
        if self.loading == 'pressure' and (self.stress is not None or self.crack_face_pressure or self.membrane_stress or self.bending_stress):
            raise ValueError('Stress coefficients, membrane/bending stresses and crack-face pressure apply to the stress forms only.')
        return self


class SphereOptions(BaseModel):
    """A crack in a spherical shell in a saved assessment (9B.6.1-9B.6.6 with 9C.6.1-9C.6.6).

    Geometry, pressure, yield strength, toughness and the residual/secondary profiles come from the assessment. The stress
    polynomial (surface cracks, x from the cracked surface) or σm/σb (through-wall crack) are in the assessment's stress unit;
    the template's cylinder hoop polynomial is not used."""
    model_config = ConfigDict(extra='forbid')
    shape: Literal['through_wall', '360', 'semi_elliptical'] = 'semi_elliptical'
    surface: Literal['inside', 'outside'] = 'inside'
    loading: Literal['pressure', 'polynomial', 'membrane_bending'] = 'pressure'
    stress: list[Number] | None = Field(default=None, min_length=5, max_length=5)
    membrane_stress: Number = 0.0
    bending_stress: Number = 0.0
    linear_stress: list[Number] | None = Field(default=None, min_length=2, max_length=2)   # 0.92.0: σ0, σ1 of σ0 + σ1·x/t

    @model_serializer(mode='wrap')
    def _drop_no_linear(self, handler):
        data = handler(self)
        if self.linear_stress is None:
            data.pop('linear_stress', None)
        return data

    @model_validator(mode='after')
    def _linear(self):
        return _apply_linear_stress(self)
    stress_source: str = Field(default='', max_length=2000)

    @model_validator(mode='after')
    def consistent(self):
        tw = self.shape == 'through_wall'
        if self.loading == 'membrane_bending' and not tw:
            raise ValueError('Membrane and bending stresses are the through-wall form (Eq. 9B.203); use the polynomial for a surface crack.')
        if self.loading == 'polynomial' and tw:
            raise ValueError('A through-wall crack uses pressure (Eq. 9B.205) or membrane and bending stresses (Eq. 9B.203).')
        if self.loading == 'polynomial' and self.stress is None:
            raise ValueError('The polynomial form needs the stress coefficients σ0–σ4.')
        if self.loading == 'pressure' and (self.stress is not None or self.membrane_stress or self.bending_stress):
            raise ValueError('Stress coefficients and membrane/bending stresses apply to the stress forms only.')
        if self.loading != 'pressure' and not self.stress_source.strip():
            raise ValueError('Record the source of the sphere stress distribution.')
        if tw and self.surface != 'inside':
            raise ValueError('A through-wall crack has no cracked surface; leave the surface at its default.')
        return self


class PlateRequest(BaseModel):
    """Crack in a flat plate: KPTC/RPTC (through-wall), KPSCL1/RPSCL1 (infinite-length surface), KPSCE1/RPSCE1 and KPSCE2/RPSCE2
    (semi-elliptical surface). Consistent units: US in, psi, psi√in; SI mm, MPa, MPa√m. half_width W is measured from the crack
    centre line (Figures 9B.1/9B.2); omit it for an infinite plate. σb is positive in tension at the cracked surface."""
    model_config = ConfigDict(extra='forbid')
    unit_system: Literal['US', 'SI'] = 'US'
    shape: Literal['through_wall', 'infinite', 'semi_elliptical'] = 'semi_elliptical'
    loading: Literal['membrane_bending', 'polynomial'] = 'membrane_bending'
    thickness: Positive
    depth: Positive | None = None
    half_length: Positive | None = None
    half_width: Positive | None = None
    membrane_stress: Number = 0.0
    bending_stress: Number = 0.0
    stress: list[Number] | None = Field(default=None, min_length=5, max_length=5)
    crack_face_pressure: Nonnegative = 0.0
    residual_profile: list[Number] | None = Field(default=None, min_length=5, max_length=5)
    restraint: Literal['pin_jointed', 'bending_restraint', 'normal_restraint'] = 'pin_jointed'
    coefficients: Literal['note_h_table_9b_12', 'table_9b_3'] = 'note_h_table_9b_12'   # KPSCE2 / residual G0-G4 (0.98.5, EDR-C109)
    width_correction: Literal['eq_9b_19', 'eq_9b_41'] = 'eq_9b_19'                     # KPSCE1 membrane term (0.98.5, EDR-C110)
    shell: Literal['none', 'cylinder_longitudinal', 'cylinder_circumferential', 'sphere'] = 'none'   # 9B.3.4.2(d) (0.98.5, EDR-C111)
    inside_radius: Positive | None = None
    yield_strength: Positive
    toughness: Positive
    deepest_constraint: Literal['plane_strain', 'plane_stress'] = 'plane_strain'
    tip_constraint: Literal['plane_strain', 'plane_stress'] = 'plane_stress'
    lr_max: Annotated[float, Field(gt=0, le=1.5, allow_inf_nan=False)] = 1.0
    source: str = Field(default='', max_length=2000)

    @model_validator(mode='after')
    def consistent(self):
        if self.shape != 'infinite' and self.half_length is None:
            raise ValueError('This crack needs the half-length c.')
        if self.shell != 'none' and (self.shape != 'semi_elliptical' or self.inside_radius is None):
            raise ValueError('The 9B.3.4.2(d) shell modification applies to the semi-elliptical plate solutions and needs the inside radius.')
        if self.shape != 'through_wall' and self.depth is None:
            raise ValueError('A surface crack needs the depth a.')
        if self.shape != 'through_wall' and self.depth >= self.thickness:
            raise ValueError('The crack depth must be less than the plate thickness.')
        if self.shape == 'through_wall' and self.loading != 'membrane_bending':
            raise ValueError('The through-wall plate crack uses membrane and bending stress (Eq. 9B.8).')
        if self.shape == 'infinite' and self.loading != 'polynomial':
            raise ValueError('The infinite-length plate crack uses the stress polynomial (Eq. 9B.12); enter σ0 = σm + σb, σ1 = −2σb for a linear stress.')
        if self.loading == 'polynomial' and self.stress is None:
            raise ValueError('The polynomial form needs the stress coefficients σ0–σ4.')
        if self.loading == 'membrane_bending' and self.stress is not None:
            raise ValueError('Stress coefficients apply to the polynomial form only.')
        if self.loading == 'polynomial' and (self.membrane_stress or self.bending_stress):
            raise ValueError('Membrane and bending stresses apply to the membrane/bending form only.')
        if self.shape == 'infinite' and self.half_width is not None:
            raise ValueError('The infinite-length plate crack has no finite-width correction.')
        return self


class ArbitraryStressOptions(BaseModel):
    """A surface crack under an arbitrary through-wall stress distribution in a saved assessment: the eight 9B.14 weight-function solutions
    (KPSCL2, KPSCE3, KCSCLL3, KCSCLE3, KCSCCL3, KCSCCE3, KSSCCL3, KSSCCE3) with their paired reference stresses (0.99.9, EDR-H48).

    The thickness, depth, half-length (semi-elliptical families) and inside radius (shell families) come from the assessment inputs; the
    assessment pressure feeds only the circumferential reference-stress hoop term σmc. stress_points are (x/t, σ) in the assessment's stress
    unit, x from the cracked surface, spanning the full wall, piecewise linear; any crack-face pressure belongs in σ(x). Residual and
    secondary profiles are integrated through the same weight function. The 9B.14.4 crack-front-angle forms stay a tool diagnostic (EDR-C123)."""
    model_config = ConfigDict(extra='forbid')
    family: Literal['plate_infinite', 'plate_semi', 'cyl_long_infinite', 'cyl_long_semi', 'cyl_circ_360', 'cyl_circ_semi', 'sphere_360', 'sphere_semi']
    surface: Literal['inside', 'outside'] = 'inside'
    stress_points: list[Annotated[list[Number], Field(min_length=2, max_length=2)]] = Field(min_length=2, max_length=501)
    plate_coefficients: Literal['table_9b_12', 'closed_form'] = 'table_9b_12'
    half_width: Positive | None = None
    restraint: Literal['pin_jointed', 'bending_restraint', 'normal_restraint'] = 'pin_jointed'
    stress_source: SourceNote

    @model_serializer(mode='wrap')
    def _drop_defaults(self, handler):
        data = handler(self)
        for key, default in (('plate_coefficients', 'table_9b_12'), ('restraint', 'pin_jointed'), ('half_width', None)):
            if data.get(key) == default:
                data.pop(key, None)
        return data

    @model_validator(mode='after')
    def consistent(self):
        if self.family != 'plate_semi' and (self.plate_coefficients != 'table_9b_12' or self.half_width is not None or self.restraint != 'pin_jointed'):
            raise ValueError('The KPSCE3 weight-function choice, the plate half-width and the bending restraint belong to the semi-elliptical plate family.')
        if self.family.startswith('plate') and self.surface != 'inside':
            raise ValueError('A plate has no inside or outside surface: x is measured from the cracked surface; leave the surface at its default.')
        xs = [p[0] for p in self.stress_points]
        if abs(xs[0]) > 1e-9 or abs(xs[-1] - 1) > 1e-9 or any(b <= a + 1e-12 for a, b in zip(xs, xs[1:])):
            raise ValueError('The stress points must span the full wall with strictly increasing x/t: the first at 0 and the last at 1 (x from the cracked surface).')
        return self


class HoleOptions(BaseModel):
    """A crack at a circular hole in a plate in a saved assessment (9B.4 with 9C.4; 0.99.8, EDR-H47).

    The plate thickness, the crack depth a (surface and corner cracks) and the crack half-length c (the crack length from the hole edge
    for the through-wall solutions) come from the assessment inputs; the hole radius Rh, the plate half-width W (omit for a wide plate),
    the biaxiality ratio B (through-wall solutions, Figures 9B.7(b)/9B.8(b)) and the stresses are entered here in the assessment's
    units. Residual and secondary profiles enter through their membrane equivalents (Eq. 9B.4) via the membrane factor (EDR-C76). The
    assessment's inside radius and pressure are not used. σb is positive in tension at the cracked surface."""
    model_config = ConfigDict(extra='forbid')
    shape: Literal['tc1', 'tc2', 'sc1', 'sc2'] = 'sc2'      # KPHTC1 single edge, KPHTC2 double edge, KPHSC1 bore surface, KPHSC2 corner
    cracks: Literal['one', 'two'] = 'two'
    hole_radius: Positive
    half_width: Positive | None = None
    biaxiality: Number = 0.0
    membrane_stress: Number = 0.0
    bending_stress: Number = 0.0
    crack_face_pressure: Nonnegative = 0.0
    stress_source: SourceNote

    @model_validator(mode='after')
    def consistent(self):
        if self.shape == 'tc1' and self.cracks != 'one':
            raise ValueError('KPHTC1 is the single-edge-crack solution: one crack.')
        if self.shape == 'tc2' and self.cracks != 'two':
            raise ValueError('KPHTC2 is the double-edge-crack solution: two symmetric cracks.')
        if self.shape in ('tc1', 'tc2') and self.half_width is not None:
            raise ValueError('The through-wall solutions (Eqs. 9B.98–9B.108) are infinite-plate fits; leave the half-width W blank.')
        if self.shape == 'sc1' and self.bending_stress:
            raise ValueError('KPHSC1 is a membrane-stress solution (Eq. 9B.109); the bending stress applies to the corner crack (KPHSC2).')
        if self.shape in ('sc1', 'sc2') and self.biaxiality:
            raise ValueError('The biaxiality ratio B belongs to the through-wall solutions (Figures 9B.7(b)/9B.8(b)).')
        return self


class PlateOptions(BaseModel):
    """A crack in a flat plate in a saved assessment (9B.3.1, 9B.3.2, 9B.3.4, 9B.3.5 with 9C.3).

    Thickness, crack size, yield strength, toughness and the residual/secondary profiles come from the assessment; the assessment's
    inside radius and pressure are not used. Stresses are in the assessment's stress unit and half_width W in its length unit
    (measured from the crack centre line; omit it for an infinite plate). σb is positive in tension at the cracked surface."""
    model_config = ConfigDict(extra='forbid')
    shape: Literal['through_wall', 'infinite', 'semi_elliptical'] = 'semi_elliptical'
    loading: Literal['membrane_bending', 'polynomial'] = 'membrane_bending'
    half_width: Positive | None = None
    membrane_stress: Number = 0.0
    bending_stress: Number = 0.0
    stress: list[Number] | None = Field(default=None, min_length=5, max_length=5)
    crack_face_pressure: Nonnegative = 0.0
    restraint: Literal['pin_jointed', 'bending_restraint', 'normal_restraint'] = 'pin_jointed'
    stress_source: SourceNote
    # 0.99.6 (EDR-H45): the plate tool's options (0.98.5, EDR-C109–C111) in saved assessments. The shell modification takes the
    # assessment's inside radius as the shell radius (Ri/t > 10).
    coefficients: Literal['note_h_table_9b_12', 'table_9b_3'] = 'note_h_table_9b_12'
    width_correction: Literal['eq_9b_19', 'eq_9b_41'] = 'eq_9b_19'
    shell: Literal['none', 'cylinder_longitudinal', 'cylinder_circumferential', 'sphere'] = 'none'

    @model_serializer(mode='wrap')
    def _drop_default_options(self, handler):
        # Records made before 0.99.6 keep their shape: the option keys appear only when set.
        data = handler(self)
        for key, default in (('coefficients', 'note_h_table_9b_12'), ('width_correction', 'eq_9b_19'), ('shell', 'none')):
            if data.get(key) == default:
                data.pop(key, None)
        return data

    @model_validator(mode='after')
    def consistent(self):
        if self.shape == 'through_wall' and self.loading != 'membrane_bending':
            raise ValueError('The through-wall plate crack uses membrane and bending stress (Eq. 9B.8).')
        if self.shape == 'infinite' and self.loading != 'polynomial':
            raise ValueError('The infinite-length plate crack uses the stress polynomial (Eq. 9B.12).')
        if self.shape != 'semi_elliptical' and (self.coefficients != 'note_h_table_9b_12' or self.width_correction != 'eq_9b_19' or self.shell != 'none'):
            raise ValueError('The Table 9B.3 coefficients, the Eq. 9B.41 width factor and the 9B.3.4.2(d) shell modification belong to the semi-elliptical plate solutions.')
        if self.width_correction == 'eq_9b_41' and (self.loading != 'membrane_bending' or self.half_width is None):
            raise ValueError('The Eq. 9B.41/9B.42 finite-width factor applies to the KPSCE1 membrane term of a finite-width plate (9B.3.4.2(e)): enter the half-width W.')
        if self.shell != 'none' and self.half_width is not None:
            raise ValueError('With the 9B.3.4.2(d) shell modification the finite-width factor is 1: leave the half-width blank.')
        if self.loading == 'polynomial' and self.stress is None:
            raise ValueError('The polynomial form needs the stress coefficients σ0–σ4.')
        if self.loading == 'membrane_bending' and self.stress is not None:
            raise ValueError('Stress coefficients apply to the polynomial form only.')
        if self.loading == 'polynomial' and (self.membrane_stress or self.bending_stress):
            raise ValueError('Membrane and bending stresses apply to the membrane/bending form only.')
        if self.shape == 'infinite' and self.half_width is not None:
            raise ValueError('The infinite-length plate crack has no finite-width correction.')
        return self


class EmbeddedRequest(BaseModel):
    """Embedded crack (9B.3.7-9B.3.9 / 9C.3.7-9C.3.9; cylinders 9B.5.16-9B.5.19, spheres 9B.6.8/9B.6.9 use the same solutions).

    Consistent units: US in, psi, psi√in; SI mm, MPa, MPa√m. depth is the half-height a (crack height 2a); d1 is the distance from the
    reference surface (x = 0) to the crack centre. Stress polynomials use x/t from that surface; σb is positive in tension at x = t."""
    model_config = ConfigDict(extra='forbid')
    unit_system: Literal['US', 'SI'] = 'US'
    component: Literal['plate', 'cylinder', 'sphere'] = 'plate'
    orientation: Literal['longitudinal', 'circumferential'] = 'longitudinal'
    shape: Literal['infinite', 'elliptical'] = 'elliptical'
    loading: Literal['membrane_bending', 'polynomial'] = 'membrane_bending'
    thickness: Positive
    depth: Positive
    d1: Positive
    half_length: Positive | None = None
    half_width: Positive | None = None
    inside_radius: Positive | None = None
    membrane_stress: Number = 0.0
    bending_stress: Number = 0.0
    stress: list[Number] | None = Field(default=None, min_length=5, max_length=5)
    crack_face_pressure: Nonnegative = 0.0
    residual_profile: list[Number] | None = Field(default=None, min_length=5, max_length=5)
    yield_strength: Positive
    toughness: Positive
    deepest_constraint: Literal['plane_strain', 'plane_stress'] = 'plane_strain'
    tip_constraint: Literal['plane_strain', 'plane_stress'] = 'plane_stress'
    lr_max: Annotated[float, Field(gt=0, le=1.5, allow_inf_nan=False)] = 1.0
    source: str = Field(default='', max_length=2000)

    @model_validator(mode='after')
    def consistent(self):
        if self.shape == 'elliptical' and self.half_length is None:
            raise ValueError('An elliptical embedded crack needs the half-length c.')
        if self.shape == 'infinite' and (self.half_length is not None or self.half_width is not None):
            raise ValueError('An infinite-length embedded crack has no length or width inputs.')
        if self.shape == 'infinite' and self.loading != 'polynomial':
            raise ValueError('The infinite-length embedded crack uses the stress polynomial (Eq. 9B.71); enter σ0 = σm − σb, σ1 = 2σb for a linear stress.')
        if self.loading == 'polynomial' and self.stress is None:
            raise ValueError('The polynomial form needs the stress coefficients σ0–σ4.')
        if self.loading == 'membrane_bending' and self.stress is not None:
            raise ValueError('Stress coefficients apply to the polynomial form only.')
        if self.loading == 'polynomial' and (self.membrane_stress or self.bending_stress):
            raise ValueError('Membrane and bending stresses apply to the membrane/bending form only.')
        if self.component != 'plate' and self.inside_radius is None:
            raise ValueError('Cylinders and spheres need the inside radius (the solution applies for Ri/t ≥ 5).')
        return self


class FilletOptions(BaseModel):
    """A fillet-weld tee-joint crack in a saved assessment (KFWSCE1/RFWSCE1, 9B.12.1 / 9C.12.1, Figure 9B.33).

    The assessment supplies t, the crack depth a, the half-length c, yield strength, toughness and uniform residual/secondary
    stresses (applied through Mkm·Mm, EDR-C67); its inside radius and pressure are not used (EDR-C70). The weld angle is in
    degrees (30-60); lengths are in the assessment's length unit and stresses in its stress unit (σb in tension at the toe)."""
    model_config = ConfigDict(extra='forbid')
    half_width: Positive | None = None
    weld_toe_radius: Positive
    weld_angle_degrees: Annotated[float, Field(gt=0, lt=90, allow_inf_nan=False)] = 45.0
    attachment_length: Positive
    membrane_stress: Number = 0.0
    bending_stress: Number = 0.0
    crack_face_pressure: Nonnegative = 0.0
    restraint: Literal['pin_jointed', 'bending_restraint', 'normal_restraint'] = 'pin_jointed'
    stress_source: SourceNote


class HoleRequest(BaseModel):
    """Cracks at a hole in a plate: KPHTC1/RPHTC1 (through-wall single edge), KPHTC2/RPHTC2 (through-wall double edge),
    KPHSC1/RPHSC1 (surface crack in the hole bore, membrane) or KPHSC2/RPHSC2 (corner crack, membrane and bending).
    Consistent units: US in, psi, psi√in; SI mm, MPa, MPa√m. Rh is the hole radius; c the crack length from the hole edge
    (through-wall) or the surface half-length; biaxiality B per Figures 9B.7(b)/9B.8(b). The surface/corner solutions are for
    two symmetric cracks; cracks = 'one' applies the Eq. 9B.120 estimate."""
    model_config = ConfigDict(extra='forbid')
    unit_system: Literal['US', 'SI'] = 'US'
    kind: Literal['tc1', 'tc2', 'sc1', 'sc2'] = 'sc2'
    cracks: Literal['one', 'two'] = 'two'
    thickness: Positive
    hole_radius: Positive
    half_length: Positive
    depth: Positive | None = None
    half_width: Positive | None = None
    biaxiality: Number = 0.0
    membrane_stress: Number = 0.0
    bending_stress: Number = 0.0
    crack_face_pressure: Nonnegative = 0.0
    residual_stress: Number = 0.0
    yield_strength: Positive
    toughness: Positive
    deepest_constraint: Literal['plane_strain', 'plane_stress'] = 'plane_strain'
    tip_constraint: Literal['plane_strain', 'plane_stress'] = 'plane_stress'
    lr_max: Annotated[float, Field(gt=0, le=1.5, allow_inf_nan=False)] = 1.0
    source: str = Field(default='', max_length=2000)

    @model_validator(mode='after')
    def consistent(self):
        if self.kind in ('sc1', 'sc2') and self.depth is None:
            raise ValueError('The surface and corner crack solutions need the depth a.')
        if self.kind in ('tc1', 'tc2') and self.biaxiality is None:
            raise ValueError('Enter the biaxiality ratio B (0 for uniaxial).')
        return self


class WeightFunctionRequest(BaseModel):
    """A surface crack under an arbitrary through-wall stress by the 9B.14 weight-function method (KPSCL2, KPSCE3, KCSCLL3, KCSCCL3,
    KCSCLE3, KCSCCE3, KSSCCL3, KSSCCE3). stress_points are (x/t, σ) pairs spanning the full wall, x from the cracked surface,
    treated as piecewise linear; include any crack-face pressure in σ(x). pressure feeds only the circumferential reference-stress
    hoop term σmc (9C.82/9C.83). Consistent units: US in, psi, psi√in; SI mm, MPa, MPa√m."""
    model_config = ConfigDict(extra='forbid')
    unit_system: Literal['US', 'SI'] = 'US'
    family: Literal['plate_infinite', 'plate_semi', 'cyl_long_infinite', 'cyl_long_semi', 'cyl_circ_360', 'cyl_circ_semi',
                    'sphere_360', 'sphere_semi'] = 'plate_semi'
    surface: Literal['inside', 'outside'] = 'inside'
    inside_radius: Positive | None = None
    thickness: Positive
    depth: Positive
    half_length: Positive | None = None
    half_width: Positive | None = None
    pressure: Nonnegative = 0.0
    stress_points: list[Annotated[list[Number], Field(min_length=2, max_length=2)]] = Field(min_length=2, max_length=5001)
    plate_coefficients: Literal['table_9b_12', 'closed_form'] = 'table_9b_12'   # KPSCE3: Table 9B.12 at t/Ri = 0 or Eqs. 9B.49-9B.70 (0.98.5, EDR-C112)
    crack_front_angle: Annotated[float, Field(gt=0, lt=90, allow_inf_nan=False)] | None = None   # 0.98.12: K at φ (degrees) by 9B.14.4/9B.14.5(c), semi families (EDR-C123)
    residual_stress: Number = 0.0
    restraint: Literal['pin_jointed', 'bending_restraint', 'normal_restraint'] = 'pin_jointed'
    yield_strength: Positive
    toughness: Positive
    deepest_constraint: Literal['plane_strain', 'plane_stress'] = 'plane_strain'
    tip_constraint: Literal['plane_strain', 'plane_stress'] = 'plane_stress'
    lr_max: Annotated[float, Field(gt=0, le=1.5, allow_inf_nan=False)] = 1.0
    source: str = Field(default='', max_length=2000)

    @model_validator(mode='after')
    def consistent(self):
        if self.family.endswith('semi') and self.half_length is None:
            raise ValueError('The semi-elliptical families need the half-length c.')
        if (self.family.startswith('cyl') or self.family.startswith('sphere')) and self.inside_radius is None:
            raise ValueError('The shell families need the inside radius.')
        if self.crack_front_angle is not None and (not self.family.endswith('semi') or self.plate_coefficients == 'closed_form'):
            raise ValueError('A crack-front angle applies to the semi-elliptical families with tabulated G0/G1 (not the closed-form plate weight function).')
        return self


class FilletRequest(BaseModel):
    """Semi-elliptical surface crack at the weld toe of a fillet-welded tee joint (KFWSCE1/RFWSCE1, Figure 9B.33). Consistent units:
    US in, psi, psi√in; SI mm, MPa, MPa√m; the weld angle is entered in degrees (30-60). half_width W is from the crack centre line;
    omit it for a wide plate. attachment_length L is the attached member's footprint on the plate. σb is positive in tension at the toe."""
    model_config = ConfigDict(extra='forbid')
    unit_system: Literal['US', 'SI'] = 'US'
    thickness: Positive
    depth: Positive
    half_length: Positive
    half_width: Positive | None = None
    weld_toe_radius: Positive
    weld_angle_degrees: Annotated[float, Field(gt=0, lt=90, allow_inf_nan=False)] = 45.0
    attachment_length: Positive
    membrane_stress: Number = 0.0
    bending_stress: Number = 0.0
    crack_face_pressure: Nonnegative = 0.0
    residual_stress: Number = 0.0
    restraint: Literal['pin_jointed', 'bending_restraint', 'normal_restraint'] = 'pin_jointed'
    yield_strength: Positive
    toughness: Positive
    deepest_constraint: Literal['plane_strain', 'plane_stress'] = 'plane_strain'
    tip_constraint: Literal['plane_strain', 'plane_stress'] = 'plane_stress'
    lr_max: Annotated[float, Field(gt=0, le=1.5, allow_inf_nan=False)] = 1.0
    source: str = Field(default='', max_length=2000)

    @property
    def weld_angle(self):
        return math.radians(self.weld_angle_degrees)


class RingRequest(BaseModel):
    """360° circumferential surface crack at the fillet-weld toe of an internal ring stiffener under internal pressure: KRCSCCL1/RRCSCCL1
    (one crack) or KRCSCCL2/RRCSCCL2 (cracks at both toes). Consistent units: US in, psi, psi√in; SI mm, MPa, MPa√m. ring_area Ar is the
    ring cross-sectional area (length²); stress_id and stress_od are the axial surface stresses at the ring in the uncracked cylinder.
    configuration 'external_vacuum' applies the same solution to an external ring under partial or full vacuum per 9B.9.1.2(f)
    (pressure is then the magnitude of the pressure differential)."""
    model_config = ConfigDict(extra='forbid')
    unit_system: Literal['US', 'SI'] = 'US'
    configuration: Literal['internal_pressure', 'external_vacuum'] = 'internal_pressure'
    cracks: Literal['one', 'both'] = 'one'
    inside_radius: Positive
    thickness: Positive
    depth: Positive
    ring_area: Positive
    pressure: Nonnegative
    stress_id: Number = 0.0
    stress_od: Number = 0.0
    residual_stress: Number = 0.0
    yield_strength: Positive
    toughness: Positive
    constraint: Literal['plane_strain', 'plane_stress'] = 'plane_strain'
    lr_max: Annotated[float, Field(gt=0, le=1.5, allow_inf_nan=False)] = 1.0
    source: str = Field(default='', max_length=2000)


class BarRequest(BaseModel):
    """Surface crack in a round bar or bolt: KBSCL/RBSCL (360°), KBSCS/RBSCS (straight front), KBSCC/RBSCC (semi-circular) or
    KBSC/RBSC (bolt; radius = thread-root radius Rth). Consistent units: US in, psi, psi√in; SI mm, MPa, MPa√m (forces in lbf or N,
    moments in lbf·in or N·mm). σb is the outer-fibre bending stress, positive in tension at the crack."""
    model_config = ConfigDict(extra='forbid')
    unit_system: Literal['US', 'SI'] = 'US'
    shape: Literal['360', 'straight', 'semi_circular', 'bolt'] = 'straight'
    loading: Literal['stress', 'force_moment'] = 'stress'
    radius: Positive
    depth: Positive
    membrane_stress: Number = 0.0
    bending_stress: Number = 0.0
    axial_force: Number = 0.0
    bending_moment: Number = 0.0
    residual_stress: Number = 0.0
    yield_strength: Positive
    toughness: Positive
    constraint: Literal['plane_strain', 'plane_stress'] = 'plane_strain'
    lr_max: Annotated[float, Field(gt=0, le=1.5, allow_inf_nan=False)] = 1.0
    source: str = Field(default='', max_length=2000)

    @model_validator(mode='after')
    def consistent(self):
        if self.loading == 'stress' and (self.axial_force or self.bending_moment):
            raise ValueError('Enter either σm and σb or the axial force and bending moment, not both.')
        if self.loading == 'force_moment' and (self.membrane_stress or self.bending_stress):
            raise ValueError('Enter either σm and σb or the axial force and bending moment, not both.')
        return self


class NozzleRequest(BaseModel):
    """Quarter-circular corner crack at a nozzle (crack G, Figures 9B.26/9B.27): KNCC1/RNCC1 (membrane stress σnom with the stress
    concentration factor ktn) or KNCC2/RNCC2 (cubic stress σ0 + σ1x + σ2x² + σ3x³ along the bisector, x in length units).
    Consistent units: US in, psi, psi√in; SI mm, MPa, MPa√m. nozzle_diameter dn is measured between the nozzle wall mid-planes.
    reference_membrane_stress overrides Pm for the reference stress (default σnom for KNCC1, Eq. 9C.4 over t for KNCC2)."""
    model_config = ConfigDict(extra='forbid')
    unit_system: Literal['US', 'SI'] = 'US'
    shell: Literal['cylinder', 'sphere', 'plate'] = 'cylinder'
    loading: Literal['membrane', 'cubic'] = 'membrane'
    thickness: Positive
    nozzle_thickness: Positive
    nozzle_diameter: Positive
    depth: Positive
    nominal_stress: Number = 0.0
    scf: Number = 1.0
    stress: list[Number] | None = Field(default=None, min_length=4, max_length=4)
    crack_face_pressure: Nonnegative = 0.0
    reference_membrane_stress: Number | None = None
    residual_stress: Number = 0.0
    residual_profile: list[Number] | None = Field(default=None, min_length=4, max_length=4)
    yield_strength: Positive
    toughness: Positive
    deepest_constraint: Literal['plane_strain', 'plane_stress'] = 'plane_strain'
    tip_constraint: Literal['plane_strain', 'plane_stress'] = 'plane_stress'
    lr_max: Annotated[float, Field(gt=0, le=1.5, allow_inf_nan=False)] = 1.0
    source: str = Field(default='', max_length=2000)

    @model_validator(mode='after')
    def consistent(self):
        if self.loading == 'cubic' and self.stress is None:
            raise ValueError('KNCC2 needs the cubic stress coefficients σ0–σ3.')
        if self.loading == 'membrane' and (self.stress is not None or self.residual_profile is not None):
            raise ValueError('Cubic stress coefficients apply to KNCC2 only; KNCC1 takes σnom, ktn and a uniform residual stress.')
        if self.loading == 'cubic' and (self.nominal_stress or self.scf != 1.0 or self.residual_stress):
            raise ValueError('σnom, ktn and the uniform residual stress apply to KNCC1 only; enter the cubic coefficients for KNCC2.')
        return self


class RingOptions(BaseModel):
    """A ring-stiffened cylinder crack in a saved assessment (9B.9 / 9C.9 with Table 9B.21).

    The assessment supplies Ri, t, the crack depth a, the internal pressure p, yield strength, toughness and uniform residual/secondary
    stresses (EDR-C66). ring_area Ar is the ring cross-sectional area in the assessment's length unit squared; stress_id and stress_od
    are the axial surface stresses at the ring in the uncracked cylinder, in its stress unit (9C.9.1.2(b))."""
    model_config = ConfigDict(extra='forbid')
    cracks: Literal['one', 'both'] = 'one'
    ring_area: Positive
    stress_id: Number = 0.0
    stress_od: Number = 0.0
    stress_source: SourceNote


class BarOptions(BaseModel):
    """A round bar or bolt crack in a saved assessment (9B.11 / 9C.11).

    The assessment's thickness is the bar diameter D = 2Ro (for a bolt, 2Rth at the thread root) and its depth the crack depth a;
    yield strength, toughness and uniform residual/secondary stresses come from the assessment (EDR-C61). Stresses are in the
    assessment's stress unit; forces in lbf or N and moments in lbf·in or N·mm."""
    model_config = ConfigDict(extra='forbid')
    shape: Literal['360', 'straight', 'semi_circular', 'bolt'] = 'straight'
    loading: Literal['stress', 'force_moment'] = 'stress'
    membrane_stress: Number = 0.0
    bending_stress: Number = 0.0
    axial_force: Number = 0.0
    bending_moment: Number = 0.0
    stress_source: SourceNote

    @model_validator(mode='after')
    def consistent(self):
        if self.loading == 'stress' and (self.axial_force or self.bending_moment):
            raise ValueError('Enter either σm and σb or the axial force and bending moment, not both.')
        if self.loading == 'force_moment' and (self.membrane_stress or self.bending_stress):
            raise ValueError('Enter either σm and σb or the axial force and bending moment, not both.')
        return self


class NozzleOptions(BaseModel):
    """A nozzle corner crack in a saved assessment (crack G, 9B.8.1/9B.8.2 with 9C.8.1/9C.8.2).

    The assessment's depth is the corner crack radius a and its thickness is the shell thickness t; yield strength, toughness and the
    residual/secondary profiles come from the assessment (uniform for KNCC1; at most cubic for KNCC2, EDR-C57). nozzle_thickness tn and
    nozzle_diameter dn (between the wall mid-planes) are in the assessment's length unit; stresses in its stress unit, and the KNCC2
    coefficients σi in stress/lengthⁱ along the bisector (Eq. 9B.225)."""
    model_config = ConfigDict(extra='forbid')
    shell: Literal['cylinder', 'sphere', 'plate'] = 'cylinder'
    loading: Literal['membrane', 'cubic'] = 'membrane'
    nozzle_thickness: Positive
    nozzle_diameter: Positive
    nominal_stress: Number = 0.0
    scf: Number = 1.0
    stress: list[Number] | None = Field(default=None, min_length=4, max_length=4)
    crack_face_pressure: Nonnegative = 0.0
    reference_membrane_stress: Number | None = None
    stress_source: SourceNote

    @model_validator(mode='after')
    def consistent(self):
        if self.loading == 'cubic' and self.stress is None:
            raise ValueError('KNCC2 needs the cubic stress coefficients σ0–σ3.')
        if self.loading == 'membrane' and self.stress is not None:
            raise ValueError('Cubic stress coefficients apply to KNCC2 only; KNCC1 takes σnom and ktn.')
        if self.loading == 'cubic' and (self.nominal_stress or self.scf != 1.0):
            raise ValueError('σnom and ktn apply to KNCC1 only; enter the cubic coefficients for KNCC2.')
        return self


class EmbeddedOptions(BaseModel):
    """An embedded crack in a saved assessment (9B.3.7-9B.3.9, 9B.5.16-9B.5.19, 9B.6.8/9B.6.9 with Eq. 9C.35).

    The assessment's depth is the crack half-height a and its half-length is c (elliptical shape); thickness, yield strength, toughness,
    residual/secondary profiles and, for cylinders and spheres, the inside radius come from the assessment. d1 (crack-centre depth from
    the reference surface x = 0) and half_width are in the assessment's length unit; stresses in its stress unit (σb in tension at x = t)."""
    model_config = ConfigDict(extra='forbid')
    component: Literal['plate', 'cylinder', 'sphere'] = 'plate'
    orientation: Literal['longitudinal', 'circumferential'] = 'longitudinal'
    shape: Literal['infinite', 'elliptical'] = 'elliptical'
    loading: Literal['membrane_bending', 'polynomial'] = 'membrane_bending'
    d1: Positive
    half_width: Positive | None = None
    membrane_stress: Number = 0.0
    bending_stress: Number = 0.0
    stress: list[Number] | None = Field(default=None, min_length=5, max_length=5)
    crack_face_pressure: Nonnegative = 0.0
    stress_source: SourceNote

    @model_validator(mode='after')
    def consistent(self):
        if self.shape == 'infinite' and self.loading != 'polynomial':
            raise ValueError('The infinite-length embedded crack uses the stress polynomial (Eq. 9B.71).')
        if self.loading == 'polynomial' and self.stress is None:
            raise ValueError('The polynomial form needs the stress coefficients σ0–σ4.')
        if self.loading == 'membrane_bending' and self.stress is not None:
            raise ValueError('Stress coefficients apply to the polynomial form only.')
        if self.loading == 'polynomial' and (self.membrane_stress or self.bending_stress):
            raise ValueError('Membrane and bending stresses apply to the membrane/bending form only.')
        if self.half_width is not None and (self.component != 'plate' or self.shape != 'elliptical'):
            raise ValueError('The plate half-width applies to an elliptical crack in a plate only.')
        return self


class Annex9IOptions(BaseModel):
    """9.4.3.4 / Annex 9I (0.99.19, EDR-H58): crack-front averaged K for Kr, with the 9I.1.2 statements and, for a pressure route, the supplied
    primary linearisation (input stress unit)."""
    model_config = ConfigDict(extra='forbid')
    material_note: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)]
    linearity_note: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)]
    primary_membrane: Number | None = None
    primary_bending: Number | None = None
    primary_basis: str | None = Field(default=None, max_length=2000)

    @model_validator(mode='after')
    def basis_with_values(self):
        if self.primary_membrane is not None and not (self.primary_basis or '').strip():
            raise ValueError('A supplied primary linearisation for Annex 9I needs its basis.')
        return self


class LimitingFlawOptions(BaseModel):
    """9.4.3.5 limiting flaw size (0.99.18): proportional increments by the aspect ratio up to max_scale times the inspected size."""
    model_config = ConfigDict(extra='forbid')
    max_scale: Annotated[float, Field(gt=1, le=20, allow_inf_nan=False)] = 5.0


class DuctileTearing(BaseModel):
    """Level 3 Method D (9.4.4.1(d)): J-R curve, crack extensions and the J-to-K conversion (0.90.0, EDR-C101)."""
    model_config = ConfigDict(extra='forbid')
    jr_source: Literal['table_9f3', 'supplied'] = 'table_9f3'
    table_material: Literal['generic_cs_1', 'generic_cs_2', 'generic_cs_3', 't304_ss', 'generic_ss_smaw', 'generic_ss_saw', 'a508_cl3',
                            'a106_grb_nps8', 'tp304_ss_nps4'] | None = None
    jr_c: Positive | None = None                 # C_R in (in·lb/in²)/in^n (US) or (kJ/m²)/mm^n (SI)
    jr_n: Annotated[float, Field(gt=0, lt=1.5, allow_inf_nan=False)] | None = None
    jr_initiation: Positive | None = None        # J_i, recorded
    modulus: Positive                            # E at the assessment temperature (input stress unit)
    poisson: Annotated[float, Field(ge=0, lt=0.5, allow_inf_nan=False)] = 0.3
    increments: list[Positive] | None = Field(default=None, min_length=1, max_length=40)    # Δa_j (input length unit)
    max_extension: Positive | None = None
    steps: Annotated[int, Field(ge=2, le=40)] = 10
    apply_to_length: bool = True                 # surface and embedded flaws: Δa also applied to the flaw length (STEP 3)
    basis: SourceNote                            # source of the J-R curve and why it represents the material

    @model_validator(mode='after')
    def check_curve(self):
        if self.jr_source == 'table_9f3' and self.table_material is None:
            raise ValueError('Select the Table 9F.3 material for the J-R curve.')
        if self.jr_source == 'supplied' and None in (self.jr_c, self.jr_n):
            raise ValueError('A supplied J-R curve needs C_R and n_R (J_R = C_R(Δa)^n_R).')
        if self.increments is None and self.max_extension is None:
            raise ValueError('Give the crack depth increments or the maximum extension and the number of steps (9.4.4.1(d) STEP 3).')
        return self


class MethodCOptions(BaseModel):
    """0.99.22 (EDR-H61): Level 3 Method C inputs from the engineer's elastic-plastic FE analysis (Annex 9G.4.2): [applied primary stress, J] per
    load step (stress in the input unit; J in in·lb/in² or kJ/m²), E and ν, the operating primary stress and the elastic K_I^SR (K input unit)."""
    model_config = ConfigDict(extra='forbid')
    modulus: Positive
    poisson: Annotated[float, Field(ge=0, lt=0.5, allow_inf_nan=False)] = 0.3
    steps: list[Annotated[list[Number], Field(min_length=2, max_length=2)]] = Field(min_length=4, max_length=200)
    elastic_steps: Annotated[int, Field(ge=1, le=20)] = 2
    operating_stress: Positive
    k_sr: Nonnegative = 0.0
    k_sr_source: str = Field(default='', max_length=2000)
    source: SourceNote                                   # the FE model, mesh and convergence evidence (9G.3)

    @model_validator(mode='after')
    def sourced_ksr(self):
        if self.k_sr > 0 and not self.k_sr_source.strip():
            raise ValueError('Method C STEP 11: record how K_I^SR was obtained (crack-face traction or weight function, 9G.4.2(k)).')
        return self


class Level3Record(BaseModel):
    """9.4.4: the Level 3 method and the required uncertainty treatment and documentation (0.90.0, EDR-F05)."""
    model_config = ConfigDict(extra='forbid')
    method: Literal['A', 'B', 'C', 'D', 'E']
    tearing_fad: Literal['A', 'B'] | None = None
    uncertainty: Literal['sensitivity_analysis', 'partial_safety_factors', 'probabilistic_analysis']
    uncertainty_reference: SourceNote            # what was varied or which factors, and the outcome
    study_id: Annotated[str, StringConstraints(min_length=1, max_length=100)] | None = None   # a saved study in this workspace
    documentation: SourceNote                    # 9.4.4.3: where the method, assumptions and conclusions are documented
    method_e_procedure: str | None = Field(default=None, max_length=4000)   # 0.99.22: Method E, the recognized procedure used and its result

    @model_serializer(mode='wrap')
    def _without_method_e(self, handler):
        data = handler(self)
        if data.get('method_e_procedure') is None:
            data.pop('method_e_procedure', None)
        return data


class SolutionDeclaration(BaseModel):
    """0.88.0: what the engineer declares about the flaw and its location; the guide maps it to Annex 9B/9C/9D candidates."""
    model_config = ConfigDict(extra='forbid')
    component: Literal['cylinder', 'sphere', 'plate', 'nozzle', 'bar', 'bolt', 'ring_stiffened_cylinder', 'fillet_tee_joint', 'elbow', 'plate_with_hole']
    crack: Literal['surface', 'through_wall', 'embedded', 'corner']
    orientation: Literal['longitudinal', 'circumferential'] = 'longitudinal'
    extent: Literal['finite', 'full'] = 'finite'          # full: 360° or infinite length
    surface: Literal['inside', 'outside'] = 'inside'
    loading: Literal['pressure', 'membrane_bending', 'polynomial', 'force_moment'] = 'pressure'
    joint: Literal['none', 'longitudinal_seam', 'circumferential_girth', 'tee_fillet', 'nozzle_corner', 'branch_connection', 'repair'] = 'none'
    attachment: Literal['flat_plate', 'longitudinal_cylinder', 'circumferential_cylinder', 'sphere'] | None = None   # 9B.12.2 junction
    shell: Literal['cylinder', 'sphere', 'plate'] | None = None                                                     # nozzle shell
    nozzle_position: Literal['G', 'A', 'B', 'C_E', 'D_F'] = 'G'      # 0.92.0: Figure 9B.26 crack position (9B.8.3)


class SolutionSelection(BaseModel):
    """0.88.0: the declaration, the chosen candidate and why; the record lists the alternatives (EDR-C99)."""
    model_config = ConfigDict(extra='forbid')
    declaration: SolutionDeclaration
    chosen: Annotated[str, StringConstraints(min_length=1, max_length=80)]
    reason: SourceNote


class LoadCase(BaseModel):
    """0.87.0: one load case; a None field keeps the base-case input. The base case (the entered inputs) is always case 1."""
    model_config = ConfigDict(extra='forbid')
    label: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]
    pressure: Nonnegative | None = None
    temperature: Number | None = None
    primary_stress: list[Number] | None = Field(default=None, min_length=5, max_length=5)
    residual_stress: Nonnegative | None = None
    secondary_coefficients: list[Number] | None = Field(default=None, min_length=5, max_length=5)   # replaces the secondary profile
    note: str = Field(default='', max_length=400)


class LoadCases(BaseModel):
    """0.87.0: additional load cases run with the same flaw, solution and material; the governing case is reported (EDR-C98)."""
    model_config = ConfigDict(extra='forbid')
    cases: list[LoadCase] = Field(min_length=1, max_length=20)
    basis: SourceNote                 # where the load cases come from (operating envelope, upset, start-up, hydrotest …)


class MaterialReference(BaseModel):
    """0.86.0: the library material applied to this request and the values it supplied (recorded; the inputs stay editable)."""
    model_config = ConfigDict(extra='forbid')
    library_id: SourceNote
    revision: Annotated[int, Field(ge=1)]
    name: SourceNote
    specification: str = Field(default='', max_length=120)
    material_group: str | None = None
    material_class: Literal['yield_plateau', 'a508', 'c_mn', 'austenitic', 'unknown'] = 'unknown'
    temperature: Number
    unit_system: Literal['US', 'SI']
    yield_strength: Positive                 # the library value at the temperature (input stress unit)
    tensile_strength: Positive | None = None
    modulus: Positive | None = None
    provenance: SourceNote


class CalculationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    example_id: Literal["new-pressure", "new-stress", "new-pressure-outside", "new-stress-outside", "sample-9-5", "demethanizer-cd1-1", "demethanizer-ab1-1",
                        "demethanizer-cd2-1", "demethanizer-ab2-1", "demethanizer-cd1-2",
                        "demethanizer-cd2-2", "demethanizer-ab1-2", "demethanizer-ab2-2"]
    inputs: Inputs
    coefficients: CoefficientInput = Field(default_factory=ExampleCoefficients)
    fad: FadOptions | None = None
    fad_curve: MaterialFadCurve | None = None   # Level 3 Method B option; None keeps the Eq. 9.22 default
    pressure_reference: Literal['automatic', 'include_bending', 'neglect_small_bending'] = 'automatic'
    pressure_sif: Literal['example_g0', 'equation_9b_187'] = 'example_g0'
    crack_length: Literal['finite', 'infinite'] = 'finite'
    crack_type: Literal['surface', 'through_wall'] = 'surface'
    lbb: LbbOptions | None = None
    circumferential: CircumferentialOptions | None = None
    remaining_life: RemainingLifeOptions | None = None
    sphere: SphereOptions | None = None
    plate: PlateOptions | None = None
    hole: HoleOptions | None = None            # 0.99.8: a crack at a hole in a plate (9B.4/9C.4)
    arbitrary: ArbitraryStressOptions | None = None   # 0.99.9: the 9B.14 arbitrary-stress (weight-function) solutions
    embedded: EmbeddedOptions | None = None
    nozzle: NozzleOptions | None = None
    bar: BarOptions | None = None
    ring: RingOptions | None = None
    fillet: FilletOptions | None = None
    tee_junction: TeeJunctionOptions | None = None
    material_reference: MaterialReference | None = None
    load_cases: LoadCases | None = None
    solution_selection: SolutionSelection | None = None
    ductile_tearing: DuctileTearing | None = None
    level3: Level3Record | None = None
    limiting_flaw: LimitingFlawOptions | None = None   # 0.99.18 (EDR-H57): 9.4.3.5
    annex_9i: Annex9IOptions | None = None             # 0.99.19 (EDR-H58): 9.4.3.4
    method_c: MethodCOptions | None = None             # 0.99.22 (EDR-H61): Level 3 Method C
    component: ComponentOptions | None = None
    primary_profile: PrimaryProfileBasis | None = None
    characterization: CharacterizationInput | None = None
    material: Annotated[SuppliedToughness | IndexedToughness | MasterCurveToughness | UpperShelfCharpyToughness | AusteniticTableToughness | AsmeViiiToughness | TestDataToughness,
                        Field(discriminator='mode')] = Field(default_factory=SuppliedToughness)
    stress_profiles: StressProfiles = Field(default_factory=StressProfiles)
    applicability: ApplicabilityOptions = Field(default_factory=ApplicabilityOptions)

    @model_validator(mode='after')
    def blank_inputs_the_route_uses(self):
        # 0.94.0: a blank input is allowed only where the selected route does not use it ("Enter the pressure: …" otherwise).
        from .relevance import complete_inputs
        complete_inputs(self)
        return self


class SaveRequest(CalculationRequest):
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]



CrackGrowthRequest.model_rebuild()

StressProfileSpec.model_rebuild()

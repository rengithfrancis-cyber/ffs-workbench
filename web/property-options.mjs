// Quantities use the assessment's unit system; dimensionless lookup bindings do not change.
export const pressureFactor = 0.006894757293168361;
export const sifFactor = pressureFactor * Math.sqrt(0.0254);
// 0.99.37 (UI-001, EDR-H76): one factor per physical dimension, US → SI. Temperatures use temp(); intervals scale by 5/9.
export const UNIT = {length: 25.4, area: 645.16, stress: pressureFactor, toughness: sifFactor, toughnessKsi: sifFactor*1000,
  energy: 1.3558179483314004, jIntegral: 0.17512683524647636, force: 4.4482216152605, moment: 112.9848290276167,
  heatInput: 1000/25.4, travelSpeed: 25.4/60};

export function convertAssessmentUnits(inputs, material, profiles, target) {
  const result = structuredClone({inputs, material, profiles});
  if (inputs.unit_system === target) return result;
  const si = target === 'SI', stress = si ? pressureFactor : 1/pressureFactor;
  const length = si ? 25.4 : 1/25.4, toughness = si ? sifFactor : 1/sifFactor;
  const multiply = (object, key, factor) => {if(object[key] != null)object[key] *= factor;};
  const temp = v => v == null ? v : si ? (v-32)*5/9 : v*9/5+32;
  const v = result.inputs, m = result.material;
  for(const key of ['inside_radius','thickness','depth','half_length']) multiply(v,key,length);
  for(const key of ['pressure','residual_stress','yield_strength']) multiply(v,key,stress);
  v.primary_stress = v.primary_stress.map(x=>x == null ? x : x*stress);
  multiply(v,'toughness',toughness);v.temperature=temp(v.temperature);v.unit_system=target;
  const energy = si ? UNIT.energy : 1/UNIT.energy, jint = si ? UNIT.jIntegral : 1/UNIT.jIntegral, interval = si ? 5/9 : 9/5;
  if(m.mode==='indexed_curve') {
    m.reference_temperature=temp(m.reference_temperature);multiply(m,'upper_shelf_toughness',toughness);
    multiply(m,'specified_yield',stress);multiply(m,'charpy_energy',energy);                 // 0.99.37 (UI-001): the exemption-curve T_ref inputs
  }
  if(m.mode==='asme_viii') multiply(m,'specified_yield',stress);
  if(m.mode==='test_data') {
    for(const k of ['modulus','test_yield','test_tensile'])multiply(m,k,stress);
    multiply(m,'test_j',jint);multiply(m,'test_ctod',length);
  }
  if(m.mode==='upper_shelf_charpy') {multiply(m,'cv_upper_shelf',energy);multiply(m,'modulus',stress);}
  if(m.mode==='austenitic_table') multiply(m,'modulus',stress);
  if(m.mode==='master_curve') {
    // Temperatures and stresses convert; Charpy energies (J ↔ ft-lb) and test toughness/J/CTOD use their own units.
    for(const k of ['reference_temperature','cv_temperature','t_reference','test_temperature'])m[k]=temp(m[k]);
    if(m.tanh_c!=null)m.tanh_c*=si?5/9:9/5;
    multiply(m,'upper_shelf_toughness',toughness);
    for(const k of ['specified_yield','test_modulus','test_yield','test_tensile'])multiply(m,k,stress);
    for(const k of ['cv','cv_lower_shelf','cv_upper_shelf'])multiply(m,k,si?1.3558179483314004:1/1.3558179483314004);
    multiply(m,'test_toughness',si?sifFactor*1000:1/(sifFactor*1000));multiply(m,'test_j',si?0.17512683524647636:1/0.17512683524647636);
    for(const k of ['test_ctod','test_thickness'])multiply(m,k,length);
    const adj = m.t0_adjustments;
    if(adj) {
      for(const k of ['k_rate_dynamic','k_rate_static'])multiply(adj,k,si?UNIT.toughnessKsi:1/UNIT.toughnessKsi);
      if(adj.hydrogen)multiply(adj.hydrogen,'alternative_shift',interval);
    }
    if(m.constraint_9h)for(const k of ['primary_membrane','primary_bending'])multiply(m.constraint_9h,k,stress);
  }
  for(const p of Object.values(result.profiles)) {
    if(p.mode==='polynomial') p.coefficients=p.coefficients.map(x=>x == null ? x : x*stress);
    if(p.mode==='annex_9d') {
      multiply(p,'yield_strength',stress);multiply(p,'weld_width',length);multiply(p,'distance',length);multiply(p,'repair_depth',length);multiply(p,'corner_shell_thickness',length);multiply(p,'corner_shell_radius',length);
      // 0.99.37 (UI-001): girth attenuation radius; heat input J/mm ↔ kJ/in (9D.5/9D.6) and travel speed mm/s ↔ in/min. Arc current and voltage keep their units.
      multiply(p,'mean_radius',length);multiply(p,'heat_input_rate',si?UNIT.heatInput:1/UNIT.heatInput);multiply(p,'travel_speed',si?UNIT.travelSpeed:1/UNIT.travelSpeed);
    }
    if(p.mode==='weld_9_5') {
      multiply(p,'weld_width',length);multiply(p,'distance',length);multiply(p,'weld_yield_strength',stress);
    }
  }
  return result;
}

// 0.99.39 (UI-017): the published examples with a property-method preset; no other assessment offers the action.
export const PROPERTY_PRESET_IDS = ['sample-9-5','demethanizer-cd1-1','demethanizer-cd2-1','demethanizer-ab1-1','demethanizer-ab2-1',
  'demethanizer-cd1-2','demethanizer-cd2-2','demethanizer-ab1-2','demethanizer-ab2-2'];

export function examplePropertyOptions(id, unitSystem) {
  const source={
    'sample-9-5':{temperature:51,page:'9-17'},
    'demethanizer-cd1-1':{temperature:-13.3,page:'17'},
    'demethanizer-cd2-1':{temperature:-13.3,page:'39'},
    'demethanizer-ab1-1':{temperature:-12.82,page:'63'},
    'demethanizer-ab2-1':{temperature:-12.82,page:'83'},
    'demethanizer-cd1-2':{temperature:-13.3,page:'28'},
    'demethanizer-cd2-2':{temperature:-13.3,page:'50'},
    'demethanizer-ab1-2':{temperature:-12.82,page:'73'},
    'demethanizer-ab2-2':{temperature:-12.82,page:'92'},
  }[id];
  if(!source)throw new Error('No property-method preset is available for this example.');
  const sample=id==='sample-9-5';
  const material={mode:'indexed_curve',curve:sample?'KIC':'KIR',reference_temperature:source.temperature,
    upper_shelf_toughness:null,
    reference_source:sample?'PTB-14:2023, printed p. 9-17, Step 4; Tref = 51°F.':`Demethanizer report, printed p. ${source.page}, Step 4; supplied Table 9.2 Tref.`,
    applicability_note:'Source-example reproduction. Material eligibility, reference temperature and upper-shelf limit require confirmation for a changed component.'};
  const profiles={residual:sample?{mode:'weld_9_5',weld_yield_strength:38000,weld_width:1,distance:1.5,
    source:'PTB-14:2023, printed pp. 9-16–9-17, Example 9.5 residual stress.',
    applicability_note:'Source case: no PWHT, full-penetration longitudinal weld, parallel flaw, w = 1 in and distance = 1.5 in. Confirm for the assessed component.'}:{mode:'uniform'},secondary:{mode:'none'}};
  if(unitSystem==='SI') {
    material.reference_temperature=(material.reference_temperature-32)*5/9;
    if(sample) {profiles.residual.weld_yield_strength*=pressureFactor;profiles.residual.weld_width*=25.4;profiles.residual.distance*=25.4;}
  }
  return {material,profiles};
}

// ---------------------------------------------------------------- display formatting (P1-1, owner decision 2026-10-17)
// Display-only: state, payloads, saved records and exports keep full precision.
export function formatSignificant(value, digits = 4) {
  if (value == null) return '—';
  const n = Number(value);
  if (!Number.isFinite(n)) return '—';
  if (n !== 0 && (Math.abs(n) >= 1e7 || Math.abs(n) < 1e-4)) {
    return n.toExponential(digits - 1).replace(/\.?0+e/, 'e');
  }
  return n.toLocaleString('en-US', {maximumSignificantDigits: digits});
}

// Exact decimal-point shift (value × 10^places) for the US K editors: psi√in is stored and sent,
// ksi√in is displayed and typed. String-based so a typed decimal converts without binary float noise.
export function shiftDecimal(value, places) {
  if (value == null || value === '') return value;
  const s = String(value);
  if (!/^-?\d+(\.\d+)?$/.test(s)) return Number(value)*10**places;
  const negative = s.startsWith('-');
  const [whole, fraction = ''] = s.replace('-', '').split('.');
  let all = whole + fraction;
  let point = whole.length + places;
  if (point <= 0) { all = '0'.repeat(1 - point) + all; point = 1; }
  if (point > all.length) all += '0'.repeat(point - all.length);
  const text = (negative ? '-' : '') + (all.slice(0, point).replace(/^0+(?=\d)/, '') || '0')
    + (point < all.length ? '.' + all.slice(point) : '');
  return Number(text.replace(/(\.\d*?)0+$/, '$1').replace(/\.$/, ''));
}

// 0.99.41 (R-58, EDR-H82): a load-case σ0…σ4 polynomial as typed. Blank inherits the base case; anything else must be exactly five finite
// comma-separated numbers — otherwise the error says why and the text is kept, never turned into "inherit".
export function parseCasePolynomial(text) {
  const raw = String(text ?? '').trim();
  if (raw === '') return {value: null, error: null};
  const tokens = raw.split(',').map(t => t.trim());
  if (tokens.length !== 5) return {value: null, error: `Enter five comma-separated coefficients σ0, σ1, σ2, σ3, σ4 (${tokens.length} entered), or leave it blank to use the base case.`};
  const gap = tokens.findIndex(t => t === '');
  if (gap >= 0) return {value: null, error: `σ${gap} is empty: enter all five coefficients (0 for a term that is absent).`};
  const bad = tokens.find(t => !Number.isFinite(Number(t)));
  if (bad !== undefined) return {value: null, error: `"${bad}" is not a finite number.`};
  return {value: tokens.map(Number), error: null};
}

// 0.99.41 (R-56, EDR-H82): the constants of a printed 9F.5 law (AnnexGrowthLaw) in the request's units — K in ksi√in or MPa√m, rate in
// in/cycle or mm/cycle. In every offered law the factors other than C·ΔK^n are dimensionless (9F.137–9F.155: R_E, (1 − R)^m, (1 − ΔK_th/ΔK)^p,
// (1 − K_max/K_IC)^q, the Collipriest exponential), so each C_i carries length/cycle·K^−n_i and converts with its own exponent; thresholds,
// transitions and K_IC are stress intensities. The pipeline (SI only) and B31.12 laws use their printed constants; nothing else is converted.
export const GROWTH_LAW_DIMENSIONS = {rates: [['c','n'],['c1','n1'],['c2','n2'],['c3','n3']], intensities: ['threshold','transition_1','transition_2','k_ic']};
export function convertGrowthLaw(annex, from, target) {
  const result = structuredClone(annex || {});
  if (from === target || !annex) return result;
  const si = target === 'SI', kf = UNIT.toughnessKsi;
  const ok = v => v != null && v !== '' && Number.isFinite(Number(v));
  for (const [c, n] of GROWTH_LAW_DIMENSIONS.rates)
    if (ok(result[c]) && ok(result[n])) result[c] = si ? Number(result[c])*UNIT.length/kf**Number(result[n]) : Number(result[c])*kf**Number(result[n])/UNIT.length;
  for (const k of GROWTH_LAW_DIMENSIONS.intensities) if (ok(result[k])) result[k] = si ? Number(result[k])*kf : Number(result[k])/kf;
  return result;
}

// 0.99.37 (UI-001, EDR-H76): the request blocks outside inputs/material/profiles that carry physical quantities. Each block converts once, nulls
// and blank strings stay as they are, and text the user typed into a list field converts number by number. Leak rates keep the user's own unit.
export function convertAssessmentExtras(blocks, from, target) {
  const result = structuredClone(blocks);
  if (from === target) return result;
  const si = target === 'SI', f = d => si ? d : 1/d;
  const stress = f(UNIT.stress), length = f(UNIT.length);
  const temp = v => v == null || v === '' ? v : si ? (Number(v)-32)*5/9 : Number(v)*9/5+32;
  const scale = (v, k) => v == null || v === '' || !Number.isFinite(Number(v)) ? v : Number(v)*k;
  const scaleList = (v, k) => v == null || v === '' ? v : Array.isArray(v) ? v.map(x => scale(x, k))
    : String(v).split(',').map(x => x.trim() === '' ? x : String(scale(x.trim(), k))).join(', ');
  const {fad, materialReference, loadCases, tearing, lbbOptions, primaryProfile, profileBuilder} = result;
  if (fad) fad.tensile_strength = scale(fad.tensile_strength, stress);
  if (materialReference && materialReference.unit_system !== target) {
    for (const k of ['yield_strength','tensile_strength','modulus']) materialReference[k] = scale(materialReference[k], stress);
    materialReference.temperature = temp(materialReference.temperature);materialReference.unit_system = target;
  }
  for (const c of loadCases?.cases || []) {
    c.pressure = scale(c.pressure, stress);c.residual_stress = scale(c.residual_stress, stress);c.temperature = temp(c.temperature);
    c.primary_stress = scaleList(c.primary_stress, stress);c.secondary_coefficients = scaleList(c.secondary_coefficients, stress);
  }
  if (tearing) {
    tearing.modulus = scale(tearing.modulus, stress);tearing.max_extension = scale(tearing.max_extension, length);
    tearing.jr_initiation = scale(tearing.jr_initiation, f(UNIT.jIntegral));
    const n = Number(tearing.jr_n);
    if (tearing.jr_c != null && tearing.jr_c !== '' && Number.isFinite(n)) tearing.jr_c = scale(tearing.jr_c, f(UNIT.jIntegral)/length**n);   // J/length^n
    if (Array.isArray(tearing.increments)) tearing.increments = tearing.increments.map(x => scale(x, length));
  }
  if (lbbOptions) {lbbOptions.modulus = scale(lbbOptions.modulus, stress);lbbOptions.detectable_area = scale(lbbOptions.detectable_area, f(UNIT.area));}
  if (primaryProfile?.points) primaryProfile.points = primaryProfile.points.map(([x, v]) => [x, scale(v, stress)]);
  // 0.99.75 (Codex R-89): the recorded membrane-and-bending basis and the builder's staged entries convert with everything else; a result
  // fitted in the old units is dropped so it cannot be applied, and the x column converts only when it is a distance (x/t is a ratio).
  if (primaryProfile) for (const k of ['membrane_stress','bending_stress']) if (k in primaryProfile) primaryProfile[k] = scale(primaryProfile[k], stress);
  if (profileBuilder) {
    for (const k of ['membrane_stress','bending_stress']) if (k in profileBuilder) profileBuilder[k] = scale(profileBuilder[k], stress);
    if (profileBuilder.text) profileBuilder.text = String(profileBuilder.text).split('\n').map(line => {
      const t = line.trim(); if (!t || /^[#a-z]/i.test(t)) return line;
      const parts = t.split(/[\s,;\t]+/).filter(Boolean); if (parts.length < 2 || !Number.isFinite(Number(parts[0])) || !Number.isFinite(Number(parts[1]))) return line;
      const x = profileBuilder.x_basis === 'distance' ? scale(parts[0], length) : Number(parts[0]);
      return `${x} ${scale(parts[1], stress)}`;
    }).join('\n');
    profileBuilder.result = null; profileBuilder.basisPoints = null; profileBuilder.error = null;
  }
  return result;
}


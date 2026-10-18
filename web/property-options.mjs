// Quantities use the assessment's unit system; dimensionless lookup bindings do not change.
export const pressureFactor = 0.006894757293168361;
export const sifFactor = pressureFactor * Math.sqrt(0.0254);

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
  if(m.mode==='indexed_curve') {m.reference_temperature=temp(m.reference_temperature);multiply(m,'upper_shelf_toughness',toughness);}
  if(m.mode==='master_curve') {
    // Temperatures and stresses convert; Charpy energies (J ↔ ft-lb) and test toughness/J/CTOD use their own units.
    for(const k of ['reference_temperature','cv_temperature','t_reference','test_temperature'])m[k]=temp(m[k]);
    if(m.tanh_c!=null)m.tanh_c*=si?5/9:9/5;
    multiply(m,'upper_shelf_toughness',toughness);
    for(const k of ['specified_yield','test_modulus','test_yield','test_tensile'])multiply(m,k,stress);
    for(const k of ['cv','cv_lower_shelf','cv_upper_shelf'])multiply(m,k,si?1.3558179483314004:1/1.3558179483314004);
    multiply(m,'test_toughness',si?sifFactor*1000:1/(sifFactor*1000));multiply(m,'test_j',si?0.17512683524647636:1/0.17512683524647636);
    for(const k of ['test_ctod','test_thickness'])multiply(m,k,length);
  }
  for(const p of Object.values(result.profiles)) {
    if(p.mode==='polynomial') p.coefficients=p.coefficients.map(x=>x == null ? x : x*stress);
    if(p.mode==='annex_9d') {
      multiply(p,'yield_strength',stress);multiply(p,'weld_width',length);multiply(p,'distance',length);multiply(p,'repair_depth',length);multiply(p,'corner_shell_thickness',length);multiply(p,'corner_shell_radius',length);
    }
    if(p.mode==='weld_9_5') {
      multiply(p,'weld_width',length);multiply(p,'distance',length);multiply(p,'weld_yield_strength',stress);
    }
  }
  return result;
}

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

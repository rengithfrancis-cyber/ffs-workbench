// Display-only views of recorded study results. No FAD formula, table lookup,
// engineering acceptance decision or interpolation is performed here.
import {pressureFactor} from './property-options.mjs';

export const plotAxes = {case: 'Case order', pressure: 'Assessment pressure', temperature: 'Assessment temperature', depth: 'Crack depth, a'};
const finite = value => typeof value === 'number' && Number.isFinite(value);
const valueOrNull = value => finite(value) ? value : null;
const esc = value => String(value).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const words = value => String(value).replaceAll('_', ' ');
export const exactPlotValue = value => value === null ? 'Not available' : String(value);
const axisUnit = (axis, system) => axis === 'case' ? '' : axis === 'pressure' ? (system === 'SI' ? 'MPa' : 'psi')
  : axis === 'depth' ? (system === 'SI' ? 'mm' : 'in') : (system === 'SI' ? '°C' : '°F');

export function plotInput(value, axis, from, to) {
  if (!finite(value) || !['US', 'SI'].includes(from) || !['US', 'SI'].includes(to)) return null;
  if (from === to) return value;
  const si = to === 'SI';
  if (axis === 'pressure') return valueOrNull(si ? value * pressureFactor : value / pressureFactor);
  if (axis === 'depth') return valueOrNull(si ? value * 25.4 : value / 25.4);
  if (axis === 'temperature') return valueOrNull(si ? (value - 32) * (5 / 9) : value * (9 / 5) + 32);
  return null;
}

export function studyPlotModel(preview, {axis = 'case', unitSystem = 'US', caseId = null} = {}) {
  if (!Object.hasOwn(plotAxes, axis) || !['US', 'SI'].includes(unitSystem)) throw new Error('Choose a supported plot axis and display unit system.');
  const requests = preview.request.cases, results = preview.cases;
  const byId = new Map(results.map(c => [c.id, c]));
  if (!requests.length || byId.size !== results.length || new Set(requests.map(c => c.id)).size !== requests.length
      || requests.length !== results.length || requests.some(c => !byId.has(c.id)))
    throw new Error('Study plot unavailable: recorded case inputs and results do not match.');
  const unit = axisUnit(axis, unitSystem);
  const rows = requests.map((request, index) => {
    const entry = byId.get(request.id), result = entry.result, inputs = request.calculation.inputs;
    if (entry.label !== request.label || !['calculated', 'incomplete', 'blocked'].includes(entry.status)
        || (entry.status === 'blocked') !== (result === null))
      throw new Error('Study plot unavailable: recorded case identity or status is inconsistent.');
    const fad = result?.fad, tips = fad?.points || [];
    const point = position => {
      const found = tips.filter(p => p.position === position);
      if (found.length > 1) throw new Error('Study plot unavailable: duplicate crack-tip results.');
      return found[0];
    };
    const base = point('base'), edge = point('edge');
    const x = axis === 'case' ? index + 1 : plotInput(inputs[axis], axis, inputs.unit_system, unitSystem);
    const notes = [];
    if (entry.error?.message) notes.push(entry.error.message);
    if (result && !fad) notes.push('FAD evaluation was not requested; Kr and cut-off values are unavailable.');
    for (const [position, tip] of [['base', base], ['edge', edge]])
      if (tip?.missing) notes.push(`${position}: ${tip.missing}`);
    if (x === null) notes.push('This case has no finite coordinate in the selected display units and is not plotted.');
    return {ordinal: index + 1, id: request.id, label: request.label, status: entry.status,
      originalUnitSystem: inputs.unit_system, originalUnit: axisUnit(axis, inputs.unit_system), originalX: axis === 'case' ? index + 1 : valueOrNull(inputs[axis]), x,
      lr: valueOrNull(result?.lr), lrMax: valueOrNull(fad?.lr_max),
      baseKr: valueOrNull(base?.kr), edgeKr: valueOrNull(edge?.kr), krLimit: valueOrNull(fad?.kr_limit),
      envelope: fad?.status || 'not_available', notes};
  });
  return {axis, unitSystem, unit, xLabel: plotAxes[axis] + (unit ? ` (${unit})` : ''), rows,
    selectedId: rows.some(r => r.id === caseId) ? caseId : rows[0].id,
    counts: Object.fromEntries(['lr', 'baseKr', 'edgeKr'].map(key => [key, rows.filter(r => r.x !== null && r[key] !== null).length]))};
}

// Normalize before subtraction so distant finite values cannot overflow the
// screen-coordinate calculation. Equal x-values stay coincident, never jittered.
export function plotScale(values, includeZero = false) {
  const all = values.filter(finite);
  if (includeZero || !all.length) all.push(0);
  const magnitude = Math.max(1, ...all.map(Math.abs));
  let lo = Math.min(...all) / magnitude, hi = Math.max(...all) / magnitude;
  if (lo === hi) { if(lo===0){lo=-.5;hi=.5;}else if(lo>0)lo=0;else hi=0; }
  const span = hi - lo;
  const lower = lo - span * .06, upper = hi + span * .06;
  const rawStep = (span / 4) * magnitude;
  const power = 10 ** Math.floor(Math.log10(rawStep));
  const step = [1, 2, 2.5, 5, 10].map(v => v * power).find(v => Number.isFinite(v) && v > 0 && v >= rawStep);
  const ticks = [];
  if (step) {
    const first = Math.ceil((lo * magnitude) / step), last = Math.floor((hi * magnitude) / step);
    for (let i = first; i <= last && ticks.length < 20; i++) {
      const value = i * step;
      if (finite(value)) ticks.push({value, fraction: (value / magnitude - lower) / (upper - lower)});
    }
  }
  return {fraction: value => (value / magnitude - lower) / (upper - lower),
    ticks: ticks.length ? ticks : Array.from({length: 5}, (_, index) => {
      const normalized = lo + span * index / 4;
      const value = normalized * magnitude;
      return {value: finite(value) ? value : (normalized < 0 ? -Number.MAX_VALUE : Number.MAX_VALUE),
        fraction: (normalized - lower) / (upper - lower)};
    })};
}

const tickLabel = n => n === 0 ? '0' : Math.abs(n) >= 1e5 || Math.abs(n) < .001 ? n.toExponential(2) : Number(n.toPrecision(5)).toString();
const markerText = (row, key, name) => `Case ${row.ordinal}: ${row.label} (${row.id}); ${name} ${row[key]}; ${words(row.status)}; envelope ${words(row.envelope)}`;

export function studyPlotSvg(model, kind) {
  if (!['lr', 'kr'].includes(kind)) throw new Error('Unknown study plot.');
  const series = kind === 'lr' ? [{key: 'lr', name: 'Lr', color: '#0a66ff', shape: 'circle'}, {key: 'lrMax', name: 'Recorded Lr cut-off', color: '#8e8e93', shape: 'bar'}]
    : [{key: 'baseKr', name: 'Base Kr', color: '#0a66ff', shape: 'circle'}, {key: 'edgeKr', name: 'Edge Kr', color: '#2fa84f', shape: 'triangle'}, {key: 'krLimit', name: 'Recorded Kr boundary at this case’s Lr', color: '#8e8e93', shape: 'bar'}];
  const xs = plotScale(model.rows.map(r => r.x)), ys = plotScale(model.rows.filter(r => r.x !== null).flatMap(r => series.map(s => r[s.key])), true);
  const x = value => 110 + xs.fraction(value) * 570, y = value => 300 - ys.fraction(value) * 260;
  const title = kind === 'lr' ? 'Load ratio by supplied case' : 'Crack-tip ratios by supplied case';
  const xTicks = model.axis === 'case' ? model.rows.map(r => ({value:r.ordinal, fraction:xs.fraction(r.ordinal)})) : xs.ticks;
  const grid = ys.ticks.map(t => `<line x1="110" x2="680" y1="${300-t.fraction*260}" y2="${300-t.fraction*260}" stroke="#e5e5ea"/><text x="102" y="${304-t.fraction*260}" text-anchor="end">${esc(tickLabel(t.value))}</text>`).join('')
    + xTicks.map(t => `<text x="${110+t.fraction*570}" y="325" text-anchor="middle">${esc(tickLabel(t.value))}</text>`).join('');
  // Draw selected case last to keep it visible at repeated coordinates. Order,
  // exact values and data records remain unchanged.
  const ordered = [...model.rows.filter(r => r.id !== model.selectedId), ...model.rows.filter(r => r.id === model.selectedId)];
  const markers = ordered.flatMap(row => series.flatMap(s => {
    if (row.x === null || row[s.key] === null) return [];
    const cx = x(row.x), cy = y(row[s.key]), selected = row.id === model.selectedId;
    const label = markerText(row, s.key, s.name) + `; ${model.xLabel} ${row.x}`;
    const shape = s.shape === 'bar' ? `<path d="M${cx-7},${cy}h14" stroke="${s.color}" stroke-width="3"/>`
      : s.shape === 'triangle' ? `<path d="M${cx},${cy-6}l6,11h-12Z" fill="${s.color}" stroke="white"/>`
      : `<circle cx="${cx}" cy="${cy}" r="5" fill="${s.color}" stroke="white"/>`;
    return [`<g role="button" tabindex="0" data-plot-case="${esc(row.id)}" data-plot-series="${s.key}" data-plot-value="${row[s.key]}" data-plot-x="${row.x}" aria-label="${esc(label)}" aria-pressed="${selected}"><title>${esc(label)}</title>${selected?`<circle cx="${cx}" cy="${cy}" r="10" fill="none" stroke="#1d1d1f" stroke-width="1.5"/>`:''}${shape}</g>`];
  })).join('');
  return `<svg viewBox="0 0 720 370" role="group" aria-label="${esc(title)}" class="study-plot-svg"><title>${esc(title)}</title><desc>Unconnected recorded points. Select a point or use Inspect case for exact values and missing-data explanations. Coincident points can overlap.</desc><g fill="#6e6e73" font-size="12" font-family="sans-serif">${grid}<text x="375" y="355" text-anchor="middle">${esc(model.xLabel)}</text><text x="18" y="170" transform="rotate(-90 18 170)" text-anchor="middle">${kind==='lr'?'Load ratio, Lr':'Toughness ratio, Kr'}</text></g>${markers}</svg>`;
}

export function studyPlotDetail(model) {
  const row = model.rows.find(r => r.id === model.selectedId);
  const pairs = [['Case', `${row.ordinal}. ${row.label} (${row.id})`], ['Recorded status', words(row.status)], ['Numerical envelope', words(row.envelope)],
    [model.xLabel, exactPlotValue(row.x)], ['Original input', `${exactPlotValue(row.originalX)} ${row.originalUnit||'(case order)'}`],
    ['Lr', exactPlotValue(row.lr)], ['Recorded Lr cut-off', exactPlotValue(row.lrMax)], ['Base Kr', exactPlotValue(row.baseKr)],
    ['Edge Kr', exactPlotValue(row.edgeKr)], ['Recorded Kr boundary', exactPlotValue(row.krLimit)]];
  return `<div class="study-plot-detail" data-plot-detail="${esc(row.id)}"><h3>Selected case · exact recorded result values</h3><dl>${pairs.map(([label,value])=>`<div><dt>${esc(label)}</dt><dd>${esc(value)}</dd></div>`).join('')}</dl>${row.notes.length?`<ul>${row.notes.map(note=>`<li>${esc(note)}</li>`).join('')}</ul>`:''}<p>Plot axis values may be converted for display. Exact original inputs and all case results remain in the table and JSON export. FFS acceptance is not evaluated.</p></div>`;
}

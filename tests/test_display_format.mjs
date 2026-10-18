// Display formatting policy (P1-1, owner decision 2026-10-17): four significant figures for
// summary displays, exact decimal shifts for the US ksi√in K editors. Display only — these
// helpers never touch state, payloads or records.
import test from 'node:test';
import assert from 'node:assert/strict';
import {formatSignificant, shiftDecimal} from '../web/property-options.mjs';

test('formatSignificant gives four significant figures, trimming spurious precision', () => {
  assert.equal(formatSignificant(16500), '16,500');
  assert.equal(formatSignificant(53523.136816), '53,520');
  assert.equal(formatSignificant(0.10290371391333274), '0.1029');
  assert.equal(formatSignificant(1.029), '1.029');
  assert.equal(formatSignificant(0), '0');
  assert.equal(formatSignificant(null), '—');
  assert.equal(formatSignificant(NaN), '—');
  assert.equal(formatSignificant(Infinity), '—');
  // Scientific notation when the plain form would mislead or sprawl.
  assert.equal(formatSignificant(123456789), '1.235e+8');
  assert.equal(formatSignificant(0.00001234), '1.234e-5');
});

test('near-envelope values can round to the boundary: the display never carries the verdict', () => {
  // Kr = 0.99996 displays as "1" at four significant figures while within_envelope is still true,
  // and 1.00004 also displays as "1" while outside. The UI's envelope verdicts (chips, ✗ markers)
  // come from the calculated booleans, never from comparing displayed strings.
  assert.equal(formatSignificant(0.99996), '1');
  assert.equal(formatSignificant(1.00004), '1');
  assert.notEqual(0.99996 > 1, 1.00004 > 1);
});

test('shiftDecimal is an exact decimal-point move in both directions', () => {
  assert.equal(shiftDecimal(80000, -3), 80);
  assert.equal(shiftDecimal(80, 3), 80000);
  assert.equal(shiftDecimal(53523.136816, -3), 53.523136816);
  assert.equal(shiftDecimal(53.523136816, 3), 53523.136816);
  // Round trip is identity for every editor-typed decimal.
  for (const v of [1, 0.5, 150000, 99999.999999, 0.000123, 123.456789012345]) {
    assert.equal(shiftDecimal(shiftDecimal(v, -3), 3), v);
    assert.equal(shiftDecimal(shiftDecimal(v, 3), -3), v);
  }
  assert.equal(shiftDecimal(-1.25, 3), -1250);
  assert.equal(shiftDecimal(0.5, 3), 500);
  assert.equal(shiftDecimal(null, 3), null);
  assert.equal(shiftDecimal('', 3), '');
  // Exponent-form numbers fall back to float math rather than failing.
  assert.equal(shiftDecimal(1e21, 3), 1e24);
});

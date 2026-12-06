// 3.2: text colour decision (docs/renderer.md). Run from frontend/: npm run test:unit
import {test} from 'node:test';
import assert from 'node:assert/strict';
import {TEXT_ON_DARK, TEXT_ON_LIGHT, contrast, textColor} from '../src/lib/theme.ts';

test('defaults: dark mode #F2F2F2, light mode #1D2923, both well above WCAG AA (4.5)', () => {
  assert.equal(textColor('#111111', true), TEXT_ON_DARK);
  assert.equal(textColor('#F6F6F2', false), TEXT_ON_LIGHT);
  assert.ok(contrast(TEXT_ON_DARK, '#111111') > 15);
  assert.ok(contrast(TEXT_ON_LIGHT, '#F6F6F2') > 12);
});

test('a light background in dark mode keeps readable dark text', () => {
  assert.equal(textColor('#F6F6F2', true), TEXT_ON_LIGHT);
  assert.equal(textColor('#1A1A2E', false), TEXT_ON_DARK);
});

test('contrast ratio matches WCAG reference values', () => {
  assert.equal(Math.round(contrast('#000000', '#FFFFFF')), 21);
  assert.equal(contrast('#416A51', '#416A51'), 1);
});

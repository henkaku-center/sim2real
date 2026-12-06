import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import test from 'node:test';
import {experiment} from '../web/public/cup/flow.mjs';

const design = JSON.parse(readFileSync(new URL('../web/public/cup/cup.json', import.meta.url)));
function hold(degrees, primed, dt = .002) {
  const simulation = experiment(design, 200, primed);
  let result;
  for (let i = 0; i < Math.round(4 / dt); i++) {
    result = simulation.step(degrees, dt);
    assert.ok(Math.abs(result.bulk + result.tube + result.lost - 200) < 1e-7);
  }
  return result;
}
test('sideways dry fold stops the column; filled tube discharges', () => {
  const dry = hold(90, false);
  assert.equal(dry.lost, 0);
  assert.ok(dry.front > 0 && dry.front < dry.length);
  const full = hold(90, true);
  assert.ok(full.lost > 25 && full.lost < 27);
  assert.ok(Math.abs(full.lost - hold(90, true, .001).lost) < .05);
});
test('upright equilibrates without discharge from either initial condition', () => {
  for (const primed of [false, true]) {
    const result = hold(0, primed);
    assert.equal(result.lost, 0);
    assert.ok(Math.abs(result.level - 62) < 1);
  }
});

import test from 'node:test';
import assert from 'node:assert/strict';
import {compare, display, summary, highlights} from '../web/model.mjs';
const stations = {a:{months:{'2025-01':[0,'-',12,187], '2025-02':[1,'x',11,157]}}, b:{months:{'2025-01':[2,3,4,180]}}};
test('numeric zero stays a measurement; censoring, equipment gaps and absences stay distinct', () => {
  assert.deepEqual([0,'-','x',null].map(display), ['0','Below detection','Uncollected','No published value']);
  const rows = compare(stations,'a','b',2025,0);
  assert.equal(rows[0].difference,-2);
  assert.equal(rows[1].difference,null);
  assert.match(summary(rows,'A','B',2025),/difference was 2 nGy/);
  assert.match(summary(compare(stations,'a','b',2025,1),'A','B',2025),/No month/);
});

test('largest absolute gap uses numeric pairs only and picks the latest tie', () => {
  const pairs = [
    {left: 99, right: 'x', difference: null},
    {left: 0, right: 9, difference: -9},
    {left: 13, right: 4, difference: 9},
    {left: 5, right: 4, difference: 1},
    {left: 14, right: '-', difference: null},
  ];
  assert.equal(highlights(pairs.slice(0,2)).widest, pairs[1]);
  assert.equal(highlights(pairs).widest, pairs[2]);
  assert.equal(highlights(pairs).latest, pairs[3]);
  assert.equal(highlights(pairs).fallback, pairs[3]);
});

test('without a pair start at the latest source status, or January if the year is empty', () => {
  const rows = compare(stations,'a','b',2025,1);
  assert.equal(highlights(rows).latest, undefined);
  assert.equal(highlights(rows).widest, undefined);
  assert.equal(highlights(rows).fallback,rows[1]);
  const absent = compare(stations,'a','b',1929,1);
  assert.equal(highlights(absent).fallback,absent[0]);
});

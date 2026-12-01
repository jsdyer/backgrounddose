import test from 'node:test';
import assert from 'node:assert/strict';
import {compare, display, summary} from '../web/model.mjs';
const stations = {a:{months:{'2025-01':[0,'-',12,187], '2025-02':[1,'x',11,157]}}, b:{months:{'2025-01':[2,3,4,180]}}};
test('numeric zero stays a measurement; censoring, equipment gaps and absences stay distinct', () => {
  assert.deepEqual([0,'-','x',null].map(display), ['0','Below detection','Uncollected','No published value']);
  const rows = compare(stations,'a','b',2025,0);
  assert.equal(rows[0].difference,-2);
  assert.equal(rows[1].difference,null);
  assert.match(summary(rows,'A','B',2025),/difference was 2 nGy/);
  assert.match(summary(compare(stations,'a','b',2025,1),'A','B',2025),/No month/);
});

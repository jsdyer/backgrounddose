import {compare, display, label, measures, summary} from './model.mjs';
const form = document.querySelector('#compare');
const controls = Object.fromEntries(['a','b','year','measure'].map(key => [key, form.elements.namedItem(key)]));
const status = document.querySelector('#summary');
const table = document.querySelector('#table');
const routes = new URL('data/catalogue.json', import.meta.url);
const cell = (tag, text) => {const element = document.createElement(tag); element.textContent = text; return element;};

async function start() {
  const response = await fetch(routes);
  if (!response.ok) throw Error('Station file unavailable');
  const {stations} = await response.json();
  const query = new URLSearchParams(location.search);
  for (const [name, control] of Object.entries(controls)) {
    const value = query.get(name);
    if ([...control.options].some(option => option.value === value)) control.value = value;
  }
  function render() {
    const {a, b, year, measure} = Object.fromEntries(new FormData(form));
    const rows = compare(stations, a, b, year, Number(measure));
    status.textContent = summary(rows, stations[a].name, stations[b].name, year);
    document.querySelector('#period').textContent = measures[measure] + ' in ' + year + ' (nGy per month)';
    table.tHead.rows[0].cells[1].textContent = label(stations[a]);
    table.tHead.rows[0].cells[2].textContent = label(stations[b]);
    const max = Math.max(1, ...rows.flatMap(row => [row.left,row.right]).filter(v => typeof v === 'number'));
    const body = document.createElement('tbody');
    for (const row of rows) {
      const tr = body.insertRow();
      const heading = cell('th', row.month); heading.scope = 'row'; tr.append(heading);
      for (const [key, value] of [['a', row.left], ['b', row.right]]) {
        const td = cell('td', display(value)); td.className = 'pair-' + key;
        if (typeof value === 'number') {
          const bar = document.createElement('span'); bar.className = 'bar'; bar.style.width = (100 * value / max) + '%'; td.append(bar);
        }
        tr.append(td);
      }
    }
    table.tBodies[0].replaceWith(body);
  }
  form.addEventListener('submit', event => {
    event.preventDefault();
    const url = new URL(location.href); url.search = new URLSearchParams(new FormData(form)).toString();
    history.replaceState(null, '', url); render();
  });
  render(); form.querySelector('button').disabled = false;
}
start().catch(() => {document.querySelector('#load-status').textContent = 'The interactive data file could not be loaded. The saved comparison remains available below.';});

import {compare, display, label, measures, summary, highlights} from './model.mjs?v=station1';
const form = document.querySelector('#compare');
const controls = Object.fromEntries(['a','b','year','measure'].map(key => [key, form.elements.namedItem(key)]));
const status = document.querySelector('#summary');
const table = document.querySelector('#table');
const routes = new URL('data/catalogue.json', import.meta.url);
const cell = (tag, text) => {const element = document.createElement(tag); element.textContent = text; return element;};

async function start() {
  const response = await fetch(routes);
  if (!response.ok) throw Error('Station file unavailable');
  const {stations, sources} = await response.json();
  const query = new URLSearchParams(location.search);
  for (const [name, control] of Object.entries(controls)) {
    const value = query.get(name);
    if ([...control.options].some(option => option.value === value)) control.value = value;
  }
  function render(requestedMonth) {
    const {a, b, year, measure} = Object.fromEntries(new FormData(form));
    const rows = compare(stations, a, b, year, Number(measure));
    document.querySelector('#period').textContent = measures[measure] + ' in ' + year + ' (nGy per month)';
    table.tHead.rows[0].cells[1].textContent = label(stations[a]);
    table.tHead.rows[0].cells[2].textContent = label(stations[b]);
    const max = Math.max(1, ...rows.flatMap(row => [row.left,row.right]).filter(v => typeof v === 'number'));
    const body = document.createElement('tbody');
    for (const row of rows) {
      const tr = body.insertRow();
      tr.id = 'month-' + row.month;
      tr.tabIndex = -1;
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
    instrument(rows, stations[a], stations[b], year, measure, sources[year], max, requestedMonth);
  }
  function instrument(rows, a, b, year, measure, source, max, requestedMonth) {
    const {latest, widest, fallback} = highlights(rows);
    const get = id => document.getElementById(id);
    const months = get('months');
    const shared = new URLSearchParams({a: controls.a.value, b: controls.b.value, year, measure});
    const hasNumbers = rows.some(r => typeof r.left === 'number' || typeof r.right === 'number');
    get('scale').textContent = hasNumbers ? 'Scale 0–' + display(max) + ' nGy' : 'No numeric readings';
    get('site-a').textContent = label(a);
    get('site-b').textContent = label(b);
    get('csv').href = source.url;
    get('csv').textContent = year + ' CSV';
    get('csv').title = 'Health Canada source file. Find the system, station and month.';
    const format = val => display(val) + (typeof val === 'number' ? ' nGy' : '');
    form.onchange = () => {
      const changed = Object.entries(controls).some(([key, control]) => control.value !== shared.get(key));
      get('load-status').textContent = changed ? 'Press Compare readings to apply your changes.' : '';
    };
    get('load-status').textContent = '';
    function selectMonth(row, updateUrl = true) {
      const index = rows.indexOf(row);
      status.textContent = summary(rows, a.name, b.name, year, row);
      get('mode').textContent = measures[measure] + ' · ' + row.month + ' ' + year;
      get('reading-a').textContent = format(row.left);
      get('reading-b').textContent = format(row.right);
      get('difference').textContent = row.difference === null
        ? 'Two numeric readings are needed to compare this month.'
        : 'Absolute difference · ' + display(Math.abs(row.difference)) + ' nGy';
      for (const [i, button] of [...months.children].entries()) {
        button.setAttribute('aria-pressed', String(i === index));
        table.tBodies[0].rows[i].classList.toggle('selected', i === index);
      }
      get('detail').href = '#month-' + row.month;
      if (updateUrl) {
        const url = new URL(location.href);
        shared.set('month', index + 1);
        url.search = shared.toString();
        if (url.hash.startsWith('#month-')) url.hash = '';
        history.replaceState(null, '', url);
      }
    }
    for (const [id, row] of [['recent', latest], ['widest', widest]]) {
      get(id).disabled = !row;
      get(id).onclick = row ? () => selectMonth(row) : null;
    }
    months.replaceChildren();
    for (const row of rows) {
      const button = document.createElement('button');
      button.type = 'button';
      const title = [row.month, label(a) + ' ' + format(row.left), label(b) + ' ' + format(row.right)].join(' · ');
      button.setAttribute('aria-label', title);
      button.title = title;
      const stems = document.createElement('span');
      stems.setAttribute('aria-hidden', 'true');
      stems.className = 'stems';
      for (const value of [row.left, row.right]) {
        const bar = document.createElement('span');
        if (typeof value === 'number') {
          bar.style.height = 100 * value / max + '%';
          if (value === 0) bar.textContent = '0';
        } else bar.textContent = '·';
        stems.append(bar);
      }
      button.append(stems, row.month.slice(0, 3));
      button.addEventListener('click', () => selectMonth(row));
      months.append(button);
    }
    selectMonth(rows.find((row, i) => String(i + 1) === requestedMonth) || fallback, false);
    get('monitor').hidden = false;
  }
  form.addEventListener('submit', event => {
    event.preventDefault();
    const url = new URL(location.href); url.search = new URLSearchParams(new FormData(form)).toString();
    if (url.hash.startsWith('#month-')) url.hash = '';
    history.replaceState(null, '', url);
    render();
    const monitor = document.getElementById('monitor');
    if (monitor.getBoundingClientRect().bottom > innerHeight || monitor.getBoundingClientRect().top < 0) {
      monitor.focus({preventScroll:true});
      monitor.scrollIntoView({block:'start'});
    }
  });
  render(query.get('month')); form.querySelector('button').disabled = false;
}
start().catch(() => {document.querySelector('#load-status').textContent = 'The interactive data file could not be loaded. The saved comparison remains available below.';});

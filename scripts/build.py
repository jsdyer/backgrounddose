"""Build the offline station comparison, shareable results and sitemap."""
import calendar
from html import escape
import json
from pathlib import Path
import re
import shutil
import tempfile

from search_metadata import add_search_metadata

ROOT = Path(__file__).resolve().parents[1]
MEASURES = ['Argon-41', 'Xenon-133', 'Xenon-135', 'Total air KERMA']
SOURCE = 'https://open.canada.ca/data/en/dataset/f7d4c308-83e0-4e07-8f55-64a005c146cc'
LICENSE = 'https://open.canada.ca/en/open-government-licence-canada'


def e(value):
    return escape(str(value), quote=True)


def display(value):
    if isinstance(value, int):
        return f'{value:,}'
    return {'-': 'Below detection', 'x': 'Uncollected', None: 'No published value'}[value]


def compare(stations, example):
    a, b = (stations[example[k]] for k in ('a', 'b'))
    year = example['year']
    rows, matched = [], []
    for i in range(1, 13):
        key = f'{year}-{i:02d}'
        row = [s['months'].get(key, [None] * 4)[3] for s in (a, b)]
        rows.append((calendar.month_name[i], *row))
        if all(isinstance(v, int) for v in row):
            matched.append(rows[-1])
    text = f'No month in {year} has numeric readings for both stations.'
    if matched:
        month, left, right = matched[-1]
        text = (f"{len(matched)} paired months in {year}. In {month}, {a['name']} recorded {left:,} nGy "
                f"and {b['name']} recorded {right:,} nGy. The difference was {abs(left-right):,} nGy.")
    max_value = max([1] + [v for r in rows for v in r[1:] if isinstance(v, int)])
    body = []
    for month, left, right in rows:
        cells = []
        for column, val in [('a', left), ('b', right)]:
            bar = f'<span class="bar" style="width:{100*val/max_value:.2f}%"></span>' if isinstance(val, int) else ''
            cells.append(f'<td class="pair-{column}">{display(val)}{bar}</td>')
        body.append(f'<tr><th scope="row">{month}</th>{"".join(cells)}</tr>')
    headers = ''.join(f'<th scope="col">{e(s["name"])} ({e(s["system"])})</th>' for s in (a,b))
    return (f'<p id="summary" role="status">{e(text)}</p><h2 id="period">Total air KERMA in {year} (nGy per month)</h2>'
            f'<table id="table" aria-labelledby="period"><thead><tr><th scope="col">Month</th>{headers}</tr></thead>'
            f'<tbody>{"".join(body)}</tbody></table>')


def controls(stations, example, years):
    def select(key, title, options, selected):
        pieces = [f'<label for="{key}">{title}<select name="{key}" id="{key}">']
        for value, text in options:
            chosen = ' selected' if str(value) == str(selected) else ''
            pieces.append(f'<option value="{e(value)}"{chosen}>{e(text)}</option>')
        return ''.join(pieces) + '</select></label>'
    stations_ordered = sorted(stations.items(), key=lambda item: (item[1]['name'], item[1]['system']))
    items = [(k, f'{s["name"]} ({s["system"]})') for k, s in stations_ordered]
    fields = [select('a', 'First station', items, example['a']), select('b', 'Second station', items, example['b']),
              select('year', 'Observation year', [(i,i) for i in years], example['year']),
              select('measure', 'Measurement', list(enumerate(MEASURES)), 3)]
    return ('<section class="settings"><h2>Compare stations</h2><form id="compare" class="controls">' + ''.join(fields) +
            '<button type="submit" disabled>Compare readings</button></form><p id="load-status" role="status"></p>'
            '<small>Selections stay in this tab and in your shareable URL.</small><noscript>Read the saved comparison below, or choose a result from the directory.</noscript></section>')


def result_links(examples, prefix):
    return '<ul class="example-list">' + ''.join(
        f'<li><a href="{prefix}{e(x["slug"])}/">{e(x["title"])}</a></li>' for x in examples) + '</ul>'


def build(root=ROOT):
    def load(path):
        return json.loads((root / path).read_text())
    tool = load('tool.json')
    examples = load('web/config.json')['examples']
    data, status = load('web/data/catalogue.json'), load('web/data/status.json')
    stations = data['stations']
    if any(not re.fullmatch('[a-z0-9]+(?:-[a-z0-9]+)*', x['slug']) for x in examples):
        raise ValueError('Invalid result slug')
    if not examples or len({x['slug'] for x in examples}) != len(examples):
        raise ValueError('Provide at least one comparison, with unique slugs')
    if status['count'] != sum(len(s['months']) for s in stations.values()):
        raise ValueError('Observation count and catalogue differ')
    base = 'https://coolcode.ca' + tool['url']
    years = sorted(data['sources'], reverse=True)
    coverage = (f'This snapshot contains {status["count"]:,} published station-months from {status["first"]} through '
                f'{status["last"]}. Source files checked {status["checked_at"][:10]}.')
    template = (root / 'web/index.html').read_text()
    urls = []
    with tempfile.TemporaryDirectory() as tmp:
        stage = Path(tmp) / 'site'
        shutil.copytree(root / 'web', stage)
        def write(path, title, heading, description, body):
            urls.append(base + path)
            prefix = '../' * path.count('/') or './'
            values = {'ASSET_PREFIX':prefix, 'TITLE':e(heading), 'PAGE_TITLE':e(title), 'DESCRIPTION':e(description),
                      'TOOL_ID':tool['id'], 'SOURCE_URL':tool['source'], 'COVERAGE':e(coverage), 'BODY':body,
                      'SCRIPT':'<script type="module" src="./app.mjs?v=station1"></script><script type="module" src="./food.mjs"></script><link rel="stylesheet" href="./food.css">' if not path else '',
                      'COMMITMENTS':'<p data-coolcode-commitments><small>No CoolCode account · No ads · <a href="/about/#our-commitments">How CoolCode works</a></small></p>',
                      'VISIT_COUNTER':'<script defer src="/assets/tool-metrics.js" referrerpolicy="no-referrer"></script>',
                      'ISSUE_LINK':'<a href="https://coolcode.ca/report/?tool=backgrounddose" referrerpolicy="no-referrer">Report an issue</a>'}
            page = re.sub(r'{{([A-Z_]+)}}', lambda match: values[match[1]], template)
            record = dict(tool, url=tool['url'] + path, title=heading, description=description)
            if not path:
                dataset = {'@type':'Dataset','@id':base+'#sources','name':'Dose Data from the Fixed Point Surveillance Network',
                           'description':tool['description'], 'creator':{'@type':'Organization','name':'Health Canada'},
                           'license':LICENSE, 'isBasedOn':SOURCE, 'temporalCoverage':status['first']+'/'+status['last'],
                           'distribution':{'@type':'DataDownload','encodingFormat':'application/json','contentUrl':base+'data/catalogue.json'}}
                page = add_search_metadata(page, record, category='EducationalApplication', datasets=[dataset])
            else:
                page = page.replace('</head>', f'<link rel="canonical" href="{e(base+path)}"></head>')
            target = stage / path / 'index.html'
            target.parent.mkdir(exist_ok=True, parents=True)
            target.write_text(page)
        intro = tool['description']
        default = examples[0]
        links = result_links(examples, './results/')
        write('', 'Compare monthly background radiation at Canadian stations', tool['title'], intro,
              '<a class="study-jump" href="#food">Bananas or chips? ↓</a><div class="console">' + controls(stations, default, years) + '''
              <section id="monitor" hidden tabindex="-1" aria-labelledby="mode">
                <h2 id="mode"></h2>
                <div class="reading" aria-live="polite" aria-atomic="true">
                  <div class="pair-a"><span id="site-a"></span><strong id="reading-a"></strong></div>
                  <div class="pair-b"><span id="site-b"></span><strong id="reading-b"></strong></div>
                  <p id="difference"></p>
                </div>
                <div class="scale">Select a month <span id="scale"></span></div>
                <div id="months" role="group" aria-label="Monthly readings"></div>
                <div class="actions">
                  <button id="widest" type="button">Largest gap</button>
                  <button id="recent" type="button">Latest pair</button>
                  <a id="detail">Table row</a>
                  <a id="csv">Source CSV</a>
                </div>
              </section>
              </div><section>'''+compare(stations, default)+'</section>' + (root / 'scripts/food.html').read_text() + '<section><h2>Saved station comparisons</h2>'
              + links + '<a href="./results/">Station comparison directory</a></section>')
        write('results/', 'Canadian radiation station comparisons', 'Canadian radiation station comparisons',
              'Read monthly gamma radiation totals from paired Health Canada monitoring stations and trace each comparison to its source.',
              result_links(examples, './') + '<p><a href="../">Compare any two stations</a></p>')
        for x in examples:
            year = str(x['year'])
            if year not in years:
                raise ValueError('Example year absent from source files')
            url = f'../../?a={x["a"]}&amp;b={x["b"]}&amp;year={year}&amp;measure=3'
            write('results/'+x['slug']+'/', x['title'], x['title'], f'Compare {year} monthly total air KERMA recorded at these two Health Canada sites.',
                  '<section>'+compare(stations, x)+'</section><p><a href="'+url+'">Change stations, year or measurement</a> · '
                  f'<a href="{e(data["sources"][year]["url"])}">{year} source CSV</a> · <a href="../">All saved comparisons</a></p>')
        (stage / '.nojekyll').touch()
        sitemap = '<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + ''.join(f'<url><loc>{e(u)}</loc></url>' for u in urls) + '</urlset>\n'
        (stage / 'sitemap.xml').write_text(sitemap)
        output = root / 'dist'
        if output.exists():
            shutil.rmtree(output)
        shutil.copytree(stage, output)
    print(f'Built {len(urls)} canonical pages.')


if __name__ == '__main__':
    build()

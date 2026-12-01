"""Collect Health Canada's English monthly dose CSVs and retain captured editions."""
import calendar
import csv
from datetime import datetime, timezone
import hashlib
from io import StringIO
import json
import os
from pathlib import Path
import re
import tempfile
import unicodedata
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
BASE = 'https://open.canada.ca/data/api/action/package_show?id='
HEADERS = ['System', 'Station', 'Month', 'Ar41 (nGy/month)', 'Xe133 (nGy/month)',
           'Xe135 (nGy/month)', 'Air KERMA (nGy/month)']
MONTHS = list(calendar.month_abbr)
# Corrections for unambiguous spelling/punctuation variants within the same system.
ALIASES = {('Ottawa Valley', 'Petewawa'): 'Petawawa',
           ('Darlington', 'D3 Energy Drive E'): 'D3 Energy Drive',
           ('Darlington', 'D4 Crago Rd.'): 'D4 Crago Rd'}


def fetch(url):
    if urlsplit(url).scheme != 'https' or urlsplit(url).hostname != 'open.canada.ca':
        raise ValueError('Unexpected source URL')
    with urlopen(Request(url, headers={'User-Agent': 'CoolCode-BackgroundDose/1.0'}), timeout=60) as response:
        return response.read()


def value(cell):
    cell = cell.strip()
    if cell in ('-', 'x', ''):
        return cell or None
    if not re.fullmatch(r'\d+', cell):
        raise ValueError(f'Unexpected dose value {cell!r}')
    return int(cell)


def slug(label):
    plain = unicodedata.normalize('NFKD', label).encode('ascii', 'ignore').decode().lower()
    return re.sub(r'[^a-z0-9]+', '-', plain).strip('-')


def read_csv(content, year):
    rows = csv.reader(StringIO(content.decode('utf-8-sig')))
    header = next(rows)
    if header[:7] != HEADERS or any(header[7:]):
        raise ValueError(f'Unexpected columns for {year}')
    stations, observation_months = {}, set()
    for row in rows:
        if not any(row):
            continue
        if len(row) < 7 or any(c.strip() for c in row[7:]):
            raise ValueError('Unexpected CSV fields')
        system, name, month = (x.strip() for x in row[:3])
        if not system or not name or month not in MONTHS[1:]:
            raise ValueError(f'Unexpected station or month in {year}')
        name = ALIASES.get((system, name), name)
        key = slug(f'{system} {name}')
        station = stations.setdefault(key, {'name': name, 'system': system, 'months': {}})
        date = f'{year}-{MONTHS.index(month):02d}'
        values = [value(c) for c in row[3:7]]
        if (station['name'], station['system']) != (name, system) or (date in station['months'] and station['months'][date] != values):
            raise ValueError(f'Conflicting station-month {key} {date}')
        station['months'][date] = values
        observation_months.add(date)
    if not observation_months or not any(isinstance(v[3], int) for s in stations.values() for v in s['months'].values()):
        raise ValueError('Empty source edition')
    return stations


def combine(old, year, edition):
    previous = {(key, date) for key, row in old.items() for date in row['months'] if date.startswith(f'{year}-')}
    incoming = {(key, date) for key, row in edition.items() for date in row['months']}
    if not previous <= incoming:
        raise ValueError(f'Station-month coverage shrank in {year}; review the source before publishing')
    for key, row in edition.items():
        station = old.setdefault(key, {**row, 'months': {}})
        if (row['name'], row['system']) != (station['name'], station['system']):
            raise ValueError('Station identity collision')
        station['months'].update(row['months'])


def atomic(path, payload):
    with tempfile.NamedTemporaryFile('w', dir=path.parent, delete=False, encoding='utf-8') as temp:
        json.dump(payload, temp, ensure_ascii=False, separators=(',', ':'), sort_keys=True)
        temp.write('\n')
    os.replace(temp.name, path)


def main():
    config = json.loads((ROOT / 'web/config.json').read_text())
    package = json.loads(fetch(BASE + config['package']))['result']
    if package.get('license_id') != 'ca-ogl-lgo':
        raise ValueError('Review changed licence')
    output = ROOT / 'web/data'
    path = output / 'catalogue.json'
    data = json.loads(path.read_text()) if path.exists() else {'sources': {}, 'stations': {}}
    resources = {}
    for resource in package['resources']:
        if resource['format'].upper() != 'CSV' or 'en' not in resource['language']:
            continue
        match = re.fullmatch(r'(\d{4}) Dose Data from the Fixed Point Surveillance Network', resource['name'], re.I)
        if not match or match[1] in resources:
            raise ValueError('Unexpected or duplicate annual source')
        resources[match[1]] = resource['url']
    if not resources:
        raise ValueError('No matching source CSVs')
    for year, url in sorted(resources.items()):
        content = fetch(url)
        edition = read_csv(content, year)
        combine(data['stations'], year, edition)
        data['sources'][year] = {'url': url, 'sha256': hashlib.sha256(content).hexdigest()}
    dates = sorted({date for station in data['stations'].values() for date in station['months']})
    count = sum(len(s['months']) for s in data['stations'].values())
    status = {'checked_at': datetime.now(timezone.utc).isoformat(timespec='seconds'), 'first': dates[0],
              'last': dates[-1], 'count': count, 'stations': len(data['stations'])}
    atomic(path, data)
    atomic(output / 'status.json', status)
    print(f"{count:,} station-months from {status['stations']} station labels, {dates[0]} to {dates[-1]}")


if __name__ == '__main__':
    main()

import json
from pathlib import Path
import sys
import unittest
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from build import build
from refresh import HEADERS, combine, read_csv


class DoseTests(unittest.TestCase):
    def test_real_months_and_all_saved_pages(self):
        build()
        root = ROOT / 'dist'
        catalogue = json.loads((root/'data/catalogue.json').read_text())['stations']
        self.assertEqual(catalogue['halifax-west-st']['months']['2025-01'][3], 25863)
        self.assertEqual(catalogue['halifax-dartmouth']['months']['2025-01'][3], 21476)
        self.assertEqual(catalogue['halifax-dartmouth']['months']['2025-11'][3], 'x')
        pages = ElementTree.parse(root/'sitemap.xml').getroot()
        config = json.loads((root/'config.json').read_text())
        self.assertEqual(len(pages), len(config['examples']) + 2)
        for item in pages:
            url = item[0].text
            path = url.removeprefix('https://coolcode.ca/backgrounddose/')
            html = (root/path/'index.html').read_text()
            self.assertIn(f'rel="canonical" href="{url}"',html)
            self.assertNotIn('{{',html)
        saved = (root/'results/halifax-dartmouth-background-radiation/index.html').read_text()
        self.assertIn('25,863',saved)
        self.assertIn('Uncollected',saved)

    def test_deduplicate_and_reject_conflicting_observations(self):
        head = ','.join(HEADERS) + '\n'
        row = 'Regional,Example,Jan,0,-,x,123\n'
        result = read_csv((head+row+row).encode(),2026)
        self.assertEqual(result['regional-example']['months']['2026-01'],[0,'-','x',123])
        with self.assertRaisesRegex(ValueError, 'Conflicting'):
            read_csv((head+row+row.replace('123','124')).encode(),2026)
        with self.assertRaisesRegex(ValueError, 'shrank'):
            combine(result,2026,{})

    def test_missing_fields_and_samples_outside_presets(self):
        table = ','.join(HEADERS)+'\nExample,New station,Apr,,3,0,10\n'
        rows = read_csv(table.encode(),2026)
        self.assertEqual(rows['example-new-station']['months']['2026-04'],[None,3,0,10])
        keep = {'old': {'name':'Old','system':'Regional','months':{'2025-01':[1,2,3,4]}}}
        combine(keep,2026,rows)
        self.assertEqual(set(keep),{'old','example-new-station'})

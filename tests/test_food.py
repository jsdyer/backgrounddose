import json
from pathlib import Path
import unittest
from scripts import food as data


class StudyTest(unittest.TestCase):
    def setUp(self):
        archive = json.loads((Path(__file__).resolve().parents[1] / 'web' / 'food-2026-12-24.json').read_text())
        self.rows = archive['rows']
        self.expected = archive['expected']
        self.assertEqual(archive['sha256'], data.CONFIG['sha256'])

    def test_safeguards(self):
        data.validate(self.rows[::-1], self.expected)
        with self.assertRaises(ValueError):
            data.validate(self.rows[1:], self.expected)
        with self.assertRaises(ValueError):
            data.validate([self.rows[1], *self.rows[1:]], self.expected)
        with self.assertRaises(ValueError):
            data.build(b'changed')

    def test_results(self):
        pairs = {}
        for row in self.rows:
            study, code, *_ = row['sample'].split('-')
            if code in ('HH04', 'GG17'):
                pairs.setdefault((study, row['city']), {})[code] = row['value']
        self.assertEqual(8, len(pairs))
        self.assertTrue(all(p['GG17'] > p['HH04'] for p in pairs.values()))
        self.assertEqual(439.5358, pairs['TDS2015F', 'Halifax']['GG17'])
        self.assertEqual(522, sum(x['value'] is None for x in self.rows))

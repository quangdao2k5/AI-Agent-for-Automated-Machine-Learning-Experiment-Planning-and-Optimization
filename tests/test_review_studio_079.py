import json
import unittest
from scripts.review_studio_079 import OUTPUT, SOURCE, frozen, report


class ReviewTests(unittest.TestCase):
    def test_archived_decisions_and_review(self):
        result = report()
        self.assertEqual(result, json.loads((OUTPUT/'review.json').read_text()))
        self.assertEqual(result['summary']['verified_calls'], 108)
        self.assertEqual(sum(result['summary']['F_counts'].values()), 36)
        sample = next(r for r in result['cases'] if r['case'] == 'satimage_2026')
        self.assertTrue(sample['changed'])
        self.assertEqual([d['status'] for d in sample['decisions']], ['missed','met'])

    def test_corrupt_receipt_fails(self):
        with self.assertRaises(ValueError):
            frozen('protocol.json', '0'*64)

import json
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path

from receipt_parser import main, normalize_status, summarize


class StatusEdgeCasesTest(unittest.TestCase):
    def test_none_status(self):
        self.assertEqual(normalize_status(None), 'unknown')

    def test_text_status(self):
        self.assertEqual(normalize_status('pending'), 'unknown')

    def test_out_of_range_number(self):
        self.assertEqual(normalize_status(2), 'unknown')


class MissingFieldsTest(unittest.TestCase):
    def test_empty_receipt(self):
        summary = summarize({})
        self.assertEqual(summary.tx_hash, 'unknown')
        self.assertEqual(summary.gas_used, 0)
        self.assertEqual(summary.log_count, 0)
        self.assertIsNone(summary.block_number)

    def test_empty_logs_value(self):
        summary = summarize({'logs': None})
        self.assertEqual(summary.log_count, 0)


class WrapperEdgeCasesTest(unittest.TestCase):
    def test_empty_wrapper_list(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'receipts.json'
            path.write_text(json.dumps({'receipts': []}), encoding='utf-8')
            output = StringIO()
            with redirect_stdout(output):
                code = main([str(path)])
        self.assertEqual(code, 0)
        self.assertIn('no receipts matched', output.getvalue())

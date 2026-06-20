import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from receipt_parser import (
    extract_receipts,
    format_summary,
    main,
    normalize_status,
    parse_quantity,
    read_receipts,
    short_hash,
    summarize,
)


class ParseQuantityTest(unittest.TestCase):
    def test_decimal_string(self):
        self.assertEqual(parse_quantity('21000'), 21000)

    def test_hex_string(self):
        self.assertEqual(parse_quantity('0x5208'), 21000)

    def test_integer(self):
        self.assertEqual(parse_quantity(53000), 53000)

    def test_invalid_string(self):
        with self.assertRaises(ValueError):
            parse_quantity('nope', 'gasUsed')

    def test_empty_string(self):
        with self.assertRaises(ValueError):
            parse_quantity('', 'gasUsed')


class NormalizeStatusTest(unittest.TestCase):
    def test_hex_success(self):
        self.assertEqual(normalize_status('0x1'), 'success')

    def test_hex_failure(self):
        self.assertEqual(normalize_status('0x0'), 'failed')

    def test_boolean(self):
        self.assertEqual(normalize_status(True), 'success')
        self.assertEqual(normalize_status(False), 'failed')

    def test_decimal(self):
        self.assertEqual(normalize_status(1), 'success')
        self.assertEqual(normalize_status(0), 'failed')

    def test_unknown(self):
        self.assertEqual(normalize_status('pending'), 'unknown')
        self.assertEqual(normalize_status(2), 'unknown')


class ExtractReceiptsTest(unittest.TestCase):
    def test_single_object(self):
        self.assertEqual(extract_receipts({'gasUsed': '0x1'}), [{'gasUsed': '0x1'}])

    def test_list(self):
        items = [{'gasUsed': '0x1'}, {'gasUsed': '0x2'}]
        self.assertEqual(extract_receipts(items), items)

    def test_wrapper(self):
        items = [{'gasUsed': '0x1'}]
        self.assertEqual(extract_receipts({'receipts': items}), items)

    def test_bad_wrapper(self):
        with self.assertRaises(ValueError):
            extract_receipts({'receipts': 'nope'})

    def test_bad_item(self):
        with self.assertRaises(ValueError):
            extract_receipts(['nope'])


class SummarizeTest(unittest.TestCase):
    def test_summary_fields(self):
        summary = summarize(
            {
                'transactionHash': '0xabcdef1234567890',
                'gasUsed': '0x5208',
                'status': '0x1',
                'logs': [{}],
                'blockNumber': '0x10',
            }
        )
        self.assertEqual(summary.tx_hash, '0xabcdef1234567890')
        self.assertEqual(summary.status, 'success')
        self.assertEqual(summary.gas_used, 21000)
        self.assertEqual(summary.log_count, 1)
        self.assertEqual(summary.block_number, 16)

    def test_missing_logs(self):
        summary = summarize({'gasUsed': 0})
        self.assertEqual(summary.log_count, 0)
        self.assertEqual(summary.status, 'unknown')
        self.assertIsNone(summary.block_number)

    def test_logs_must_be_list(self):
        with self.assertRaises(ValueError):
            summarize({'logs': {}})


class FormattingTest(unittest.TestCase):
    def test_short_hash_long(self):
        self.assertEqual(short_hash('0xabcdef1234567890'), '0xabcd...7890')

    def test_short_hash_short(self):
        self.assertEqual(short_hash('0xabc'), '0xabc')

    def test_format_with_block(self):
        summary = summarize({'transactionHash': '0xabcdef1234567890', 'gasUsed': 1, 'logs': []})
        self.assertEqual(
            format_summary(summary),
            'tx=0xabcd...7890 status=unknown gas=1 logs=0 block=?',
        )


class ReadReceiptsTest(unittest.TestCase):
    def test_read_list_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'receipts.json'
            path.write_text(json.dumps([{'gasUsed': '0x1', 'logs': []}]), encoding='utf-8')
            summaries = read_receipts(str(path))
        self.assertEqual(len(summaries), 1)
        self.assertEqual(summaries[0].gas_used, 1)

    def test_invalid_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'receipts.json'
            path.write_text('{', encoding='utf-8')
            with self.assertRaises(json.JSONDecodeError):
                read_receipts(str(path))


class MainTest(unittest.TestCase):
    def test_failed_only_filters_output(self):
        data = [
            {'transactionHash': '0xaaa111', 'gasUsed': '0x1', 'status': '0x1', 'logs': []},
            {'transactionHash': '0xbbb222', 'gasUsed': '0x2', 'status': '0x0', 'logs': []},
        ]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'receipts.json'
            path.write_text(json.dumps(data), encoding='utf-8')
            output = io.StringIO()
            with redirect_stdout(output):
                code = main([str(path), '--failed-only'])
        self.assertEqual(code, 0)
        self.assertIn('status=failed', output.getvalue())
        self.assertNotIn('status=success', output.getvalue())

    def test_missing_file(self):
        error = io.StringIO()
        with redirect_stderr(error):
            code = main(['missing-receipts.json'])
        self.assertEqual(code, 1)
        self.assertIn('receipt:', error.getvalue())

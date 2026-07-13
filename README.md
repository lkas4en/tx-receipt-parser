# tx-receipt-parser

Small command line parser for Ethereum-style transaction receipt JSON. It reads a file, reports gas used and log counts, and can show only failed transactions. The code uses only the Python standard library.

## Quick start

```bash
python receipt_parser.py examples/receipts.json
python receipt_parser.py examples/receipts.json --failed-only
```

Install as a local command if you prefer:

```bash
python -m pip install -e .
receipt examples/receipts.json --failed-only
```

## Input

The file may be a single receipt, a list of receipts, or an object with a `receipts` list. `gasUsed` and `status` accept hex strings such as `0x5208` and `0x1`.

## Flags

| Flag | Meaning |
| --- | --- |
| `path` | Receipt JSON file to read. Required. |
| `--failed-only` | Print only receipts with a failed status. |
| `--help` | Show usage and exit. |

Exit codes:

| Code | Meaning |
| --- | --- |
| `0` | Parsing finished. |
| `1` | File could not be read or JSON was invalid. |
| `2` | Command line usage error from `argparse`. |

## Sample output

```text
tx=0xabc1...1111 status=success gas=21000 logs=1 block=18000001
tx=0xdef1...2222 status=failed gas=53000 logs=2 block=18000002
```

With `--failed-only`:

```text
tx=0xdef1...2222 status=failed gas=53000 logs=2 block=18000002
```

## Output fields

- `tx`: shortened transaction hash.
- `status`: `success`, `failed`, or `unknown`.
- `gas`: decimal gas used.
- `logs`: number of log entries.
- `block`: block number when present.

## Tests

```bash
python -m unittest discover -s tests -v
```

The tests cover hex parsing, list and wrapper input, failed filtering, and error paths.

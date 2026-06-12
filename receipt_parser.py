'''Parse transaction receipt JSON and print gas used and log counts.'''
from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class ReceiptSummary:
    tx_hash: str
    status: str
    gas_used: int
    log_count: int
    block_number: int | None


def parse_quantity(value: Any, field: str = 'value') -> int:
    '''Convert a decimal or 0x-prefixed value to an integer.'''
    if isinstance(value, int):
        return value
    if isinstance(value, str):
        text = value.strip()
        if not text:
            raise ValueError(f'{field} is empty')
        base = 16 if text.lower().startswith('0x') else 10
        try:
            return int(text, base)
        except ValueError as exc:
            raise ValueError(f'{field} is not a number: {value!r}') from exc
    raise ValueError(f'{field} is not a number: {value!r}')


def normalize_status(value: Any) -> str:
    '''Map common receipt status encodings to success, failed, or unknown.'''
    if isinstance(value, bool):
        return 'success' if value else 'failed'
    if isinstance(value, int):
        if value == 1:
            return 'success'
        if value == 0:
            return 'failed'
        return 'unknown'
    if isinstance(value, str):
        text = value.strip().lower()
        if text in {'0x1', '1', 'success', 'true'}:
            return 'success'
        if text in {'0x0', '0', 'failed', 'false'}:
            return 'failed'
    return 'unknown'


def extract_receipts(data: Any) -> list[dict[str, Any]]:
    '''Return a list of receipt objects from supported JSON shapes.'''
    if isinstance(data, list):
        receipts = data
    elif isinstance(data, dict):
        if 'receipts' in data:
            receipts = data['receipts']
            if not isinstance(receipts, list):
                raise ValueError('receipts must be a list')
        else:
            receipts = [data]
    else:
        raise ValueError('receipt JSON must be an object or list')
    for item in receipts:
        if not isinstance(item, dict):
            raise ValueError('each receipt must be an object')
    return receipts


def summarize(receipt: dict[str, Any]) -> ReceiptSummary:
    '''Build a summary from one receipt object.'''
    tx_hash = str(receipt.get('transactionHash') or receipt.get('txHash') or 'unknown')
    gas_used = parse_quantity(receipt.get('gasUsed', 0), 'gasUsed')
    logs = receipt.get('logs', [])
    if logs is None:
        logs = []
    if not isinstance(logs, list):
        raise ValueError('logs must be a list')
    block = receipt.get('blockNumber')
    block_number = None if block in (None, '') else parse_quantity(block, 'blockNumber')
    return ReceiptSummary(
        tx_hash=tx_hash,
        status=normalize_status(receipt.get('status')),
        gas_used=gas_used,
        log_count=len(logs),
        block_number=block_number,
    )


def short_hash(tx_hash: str) -> str:
    '''Shorten a hash for terminal output.'''
    if len(tx_hash) <= 14:
        return tx_hash
    return f'{tx_hash[:6]}...{tx_hash[-4:]}'


def format_summary(summary: ReceiptSummary) -> str:
    '''Format one summary as a single output line.'''
    block = '?' if summary.block_number is None else str(summary.block_number)
    return (
        f'tx={short_hash(summary.tx_hash)} status={summary.status} '
        f'gas={summary.gas_used} logs={summary.log_count} block={block}'
    )


def read_receipts(path: str) -> list[ReceiptSummary]:
    '''Read a receipt JSON file and return summaries.'''
    text = Path(path).read_text(encoding='utf-8')
    data = json.loads(text)
    return [summarize(item) for item in extract_receipts(data)]


def build_parser() -> argparse.ArgumentParser:
    '''Create the command line parser.'''
    parser = argparse.ArgumentParser(
        prog='receipt',
        description='Parse transaction receipts and print gas used and log counts.',
    )
    parser.add_argument('path', help='receipt JSON file to read')
    parser.add_argument(
        '--failed-only',
        action='store_true',
        help='print only receipts with a failed status',
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    '''Run the CLI and return an exit code.'''
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        summaries = read_receipts(args.path)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f'receipt: {exc}', file=sys.stderr)
        return 1
    if args.failed_only:
        summaries = [item for item in summaries if item.status == 'failed']
    if not summaries:
        print('no receipts matched')
        return 0
    for item in summaries:
        print(format_summary(item))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

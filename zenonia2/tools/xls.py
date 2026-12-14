#!/usr/bin/env python3
"""Xls (GXL) table parser/catalog for Zenonia 2 1.0.5.

Format (validated 2026-12-14 against all 17 eng tables):
  'GXL\\x01' + u16 record_size + u16 cols + u16 rows + cols bytes of
  column types, then rows * record_size bytes of fixed-size records.
Text lives in fixed-width NUL-padded fields inside each record, so a
PT-BR replacement must fit the field width in bytes.
"""
import json
import pathlib
import struct
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from zt1 import unpack_zt1, pack_zt1  # noqa: E402

# file -> [(field_offset_in_record, field_width)] text fields
TEXT_FIELDS = {
    'XlsChar.zt1': [(0, 21)],
    'XlsChargeItem.zt1': [(9, 80)],
    'XlsItem.zt1': [(2, 29)],
    'XlsMap.zt1': [(0, 31)],
    'XlsNPC.zt1': [(1, 21)],
    'XlsPCNew.zt1': [(0, 8), (8, 11)],
    'XlsQUEST.zt1': [(1, 31)],
    'XlsSetItem.zt1': [(6, 11), (17, 77)],
    'XlsSkill.zt1': [(0, 28)],
}


def parse_gxl(payload):
    assert payload[:4] == b'GXL\x01', payload[:4]
    stride, cols, rows = struct.unpack('<3H', payload[4:10])
    header = 10 + cols
    assert header + stride * rows == len(payload), (
        header, stride, rows, len(payload))
    return stride, cols, rows, header


def field_text(record, offset, width):
    raw = record[offset:offset + width]
    end = raw.find(b'\0')
    if end >= 0:
        raw = raw[:end]
    for enc in ('utf-8', 'euc-kr', 'cp1252'):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    return raw.decode('latin1')


def build_catalog(eng_dir):
    catalog = {}
    for name, fields in TEXT_FIELDS.items():
        payload = unpack_zt1((eng_dir / name).read_bytes())
        stride, cols, rows, header = parse_gxl(payload)
        entries = []
        for row in range(rows):
            record = payload[header + row * stride: header + (row + 1) * stride]
            for fi, (offset, width) in enumerate(fields):
                text = field_text(record, offset, width)
                if text.strip():
                    entries.append({
                        'row': row, 'field': fi, 'offset': offset,
                        'max_bytes': width - 1, 'en': text, 'pt': '',
                    })
        catalog[name] = entries
        print(f'{name}: {rows} rows, {len(entries)} text fields')
    return catalog


def apply_catalog(eng_dir, catalog, out_dir):
    """Rewrite tables with pt text where provided; validate widths."""
    out_dir.mkdir(parents=True, exist_ok=True)
    for name, fields in TEXT_FIELDS.items():
        payload = bytearray(unpack_zt1((eng_dir / name).read_bytes()))
        stride, cols, rows, header = parse_gxl(bytes(payload))
        for entry in catalog.get(name, []):
            pt = entry.get('pt', '')
            if not pt:
                continue
            encoded = pt.encode('utf-8')
            width = fields[entry['field']][1]
            if len(encoded) > width - 1:
                raise ValueError(
                    f"{name} row {entry['row']}: {pt!r} is {len(encoded)} "
                    f"bytes, field holds {width - 1}")
            start = header + entry['row'] * stride + entry['offset']
            payload[start:start + width] = encoded + b'\0' * (width - len(encoded))
        (out_dir / name).write_bytes(pack_zt1(bytes(payload)))


if __name__ == '__main__':
    root = pathlib.Path.home() / 'workspace/zenonia/zenonia2-android'
    eng = root / 'build/assets/game/data/eng'
    # Validate every Xls table parses exactly.
    for path in sorted(eng.glob('Xls*.zt1')):
        parse_gxl(unpack_zt1(path.read_bytes()))
    print('all Xls tables parse exactly')
    catalog = build_catalog(eng)
    out = root / 'translation/catalog-xls.json'
    out.write_text(json.dumps(catalog, ensure_ascii=False, indent=1))
    total = sum(len(v) for v in catalog.values())
    chars = sum(len(e['en']) for v in catalog.values() for e in v)
    print(f'catalog: {total} fields, {chars} chars -> {out}')
    # Round-trip with no translations must be payload-identical.
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        apply_catalog(eng, catalog, pathlib.Path(tmp))
        for name in TEXT_FIELDS:
            before = unpack_zt1((eng / name).read_bytes())
            after = unpack_zt1((pathlib.Path(tmp) / name).read_bytes())
            assert before == after, name
    print('round-trip payload-identical')

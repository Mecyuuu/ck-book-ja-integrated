#!/usr/bin/env python3
"""Conservative, source-ID-preserving flow structure for ck-book.pdf.

Only high-confidence prose becomes reflowable HTML. All other content keeps the
original page SVG's geometry and paint order in clipped figure bands. This file
does not modify either the source PDF or the existing HTML deliverable.
"""
from __future__ import annotations

import bisect
import collections
import json
import math
import re
from pathlib import Path

import fitz

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'work/flow'


def union(boxes):
    boxes = list(boxes)
    if not boxes:
        return [0, 0, 0, 0]
    return [min(b[0] for b in boxes), min(b[1] for b in boxes),
            max(b[2] for b in boxes), max(b[3] for b in boxes)]


def compact_box(b):
    return [round(float(x), 5) for x in b]


def drawing_bbox(d):
    """MuPDF's rect can omit unclosed line segments: include every path point."""
    boxes = [list(d['rect'])]
    for item in d['items']:
        for value in item[1:]:
            if isinstance(value, fitz.Point):
                boxes.append([value.x, value.y, value.x, value.y])
            elif isinstance(value, fitz.Rect):
                boxes.append(list(value))
            elif isinstance(value, fitz.Quad):
                boxes.append(list(value.rect))
    return union(boxes)


def is_times(r):
    return r.get('font', '').startswith('Times-')


def vertical_overlap(a, b):
    h = min(a[3] - a[1], b[3] - b[1])
    return h > 0 and min(a[3], b[3]) - max(a[1], b[1]) >= h * 0.47


def make_rows(records, raw):
    """Merge visual-row fragments (including separate Type3/math fragments).

    The PDF's text line grouping can split section numbers, inline italics and
    mathematical symbols into separate lines. Vertical overlap reunites them.
    Rotated lines remain independent, since their vertical extent is not a row.
    """
    source_order = {r['id']: i for i, r in enumerate(records)}
    raw_by_id = {r['id']: r for r in raw}
    grouped = collections.OrderedDict()
    for r in records:
        grouped.setdefault(r.get('line', r['id']), []).append(r)
    fragments = []
    for lid, recs in grouped.items():
        direction = raw_by_id.get(lid, {}).get('direction', [1, 0])
        fragments.append({'line_ids': [lid], 'records': recs,
                          'bbox': union(r['bbox'] for r in recs),
                          'rotated': abs(direction[1]) > .01})
    fragments.sort(key=lambda q: ((q['bbox'][1]+q['bbox'][3])/2, q['bbox'][0]))
    rows = []
    for f in fragments:
        target = None
        if not f['rotated']:
            for row in reversed(rows[-8:]):
                if not row['rotated'] and vertical_overlap(row['bbox'], f['bbox']):
                    target = row
                    break
        if target is None:
            rows.append(f)
        else:
            target['line_ids'].extend(f['line_ids'])
            target['records'].extend(f['records'])
            target['bbox'] = union([target['bbox'], f['bbox']])
    for row in rows:
        # Preserve source paint/text order when records overlap. For disjoint
        # fragments on one row, the left-to-right order is the reading order.
        row['records'].sort(key=lambda r: (round(r['bbox'][0], 2), source_order[r['id']]))
        row['source_ids'] = [r['id'] for r in row['records']]
        row['text'] = ''.join(r['source_text'] for r in row['records'])
        regular = [r for r in row['records'] if r.get('font_size', 0) > 1]
        weights = collections.Counter()
        for r in regular:
            weights[(r.get('font', ''), round(r.get('font_size', 0), 2))] += max(1, len(r['source_text']))
        (font, size), _ = weights.most_common(1)[0] if weights else (('', 0), 0)
        row.update(font=font, font_size=size,
                   center_y=(row['bbox'][1] + row['bbox'][3]) / 2,
                   id='+'.join(row['line_ids']),
                   block_ids=sorted({r.get('block', -1) for r in row['records']}))
    return sorted(rows, key=lambda q: (q['center_y'], q['bbox'][0]))


def classify_row(row, page_number):
    rs = row['records']
    text = row['text'].strip()
    if row['rotated']:
        return 'figure'
    regular = [r for r in rs if r.get('font_size', 0) > 1]
    total = sum(max(1, len(r['source_text'])) for r in regular)
    normal = sum(max(1, len(r['source_text'])) for r in regular
                 if is_times(r) and 9.7 <= r.get('font_size', 0) <= 10.2)
    if row['font'].startswith('Times'):
        if row['font_size'] >= 19:
            return 'heading'
        if 'Bold' in row['font'] and row['font_size'] >= 11.5:
            return 'heading'
        if 'Bold' in row['font'] and 9.7 <= row['font_size'] <= 10.2 and re.match(r'^(?:\d+|[A-Z])(?:\.\d+)+(?:\s|(?=[A-Z]))', text):
            return 'heading'
        if page_number in (4, 450) and 11.5 <= row['font_size'] <= 12.5:
            return 'heading' if len(text) < 90 else 'paragraph'
    inline_compatible = all((is_times(r) and 6.1 <= r.get('font_size', 0) <= 10.3)
                            or (r.get('font', '').startswith('Courier') and 7.7 <= r.get('font_size', 0) <= 9.2)
                            for r in regular)
    if total and (normal / total >= .62 or (normal >= 5 and inline_compatible)):
        return 'paragraph'
    if 458 <= page_number <= 463 and row['font'].startswith('Times') and 7.7 <= row['font_size'] <= 8.3:
        return 'paragraph'
    return 'figure'


def public_line(row):
    return {k: row[k] for k in ['id', 'line_ids', 'source_ids', 'text', 'bbox',
                                'font', 'font_size', 'block_ids', 'ink_bbox']}


def paragraph_break(previous, row, running):
    # The printed book has 11.9 pt baselines for 9.96 pt prose and a first-line
    # indent around 16.9 pt. These remain paragraph boundaries, not hard wraps.
    base = min(r['bbox'][0] for r in running)
    pitch = row['center_y'] - previous['center_y']
    if pitch > max(17.0, row['font_size'] * 1.75):
        return True
    list_pattern = r'^(?:[•·]|\d+[.)](?=\s|[A-Z]))'
    if re.match(list_pattern, row['text'].strip()):
        return True
    if len(running) == 1 and re.match(list_pattern, previous['text'].strip()):
        return False
    if row['bbox'][0] - base > 8 and row['bbox'][0] > previous['bbox'][0] + 8:
        return True
    if not set(previous['block_ids']).intersection(row['block_ids']):
        # PDF blocks mostly follow logical paragraph groups; line/word-level
        # fragments were already merged above.
        return True
    return False


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    book = json.loads((ROOT/'output/ck-book-html/verification/book-records.json').read_text())
    all_records = book['records']
    records_by_id = {r['id']: r for r in all_records}
    ink_path = OUT/'ink-bounds.json'
    if not ink_path.exists():
        from ink_bounds import build
        build()
    ink_bounds = json.loads(ink_path.read_text())['records']
    page_records = collections.defaultdict(list)
    for r in all_records:
        page_records[r['page']].append(r)
    pdf = fitz.open(ROOT/'upload/ck-book.pdf')
    composite_lines = collections.defaultdict(set)
    normalization = json.loads((ROOT/'work/normalization-log.json').read_text())
    for change in normalization['changes']:
        if any(op.get('source') not in ('ﬁ', 'ﬂ') for op in change.get('operations', [])):
            composite_lines[change['page']].update(change['line_ids'])
    pages = []
    totals = collections.Counter()
    for num, pdfpage in enumerate(pdf, 1):
        recs = page_records[num]
        native_details = {r['id']: r for r in json.loads(
            (ROOT/f'work/page-records/page-{num:04d}.json').read_text())}
        native = [{**native_details[r['id']], **r} for r in recs if r['kind'] != 'ocr']
        ocr = [r for r in recs if r['kind'] == 'ocr']
        raw = json.loads((ROOT/f'work/raw-lines/page-{num:04d}.json').read_text())
        rows = make_rows(native, raw)
        for row in rows:
            boxes = [ink_bounds[rid] for rid in row['source_ids'] if ink_bounds.get(rid)]
            row['ink_bbox'] = union(boxes) if boxes else row['bbox']
            origins = [r['origin'][1] for r in row['records'] if r.get('font_size', 0) > 1]
            row['baseline'] = sorted(origins)[len(origins)//2] if origins else row['bbox'][3]
        header_ids, page_number_ids, body = [], [], []
        for row in rows:
            # The running line occupies y=60.58..72.54 throughout the book.
            if row['bbox'][3] < 85 and num > 5:
                for r in row['records']:
                    if r['source_text'].strip().isdigit() or (
                        len(r['source_text'].strip()) <= 7 and
                        set(r['source_text'].strip().lower()) <= set('ivxlcdm')):
                        page_number_ids.append(r['id'])
                    else:
                        header_ids.append(r['id'])
            else:
                row['kind'] = classify_row(row, num)
                body.append(row)

        # Captions in this book are marked by a bold Figure/Table label, then
        # 7.97 pt Times lines. Their separate block is a reliable visual barrier.
        active_caption = None
        last_caption = None
        for row in body:
            starts = (row['font_size'] <= 8.3 and
                      re.match(r'^(?:Figure|Table)\s+[A-Z\d]', row['text'].strip()))
            if starts:
                active_caption = f'p{num:04d}-caption-{len([r for r in body if r.get("caption_start")]) + 1}'
                row['caption_start'] = True
            elif active_caption and not (
                row['font'].startswith('Times') and 7.6 <= row['font_size'] <= 8.3
                and last_caption is not None
                and row['center_y'] - last_caption['center_y'] < 15
                and row['bbox'][0] <= 160):
                active_caption = None
            if active_caption:
                row['kind'] = 'caption'
                row['caption_id'] = active_caption
                last_caption = row

        for row in body:
            if set(row['line_ids']) & composite_lines[num]:
                row['kind'] = 'figure'
                row['composite_glyph'] = True

        graphics = []
        for i, d in enumerate(pdfpage.get_drawings()):
            b = drawing_bbox(d)
            graphics.append({'id': f'p{num:04d}-drawing-{i:04d}', 'kind': 'drawing',
                             'bbox': compact_box(b), 'paint_type': d['type'],
                             'stroke_width': round(float(d.get('width') or 0), 5)})
        for i, im in enumerate(pdfpage.get_image_info()):
            graphics.append({'id': f'p{num:04d}-image-{i:04d}', 'kind': 'image',
                             'bbox': compact_box(im['bbox']),
                             'pixel_size': [im['width'], im['height']]})
        full_crop = num in range(6, 10) or num >= 464
        if full_crop:
            for row in body:
                row['kind'] = 'figure'
        else:
            # A text row whose visual center lies inside drawn content is part
            # of that content even when its font happens to match body prose.
            for row in body:
                cy = row['center_y']
                for g in graphics:
                    b = g['bbox']
                    ink = row['ink_bbox']
                    ink_intersection = (min(ink[2],b[2]) > max(ink[0],b[0]) and
                                        min(ink[3],b[3]) > max(ink[1],b[1]))
                    underline = (b[3]-b[1] < 3 and b[2]-b[0] > 2 and
                                 0 <= (b[1]+b[3])/2 - row['baseline'] <= 3 and
                                 min(row['bbox'][2],b[2]) > max(row['bbox'][0],b[0]))
                    if b[1] - .2 <= cy <= b[3] + .2 or ink_intersection or underline:
                        row['kind'] = 'figure'
                        break

        flow_rows = [r for r in body if r['kind'] != 'figure']
        centers = [r['center_y'] for r in flow_rows]
        atoms = []
        for row in body:
            if row['kind'] == 'figure':
                atoms.append({'bbox': row['bbox'], 'row': row})
        atoms.extend({'bbox': g['bbox'], 'graphic': g} for g in graphics)
        atoms.extend({'bbox': r['bbox'], 'ocr': r} for r in ocr)

        # OCR is contained in a preserved image, but allow its bbox to own the
        # whole row in the rare case the engine reports a slightly larger box.
        # Any content whose center is enclosed by an existing atom must remain
        # in the crop. Do not flood-fill using typographic ascent/descent boxes:
        # adjacent ordinary prose lines overlap those boxes by about 1 pt.
        changed = True
        while changed:
            changed = False
            for row in list(flow_rows):
                if any(a['bbox'][1] + .2 < row['center_y'] < a['bbox'][3] - .2
                       for a in atoms if 'row' not in a):
                    row['kind'] = 'figure'
                    atoms.append({'bbox': row['bbox'], 'row': row})
                    flow_rows.remove(row)
                    changed = True
            centers = [r['center_y'] for r in flow_rows]

        bands = collections.defaultdict(list)
        for a in atoms:
            cy = (a['bbox'][1] + a['bbox'][3]) / 2
            band = bisect.bisect_left(centers, cy)
            bands[band].append(a)

        sequence = []
        for i in range(len(flow_rows)+1):
            if i in bands:
                bb = union(a['bbox'] for a in bands[i])
                pad = 2.0
                bbox = [max(0, bb[0]-pad), max(0, bb[1]-pad),
                        min(pdfpage.rect.width, bb[2]+pad), min(pdfpage.rect.height, bb[3]+pad)]
                rows_here = [a['row'] for a in bands[i] if 'row' in a]
                source_ids = [rid for r in rows_here for rid in r['source_ids']]
                ocr_ids = [a['ocr']['id'] for a in bands[i] if 'ocr' in a]
                source_ids.extend(ocr_ids)
                sequence.append({'kind': 'figure', 'bbox': compact_box(bbox),
                                 'crop_bbox': compact_box(bbox), 'source_ids': source_ids,
                                 'ocr_ids': ocr_ids,
                                 'graphic_ids': [a['graphic']['id'] for a in bands[i] if 'graphic' in a],
                                 'reason': 'complex-layout' if full_crop else 'preserved-geometry',
                                 'lines': [public_line(r) for r in rows_here]})
            if i < len(flow_rows):
                row = flow_rows[i]
                sequence.append({'kind': row['kind'], '_row': row})

        items = []
        pending = []
        pending_kind = None
        def flush():
            nonlocal pending, pending_kind
            if not pending:
                return
            item = {'kind': pending_kind,
                    'bbox': compact_box(union(r['bbox'] for r in pending)),
                    'source_ids': [rid for r in pending for rid in r['source_ids']],
                    'lines': [public_line(r) for r in pending],
                    'font_size': pending[0]['font_size']}
            if pending_kind == 'heading':
                fs = max(r['font_size'] for r in pending)
                item['level'] = 1 if fs >= 19 else 2 if fs >= 11.5 else 3
            if pending_kind == 'paragraph':
                item['indented'] = min(r['bbox'][0] for r in pending) > 165
                item['reference_entry'] = 458 <= num <= 463
            items.append(item)
            pending = []
            pending_kind = None
        for entry in sequence:
            if entry['kind'] == 'figure':
                flush()
                items.append(entry)
                continue
            row = entry['_row']
            different = pending_kind != entry['kind']
            if pending and not different:
                if entry['kind'] == 'paragraph':
                    different = paragraph_break(pending[-1], row, pending)
                elif entry['kind'] == 'caption':
                    different = pending[-1].get('caption_id') != row.get('caption_id')
                else:
                    different = row['center_y'] - pending[-1]['center_y'] > row['font_size'] * 1.8
            if different:
                flush()
            pending_kind = entry['kind']
            pending.append(row)
        flush()

        assignments = {}
        for rid in header_ids:
            assignments[rid] = {'kind': 'running_header'}
        for rid in page_number_ids:
            assignments[rid] = {'kind': 'page_number'}
        gmap = {g['id']: g for g in graphics}
        # Source text metric boxes contain ascender/descender allowances and
        # overlap adjacent lines. Tighten only crop margins that would expose
        # another item's actual glyph outlines. Both the original source SVG
        # and each owned outline/graphic remain unchanged and fully visible.
        for item in items:
            if item['kind'] != 'figure':
                continue
            owned = set(item['source_ids'])
            actual = []
            for rid in owned:
                r = records_by_id[rid]
                ib = ink_bounds.get(rid) if r['kind'] != 'ocr' else r['bbox']
                if ib:
                    actual.append(ib)
            for gid in item['graphic_ids']:
                g = gmap[gid]
                bb = g['bbox']
                sw = g.get('stroke_width', 0) / 2
                actual.append([bb[0]-sw, bb[1]-sw, bb[2]+sw, bb[3]+sw])
            ib = union(actual)
            crop = item['crop_bbox'][:]
            old_crop = crop[:]
            for r in recs:
                rid = r['id']
                if rid in owned or not ink_bounds.get(rid):
                    continue
                other = ink_bounds[rid]
                if min(other[2],crop[2]) <= max(other[0],crop[0]):
                    continue
                if other[3] <= ib[1] and other[3] > crop[1]:
                    crop[1] = max(crop[1], (other[3]+ib[1])/2)
                elif other[1] >= ib[3] and other[1] < crop[3]:
                    crop[3] = min(crop[3], (other[1]+ib[3])/2)
                elif min(other[3],ib[3]) > max(other[1],ib[1]):
                    raise AssertionError(('Unowned glyph ink in crop', num, rid, item['source_ids']))
            item['ink_bbox'] = compact_box(ib)
            item['source_layout_bbox'] = old_crop
            item['crop_bbox'] = compact_box(crop)
            item['bbox'] = item['crop_bbox']
            if crop != old_crop:
                item['crop_adjustment'] = 'Margin tightened between adjacent actual glyph outlines.'
        for i, item in enumerate(items, 1):
            item['id'] = f'p{num:04d}-flow-{i:03d}'
            for rid in item['source_ids']:
                assert rid not in assignments, (num, rid, 'duplicate')
                assignments[rid] = {'kind': item['kind'], 'item_id': item['id']}
            for gid in item.get('graphic_ids', []):
                gmap[gid]['item_id'] = item['id']
            totals[item['kind']] += 1
        expected = {r['id'] for r in recs}
        assert set(assignments) == expected, (num, expected-set(assignments), set(assignments)-expected)
        assert all('item_id' in g for g in graphics), (num, 'unassigned graphics')
        totals['records'] += len(recs)
        totals['graphics'] += len(graphics)
        pages.append({'page': num, 'width': pdfpage.rect.width, 'height': pdfpage.rect.height,
                      'items': items, 'running_header_ids': header_ids,
                      'page_number_ids': page_number_ids, 'assignments': assignments,
                      'graphics': graphics, 'blank': not items and not recs})

    report = {'format': 'ck-book-flow-structure-v1',
              'source_sha256': book['source_sha256'],
              'description': 'Exact source-record ownership with conservative SVG geometry crops and reflowable prose.',
              'rules': {'prose_font': 'Times family at 9.96 pt, including inline runs',
                        'chapter_titles': 'Times at 20.66/24.79 pt',
                        'section_titles': 'Times-Bold at 11.96 pt; numbered headings at 9.96 pt',
                        'captions': 'Figure/Table labels and consecutive 7.97 pt Times lines',
                        'complex_pages': [6, 7, 8, 9] + list(range(464, 473)),
                        'source_text': 'Source records are not modified; word-wrap joining is a rendering concern.',
                        'source_svg': 'Preserve original SVG paint order and reference full-page source with viewBox crops.'},
              'totals': dict(totals), 'pages': pages}
    (OUT/'structure.json').write_text(json.dumps(report, ensure_ascii=False, separators=(',', ':')))
    (OUT/'structure-summary.json').write_text(json.dumps({
        'totals': dict(totals),
        'pages': [{'page': p['page'], 'items': len(p['items']),
                   'kinds': dict(collections.Counter(i['kind'] for i in p['items'])),
                   'records': len(p['assignments']), 'graphics': len(p['graphics'])} for p in pages]
    }, indent=2))
    print(json.dumps(dict(totals), indent=2))


if __name__ == '__main__':
    main()

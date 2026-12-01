#!/usr/bin/env python3
"""Pin final overlap candidates and make source/translated image review sheets."""
from pathlib import Path
import hashlib
import json
import re

from lxml import etree, html as lhtml
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[1]
ROOT = PROJECT.parents[1]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    target = ROOT / 'output/ck-book-ja/ck-book.html'
    report_path = PROJECT / 'reports/label-rule-overlap.json'
    manifest_path = ROOT / 'tmp/label-rule-final/render-manifest.json'
    report = json.loads(report_path.read_text())
    manifest = json.loads(manifest_path.read_text())
    html_sha = sha(target)
    assert report['html_sha256'] == manifest['html_sha256'] == html_sha
    assert report['preview'] is False
    snapshot = HERE / 'final-label-candidate-report-snapshot.json'
    snapshot.write_bytes(report_path.read_bytes())
    text = target.read_text()
    data = json.loads(re.search(r'<script type="application/json" id="translation-data">(.*?)</script>', text, re.S).group(1))
    units = {u['id']: u for u in data['units']}
    candidates = {}
    for pair in report['candidates']:
        entry = candidates.setdefault(pair['id'], {'id': pair['id'], 'page': pair['page'], 'fit_box': pair['fit_box'], 'drawn_lines': pair['drawn_lines'], 'candidate_pair_ids': []})
        assert entry['drawn_lines'] == pair['drawn_lines']
        entry['candidate_pair_ids'].append(pair['pair_id'])
    assert len(candidates) == report['candidate_labels']
    render_pages = {r['page']: r for r in manifest['pages']}
    page_evidence = []
    review_rows = []
    font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 18)
    for pn in sorted({e['page'] for e in candidates.values()}):
        render = render_pages[pn]
        source = ROOT / f'tmp/visual-verification/pdf/page-{pn:04}.png'
        translated = ROOT / render['png']
        svg = PROJECT / f'reports/translated-svg-samples/page-{pn:04}.svg'
        assert sha(translated) == render['png_sha256']
        assert sha(svg) == render['source_svg_sha256']
        a = Image.open(source).convert('RGB')
        b = Image.open(translated).convert('RGB')
        assert a.size == b.size == (1224, 1584)
        page_evidence.append({'page': pn, 'source_pdf_png': str(source.relative_to(ROOT)), 'source_pdf_png_sha256': sha(source), 'translated_png': render['png'], 'translated_png_sha256': sha(translated), 'translated_svg': str(svg.relative_to(ROOT)), 'translated_svg_sha256': sha(svg)})
        root = etree.fromstring(svg.read_bytes())
        for e in [v for v in candidates.values() if v['page'] == pn]:
            u = units[e['id']]
            g = root.xpath('//*[@data-ja-unit="' + e['id'] + '"]')
            assert len(g) == 1
            e.update({'en': u['en'], 'ja': u['ja'], 'canonical_bbox': u['bbox'], 'source_ids': u['source_ids'], 'figure_id': u['figure_id'], 'truncated': g[0].get('data-truncated') == 'true', 'svg_aria_label': g[0].get('aria-label')})
            assert e['svg_aria_label'] == u['ja']
            row = re.search(r'<tr\b[^>]*\bid="' + re.escape(e['id']) + r'"[^>]*>.*?</tr>', text, re.S)
            assert row
            dom = lhtml.fragment_fromstring(row.group(0))
            actual_ja = ''.join(dom.xpath('.//td[contains(concat(" ",normalize-space(@class)," ")," unit-ja ")]')[0].itertext())
            actual_en = ''.join(dom.xpath('.//td[contains(concat(" ",normalize-space(@class)," ")," unit-en ")]')[0].itertext())
            assert actual_ja == u['ja'] and actual_en == u['en']
            assert dom.xpath('.//button[@data-reader-action="unit-details"][@data-unit-id="' + e['id'] + '"]')
            e['fulltext_table_ja'] = actual_ja
            e['fulltext_table_en'] = actual_en
            e['fulltext_detail_button'] = True
            x0, y0, x1, y1 = e['fit_box']
            box = (max(0, int((x0 - 36) * 2)), max(0, int((y0 - 28) * 2)), min(a.width, int((x1 + 36) * 2)), min(a.height, int((y1 + 28) * 2)))
            ca, cb = a.crop(box), b.crop(box)
            factor = min(2, 600 / ca.width)
            size = (round(ca.width * factor), round(ca.height * factor))
            ca, cb = ca.resize(size, Image.Resampling.LANCZOS), cb.resize(size, Image.Resampling.LANCZOS)
            row_image = Image.new('RGB', (size[0] * 2 + 36, size[1] + 56), '#e6eaed')
            draw = ImageDraw.Draw(row_image)
            draw.text((12, 8), e['id'] + '  / source PDF', fill='#111111', font=font)
            draw.text((size[0] + 24, 8), 'final JA', fill='#111111', font=font)
            row_image.paste(ca, (12, 42))
            row_image.paste(cb, (size[0] + 24, 42))
            e['review_crop_pdf_coordinates'] = [n / 2 for n in box]
            review_rows.append((e, row_image))
    sheets = []
    for i in range(0, len(review_rows), 4):
        subset = review_rows[i:i + 4]
        canvas = Image.new('RGB', (max(im.width for _, im in subset), sum(im.height for _, im in subset) + 14 * (len(subset) - 1)), 'white')
        y = 0
        for _, im in subset:
            canvas.paste(im, (0, y))
            y += im.height + 14
        path = HERE / f'final-label-contact-{i // 4 + 1}.png'
        canvas.save(path)
        sheets.append({'path': str(path.relative_to(ROOT)), 'sha256': sha(path), 'ids': [e['id'] for e, _ in subset]})
    output = {'format': 'commonkads-final-label-visual-review-input-v1', 'html_file': str(target.relative_to(ROOT)), 'html_sha256': html_sha, 'source_pdf_sha256': sha(ROOT / 'upload/ck-book.pdf'), 'report_file': str(report_path.relative_to(ROOT)), 'report_sha256': sha(report_path), 'report_snapshot_file': str(snapshot.relative_to(ROOT)), 'report_snapshot_sha256': sha(snapshot), 'candidate_set_sha256': report['candidate_set_sha256'], 'render_manifest_file': str(manifest_path.relative_to(ROOT)), 'render_manifest_sha256': sha(manifest_path), 'page_evidence': page_evidence, 'contact_sheets': sheets, 'labels': list(candidates.values()), 'automatic_fulltext_checks': 'All candidate labels have exact canonical EN and JA in the per-figure table, a matching detail button, and an SVG aria-label carrying full JA.'}
    (HERE / 'final-label-visual-input.json').write_text(json.dumps(output, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps({'labels': len(candidates), 'pages': len(page_evidence), 'sheets': len(sheets), 'truncated_ids': [e['id'] for e in candidates.values() if e['truncated']], 'html_sha256': html_sha}, ensure_ascii=False))


if __name__ == '__main__':
    main()

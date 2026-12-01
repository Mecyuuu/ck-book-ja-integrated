#!/usr/bin/env python3
"""Render the audited reading structure without changing original text records.

Only layout whitespace is introduced. Original SVG pages, record IDs, and
source strings remain the source of truth for translation and verification.
"""
from __future__ import annotations

import html
import json
from pathlib import Path

WORK = Path(__file__).resolve().parents[1]


def esc(value):
    return html.escape(str(value), quote=True)


def number(value):
    return f'{value:.5f}'.rstrip('0').rstrip('.')


class ReadingRenderer:
    def __init__(self, records):
        self.structure = json.loads((WORK / 'flow/structure.json').read_text())
        self.pages = {p['page']: p for p in self.structure['pages']}
        self.records = {r['id']: r for r in records}
        self.details = {}
        for file in sorted((WORK / 'page-records').glob('page-*.json')):
            self.details.update({r['id']: r for r in json.loads(file.read_text())})
        self.ink = json.loads((WORK/'flow/ink-bounds.json').read_text())['records']
        self.line_sizes = {}
        for page in self.structure['pages']:
            for item in page['items']:
                for line in item.get('lines', []):
                    for identifier in line['source_ids']:
                        self.line_sizes[identifier] = line['font_size']
        self.joiners = []

    def span(self, identifier):
        record = self.records[identifier]
        details = self.details.get(identifier, {})
        if record['kind'] == 'symbol':
            x0,y0,x1,y1 = self.ink[identifier]
            # Preserve a little space for antialiasing around the original mask.
            x0-=.15; y0-=.15; x1+=.15; y1+=.15
            size=max(4, self.line_sizes.get(identifier, 9.96))
            width=(x1-x0)/size; height=(y1-y0)/size
            baseline=(record['origin'][1]-y1)/size
            return (f'<span class="flow-text flow-symbol" data-source-id="{esc(identifier)}" translate="no">'
                    f'<svg class="flow-symbol-svg" xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
                    f'viewBox="{number(x0)} {number(y0)} {number(x1-x0)} {number(y1-y0)}" '
                    f'style="width:{width:.6f}em;height:{height:.6f}em;vertical-align:{baseline:.6f}em" aria-hidden="true" translate="no">'
                    f'<use href="#{esc(identifier)}" xlink:href="#{esc(identifier)}"/></svg>'
                    f'<span class="flow-symbol-source">{html.escape(record["source_text"])}</span></span>')
        font = details.get('font', '')
        classes = ['flow-text']
        if 'Bold' in font:
            classes.append('flow-bold')
        if 'Italic' in font or 'Oblique' in font:
            classes.append('flow-italic')
        if 'Courier' in font:
            classes.append('flow-code')
        return (f'<span class="{" ".join(classes)}" data-source-id="{esc(identifier)}" '
                f'translate="yes">{html.escape(record["source_text"])}</span>')

    def inline(self, identifiers):
        result = []
        previous = None
        for identifier in identifiers:
            record = self.records[identifier]
            details = self.details.get(identifier, {})
            if previous is not None:
                left = self.records[previous]
                old = self.details.get(previous, {})
                if (left['source_text'] and record['source_text']
                    and not left['source_text'][-1].isspace()
                    and not record['source_text'][0].isspace()
                    and old.get('line') != details.get('line')
                    and record['bbox'][0] - left['bbox'][2] > .75):
                    result.append(' ')
                    self.joiners.append({'after': previous, 'before': identifier,
                                         'value': ' ', 'reason': 'separate-source-lines-on-one-baseline'})
            result.append(self.span(identifier))
            previous = identifier
        return ''.join(result)

    def lines(self, item):
        result = []
        previous = None
        for line in item['lines']:
            ids = line['source_ids']
            if not ids:
                continue
            if previous is not None:
                left = self.records[previous]['source_text']
                right = self.records[ids[0]]['source_text']
                # Retain the original hyphen character. Do not guess whether
                # the publisher intended a compound or a discretionary break.
                joiner = '' if left.endswith(('-', '\u00ad')) else ' '
                if left[-1:].isspace() or right[:1].isspace():
                    joiner = ''
                result.append(joiner)
                self.joiners.append({'after': previous, 'before': ids[0],
                                     'value': joiner, 'reason': 'source-line-wrap'})
            result.append(self.inline(ids))
            previous = ids[-1]
        return ''.join(result)

    def boundary(self, page, label):
        p = self.pages[page]
        parts = [f'<header class="page-boundary"><span class="page-label" lang="ja" translate="no">{esc(label)}</span>']
        if p['running_header_ids']:
            parts.append('<span class="running-header">' + self.inline(p['running_header_ids']) + '</span>')
        if p['page_number_ids']:
            parts.append('<span class="page-number" title="原本のページ表記">' + self.inline(p['page_number_ids']) + '</span>')
        parts.append('</header>')
        return ''.join(parts)

    def content(self, page):
        p = self.pages[page]
        parts = ['<div class="flow-content" translate="yes">']
        for index,item in enumerate(p['items']):
            kind = item['kind']
            identifier = item['id']
            if kind == 'figure':
                x0, y0, x1, y1 = item['crop_bbox']
                width, height = x1-x0, y1-y0
                extra = ' flow-cover' if page == 1 else (' flow-rule' if height < 8 else '')
                fragment = not item['graphic_ids'] and height < 40
                if fragment:
                    extra += ' flow-text-fragment'
                    if 458 <= page <= 463:
                        extra += ' flow-reference'
                desc = f'Original figure or table, PDF page {page}'
                relative_width=min(100, width / 360 * 100)
                figure_width=f'{relative_width:.6f}%'
                if fragment:
                    size=max(4, max((line['font_size'] for line in item['lines']),default=9.96))
                    figure_width=f'{width/size:.6f}em'
                parts.append(f'<figure class="flow-figure-wrap{extra}" id="{esc(identifier)}" style="--figure-width:{figure_width}">'
                    f'<svg class="flow-figure" xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
                    f'data-page="{page}" data-item-id="{esc(identifier)}" data-source-ids="{esc(" ".join(item["source_ids"]))}" '
                    f'viewBox="{number(x0)} {number(y0)} {number(width)} {number(height)}" width="{number(width)}" height="{number(height)}" '
                    f'preserveAspectRatio="xMidYMid meet" role="img" aria-label="{esc(desc)}" translate="no">'
                    f'<use href="#source-svg-{page:04}" xlink:href="#source-svg-{page:04}" '
                    f'x="0" y="0" width="{p["width"]:g}" height="{p["height"]:g}"/>'
                    '</svg></figure>')
            else:
                tag = f'h{min(4, int(item.get("level", 1))+1)}' if kind == 'heading' else 'p'
                classes = ['flow-'+kind]
                following = p['items'][index+1] if index+1 < len(p['items']) else None
                if (following and following['kind'] == 'figure' and not following['graphic_ids']
                    and following['crop_bbox'][3]-following['crop_bbox'][1] < 40):
                    classes.append('flow-before-fragment')
                if item.get('level') == 1:
                    classes.append('flow-chapter-title')
                    if ''.join(self.records[i]['source_text'] for i in item['source_ids']).strip().isdigit():
                        classes.append('flow-chapter-number')
                if item.get('reference_entry'):
                    classes.append('flow-reference')
                parts.append(f'<{tag} id="{esc(identifier)}" class="{" ".join(classes)}">{self.lines(item)}</{tag}>')
        parts.append('</div>')
        return ''.join(parts)

    def contents_navigation(self):
        links = []
        for page in self.structure['pages']:
            labels = []
            for item in page['items']:
                if item['kind'] == 'heading' and item.get('level') == 1:
                    text = ' '.join(line['text'] for line in item['lines']).strip()
                    if text and not text.isdigit():
                        labels.append(text)
            if labels:
                links.append(f'<a href="#page-{page["page"]:04}"><span>{esc(" · ".join(labels))}</span>'
                             f'<small>PDF {page["page"]}</small></a>')
        for page, label in [(6, 'Contents'), (464, 'Index')]:
            links.append(f'<a href="#page-{page:04}"><span>{label}</span><small>PDF {page}</small></a>')
        return '<details class="book-index"><summary>章へ移動</summary><nav aria-label="章への移動">' + ''.join(links) + '</nav></details>'

    def write_log(self, target):
        result = {'format': 'ck-book-reading-layout-v1',
                  'original_record_strings_unchanged': True,
                  'hyphens_removed': 0,
                  'layout_joiners': self.joiners,
                  'structure_totals': self.structure['totals']}
        Path(target).write_text(json.dumps(result, ensure_ascii=False, indent=2))

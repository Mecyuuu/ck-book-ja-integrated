#!/usr/bin/env python3
from pathlib import Path
import base64
import csv
import html
import json
import shutil

ROOT=Path(__file__).resolve().parents[1]
WORK=ROOT/'work'
OUT=ROOT/'output/ck-book-html'
V=OUT/'verification'


def load(path):return json.loads(Path(path).read_text())
def esc(x):return html.escape(str(x))


def main():
    for src,name in [
        (ROOT/'tmp/audit/image-verification.json','image-verification.json'),
        (ROOT/'tmp/audit/line-rasterization-experiment.json','line-rasterization-experiment.json'),
        (WORK/'fonts.json','font-manifest.json'),
        (WORK/'contact-review-a.json','contact-review-a.json'),
        (WORK/'contact-review-b.json','contact-review-b.json')]:shutil.copyfile(src,V/name)
    geometry=load(V/'geometry-verification.json');font=load(V/'font-verification.json')
    images=load(V/'image-verification.json');visual=load(V/'visual-verification.json')
    metadata=load(V/'html-verification.json');conversion=load(V/'conversion-audit.json')
    reading=load(V/'reading-structure.json')
    reading_check=load(V/'reading-ui-verification.json')
    structure_check=load(V/'reading-structure-verification.json')
    layout_check=load(V/'reading-layout-checks.json')
    reference_check=load(V/'reading-reference-render-checks.json')
    ui_check=load(V/'viewer-test-results.json')
    assert reading_check['passed'] and structure_check['passed']
    notes=load(V/'translation-text-notes.json')
    native={p['page']:p for p in conversion['pages']}
    gpages={p['page']:p for p in geometry['pages']}
    vpages={p['page']:p for p in visual['results']}
    ipages={p['page']:p for p in images['pages']}
    s=visual['summary']['source_svg_vs_editable_svg']
    d=visual['summary']['source_pdf_vs_editable_svg']
    style='''body{margin:0;background:#f3f5f7;color:#202833;font:15px/1.7 system-ui,-apple-system,"Noto Sans CJK JP",sans-serif}main{max-width:1080px;margin:24px auto;padding:32px;background:white;border:1px solid #d9dfe5}h1{font-size:27px;line-height:1.4;margin:0 0 12px}h2{margin:32px 0 10px;font-size:21px;border-bottom:2px solid #dce4eb;padding-bottom:6px}h3{font-size:17px;margin:24px 0 8px}p{margin:10px 0}table{border-collapse:collapse;width:100%;font-size:14px}th,td{border:1px solid #d6dde4;padding:7px 10px;text-align:left;vertical-align:top}th{background:#edf2f6}tr:nth-child(even)td{background:#fbfcfd}.status{padding:16px;background:#edf6f1;border-left:5px solid #2f7350}.limit{padding:16px;background:#fff4dd;border-left:5px solid #ab7522}.mono{font-family:monospace;overflow-wrap:anywhere}.small{font-size:13px;color:#506071}img{width:100%;height:auto;border:1px solid #dae1e8}.pass{color:#286348;font-weight:600}summary{cursor:pointer;font-weight:600}.scroll{overflow:auto}.pages{font-size:12px}.pages th{position:sticky;top:0}code{background:#f0f3f6;padding:1px 4px}@media print{body{background:white}main{border:0;margin:0;padding:0}.pages th{position:static}h2{break-after:avoid}tr{break-inside:avoid}}'''
    parts=['<!doctype html><html lang="ja"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>検証報告 — CommonKADS PDF → HTML</title><style>',style,'</style><main><h1>CommonKADS PDF → HTML<br>全472ページの検証報告</h1>',
    '<div class="status"><strong>全472ページの文字・図形・画像の構造検証は合格です。</strong><br>元PDFの全描画文字を照合し、ページ欠落、文字コードの取り違え、図形や画像のデータ欠落は検出していません。</div>',
    '<div class="limit"><strong>無条件の完全一致保証には達していません。</strong><br>罫線の濃さ・見かけの太さにはPDFとSVGの描画方式による差があります。画像内文字の未確定転記3領域と、全文を判読できない1領域が残っています。実ブラウザでの表示・操作確認も実施できていません。これらを合格扱いにはしていません。</div>',
    '<h2>1. 対象ファイル</h2><table><tr><th>入力</th><td>ck-book.pdf / 472ページ / 13,158,151 bytes</td></tr>',
    '<tr><th>入力 SHA-256</th><td class="mono">'+esc(geometry['source_pdf_sha256'])+'</td></tr>',
    '<tr><th>HTML</th><td>ck-book.html / '+f'{metadata["size_bytes"]:,}'+' bytes / 外部リソース不要</td></tr>',
    '<tr><th>HTML SHA-256</th><td class="mono">'+esc(metadata['sha256'])+'</td></tr>',
    '<tr><th>ページ番号</th><td>この報告ではPDFを先頭から数えた物理ページ番号を使います。PDF 18ページが本文の1ページです。原本の空白11ページも保持しています。</td></tr></table>',
    '<h2>2. 全件で確認した内容</h2><table><tr><th>検証対象</th><th>対象数</th><th>結果と判定範囲</th></tr>',
    '<tr><td>ページ</td><td>472 / 472</td><td class="pass">順序・寸法・欠落を照合、合格</td></tr>',
    '<tr><td>PDFに描画される文字</td><td>789,569個</td><td>文字コード・順序・描画位置を全件照合。元PDFの実空白2,418個を保持し、単語間の文字間隔から推定空白122,050個を補いました。</td></tr>',
    '<tr><td>通常文字の輪郭</td><td>639種類 / 788,977出現 / 10フォント</td><td>元PDFの描画輪郭と、埋込WOFFの輪郭コマンド・制御点を照合。各文字とフォントの対応も全件照合しました。</td></tr>',
    '<tr><td>特殊記号</td><td>32種類 / 592出現</td><td>通常抽出で文字化けするType3記号は元のbitmap maskを保持。意味に対応するUnicode表を目視作成し、全出現を照合しました。</td></tr>',
    '<tr><td>非文字の図形</td><td>path 4,544個 / rect 3,215個</td><td>形状、座標、変換、clip・maskの参照先を照合。文字との重なり順も保持しています。</td></tr>',
    '<tr><td>表紙・画面などの画像</td><td>23点</td><td class="pass">元PDFから復号したRGBA画素とHTML内PNGのRGBA画素が全点完全一致。配置と向きも照合しました。</td></tr>',
    '<tr><td>1px画像を使う表罫線</td><td>3,215個</td><td>元の不透明なマスク画素、座標、幅、配置を照合。境界の画素化による見た目の差は後述します。</td></tr>',
    '<tr><td>HTMLへの組み込み</td><td>SVG 472個 / 編集欄25,210個</td><td>検証済SVGがHTMLにそのまま入っていること、全原文が編集欄と対応すること、ID重複がないこと、10フォントの埋込バイトを確認しました。</td></tr>',
    '<tr><td>画像文字の翻訳用転記</td><td>921領域</td><td>23画像を目視確認して転記。原画像は変更していません。3領域は未確定、別の1領域は全文判読不能です。</td></tr></table>',
    '<p class="small">文字位置の数値差は最大0.00007 pt、判定許容差0.0001 ptです。WOFFの輪郭制御点はCFF形式で量子化され、差は最大0.00012344 / 1,000 em（約0.00000012344 em）です。画像・罫線の配置数値差は最大0.00004828125 ptです。これらは数値表記・保存精度に起因する差として実測値を残しています。</p>',
    '<h2>3. 全ページの描画比較</h2><p>PyMuPDF '+esc(visual['pdf_renderer'].split()[-1])+'で元PDFを描画し、Inkscape 1.4で元輪郭SVGと編集可能なSVGを描画しました。すべて144 dpi相当、元PDF座標の2倍の解像度で比較しています。次の2種類の比較を区別しています。</p>',
    '<table><tr><th>比較</th><th>全ページ平均の平均絶対差</th><th>ページ別平均絶対差の最大値</th></tr>',
    f'<tr><td>同じSVG描画器：元文字輪郭SVG → 編集可能SVG</td><td>{s["average_mean_abs"]:.6f} / 255</td><td>{s["max_mean_abs"]:.6f} / 255</td></tr>',
    f'<tr><td>異なる描画器：元PDF → 編集可能SVG</td><td>{d["average_mean_abs"]:.6f} / 255</td><td>{d["max_mean_abs"]:.6f} / 255</td></tr></table>',
    '<p>白い余白も含む画素値の平均です。この数値を「一致率」や「文字の正解率」とは扱いません。同じSVG描画器での比較では、64階調を超える差がある画素の割合は、最も多いページでも約0.0001032%です。一方、PDF描画器とSVG描画器の比較では、表罫線などに目で分かる差があります。</p>',
    '<h3>具体的な差：PDF 66ページの罫線</h3><p>この表の線は、元PDFで1×1ピクセルの不透明画像マスクを幅335.52 pt・厚さ0.48 ptへ拡大して描いています。HTML/SVGでも同じ座標・同じ幅・同じマスク画素を保持しています。ただし、画像マスクと図形の境界を平滑化する方式が異なるため、SVGの線は細く淡く見えます。これを文字だけのアンチエイリアス差とは説明していません。</p>',
    '<table><tr><th>同じ横罫線の2画素（0=黒、255=白）</th><th>灰度</th></tr><tr><td>元PDF / PyMuPDF</td><td>0, 0</td></tr><tr><td>元輪郭SVG / Inkscape</td><td>144, 231</td></tr><tr><td>編集可能SVG / Inkscape</td><td>144, 231</td></tr></table>',
    '<p class="small">下の比較は左が元PDF、右が編集可能SVGです。同じ領域を同じ倍率で示しています。</p>',
    '<img alt="PDF 66ページ：元PDFと編集可能SVGの表罫線の見え方の比較" src="data:image/png;base64,'+base64.b64encode((ROOT/'tmp/inspection/comparison-66.png').read_bytes()).decode()+'">',
    '<h2>4. 未確定の画像内文字</h2><p>以下の候補は画像の低解像度・切れのために確定できません。元画像は全画素を保持しています。候補文字列を正解として保証しません。</p>',
    '<table><tr><th>PDFページ</th><th>転記または領域</th><th>制約</th></tr><tr><td>12</td><td>CommonKADS logo design: Jarke J. van Wijk</td><td>小さな人名部分の判読が不確実です。</td></tr><tr><td>12</td><td>Page maintenance by ISLA</td><td>小さな組織略称の判読が不確実です。</td></tr><tr><td>329</td><td>pointer to _system</td><td>元画面の右端が切れています。</td></tr><tr><td>329</td><td>画面下端の次のプロパティ行</td><td>上端数ピクセルしか残っておらず、全文を判読できません。推測の文字列は追加していません。</td></tr></table>',
    '<p>このほか、原画像で省略・重なり・切れがある15領域の注記をverification/translation-text-notes.jsonに記録しています。見えない続きは補完していません。OCRの矩形は行・ラベルの概略範囲であり、字形単位の精密な消去マスクではありません。</p>',
    '<h2>5. 翻訳と編集について</h2><p>通常の本文・図表ラベル23,697領域をSVGの文字として保持し、画像内文字921領域は通常HTMLの編集欄に収録しています。特殊記号592領域は形状を保つため読み取り専用です。ページ下の翻訳欄を編集するか、translations.jsonのtranslationを変更して読み込むと表示へ反映されます。nullは未変更、空文字列は明示的な削除です。</p>',
    '<p>翻訳用のJSONとCSVには安定したIDと元の文言があります。CSVは外部での翻訳作業用で、HTMLの読み込み操作はJSONに対応します。source-text.txtには全472ページの本文・図表ラベルと画像文字を収録し、合字と目視確認済みのアクセント・合成記号を論理Unicodeに正規化しています。全変更ログを逆適用すると、元の抽出行を復元できます。</p>',
    '<p>翻訳後は原文の幅に合わせて文字を縮小します。長い訳文が読みにくくなる場合があります。画像文字は原画像を保持したまま上に訳文を重ねるため、背景や罫線を一部覆う可能性があります。原文へ戻す操作で元の表示へ戻せます。構造一致の検証は未翻訳の原文状態について行いました。</p>',
    '<h2>6. 実施できた動作確認と制約</h2><p>HTMLの静的検査、JavaScriptの構文確認、Nodeによる8群の模擬DOM検証を実施しました。原文の完全復元、JSONの照合・未変更・削除、画像訳文の重ね書きと回転、特殊記号の保護、保存用原文データの往復を確認しています。</p>',
    '<p><strong>実ブラウザでの表示・操作確認は未実施です。</strong>環境には実行可能なローカルChromiumがなく、ブラウザへのローカルファイル表示はセキュリティポリシーにより拒否されました。その制限を迂回せず、ローカルのSVG描画器で全ページを確認しました。すべてのブラウザでのフォント読込や操作の成功を、この検証から保証することはできません。</p>',
    '<p>全472ページを24枚の縮小コンタクトシートで目視し、ページ欠落、予期しない黒い四角、極端な配置ずれ、図表の大きな消失は検出しませんでした。空白ページと一部の図表は原PDF・変換後の個別画像でも照合しました。これは全文の一文字ずつを人が読み合わせた検査ではありません。</p>',
    '<h2>7. 再検証</h2><p>ZIPには元PDF、全ページのSVG、フォント、検証結果JSON、翻訳データ、再検証スクリプトを含めています。展開したフォルダーで必要なPythonパッケージを用意し、<code>python3 scripts/recheck.py</code>を実行すると、納品HTMLに含まれるSVGと元PDFを再照合できます。依存パッケージはscripts/requirements.txtにあります。</p>',
    '<p class="small">SHA-256はファイルの同一性を確認するための値です。ファイル内容の意味の正しさを、ハッシュだけで保証しているわけではありません。</p>',
    '<h2>8. ページ別の検証記録</h2><p class="small">「構造」は文字・図形・描画順の全件照合です。「SVG差」「PDF差」は平均絶対画素差（0〜255）。空白ページを含め、全472ページを掲載しています。</p><div class="scroll"><table class="pages"><tr><th>PDF</th><th>本文</th><th>描画文字</th><th>図形オブジェクト</th><th>通常画像</th><th>構造</th><th>SVG差</th><th>PDF差</th><th>注記</th></tr>'
    ]
    totals=reading['totals']
    update='''<h2>今回の更新：連続して読む表示</h2>
<p>標準表示を、PDFの紙面を並べる形式から、画面幅に合わせて本文が折り返すHTMLへ変更しました。紙の上下余白・枠・影・強制改ページをなくし、元のページ位置は薄い破線とPDFページ番号で確認できます。原本の配置へ戻す表示も残しています。</p>
<p>見出しと段落の間隔を整え、本文は広い画面で19px、狭い画面で17pxを基準にしました。章移動、ページ指定、表示倍率を上部へまとめ、翻訳・保存は必要なときに開く操作欄へ移しています。図の拡大時は図の枠内を横スクロールできます。</p>
<table><tr><th>更新後の再検証</th><th>結果</th></tr>
<tr><td>元ページのSVG</td><td>472 / 472。図から参照するためのroot ID追加だけを除外すると、前版の検証済SVGと全バイト一致します。</td></tr>
<tr><td>原文・翻訳用ID・編集欄</td><td>25,210 / 25,210。元の文字列を変えず、本文または図に一度ずつ対応付けています。元の翻訳JSONとの互換性を保持しています。</td></tr>
<tr><td>読みやすいHTML</td><td>'''+f'{totals["paragraph"]:,}段落、{totals["heading"]:,}見出し、{totals["caption"]:,}キャプション'+'''。見出しや本文の太字・斜体を保持し、PDFの行末改行だけをレイアウト用の空白へ変えています。行末ハイフンは推測で削除していません。</td></tr>
<tr><td>図表・コード等の元配置</td><td>'''+f'{totals["figure"]:,}領域'+'''。元SVGを参照して表示し、形状・線幅・画像・文字の重なり順を保持します。本文中の特殊記号も元のマスクを参照しています。</td></tr>
<tr><td>切り出し境界</td><td>全7,275図形・画像オブジェクトと所属文字の実輪郭／マスクを包含。別の本文に属する文字の断片が図の端へ混入する箇所は0件です。字形の計算はWOFFとOTFを用いる別実装で照合しました。</td></tr>
<tr><td>SVG参照表示の描画比較</td><td>図6件と本文中の特殊記号7件をInkscapeで描画し、元SVGの直接切り出しと参照表示を比較しました。13件すべてで画素差0でした。これはローカルSVG描画器の検査です。</td></tr>
<tr><td>表示・編集・保存</td><td>'''+str(ui_check['test_groups'])+'''グループのNode模擬DOM検証で合格。本文と原本表示の翻訳同期、原文復元、JSON、HTML保存時の表示モードと特殊記号の保持を確認しました。</td></tr>
<tr><td>HTMLレイアウトの描画</td><td>ローカルのWeasyPrintで、960pxと390pxの幅を含む'''+str(len(layout_check['cases']))+'''ケースを描画。標準倍率で本文・図の枠が横にはみ出す箇所は検出していません。章、図表、画面例、参考文献の代表画像を目視確認しました。</td></tr></table>
<p class="small">WeasyPrintによる描画は、実ブラウザ試験ではありません。この描画器が別SVGへの参照を解決しないため、確認用HTMLに限って元SVGの定義を図の中へ展開し、狭い画面のCSSを明示適用しています。納品HTMLの参照方式をブラウザ上で実行して確認したものではありません。元の全472ページの検証結果と、今回の本文再配置の検証結果を分けて記録しています。</p>
'''
    parts.insert(next(i for i,p in enumerate(parts) if p.startswith('<h2>1. 対象ファイル')),update)
    rows=[]
    for pn in range(1,473):
        n=native[pn];g=gpages[pn];v=vpages[pn];i=ipages[pn]
        note='原本の空白ページ' if n['blank'] else ('画像文字の未確定領域' if pn in [12,329] else '')
        row=[pn,str(pn-17) if pn>=18 else '前付',n['total_source_glyphs'],n['drawing_objects'],i['ordinary_images'],
             'PASS' if g['passed'] else 'FAIL',v['source_svg_vs_editable_svg']['mean_abs_0_255'],v['source_pdf_vs_editable_svg']['mean_abs_0_255'],note]
        rows.append(row)
        parts.append('<tr>'+''.join('<td>'+esc(f'{x:.6f}' if isinstance(x,float) else x)+'</td>' for x in row)+'</tr>')
    parts.append('</table></div></main></html>')
    report=''.join(parts)
    report=report.replace('Nodeによる8群の模擬DOM検証',f'Nodeによる{ui_check["test_groups"]}群の模擬DOM検証')
    report=report.replace('翻訳後は原文の幅に合わせて文字を縮小します。長い訳文が読みにくくなる場合があります。',
        '読みやすい表示の本文は訳文の長さに応じて折り返します。図中と原本レイアウトでは原文の幅に合わせて文字を縮小するため、長い訳文が読みにくくなる場合があります。')
    report=report.replace('SVG 472個 / 編集欄25,210個','元SVG 472個 / 編集欄25,210個')
    report=report.replace('検証済SVGがHTMLにそのまま入っていること','参照用root IDだけを加えた検証済SVGがHTMLに入っていること')
    (OUT/'verification-report.html').write_text(report)
    with (V/'pages.csv').open('w',newline='',encoding='utf-8-sig') as f:
        writer=csv.writer(f);writer.writerow(['pdf_page','printed_page','source_glyphs','drawing_objects','ordinary_images','structure','svg_mae','pdf_mae','note']);writer.writerows(rows)
    readme='''CommonKADS 全472ページ・翻訳用HTML

最初に ck-book.html をブラウザで開いてください。画像・フォントを内蔵した単一HTMLで、外部通信は行いません。

翻訳・編集
各ページの「翻訳用テキスト・編集」を開き、文字を変更するとSVGに反映します。
「JSONを書き出す」→ translation を編集 →「JSONを読み込む」で一括反映できます。
translation: null は未変更、空文字列は削除です。source_text と id は変えないでください。
元PDFとの照合用に特殊記号は読み取り専用です。
変更を残すには「編集後のHTMLを保存」またはJSONの書き出しを使ってください。
ブラウザを閉じるだけでは編集は保存されません。

ファイル
ck-book.html              全472ページのHTML。単独で使用可能です。
source.pdf                 入力PDFそのものです。
pages/                     472ページの編集可能SVG。隣のfonts/と一緒に保管してください。
fonts/                     元の描画輪郭から作成した10個のWOFFフォントです。
translations.json          25,210領域の翻訳用データ。HTMLに読み込みできます。
translations.csv           外部作業用の同じ原文一覧。HTMLはCSVを直接読み込みません。
source-text.txt            全本文・図表ラベル・画像内文字の翻訳用原文です。
verification-report.html   全ページの検証報告と具体的な制約です。
verification/              ページ別検証、画像画素照合、正規化ログ、OCRの注記です。
scripts/recheck.py         納品HTMLと元PDFの構造を再検証します。

検証範囲
472/472ページ、789,569描画文字、図形・画像・重なり順を照合しました。
23通常画像の復号RGBA画素は元PDFと完全一致しています。
文字位置の許容差は0.0001 pt（最大実測0.00007 pt）です。

無条件の完全一致は保証していません。
表罫線を構成する1px画像マスクの境界画素化が異なり、PDFとSVGでは線の濃さ・見かけの太さに差があります。
画像内文字の未確定転記3領域（PDF12ページの2件、329ページの1件）と、329ページ下端の判読不能1領域が残ります。
原画像は全画素を保持しています。不明な続きを推測していません。
実ブラウザの表示・操作検証は実行環境の制約により未実施です。
静的HTML検査、Node模擬DOM検証、全ページのSVG描画比較は実施済みです。

翻訳後の表示
長い訳文は元の幅に合わせて縮小されます。画像上の訳文は周囲の背景や罫線を一部覆う場合があります。
構造一致の検証対象は、翻訳を加える前の原文の状態です。
source-text.txtは行末ハイフン、セル間改行、ページをまたぐ文を自動結合していません。
合字・確認済みアクセント・©・≠だけを正規化し、全変更を記録しています。

再検証
Python 3とscripts/requirements.txtのパッケージを用意し、展開したフォルダーで次を実行します。
python3 scripts/recheck.py
再検証はスクリプトやHTMLから外部に通信しません。
'''
    readme=readme.replace('翻訳・編集\n','表示\n標準は「読みやすい表示」です。本文が画面幅に合わせて折り返し、薄い破線でPDFの元ページ位置を示します。\n「原本レイアウト」で元のページ配置へ切り替えられます。章移動とPDFページ指定も使えます。\n「文字・図」で倍率を変えられます。拡大した図は枠の中で横スクロールできます。\n原本の空白ページは、標準表示ではページ番号の境界だけを残しています。\n\n翻訳・編集\n',1)
    readme=readme.replace('文字を変更するとSVGに反映します。','文字を変更すると本文と元SVGへ反映します。\n読みやすい表示では、上部の「翻訳・保存」から該当ページの編集欄を開けます。')
    readme=readme.replace('長い訳文は元の幅に合わせて縮小されます。','本文の段落は訳文の長さに応じて折り返します。図中と原本レイアウトの長い訳文は元の幅に合わせて縮小されます。')
    readme+='\n今回の再配置の記録\nverification/reading-structure.json は本文・図・柱・ページ番号の全ID対応と図の表示範囲です。\nverification/reading-layout-log.json はレイアウトのために追加した空白の記録です。元のsource_textは変更していません。\nverification/reading-ui-verification.json と reading-structure-verification.json は全472ページの再配置検証です。\nverification/reading-layout-checks.json はローカルHTML描画の範囲と制約です。\n本文中の特殊記号は元マスクを参照し、対応Unicodeも保持します。\n'
    (OUT/'README-ja.txt').write_text(readme)
    print(json.dumps({'report_bytes':(OUT/'verification-report.html').stat().st_size,'page_rows':len(rows),'source_sha256':geometry['source_pdf_sha256']},ensure_ascii=False))


if __name__=='__main__':main()

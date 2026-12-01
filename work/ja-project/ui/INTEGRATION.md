# 統合リーダーの組み込み仕様

実装: `viewer.js`（外部依存なし）と `viewer.css`。既存英語リーダーの JS/CSS は同時に読み込まないでください。元のフォント `@font-face` と `CKJapanese` の埋込定義は引き続き必要です。

## 必須データ

1. `<script type="application/json" id="book-data">` — 検証済み原文 record 25,210 件。前版と同一の内容。
2. `<script type="application/json" id="translation-data">` — 下記データ。
3. `<script type="application/octet-stream" id="source-pdf-data">` — 元 PDF バイトの base64。空白は許容。初期表示ではデコードせず、PDF 表示・保存操作時だけ Blob URL を作ります。
4. 全ページの原文 SVG: `<svg id="source-svg-0001" class="page-svg" data-page="1" ...>` ～ 472。root ID 以外の原文 SVG は不変です。`#source-svg-pool` または `.source-svg-pool` の中へまとめられます。CSS で幅高ゼロの領域へ置き、display:none / visibility:hidden は使用しません。

```json
{
  "format": "ck-book-ja-v1",
  "source_sha256": "元 PDF の SHA-256",
  "pages": 472,
  "page_labels": {"18": "1", "19": "2"},
  "units": [
    {
      "id": "u0018-008", "page": 18, "page_end": 18, "pages": [18],
      "kind": "paragraph", "item_id": "p0018-flow-005", "figure_id": null,
      "source_ids": ["p0018-t0015"], "en": "English source", "ja": "日本語訳",
      "bbox": [143.7, 420.0, 501.0, 457.0], "font_size": 9.96,
      "protected": false, "uncertain": false, "review_status": "proofread"
    }
  ],
  "chapters": [{"id":"chapter-1", "page":18, "title_ja":"第1章　知識の価値", "title_en":"Prologue: The Value of Knowledge"}],
  "glossary": {"entries": [{"en":"knowledge model", "ja":"知識モデル", "definition_ja":"…", "source_pdf_pages":[102]}]}
}
```

`units.json` の既存 schema (`printed_page`, `raw_records`, `continuation_*` 等) はそのまま追加できます。`source_text` は `en` がない場合だけ使用します。`protected:true` の項目は原表記を維持し、編集・日本語 SVG 差替の対象外です。

## 本文 DOM

初期 `<body data-reading-mode="ja" data-reference-open="false">` としてください。
1 つのメイン領域 (`<main id="reader-main">` **または** `<main id="book-pages">`) を使います。両 ID を親子で併用すると幅と padding が二重になるため避けてください。

```html
<main id="reader-main">
  <header class="book-introduction" id="reader-top">…</header>
  <section class="book-page" id="page-0018" data-page="18" data-printed-page="1">
    <header class="page-boundary">
      <span class="page-label">PDF 18 / 472 · 原本 1</span>
      <span class="running-header">…</span>
    </header>
    <div class="translation-unit prose-unit" id="u0018-008" data-unit-id="u0018-008">
      <p class="unit-ja" lang="ja" translate="no">日本語訳</p>
      <p class="unit-en" lang="en" translate="no">English source</p>
      <div class="unit-tools" translate="no">
        <button data-reader-action="compare-unit" data-unit-id="u0018-008">原本を確認</button>
        <button data-reader-action="unit-details" data-unit-id="u0018-008">訳文と原文</button>
      </div>
    </div>
  </section>
</main>
```

- 見出し: `prose-unit heading-unit` と `data-level="1|2|3"`。`.unit-ja` と `.unit-en` は `h2/h3/h4` でも使用できます。
- キャプション: `prose-unit caption-unit`。
- 書誌: `prose-unit reference-unit`。
- コード: `prose-unit code-unit`。内容は HTML エスケープし、原文を保持します。
- 空白ページ: `book-page is-blank`。境界のみ表示。
- 柱とページ番号の unit も `data-unit-id` 対応は必要です。通常の段落の大きさにせず、`page-boundary` 内の要素に `.translation-unit` / `.unit-ja` / `.unit-en` を付けて保持できます。
- 9499 個の unit それぞれにつき `.translation-unit[data-unit-id]` を **一つだけ**作成してください。figure の中にも同じ ID を重複表示しないでください。日本語 SVG 上には `data-ja-unit` だけが付きます。
- ページをまたぐ段落は開始ページの unit とし、データの `pages` / `page_end` を保持します。照合表示は対応する PDF 範囲を示します。

## 図と図中ラベル

```html
<figure class="bilingual-figure" id="p0018-flow-004" data-figure-id="p0018-flow-004" data-page="18">
  <div class="figure-viewport">
    <svg class="figure-svg" data-page="18" viewBox="166.948 264.232 312.28 125.56" ...>
      <use href="#source-svg-0018" width="612" height="792"/>
    </svg>
  </div>
  <div class="figure-toolbar"><span class="figure-language-label">図内：日本語</span><span>長いラベルは一覧で全文を確認できます</span></div>
  <details class="figure-labels">
    <summary>図の日本語ラベルと原文</summary>
    <table><thead><tr><th>日本語</th><th>英語原文</th></tr></thead><tbody>
      <tr class="translation-unit figure-label-unit" id="u0018-003" data-unit-id="u0018-003">
        <td class="unit-ja" lang="ja" translate="no">この章の要点</td>
        <td class="unit-en" lang="en" translate="no">Key points of this chapter:</td>
      </tr>
    </tbody></table>
  </details>
</figure>
```

全訳文は表に保持します。省略の可能性があるのは図内の描画だけです。日本語 SVG 表示コピーは近傍ページだけ遅延生成し、通常 10 ページ以内のキャッシュに制限します。元の `source-svg-*` は一切変更しません。SVG の画面上の最小幅を字の大きさから計算し、図中の日本語が 12 CSS px 未満にならないように図枠内の横スクロールを使います。

日本語ラベルの元 source IDs は、単位ごとの `bbox` / `font_size` / `rotation` を使って差替します。原本コード・図形 path・画像は保持し、OCR の訳文だけは元画像の上に背景と文字を重ねます。不確定転記は `uncertain:true` とし、表に `.uncertain-badge` を表示してください。

## 自動生成する UI

次は JS が作るため、assembler 側に置く必要はありません。

- `#reader-toolbar`: 日本語/対訳/英語、ページ移動、章移動、検索、図の言語、文字サイズ、保存・編集。
- `#reference-panel`: 読書位置に追従/固定できる原本 SVG / 元 PDF パネル。
- `#reader-search-results`, `#glossary-dialog`, `#unit-dialog`。
- `#translated-svg-pool`: 一時的な日本語 SVG コピー。保存 HTML には含めず、読込時に再生成。

元PDFはiframeのブラウザ内蔵PDFビューアへ渡します。内蔵PDF表示が使えない環境でも「PDFを別タブで開く」「元PDFを保存」と原本SVG表示を残します。PDFをスクロールして本文へ逆同期する機能はありません。同期は「本文に追従」の一方向です。

## 検証用 API

ブラウザ初期化後の `window.CKBookReader.audit()` は unit 件数、表示 DOM 件数、欠落 unit ID、原本 SVG ページ数を返します。Node では `require('./viewer.js')` が純粋関数を公開し、DOM なしで入力照合・ラベルレイアウト・参照 ID 変換をテストできます。

この実装の検証は合成 DOM と静的検査を中心とし、実ブラウザ試験とは区別してください。既存環境のブラウザ制限を回避する経路は使いません。

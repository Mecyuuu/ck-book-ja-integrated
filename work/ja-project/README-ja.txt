CommonKADS 日本語・英語・元PDF 統合版
===================================

1. 読む

ZIPを展開し、output/ck-book-ja/ck-book.htmlをブラウザで開いてください。
このHTMLは日本語・英語、元PDF、原SVG、表示用フォントを内蔵しています。
読むためのPython、Node、ネットワーク接続は不要です。

「日本語」「対訳」「英語」で読み方を切り替えられます。
「原本」で元の英語配置やPDFを確認できます。元のページ位置は薄い区切りで
示し、本文は一続きの読み物として表示します。目次には対応する本文への
移動ボタンがあり、索引のページ番号にも参照先があります。
図の長いラベルは「図の日本語ラベルと原文」に全文を残しています。
用語集では日本語訳、定義、関連する上位・下位概念を確認できます。

完成時の検証結果と全472ページの照合索引は、
output/ck-book-ja/verification-report.htmlをご覧ください。
構造化データはoutput/ck-book-ja/translation-data.jsonです。
検証記録内の証跡・原PDF・READMEへの相対リンクは、ZIPを展開した構成で機能します。
統合HTML本体は単一ファイルだけでも読めます。

2. 訳文を編集する

統合ページの編集機能で日本語を変更し、HTMLを保存できます。
編集するとその単位は利用者編集として扱われ、元の校正完了状態とは区別します。
原文、元SVG、PDFを残したまま保存し、図のラベルは編集後の日本語から生成します。
利用者が編集したHTMLには、配布時のSHAや検証結果をそのまま適用できません。

継続して翻訳を管理する場合は、work/ja-project以下のデータと生成コードを
使用してください。corpusとtranslations/finalは原文・校正履歴です。
承認後の表記補正はworkflow/translation-corrections.jsonを通して適用します。
この補正層は、固定した提案、独立SOURCE、独立FINALの内容・SHA・担当者・対象ID
が一致する場合にだけ再生成できます。既存receiptの承認を別の変更へ転用しないでください。

3. 検証が示すこと

全472ページ・9,499単位について、初訳、別担当の原文照合・修正、さらに別担当の
再校正を記録しています。159単位の追加補正、547語と514本の概念関係、目次139件、
印刷ページの参照先464件、全471ページ境界についても証跡があります。
序文ixはPDF10への参照先です。PDF10にixが印字されているとは扱いません。

原PDF・原SVGの保持、単位の網羅性、図形不変、フォント輪郭の領域、罫線との接近候補、
NodeとLinkeDOMによる操作、WeasyPrintによる全ページの静的レイアウトを検査しました。
各検査は同じ完成HTMLまたはそこに埋め込まれた同一viewerのSHAに結び付いています。

ライブブラウザでの描画、ネイティブPDFビューア、実機のタッチ操作は実行していません。
DOM模擬実行と静的レイアウトは、すべてのブラウザの挙動を保証するものではありません。
WeasyPrintではマスク付きSVGを繰り返すと箇条書きに残像が出る例があります。
同一SVGをInkscapeでも描画し、4点の原箇条書きに重複記号がないことを確認しています。
意味の正確さは原文照合・再校正で確認したもので、ハッシュ一致だけで意味を保証する
ものではありません。PDF12の小さな人名・組織略号、PDF329の右端が欠けた型名の
3単位には判読の不確実性を残しています。PDF329の画像下端にも判読不能な領域があり、
読めない文字を推定して補っていません。詳細は検証記録と本文の注記にあります。
原書内の表記や参照先に関する疑義も8件あり、原文と注記を保持しています。
原資料側に残る記録は計12単位です。著者の意図を推定した訂正は行っていません。

4. 配布ZIPの完全性を確認する

以下のコマンドはZIPの展開先のルートから実行してください。ZIPの全ファイルの
SHA-256、CRC、パス、必須ファイル、472原SVG、各段階40個の翻訳packetを検査します。
ZIP本体の場所は、実際の保存先へ置き換えてください。

    python3 work/ja-project/verify_bundle.py /path/to/ck-book-ja-integrated.zip

bundle-manifest.jsonは、自己参照を避けるため自身を除く全メンバーのSHAを記録します。
ZIP全体のSHAは、配布時の検証結果と
ck-book-ja-integrated.zip.sha256に記録します。

5. 再生成の環境

Python 3.12、Node 24、Linuxで確認しました。Python依存はrequirements.txt、
DOM模擬実行用のNode依存はui/test-deps/package.jsonとpackage-lock.jsonに固定しています。
インストール済みライブラリやnode_modulesはZIPに含めていません。

    python3 -m venv .venv
    . .venv/bin/activate
    python3 -m pip install -r work/ja-project/requirements.txt
    npm ci --prefix work/ja-project/ui/test-deps

WeasyPrintに必要なPango等のシステムライブラリが必要です。フォント再生成には、
次の位置にNoto Sans CJK Regular/BoldとDejaVu Sansが必要です。

    /usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc
    /usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc
    /usr/share/fonts/truetype/dejavu/DejaVuSans.ttf

配布HTMLには実際に使用したフォントを内蔵し、生成済みの日本語サブセットは
output/ck-book-ja/fontsにも保存しています。原版の10フォントは
output/ck-book-html/fontsです。フォントや描画ライブラリを変更すると、HTMLや
描画結果のSHAは変わり得ます。その場合は改めて最終検査と目視確認が必要です。

6. 再生成・再検査の順序

展開した元のwork/ja-project、work/flow、upload、outputの相対構造を維持してください。
不要な過去snapshotやインストール済み依存は除き、元PDF、原SVG、基準JSON、
全訳packet、receipt、用語基準、workflowと必要な画像証跡を収録しています。

    python3 work/ja-project/corpus/validate_corpus.py
    python3 work/ja-project/standards/finalize_glossary.py --check-only
    python3 work/ja-project/finalize_translation_corrections.py --check-only
    python3 work/ja-project/build_integrated.py --skip-fonts
    python3 work/ja-project/verify_integrated.py --html output/ck-book-ja/ck-book.html
    node work/ja-project/ui/test-viewer.cjs
    CK_SAVE_ALL_SVG=1 node work/ja-project/ui/test-full-document.cjs output/ck-book-ja/ck-book.html
    node work/ja-project/ui/test-display-groups.cjs output/ck-book-ja/ck-book.html
    python3 work/ja-project/verify_label_bounds.py --html output/ck-book-ja/ck-book.html
    python3 work/ja-project/verify_label_rules.py --html output/ck-book-ja/ck-book.html
    python3 work/ja-project/render_checks.py --html output/ck-book-ja/ck-book.html
    python3 work/ja-project/render_all_flow.py --html output/ck-book-ja/ck-book.html --width 390 --mode ja
    python3 work/ja-project/render_all_flow.py --html output/ck-book-ja/ck-book.html --width 960 --mode ja
    python3 work/ja-project/render_all_flow.py --html output/ck-book-ja/ck-book.html --width 1280 --mode parallel

全ページDOM検査で、再生成可能なtranslated-svg-samplesが生成されます。
この派生SVG一式は配布ZIPから省いています。
罫線候補が変化した場合、既存の目視判定を自動で承認し直すことはできません。
新しい候補・画像を確認し、同じ最終HTML SHAに結び付いたレビューが必要です。
最終目視記録はreviews/global/restore-final-visual-review.jsonです。

すべての最終検査と必要なレビューがそろった後に、次を実行します。

    python3 work/ja-project/make_report.py
    python3 work/ja-project/make_report.py --check-only
    python3 work/ja-project/package_delivery.py
    python3 work/ja-project/verify_bundle.py output/ck-book-ja-integrated.zip

make_report.pyはpreview、異なるHTMLの検査、FAIL、未判定の罫線候補、
校正記録の不一致、最終目視記録の欠損を検出すると、配布用レポートを生成しません。

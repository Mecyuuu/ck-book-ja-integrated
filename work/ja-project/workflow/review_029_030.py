"""Apply independently read source-review corrections for PDF337–360 only."""
import copy
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AGENT = "/root/review_029_030"
BATCHES = ("337-348", "349-360")


def read(relative):
    return json.loads((ROOT / relative).read_text())


def sha(relative):
    return hashlib.sha256((ROOT / relative).read_bytes()).hexdigest()


def write(relative, obj):
    (ROOT / relative).write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n")


packets = {n: read(f"corpus/packets/pages-{n}-compact.json") for n in BATCHES}
drafts = {n: read(f"translations/draft/pp{n}.json") for n in BATCHES}
revised = {n: copy.deepcopy(drafts[n]) for n in BATCHES}
units = {u["id"]: u for p in packets.values() for u in p["units"]}
targets = {t["id"]: t for d in revised.values() for t in d["translations"]}
issues = {}


def replace(uid, before, after, issue):
    assert before in targets[uid]["ja"], (uid, before)
    targets[uid]["ja"] = targets[uid]["ja"].replace(before, after)
    issues.setdefault((uid, "ja"), []).append(issue)


def reason(uid, text):
    assert not targets[uid].get("preserved_reason"), uid
    targets[uid]["preserved_reason"] = text
    issues[(uid, "preserved_reason")] = ["原綴りで残した名称・識別子等の保持理由を明記。"]


def note(uid, text, issue):
    targets[uid].setdefault("notes", []).append(text)
    issues.setdefault((uid, "notes"), []).append(issue)


replace("u0338-008", "戸建て住宅か集合住宅か", "戸建て住宅か集合住宅の住戸か", "apartmentは住宅の個別住戸を指す。用語集の『集合住宅の住戸』へ統一し、建物全体との混同を避ける。")
replace("u0339-017", "集合住宅", "集合住宅の住戸", "図13.5のapartmentを、本文と用語集にそろえて『集合住宅の住戸』とする。")
replace("u0346-005", "最も固有性の高い領域スキーマ", "最も特殊化された領域スキーマ", "most specificは利用の観点での特殊化の度合いを述べる。固有性一般ではなく、その限定の強さを表す。")
replace("u0347-030", "知識の型に共通する中核部分がある", "知識型からなる共通の中核部分がある", "general core of knowledge typesは複数の手法固有スキーマに共通する知識型の集合を指す。個々の知識型自体の内部に共通部分があるような係り受けを解消。")
replace("u0347-030", "実際にこのような構成のタスク固有の領域スキーマである", "実際には構成設計に関するこのようなタスク固有の領域スキーマである", "for configurationの係り先を明確にし、直前から一貫する構成設計タスクを指すことを保つ。")
replace("u0347-030", "灰色の領域の知識の型は", "灰色の領域の知識型は", "knowledge typesを用語集の知識型に統一。灰色領域が手法固有の拡張である関係は維持。")
note("u0347-030", "原文は最初に『図13.9の領域スキーマ（第6章を参照）』と記し、後で第6章の図6.18を参照している。最初の図番号と章参照の組合せも原表記を保持した。", "原画像でも確認できる図13.9／第6章という参照の組合せを、黙って図6.18に補正しない旨を記録。")
replace("u0348-003", "知識の型を組み合わせたもの", "知識型を組み合わせたもの", "knowledge typesを用語集の知識型に統一。領域固有と用途固有のスキーマの組合せという関係は維持。")
replace("u0348-007", "知識を集中的に用いる検索", "知識集約型の検索", "knowledge-intensiveの既採用訳『知識集約型』に統一。")

for u in packets["349-360"]["units"]:
    if "Operation:" in u["en"]:
        replace(u["id"], "動作：", "処理内容：", "推論カタログのOperation見出しは用語集指定の『処理内容』に統一。")

replace("u0350-010", "主体、単位、または", "主体、作業単位、または", "資源の割当て先となるunitを、スケジューリング等の用語『作業単位』として明確化。")
replace("u0351-005", "不一致を", "逸脱を", "監視で用いるdiscrepancyを既採用訳『逸脱』に統一。")
replace("u0351-015", "それが、それ自体で独立した、知識を集中的に用いる完全なタスクなのか", "それが、それ自体で独立した完全な知識集約型タスクなのか", "knowledge-intensive taskを既採用訳『知識集約型タスク』へ統一し、単純な分類推論との対比を維持。")
replace("u0352-006", "自動車についての不具合の訴えを説明する原因候補を求め、故障の可能性を導く。", "自動車の不具合情報から、それを説明しうる故障の候補を導く。", "complaintsを『不具合情報』へ統一。potential faultsは故障の確率や可能性一般ではなく、観測結果を説明しうる故障候補であることを明確にする。")
replace("u0353-016", "計画で使う場合には", "計画立案で使う場合には", "planningはタスク型を指すため『計画立案』に統一。")
replace("u0354-008", "生成・検査法", "生成検査法", "generate & testの既採用訳『生成検査法』に統一。")
replace("u0355-006", "かなり具体的な定義", "意味をかなり絞った定義", "quite specific definitionはmatchの複数の語義から用途を絞った定義を選んだという意味。具体性一般との混同を避ける。")
replace("u0356-030", "予測は、それ自体で、知識を集中的に用いる独立したタスクと", "予測は、それ自体で独立した知識集約型タスクと", "knowledge-intensive taskを『知識集約型タスク』に統一。次単位との一文の接続を保持。")
replace("u0358-004", "知識を集中的に用いるselect推論", "知識集約型のselect推論", "knowledge-intensiveを既採用語に統一し、ここではタスク全体ではなくselect推論を修飾することを保つ。")
replace("u0358-015", "必須の要求", "ハード要求", "hard requirementsを用語集の『ハード要求』に統一。内外の制約という原文の説明は維持。")
replace("u0358-016", "生成・検査法", "生成検査法", "generate & testの既採用訳『生成検査法』に統一。")
replace("u0359-005", "知識を集中的に用いるさまざまなアプリケーション", "さまざまな知識集約型アプリケーション", "knowledge-intensiveを既採用語『知識集約型』に統一。")
replace("u0360-012", "知識を集中的に用いる一つの特定のタスク", "一つの特定の知識集約型タスク", "knowledge-intensive taskを既採用語『知識集約型タスク』に統一。")

reasons = {
    "u0337-022": "CommonKADSの固有名、viewpointの原語併記、およびVIEWPOINT、SUPERTYPE-OF、supertype-of、infectionの形式キーワード・識別子を保持する。",
    "u0338-004": "概念識別子meningitis、viral-infectionを、前後の形式定義との対応のため保持する。",
    "u0338-006": "方法論名CommonKADSと、形式定義で参照する概念識別子acute-viral-meningitisを保持する。",
    "u0338-007": "図13.3・13.4の形式定義に対応する概念識別子acute-viral-meningitis、acute-infection、chronic-infection、viral-infection、bacterial-infectionを保持する。",
    "u0338-010": "導入する関係の名前consist-ofを保持する。",
    "u0338-011": "形式構成要素HAS-PART、および関係名part-of、consist-ofを原表記で保持する。",
    "u0339-013": "観点を定義した概念の識別子infectionを保持する。",
    "u0339-022": "下位型集合の上位概念識別子residenceを保持する。",
    "u0340-004": "形式構成要素has-partsと、patient-visit-record、patient-data、anamnesis、physical-examination、testの概念識別子をコードとの対応のため保持する。",
    "u0340-006": "原図の属性名data-of-visitを保持し、図13.6のdate-of-visitとの相違を注記する。",
    "u0341-003": "既定のロール名part、wholeを原表記で保持する。",
    "u0341-004": "図13.6・13.7の形式定義に対応する概念識別子patient-visit-record、patient-data、anamnesis、physical-examination、testを保持する。",
    "u0341-007": "方法論名CommonKADS、形式の名称neutral model formatと略称NMFを、日本語名称と対応させて保持する。",
    "u0341-008": "言語名NMFと、利用団体American Society of Heating, Refrigerating, and Air-Conditioning Engineersの固有名を原綴りで保持する。",
    "u0341-009": "言語・形式の固有名NMFを保持する。",
    "u0341-010": "言語名NMFと方法論名CommonKADSを保持する。",
    "u0341-012": "方法論名CommonKADSを原綴りで保持する。",
    "u0342-011": "参照するルール名requirementを原表記で保持する。",
    "u0343-005": "制約式中の概念識別子carとの対応のため原表記を保持する。",
    "u0343-009": "ルール前件で用いる関係の識別子residence-applicationを保持する。",
    "u0343-011": "論理変数xと型の識別子residence-applicationを保持する。",
    "u0343-012": "原文の基準識別子rent-fit-incomeを保持し、コードとの綴りの相違を注記する。",
    "u0343-015": "引用文献の著者名van Harmelenを保持する。",
    "u0344-009": "方法論名CommonKADS、形式名NMF、構文記法名BNFを保持する。",
    "u0345-006": "形式言語の構成要素USESを保持する。",
    "u0345-012": "形式言語の構成要素USESを保持する。",
    "u0345-014": "標準的な装置の略称CPUを原表記で保持する。",
    "u0347-009": "値型名universalを図6.18の既訳と同様に保持する。",
    "u0347-025": "値型名listを図6.18の既訳と同様に保持する。",
    "u0347-026": "値型名universalを図6.18の既訳と同様に保持する。",
    "u0347-030": "引用文献の著者名Schreiber and Birminghamを保持する。",
    "u0348-006": "学術誌名International Journal of Human-Computer Studiesと引用著者名Schreiber and Birminghamを原綴りで保持する。",
    "u0349-003": "引用文献の著者名Abenを保持する。",
    "u0349-011": "タスク手法の制御基本要素HAS-SOLUTIONを保持する。",
    "u0349-013": "直前単位末尾のNEW-と接続する制御基本要素NEW-SOLUTIONを一つの識別子として保持する。",
    "u0349-016": "方法論名CommonKADSを原綴りで保持する。",
    "u0350-003": "温度の単位記号°Cを、数値38.0とともに原文どおり保持する。",
    "u0350-013": "推論識別子assignを、計算だけの処理を扱うcomputeとの区別のため保持する。",
    "u0350-014": "推論名compute、assignとタスク名ASSIGNMENTの概念上の区別が主題であるため、原表記を保持する。",
    "u0351-007": "リンゴ品種名Grey Reinetを原綴りで保持する。",
    "u0351-014": "分類タスク全体と区別される基本推論名classifyを保持する。",
    "u0351-018": "推論が返す記号値equal、not-equalを原表記で保持する。",
    "u0352-010": "比較対象となる推論名selectを保持する。",
    "u0353-004": "基本推論名critiqueを保持する。",
    "u0353-005": "引用著者名Chandrasekaranと、手法名propose-critique-modifyの原名併記を保持する。",
    "u0353-016": "タスク型ごとの出力を比較している基本推論名generateを保持する。",
    "u0354-008": "生成検査法の原名generate & testと、基本推論名cover、generateを保持する。",
    "u0354-019": "引用文献の著者名Schreiberを保持する。",
    "u0354-021": "以前の推論類型で用いられた名前assembleを、現名称groupとの対応のため保持する。",
    "u0355-005": "複数の語義が議論されている推論名matchを保持する。",
    "u0355-017": "製品名Pentiumを原綴りで保持する。266 hertzの単位上の疑義は別の注記に残す。",
    "u0356-010": "パーソナルコンピュータの略称PCを保持する。",
    "u0356-017": "比較対象の推論名generateを保持する。",
    "u0357-013": "精緻化の対象となる基本推論名selectを保持する。",
    "u0358-004": "繰返し呼び出す基本推論名selectを保持する。",
    "u0358-016": "生成検査法の原名generate & testを併記する。",
    "u0359-008": "問題解決手法の原語problem-solving methodと略称PSMを、タスク手法との区別のため併記・保持する。",
    "u0359-009": "問題解決手法の略称PSMを保持する。",
    "u0359-010": "問題解決手法の略称PSMを保持する。",
    "u0360-003": "問題解決手法の略称PSMを保持する。",
    "u0360-010": "手法識別子GENERATION-STRATEGYと伝達関数の型名obtainを保持する。",
}
catalog_names = {"Abstract", "Assign", "Classify", "Compare", "Cover", "Critique", "Evaluate", "Generate", "Group", "Match", "Modify", "Operationalize", "Propose", "Predict", "Select", "Sort", "Specify", "Verify"}
for u in packets["349-360"]["units"]:
    if u["en"] in catalog_names:
        reasons[u["id"]] = "推論カタログの正式な原名称" + u["en"] + "を日本語名に併記し、タスク名との区別および原文との対応を保つ。"
for uid, value in reasons.items():
    reason(uid, value)

read_ranges = {
    "337-348": [(337, 340, "62debc"), (341, 344, "a13383"), (345, 348, "0f7d77")],
    "349-360": [(349, 352, "4e172d"), (353, 356, "a94ebb"), (357, 360, "0238a6")],
}

for n in BATCHES:
    p = packets[n]
    d = revised[n]
    d["stage"] = "revised"
    d["agent"] = AGENT
    d["self_check"] = {"all_target_ids": True, "meaning_checked": True, "numbers_checked": True, "terminology_checked": True}
    originals = {t["id"]: t for t in drafts[n]["translations"]}
    changes = []
    for t in d["translations"]:
        old = originals[t["id"]]
        for field in sorted(set(old) | set(t)):
            if old.get(field) != t.get(field):
                changes.append({"id": t["id"], "field": field, "issue": " ".join(issues[(t["id"], field)]), "before": old.get(field), "after": t.get(field)})
    assert [t["id"] for t in d["translations"]] == p["target_ids"]
    assert len(set(t["id"] for t in d["translations"])) == len(p["target_ids"])
    assert all(t["ja"] for t in d["translations"])
    for u in p["units"]:
        t = targets[u["id"]]
        if u["protected"] or u["kind"] in ("code", "code_comment") or u["id"] in ("u0343-003", "u0343-006"):
            assert t["ja"] == u["en"], u["id"]
        if re.search("[A-Za-z]", t["ja"]):
            assert t.get("preserved_reason"), u["id"]
    write(f"translations/revised/pp{n}.json", d)
    progress = {
        "packet_id": "pp" + n,
        "stage": "source_review",
        "status": "in_progress",
        "agent": AGENT,
        "source_hash": sha(f"corpus/packets/pages-{n}-compact.json"),
        "draft_hash": sha(f"translations/draft/pp{n}.json"),
        "revised_hash": sha(f"translations/revised/pp{n}.json"),
        "reviewed_ids": list(p["target_ids"]),
        "reviewed_unit_count": len(p["target_ids"]),
        "read_evidence": [
            {"pdf_pages": [a, b], "tool_chunk_id": chunk,
             "ids": [u["id"] for u in p["units"] if a <= u["page"] <= b],
             "method": "英語原文とdraftの日本語全文・保持理由・notesを同時に表示し、全単位を一つずつ実読対照した。"}
            for a, b, chunk in read_ranges[n]
        ],
        "changes": changes,
        "unresolved": [],
        "pending": ["保存した修正全文と保持理由の再読", "境界・原画像・表示グループの記録確定", "用語9件の独立確認記録"]
    }
    write(f"reviews/source/pp{n}.json", progress)
    print("pp" + n, "reviewed", len(p["target_ids"]), "changed_units", len({c["id"] for c in changes}), "ja_changes", sum(c["field"] == "ja" for c in changes), "all_fields", len(changes))

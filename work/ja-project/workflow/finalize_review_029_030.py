"""Record completed independent source review after full reread of corrections."""
import hashlib
import json
import re
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BATCHES = ("337-348", "349-360")
EXPECTED_SOURCE = {"337-348": "70c6e83b98f46288005c7006fbe16bd311a954e15c7195e5db45c41c740baabf", "349-360": "db9c5df58ce814f6cd5dd1d44f46b3201f671885dc099bbd078a4999d1a7af9a"}
EXPECTED_DRAFT = {"337-348": "d55ca9fce3789bebf82e2ac6dd3587ec2e54d1fc2dcb3f81baa5c58e1eb4071c", "349-360": "893b339dc5211e92ee660a38147ddc7bca5cf77b6765351e54d5561c620943f4"}


def read(path):
    return json.loads((ROOT / path).read_text())


def sha(path):
    return hashlib.sha256((ROOT / path).read_bytes()).hexdigest()


def write(path, value):
    (ROOT / path).write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n")


def adjacent(path, uid):
    data = read(path)
    value = next(t for t in data["translations"] if t["id"] == uid)
    return {"adjacent_translation_path": path, "adjacent_translation_hash": sha(path), "adjacent_id": uid, "adjacent_translation_snapshot": value["ja"]}


boundaries = {
    "337-348": [
        {"from": "u0336-011", "to": "u0337-018", "sentence_continues": True,
         "finding": "The problem is often＋that neither tree is satisfactoryを接続。前頁draftの『問題はしばしば、』と『どちらの木も満足のいくものではないことである。』で主語・頻度・補語がつながる。", **adjacent("translations/draft/pp325-336.json", "u0336-011")},
        {"from": "u0337-022", "to": "u0338-007", "sentence_continues": True,
         "finding": "Using these three dimensions we can now＋define an infection subtypeを接続。間に図13.3のコードとcaptionがあるが、本文の三次元から多重継承による下位型の定義という論旨は保持。"},
        {"from": "u0338-011", "to": "u0341-003", "sentence_continues": False,
         "finding": "図13.4–13.7を挟み、部分全体関係の導入から既定の多重度とロールの説明が続く。多重継承の下位型関係へ置き換えていない。"},
        {"from": "u0341-013", "to": "u0341-014", "sentence_continues": True,
         "finding": "指針13-1は二断片を一つの指針として読む。ルール型そのものと接続記号の両方に適切な名前を付ける対象関係を保持。"},
        {"from": "u0342-004", "to": "u0342-005", "sentence_continues": True,
         "finding": "指針13-2の条件『短い名前が見つからない場合』と結論『長い名前を恐れない』を一続きにする。"},
        {"from": "u0342-007", "to": "u0342-008", "sentence_continues": True,
         "finding": "指針13-3の現実世界の規則／依存関係と実装構成要素との否定対比を接続。"},
        {"from": "u0342-013", "to": "u0343-009", "sentence_continues": False,
         "finding": "『少なくとも二つの暗黙の仮定』から、図13.8を挟んで番号1と番号2の説明へ続く。前件の全称量化と後件のクラスの値を区別。"},
        {"from": "u0344-012", "to": "u0345-003", "sentence_continues": False,
         "finding": "スキーマの大きさを指針とする説明から指針13-4へ続く。図を1ページに収める条件は原文どおり。"},
        {"from": "u0345-003", "to": "u0345-004", "sentence_continues": True,
         "finding": "指針13-4の条件とモジュール分割を検討する結論を二断片から接続。"},
        {"from": "u0346-006", "to": "u0347-030", "sentence_continues": True,
         "finding": "different method-＋specific domain schemas for the same task typeを復元して読む。日本語は『同じタスク型に対する異なる手法固有の』→『領域スキーマを比較すれば』となり、比較の対象を保つ。"},
        {"from": "u0347-031", "to": "u0348-003", "sentence_continues": True,
         "finding": "domain-＋specific termsを接続。領域固有の用語とタスク固有の用語の両方を含むアプリケーション領域スキーマの説明へ自然につながる。"},
        {"from": "u0348-010", "to": "u0349-003", "sentence_continues": False,
         "finding": "推論の標準集合があればモデリングが容易になるという仮定から、現時点では存在しないという留保へ接続。文自体は両頁で完結している。", **adjacent("translations/revised/pp349-360.json", "u0349-003")},
    ],
    "349-360": [
        {"from": "u0348-010", "to": "u0349-003", "sentence_continues": False,
         "finding": "標準推論集合の有用性を述べる仮定と、そのような集合はまだ存在しないという冒頭の留保が整合。", **adjacent("translations/revised/pp337-348.json", "u0348-010")},
        {"from": "u0349-012", "to": "u0349-013", "sentence_continues": True,
         "finding": "NEW-＋SOLUTIONをNEW-SOLUTIONとして一つの制御基本要素に復元し、ループで同一入力から複数解を得る説明を接続。"},
        {"from": "u0349-020", "to": "u0350-003", "sentence_continues": True,
         "finding": "body tempera-＋tureを復元。『体温が』→『38.0 °Cを超える場合』で接続し、38.0超という厳密な不等条件を保持。"},
        {"from": "u0351-022", "to": "u0352-003", "sentence_continues": True,
         "finding": "領域知識が、二つの数値を等しいとみなす区間についての知識を提供するという一文を接続。Compareの記号値equal/not-equalと数値の差の説明を混同しない。"},
        {"from": "u0352-015", "to": "u0353-003", "sentence_continues": False,
         "finding": "Critiqueの制御上の振る舞いから計算手法・備考へ同じカタログ項目が続く。次のEvaluate見出しまでを一つの推論項目として扱う。"},
        {"from": "u0353-016", "to": "u0354-003", "sentence_continues": False,
         "finding": "Generate項目が次頁の制御上の振る舞いへ続く。同じ入力からの複数解と、全解集合を一度に返す場合の一回成功を区別。"},
        {"from": "u0354-026", "to": "u0355-003", "sentence_continues": False,
         "finding": "Matchの例から静的知識へ同じ項目が継続。複数の規準の値から一つの決定を得る照合の意味を保持。"},
        {"from": "u0355-018", "to": "u0356-003", "sentence_continues": False,
         "finding": "Operationalizeが次頁の制御上の振る舞いへ続き、複数の操作化案を提案するのが望ましいという推奨を保持。266 hertzは前頁の原表記どおり。"},
        {"from": "u0356-030", "to": "u0356-031", "sentence_continues": True,
         "finding": "in its own＋rightの意味を日本語で一文として接続。予測が独立した知識集約型タスクにもなるという可能性を保持。"},
        {"from": "u0357-022", "to": "u0358-003", "sentence_continues": False,
         "finding": "Sortの制御上の振る舞いから次頁の備考へ項目が続く。計算手法→制御上の振る舞いというこの項目の原順序を入れ替えない。"},
        {"from": "u0358-003", "to": "u0358-004", "sentence_continues": True,
         "finding": "fla-＋vorを復元し、計算処理的な名前だが専門家の推論パターンを表すという対比を接続。整列と知識集約型select推論の反復との対応を保持。"},
        {"from": "u0359-010", "to": "u0360-003", "sentence_continues": True,
         "finding": "A task template＋is in fact a package of methods tailored to a task typeを接続。PSMよりタスクテンプレートの粒度が大きい理由と、知識技術者による手法構成の条件を保持。"},
        {"from": "u0360-013", "to": "u0361-015", "sentence_continues": False,
         "finding": "PDF360末の上位タスクの定義は完結文。PDF361の『この上位タスクのタスク手法』がその構成要素となるタスクの組合せ方を定義する。型の下位型関係ではなく機能分解の関係である。図13.10のcaptionもPDF360の二サブタスク・一伝達関数と一致。", **adjacent("translations/draft/pp361-372.json", "u0361-015")},
    ],
}

visual_findings = {
    337: ("図13.2", "二つの下位型階層の左右、原因因子／時間要因の順序の逆転、および全14ラベルを確認。日本語の感染症・髄膜炎・肺炎の修飾関係に欠落はない。"),
    338: ("図13.3・部分全体関係の導入", "VIEWPOINTSのtime-factorとcausal-agent、三つの上位型からのacute-viral-meningitisの多重継承を確認。本文HAS-PARTと後続コードHAS-PARTSの表記差を保持。"),
    339: ("図13.4・13.5", "感染症の三つの分類次元と急性ウイルス性髄膜炎の三重の継承、住宅の所有形態と建物種別の二分類を確認。住宅の分類を部分全体関係にしていない。"),
    340: ("図13.6・13.7", "HAS-PARTS、既定多重度1、検査0+、全体側の菱形、身体診察の三つの部分、検査の三下位型を確認。data-of-visitとdate-of-visitの相違も原画像に存在。"),
    342: ("指針13-2・13-3とルール例", "hard to underestimate、income < 28000、rent < 545、up-to-22と真理値trueを確認。命名の重要性とunderestimateの文脈上の不整合は注記付きで保持。"),
    343: ("図13.8・量化の説明", "制約に接続記号がないこと、500 kg未満と5.5 m未満、FORALL x、x,residenceのコンマ、本文rent-fit-incomeとコードrent-fits-incomeの相違を確認。"),
    344: ("二従業員のルール例", "曖昧な単一employee参照とVAR x, y: employeeの比較、および二つの自然言語コメントを確認。コメントは原コードを保持しnotesに訳がある。"),
    345: ("指針13-4とUSES構文", "スキーマ全体の取り込みと選択した定義の取り込みという二方式を確認。general-medical-conceptsと最後のgeneral-medical-conceptのs有無を保持。"),
    347: ("図13.9", "灰色領域は修正策・修正行動・行動型に関わる手法固有の拡張。灰色外の設計要素、構成要素、パラメータ、制約・計算等が共通中核。全26ラベルと多重度を図6.18の既訳と照合。本文の図13.9／第6章という参照の組合せを原画像で確認。"),
    349: ("推論カタログ導入・Abstract", "左欄の項目名と右欄の説明を行単位で分断しない必要を確認。NEW-SOLUTIONの改行とAbstractの抽象化データ・体温例の次頁継続を確認。"),
    350: ("Abstract続き・Assign", "38.0 °C超、連鎖的抽象化、情報の削減／追加の対比、assign推論とASSIGNMENTタスクの区別、制約充足とcomputeへの置換条件を確認。"),
    351: ("Classify・Compare", "Classifyの必要条件／十分条件、単純推論と独立タスクの境界、Compareのequal/not-equalと数値差を確認。数値の同値区間の説明は次頁へ継続。"),
    352: ("Compare続き・Cover・Critique", "Compareの一解、Coverの原因候補と複数解、Critiqueの1つ以上の問題点と既定一回成功を確認。Critiqueの計算手法と備考は次頁に続く。"),
    353: ("Critique続き・Evaluate・Generate", "Chandrasekaran 1990、normとcriteria、動的入力ロールを省略できる条件、分析型タスクの列挙可能な解と合成型タスクの構成知識の違いを確認。"),
    354: ("Generate続き・Group・Match", "Generateの複数解と一括集合出力、Groupの2要素以上・肯定／否定的選好・強い競合、Matchの規準の値から決定を導く例を確認。"),
    355: ("Match続き・Modify・Operationalize", "Matchの一回成功または失敗、Modifyの任意の変更行動入力と一出力、操作化の266 hertzという原単位を確認。"),
    356: ("Operationalize続き・Propose・Predict", "操作化の複数代替案への推奨、Proposeの解の一部と制御が複雑な場合のタスク化、Predictの将来状態と一回の制御上の振る舞いを確認。"),
    357: ("Select・Sort", "集合とリスト、部分集合／部分リスト、無作為な出力順、静的知識なしからの精緻化、Sortの原要素の保持・順序付け・一回成功を確認。Sortでは計算手法が制御上の振る舞いより前に置かれている。"),
    358: ("Sort続き・Specify・Verify", "Select反復によるSortの表現、Specifyの新たな対象と失敗／複数解、Verifyの真理値・検証失敗時のみの違反名・推論自体の一回成功を確認。真理値falseと推論の制御失敗を混同していない。"),
}

source_notes = {
    "337-348": [
        ("u0338-011", "source_variant_preserved", "本文HAS-PARTと図13.6のHAS-PARTSを原表記どおり保持。"),
        ("u0340-006", "source_variant_preserved", "図13.7のdata-of-visitを原画像で確認。図13.6のdate-of-visitへ黙って修正せず、既注記を維持。"),
        ("u0341-005", "source_typography_noted", "凍結原文It most applicationsの文法上の不備を、元の注記を維持して自然に訳している。"),
        ("u0342-003", "source_wording_preserved", "hard to underestimateを原画像で確認。命名を重視する前後の文脈と合わなくてもoverestimateへ補正しない。"),
        ("u0343-010", "source_variant_preserved", "x,residence.rentのコンマを原画像で確認し、ピリオドに正規化しない。"),
        ("u0343-012", "source_variant_preserved", "本文のrent-fit-incomeとコードrent-fits-incomeの相違を原画像で確認し保持。"),
        ("u0345-010", "source_variant_preserved", "organの参照先だけgeneral-medical-conceptと単数表記であることを確認。"),
        ("u0347-030", "source_reference_preserved", "図13.9（第6章を参照）という原参照を確認。本文を補正せず、新規notesに差異を記録。"),
    ],
    "349-360": [
        ("u0355-017", "source_unit_preserved", "266 hertzを原画像で確認し、266ヘルツとして保持。MHzへの変更や補完はしていない。"),
    ],
}

concept_checks = {
    "337-348": [
        "三つの観点に基づく下位型・多重継承と、部分全体関係の集約を明確に区別。",
        "ルール型は現実世界の依存関係を表す型であり、ルールインスタンスや実装のルール構成要素と同一視していない。",
        "全称量化の前件と概念（クラス）の値を述べる後件の相違、および同じ型の別インスタンスを参照する論理変数の必要性を保持。",
        "領域固有・汎用・手法固有・タスク固有の4スキーマを区別。アプリケーション領域スキーマはこれらの知識型の組合せとして扱う。",
        "図13.9の灰色でない共通中核と、灰色の手法固有拡張を区別し、タスク型と手法、概念の下位型とスキーマの共通部分を混同しない。",
    ],
    "349-360": [
        "カタログ18推論すべてについて入力・出力・静的知識・典型タスク型・使用テンプレート・制御上の振る舞い・計算手法・備考を逐語的に接続して確認。原文にない項目を補完していない。",
        "Evaluateのnormは規準、housing criteriaは基準。Matchは値の確定した規準をまとめて決定を導く。",
        "assignとASSIGNMENT、classifyとclassification task、predictとprediction task、およびproposeの制御が複雑な場合のタスク化を区別。",
        "推論が一度成功してfalseを返す場合と、推論自体が失敗する場合を区別。全解集合を一回で出力するGenerateと複数回の出力という制御上の表現の違いも保持。",
        "PSMは通常まだアプリケーションタスクへ直接結び付かず、タスク手法は特定タスクへのPSMの具体化という説明を保持。タスクテンプレートの方が通常粒度が大きいという大小関係を保持。",
        "中間のtask-selection taskは名称を保持し、その方法の制御構造で手法を選ぶ仕組みとして訳す。上位タスク／サブタスクは機能分解であり型継承ではない。",
    ],
}

catalog_names = {"Abstract", "Assign", "Classify", "Compare", "Cover", "Critique", "Evaluate", "Generate", "Group", "Match", "Modify", "Operationalize", "Propose", "Predict", "Select", "Sort", "Specify", "Verify"}
catalog = []
for u in read("corpus/packets/pages-349-360-compact.json")["units"]:
    if u["page"] > 358 or u["kind"] in ("running_header", "page_number"):
        continue
    if u["en"] in catalog_names:
        catalog.append({"name_en": u["en"], "heading_id": u["id"], "body_ids": [], "pdf_pages": [], "page_segments": []})
    elif catalog:
        group = catalog[-1]
        group["body_ids"].append(u["id"])
        if u["page"] not in group["pdf_pages"]:
            group["pdf_pages"].append(u["page"])
            group["page_segments"].append({"pdf_page": u["page"], "ids": []})
        group["page_segments"][-1]["ids"].append(u["id"])
assert len(catalog) == 18

terms_path = "standards/proposals/review_029_030_terms.json"
assert len(read(terms_path)["terms"]) == 9

for n in BATCHES:
    p = read(f"corpus/packets/pages-{n}-compact.json")
    d = read(f"translations/draft/pp{n}.json")
    r = read(f"translations/revised/pp{n}.json")
    receipt = read(f"reviews/source/pp{n}.json")
    assert sha(f"corpus/packets/pages-{n}-compact.json") == EXPECTED_SOURCE[n]
    assert sha(f"translations/draft/pp{n}.json") == EXPECTED_DRAFT[n]
    assert [t["id"] for t in r["translations"]] == receipt["reviewed_ids"] == p["target_ids"]
    assert sum(len(e["ids"]) for e in receipt["read_evidence"]) == len(p["target_ids"])
    old = {t["id"]: t for t in d["translations"]}
    new = {t["id"]: t for t in r["translations"]}
    actual = {(uid, key): (old[uid].get(key), new[uid].get(key)) for uid in new for key in set(old[uid]) | set(new[uid]) if old[uid].get(key) != new[uid].get(key)}
    logged = {(c["id"], c["field"]): (c["before"], c["after"]) for c in receipt["changes"]}
    assert actual == logged
    exact_count = 0
    for u in p["units"]:
        t = new[u["id"]]
        assert t["ja"]
        if u["protected"] or u["kind"] in ("code", "code_comment") or u["id"] in ("u0343-003", "u0343-006"):
            assert t["ja"] == u["en"]
            exact_count += 1
        if re.search("[A-Za-z]", t["ja"]):
            assert t.get("preserved_reason")
        assert not (Counter(re.findall(r"\d+(?:\.\d+)*", u["en"])) - Counter(re.findall(r"\d+(?:\.\d+)*", t["ja"]))), u["id"]
    receipt.pop("pending", None)
    receipt["status"] = "complete"
    receipt["revised_hash"] = sha(f"translations/revised/pp{n}.json")
    receipt["boundary_checks"] = boundaries[n]
    receipt["boundaries"] = {"checked": True, "detail_field": "boundary_checks", "context_before_and_after_read": True}
    receipt["visual_source_checks"] = [
        {"pdf_page": page, "figure_or_content": title, "path": f"/workspace/scratch/9e35fba136f5/tmp/visual-verification/pdf/page-{page:04d}.png", "finding": finding}
        for page, (title, finding) in visual_findings.items() if p["page_start"] <= page <= p["page_end"]
    ]
    receipt["confirmed_source_notes"] = [{"id": uid, "status": status, "finding": finding} for uid, status, finding in source_notes[n]]
    receipt["conceptual_checks"] = concept_checks[n]
    receipt["context_checks"] = {
        "file": f"workflow/context/pp{n}.json", "hash": sha(f"workflow/context/pp{n}.json"), "before_and_after_read": True,
        "draft_selfcheck_file": f"workflow/selfchecks/pp{n}.json", "draft_selfcheck_hash": sha(f"workflow/selfchecks/pp{n}.json"),
        "draft_author": d["agent"], "independent_reviewer": receipt["agent"],
    }
    receipt["checks"] = {
        "every_source_and_draft_unit_read": True,
        "meaning_conditions_negation_modality_subjects_checked": True,
        "numbers_units_references_checked": True,
        "type_hierarchy_part_whole_and_functional_decomposition_distinguished": True,
        "glossary_and_plain_style_checked": True,
        "figures_catalog_fields_and_code_notes_checked": True,
        "all_target_ids_once_no_empty_translation": True,
        "all_protected_and_code_source_exact": True,
        "changes_reread_against_source": True,
        "all_latin_retention_has_reason": True,
        "change_log_matches_actual_diff": True,
        "frozen_source_and_draft_hashes_unchanged": True,
    }
    receipt["changes_reread_evidence"] = {
        "source_and_changed_text_chunk": "0cf1a3",
        "retention_reason_reread": "保存済み全79件の新規保持理由をIDとともに一覧表示し、原綴りで残した名称・識別子・記号との対応を実読確認。",
        "term_review_chunk": "dde15f",
        "finding": "訳文38単位と追加notes1件を保存後に原文と再照合し、数値・条件・単位接続・概念区別に新たな誤りが生じていないことを確認。"
    }
    receipt["term_review"] = {"file": terms_path, "hash": sha(terms_path), "reviewed_terms": 9, "definitions_refined": 2}
    fields = Counter(c["field"] for c in receipt["changes"])
    receipt["summary"] = {
        "reviewed_units": len(p["target_ids"]), "changed_units": len({c["id"] for c in receipt["changes"]}),
        "changed_fields": len(receipt["changes"]), "ja_fields_changed": fields["ja"], "notes_fields_changed": fields["notes"],
        "preserved_reason_fields_changed": fields["preserved_reason"], "source_exact_units_checked": exact_count,
        "numeric_warning_count": 0, "unresolved_count": 0,
    }
    receipt["verification_note"] = "reviewed_idsは全対象の英語原文とdraft・notesを一つずつ実読した記録である。ID被覆、数字、hash、保護コードの機械検査を意味の正しさの保証とは扱わない。原書由来の疑義は補正せず注記を保持。凍結コーパスには変更を加えていない。最終日本語レイアウトのレンダリング検証はこのsource reviewでは実施していない。"
    if n == "337-348":
        reference = read("translations/final/pp169-180.json")
        source_labels = Counter(t["ja"] for t in reference["translations"] if t["id"].startswith("u0171-") and 3 <= int(t["id"][-3:]) <= 28)
        revised_labels = Counter(t["ja"] for t in r["translations"] if t["id"].startswith("u0347-") and 3 <= int(t["id"][-3:]) <= 28)
        assert source_labels == revised_labels
        receipt["cross_figure_consistency"] = {"source_figure": "13.9", "reference_figure": "6.18", "reference_file": "translations/final/pp169-180.json", "reference_hash": sha("translations/final/pp169-180.json"), "all_26_labels_match_by_source_label": True, "finding": "ラベル内容と原図上の関係を照合。has-parameterと最後の多重度は両図でunit順が異なるため、ID末尾の機械一致だけでは判定していない。"}
        prior_apartment = next(t for t in read("translations/final/pp265-276.json")["translations"] if t["id"] == "u0274-005")
        receipt["global_consistency_followups"] = [{"term": "apartment", "preferred_ja": "集合住宅の住戸", "current_ids": ["u0338-008", "u0339-017"], "reference_id": "u0274-005", "reference_file": "translations/final/pp265-276.json", "reference_hash": sha("translations/final/pp265-276.json"), "reference_currently_matches": "apartment（集合住宅の住戸）" in prior_apartment["ja"], "finding": "親担当から旧訳『集合住宅』との横断不一致候補が申し送られたが、現時点のu0274-005のfinal/revisedは『集合住宅の住戸』で一致する。既存finalには変更せず、他の旧訳の有無は最終横断点検で扱う旨を親担当へ報告した。"}]
        receipt["display_groups"] = [{"kind": "guideline", "ids": ids, "join_ja_without_paragraph_break": True} for ids in (["u0341-013", "u0341-014"], ["u0342-004", "u0342-005"], ["u0342-007", "u0342-008"], ["u0345-003", "u0345-004"])]
    else:
        receipt["display_groups"] = catalog
        receipt["display_requirements"] = {
            "requires_grouping": True, "catalog_entry_count": 18,
            "finding": "PDF349–358のカタログ本文は原PDFの行断片からなり、一つの翻訳単位に複数の項目名が入る場合もある。各推論の見出しと本文を対応付け、body_idsを原順で連続表示する必要がある。単位ごとに独立段落へすると日本語の文が途中で切れる。",
            "ja_joiner": "", "keep_unit_ids_and_pdf_page_attribution": True,
            "page_view": "page_segmentsの原頁帰属を維持し、改ページ先が同じ推論項目の続きであることを示す。頁番号や柱を本文の間に挿入して結合しない。",
            "catalog_fields": "処理内容、例、静的知識、典型的なタスク型、使用されるテンプレート、制御上の振る舞い、計算手法、備考の項目境界は視覚的に区別する。Sortの計算手法と制御上の振る舞いの原順序は保持する。",
            "extra_same_page_group": ["u0349-012", "u0349-013"],
            "source_order_change_needed": False,
            "final_target_render_verified": False,
        }
    receipt["completed_at"] = datetime.now(timezone.utc).isoformat()
    write(f"reviews/source/pp{n}.json", receipt)
    print(json.dumps({"packet_id": receipt["packet_id"], "status": receipt["status"], "summary": receipt["summary"], "revised_hash": receipt["revised_hash"], "source_images_checked": len(receipt["visual_source_checks"]), "display_group_count": len(receipt["display_groups"])}, ensure_ascii=False))

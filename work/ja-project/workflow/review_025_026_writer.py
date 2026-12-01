#!/usr/bin/env python3
"""Persist the independent source review after all 462 units were read."""
import copy
import hashlib
import json
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AGENT = "/root/review_025_026"


def read(path):
    return json.loads((ROOT / path).read_text())


def write(path, value):
    target = ROOT / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n")


def sha(path):
    return hashlib.sha256((ROOT / path).read_bytes()).hexdigest()


state = read("workflow/review_025_026_state.json")
selfcheck = read("workflow/draft_025_026_selfcheck.json")
expected_hashes = {p["batch_id"]: p for p in selfcheck["packets"]}

# These ranges were recorded only after the full English/Japanese pair output
# for that range had been individually read; they are not machine review claims.
assert [r["pages"] for r in state["read_ranges"]] == [
    [289, 292], [293, 296], [297, 298], [299, 300],
    [301, 304], [305, 306], [307, 309], [310, 312],
]

extra_visual_checks = [
    {
        "pdf_page": 307,
        "subject": "表11.4",
        "finding": "DM-3の9構成要素と判断事項を原画像で全行確認。推論と推論手法の多対多対応、内部状態変数と検査操作、静的ロールの3アクセス操作を確認。",
    },
    {
        "pdf_page": 309,
        "subject": "表11.5と本文参照",
        "finding": "DM-4の7要素の設計判断／コメントを原画像で全行確認。本文のTable 11.3と同ページのTable 11.5の不一致も確認し、原文の11.3と既存の疑義注記を保持。",
    },
]
for item in extra_visual_checks:
    if item not in state["visual_checks"]:
        state["visual_checks"].append(item)

boundaries = {
    "pp289-300": [
        {"from": "u0288-009", "to": "u0289-025", "finding": "workflow/context/pp289-300.jsonの前文脈とpp277-288 finalを実読。PDF288の文は完結し、PDF289は観点の変化を説明する新段落。文中の接続ではない。"},
        {"from": "u0291-011", "to": "u0291-012", "finding": "エディタを修飾する関係節を次の文に分けて訳しており、修飾先を保持。"},
        {"from": "u0292-003", "to": "u0292-004/u0292-005", "finding": "par-/ticularとpartic-/ularの語分割を復元し、2項目の箇条書きが自然につながる。"},
        {"from": "u0292-014", "to": "u0293-017", "finding": "「各節では、その設計段階の文書となるワークシートを定義する。」と接続。図11.2を挟む本文の続きを確認。"},
        {"from": "u0293-020", "to": "u0294-003/u0294-004/u0294-005", "finding": "アーキテクチャの記述の三要素の導入と3項目が対応。"},
        {"from": "u0294-012", "to": "u0295-022", "finding": "MVCの実現はオブジェクト指向言語のほうが容易かもしれない、という可能性と理由が接続。"},
        {"from": "u0295-026", "to": "u0296-003", "finding": "con-/tainsの語分割を復元し、アプリケーションモデルの推論機能と領域知識の構成を正しく接続。"},
        {"from": "u0296-006", "to": "u0296-007/u0296-008/u0296-009", "finding": "a/b/cの三つの理由と、単位をまたぐ括弧・節の係り受けを確認。"},
        {"from": "u0296-013", "to": "u0297-029", "finding": "オブジェクト指向設計をCOBOLで実装する例と、所要時間／原理的制約の留保を接続。"},
        {"from": "u0298-025", "to": "u0298-026/u0298-027", "finding": "外部制約がない場合に限り、段階2を段階3後へ延期する指針と、その理由が接続。"},
        {"from": "u0298-030/u0298-031", "to": "u0299-003/u0299-004/u0299-005/u0299-006", "finding": "ソフトウェア環境選択の特性6項目の列挙を確認。"},
        {"from": "u0299-014", "to": "u0300-024", "finding": "fol-/lowingの分割を復元し、「以下に、コントローラに関して…列挙する。」と接続。"},
        {"from": "u0300-029", "to": "u0300-030/u0300-031", "finding": "CONCUR-/RENCYの分割を復元し、割込み／並行処理を認める際の慎重さと理由を保持。単位間の日本語の配分は既存notesどおり。"},
        {"from": "u0300-032/u0300-033", "to": "u0301-003/u0301-004/u0301-005/u0301-006", "finding": "workflow/context/pp289-300.jsonと次packetのdraftを実読。必要なイベントハンドラの列挙が続き、外部要求／受信型／取得型／追跡情報／実行中止の区別を保持。"},
    ],
    "pp301-312": [
        {"from": "u0300-032/u0300-033", "to": "u0301-003/u0301-004/u0301-005/u0301-006", "finding": "workflow/context/pp301-312.jsonの前文脈と前packetを実読。コントローラの必要機能の列挙がつながる。"},
        {"from": "u0302-010", "to": "u0303-003", "finding": "推論手法は動的／静的ロールへ直接アクセスせず、推論による呼出し時に入力引数で受け取る、という再利用上の条件を接続。"},
        {"from": "u0303-017", "to": "u0304-003", "finding": "In programming/languagesの分割に従い、「プログラミング言語、例えばPrologやJavaでは…」とつながる。専用環境と設計者・実装担当者が構築する場合の対比を保持。"},
        {"from": "u0304-015", "to": "u0305-003", "finding": "エンドユーザー・インターフェースから専門家インターフェースへの話題の移行。前文は完結し、2種類を混同していない。"},
        {"from": "u0306-040", "to": "u0307-026/u0307-027/u0307-028", "finding": "表11.4を挟んで、対応付けツールに備わる場合／備わらない場合がある3要素の列挙がつながる。"},
        {"from": "u0310-013", "to": "u0311-003", "finding": "「実質的なユーザーインターフェースも、イベントハンドラも設けない」と接続。推論サービスは限定的に分散と呼べるという留保も保持。"},
        {"from": "u0311-008", "to": "u0312-001/u0312-002", "finding": "第11章の文献注記が完結し、第12章に移る。前章本文の続きを新章へ移していない。"},
        {"from": "u0312-010", "to": "u0313-014", "finding": "workflow/context/pp301-312.jsonの後文脈と現在のpp313-324 draftを実読。「両方の実装のソースコードは、CommonKADSのウェブサイトにある（序文参照）。」と接続。対象外の次単位は変更していない。", "next_ja_checked": "CommonKADSのウェブサイトにある（序文参照）。Prolog実装については、使用したPrologシステムのダウンロードサイトへのリンクも掲載してある。"},
    ],
}

code_ids = ["u0306-010", "u0306-013", "u0306-014", "u0306-016", "u0306-029", "u0306-033"]
all_source = {}
validation = []
source_hashes = {}
compact_hashes = {}
for packet, page_start, page_end in [("pp289-300", 289, 300), ("pp301-312", 301, 312)]:
    source_path = f"corpus/packets/pages-{page_start}-{page_end}.json"
    compact_path = f"corpus/packets/pages-{page_start}-{page_end}-compact.json"
    draft_path = f"translations/draft/{packet}.json"
    revised_path = f"translations/revised/{packet}.json"
    expected = expected_hashes[packet]
    assert sha(source_path) == expected["source_sha256"]
    assert sha(compact_path) == expected["compact_source_sha256"]
    assert sha(draft_path) == expected["draft_sha256"]
    source_hashes[packet] = sha(source_path)
    compact_hashes[packet] = sha(compact_path)
    source = read(compact_path)
    draft = read(draft_path)
    original = {u["id"]: u for u in draft["translations"]}
    assert [u["id"] for u in draft["translations"]] == source["target_ids"]
    revised = copy.deepcopy(draft)
    revised["stage"] = "revised"
    revised["agent"] = AGENT
    changes = []
    for item in revised["translations"]:
        override = state["overrides"].get(item["id"])
        if override:
            changes.append({"id": item["id"], "field": "ja", "issue": override["issue"], "before": item["ja"], "after": override["ja"]})
            item["ja"] = override["ja"]
    target_map = {u["id"]: u for u in revised["translations"]}
    actual_ids = [u["id"] for u in revised["translations"]]
    assert actual_ids == source["target_ids"]
    assert len(actual_ids) == len(set(actual_ids))
    read_evidence = []
    for evidence in state["read_ranges"]:
        low, high = evidence["pages"]
        ids = [u["id"] for u in source["units"] if low <= u["page"] <= high]
        if ids:
            read_evidence.append({"pdf_pages": [low, high], "ids": ids, "count": len(ids), "method": "英語原文とdraftの日本語全文・保持理由・notesを同時に表示し、各単位を個別に実読対照した。", "finding": evidence["finding"]})
    reviewed_ids = [uid for row in read_evidence for uid in row["ids"]]
    assert reviewed_ids == source["target_ids"]
    protected_ids = []
    permitted_empty_ids = []
    numeric_mismatches = []
    preserved_unchanged = []
    for unit in source["units"]:
        all_source[unit["id"]] = unit
        target = target_map[unit["id"]]
        assert hashlib.sha256(unit["en"].encode()).hexdigest() == unit["en_sha256"]
        if unit["protected"]:
            assert target["ja"] == unit["en"]
            assert target.get("preserved_reason")
            protected_ids.append(unit["id"])
        if not target["ja"].strip():
            assert unit["protected"] and unit["en"] == ""
            permitted_empty_ids.append(unit["id"])
        if target["ja"] == unit["en"]:
            assert target.get("preserved_reason")
            preserved_unchanged.append(unit["id"])
        if Counter(re.findall(r"\d+(?:\.\d+)*", unit["en"])) != Counter(re.findall(r"\d+(?:\.\d+)*", target["ja"])):
            numeric_mismatches.append(unit["id"])
    assert not numeric_mismatches, numeric_mismatches
    packet_code_ids = [uid for uid in code_ids if uid in target_map]
    for uid in packet_code_ids:
        assert target_map[uid]["ja"] == all_source[uid]["en"]
        assert target_map[uid].get("notes")
        assert target_map[uid].get("preserved_reason")
    write(revised_path, revised)
    checks = {
        "packet_id": packet,
        "target_count": len(source["target_ids"]),
        "reviewed_count": len(reviewed_ids),
        "revised_count": len(actual_ids),
        "exact_once_in_source_order": True,
        "source_en_hashes_match": True,
        "source_and_draft_hashes_match_draft_handoff": True,
        "protected_units_unchanged": protected_ids,
        "permitted_empty_units": permitted_empty_ids,
        "unchanged_source_units_with_preservation_reason": preserved_unchanged,
        "code_units_exact_with_translated_notes": packet_code_ids,
        "numeric_tokens_match_all_units": True,
        "numeric_check_method": "単位ごとに数値トークンの多重集合を比較。u0308-014ではChapter 17 of Sommerville (1995)をSommerville（1995）の第17章と訳しており、語順変更を許容して値と出現数を検査。",
        "changed_ids": [c["id"] for c in changes],
        "unresolved": [],
    }
    validation.append(checks)
    source_issues = []
    if packet == "pp301-312":
        source_issues.append({"id": "u0309-031", "pdf_page": 309, "issue": "原文の本文参照はTable 11.3だが、同ページ直上のDM-4はTable 11.5。原画像で独立に確認。", "action": "原文どおり表11.3を保持し、draftの疑義notesも保持。", "status": "source_inconsistency_noted_and_preserved", "translation_blocker": False})
    review = {
        "packet_id": packet,
        "stage": "source_review",
        "status": "complete",
        "agent": AGENT,
        "source_hash": source_hashes[packet],
        "source_compact_hash": compact_hashes[packet],
        "draft_hash": sha(draft_path),
        "revised_hash": sha(revised_path),
        "reviewed_ids": reviewed_ids,
        "reviewed_unit_count": len(reviewed_ids),
        "read_evidence": read_evidence,
        "changes": changes,
        "visual_source_checks": [dict(v, path=f"/workspace/scratch/9e35fba136f5/tmp/visual-verification/pdf/page-{v['pdf_page']:04d}.png") for v in state["visual_checks"] if page_start <= v["pdf_page"] <= page_end],
        "boundaries": boundaries[packet],
        "checks": checks,
        "terminology_review": "standards/proposals/review_025_026_terms.json",
        "source_issues": source_issues,
        "unresolved": [],
        "review_scope_note": "原文とdraftの全対象を一つずつ実読した独立source review。数値・ID・ハッシュ・保護単位の検査は補助検査であり、実読の代替ではない。final再校正は別工程。",
    }
    write(f"reviews/source/{packet}.json", review)

assert len(all_source) == 462

term_reviews = {
    "reference architecture": {
        "review_reason": "u0290-003のskeletal form、class of systems、predefines design decisionsを確認。u0294-006と図11.3はCommonKADS用の具体化であり、提案定義と一致する。",
        "hierarchy_review": "ある種類のシステムに具体化するアーキテクチャの骨格。MVCとの関係は具体化／変形であり、分析の六モデルの上位型ではない。",
        "proper_term_review": "一般的な設計用語。CommonKADSは方法論の固有名、MVCは名称を保持するアーキテクチャであり、参照アーキテクチャ一般と同一視しない。",
    },
    "control regimen": {
        "review_reason": "u0290-003のサブシステム間の相互作用と、u0294-004/011、u0298-010の全体制御・イベント駆動・集中制御・呼出し復帰の例を確認。",
        "hierarchy_review": "アーキテクチャの制御上の性質。タスク手法の制御構造だけを指す概念でも、コントローラという構成要素そのものでもない。",
        "proper_term_review": "一般的な設計用語。製品名やCommonKADS固有のモデル名称ではない。",
    },
    "inference method": {
        "review_reason": "u0296-010で分析時のブラックボックスに設計時のアルゴリズムを追加すること、u0302-009/010とu0303-003で多対多対応・引数経由のアクセス・再利用を確認。DM-3の多対多表記も一致する。既存用語への定義補強として採用。",
        "hierarchy_review": "推論を実現する手法であり、推論の下位型ではない。参照アーキテクチャでは独立した構成要素として扱う。タスク手法はタスクの分解・制御を記述し、別の構成要素である。",
        "proper_term_review": "本書で明確に定義された設計概念。一般的なreasoning methodsの訳である推論方式と無条件には同一視しない。",
    },
    "working memory": {
        "review_reason": "u0296-010のdatatype/access-modify操作をもつ動的ロール、u0301-011のworking memory operations、u0302-006の状態を変えない試行検査を確認。",
        "hierarchy_review": "動的ロールが果たす記憶上の働きであり、動的ロールの下位型ではない。推論の発見済み解を保存する内部記憶とは用途が異なる。",
        "proper_term_review": "一般の推論システム用語を、本章の参照アーキテクチャ内の役割に限定して定義している。固有の製品名ではない。",
    },
    "internal memory": {
        "review_reason": "u0302-004で見つけた解の保存、当該推論が関与するタスク終了時のリセット、新しい解がなければ失敗という規定を確認。u0302-005の内部状態変数とも一致。",
        "hierarchy_review": "推論オブジェクトの内部状態のための記憶。動的ロールが担う作業記憶との型継承／同義関係を設定しない。",
        "proper_term_review": "引用符付きの機能的な名称を「内部記憶」と採用。ハードウェアの記憶装置名に限定しない。",
    },
    "truth maintenance": {
        "review_reason": "u0302-006の動的ロール操作の真理維持と、u0303-008のwhat-if／has-solution?／new-solution?支援、基盤選択への影響を確認。具体的アルゴリズムを補わない定義を採用。",
        "hierarchy_review": "任意に提供できるアーキテクチャ上の機構。推論手法の必須の下位型や、作業記憶そのものではない。",
        "proper_term_review": "一般的な技術用語。特定製品・特定アルゴリズムの名称を追加しない。",
    },
    "binding": {
        "definition_ja": "実行時に、知識ロールと、その時点でそのロールを担う領域インスタンスとの間に成立する結び付き。トレーサの動的ロール欄には、ロール名と、そのロールを現在担うインスタンスの一覧として示す。領域スキーマの型の継承や、ロールの型定義そのものとは異なる。",
        "review_reason": "u0305-009と図11.5は、現在ロールを担う領域インスタンスの一覧をbindingsとしている。「実行中のロール」を「実行時に…成立する結び付き」に変更し、ロール自体が実行される機能であるかのような読みを避けた。採用訳は保持。",
        "hierarchy_review": "領域インスタンスが機能的ロールを担う対応関係。ロールの型継承、領域スキーマの下位型、タスクの実行のいずれとも異なる。",
        "proper_term_review": "一般的な束縛という用語を、この箇所では知識ロールと実行時インスタンスの対応に用いる。固有名ではない。",
    },
    "tracer interface": {
        "review_reason": "u0305-004/006–011とu0306-037、図11.5の原画像を確認。四領域の位置、制御位置の強調、推論の点滅、動的／静的ロールの表示と知識の精緻化支援が一致する。",
        "hierarchy_review": "専門家インターフェースの追跡機能を具体化するもの。四領域は表示の構成部分であって、四つの下位型ではない。",
        "proper_term_review": "一般的なインターフェース機能の名称。本書の四領域構成は典型例であり、製品名ではない。",
    },
    "expert interface": {
        "definition_ja": "領域専門家がエンドユーザーではない場合に、専門家とシステムとの相互作用のために通常追加するインターフェース。通常、知識モデルの用語による推論過程の追跡と、知識ベースの編集・精緻化・拡張という二つの機能群からなる。",
        "review_reason": "u0305-003の仮定、usually、typicallyを独立に確認。二機能群の構成が常に必須であるという定義にならないよう、その文にも「通常」を追加した。内容と採用訳は保持。",
        "hierarchy_review": "ユーザーインターフェースの用途上の二種類の一つ。追跡と編集等の二機能群は構成部分であり、エンドユーザー・インターフェースの下位型ではない。",
        "proper_term_review": "利用者の立場で区別する一般名称。領域専門家という人物の役割とインターフェースを混同しない。",
    },
    "end-user interface": {
        "definition_ja": "システムのエンドユーザーとのインターフェース。本章では、エンドユーザーは通常システム開発を支援した領域専門家とは別人であり、多くの場合、専門知識を相対的にいえば非専門家にも利用可能にすることがシステムの目標とされる。ビュー型の選択では、その応用領域ですでに使われている表現を重視する。",
        "review_reason": "u0304-014のtypicallyとin most cases、およびrelatively speakingを確認。システム目標の記述に頻度と相対性の留保を補い、u0308-014/015の既存表現重視と整合させた。採用訳は保持。",
        "hierarchy_review": "ユーザーインターフェースの用途上の二種類の一つ。採用するビュー型はこのインターフェースを構成する表現であり、領域型の継承ではない。",
        "proper_term_review": "一般名称。専門家インターフェースとの区別は利用目的と対象利用者に基づく。",
    },
    "domain construct": {
        "review_reason": "u0304-007のconcepts/relations/rule typesと通常の文書化目的、u0307-031の段階4a後の追加設計不要を確認。図11.4に構成要素として表示されている。",
        "hierarchy_review": "領域を表現する概念・関係・ルール型などの総称。これらは領域スキーマの構成要素であり、領域スキーマの下位型ではない。",
        "proper_term_review": "一般的な構成要素の名称。レパートリー・グリッドのconstruct＝構成概念とは区別する。",
    },
    "set": {
        "review_reason": "u0303-006のunordered/no duplicatesを確認。u0303-007の無作為選択とu0308-013/u0309-016のリストより集合を選ぶ指針も一致。",
        "hierarchy_review": "動的ロールの値に用いるデータ型の選択肢。bag/listと並列であり、動的ロール自体の下位型ではない。",
        "proper_term_review": "一般的なデータ型名。set-selectionというアルゴリズムや知識ロール名そのものとは区別する。",
    },
    "bag": {
        "review_reason": "u0303-006のunordered/duplicates allowedを確認。集合との差は重複可否、リストとの差は順序の有無である。",
        "hierarchy_review": "動的ロールの値に用いるデータ型。set/listの構成部分や下位型という関係を追加しない。",
        "proper_term_review": "一般的なデータ型名。本文の採用語はバッグとし、製品・機能の固有名として扱わない。",
    },
    "list": {
        "review_reason": "u0303-006のordered/duplicates allowedを確認。u0308-013の集合との比較は順序をもつ実装データ型の選択に関するもの。",
        "hierarchy_review": "動的ロールの値に用いるデータ型。バッグとは順序の有無で区別し、役割の型階層を作らない。",
        "proper_term_review": "一般的なデータ型名。単なる文中の列挙を意味するlistとは文脈で区別する。",
    },
    "reasoning service": {
        "review_reason": "u0310-013とu0311-003の跨頁文を接続し、bare reasoning engine、実質的UIとイベントハンドラの不在、住宅例、limited way distributedの留保を確認。",
        "hierarchy_review": "分散利用の三つの選択肢の一つ。単一のinferenceという基本機能の下位型ではなく、推論エンジンのサービス提供形態である。",
        "proper_term_review": "提供方式の一般名称。住宅事例は具体例であり、この用語の固有名ではない。",
    },
    "knowledge-base/ontology server": {
        "review_reason": "u0311-004の標準化・共有・交換、要求時に領域知識の要素を提供するbroker、GRASPの美術品用語サーバーの例を確認。",
        "hierarchy_review": "分散利用の選択肢。領域知識を提供するサービスとして、タスクテンプレートの実行を提供する手法サービスと区別する。知識モデルの下位型ではない。",
        "proper_term_review": "サービス方式の一般名称。GRASPは欧州研究プロジェクトの固有名であり、このサーバー方式全般の名称ではない。",
    },
    "method service": {
        "review_reason": "u0311-005のタスクテンプレート実装のサービス化、クライアントによる領域知識の提供、別サーバー利用の可能性、原書時点での研究課題という留保をすべて確認。",
        "hierarchy_review": "タスクテンプレートの実装を提供する分散利用の方式。inference methodだけのサービスやtask methodの下位型に限定しない。領域知識はクライアント側から供給する構成。",
        "proper_term_review": "構想としてのサービス方式の名称。製品名ではなく、原書の時点を超えて実用化状況を補わない。",
    },
}

proposals_path = "standards/proposals/draft_025_026_terms.json"
proposals = read(proposals_path)
assert len(proposals) == len(term_reviews) == 17
terms = []
for proposal in proposals:
    term = copy.deepcopy(proposal)
    review = term_reviews[term["en"]]
    for uid in term["source_unit_ids"]:
        assert uid in all_source
    modified_definition = "definition_ja" in review
    if modified_definition:
        term["original_definition_ja"] = term["definition_ja"]
        term["definition_ja"] = review["definition_ja"]
    term.update({k: v for k, v in review.items() if k != "definition_ja"})
    term.update({
        "decision": "accept_with_definition_revision" if modified_definition else "accept",
        "translation_decision": "retain_draft_ja",
        "definition_decision": "revised" if modified_definition else "retain_draft_definition",
        "relations_decision": "retain_draft_relations",
        "independently_checked_source_ids": term["source_unit_ids"],
    })
    terms.append(term)

term_review = {
    "agent": AGENT,
    "status": "independently_reviewed",
    "basis": "凍結されたPDF289–312の原文とdraft全462単位を一つずつ実読。提案17語の全参照元単位を独立確認し、採用訳、定義の条件と範囲、型の上下位・構成・実現・対応関係、固有名称との区別を確認した。図11.1–11.5と表11.1–11.5は原画像でも照合した。",
    "proposal_hash": sha(proposals_path),
    "source_hashes": source_hashes,
    "source_compact_hashes": compact_hashes,
    "term_count": len(terms),
    "decision_counts": dict(Counter(t["decision"] for t in terms)),
    "terms": terms,
    "conceptual_audit": [
        "CommonKADSの六モデルは側面モデルであり、その上下位型階層を作らない。図11.1では五つの分析モデルとソフトウェア側の設計モデルを区別する。",
        "MVCのアプリケーションモデル／ビュー／コントローラはシステムの三つの構成部分。アプリケーションモデルを知識モデル全体や六モデルの上位型と同一視しない。",
        "タスクは目標と入出力、タスク手法は分解と制御、推論は分析時の基本機能、推論手法はその実装計算技法、伝達関数は外部情報交換機能。これらを同じ種類の手法にまとめない。",
        "知識ロールは機能的な役割であり、領域インスタンスが実行時にそれを担う。bindingはその対応関係。ロールのデータ型である集合／バッグ／リストをロール自身の下位型としない。",
        "動的ロールが担う作業記憶と、推論が発見済みの解を記録する内部記憶を区別する。has-solution?/new-solution?は作業記憶を実際に変えずに試す検査である。",
        "構造保存型設計では、分析の情報内容と構造を保持しながら実装詳細を追加する。アーキテクチャ構成要素への対応付け／その具体化と、領域知識の型継承を混同しない。",
        "Model-View-Controller/MVC、SmallTalk-80、COBOL、Prolog、Java、Aion-8、AionDS、AionDS 8.0、Aion、Platinum、GRASP、Homebots、CommonKADS、ODBC、CORBA、SQL、CASEは原資料の固有表記・略称として保持。各出現の綴りを勝手に統一しない。",
        "図11.4の点線はメソッド呼出し、実線は情報アクセス。これらを型継承や部分全体の記号に取り違えない。",
    ],
    "unresolved": [],
}
write("standards/proposals/review_025_026_terms.json", term_review)

state["stage"] = "source_review_complete"
state["reviewed_count"] = 462
state["changed_count"] = len(state["overrides"])
write("workflow/review_025_026_state.json", state)
write("workflow/review_025_026_selfcheck.json", {
    "agent": AGENT,
    "stage": "independent_source_review_validation",
    "reviewed_count": 462,
    "changes_count": sum(len(v["changed_ids"]) for v in validation),
    "packets": validation,
    "term_decisions": term_review["decision_counts"],
    "source_issues_preserved": ["u0309-031"],
    "unresolved_translation_issues": [],
    "final_proofreading_done": False,
    "note": "全原文・draft個別実読の後に実施した補助検査。未検査の最終再校正を合格扱いしていない。",
})
print(json.dumps({
    "reviewed_count": 462,
    "packets": [{"packet_id": v["packet_id"], "count": v["reviewed_count"], "changed_ids": v["changed_ids"], "protected_count": len(v["protected_units_unchanged"]), "allowed_empty": v["permitted_empty_units"]} for v in validation],
    "term_decisions": term_review["decision_counts"],
    "source_issues_preserved": ["u0309-031"],
    "unresolved": [],
}, ensure_ascii=False, indent=2))

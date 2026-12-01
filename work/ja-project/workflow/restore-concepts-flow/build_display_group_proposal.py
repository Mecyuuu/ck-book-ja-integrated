"""Compile reviewed reading groups without editing source or FINAL units."""
from collections import Counter
from pathlib import Path
import hashlib
import json
import re
import sys

P = Path(__file__).resolve().parents[2]
W = P.parents[1]
ACTOR = "/root/restore_concepts_flow"
sys.path.insert(0, str(P))
from display_reviews import load_reading_orders


def load(path):
    return json.loads(path.read_text())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def text_sha(text):
    return hashlib.sha256(text.encode()).hexdigest()


def write(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")
    print(path.relative_to(P), sha(path))


units_list = load(P / "corpus/units.json")
units = {u["id"]: u for u in units_list}
translations = {}
base_files = {}
for path in (P / "translations/final").glob("*.json"):
    for item in load(path).get("translations", []):
        assert item["id"] not in translations
        translations[item["id"]] = item
        base_files[item["id"]] = path
assert sha(P / "corpus/units.json") == "dbcd61e377da6cfae31058d59a17db077e7f2c5b0fcf8135d163f5e1949b71f2"
boundary_file = "workflow/restore-boundary-flow-proposal.json"
samepage_file = "workflow/restore-concepts-flow/samepage-additions-proposal.json"
boundary = load(P / boundary_file)
samepage = load(P / samepage_file)
assert sha(P / samepage_file) == "e5928ec063f36a6463dc5edb9069fec3d1eaafafe1bfb39434e0752edb496887"
assert sha(P / boundary_file) == "2c77fa98305afd2893396b2d66ad2f3f2c63ec544851f92b92657a674135aeef"
assert samepage["input_sha256"] == sha(P / samepage["input_file"])

# All 272 decisions were independently read before creating this receipt.
for decision in samepage["decisions"]:
    for uid in (decision["from"], decision["to"]):
        assert decision["source_en_sha256"][uid] == units[uid]["en_sha256"]
        assert decision["final_ja_sha256"][uid] == text_sha(translations[uid]["ja"])
        assert units[uid]["page"] == decision["pdf_page"]
    assert decision["decision"] in ("continue", "separate")
    assert decision["ja_remove_trailing_hyphen"] is False
assert len(samepage["decisions"]) == len({d["id"] for d in samepage["decisions"]}) == 272
source_receipt = {
    "agent": ACTOR,
    "stage": "independent_source_review",
    "status": "approved",
    "proposal_file": samepage_file,
    "proposal_sha256": sha(P / samepage_file),
    "approved_ids": [d["id"] for d in samepage["decisions"]],
    "approved_continue_ids": [d["id"] for d in samepage["decisions"] if d["decision"] == "continue"],
    "approved_separate_ids": [d["id"] for d in samepage["decisions"] if d["decision"] == "separate"],
    "source_corpus_sha256": sha(P / "corpus/units.json"),
    "reviewed_pairs": 272,
    "reason_ja": (
        "272組すべての原英文・確定日本語の端点と接続の意味を独立に実読した。188組の継続と84組の別ブロックの判定に相違はない。"
        "45件の英単語内ハイフン除去と4件の複合語ハイフン保持、コンマ・句点・閉じ括弧に直結する境界を個別に確認した。"
        "PDF155の用語定義の改行、PDF223/326の字下げを原画像で再確認した。"
        "通常本文中の下線語を図扱いした9箇所も原PDF画像で確認した。"
        "既存カタログ表示が複数の欄を1つの外枠にまとめる場合でも、欄間を同一の文の継続とは判定しない。"
    ),
    "independent_visual_checks": [155, 223, 326, 123, 125, 127, 132, 277, 283, 318, 321, 383],
    "canonical_source_or_translation_mutated": False,
    "unresolved": [],
}
source_receipt_file = "reviews/global/restore-samepage-additions-source.json"
write(P / source_receipt_file, source_receipt)

old = load(P / "workflow/restore-concepts-flow/existing-display-segments.json")
old_overrides = load(P / "workflow/restore-concepts-flow/existing-display-join-overrides.json")
owned = {uid: g["id"] for g in old for uid in g["ids"]}
assert len(owned) == sum(len(g["ids"]) for g in old)
old_by_id = {g["id"]: g for g in old}
old_join_map = {
    (join["from"], join["to"]): join
    for group in old_overrides for join in group["joins"]
}
all_edges = []
for entry in boundary["continuations"]:
    if entry["pages"][0] == entry["pages"][1] or entry.get("kind") == "bibliography":
        bibliography = entry.get("kind") == "bibliography"
        remove = entry.get("left_en_drop_suffix") == "-"
        all_edges.append({
            "from": entry["from"], "to": entry["to"],
            "en": {"joiner": entry["en_joiner"], "remove_trailing_hyphen": remove},
            "ja": {"joiner": entry["ja_joiner"], "remove_trailing_hyphen": remove if bibliography else False},
            "source_proposal": boundary_file,
            "source_decision_id": entry["id"],
            "reason_ja": entry.get("join_reason_ja", entry["reason_ja"]),
            **({"joined_token": entry["joined_token"]} if "joined_token" in entry else {}),
        })
for entry in samepage["decisions"]:
    if entry["decision"] != "continue":
        continue
    all_edges.append({
        "from": entry["from"], "to": entry["to"],
        "en": {"joiner": entry["en_joiner"], "remove_trailing_hyphen": entry["en_remove_trailing_hyphen"]},
        "ja": {"joiner": entry["ja_joiner"], "remove_trailing_hyphen": False},
        "source_proposal": samepage_file,
        "source_decision_id": entry["id"], "reason_ja": entry["reason_ja"],
    })
new_edges = []
owned_decisions = []
for edge in all_edges:
    a, b = owned.get(edge["from"]), owned.get(edge["to"])
    if a or b:
        assert a == b
        previous = old_join_map[(edge["from"], edge["to"])]
        assert previous["en"] == edge["en"] and previous["ja"] == edge["ja"]
        owned_decisions.append({"from": edge["from"], "to": edge["to"], "existing_group_id": a,
                                "source_decision_id": edge["source_decision_id"]})
    else:
        new_edges.append(edge)
edges = {(e["from"], e["to"]): e for e in new_edges}
outgoing = {e["from"]: e["to"] for e in new_edges}
incoming = {e["to"]: e["from"] for e in new_edges}
assert len(edges) == len(new_edges) == len(outgoing) == len(incoming)
components = []
for uid in outgoing:
    if uid in incoming:
        continue
    ids = [uid]
    while ids[-1] in outgoing:
        ids.append(outgoing[ids[-1]])
        assert len(ids) == len(set(ids))
    components.append(ids)
assert sum(len(c) - 1 for c in components) == len(new_edges)
components.sort(key=lambda ids: (units[ids[0]]["page"], units_list.index(units[ids[0]])))

bibliography = {r["id"]: r for r in load(P / "workflow/restore-concepts-flow/bibliography-exact-suffixes.json")}
task_table_starts = {
    "u0146-009", "u0146-011", "u0146-013", "u0150-010", "u0150-012", "u0155-012",
    "u0160-006", "u0163-017", "u0163-019", "u0164-003", "u0166-020", "u0166-023",
    "u0167-005", "u0167-007", "u0172-009", "u0173-003", "u0176-005", "u0176-007",
    "u0177-022", "u0178-005",
}


def kind(ids):
    first = ids[0]
    if all(uid in bibliography for uid in ids):
        return "bibliography"
    if units[first]["en"].startswith("Guideline "):
        return "guideline"
    if first in task_table_starts:
        return "task-characterization"
    if re.match(r"(?:[a-z]\.|\d+\.|–|•|(?:KM|OM|TM)-[a-z])\s", units[first]["en"]):
        return "list-continuation"
    return "paragraph"


def join_text(ids, joins, language, prefixes=False):
    def value(uid):
        if language == "en":
            return units[uid]["en"]
        return bibliography[uid]["ja_prefix"] if prefixes else translations[uid]["ja"]
    result = value(ids[0])
    for previous, following, edge in zip(ids, ids[1:], joins):
        assert (previous, following) == (edge["from"], edge["to"])
        rule = edge[language]
        if rule["remove_trailing_hyphen"]:
            assert result.endswith("-")
            result = result[:-1]
        result += rule["joiner"] + value(following)
    return result


groups = []
for ids in components:
    category = kind(ids)
    joins = [edges[a, b] for a, b in zip(ids, ids[1:])]
    segments = []
    for uid in ids:
        page = units[uid]["page"]
        if not segments or segments[-1]["pdf_page"] != page:
            segments.append({"id": "flow-" + uid, "pdf_page": page, "ids": []})
        segments[-1]["ids"].append(uid)
    for segment in segments:
        segment["joins"] = [edge for edge in joins if edge["from"] in segment["ids"] and edge["to"] in segment["ids"]]
    assert [uid for segment in segments for uid in segment["ids"]] == ids
    assert [segment["pdf_page"] for segment in segments] == sorted({units[uid]["page"] for uid in ids})
    group = {
        "id": "flow-" + ids[0], "kind": category, "ids": ids,
        "page_segments": segments, "joins": joins,
        "source_en_sha256": {uid: units[uid]["en_sha256"] for uid in ids},
        "final_ja_sha256": {uid: text_sha(translations[uid]["ja"]) for uid in ids},
        "reason_ja": "原文・確定訳の継続関係と個別joinを実読し、同じ段落・指針・項目・書誌の分断を表示時のみ接続する。",
        "physical_page_policy": "Keep each page segment at its source page and show continuation links; move no intervening figure, table, or code.",
        "source_unit_details_policy": "Every canonical unit remains available with its original English, translation, notes, and PDF position.",
    }
    if category == "bibliography":
        suffixes = []
        visible = []
        seen = set()
        for uid in ids:
            item = bibliography[uid]
            assert translations[uid]["ja"] == item["ja_prefix"] + item["exact_suffix"]
            assert item["ja_prefix"] == units[uid]["en"]
            suffixes.append({"id": uid, "ja_prefix": item["ja_prefix"], "exact_suffix": item["exact_suffix"],
                             "source_ja_sha256": text_sha(translations[uid]["ja"]), "source_notes": translations[uid].get("notes", [])})
            if item["exact_suffix"] and item["exact_suffix"] not in seen:
                seen.add(item["exact_suffix"])
                visible.append({"source_unit_id": uid, "source_pdf_page": units[uid]["page"], "text": item["exact_suffix"]})
        group["bibliography_suffixes"] = suffixes
        group["visible_bibliography_suffixes"] = visible
        group["bibliography_suffix_policy"] = {
            "detach_exact_suffix_only": True,
            "deduplicate": "exact suffix strings only, preserving first occurrence and source order",
            "placement": "after the citation group's final physical-page segment",
            "preserve_source_attribution": True,
            "canonical_notes": "Retain all source notes in the unit-details view; translated title and Japanese availability suffixes remain visible in the reading view.",
            "edited_translation_fallback": "If a local edit no longer matches the reviewed prefix/suffix, retain the edited text verbatim instead of stripping or dropping it.",
        }
        assert join_text(ids, joins, "ja", prefixes=True) == join_text(ids, joins, "en")
    groups.append(group)

for override in old_overrides:
    base = old_by_id[override["id"]]
    assert override["ids"] == base["ids"]
    assert sha(P / base["source_file"]) == base["source_sha256"]
    assert sha(P / base["final_file"]) == base["final_sha256"]
    override["source_review_file"] = base["source_file"]
    override["source_review_sha256"] = base["source_sha256"]
    override["final_review_file"] = base["final_file"]
    override["final_review_sha256"] = base["final_sha256"]
    override["final_ja_sha256"] = {uid: text_sha(translations[uid]["ja"]) for uid in override["ids"]}
    override["reason_ja"] = "承認済みの所属・順序・カタログ構造を維持し、個別に検証した英語の行末ハイフンと接続空白のみ表示時に補正する。"

structure = load(W / "work/flow/structure.json")
items = {item["id"]: item for page in structure["pages"] for item in page["items"]}
orders = load_reading_orders(units_list)
inline_evidence = load(P / "workflow/restore-concepts-flow/inline-prose-visual-evidence.json")
prose = []
group_owners = {uid: group["id"] for group in groups for uid in group["ids"]}
assert len(group_owners) == sum(len(group["ids"]) for group in groups)
assert not set(group_owners) & set(owned)
for evidence in inline_evidence:
    fid = evidence["figure_id"]
    original = [u["id"] for u in units_list if u.get("item_id") == fid]
    ordered = orders.get(fid, {}).get("approved_unit_order", original)
    assert set(ordered) == set(original) == set(evidence["unit_ids"])
    assert all(uid in group_owners for uid in original)
    assert len({group_owners[uid] for uid in original}) == 1
    assert sha(W / evidence["original_image"]) == evidence["original_image_sha256"]
    assert all(units[uid]["kind"] == "figure_label" for uid in original)
    prose.append({
        "id": fid, "item_id": fid, "pdf_page": evidence["pdf_page"],
        "original_unit_order": original, "unit_order": ordered,
        "source_crop_bbox": items[fid]["crop_bbox"],
        "source_en_sha256": {uid: units[uid]["en_sha256"] for uid in original},
        "display_group_id": group_owners[original[0]],
        "display_policy": "render the reviewed units as normal-sized selectable body text within the group",
        "source_figure_policy": "preserve the original SVG and original crop for source/PDF confirmation; do not render a duplicate miniature text image in the main reading flow",
        "reason_ja": "原PDFの通常段落または番号付き説明の途中にある下線語であり、独立した図や表ではない。下線をグラフィックと検出したため1〜2行の通常本文がSVG扱いされたもの。",
        "visual_evidence": evidence,
    })

underline_associations = {
    "p0122-flow-008": ("u0122-009", "complaint"),
    "p0122-flow-010": ("u0122-010", "hypothesis"),
    "p0131-flow-007": ("u0131-008", "hypothesis"),
    "p0176-flow-010": ("u0176-011", "goal"),
    "p0276-flow-004": ("u0276-020", "case-description"),
    "p0276-flow-006": ("u0276-021", "residence-application"),
    "p0282-flow-011": ("u0282-012", "case-description"),
    "p0282-flow-013": ("u0282-013", "abstraction-knowledge"),
    "p0321-flow-005": ("u0321-056", "abstracted-case-description"),
}
decorations = []
for fid, (uid, term) in underline_associations.items():
    item = items[fid]
    assert not [u for u in units_list if u.get("item_id") == fid]
    assert item["kind"] == "figure" and item["source_ids"] == [] and item["ocr_ids"] == []
    assert 0 < item["crop_bbox"][3] - item["crop_bbox"][1] < 4
    assert term in units[uid]["en"] and uid in group_owners
    image_file = f"tmp/visual-verification/pdf/page-{units[uid]['page']:04}.png"
    decorations.append({
        "id": fid, "item_id": fid, "pdf_page": units[uid]["page"],
        "unit_ids": [], "source_crop_bbox": item["crop_bbox"], "source_graphic_ids": item["graphic_ids"],
        "associated_unit_id": uid, "underlined_source_term": term,
        "source_en_sha256": {uid: units[uid]["en_sha256"]},
        "display_group_id": group_owners[uid],
        "display_policy": "omit this standalone underline-only figure from the reflowed reading layout",
        "source_figure_policy": "preserve original SVG, crop, geometry, and PDF confirmation; this is a typographic underline, not a diagram or table rule",
        "reason_ja": "原PDFで通常本文中の当該語の下線であることを実見した。文字も独立した図の意味も持たず、分断した段落を接続した後に独立の線として表示する必要はない。章区切り線・表罫線は対象外。",
        "visual_evidence": {"file": image_file, "sha256": sha(W / image_file)},
    })

# No reflowed group may jump across a real figure, table, code, or another
# paragraph. Only the explicitly reviewed inline underlines are ignored.
byitem = {}
for unit in units_list:
    byitem.setdefault(unit["item_id"], []).append(unit["id"])
extractions = {entry["item_id"]: entry for entry in load(P / "workflow/restore-figure-prose-extractions-proposal.json")["figure_extractions"]}
inline_ids = {entry["item_id"] for entry in prose}
decoration_ids = {entry["item_id"] for entry in decorations}
page_tokens = {}
for page in structure["pages"]:
    tokens = []
    for item in page["items"]:
        fid = item["id"]
        if fid in decoration_ids:
            continue
        ids = orders.get(fid, {}).get("approved_unit_order", byitem.get(fid, []))
        natural = item["kind"] != "figure" or fid in inline_ids or (
            ids and all(units[uid]["kind"] in ("contents_entry", "index_entry", "text_fragment", "code_comment") for uid in ids)
        )
        if natural:
            tokens.extend(uid for uid in ids if units[uid]["kind"] not in ("running_header", "page_number"))
        else:
            tokens.append("FIGURE:" + fid)
            if fid in extractions:
                tokens.extend(extractions[fid]["extracted_unit_ids"])
    page_tokens[page["page"]] = tokens
for group in groups:
    for segment in group["page_segments"]:
        tokens = page_tokens[segment["pdf_page"]]
        ids = segment["ids"]
        start = tokens.index(ids[0])
        assert tokens[start:start + len(ids)] == ids, (group["id"], ids)

approval_ids = [g["id"] for g in groups] + [g["id"] for g in old_overrides] + [g["id"] for g in prose] + [g["id"] for g in decorations]
assert len(approval_ids) == len(set(approval_ids))
joined_bibliographic_units = {r["id"] for g in groups for r in g.get("bibliography_suffixes", [])}
assert "u0462-013" in joined_bibliographic_units
proposal = {
    "schema": "ck-reviewed-display-groups-v1", "agent": ACTOR, "status": "pending_independent_review",
    "source_corpus_sha256": sha(P / "corpus/units.json"),
    "source_structure_sha256": sha(W / "work/flow/structure.json"),
    "source_pdf_sha256": sha(W / "upload/ck-book.pdf"),
    "groups": groups, "existing_group_join_overrides": old_overrides, "display_as_prose": prose,
    "inline_decorations": decorations,
    "approval_ids": approval_ids,
    "additional_samepage_decisions_already_owned": owned_decisions,
    "independent_samepage_source_review": {"file": source_receipt_file, "sha256": sha(P / source_receipt_file)},
    "inputs": {name: sha(P / name) for name in [
        boundary_file, samepage_file, "workflow/restore-concepts-flow/existing-display-segments.json",
        "workflow/restore-concepts-flow/existing-display-join-overrides.json",
        "workflow/restore-concepts-flow/bibliography-exact-suffixes.json",
        "workflow/restore-concepts-flow/inline-prose-visual-evidence.json",
        "workflow/restore-figure-prose-extractions-proposal.json", "workflow/restore-reading-order-proposal.json",
    ]},
    "base_final_files_sha256": {str(path.relative_to(P)): sha(path) for path in sorted({base_files[uid] for uid in set(group_owners) | set(owned)})},
    "summary": {
        "additional_groups": len(groups), "additional_page_segments": sum(len(g["page_segments"]) for g in groups),
        "additional_units": len(group_owners), "additional_join_rules": len(new_edges),
        "existing_page_segments_with_explicit_join_rules": len(old_overrides), "existing_units": len(owned),
        "additional_candidates_already_in_existing_groups": len(owned_decisions),
        "normal_prose_figures": len(prose), "normal_prose_figure_units": sum(len(e["unit_order"]) for e in prose),
        "inline_underline_figures": len(decorations),
        "bibliography_groups": sum(g["kind"] == "bibliography" for g in groups),
        "bibliography_units_with_exact_suffix_policy": len(joined_bibliographic_units),
        "group_kinds": dict(Counter(g["kind"] for g in groups)),
    },
    "review_method_ja": (
        "全471物理頁境界の監査に由来する継続と、追加272同頁候補の別担当判定を独立再読して統合した。"
        "75候補辺は既存の29表示segment内に既に含まれるため追加所有しない。"
        "図やコードを挟むページ間の継続は元頁を維持するリンクであり、本文を移動しない。"
        "書誌の訳題・日本語注記は確定訳に実在するexact suffixだけを分離し、書誌本文の後へ可視表示する。"
        "ハイフンは承認した各境界だけに適用する。独立の短い線として検出されていた通常本文9語の下線は原PDFで実見し、"
        "原SVGへ保持したまま読書表示の独立figureから除く。全104新規segmentが、これらの下線を除く実際のフローで連続することを検査した。"
        "元の9499原文単位、FINAL翻訳、元SVGは一切変更しない。"
    ),
    "unresolved": [],
}
write(P / "workflow/restore-display-groups-proposal.json", proposal)

review_lines = []
for group in groups:
    ids = group["ids"]
    review_lines.extend(["\nGROUP " + group["id"] + " / " + group["kind"], "IDS " + " ".join(ids),
                         "EN " + join_text(ids, group["joins"], "en")])
    ja = join_text(ids, group["joins"], "ja", prefixes=group["kind"] == "bibliography")
    if group["kind"] == "bibliography":
        ja += "".join(row["text"] for row in group["visible_bibliography_suffixes"])
    review_lines.append("JA " + ja)
    for edge in group["joins"]:
        review_lines.append("JOIN " + json.dumps(edge, ensure_ascii=False))
(P / "workflow/restore-concepts-flow/display-groups-review.txt").write_text("\n".join(review_lines) + "\n")
print(json.dumps(proposal["summary"], ensure_ascii=False))

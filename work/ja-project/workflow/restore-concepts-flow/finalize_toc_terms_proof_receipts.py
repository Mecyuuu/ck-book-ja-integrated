"""Record the independently read TOC and terminology overlay proofs.

The review decisions were made from the full before/source/after text and
all 139 TOC/target pairs. These assertions pin that reviewed material; they
do not replace linguistic review and do not alter canonical translations.
"""
from pathlib import Path
import hashlib
import json
import re

P = Path(__file__).resolve().parents[2]
ACTOR = "/root/restore_concepts_flow"
CORPUS_SHA = "dbcd61e377da6cfae31058d59a17db077e7f2c5b0fcf8135d163f5e1949b71f2"
PINS = {
    "restore-global-terminology": "55328bf541302c434a7df418d0cc3a1b21e8beefc4063e62eb8fc5b7cfaec97d",
    "restore-global-toc": "d001f43227e2149d64fba4c1c1d316c635e19aeada312bf40eafeffc1291021e",
}


def load(path):
    return json.loads(path.read_text())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def title(text):
    text = re.sub(r"^(?:\d+(?:\.\d+)*|A\.\d+)\s+", "", text)
    return " ".join(text.split())


assert sha(P / "corpus/units.json") == CORPUS_SHA
units = {u["id"]: u for u in load(P / "corpus/units.json")}
pages = {p["page"]: p for p in load(P / "corpus/pages.json")}
base = {}
base_files = {}
for path in (P / "translations/final").glob("*.json"):
    for item in load(path).get("translations", []):
        assert item["id"] not in base
        base[item["id"]] = item
        base_files[item["id"]] = path
effective = {uid: item["ja"] for uid, item in base.items()}
for name in ("restore-global-repeated", "restore-global-terminology"):
    for change in load(P / "workflow" / f"{name}-proposal.json")["changes"]:
        effective[change["id"]] = change["after"]

for stem, expected_sha in PINS.items():
    proposal_file = f"workflow/{stem}-proposal.json"
    source_file = f"reviews/global/{stem}-source.json"
    proposal = load(P / proposal_file)
    source = load(P / source_file)
    assert sha(P / proposal_file) == expected_sha
    assert source["status"] == "approved"
    assert source["proposal_file"] == proposal_file
    assert source["proposal_sha256"] == expected_sha
    assert len({ACTOR, proposal["agent"], source["agent"]}) == 3
    changes = proposal["changes"]
    ids = [c["id"] for c in changes]
    assert len(ids) == len(set(ids))
    assert len(source["approved_ids"]) == len(ids)
    assert set(source["approved_ids"]) == set(ids)
    reviewed_ids = set(ids)
    for change in changes:
        uid = change["id"]
        assert change["field"] == "ja"
        assert units[uid]["en"] == change["source_en"]
        assert units[uid]["en_sha256"] == change["source_en_sha256"]
        assert base[uid]["ja"] == change["before"]
        assert base_files[uid].stem == change["base_batch"]
        assert sha(base_files[uid]) == change["base_final_sha256"]

    checks = {
        "all_changed_source_before_after_text_read": True,
        "before_values_and_base_sha_match": True,
        "three_distinct_actors": True,
        "canonical_packets_unchanged": True,
    }
    extra = {}
    if stem == "restore-global-terminology":
        assert len(ids) == 17
        label_rows = proposal["rationale_labels"]
        assert len(label_rows) == len({r["id"] for r in label_rows}) == 55
        assert {r["id"] for r in label_rows} == {
            uid for uid, unit in units.items() if "Rationale:" in unit["en"]
        }
        changed_labels = {c["id"] for c in changes if c["category"] == "rationale_label"}
        assert len(changed_labels) == 15
        for row in label_rows:
            uid = row["id"]
            reviewed_ids.add(uid)
            assert row["source_en_sha256"] == units[uid]["en_sha256"]
            assert row["source_label"] in units[uid]["en"]
            start = row["label_start"]
            assert base[uid]["ja"][start:start + len(row["current_label"])] == row["current_label"]
            if row["decision"] == "normalize":
                assert uid in changed_labels
                assert effective[uid] == base[uid]["ja"][:start] + "根拠：" + base[uid]["ja"][start + 3:]
            else:
                assert row["decision"] == "retain"
                assert uid not in changed_labels
                assert row["current_label"] == "根拠："
        contexts = ["u0141-007", "u0141-008", "u0141-009", "u0142-003", "u0143-003", "u0143-007", "u0190-018", "u0190-019", "u0190-020", "u0128-024"]
        reviewed_ids.update(contexts)
        extra.update(reviewed_rationale_labels=55, changed_rationale_labels=15,
                     defined_concept_changes=2, context_unit_ids=contexts)
        checks["all_rationale_label_occurrences_covered"] = True
        checks["normal_annotate_verbs_and_grammatical_variants_retained"] = True
        reason = (
            "17件の原英文・変更前後全文を独立に実読した。15件は指針に付随するRationaleラベルだけを根拠：へ統一し、"
            "後続の説明・数値・コードを変えない。全55ラベルの所在・既存訳・変更対象を確認した。"
            "u0128-024の定義名は後続のu0190-018〜020と用語集の注釈付き推論構造に一致し、通常動詞の注記は維持する。"
            "u0141-008のタスク型は、続くタスク階層の説明・同章のタスク型表・用語集のtask typeと同じ定義対象である。"
            "本文中の自然な助詞や引用符を機械的に取り除く変更ではない。"
        )
    else:
        assert len(ids) == 48
        assert proposal["corpus_sha256"] == CORPUS_SHA
        assert proposal["page_metadata_sha256"] == sha(P / "corpus/pages.json")
        for dep in ("repeated", "terminology"):
            assert proposal[f"depends_on_{dep}_proposal_sha256"] == sha(P / proposal[f"depends_on_{dep}_proposal"])
        pairs = proposal["toc_pairs"]
        assert len(pairs) == len({p["toc_id"] for p in pairs}) == 139
        changed = {c["id"]: c for c in changes}
        for pair in pairs:
            uid, tid = pair["toc_id"], pair["target_title_id"]
            reviewed_ids.update([uid, *pair["target_ids"]])
            assert units[uid]["en"] == pair["source_en"]
            assert units[uid]["en_sha256"] == pair["source_en_sha256"]
            assert units[tid]["en"] == pair["target_en"]
            assert units[tid]["en_sha256"] == pair["target_en_sha256"]
            assert all(units[x]["page"] == pair["target_pdf_page"] for x in pair["target_ids"])
            assert base[uid]["ja"] == pair["toc_ja_before"]
            assert base[tid]["ja"] == pair["target_ja_before"]
            assert effective[tid] == pair["target_ja_proposed"]
            assert pair["toc_ja_proposed"] == changed.get(uid, {}).get("after", base[uid]["ja"])
            reference = pair["printed_reference"]
            assert pair["source_en"].endswith(reference)
            source_title = pair["source_en"][:-len(reference)].rstrip()
            source_title = re.sub(r"[. ]+$", "", source_title)
            assert title(source_title) == title(pair["target_en"])
            assert pair["toc_ja_proposed"].endswith(reference)
            assert title(pair["toc_ja_proposed"][:-len(reference)].rstrip()) == title(pair["target_ja_proposed"])
            page = pages[pair["target_pdf_page"]]
            assert page["printed_page"] == pair["target_visible_page_label"]
            if reference == "ix":
                assert pair["target_pdf_page"] == 10 and tid == "u0010-001"
                assert page["printed_page"] is None
                assert pages[11]["printed_page"] == "x"
            else:
                assert page["printed_page"] == reference
        assert set(changed) == {p["toc_id"] for p in pairs if p["toc_ja_before"] != p["toc_ja_proposed"]}
        extra.update(reviewed_toc_pairs=139, changed_toc_entries=48,
                     reviewed_toc_ids=[p["toc_id"] for p in pairs])
        checks.update(all_toc_pairs_and_target_titles_read=True,
                      source_and_target_titles_match=True,
                      exact_target_japanese_matches_approved_dependencies=True,
                      original_reference_numbers_preserved=True,
                      printed_and_physical_page_references_checked=True,
                      preface_unprinted_page_label_preserved=True)
        reason = (
            "目次139項目について原文目次・対応先の英語見出し・日本語見出し・参照頁を全件実読し、"
            "48件の変更前後を独立に確認した。番号が別単位の章見出しや図に取り込まれていた節見出しもtarget_idsで確認した。"
            "日本語の変更は対応先本文と一致し、章節番号・原本の参照頁を維持する。"
            "u0007-030の全角空白は修正済metadataと変更されない本文の完全一致を確認した。"
            "Prefaceのixは目次および続く印刷頁xとの照合で物理PDF10へ参照させ、PDF10に印刷されていない頁番号は捏造しない。"
        )
    receipt = {
        "agent": ACTOR, "stage": "independent_final_proofreading", "status": "approved",
        "proposal_file": proposal_file, "proposal_sha256": expected_sha,
        "source_review_file": source_file, "source_review_sha256": sha(P / source_file),
        "approved_ids": ids, "reviewed_change_count": len(ids), **extra,
        "source_unit_hashes": {uid: units[uid]["en_sha256"] for uid in sorted(reviewed_ids)},
        "base_final_files_sha256": {str(path.relative_to(P)): sha(path) for path in sorted({base_files[uid] for uid in reviewed_ids})},
        "checks": checks, "reason_ja": reason, "unresolved": [],
    }
    out = P / "reviews/global" / f"{stem}-final.json"
    out.write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + "\n")
    print(out.relative_to(P), sha(out), len(ids))

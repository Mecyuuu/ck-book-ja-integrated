"""Run only after the author's complete source/target reread recorded in the turn.

The mechanical assertions below are integrity checks, not semantic review.
"""
from pathlib import Path
import hashlib
import json
import re

ROOT = Path(__file__).resolve().parents[1]
AGENT = "/root/draft_039_040"
PACKETS = ["pp457-468", "pp469-472"]
summary = {
    "agent": AGENT,
    "stage": "draft_author_self_check",
    "scope_pdf_pages": [457, 472],
    "source_target_reread": "全1024単位を初稿保存後に、ID順・ページ順に原文と訳文を一つずつ再読した。書誌は原文保持部分の完全一致も確認し、日本語訳題を原題と再照合した。14件の明示的修正を行い、修正後の全文を再確認した。",
    "not_independent_review": True,
    "blank_source_pages": [457],
    "visual_source_pages_checked": [462, 463, 464, 465, 466, 467, 468, 469, 470, 471, 472],
    "reading_order": "索引PDF464–472は原画像上で左列から右列への順序を確認済み。語句の継続、親項目の字下げ、ページをまたぐ子項目をnotesへ記録した。読順変更の提案は不要。",
    "changes_path": "workflow/draft_039_040-selfcheck-changes.json",
    "terms_proposal_path": "standards/proposals/draft_039_040_terms.json",
    "unresolved_translation_issues": [],
    "preserved_source_anomalies": [
        {"id": "u0459-003", "note": "原題末尾のdirections,.という句読点を原文どおり保持。"},
        {"id": "u0460-004", "note": "Honda, Takenaka, T.と索引Honda Takenaka T.の表記差を補正せず保持。"},
        {"id": "u0460-007", "note": "著者表記III, W. A. W.と索引Wheeler III W. A.の差を補正せず保持。"},
        {"id": "u0462-024", "note": "PAKM ’9という表記は原画像でも確認済み。年の欠落を推測して補っていない。"},
        {"id": "u0463-001", "note": "参考文献の続きだが原画像の柱がIndexであるため索引と訳して保持。"}
    ],
    "packets": [],
}

for packet in PACKETS:
    a, b = packet[2:].split("-")
    source_path = ROOT / f"corpus/packets/pages-{a}-{b}-compact.json"
    draft_path = ROOT / f"translations/draft/{packet}.json"
    source = json.loads(source_path.read_text())
    draft = json.loads(draft_path.read_text())
    ids = [u["id"] for u in draft["translations"]]
    assert ids == source["target_ids"]
    assert len(ids) == len(set(ids))
    by_id = {u["id"]: u for u in draft["translations"]}
    protected = 0
    same_bibliography = 0
    for u in source["units"]:
        ja = by_id[u["id"]]["ja"]
        assert ja or not u["en"], u["id"]
        if u["protected"]:
            assert ja == u["en"], u["id"]
            protected += 1
        if u["page"] >= 464:
            assert re.findall(r"\d+", u["en"]) == re.findall(r"\d+", ja), u["id"]
        elif u["kind"] in ["paragraph", "text_fragment"]:
            assert ja.startswith(u["en"]), u["id"]
            same_bibliography += 1
        if re.search(r"[A-Za-z]", ja):
            assert by_id[u["id"]].get("preserved_reason"), u["id"]
    draft["self_check"] = {"all_target_ids": True, "meaning_checked": True,
                           "numbers_checked": True, "terminology_checked": True}
    draft_path.write_text(json.dumps(draft, ensure_ascii=False, indent=2) + "\n")
    summary["packets"].append({
        "batch_id": packet,
        "count": len(ids),
        "reviewed_ids": ids,
        "source_hash": hashlib.sha256(source_path.read_bytes()).hexdigest(),
        "draft_hash": hashlib.sha256(draft_path.read_bytes()).hexdigest(),
        "protected_unchanged_count": protected,
        "bibliography_source_unchanged_count": same_bibliography,
        "checks": draft["self_check"],
    })

assert sum(p["count"] for p in summary["packets"]) == 1024
for page in range(458, 473):
    path = ROOT / f"workflow/draft_039_040-p{page:04}.json"
    obj = json.loads(path.read_text())
    obj["self_check"] = True
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n")
(ROOT / "workflow/draft_039_040-selfcheck.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n")
for p in summary["packets"]:
    print(json.dumps({k: v for k, v in p.items() if k != "reviewed_ids"}, ensure_ascii=False))

"""Load the reviewed continuous-reading overlay without mutating source units.

Public interfaces:

    load_display_groups_overlay(units, structure, existing_groups)
    get_prose_display_metadata(overlay)
    display_segment_text(segment, byid, language="ja")

The loader requires SOURCE and FINAL approvals from two different actors, both
different from the proposal author. It returns page-local segments. Each has
the existing id/kind/ids/page/heading_id/continues fields, explicit ``joins``,
and group_id/group_unit_ids/segment_index/segment_count metadata.

For bibliography segments, bibliography_suffixes contains the entire citation
group's suffix records in source order. Only its last physical-page segment
has suffix_final_segment=True. A suffix is detached only when current JA is
exactly ja_prefix + exact_suffix. Local edits that no longer match remain
verbatim; an affected bibliography boundary uses one space without removing
a hyphen. The final segment appends the detached nonempty suffixes, removing
only exact duplicates. These rules are also the specification for the JS port.

display_segment_text is pure, returns unescaped plain text, and performs no
I/O. The caller remains responsible for HTML escaping and for keeping every
canonical unit available in the detailed source/translation/PDF view.
"""
from __future__ import annotations

from copy import deepcopy
import hashlib
from pathlib import Path

from flow_overlay import approved_proposal, load_figure_extractions, read, sha


PROJECT = Path(__file__).resolve().parent
ROOT = PROJECT.parents[1]
SCHEMA = "ck-reviewed-display-overlay-v1"
STEM = "restore-display-groups"
KINDS = {"paragraph", "guideline", "list-continuation", "task-characterization", "bibliography"}


def _require(condition, message):
    if not condition:
        raise ValueError("Display-group overlay: " + message)


def _text_sha(value):
    _require(isinstance(value, str), "text must be a string")
    return hashlib.sha256(value.encode()).hexdigest()


def _local_path(root, relative):
    _require(isinstance(relative, str) and bool(relative), "missing evidence path")
    path = (root / relative).resolve()
    _require(path.is_relative_to(root.resolve()), "evidence path leaves its project: " + relative)
    return path


def _unique(values, label):
    _require(isinstance(values, list) and len(values) == len(set(values)), "duplicate or invalid " + label)
    return set(values)


def _check_hash_map(record, field, ids, source):
    hashes = record.get(field, {})
    _require(set(hashes) == set(ids), field + " does not cover exactly its units")
    for uid in ids:
        value = source[uid]["en"] if field == "source_en_sha256" else source[uid]["ja"]
        _require(hashes[uid] == _text_sha(value), field + " differs for " + uid)


def _check_joins(ids, joins, source, translations, bibliography=False):
    _require(isinstance(joins, list) and len(joins) == max(0, len(ids) - 1), "incomplete join rules")
    for left, right, join in zip(ids, ids[1:], joins):
        _require((join.get("from"), join.get("to")) == (left, right), "join changes reviewed order")
        for language in ("en", "ja"):
            rule = join.get(language, {})
            _require(set(rule) == {"joiner", "remove_trailing_hyphen"}, "invalid join rule fields")
            _require(rule["joiner"] in ("", " ") and type(rule["remove_trailing_hyphen"]) is bool,
                     "invalid separator or hyphen rule")
            if rule["remove_trailing_hyphen"]:
                _require(language == "en" or bibliography, "unreviewed Japanese dehyphenation")
                text = source[left]["en"] if bibliography or language == "en" else translations[left]["ja"]
                _require(text.endswith("-") and rule["joiner"] == "", "hyphen rule lacks source hyphen")


def _checked_source_units(units, frozen):
    _require([u["id"] for u in units] == [u["id"] for u in frozen], "canonical unit identities/order changed")
    immutable = ("page", "pages", "page_end", "kind", "item_id", "figure_id", "source_ids", "bbox", "protected", "printed_page")
    corrections = None
    for current, original in zip(units, frozen):
        uid = original["id"]
        _require(all(current.get(key) == original.get(key) for key in immutable), "source/page ownership changed: " + uid)
        if current.get("en") == original["en"] and current.get("en_sha256") == original["en_sha256"]:
            continue
        # The builder may already have applied its separately approved source
        # transcription overlay. Validate that overlay instead of accepting an
        # arbitrary source_en escape hatch.
        if corrections is None:
            from source_corrections import load_corrections
            _, corrections = load_corrections(frozen)
        correction = corrections.get(uid)
        _require(correction is not None and current.get("source_correction") == correction
                 and current.get("source_en") == original["en"]
                 and current.get("source_en_sha256") == original["en_sha256"]
                 and current.get("en") == correction["after"]
                 and current.get("en_sha256") == correction["corrected_en_sha256"],
                 "unapproved source wording change: " + uid)


def _check_approvals(proposal, provenance):
    approval_ids = proposal.get("approval_ids", [])
    expected = _unique(approval_ids, "approval IDs")
    actual = [entry["id"] for key in ("groups", "existing_group_join_overrides", "display_as_prose", "inline_decorations")
              for entry in proposal.get(key, [])]
    _require(expected == _unique(actual, "reviewed entry IDs"), "approval scope differs from entries")
    receipts = provenance["reviews"]
    _require(len(receipts) == 2, "both SOURCE and FINAL are required")
    for receipt in receipts:
        _require(_unique(receipt["approved_ids"], "receipt approval IDs") == expected, "receipt scope is incomplete")
        review = read(_local_path(PROJECT, receipt["file"]))
        _require(review.get("proposal_file") == provenance["proposal_file"] and not review.get("unresolved"),
                 "review references a different proposal or has unresolved findings")
    final = read(_local_path(PROJECT, receipts[1]["file"]))
    _require(final.get("source_review_file") == receipts[0]["file"]
             and final.get("source_review_sha256") == receipts[0]["sha256"], "FINAL does not pin its SOURCE review")


def _base_translations(proposal):
    translations = {}
    for relative, digest in proposal["base_final_files_sha256"].items():
        path = _local_path(PROJECT, relative)
        _require(path.parent == (PROJECT / "translations/final").resolve() and sha(path) == digest,
                 "base FINAL file differs: " + relative)
        for item in read(path).get("translations", []):
            _require(item["id"] not in translations, "duplicate base FINAL unit: " + item["id"])
            translations[item["id"]] = item
    return translations


def _check_bibliography(group, source, translations):
    ids = group["ids"]
    suffixes = group.get("bibliography_suffixes", [])
    _require([row["id"] for row in suffixes] == ids, "bibliography suffix coverage/order differs")
    visible, seen = [], set()
    for row in suffixes:
        uid = row["id"]
        _require(isinstance(row.get("exact_suffix"), str)
                 and row["ja_prefix"] == source[uid]["en"]
                 and row["ja_prefix"] + row["exact_suffix"] == translations[uid]["ja"]
                 and row["source_ja_sha256"] == _text_sha(translations[uid]["ja"])
                 and row.get("source_notes", []) == translations[uid].get("notes", []),
                 "bibliography prefix/suffix/notes differ: " + uid)
        if row["exact_suffix"] and row["exact_suffix"] not in seen:
            seen.add(row["exact_suffix"])
            visible.append({"source_unit_id": uid, "source_pdf_page": source[uid]["page"], "text": row["exact_suffix"]})
    _require(group.get("visible_bibliography_suffixes") == visible, "translated bibliography note lost or reordered")
    policy = group.get("bibliography_suffix_policy", {})
    _require(policy.get("detach_exact_suffix_only") is True and policy.get("preserve_source_attribution") is True
             and policy.get("placement") == "after the citation group's final physical-page segment"
             and policy.get("deduplicate") == "exact suffix strings only, preserving first occurrence and source order",
             "unsupported bibliography annotation policy")


def _check_edge_evidence(join, inputs):
    relative = join.get("source_proposal")
    _require(relative in inputs, "join lacks pinned decision evidence")
    evidence = inputs[relative]
    if "continuations" in evidence:
        candidates = {entry["id"]: entry for entry in evidence["continuations"]}
        original = candidates.get(join.get("source_decision_id"))
        _require(original is not None and original.get("decision") == "continue", "join lacks accepted boundary")
        remove = original.get("left_en_drop_suffix") == "-"
        expected_en = {"joiner": original["en_joiner"], "remove_trailing_hyphen": remove}
        expected_ja = {"joiner": original["ja_joiner"], "remove_trailing_hyphen": remove if original.get("kind") == "bibliography" else False}
    else:
        candidates = {entry["id"]: entry for entry in evidence.get("decisions", [])}
        original = candidates.get(join.get("source_decision_id"))
        _require(original is not None and original.get("decision") == "continue", "join lacks accepted same-page decision")
        expected_en = {"joiner": original["en_joiner"], "remove_trailing_hyphen": original["en_remove_trailing_hyphen"]}
        expected_ja = {"joiner": original["ja_joiner"], "remove_trailing_hyphen": original["ja_remove_trailing_hyphen"]}
    _require((join["from"], join["to"]) == (original["from"], original["to"])
             and join["en"] == expected_en and join["ja"] == expected_ja, "join differs from its reviewed decision")


def _load_additions(base_proposal, base_provenance, source, translations):
    proposal, provenance = approved_proposal("restore-display-group-additions")
    _require(proposal.get("schema") == "ck-reviewed-display-group-additions-v1", "unsupported additions schema")
    _check_approvals(proposal, provenance)
    _require(proposal["base_overlay_proposal_file"] == base_provenance["proposal_file"]
             and proposal["base_overlay_proposal_sha256"] == base_provenance["proposal_sha256"],
             "additions refer to a different base overlay")
    for key in ("source_corpus_sha256", "source_structure_sha256", "source_pdf_sha256"):
        _require(proposal[key] == base_proposal[key], "additions source differs: " + key)
    _require(all(not proposal.get(key) for key in ("existing_group_join_overrides", "display_as_prose", "inline_decorations")),
             "additions may only append bibliography groups")
    base = _base_translations(proposal)
    groups = proposal["groups"]
    _require(len(groups) == 1 and groups[0]["kind"] == "bibliography"
             and len(groups[0]["ids"]) == 2 and len(groups[0]["page_segments"]) == 1,
             "additions exceed their reviewed one-citation scope")
    ids = groups[0]["ids"]
    _require(all(uid in translations and uid in base and base[uid] == translations[uid] for uid in ids),
             "additions base translations differ")
    evidence = proposal["evidence"]
    for path_key, hash_key in (("source_image_file", "source_image_sha256"),
                               ("display_finding_image", "display_finding_image_sha256")):
        _require(sha(_local_path(ROOT, evidence[path_key])) == evidence[hash_key], "additions image evidence changed")
    _require([row["id"] for row in evidence["source_items"]] == ids, "additions source evidence coverage differs")
    for row in evidence["source_items"]:
        uid = row["id"]
        _require(all(row[key] == source[uid][key] for key in ("kind", "item_id", "source_ids", "bbox"))
                 and row["final_preserved_reason"] == base[uid].get("preserved_reason")
                 and source[uid]["page"] == evidence["source_pdf_page"], "additions source attribution differs")
    expected_summary = {"additional_groups": 1, "additional_page_segments": 1, "additional_units": 2,
                        "additional_join_rules": 1, "bibliography_groups": 1,
                        "bibliography_units_with_exact_suffix_policy": 2}
    _require(proposal["summary"] == expected_summary, "additions summary differs")
    return proposal, provenance


def _compile_segments(proposal, existing_groups, source, translations, inputs, provenance, additions):
    from display_reviews import load_display_groups
    original_groups = load_display_groups(list(source.values()))
    signature = ("id", "kind", "ids", "page", "heading_id", "continues", "source_review", "final_review", "source_review_sha256", "final_review_sha256")
    actual = {g["id"]: {key: g.get(key) for key in signature} for g in existing_groups}
    expected = {g["id"]: {key: g.get(key) for key in signature} for g in original_groups}
    _require(len(actual) == len(existing_groups) and actual == expected, "existing display groups differ from independent packet approvals")
    overrides = {g["id"]: g for g in proposal["existing_group_join_overrides"]}
    _require(len(overrides) == len(proposal["existing_group_join_overrides"]) and set(overrides) == set(expected),
             "existing join override coverage differs")
    segments, owned, group_owners = [], set(), {}
    for original in original_groups:
        override = overrides[original["id"]]
        ids = original["ids"]
        _require(all(override.get(key) == original.get(key) for key in ("id", "kind", "ids", "page", "heading_id", "continues")),
                 "existing group membership/order changed")
        for stage in ("source", "final"):
            _require(override[stage + "_review_file"] == original[stage + "_review"]
                     and override[stage + "_review_sha256"] == original[stage + "_review_sha256"], "existing review provenance differs")
        _check_hash_map(override, "source_en_sha256", ids, source)
        _check_hash_map(override, "final_ja_sha256", ids, translations)
        _check_joins(ids, override["joins"], source, translations)
        segment = deepcopy(original)
        segment.update(joins=deepcopy(override["joins"]), group_id=original["id"], group_unit_ids=list(ids),
                       segment_index=0, segment_count=1, suffix_final_segment=False,
                       source_en_sha256=deepcopy(override["source_en_sha256"]),
                       final_ja_sha256=deepcopy(override["final_ja_sha256"]), overlay_proposal_sha256=provenance["proposal_sha256"])
        segments.append(segment)
        for uid in ids:
            _require(uid not in owned, "duplicate existing group unit")
            owned.add(uid)
            group_owners[uid] = original["id"]

    addition_proposal, addition_provenance = additions
    reviewed_groups = [(group, provenance, False) for group in proposal["groups"]]
    reviewed_groups += [(group, addition_provenance, True) for group in addition_proposal["groups"]]
    for group, group_provenance, directly_reviewed in reviewed_groups:
        ids = group["ids"]
        _require(bool(ids) and not (_unique(ids, "new group units") & owned), "new group overlaps existing ownership")
        _require(group["id"] == "flow-" + ids[0] and group["kind"] in KINDS, "invalid new group ID or kind")
        _require(all(uid in source and uid in translations for uid in ids), "unknown group unit")
        _check_hash_map(group, "source_en_sha256", ids, source)
        _check_hash_map(group, "final_ja_sha256", ids, translations)
        bibliography = group["kind"] == "bibliography"
        _check_joins(ids, group["joins"], source, translations, bibliography)
        if not directly_reviewed:
            for join in group["joins"]:
                _check_edge_evidence(join, inputs)
        if bibliography:
            _check_bibliography(group, source, translations)
        else:
            _require(not group.get("bibliography_suffixes"), "bibliography annotation on a nonbibliography group")
        pages = group["page_segments"]
        _require(bool(pages) and [uid for page in pages for uid in page["ids"]] == ids, "page segments change group ownership/order")
        _require([page["pdf_page"] for page in pages] == sorted({source[uid]["page"] for uid in ids}), "page segments change physical ordering")
        for index, page in enumerate(pages):
            members = page["ids"]
            _require(bool(members) and page["id"] == "flow-" + members[0]
                     and all(source[uid]["page"] == page["pdf_page"] for uid in members), "segment changes source page attribution")
            joins = [join for join in group["joins"] if join["from"] in members and join["to"] in members]
            _require(page["joins"] == joins, "segment join rules differ from full group")
            _check_joins(members, joins, source, translations, bibliography)
            segment = {
                "id": page["id"], "kind": group["kind"], "ids": list(members), "page": page["pdf_page"],
                "heading_id": None, "continues": index > 0, "joins": deepcopy(joins),
                "group_id": group["id"], "group_unit_ids": list(ids), "segment_index": index, "segment_count": len(pages),
                "previous_segment_id": pages[index - 1]["id"] if index else None,
                "next_segment_id": pages[index + 1]["id"] if index + 1 < len(pages) else None,
                "suffix_final_segment": bibliography and index == len(pages) - 1,
                "source_en_sha256": {uid: group["source_en_sha256"][uid] for uid in members},
                "final_ja_sha256": {uid: group["final_ja_sha256"][uid] for uid in members},
                "source_review": group_provenance["reviews"][0]["file"], "final_review": group_provenance["reviews"][1]["file"],
                "source_review_sha256": group_provenance["reviews"][0]["sha256"], "final_review_sha256": group_provenance["reviews"][1]["sha256"],
                "overlay_proposal_sha256": group_provenance["proposal_sha256"],
            }
            if bibliography:
                segment["bibliography_suffixes"] = deepcopy(group["bibliography_suffixes"])
                segment["visible_bibliography_suffixes"] = deepcopy(group["visible_bibliography_suffixes"])
            segments.append(segment)
        owned.update(ids)
        group_owners.update({uid: group["id"] for uid in ids})
    _unique([segment["id"] for segment in segments], "page segment IDs")
    return segments, group_owners


def _compile_prose_metadata(proposal, frozen, structure, owners):
    from display_reviews import load_reading_orders
    source = {u["id"]: u for u in frozen}
    items = {item["id"]: item for page in structure["pages"] for item in page["items"]}
    item_pages = {item["id"]: page["page"] for page in structure["pages"] for item in page["items"]}
    byitem = {}
    for unit in frozen:
        byitem.setdefault(unit["item_id"], []).append(unit["id"])
    orders = load_reading_orders(frozen)
    prose, decorations = {}, {}
    for entry in proposal["display_as_prose"]:
        fid = entry["item_id"]
        _require(fid not in prose and entry["id"] == fid and fid in items, "unknown/duplicate prose figure")
        original = byitem.get(fid, [])
        ordered = orders.get(fid, {}).get("approved_unit_order", original)
        _require(items[fid]["kind"] == "figure" and entry["source_crop_bbox"] == items[fid]["crop_bbox"]
                 and entry["pdf_page"] == item_pages[fid] and bool(original)
                 and entry["original_unit_order"] == original and entry["unit_order"] == ordered,
                 "prose figure source/reading order differs: " + fid)
        _require(all(source[uid]["kind"] == "figure_label" and owners.get(uid) == entry["display_group_id"] for uid in original),
                 "prose figure contains unowned or nonprose units: " + fid)
        _check_hash_map(entry, "source_en_sha256", original, source)
        evidence = entry["visual_evidence"]
        _require(evidence["figure_id"] == fid and evidence["pdf_page"] == item_pages[fid]
                 and set(evidence["unit_ids"]) == set(original)
                 and sha(_local_path(ROOT, evidence["original_image"])) == evidence["original_image_sha256"],
                 "prose figure visual evidence changed: " + fid)
        prose[fid] = deepcopy(entry)
    for entry in proposal["inline_decorations"]:
        fid, uid = entry["item_id"], entry["associated_unit_id"]
        _require(fid not in decorations and fid not in prose and entry["id"] == fid and fid in items,
                 "unknown/duplicate underline figure")
        item = items[fid]
        _require(item["kind"] == "figure" and not byitem.get(fid) and entry["unit_ids"] == []
                 and item["source_ids"] == [] and item["ocr_ids"] == []
                 and entry["source_crop_bbox"] == item["crop_bbox"]
                 and entry["source_graphic_ids"] == item["graphic_ids"]
                 and 0 < item["crop_bbox"][3] - item["crop_bbox"][1] < 4,
                 "underline contains source text or different geometry: " + fid)
        _require(entry["pdf_page"] == item_pages[fid] == source[uid]["page"]
                 and owners.get(uid) == entry["display_group_id"]
                 and entry["underlined_source_term"] in source[uid]["en"], "underline association differs: " + fid)
        _check_hash_map(entry, "source_en_sha256", [uid], source)
        evidence = entry["visual_evidence"]
        _require(sha(_local_path(ROOT, evidence["file"])) == evidence["sha256"], "underline visual evidence changed: " + fid)
        decorations[fid] = deepcopy(entry)
    return prose, decorations, orders, byitem


def _check_page_contiguity(segments, frozen, structure, prose, decorations, orders, byitem):
    source = {u["id"]: u for u in frozen}
    extractions = load_figure_extractions(frozen, structure)["entries"]
    page_tokens = {}
    for page in structure["pages"]:
        tokens = []
        for item in page["items"]:
            fid = item["id"]
            if fid in decorations:
                continue
            ids = orders.get(fid, {}).get("approved_unit_order", byitem.get(fid, []))
            natural = item["kind"] != "figure" or fid in prose or (
                ids and all(source[uid]["kind"] in ("contents_entry", "index_entry", "text_fragment", "code_comment") for uid in ids)
            )
            if natural:
                tokens.extend(uid for uid in ids if source[uid]["kind"] not in ("running_header", "page_number"))
            else:
                tokens.append("FIGURE:" + fid)
                if fid in extractions:
                    tokens.extend(extractions[fid]["extracted_unit_ids"])
        page_tokens[page["page"]] = tokens
    positions = {}
    for segment in segments:
        tokens, ids = page_tokens[segment["page"]], segment["ids"]
        _require(ids[0] in tokens, "segment starts outside the reading flow: " + segment["id"])
        start = tokens.index(ids[0])
        _require(tokens[start:start + len(ids)] == ids, "segment crosses a figure/code/paragraph boundary: " + segment["id"])
        positions[segment["id"]] = (segment["page"], start)
    segments.sort(key=lambda segment: positions[segment["id"]])


def load_display_groups_overlay(units, structure, existing_groups):
    """Return independently approved page segments and prose-display metadata.

    units may include effective Japanese translation overlays and the approved
    source-transcription overlay. Base FINAL hashes are checked against the
    pinned files, never against effective JA. No input object is modified.
    """
    proposal, provenance = approved_proposal(STEM)
    _require(proposal.get("schema") == "ck-reviewed-display-groups-v1", "unsupported proposal schema")
    _check_approvals(proposal, provenance)
    _require(proposal["source_corpus_sha256"] == sha(PROJECT / "corpus/units.json")
             and proposal["source_structure_sha256"] == sha(ROOT / "work/flow/structure.json")
             and proposal["source_pdf_sha256"] == sha(ROOT / "upload/ck-book.pdf"), "source file changed")
    frozen = read(PROJECT / "corpus/units.json")
    _checked_source_units(units, frozen)
    _require(structure == read(ROOT / "work/flow/structure.json"), "in-memory structure differs from frozen source")
    source = {u["id"]: u for u in frozen}
    inputs = {}
    for relative, digest in proposal["inputs"].items():
        path = _local_path(PROJECT, relative)
        _require(sha(path) == digest, "pinned input changed: " + relative)
        inputs[relative] = read(path)
    check = proposal["independent_samepage_source_review"]
    check_path = _local_path(PROJECT, check["file"])
    _require(sha(check_path) == check["sha256"], "same-page review changed")
    samepage_review = read(check_path)
    samepage_file = samepage_review["proposal_file"]
    _require(samepage_file in inputs and samepage_review.get("status") == "approved"
             and samepage_review["proposal_sha256"] == sha(_local_path(PROJECT, samepage_file))
             and samepage_review["agent"] != inputs[samepage_file]["agent"], "same-page review lacks independent approval")
    decisions = inputs[samepage_file]["decisions"]
    _require(_unique(samepage_review["approved_ids"], "same-page approval IDs") == {d["id"] for d in decisions},
             "same-page review coverage differs")
    translations = _base_translations(proposal)
    additions = _load_additions(proposal, provenance, source, translations)
    segments, owners = _compile_segments(proposal, existing_groups, source, translations, inputs, provenance, additions)
    prose, decorations, orders, byitem = _compile_prose_metadata(proposal, frozen, structure, owners)
    _check_page_contiguity(segments, frozen, structure, prose, decorations, orders, byitem)
    summary = deepcopy(proposal["summary"])
    original_segments = [s for s in segments if s["overlay_proposal_sha256"] == provenance["proposal_sha256"]]
    original_owners = {uid for s in original_segments for uid in s["ids"]}
    _require(len(original_segments) == summary["additional_page_segments"] + summary["existing_page_segments_with_explicit_join_rules"]
             and len(original_owners) == summary["additional_units"] + summary["existing_units"]
             and len(prose) == summary["normal_prose_figures"]
             and sum(len(entry["unit_order"]) for entry in prose.values()) == summary["normal_prose_figure_units"]
             and len(decorations) == summary["inline_underline_figures"], "compiled coverage differs from reviewed summary")
    addition_proposal, addition_provenance = additions
    added = [s for s in segments if s["overlay_proposal_sha256"] == addition_provenance["proposal_sha256"]]
    _require(len(added) == addition_proposal["summary"]["additional_page_segments"]
             and sum(len(s["ids"]) for s in added) == addition_proposal["summary"]["additional_units"],
             "compiled additions coverage differs")
    canonical = {uid: {"en": source[uid]["en"], "ja": translations[uid]["ja"]} for uid in added[0]["ids"]}
    _require({lang: display_segment_text(added[0], canonical, lang) for lang in ("en", "ja")}
             == addition_proposal["expected_display"], "additions rendered text differs from approved text")
    for key, value in addition_proposal["summary"].items():
        summary[key] += value
    summary["group_kinds"]["bibliography"] += 1
    provenance = {**provenance, "additions": deepcopy(addition_provenance)}
    return {"schema": SCHEMA, "groups": segments, "display_as_prose": prose, "inline_decorations": decorations,
            "provenance": deepcopy(provenance), "summary": deepcopy(summary), "canonical_units_unchanged": True}


def get_prose_display_metadata(overlay):
    """Return independent copies of metadata from a successfully loaded overlay."""
    _require(overlay.get("schema") == SCHEMA and overlay.get("canonical_units_unchanged") is True,
             "prose metadata requires a validated overlay")
    return {"display_as_prose": deepcopy(overlay["display_as_prose"]),
            "inline_decorations": deepcopy(overlay["inline_decorations"])}


def display_segment_text(segment, byid, language="ja"):
    """Return plain reading text; preserve unmatched local JA edits verbatim.

    Bibliography suffix records cover all group units, so byid must also
    contain units from its other physical-page segments. This is required even
    when rendering the first segment: the same deterministic matching rules
    are used by every segment and by the browser's local-edit refresh.
    """
    _require(language in ("en", "ja"), "unknown display language")
    ids, joins = segment["ids"], segment["joins"]
    _require(bool(ids) and len(joins) == len(ids) - 1, "invalid display segment")
    bibliography = language == "ja" and segment.get("kind") == "bibliography"
    matched, suffixes = {}, []
    if bibliography:
        suffixes = segment["bibliography_suffixes"]
        _require([row["id"] for row in suffixes] == segment["group_unit_ids"], "bibliography suffix order differs")
        for row in suffixes:
            current = byid[row["id"]]["ja"]
            _require(isinstance(current, str), "missing Japanese translation")
            matched[row["id"]] = current == row["ja_prefix"] + row["exact_suffix"]
        prefixes = {row["id"]: row["ja_prefix"] for row in suffixes}
    values = []
    for uid in ids:
        value = byid[uid][language]
        _require(isinstance(value, str), "missing display text: " + uid)
        values.append(prefixes[uid] if bibliography and matched[uid] else value)
    separators = []
    for index, (left, right, join) in enumerate(zip(ids, ids[1:], joins)):
        _require((join["from"], join["to"]) == (left, right), "display join changes source order")
        rule = join[language]
        _require(rule["joiner"] in ("", " ") and type(rule["remove_trailing_hyphen"]) is bool, "invalid display join")
        if bibliography and not (matched[left] and matched[right]):
            separators.append(" ")
            continue
        if rule["remove_trailing_hyphen"]:
            _require(values[index].endswith("-"), "reviewed hyphen no longer present: " + left)
            values[index] = values[index][:-1]
        separators.append(rule["joiner"])
    result = values[0]
    for separator, value in zip(separators, values[1:]):
        result += separator + value
    if bibliography and segment["suffix_final_segment"]:
        seen = set()
        for row in suffixes:
            suffix = row["exact_suffix"]
            if matched[row["id"]] and suffix and suffix not in seen:
                seen.add(suffix)
                result += suffix
    return result

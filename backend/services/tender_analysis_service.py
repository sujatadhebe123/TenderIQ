
from services.tender_pack_analyzer import build_tender_context

from services.requirement_analyzer import analyze_tender_pack

from services.conflict_detector import detect_conflicts

from services.pump_grouping import group_pump_requirements

from services.missing_requirement_detector import (
    detect_missing_requirements
)

from services.bidding_condition_analyzer import (
    analyze_bidding_conditions
)

from services.revision_detector import analyze_revisions

# ==========================================
# BUILD REVISION IMPACT SUMMARY
# ==========================================

def build_revision_impact_summary(revision_result):

    comparisons = []

    total_changed = 0
    total_added = 0
    total_removed = 0
    total_unchanged = 0
    total_not_found = 0
    total_skipped = 0

    for report in revision_result.get("revision_reports", []):

        if report.get("comparison_skipped"):

            total_skipped += 1

            comparisons.append({
                "original_document": report.get("original_document"),
                "revision_document": report.get("revision_document"),
                "comparison_status": "Skipped",
                "reason": report.get("skip_reason"),
                "relationship": report.get("relationship"),
                "changes": []
            })

            continue

        changes = []

        for item in report.get("changes", []):

            status = item.get("status")

            if status == "Changed":
                total_changed += 1
                interpretation = (
                    "A revised value was detected. "
                    "Verify its applicability before using it."
                )

            elif status == "Added":
                total_added += 1
                interpretation = (
                    "A new requirement was detected in the revision."
                )

            elif status == "Removed":
                total_removed += 1
                interpretation = (
                    "The requirement was explicitly removed. "
                    "Verify the revision before excluding it."
                )

            elif status == "Unchanged":
                total_unchanged += 1
                interpretation = (
                    "The requirement has an equivalent value "
                    "in both documents."
                )

            elif status == "Not found in revision":
                total_not_found += 1
                interpretation = (
                    "The requirement was not found in the revision. "
                    "This does not prove that it was deleted."
                )

            else:
                interpretation = (
                    "The requirement needs manual verification."
                )

            changes.append({
                "field": item.get("field"),
                "original_value": item.get("original_value"),
                "revised_value": item.get("revised_value"),
                "status": status,
                "interpretation": interpretation,
                "original_source_locations": item.get(
                    "original_source_locations", []
                ),
                "revised_source_locations": item.get(
                    "revised_source_locations", []
                )
            })

        comparisons.append({
            "original_document": report.get("original_document"),
            "revision_document": report.get("revision_document"),
            "comparison_status": "Completed",
            "relationship": report.get("relationship"),
            "revision_authority": report.get("revision_authority"),
            "total_changes": report.get("total_changes", 0),
            "total_unchanged": report.get("total_unchanged", 0),
            "total_added": report.get("total_added", 0),
            "total_removed": report.get("total_removed", 0),
            "total_not_found_in_revision": report.get(
                "total_not_found_in_revision", 0
            ),
            "changes": changes
        })

    return {
        "description": (
            "Revision impact summary. Original and revised values "
            "are preserved for verification. Revised values are "
            "not automatically assigned to individual pumps."
        ),
        "total_comparisons": len(comparisons),
        "total_changed": total_changed,
        "total_added": total_added,
        "total_removed": total_removed,
        "total_unchanged": total_unchanged,
        "total_not_found_in_revision": total_not_found,
        "total_skipped": total_skipped,
        "comparisons": comparisons
    }

# ==========================================
# EFFECTIVE REQUIREMENT REVIEW
# ==========================================

def build_effective_requirement_review(revision_impact_summary):

    review_items = []

    counts = {
        "revision_candidates": 0,
        "unchanged_requirements": 0,
        "explicitly_removed_requirements": 0,
        "unresolved_requirements": 0,
        "skipped_comparisons": 0
    }

    for comparison in revision_impact_summary.get(
        "comparisons", []
    ):

        original_document = comparison.get("original_document")
        revision_document = comparison.get("revision_document")

        # Skipped comparisons

        if comparison.get("comparison_status") == "Skipped":

            counts["skipped_comparisons"] += 1

            review_items.append({
                "original_document": original_document,
                "revision_document": revision_document,
                "field": None,
                "original_value": None,
                "revised_value": None,
                "candidate_value": None,
                "review_status": "Comparison skipped",
                "verification_required": True,
                "reason": comparison.get("reason"),
                "original_source_locations": [],
                "revised_source_locations": []
            })

            continue

        # Review individual fields

        for change in comparison.get("changes", []):

            status = change.get("status")

            candidate_value = None
            review_status = "Unresolved"
            reason = ""

            if status == "Changed":

                candidate_value = change.get("revised_value")
                review_status = "Revision candidate"

                counts["revision_candidates"] += 1

                reason = (
                    "A different value appears in the revision. "
                    "Confirm its authority, date, scope and applicability."
                )

            elif status == "Added":

                candidate_value = change.get("revised_value")
                review_status = "New requirement candidate"

                counts["revision_candidates"] += 1

                reason = (
                    "A new requirement appears in the revision. "
                    "Confirm that it applies to this tender."
                )

            elif status == "Removed":

                review_status = "Explicit removal candidate"

                counts["explicitly_removed_requirements"] += 1

                reason = (
                    "The revision explicitly removes this requirement. "
                    "Confirm the revision's authority before excluding it."
                )

            elif status == "Unchanged":

                candidate_value = change.get("revised_value")
                review_status = "Unchanged"

                counts["unchanged_requirements"] += 1

                reason = (
                    "Both documents contain equivalent values. "
                    "The source evidence is preserved."
                )

            elif status == "Not found in revision":

                review_status = "Not found - verification required"

                counts["unresolved_requirements"] += 1

                reason = (
                    "The field was not found in the revision. "
                    "Do not assume that the original requirement was deleted."
                )

            else:

                counts["unresolved_requirements"] += 1

                reason = (
                    "The field could not be classified confidently."
                )

            review_items.append({

                "original_document": original_document,

                "revision_document": revision_document,

                "field": change.get("field"),

                "original_value": change.get("original_value"),

                "revised_value": change.get("revised_value"),

                # Candidate only; not a confirmed final value.
                "candidate_value": candidate_value,

                "review_status": review_status,

                "verification_required": (
                    review_status != "Unchanged"
                ),

                "reason": reason,

                "original_source_locations": change.get(
                    "original_source_locations", []
                ),

                "revised_source_locations": change.get(
                    "revised_source_locations", []
                )

            })

    return {

        "description": (
            "Consolidated revision review. Candidate values are "
            "displayed alongside original values. No value is "
            "automatically approved as the final tender requirement."
        ),

        "automatic_finalization": False,

        "total_review_items": len(review_items),

        "summary": counts,

        "review_items": review_items

    }

# ==========================================
# COMPLETE TENDER PACK ANALYSIS
# ==========================================

def analyze_complete_tender_pack(processed_documents):

    # STEP 1: Build source-aware tender context

    tender_context = build_tender_context(
        processed_documents
    )

    # STEP 2: Extract technical requirements and conditions

    analysis = analyze_tender_pack(
        tender_context
    )

    pump_requirements = analysis["pump_requirements"]

    bidding_conditions = analysis["bidding_conditions"]

    # STEP 3: Group requirements pump-wise

    grouped_result = group_pump_requirements(
        pump_requirements
    )

    # STEP 4: Detect missing technical parameters

    missing_result = detect_missing_requirements(
        grouped_result
    )

    # STEP 5: Detect conflicting requirements

    conflict_result = detect_conflicts(
        pump_requirements,
        analysis.get("vendor_deviations", [])
    )

    # STEP 6: Analyze bidding conditions

    bidding_result = analyze_bidding_conditions(
        bidding_conditions
    )

    # STEP 7: Detect revisions, corrigendums and amendments

    revision_result = analyze_revisions(
        tender_context["documents"]
    )

    # STEP 8: Build revision impact summary

    revision_impact_summary = build_revision_impact_summary(
        revision_result
    )

    # STEP 9: Build effective requirement review

    effective_requirement_review = (
        build_effective_requirement_review(
            revision_impact_summary
        )
    )

    # STEP 10: Generate complete report

    report = {

        "total_documents": tender_context["total_documents"],

        "technical_analysis": {

            "total_requirements": analysis[
                "total_requirements"
            ],

            "total_identified_pumps": grouped_result[
                "total_identified_pumps"
            ],

            "pumps": grouped_result["pumps"],

            "unassigned_requirements": grouped_result[
                "unassigned_requirements"
            ],

            "vendor_deviations": analysis.get("vendor_deviations", []),

            "missing_requirement_analysis": missing_result,

            "conflict_analysis": conflict_result,

            "revision_note": (
                "Technical requirements are extracted from all "
                "uploaded documents. Review the revision impact "
                "and effective requirement review before treating "
                "original values as current."
            )

        },

        "bidding_analysis": {

            **bidding_result,

            "revision_note": (
                "Original and revised bidding conditions are "
                "preserved. Check revision impact before final "
                "bid submission decisions."
            )

        },

        "procurement_analysis": {

            "total_line_items": analysis.get(
                "total_procurement_line_items", 0
            ),

            "total_quantity": analysis.get(
                "total_procurement_quantity", 0
            ),

            "line_items": analysis.get(
                "procurement_line_items", []
            ),

            "description": (
                "Procurement line items are kept separate from "
                "technical pump specifications. Quantities and "
                "locations are shown with their source references. "
                "A line item is a purchase entry and does not "
                "necessarily represent a unique pump design."
            )

        },

        "revision_analysis": {

            **revision_result,

            "impact_summary": revision_impact_summary,

            "effective_requirement_review": (
                effective_requirement_review
            )

        }

    }

    return report
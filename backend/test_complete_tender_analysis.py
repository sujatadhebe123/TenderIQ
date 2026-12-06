
from pprint import pprint

from services.document_processor import process_document

from services.tender_analysis_service import (
    analyze_complete_tender_pack
)


# ==========================================
# STEP 1: LOAD ALL TEST DOCUMENTS
# ==========================================
test_files = [
    "sample_tender.pdf",
    "sample_tender.xlsx",
    "sample_combined_tender.xlsx",
    "pump_ocr_test.pdf",
    "pump_test_image.png",
    "sample_multi_pump_pdf.pdf",
    "Original_Tender_123.pdf",
    "Corrigendum_123.pdf"
]

processed_documents = []

print("\nTENDERIQ DOCUMENT PROCESSING")
print("=" * 60)

for filename in test_files:

    try:

        with open(filename, "rb") as file:
            content = file.read()

        result = process_document(filename, content)

        processed_documents.append(result)

        print(
            "Processed:",
            filename,
            "| Type:",
            result.get("file_type"),
            "| Method:",
            result.get("extraction_method")
        )

    except Exception as error:

        print("\nERROR PROCESSING DOCUMENT:", filename)
        print("Error:", error)

        raise


# ==========================================
# STEP 2: RUN COMPLETE ANALYSIS
# ==========================================

report = analyze_complete_tender_pack(
    processed_documents
)


# ==========================================
# STEP 3: ACCESS REPORT SECTIONS
# ==========================================

technical = report["technical_analysis"]

missing = technical["missing_requirement_analysis"]

conflicts = technical["conflict_analysis"]

bidding = report["bidding_analysis"]

revision = report.get("revision_analysis", {})


# ==========================================
# STEP 4: GENERAL REPORT
# ==========================================

print("\n\nTENDERIQ COMPLETE ANALYSIS")
print("=" * 60)

print("\nTOTAL DOCUMENTS:")
print(report["total_documents"])


# ==========================================
# STEP 5: TECHNICAL ANALYSIS
# ==========================================

print("\nTECHNICAL ANALYSIS")
print("-" * 50)

print(
    "Total Requirements:",
    technical["total_requirements"]
)

print(
    "Identified Pumps:",
    technical["total_identified_pumps"]
)


# ==========================================
# STEP 6: PUMP REQUIREMENT ANALYSIS
# ==========================================

print("\nPUMP REQUIREMENT ANALYSIS")
print("-" * 50)

for pump in missing["pump_reports"]:

    print("\nPump:", pump["pump_id"])

    print("Found:", pump["found_count"])

    print("Missing:", pump["missing_count"])

    print("\nFOUND FIELDS:")

    for field in pump["found_fields"]:

        print(
            field.get("label"),
            ":",
            field.get("values")
        )

        print("Status:", field.get("status"))

        print("Sources:", field.get("sources"))

        print(
            "Source Locations:",
            field.get("source_locations")
        )

    print("\nMISSING FIELDS:")

    for field in pump["missing_fields"]:

        print(
            field.get("label"),
            ":",
            field.get("status")
        )


# ==========================================
# STEP 7: UNASSIGNED REQUIREMENTS
# ==========================================

print("\nUNASSIGNED REQUIREMENTS")
print("-" * 50)

for requirement in technical["unassigned_requirements"]:

    print("\nParameter:", requirement.get("field"))

    print("Value:", requirement.get("value"))

    print("Source:", requirement.get("source"))

    print("Page:", requirement.get("page_number"))

    print("Excel Sheet:", requirement.get("sheet_name"))

    print("Excel Row:", requirement.get("row_number"))

    print(
        "Extraction Method:",
        requirement.get("extraction_method")
    )


# ==========================================
# STEP 8: CONFLICT ANALYSIS
# ==========================================

print("\nCONFLICT ANALYSIS")
print("-" * 50)

print(
    "Confirmed Conflicts:",
    conflicts["total_conflicts"]
)

for conflict in conflicts["conflicts"]:

    print("\nPump:", conflict["pump_id"])

    print("Parameter:", conflict["field"])

    print("Status:", conflict.get("status"))

    for item in conflict["different_values"]:

        print("\nValue:", item.get("value"))

        print("Sources:", item.get("sources"))

        print("Source Locations:")

        for location in item.get("source_locations", []):

            print(location)


print(
    "\nPotential Discrepancies:",
    conflicts["total_unresolved_discrepancies"]
)

for item in conflicts["unresolved_discrepancies"]:

    print("\nParameter:", item["field"])

    print("Status:", item["status"])

    print("Scope:", item["scope"])

    print("Message:", item["message"])

    for value_group in item["different_values"]:

        print("\nValue:", value_group.get("value"))

        print("Sources:", value_group.get("sources"))


# ==========================================
# STEP 9: BIDDING ANALYSIS
# ==========================================

print("\nBIDDING ANALYSIS")
print("-" * 50)

print(
    "Total Conditions:",
    bidding["total_conditions"]
)


# ==========================================
# STEP 10: PRIORITY SUMMARY
# ==========================================

print("\nPRIORITY SUMMARY")

for priority, count in bidding["priority_summary"].items():

    print(priority, ":", count)


# ==========================================
# STEP 11: DUPLICATE CONDITION ANALYSIS
# ==========================================

print("\nDUPLICATE CONDITION ANALYSIS")
print("-" * 50)

duplicate_report = bidding["duplicate_analysis"]

print(
    "Total Conditions:",
    bidding["total_conditions"]
)

print(
    "Unique Conditions:",
    duplicate_report["unique_condition_count"]
)

print(
    "Duplicate Groups:",
    duplicate_report["total_duplicate_groups"]
)

print(
    "Duplicate Occurrences:",
    duplicate_report["duplicate_occurrences"]
)


for group in duplicate_report["duplicate_groups"]:

    print("\nDuplicate Key:", group["duplicate_key"])

    print(
        "Occurrences:",
        group["occurrence_count"]
    )

    print("Conditions:")

    for condition in group["conditions"]:

        print("-", condition)

    print("Sources:", group["sources"])

    print("Source Locations:")

    for location in group["source_locations"]:

        print(location)


# ==========================================
# STEP 12: DETAILED BIDDING CONDITIONS
# ==========================================

print("\nDETAILED BIDDING CONDITIONS")

for condition in bidding["conditions"]:

    print("\nCondition:", condition.get("condition"))

    print("Category:", condition.get("category"))

    print("Priority:", condition.get("priority"))

    print("Reason:", condition.get("priority_reason"))

    print("Source:", condition.get("source"))

    print("Page Number:", condition.get("page_number"))

    print("Excel Sheet:", condition.get("sheet_name"))

    print("Excel Row:", condition.get("row_number"))

    print(
        "Extraction Method:",
        condition.get("extraction_method")
    )


# ==========================================
# STEP 13: REVISION AND CORRIGENDUM ANALYSIS
# ==========================================


# ==========================================
# STEP 13: REVISION AND CORRIGENDUM ANALYSIS
# ==========================================

print("\nREVISION AND CORRIGENDUM ANALYSIS")
print("-" * 50)

if not revision:

    print("Revision analysis is not available in the report.")

else:

    print("Total Documents:", revision.get("total_documents", 0))

    print("Revision Candidates:", revision.get("revision_candidates", 0))

    print(
        "Original / Other Documents:",
        revision.get("original_or_other_documents", 0)
    )

    print(
        "Total Revision Comparisons:",
        revision.get("total_revision_comparisons", 0)
    )

    # --------------------------------------
    # PART A: REVISION IMPACT SUMMARY
    # --------------------------------------

    print("\nREVISION IMPACT SUMMARY")
    print("-" * 50)

    impact = revision.get("impact_summary", {})

    if not impact:

        print("Revision impact summary is not available.")

    else:

        print(impact.get("description", ""))

        print("\nIMPACT COUNTS")

        print("Total Comparisons:", impact.get("total_comparisons", 0))

        print("Changed:", impact.get("total_changed", 0))

        print("Added:", impact.get("total_added", 0))

        print("Removed:", impact.get("total_removed", 0))

        print("Unchanged:", impact.get("total_unchanged", 0))

        print(
            "Not Found in Revision:",
            impact.get("total_not_found_in_revision", 0)
        )

        print("Skipped:", impact.get("total_skipped", 0))

        # Display individual revision impacts

        for index, comparison in enumerate(
            impact.get("comparisons", []),
            start=1
        ):

            print("\nIMPACT COMPARISON:", index)
            print("-" * 40)

            print(
                "Original Document:",
                comparison.get("original_document")
            )

            print(
                "Revision Document:",
                comparison.get("revision_document")
            )

            print(
                "Comparison Status:",
                comparison.get("comparison_status")
            )

            if comparison.get("reason"):
                print("Reason:", comparison.get("reason"))

            for change in comparison.get("changes", []):

                print("\nRequirement:", change.get("field"))

                print("Status:", change.get("status"))

                print(
                    "Original Value:",
                    change.get("original_value")
                )

                print(
                    "Revised Value:",
                    change.get("revised_value")
                )

                print(
                    "Interpretation:",
                    change.get("interpretation")
                )

                print(
                    "Original Source:",
                    change.get("original_source_locations")
                )

                print(
                    "Revised Source:",
                    change.get("revised_source_locations")
                )

    # --------------------------------------
    # PART B: DETAILED REVISION COMPARISON
    # --------------------------------------

    print("\n\nDETAILED REVISION COMPARISON")
    print("-" * 50)

    revision_reports = revision.get("revision_reports", [])

    if not revision_reports:

        print("No revision comparisons were generated.")

    for index, revision_report in enumerate(
        revision_reports,
        start=1
    ):

        print("\nREVISION COMPARISON:", index)
        print("-" * 40)

        pprint(revision_report, sort_dicts=False)



    # --------------------------------------
    # PART C: EFFECTIVE REQUIREMENT REVIEW
    # --------------------------------------

    print("\n\nEFFECTIVE REQUIREMENT REVIEW")
    print("-" * 50)

    effective_review = revision.get(
        "effective_requirement_review", {}
    )

    if not effective_review:

        print("Effective Requirement Review is not available.")

    else:

        print(effective_review.get("description", ""))

        print(
            "\nAutomatic Finalization:",
            effective_review.get("automatic_finalization")
        )

        print(
            "Total Review Items:",
            effective_review.get("total_review_items", 0)
        )

        print("\nREVIEW SUMMARY")

        summary = effective_review.get("summary", {})

        for key, value in summary.items():

            print(key.replace("_", " ").title() + ":", value)

        for index, item in enumerate(
            effective_review.get("review_items", []),
            start=1
        ):

            print("\nREVIEW ITEM:", index)
            print("-" * 40)

            print("Field:", item.get("field"))

            print(
                "Original Document:",
                item.get("original_document")
            )

            print(
                "Revision Document:",
                item.get("revision_document")
            )

            print(
                "Original Value:",
                item.get("original_value")
            )

            print(
                "Revised Value:",
                item.get("revised_value")
            )

            print(
                "Candidate Value:",
                item.get("candidate_value")
            )

            print(
                "Review Status:",
                item.get("review_status")
            )

            print(
                "Verification Required:",
                item.get("verification_required")
            )

            print("Reason:", item.get("reason"))

            print(
                "Original Sources:",
                item.get("original_source_locations")
            )

            print(
                "Revision Sources:",
                item.get("revised_source_locations")
            )

# ==========================================
# STEP 14: FINAL SUMMARY
# ==========================================

print("\n" + "=" * 60)

print("TENDERIQ COMPLETE ANALYSIS FINISHED")

print("\nFINAL SUMMARY")

print(
    "Documents Processed:",
    report["total_documents"]
)

print(
    "Technical Requirements:",
    technical["total_requirements"]
)

print(
    "Identified Pump Records:",
    technical["total_identified_pumps"]
)

print(
    "Confirmed Conflicts:",
    conflicts["total_conflicts"]
)

print(
    "Potential Discrepancies:",
    conflicts["total_unresolved_discrepancies"]
)

print(
    "Bidding Conditions:",
    bidding["total_conditions"]
)

print(
    "Unique Bidding Conditions:",
    duplicate_report["unique_condition_count"]
)

print(
    "Duplicate Groups:",
    duplicate_report["total_duplicate_groups"]
)

print(
    "Revision Candidates:",
    revision.get("revision_candidates", 0)
)

print(
    "Revision Comparisons:",
    revision.get("total_revision_comparisons", 0)
)

print("\n" + "=" * 60)

print("TENDERIQ ANALYSIS COMPLETED SUCCESSFULLY")

print("=" * 60)

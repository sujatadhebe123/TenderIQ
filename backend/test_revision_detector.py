
from services.revision_detector import analyze_revisions


documents = [

    {
        "filename": "Original_Tender_123.pdf",
        "file_type": "PDF",
        "extracted_text": """
TENDER NO: 123

TECHNICAL SPECIFICATIONS

Flow Rate: 100 m3/hr
Head: 50 m
Motor Power: 25 HP

BIDDING CONDITIONS

EMD: Rs. 50,000
Delivery Period: 120 days
Warranty: 12 months
""",
        "pages": [
            {
                "page_number": 1,
                "extracted_text": """
Flow Rate: 100 m3/hr
Head: 50 m
Motor Power: 25 HP
EMD: Rs. 50,000
Delivery Period: 120 days
Warranty: 12 months
"""
            }
        ]
    },

    {
        "filename": "Corrigendum_123.pdf",
        "file_type": "PDF",
        "extracted_text": """
CORRIGENDUM NO. 1

This corrigendum refers to Tender No. 123.

The following requirements are revised:

Flow Rate: 120 m3/hr
Head: 60 m
Motor Power: 30 HP
EMD: Rs. 75,000
Delivery Period: 90 days
Warranty: 24 months
""",
        "pages": [
            {
                "page_number": 1,
                "extracted_text": """
CORRIGENDUM NO. 1

This corrigendum refers to Tender No. 123.

Flow Rate: 120 m3/hr
Head: 60 m
Motor Power: 30 HP
EMD: Rs. 75,000
Delivery Period: 90 days
Warranty: 24 months
"""
            }
        ]
    }
]


# ==========================================
# RUN REVISION ANALYSIS
# ==========================================

report = analyze_revisions(documents)


# ==========================================
# DISPLAY RESULTS
# ==========================================

print("\nTENDERIQ REVISION DETECTION")
print("=" * 50)

print("Total Documents:", report["total_documents"])

print("Revision Candidates:", report["revision_candidates"])

print(
    "Revision Comparisons:",
    report["total_revision_comparisons"]
)


for revision in report["revision_reports"]:

    print("\nOriginal:", revision["original_document"])

    print("Revision:", revision["revision_document"])

    print("Authority:", revision["revision_authority"])

    print("Relationship:", revision["relationship"]["relationship_status"])

    print("Total Changes:", revision["total_changes"])

    print("Total Unchanged:", revision["total_unchanged"])

    print("Total Added:", revision["total_added"])

    print("Total Removed:", revision["total_removed"])

    print(
        "Not Found in Revision:",
        revision["total_not_found_in_revision"]
    )

    for change in revision["changes"]:

        print("\nField:", change["field"])

        print("Original Value:", change["original_value"])

        print("Revised Value:", change["revised_value"])

        print("Status:", change["status"])

        print("Original Source Locations:")

        for location in change["original_source_locations"]:

            print(location)

        print("Revised Source Locations:")

        for location in change["revised_source_locations"]:

            print(location)


print("\nREVISION TEST COMPLETED")

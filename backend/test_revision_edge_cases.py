
from services.revision_detector import analyze_revisions


# ==========================================
# HELPER: CREATE TEST DOCUMENT
# ==========================================

def create_document(filename, text):

    return {
        "filename": filename,
        "file_type": "PDF",
        "extracted_text": text,
        "pages": [
            {
                "page_number": 1,
                "extracted_text": text
            }
        ]
    }


# ==========================================
# HELPER: RUN ONE TEST CASE
# ==========================================

def run_test(test_name, original_text, revision_text, expected_status):

    documents = [
        create_document("Original_Tender_123.pdf", original_text),
        create_document("Corrigendum_123.pdf", revision_text)
    ]

    report = analyze_revisions(documents)

    print("\n" + "=" * 60)
    print("TEST:", test_name)
    print("=" * 60)

    if not report["revision_reports"]:
        print("No revision comparison report was generated.")
        actual_status = "Comparison Skipped"
        revision = None
    else:
        revision = report["revision_reports"][0]

        print(
            "Relationship:",
            revision["relationship"]["relationship_status"]
        )

        print(
            "Comparison Skipped:",
            revision["comparison_skipped"]
        )

        if revision["comparison_skipped"]:

            actual_status = "Comparison Skipped"

            print("Reason:", revision["skip_reason"])

        else:

            actual_status = [
                change["status"]
                for change in revision["changes"]
            ]

            print("\nDetected changes:")

            for change in revision["changes"]:

                print(
                    change["field"],
                    ":",
                    change["original_value"],
                    "->",
                    change["revised_value"],
                    "|",
                    change["status"]
                )

    print("\nExpected:", expected_status)
    print("Actual:", actual_status)

    if isinstance(expected_status, list):

        passed = (
            actual_status != "Comparison Skipped"
            and sorted(actual_status) == sorted(expected_status)
        )

    else:

        passed = actual_status == expected_status

    print("RESULT:", "PASSED" if passed else "FAILED")

    assert passed, (
        f"{test_name} failed. "
        f"Expected {expected_status}, got {actual_status}"
    )

    return True


# ==========================================
# TEST 1: EQUIVALENT UNIT VALUES
# ==========================================

run_test(
    "Equivalent flow rate units",

    """
    Tender No: 123
    Flow Rate: 1000 L/min
    """,

    """
    CORRIGENDUM NO. 1
    This corrigendum refers to Tender No. 123.
    Flow Rate: 60 m3/hr
    """,

    ["Unchanged"]
)


# ==========================================
# TEST 2: NEW REQUIREMENT ADDED
# ==========================================

run_test(
    "New warranty requirement added",

    """
    Tender No: 123
    Flow Rate: 100 m3/hr
    """,

    """
    CORRIGENDUM NO. 1
    This corrigendum refers to Tender No. 123.
    Flow Rate: 100 m3/hr
    Warranty: 24 months
    """,

    ["Added", "Unchanged"]
)


# ==========================================
# TEST 3: REQUIREMENT EXPLICITLY REMOVED
# ==========================================

run_test(
    "Warranty explicitly deleted",

    """
    Tender No: 123
    Warranty: 12 months
    """,

    """
    CORRIGENDUM NO. 1
    This corrigendum refers to Tender No. 123.
    Warranty stands deleted.
    """,

    ["Removed"]
)


# ==========================================
# TEST 4: DIFFERENT TENDER REFERENCES
# ==========================================

run_test(
    "Different tender reference numbers",

    """
    Tender No: 123
    Flow Rate: 100 m3/hr
    """,

    """
    CORRIGENDUM NO. 1
    This corrigendum refers to Tender No. 999.
    Flow Rate: 120 m3/hr
    """,

    "Comparison Skipped"
)


# ==========================================
# TEST 5: REQUIREMENT NOT FOUND IN REVISION
# ==========================================

run_test(
    "Warranty not found in revision",

    """
    Tender No: 123
    Warranty: 12 months
    Flow Rate: 100 m3/hr
    """,

    """
    CORRIGENDUM NO. 1
    This corrigendum refers to Tender No. 123.
    Flow Rate: 120 m3/hr
    """,

    ["Not found in revision", "Changed"]
)


# ==========================================
# FINAL SUMMARY
# ==========================================

print("\n" + "=" * 60)
print("ALL REVISION EDGE CASE TESTS PASSED")
print("=" * 60)

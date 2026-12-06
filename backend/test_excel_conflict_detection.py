
from services.excel_extractor import extract_excel_requirements
from services.requirement_analyzer import analyze_document
from services.conflict_detector import detect_conflicts


# ==========================================
# STEP 1: EXTRACT EXCEL REQUIREMENTS
# ==========================================

extracted = extract_excel_requirements(
    "sample_multi_pump.xlsx"
)

document = {
    "filename": "sample_multi_pump.xlsx",
    "extraction_method": "Pandas",
    "extracted_text": "",
    "structured_data": extracted
}

analysis = analyze_document(document)

requirements = analysis["pump_requirements"]


# ==========================================
# STEP 2: DETECT CONFLICTS
# ==========================================

result = detect_conflicts(requirements)

print("\nCONFLICT DETECTION RESULTS")
print("=" * 50)

print("Total Conflicts:", result["total_conflicts"])

print(
    "Unresolved Discrepancies:",
    result["total_unresolved_discrepancies"]
)

print(
    "Consistent Requirements:",
    result["total_consistent_requirements"]
)


# ==========================================
# STEP 3: DISPLAY CONFLICTS
# ==========================================

for conflict in result["conflicts"]:

    print("\nConflict:", conflict)

for discrepancy in result["unresolved_discrepancies"]:

    print("\nDiscrepancy:", discrepancy)


# ==========================================
# STEP 4: VALIDATE
# ==========================================

assert result["total_conflicts"] == 0, (
    "Different pumps were incorrectly reported as conflicting!"
)

assert result["total_unresolved_discrepancies"] == 0, (
    "Unexpected unresolved discrepancies detected!"
)

print("\nALL EXCEL CONFLICT DETECTION TESTS PASSED!")

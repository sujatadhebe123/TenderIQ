
from services.document_processor import process_document

from services.tender_analysis_service import (
    analyze_complete_tender_pack
)

test_files = [
    "sample_tender.pdf",
    "sample_tender.xlsx",
    "pump_ocr_test.pdf",
    "pump_test_image.png"
]

processed_documents = []

for filename in test_files:

    with open(filename, "rb") as file:
        content = file.read()

    result = process_document(filename, content)

    processed_documents.append(result)

report = analyze_complete_tender_pack(
    processed_documents
)

print("\nTENDERIQ COMPLETE ANALYSIS REPORT")
print("=" * 55)

print("Total Documents:", report["total_documents"])

print("\nTotal Pump Requirements:",
      report["total_requirements"])

print("Total Bidding Conditions:",
      report["total_bidding_conditions"])

print("\nTotal Conflicts:",
      report["conflict_analysis"]["total_conflicts"])

print("\nCONFLICT DETAILS:")

for conflict in report["conflict_analysis"]["conflicts"]:
    print(conflict)

print("\nCONSISTENT REQUIREMENTS:")

for item in report["conflict_analysis"]["consistent_requirements"]:
    print(item)
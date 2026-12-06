
from services.document_processor import process_document

from services.tender_pack_analyzer import build_tender_context

from services.requirement_analyzer import analyze_tender_pack

from services.conflict_detector import detect_conflicts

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

tender_context = build_tender_context(processed_documents)

analysis = analyze_tender_pack(tender_context)

conflict_result = detect_conflicts(
    analysis["pump_requirements"]
)

print("\nTENDER CONFLICT ANALYSIS")
print("=" * 50)

print("\nTOTAL CONFLICTS:",
      conflict_result["total_conflicts"])

print("\nCONFLICTING REQUIREMENTS:")

for conflict in conflict_result["conflicts"]:

    print("\nParameter:", conflict["field"])

    for item in conflict["different_values"]:

        print("Value:", item["value"])
        print("Sources:", item["sources"])

print("\nCONSISTENT REQUIREMENTS:")

for item in conflict_result["consistent_requirements"]:

    print(item)

from services.document_processor import process_document

from services.tender_pack_analyzer import build_tender_context

from services.requirement_analyzer import analyze_tender_pack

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

tender_context = build_tender_context(
    processed_documents
)

analysis = analyze_tender_pack(tender_context)

print("\nTENDER REQUIREMENT ANALYSIS")
print("=" * 50)

print("\nPUMP REQUIREMENTS:")

for requirement in analysis["pump_requirements"]:
    print(requirement)

print("\nBIDDING CONDITIONS:")

for condition in analysis["bidding_conditions"]:
    print(condition)

print("\nTOTAL REQUIREMENTS:",
      analysis["total_requirements"])

print("TOTAL CONDITIONS:",
      analysis["total_bidding_conditions"])
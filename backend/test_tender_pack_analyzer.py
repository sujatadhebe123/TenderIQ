
from services.document_processor import process_document

from services.tender_pack_analyzer import (
    build_tender_context
)

# Test documents
test_files = [
    "sample_tender.pdf",
    "sample_tender.xlsx",
    "pump_ocr_test.pdf",
    "pump_test_image.png"
]

processed_documents = []

# Process all documents
for filename in test_files:

    with open(filename, "rb") as file:
        content = file.read()

    result = process_document(
        filename,
        content
    )

    processed_documents.append(result)

# Build complete tender context
tender_context = build_tender_context(
    processed_documents
)

# Display results
print("\nTENDER PACK ANALYSIS")
print("=" * 50)

print(
    "Total Documents:",
    tender_context["total_documents"]
)

print("\nDOCUMENT SOURCES:")

for document in tender_context["documents"]:

    print("\nFilename:", document["filename"])
    print("Type:", document["file_type"])
    print("Method:", document["extraction_method"])

print("\nCOMBINED TENDER CONTENT")
print("=" * 50)

print(tender_context["combined_text"])
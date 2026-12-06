
from services.document_processor import process_document

test_files = [
    "sample_tender.pdf",
    "pump_ocr_test.pdf"
]

for filename in test_files:

    print("\nDOCUMENT:", filename)
    print("=" * 50)

    with open(filename, "rb") as file:
        content = file.read()

    result = process_document(filename, content)

    print("Extraction Method:", result["extraction_method"])
    print("Total Pages:", result["total_pages"])

    for page in result["pages"]:

        print("\nPage Number:", page["page_number"])
        print("Method:", page["extraction_method"])

        print("Extracted Text:")
        print(page["extracted_text"][:300])

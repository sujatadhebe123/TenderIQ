
from services.document_processor import process_document

test_files = [
    "sample_tender.pdf",
    "pump_ocr_test.pdf"
]

for filename in test_files:

    print("\n" + "=" * 60)
    print("FILE:", filename)
    print("=" * 60)

    with open(filename, "rb") as file:
        content = file.read()

    result = process_document(filename, content)

    print("\nExtraction Method:")
    print(result["extraction_method"])

    print("\nExtracted Text:")

    for page in result.get("pages", []):

        print("\nPage:", page.get("page_number"))

        print(page.get("extracted_text", ""))

    if not result.get("pages"):

        print(result.get("extracted_text", ""))

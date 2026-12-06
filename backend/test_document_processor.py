
from services.document_processor import process_document

test_files = [
    "sample_tender.pdf",
    "sample_tender.xlsx",
    "pump_ocr_test.pdf",
    "pump_test_image.png"
]

for filename in test_files:

    print("\n" + "=" * 50)
    print("PROCESSING:", filename)
    print("=" * 50)

    with open(filename, "rb") as file:
        content = file.read()

    result = process_document(filename, content)

    print("File Type:", result["file_type"])
    print("Method:", result["extraction_method"])
    print("Pages:", result["total_pages"])

    print("\nEXTRACTED CONTENT:")
    print(result["extracted_text"][:1000])
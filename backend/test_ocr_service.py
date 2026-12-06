from services.ocr_service import extract_text_using_ocr

# Read scanned PDF
with open("scanned_tender.pdf", "rb") as file:
    pdf_content = file.read()

# Extract text using OCR
extracted_text = extract_text_using_ocr(pdf_content)

print("\nOCR EXTRACTED TEXT:")
print("-------------------")
print(extracted_text)

from services.ocr_service import extract_text_using_ocr
from services.requirement_extractor import is_pump_tender

filename="pump_ocr_test.pdf"
with open(filename, "rb") as file:
    content = file.read()

text = extract_text_using_ocr(content)

print("FILE TESTED:", filename)
print("\nEXTRACTED TEXT:")
print("----------------")
print(text)

print("\nVALIDATION RESULT:")
print(is_pump_tender(text))

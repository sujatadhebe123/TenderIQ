
from services.ocr_service import extract_text_from_image

with open("pump_test_image.png", "rb") as file:
    image_content = file.read()

text = extract_text_from_image(image_content)

print("\nIMAGE OCR RESULT:")
print("-----------------")
print(text)
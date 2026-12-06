
import pymupdf
from PIL import Image, ImageDraw, ImageFont

image = Image.new("RGB", (1600, 1200), "white")
draw = ImageDraw.Draw(image)

font = ImageFont.truetype(
    r"C:\Windows\Fonts\arial.ttf",
    42
)

tender_text = [
    "PUMP TENDER DOCUMENT",
    "",
    "Technical Specifications",
    "",
    "Pump Type: Centrifugal Pump",
    "Flow Rate: 100 m3/hr",
    "Head: 50 meters",
    "Motor Power: 25 HP",
    "Material: Stainless Steel",
    "",
    "Bidding Conditions",
    "",
    "Minimum 3 years of experience.",
    "Valid GST registration is mandatory.",
    "EMD payment is required.",
    "Technical documents must be submitted."
]

y = 80

for line in tender_text:
    draw.text((80, y), line, fill="black", font=font)
    y += 75

image.save("pump_test_image.png")

pdf = pymupdf.open()
page = pdf.new_page(width=595, height=842)

page.insert_image(
    page.rect,
    filename="pump_test_image.png"
)

pdf.save("pump_ocr_test.pdf")
pdf.close()

print("New pump scanned PDF created successfully!")

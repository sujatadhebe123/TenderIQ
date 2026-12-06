
import pymupdf

pdf = pymupdf.open()
page = pdf.new_page()

text = """
PUMP TENDER DOCUMENT

TECHNICAL SPECIFICATIONS

1. RAW WATER PUMP

Pump Type: Centrifugal Pump
Flow Rate: 100 m3/hr
Head: 50 meters
Motor Power: 25 HP
Material: Stainless Steel
Quantity: 2 Nos.

2. CLEAR WATER PUMP

Pump Type: Submersible Pump
Flow Rate: 150 m3/hr
Head: 60 meters
Motor Power: 30 HP
Material: Cast Iron
Quantity: 3 Nos.

BIDDING CONDITIONS

Minimum 3 years of experience.
Valid GST registration is mandatory.
EMD payment is required.
Technical documents must be submitted.
"""

page.insert_textbox(
    pymupdf.Rect(50, 50, 550, 780),
    text,
    fontsize=12,
    fontname="helv",
    lineheight=1.5
)

pdf.save("sample_multi_pump_pdf.pdf")
pdf.close()

print("Multi-pump PDF created successfully!")

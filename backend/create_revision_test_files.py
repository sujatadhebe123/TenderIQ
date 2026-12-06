
import pymupdf


def create_pdf(filename, title, content):

    document = pymupdf.open()

    page = document.new_page()

    page.insert_text(
        (60, 60),
        title,
        fontsize=18
    )

    page.insert_textbox(
        pymupdf.Rect(60, 100, 530, 750),
        content,
        fontsize=12,
        lineheight=1.5
    )

    document.save(filename)

    document.close()

    print("Created:", filename)


# ==========================================
# ORIGINAL TENDER
# ==========================================

original_content = """
Tender Reference: 123

Pump Requirements:

Pump Name: Raw Water Pump

Pump Type: Centrifugal Pump

Flow Rate: 100 m3/hr

Head: 50 m

Motor Power: 25 HP

EMD: Rs. 50,000

Delivery Period: 120 days

Warranty: 12 months
"""


# ==========================================
# CORRIGENDUM
# ==========================================

corrigendum_content = """
Corrigendum for Tender Reference: 123

Revised Pump Requirements:

Pump Name: Raw Water Pump

Pump Type: Centrifugal Pump

Flow Rate: 120 m3/hr

Head: 60 m

Motor Power: 30 HP

EMD: Rs. 75,000

Delivery Period: 90 days

Warranty: 24 months
"""


create_pdf(
    "Original_Tender_123.pdf",
    "ORIGINAL TENDER DOCUMENT",
    original_content
)

create_pdf(
    "Corrigendum_123.pdf",
    "TENDER CORRIGENDUM",
    corrigendum_content
)


print("\nREVISION TEST DOCUMENTS CREATED SUCCESSFULLY")

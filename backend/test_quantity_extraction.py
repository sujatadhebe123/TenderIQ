
from services.requirement_analyzer import (
    analyze_document,
    extract_heading_quantity
)

sample_text = """
Raw Water Pump - 2 Nos
Flow Rate: 100 m3/hr
Head: 50 meters

Clear Water Pump - 3 Nos
Flow Rate: 150 m3/hr
Head: 60 meters

Pump No. 3 - 1 No
Motor Power: 10 HP

Sludge Pump
Quantity: 5
Material: Stainless Steel
"""

document = {
    "filename": "quantity_test.pdf",
    "extraction_method": "Digital Text",
    "extracted_text": sample_text,
    "pages": [
        {
            "page_number": 1,
            "extracted_text": sample_text,
            "extraction_method": "Digital Text"
        }
    ]
}

result = analyze_document(document)

print("\nPUMP QUANTITY EXTRACTION TEST\n")

for requirement in result["pump_requirements"]:
    if requirement["field"] == "quantity":
        print(
            f"Pump: {requirement['pump_id']} | "
            f"Quantity: {requirement['value']} | "
            f"Page: {requirement['page_number']}"
        )

print("\nALL REQUIREMENTS:")
for requirement in result["pump_requirements"]:
    print(
        requirement["pump_id"],
        requirement["field"],
        requirement["value"]
    )
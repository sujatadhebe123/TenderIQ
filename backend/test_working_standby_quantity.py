
from services.requirement_analyzer import (
    analyze_document,
    extract_quantity_details
)
from services.requirement_analyzer import extract_quantity_details

test_cases = [
    "2 Nos. of standby pumps",
    "1 Working + 1 Standby",
    "Total quantity: 5 pumps",
    "3 working pumps",
    "Standby pumps: 2",
    "Quantity: 5 Pumps"
]

print("\nWORKING AND STANDBY QUANTITY TEST\n")

for line in test_cases:
    result = extract_quantity_details(line)

    print("Input:", line)
    print("Output:", result)
    print("-" * 45)

# ==================================
# INTEGRATED DOCUMENT ANALYSIS TEST
# ==================================

sample_text = """
Raw Water Pump - 2 Nos
Flow Rate: 100 m3/hr

Clear Water Pump
1 Working + 1 Standby

Sludge Pump
Quantity: 5

Total quantity: 8 pumps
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

print("\nINTEGRATED DOCUMENT ANALYSIS\n")

for item in result["pump_requirements"]:
    if "quantity" in item["field"]:
        print(
            f"Pump: {item['pump_id']} | "
            f"Field: {item['field']} | "
            f"Value: {item['value']} | "
            f"Page: {item['page_number']}"
        )

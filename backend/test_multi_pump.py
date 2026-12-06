
from services.requirement_analyzer import analyze_document


# Synthetic tender containing three different pumps
test_document = {
    "filename": "multi_pump_tender.pdf",

    "file_type": "PDF",

    "extracted_text": """
TENDER TECHNICAL SPECIFICATIONS

Pump No. 1 - Raw Water Pump

Pump Type: Centrifugal Pump
Flow Rate: 100 m3/hr
Head: 50 meters
Motor Power: 25 HP
Material: Stainless Steel

Pump No. 2 - Clear Water Pump

Pump Type: Submersible Pump
Flow Rate: 150 m3/hr
Head: 60 meters
Motor Power: 30 HP
Material: Cast Iron

Pump No. 3 - Sludge Pump

Pump Type: Slurry Pump
Flow Rate: 40 m3/hr
Head: 25 meters
Motor Power: 10 HP
Material: Stainless Steel
""",

    "structured_data": None
}


result = analyze_document(test_document)


print("\nMULTI-PUMP ANALYSIS")
print("=" * 50)

for requirement in result["pump_requirements"]:

    print(
        requirement["pump_id"],
        "|",
        requirement["field"],
        "|",
        requirement["value"]
    )

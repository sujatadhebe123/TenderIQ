
from services.requirement_analyzer import analyze_document

from services.pump_grouping import group_pump_requirements


test_document = {
    "filename": "multi_pump_tender.pdf",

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


analysis = analyze_document(test_document)

grouped_result = group_pump_requirements(
    analysis["pump_requirements"]
)


print("\nPUMP-WISE REQUIREMENT REPORT")
print("=" * 55)

print(
    "Total Identified Pumps:",
    grouped_result["total_identified_pumps"]
)

for pump in grouped_result["pumps"]:

    print("\n", pump["pump_id"])

    for field, records in pump["specifications"].items():

        for record in records:

            print(
                field,
                ":",
                record["value"],
                "| Source:",
                record["source"]
            )

print(
    "\nUnassigned Requirements:",
    len(grouped_result["unassigned_requirements"])
)

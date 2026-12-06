
from services.requirement_analyzer import analyze_document

from services.pump_grouping import group_pump_requirements

from services.missing_requirement_detector import (
    detect_missing_requirements
)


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


# Step 1: Extract requirements
analysis = analyze_document(test_document)

# Step 2: Group requirements pump-wise
grouped_result = group_pump_requirements(
    analysis["pump_requirements"]
)

# Step 3: Detect missing parameters
missing_result = detect_missing_requirements(
    grouped_result
)


print("\nMISSING REQUIREMENT ANALYSIS")
print("=" * 55)

print(
    "Total Pumps:",
    missing_result["total_pumps_analyzed"]
)

print(
    "Tracked Parameters:",
    missing_result["tracked_parameters"]
)

for pump in missing_result["pump_reports"]:

    print("\n", pump["pump_id"])

    print("Found Parameters:", pump["found_count"])
    print("Missing Parameters:", pump["missing_count"])

    print("\nMissing Fields:")

    for field in pump["missing_fields"]:
        print(
            field["label"],
            ":",
            field["status"]
        )

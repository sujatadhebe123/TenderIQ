
from services.missing_requirement_detector import (
    detect_missing_requirements
)

grouped_result = {
    "pumps": [
        {
            "pump_id": "Pump 1",
            "specifications": {
                "pump_type": [
                    {"value": "Centrifugal Pump", "source": "test.pdf"}
                ],
                "quantity": [
                    {"value": "2 Nos", "source": "test.pdf"}
                ]
            }
        },
        {
            "pump_id": "Pump 2",
            "specifications": {
                "pump_type": [
                    {"value": "Submersible Pump", "source": "test.pdf"}
                ],
                "working_quantity": [
                    {"value": "1", "source": "test.pdf"}
                ],
                "standby_quantity": [
                    {"value": "1", "source": "test.pdf"}
                ]
            }
        }
    ],

    "unassigned_requirements": [
        {
            "field": "total_quantity",
            "value": "5",
            "source": "test.pdf",
            "page_number": 3
        }
    ]
}

result = detect_missing_requirements(grouped_result)

print("\nQUANTITY MISSING REQUIREMENT INTEGRATION\n")

for pump in result["pump_reports"]:
    print("\n", pump["pump_id"])

    for field in pump["found_fields"]:
        print(field["label"], ":", field["values"])

    for field in pump["missing_fields"]:
        print(field["label"], ":", field["status"])

print("\nDOCUMENT LEVEL REPORT")

for report in result["unassigned_document_reports"]:
    for field in report["found_fields"]:
        print(field["label"], ":", field["values"])

    for field in report["missing_fields"]:
        print(field["label"], ":", field["status"])
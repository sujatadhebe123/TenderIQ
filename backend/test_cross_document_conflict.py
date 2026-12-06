
from services.conflict_detector import detect_conflicts


# ==========================================
# SAME PUMP IN TWO DIFFERENT DOCUMENTS
# ==========================================

pump_requirements = [

    {
        "pump_id": "Raw Water Pump",
        "field": "flow_rate",
        "value": "100 m3/hr",
        "source": "Technical Specification.pdf",
        "page_number": 3,
        "sheet_name": None,
        "row_number": None,
        "extraction_method": "PDF Text Extraction"
    },

    {
        "pump_id": "Raw Water Pump",
        "field": "flow_rate",
        "value": "120 m3/hr",
        "source": "Revised BOQ.xlsx",
        "page_number": None,
        "sheet_name": "BOQ",
        "row_number": 5,
        "extraction_method": "Excel Extraction"
    }
]


# ==========================================
# RUN CONFLICT DETECTION
# ==========================================

result = detect_conflicts(pump_requirements)


print("\nCROSS-DOCUMENT CONFLICT RESULTS")
print("=" * 55)

print("Total Conflicts:", result["total_conflicts"])

print(
    "Unresolved Discrepancies:",
    result["total_unresolved_discrepancies"]
)


# ==========================================
# DISPLAY CONFLICT DETAILS
# ==========================================

for conflict in result["conflicts"]:

    print("\nPump:", conflict["pump_id"])
    print("Field:", conflict["field"])
    print("Status:", conflict["status"])

    print("\nDifferent Values:")

    for item in conflict["different_values"]:

        print("\nValue:", item["value"])

        for location in item["source_locations"]:

            print("Source:", location["source"])
            print("Page:", location["page_number"])
            print("Sheet:", location["sheet_name"])
            print("Row:", location["row_number"])


# ==========================================
# VALIDATION
# ==========================================

assert result["total_conflicts"] == 1

assert result["total_unresolved_discrepancies"] == 0

conflict = result["conflicts"][0]

assert conflict["pump_id"] == "Raw Water Pump"

assert conflict["field"] == "flow_rate"

assert len(conflict["different_values"]) == 2

print("\nALL CROSS-DOCUMENT CONFLICT TESTS PASSED!")

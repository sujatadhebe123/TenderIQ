
import pandas as pd

from services.excel_extractor import extract_excel_requirements
from services.requirement_analyzer import analyze_document
from services.pump_grouping import group_pump_requirements


# ==========================================
# STEP 1: CREATE COLUMN-WISE EXCEL FILE
# ==========================================

file_path = "sample_column_wise.xlsx"

data = [
    ["Parameter", "Raw Water Pump", "Clear Water Pump"],
    ["Pump Type", "Centrifugal Pump", "Submersible Pump"],
    ["Flow Rate", "100 m3/hr", "150 m3/hr"],
    ["Head", "50 m", "60 m"],
    ["Motor Power", "25 HP", "30 HP"],
    ["Material", "Stainless Steel", "Cast Iron"],
    ["Quantity", 2, 3]
]

df = pd.DataFrame(data)

with pd.ExcelWriter(file_path, engine="openpyxl") as writer:

    df.to_excel(
        writer,
        sheet_name="BOQ",
        header=False,
        index=False
    )

print("Column-wise Excel file created!")


# ==========================================
# STEP 2: EXTRACT EXCEL REQUIREMENTS
# ==========================================

extracted = extract_excel_requirements(file_path)

print("\nEXCEL EXTRACTION RESULTS")
print("=" * 55)

for item in extracted["pump_requirements"]:

    print(
        item.get("pump_name"),
        "|",
        item["field"],
        "|",
        item["value"],
        "| Row:",
        item.get("row_number")
    )


# ==========================================
# STEP 3: ANALYZE REQUIREMENTS
# ==========================================

document = {
    "filename": file_path,
    "extraction_method": "Pandas",
    "extracted_text": "",
    "structured_data": extracted
}

analysis = analyze_document(document)

requirements = analysis["pump_requirements"]


# ==========================================
# STEP 4: GROUP PUMP REQUIREMENTS
# ==========================================

grouped = group_pump_requirements(requirements)

print("\nPUMP GROUPING RESULTS")
print("=" * 55)

for pump in grouped["pumps"]:

    print("\nPump:", pump["pump_id"])

    for field, records in pump["specifications"].items():

        for record in records:

            print(
                field,
                ":",
                record["value"],
                "| Sheet:",
                record["sheet_name"],
                "| Row:",
                record["row_number"]
            )


# ==========================================
# STEP 5: VALIDATE RESULTS
# ==========================================

expected_pumps = {
    "Raw Water Pump",
    "Clear Water Pump"
}

actual_pumps = {
    pump["pump_id"].strip().casefold()
    for pump in grouped["pumps"]
}

expected_pumps = {
    name.casefold()
    for name in expected_pumps
}
assert actual_pumps == expected_pumps, (
    f"Unexpected pump identification: {actual_pumps}"
)

assert grouped["total_identified_pumps"] == 2

assert len(requirements) == 12, (
    f"Expected 12 requirements, found {len(requirements)}"
)

for pump in grouped["pumps"]:

    specifications = pump["specifications"]

    assert len(specifications) == 6

    for records in specifications.values():

        for record in records:

            assert record["sheet_name"] == "BOQ"
            assert record["row_number"] in range(2, 8)


print("\n" + "=" * 55)
print("ALL COLUMN-WISE EXCEL TESTS PASSED!")
print("Identified Pumps:", grouped["total_identified_pumps"])
print("Total Requirements:", len(requirements))

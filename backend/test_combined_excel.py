
import pandas as pd

from services.excel_extractor import extract_excel_requirements
from services.requirement_analyzer import analyze_document
from services.pump_grouping import group_pump_requirements

# ==========================================
# STEP 1: CREATE COMBINED EXCEL WORKBOOK
# ==========================================

file_path = "sample_combined_tender.xlsx"

# Sheet 1: Row-wise pump table
row_wise_data = [
    [
        "Pump Name",
        "Pump Type",
        "Flow Rate",
        "Head",
        "Motor Power",
        "Quantity"
    ],
    [
        "Raw Water Pump A",
        "Centrifugal",
        "100 m3/hr",
        "50 m",
        "25 HP",
        2
    ],
    [
        "Clear Water Pump A",
        "Submersible",
        "150 m3/hr",
        "60 m",
        "30 HP",
        3
    ]
]

# Sheet 2: Column-wise pump table
column_wise_data = [
    ["Parameter", "Raw Water Pump B", "Clear Water Pump B"],
    ["Pump Type", "Centrifugal", "Submersible"],
    ["Flow Rate", "200 m3/hr", "250 m3/hr"],
    ["Head", "70 m", "80 m"],
    ["Motor Power", "40 HP", "50 HP"],
    ["Material", "Stainless Steel", "Cast Iron"],
    ["Quantity", 2, 4]
]

# Sheet 3: Bidding conditions
bidding_data = [
    ["Field", "Value"],
    ["Minimum Experience", "Minimum 3 years"],
    ["EMD", "Rs. 50,000"],
    ["Warranty", "24 months"],
    ["Payment Terms", "90% after delivery"],
    ["Delivery Period", "120 days"]
]

# Create workbook with three sheets
with pd.ExcelWriter(file_path, engine="openpyxl") as writer:

    pd.DataFrame(row_wise_data).to_excel(
        writer,
        sheet_name="Row_Wise_BOQ",
        header=False,
        index=False
    )

    pd.DataFrame(column_wise_data).to_excel(
        writer,
        sheet_name="Column_Wise_BOQ",
        header=False,
        index=False
    )

    pd.DataFrame(bidding_data).to_excel(
        writer,
        sheet_name="Bidding_Conditions",
        header=False,
        index=False
    )

print("Combined Excel workbook created!")

# ==========================================
# STEP 2: EXTRACT ALL THREE SHEETS
# ==========================================

extracted = extract_excel_requirements(file_path)

pump_requirements = extracted["pump_requirements"]

bidding_conditions = extracted["bidding_conditions"]

print("\nEXTRACTION SUMMARY")
print("=" * 55)

print("Technical Requirements:", len(pump_requirements))
print("Bidding Conditions:", len(bidding_conditions))

# ==========================================
# STEP 3: DISPLAY TECHNICAL REQUIREMENTS
# ==========================================

print("\nTECHNICAL REQUIREMENTS")
print("=" * 55)

for item in pump_requirements:

    print(
        item.get("pump_name"),
        "|",
        item["field"],
        "|",
        item["value"],
        "| Sheet:",
        item["sheet_name"],
        "| Row:",
        item["row_number"]
    )

# ==========================================
# STEP 4: DISPLAY BIDDING CONDITIONS
# ==========================================

print("\nBIDDING CONDITIONS")
print("=" * 55)

for condition in bidding_conditions:

    print(
        condition["field"],
        ":",
        condition["value"],
        "| Sheet:",
        condition["sheet_name"],
        "| Row:",
        condition["row_number"]
    )

# ==========================================
# STEP 5: ANALYZE AND GROUP PUMPS
# ==========================================

document = {

    "filename": file_path,

    "extraction_method": "Pandas",

    "extracted_text": "",

    "structured_data": extracted
}

analysis = analyze_document(document)

grouped = group_pump_requirements(
    analysis["pump_requirements"]
)

print("\nPUMP GROUPING RESULTS")
print("=" * 55)

for pump in grouped["pumps"]:

    print("\nPump:", pump["pump_id"])

    for field, records in pump["specifications"].items():

        for record in records:

            print(field, ":", record["value"])

# ==========================================
# STEP 6: VALIDATE RESULTS
# ==========================================

expected_pumps = {
    "raw water pump a",
    "clear water pump a",
    "raw water pump b",
    "clear water pump b"
}

actual_pumps = {
    pump["pump_id"].strip().casefold()
    for pump in grouped["pumps"]
}

assert actual_pumps == expected_pumps, (
    f"Pump identification mismatch: {actual_pumps}"
)

assert len(pump_requirements) == 22, (
    f"Expected 22 technical requirements, "
    f"found {len(pump_requirements)}"
)

assert len(bidding_conditions) == 5, (
    f"Expected 5 bidding conditions, "
    f"found {len(bidding_conditions)}"
)

assert grouped["total_identified_pumps"] == 4

# Check that every technical requirement has traceability.
for item in pump_requirements:

    assert item["sheet_name"] in [
        "Row_Wise_BOQ",
        "Column_Wise_BOQ"
    ]

    assert item["row_number"] is not None

# Check bidding condition traceability.
for item in bidding_conditions:

    assert item["sheet_name"] == "Bidding_Conditions"

    assert item["row_number"] is not None

# Check duplicate records.
unique_records = {
    (
        item["sheet_name"],
        item["row_number"],
        item.get("pump_name"),
        item["field"],
        item["value"]
    )
    for item in pump_requirements
}

assert len(unique_records) == len(pump_requirements), (
    "Duplicate technical records detected!"
)

print("\n" + "=" * 55)
print("ALL COMBINED EXCEL TESTS PASSED!")

print("Identified Pumps:", grouped["total_identified_pumps"])
print("Technical Requirements:", len(pump_requirements))
print("Bidding Conditions:", len(bidding_conditions))
print("Duplicate Records: 0")
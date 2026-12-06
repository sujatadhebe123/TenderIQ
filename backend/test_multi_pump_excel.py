
import pandas as pd

from services.excel_extractor import extract_excel_requirements
from services.requirement_analyzer import analyze_document


# ==========================================
# STEP 1: CREATE SYNTHETIC EXCEL BOQ
# ==========================================

file_path = "sample_multi_pump.xlsx"

data = [
    [
        "Pump Name",
        "Pump Type",
        "Flow Rate",
        "Head",
        "Motor Power",
        "Quantity"
    ],
    [
        "Raw Water Pump",
        "Centrifugal",
        "100 m3/hr",
        "50 m",
        "25 HP",
        2
    ],
    [
        "Clear Water Pump",
        "Submersible",
        "150 m3/hr",
        "60 m",
        "30 HP",
        3
    ]
]

df = pd.DataFrame(data)

with pd.ExcelWriter(file_path, engine="openpyxl") as writer:

    df.to_excel(
        writer,
        sheet_name="BOQ",
        header=False,
        index=False
    )

print("Excel test file created successfully!")


# ==========================================
# STEP 2: TEST EXCEL EXTRACTION
# ==========================================

extracted = extract_excel_requirements(file_path)

print("\nEXCEL EXTRACTION RESULTS")
print("=" * 50)

for item in extracted["pump_requirements"]:

    print(
        item["pump_name"],
        "|",
        item["field"],
        "|",
        item["value"],
        "| Row:",
        item["row_number"]
    )


# ==========================================
# STEP 3: TEST REQUIREMENT ANALYZER
# ==========================================

document = {
    "filename": file_path,
    "extraction_method": "Pandas",
    "extracted_text": "",
    "structured_data": extracted
}

analysis = analyze_document(document)

requirements = analysis["pump_requirements"]


print("\nPUMP REQUIREMENT ANALYSIS")
print("=" * 50)

pump_ids = sorted(
    set(
        item["pump_id"]
        for item in requirements
        if item["pump_id"]
    )
)

for pump_id in pump_ids:

    print("\nPump:", pump_id)

    for item in requirements:

        if item["pump_id"] == pump_id:

            print(
                item["field"],
                ":",
                item["value"]
            )


# ==========================================
# STEP 4: VALIDATE RESULTS
# ==========================================

assert len(pump_ids) == 2, (
    f"Expected 2 pumps, found {len(pump_ids)}"
)

assert len(requirements) == 10, (
    f"Expected 10 requirements, found {len(requirements)}"
)

expected_pumps = {
    "Raw Water Pump",
    "Clear Water Pump"
}

assert set(pump_ids) == expected_pumps

for pump_id in expected_pumps:

    pump_records = [
        item for item in requirements
        if item["pump_id"] == pump_id
    ]

    assert len(pump_records) == 5

    assert all(
        item["sheet_name"] == "BOQ"
        for item in pump_records
    )

    assert all(
        item["row_number"] in [2, 3]
        for item in pump_records
    )


print("\n" + "=" * 50)
print("ALL MULTI-PUMP EXCEL TESTS PASSED!")
print("Identified Pumps:", len(pump_ids))
print("Total Requirements:", len(requirements))

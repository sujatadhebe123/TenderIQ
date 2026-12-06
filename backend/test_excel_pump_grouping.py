
from services.excel_extractor import extract_excel_requirements
from services.requirement_analyzer import analyze_document
from services.pump_grouping import group_pump_requirements


# Step 1: Extract Excel requirements
extracted = extract_excel_requirements(
    "sample_multi_pump.xlsx"
)

# Step 2: Analyze requirements
document = {
    "filename": "sample_multi_pump.xlsx",
    "extraction_method": "Pandas",
    "extracted_text": "",
    "structured_data": extracted
}

analysis = analyze_document(document)

# Step 3: Group pump requirements
grouped = group_pump_requirements(
    analysis["pump_requirements"]
)

print("\nPUMP GROUPING RESULTS")
print("=" * 50)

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


# Step 4: Validate
assert grouped["total_identified_pumps"] == 2

assert len(grouped["pumps"]) == 2

for pump in grouped["pumps"]:

    assert len(pump["specifications"]) == 5

    for records in pump["specifications"].values():

        for record in records:

            assert record["sheet_name"] == "BOQ"
            assert record["row_number"] in [2, 3]

print("\nALL PUMP GROUPING TESTS PASSED!")

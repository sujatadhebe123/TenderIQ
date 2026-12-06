
from services.excel_extractor import extract_excel_requirements

file_path = "sample_tender.xlsx"

result = extract_excel_requirements(file_path)

print("\nPUMP REQUIREMENTS:")

for key, value in result["pump_requirements"].items():
    print(f"{key}: {value}")

print("\nBIDDING CONDITIONS:")

for key, value in result["bidding_conditions"].items():
    print(f"{key}: {value}")
